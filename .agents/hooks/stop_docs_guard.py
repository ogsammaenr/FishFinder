#!/usr/bin/env python3
"""Antigravity Stop hook: guards docs/agents/ sync and main-branch hygiene."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

RECENT_EDIT_WINDOW_S = 15 * 60  # 15 minutes
MTIME_GRACE_S = 10.0
MAIN_BRANCH_CODE_THRESHOLD = 3

TRACKED_CODE_GLOBS = (
    "src/**/*.py",
    "configs/*.yaml",
    "scripts/*.py",
    "tests/*.py",
    ".agents/hooks.json",
    ".agents/hooks/*.py",
    "Makefile",
    "Dockerfile",
    "pyproject.toml",
)


def _resolve_workspace(payload: dict) -> Path:
    ws_paths = payload.get("workspacePaths") or []
    if ws_paths:
        return Path(ws_paths[0]).resolve()
    cwd = payload.get("cwd")
    if cwd:
        return Path(cwd).resolve()
    return Path(__file__).resolve().parents[2]


def _allow() -> int:
    sys.stdout.write(json.dumps({"decision": "allow"}))
    return 0


def _continue(reason: str) -> int:
    sys.stdout.write(json.dumps({"decision": "continue", "reason": reason}, ensure_ascii=False))
    return 0


def _find_recent_code_edits_newer_than_docs(workspace: Path) -> list[str]:
    docs_dir = workspace / "docs" / "agents"
    doc_files = list(docs_dir.glob("*.md")) if docs_dir.exists() else []
    latest_doc_mtime = max((p.stat().st_mtime for p in doc_files), default=0.0)
    now = time.time()

    newer: list[str] = []
    seen: set[Path] = set()
    for pattern in TRACKED_CODE_GLOBS:
        for path in workspace.glob(pattern):
            if not path.is_file() or path in seen or "__pycache__" in path.parts:
                continue
            seen.add(path)
            mtime = path.stat().st_mtime
            if (now - mtime) <= RECENT_EDIT_WINDOW_S and mtime > (latest_doc_mtime + MTIME_GRACE_S):
                newer.append(str(path.relative_to(workspace)))
    return sorted(newer)


def _check_large_uncommitted_feature_on_main(workspace: Path) -> list[str]:
    """Return changed src/ or configs/ files if >= threshold edits sit directly on main."""
    try:
        branch = subprocess.run(
            ["git", "-C", str(workspace), "branch", "--show-current"],
            text=True,
            capture_output=True,
            timeout=3,
            check=False,
        )
        if branch.returncode != 0 or branch.stdout.strip() != "main":
            return []
        status = subprocess.run(
            ["git", "-C", str(workspace), "status", "--porcelain"],
            text=True,
            capture_output=True,
            timeout=3,
            check=False,
        )
        if status.returncode != 0:
            return []
        changed: list[str] = []
        for line in status.stdout.splitlines():
            if len(line) < 4:
                continue
            path_part = line[3:].split(" -> ")[-1].strip()
            if path_part.startswith(("src/", "configs/")):
                changed.append(path_part)
        return changed if len(changed) >= MAIN_BRANCH_CODE_THRESHOLD else []
    except Exception:
        return []


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except Exception:
        return _allow()

    # Never interfere with cancellations, errors, background tasks, or already-continued turns
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return _allow()
    if payload.get("continuationActive"):
        return _allow()
    if payload.get("fullyIdle") is False:
        return _allow()

    workspace = _resolve_workspace(payload)
    checker_dir = workspace / "scripts"
    if (checker_dir / "check_docs_sync.py").exists():
        sys.path.insert(0, str(checker_dir))
        try:
            import check_docs_sync

            errors = check_docs_sync.run_all_checks(workspace)
            if errors:
                bullet_list = "\n".join(f"- {err}" for err in errors[:10])
                return _continue(
                    "Durmadan once `docs/agents/` dokuman senkronizasyon hatalarini duzelt:\n"
                    f"{bullet_list}\n"
                    "Guncelleme sonrasi `python3 scripts/check_docs_sync.py` komutunu calistirarak dogrula."
                )
        except Exception:
            return _allow()

    newer_files = _find_recent_code_edits_newer_than_docs(workspace)
    if newer_files:
        listed = ", ".join(newer_files[:6])
        return _continue(
            f"Son degisiklik yapilan kod/konfig dosyalarindan ({listed}) sonra `docs/agents/` "
            "dokumanlari guncellenmemis gorunuyor. Eger bu degisiklik proje yapisini "
            "(ARCHITECTURE.md), ilerleme durumunu (PROGRESS.md) veya veri kontratlarini "
            "(DATA_CONTRACTS.md) etkiliyorsa ilgili dokumanlari guncelle (DECISIONS.md'yi "
            "yalnizca geri donusu maliyetli yeni mimari/bilimsel kararlarda guncelle); "
            "yalnizca kucuk bir ic duzeltmeyse gerekmedigini kisaca belirterek bitirebilirsin."
        )

    main_code_changes = _check_large_uncommitted_feature_on_main(workspace)
    if main_code_changes:
        listed = ", ".join(main_code_changes[:6])
        return _continue(
            f"`main` dali uzerinde {len(main_code_changes)} adet kod/konfig dosyasi degistirilmis "
            f"gorunuyor ({listed}). Bu yeni bir ozellik veya asama ise degisiklikleri bir "
            "`feat/<kisa-ad>` dalina al (bkz. `.agents/skills/git-workflow/SKILL.md`); "
            "bilincli bir taban/main degisikligiyse bunu belirterek bitirebilirsin."
        )

    return _allow()


if __name__ == "__main__":
    raise SystemExit(main())
