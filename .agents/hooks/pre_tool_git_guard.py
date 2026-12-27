#!/usr/bin/env python3
"""Antigravity PreToolUse hook: guards dangerous or unauthorized Git commands."""

from __future__ import annotations

import json
import re
import shlex
import sys


def _allow() -> int:
    sys.stdout.write(json.dumps({"decision": "allow"}))
    return 0


def _deny(reason: str) -> int:
    sys.stdout.write(json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False))
    return 0


def _ask(reason: str) -> int:
    sys.stdout.write(json.dumps({"decision": "ask", "reason": reason}, ensure_ascii=False))
    return 0


def _split_shell_segments(cmd: str) -> list[str]:
    """Split a shell command string into rough command segments on &&, ||, ;, |, newline."""
    return [seg.strip() for seg in re.split(r"(?:&&|\|\||[;\n|])", cmd) if seg.strip()]


def _extract_git_subcommand(segment: str) -> list[str] | None:
    """Return tokens starting at 'git' if this segment executes git directly."""
    try:
        tokens = shlex.split(segment)
    except ValueError:
        tokens = segment.split()
    if not tokens:
        return None

    # Skip leading KEY=VALUE env assignments or `env`
    idx = 0
    while idx < len(tokens) and ("=" in tokens[idx] and not tokens[idx].startswith("-")):
        idx += 1
    if idx < len(tokens) and tokens[idx] == "env":
        idx += 1
        while idx < len(tokens) and "=" in tokens[idx]:
            idx += 1

    if idx >= len(tokens) or tokens[idx] != "git":
        return None

    # Skip global git flags like `-C <path>` or `--no-pager`
    rest = tokens[idx + 1 :]
    cleaned: list[str] = []
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok in ("-C", "-c", "--git-dir", "--work-tree") and not cleaned:
            i += 2
            continue
        if tok.startswith("-") and not cleaned:
            i += 1
            continue
        cleaned.append(tok)
        i += 1
    return cleaned if cleaned else None


def evaluate_command(command_line: str) -> tuple[str, str]:
    """Return (decision, reason) for a shell command line."""
    for seg in _split_shell_segments(command_line):
        git_args = _extract_git_subcommand(seg)
        if not git_args:
            continue
        subcmd = git_args[0]
        rest = git_args[1:]

        # 1) Block forceful/sensitive staging
        if subcmd == "add":
            flags = [t for t in rest if t.startswith("-")]
            paths = [t for t in rest if not t.startswith("-")]
            if any(f in ("-f", "--force") or (f.startswith("-") and not f.startswith("--") and "f" in f[1:]) for f in flags):
                return (
                    "deny",
                    "Guvenlik kurali: `git add -f/--force` engellendi (.env veya data/ gibi ignore edilmis dosyalar stage edilemez).",
                )
            for p in paths:
                norm = re.sub(r"^(?:\./)+", "", p)
                if norm == ".env" or (norm.startswith(".env.") and norm != ".env.example"):
                    return ("deny", f"Guvenlik kurali: Gizli dosya `{p}` asla stage edilemez.")
                if norm in ("data", "models", "mlruns", "runs") or norm.startswith(("data/", "models/", "mlruns/", "runs/")):
                    return ("deny", f"Guvenlik kurali: Buyuk cikti klasoru `{p}` asla stage edilemez.")

        # 2) Block destructive reset / clean
        if subcmd == "reset" and "--hard" in rest:
            return (
                "deny",
                "Guvenlik kurali: `git reset --hard` geri donussuz veri kaybi riski nedeniyle engellendi.",
            )
        if subcmd == "clean" and any(
            t == "--force" or (t.startswith("-") and not t.startswith("--") and "f" in t[1:])
            for t in rest
        ):
            return (
                "deny",
                "Guvenlik kurali: `git clean -f` untracked dosyalari kalici silecegi icin engellendi.",
            )

        # 3) Block force push; require explicit confirmation for any normal push
        if subcmd == "push":
            if any(
                t in ("-f", "--force", "--force-with-lease")
                or (t.startswith("-") and not t.startswith("--") and "f" in t[1:])
                for t in rest
            ):
                return (
                    "deny",
                    "Guvenlik kurali: `git push --force` engellendi.",
                )
            return (
                "ask",
                "Uzak repoya (GitHub) `git push` islemi acik kullanici onayi gerektirir.",
            )

    return ("allow", "")


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except Exception:
        return _allow()

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    command_line = args.get("CommandLine") or ""
    if not command_line:
        return _allow()

    decision, reason = evaluate_command(command_line)
    if decision == "deny":
        return _deny(reason)
    if decision == "ask":
        return _ask(reason)
    return _allow()


if __name__ == "__main__":
    raise SystemExit(main())
