#!/usr/bin/env python3
"""Antigravity SessionStart hook: injects current project stage and governance reminders."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _resolve_workspace(payload: dict) -> Path:
    ws_paths = payload.get("workspacePaths") or []
    if ws_paths:
        return Path(ws_paths[0]).resolve()
    cwd = payload.get("cwd")
    if cwd:
        return Path(cwd).resolve()
    return Path(__file__).resolve().parents[2]


def _extract_progress_summary(progress_path: Path) -> str:
    if not progress_path.exists():
        return "UYARI: docs/agents/PROGRESS.md bulunamadi."

    lines = progress_path.read_text(encoding="utf-8").splitlines()
    picked: list[str] = []
    in_open_decisions = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("**Son Güncelleme:**") or stripped.startswith("**Aktif Aşama:**"):
            picked.append(stripped)
        elif stripped.startswith("## Açık Kararlar"):
            in_open_decisions = True
            picked.append(stripped)
        elif in_open_decisions:
            if stripped.startswith("## "):
                break
            if stripped:
                picked.append(line)
    return "\n".join(picked[:15]) if picked else "PROGRESS.md mevcut."


def _extract_git_summary(workspace: Path) -> str:
    try:
        branch = subprocess.run(
            ["git", "-C", str(workspace), "branch", "--show-current"],
            text=True,
            capture_output=True,
            timeout=3,
            check=False,
        )
        if branch.returncode != 0:
            return ""
        branch_name = branch.stdout.strip() or "(detached HEAD)"
        status = subprocess.run(
            ["git", "-C", str(workspace), "status", "--porcelain"],
            text=True,
            capture_output=True,
            timeout=3,
            check=False,
        )
        dirty_count = len([ln for ln in status.stdout.splitlines() if ln.strip()])
        state = "temiz" if dirty_count == 0 else f"{dirty_count} degisiklik"
        hint = (
            " — Yeni ozellik/asama icin once `feat/<ad>` dali ac (bkz. `git-workflow` skill)."
            if branch_name == "main"
            else ""
        )
        return f"\nGit Durumu: `{branch_name}` ({state}){hint}"
    except Exception:
        return ""


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
    except Exception:
        payload = {}

    workspace = _resolve_workspace(payload)
    progress_summary = _extract_progress_summary(workspace / "docs" / "agents" / "PROGRESS.md")
    git_summary = _extract_git_summary(workspace)

    # Quick non-blocking sync status preview
    sync_note = ""
    checker_dir = workspace / "scripts"
    if (checker_dir / "check_docs_sync.py").exists():
        sys.path.insert(0, str(checker_dir))
        try:
            import check_docs_sync

            errors = check_docs_sync.run_all_checks(workspace)
            if errors:
                sync_note = (
                    f"\n[Dikkat] Mevcut dokuman senkronizasyon uyarilari ({len(errors)} adet): "
                    + "; ".join(errors[:3])
                )
        except Exception:
            pass

    message = (
        "[Balik-Tahmin Oturum Ozeti]\n"
        f"{progress_summary}"
        f"{git_summary}\n"
        "Hatirlatma: Dosya/modul/konfig/asama degisikliklerinden sonra `docs/agents/` "
        "(ARCHITECTURE.md, PROGRESS.md, DATA_CONTRACTS.md, DECISIONS.md, GUARDRAILS.md) "
        "dosyalarini guncelle ve `python3 -m unittest discover -s tests` ile dogrula."
        f"{sync_note}"
    )

    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": message,
                }
            }
        ]
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
