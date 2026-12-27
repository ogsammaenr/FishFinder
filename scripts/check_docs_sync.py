#!/usr/bin/env python3
"""Verify that docs/agents/ stays synchronized with the actual workspace structure."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

MAX_RULE_BYTES = 24_000

REQUIRED_DOCS = (
    "AGENTS.md",
    "docs/agents/AGENTS.md",
    "docs/agents/ARCHITECTURE.md",
    "docs/agents/PROGRESS.md",
    "docs/agents/GUARDRAILS.md",
    "docs/agents/DATA_CONTRACTS.md",
    "docs/agents/DECISIONS.md",
)

# Project directories whose real files must be reflected in docs/agents/ARCHITECTURE.md
TRACKED_GLOBS = (
    "src/balik_tahmin/**/*.py",
    "configs/*.yaml",
    "scripts/*.py",
    "tests/*.py",
    ".agents/hooks.json",
    ".agents/hooks/*.py",
    ".agents/skills/*/SKILL.md",
)

IGNORED_BASENAMES = {"__init__.py"}


def check_required_docs_and_sizes(workspace: Path) -> list[str]:
    errors: list[str] = []
    for rel in REQUIRED_DOCS:
        path = workspace / rel
        if not path.exists():
            errors.append(f"Eksik zorunlu ajan dokumani: {rel}")
            continue
        size = path.stat().st_size
        if size > MAX_RULE_BYTES:
            errors.append(f"Dokuman 24 KB limitini asiyor ({size} B): {rel}")
    return errors


def check_markdown_links(workspace: Path) -> list[str]:
    errors: list[str] = []
    link_re = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    for rel in REQUIRED_DOCS:
        path = workspace / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for _, target in link_re.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_clean = target.split("#", 1)[0]
            resolved = (path.parent / target_clean).resolve()
            if not resolved.exists():
                errors.append(f"Kirik baglanti ({rel}): {target}")
    return errors


def check_architecture_file_sync(workspace: Path) -> list[str]:
    errors: list[str] = []
    arch_path = workspace / "docs" / "agents" / "ARCHITECTURE.md"
    if not arch_path.exists():
        return ["docs/agents/ARCHITECTURE.md bulunamadi."]

    arch_text = arch_path.read_text(encoding="utf-8")

    # 1) Check every actual tracked file is mentioned in ARCHITECTURE.md
    actual_basenames: set[str] = set()
    for pattern in TRACKED_GLOBS:
        for path in sorted(workspace.glob(pattern)):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.name in IGNORED_BASENAMES:
                continue
            actual_basenames.add(path.name)
            if path.name not in arch_text:
                rel = path.relative_to(workspace)
                errors.append(f"ARCHITECTURE.md icinde eksik dosya: {rel}")

    # 2) Check directory tree entries in ARCHITECTURE.md still exist in workspace
    tree_match = re.search(r"```text\s*\n(/workspace.*?)```", arch_text, flags=re.DOTALL)
    if tree_match:
        tree_block = tree_match.group(1)
        all_repo_names = {
            p.name
            for p in workspace.rglob("*")
            if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts
        }
        # Match filenames listed on tree lines before any `#` comment
        for line in tree_block.splitlines():
            code_part = line.split("#", 1)[0]
            for fname in re.findall(r"\b([A-Za-z0-9_.-]+\.(?:py|yaml|yml|json|md|toml|lock))\b", code_part):
                if fname.startswith("."):
                    continue
                if fname not in all_repo_names and fname not in actual_basenames:
                    errors.append(
                        f"ARCHITECTURE.md agacinda yer alan ancak repoda bulunmayan dosya: {fname}"
                    )

    return errors


def check_cli_commands_sync(workspace: Path) -> list[str]:
    errors: list[str] = []
    cli_path = workspace / "src" / "balik_tahmin" / "cli.py"
    arch_path = workspace / "docs" / "agents" / "ARCHITECTURE.md"
    if not cli_path.exists() or not arch_path.exists():
        return errors

    arch_text = arch_path.read_text(encoding="utf-8")
    tree = ast.parse(cli_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "add_parser" and node.args:
                arg0 = node.args[0]
                if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
                    cmd_name = arg0.value
                    if cmd_name not in arch_text:
                        errors.append(f"ARCHITECTURE.md icinde eksik CLI komutu: {cmd_name}")
    return errors


def check_gitignore_safety(workspace: Path) -> list[str]:
    errors: list[str] = []
    gi = workspace / ".gitignore"
    if not gi.exists():
        return [".gitignore dosyasi bulunamadi."]
    gi_lines = {line.strip() for line in gi.read_text(encoding="utf-8").splitlines()}
    if ".env" not in gi_lines:
        errors.append(".gitignore icinde zorunlu kural eksik: .env")
    for folder in ("data/", "models/", "mlruns/"):
        if folder not in gi_lines and f"/{folder}" not in gi_lines:
            errors.append(f".gitignore icinde zorunlu kural eksik: /{folder}")
    if "data/" in gi_lines or "models/" in gi_lines:
        errors.append(
            ".gitignore icinde kok dizine sabitlenmemis `data/` veya `models/` var "
            "(src/balik_tahmin/data/ ve models/ paketlerini gizler); `/data/` ve `/models/` kullanin."
        )
    return errors


def run_all_checks(workspace: Path | None = None) -> list[str]:
    ws = (workspace or Path(__file__).resolve().parents[1]).resolve()
    errors: list[str] = []
    errors.extend(check_required_docs_and_sizes(ws))
    errors.extend(check_markdown_links(ws))
    errors.extend(check_architecture_file_sync(ws))
    errors.extend(check_cli_commands_sync(ws))
    errors.extend(check_gitignore_safety(ws))
    return errors


def main() -> int:
    workspace = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    errors = run_all_checks(workspace)
    if errors:
        print(f"DOCS SYNC FAILED ({len(errors)} issue(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1
    print("DOCS SYNC OK: docs/agents/ is synchronized with workspace structure.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
