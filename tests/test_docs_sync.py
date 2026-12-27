"""Tests for docs/agents/ synchronization and Antigravity SessionStart/Stop hooks."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = WORKSPACE / "scripts"
HOOKS_DIR = WORKSPACE / ".agents" / "hooks"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_docs_sync  # noqa: E402


class TestDocsSync(unittest.TestCase):
    def test_workspace_docs_are_in_sync(self) -> None:
        errors = check_docs_sync.run_all_checks(WORKSPACE)
        self.assertEqual(errors, [], f"Docs sync errors found:\n" + "\n".join(errors))

    def test_detects_missing_file_in_architecture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "docs" / "agents").mkdir(parents=True)
            (ws / "src" / "balik_tahmin").mkdir(parents=True)
            (ws / "docs" / "agents" / "ARCHITECTURE.md").write_text("# Arch\n", encoding="utf-8")
            (ws / "src" / "balik_tahmin" / "new_unlisted_module.py").write_text("x = 1\n", encoding="utf-8")

            errors = check_docs_sync.check_architecture_file_sync(ws)
            self.assertTrue(
                any("new_unlisted_module.py" in err for err in errors),
                f"Expected missing-file error, got: {errors}",
            )

    def test_src_data_and_models_packages_are_not_gitignored(self) -> None:
        if not (WORKSPACE / ".git").exists():
            return
        for tracked_src in (
            "src/balik_tahmin/data/fetch_occurrences.py",
            "src/balik_tahmin/models/cv.py",
        ):
            proc = subprocess.run(
                ["git", "-C", str(WORKSPACE), "check-ignore", tracked_src],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0, f"{tracked_src} should NOT be gitignored!")
        for ignored_path in (".env", "data/raw/occurrences/test.parquet", "models/m.pkl"):
            proc = subprocess.run(
                ["git", "-C", str(WORKSPACE), "check-ignore", ignored_path],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"{ignored_path} MUST be gitignored!")


class TestAntigravityHooks(unittest.TestCase):
    def test_hooks_json_is_valid(self) -> None:
        hooks_cfg = json.loads((WORKSPACE / ".agents" / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("session-context-loader", hooks_cfg)
        self.assertIn("git-safety-guard", hooks_cfg)
        self.assertIn("docs-sync-guard", hooks_cfg)
        self.assertIn("SessionStart", hooks_cfg["session-context-loader"])
        self.assertIn("PreToolUse", hooks_cfg["git-safety-guard"])
        self.assertIn("Stop", hooks_cfg["docs-sync-guard"])

    def test_git_workflow_skill_frontmatter(self) -> None:
        skill = (WORKSPACE / ".agents" / "skills" / "git-workflow" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\n"))
        self.assertIn("name: git-workflow", skill)
        self.assertIn("description:", skill)

    def _run_git_guard(self, cmd: str) -> dict:
        payload = {
            "toolCall": {"id": "t1", "name": "run_command", "args": {"CommandLine": cmd}},
            "workspacePaths": [str(WORKSPACE)],
            "cwd": str(WORKSPACE),
        }
        proc = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "pre_tool_git_guard.py")],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
        )
        return json.loads(proc.stdout)

    def test_git_guard_blocks_dangerous_and_secret_commands(self) -> None:
        for cmd in (
            "git add -f .env",
            "git add .env",
            "git add data/raw/occurrences/file.parquet",
            "git reset --hard HEAD~1",
            "git clean -fd",
            "git push --force origin main",
        ):
            out = self._run_git_guard(cmd)
            self.assertEqual(out.get("decision"), "deny", f"Expected deny for: {cmd}, got {out}")

    def test_git_guard_asks_on_normal_push(self) -> None:
        out = self._run_git_guard("git push -u origin feat/stage2-copernicus")
        self.assertEqual(out.get("decision"), "ask")

    def test_git_guard_allows_safe_commands(self) -> None:
        for cmd in (
            "git status -sb",
            "git checkout -b feat/stage2-copernicus",
            "git add .env.example README.md",
            "git commit -m 'feat(stage-2): add loader'",
            "python3 -m unittest discover -s tests",
        ):
            out = self._run_git_guard(cmd)
            self.assertEqual(out.get("decision"), "allow", f"Expected allow for: {cmd}, got {out}")

    def test_session_start_hook_contract(self) -> None:
        payload = {
            "conversationId": "test-conv",
            "workspacePaths": [str(WORKSPACE)],
            "hookEventName": "SessionStart",
            "cwd": str(WORKSPACE),
        }
        proc = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "session_start.py")],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        self.assertIn("injectSteps", out)
        self.assertGreaterEqual(len(out["injectSteps"]), 1)
        msg = out["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("Balik-Tahmin", msg)

    def test_stop_hook_allows_when_continuation_active(self) -> None:
        payload = {
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": True,
            "fullyIdle": True,
            "workspacePaths": [str(WORKSPACE)],
            "cwd": str(WORKSPACE),
        }
        proc = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "stop_docs_guard.py")],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out.get("decision"), "allow")

    def test_stop_hook_allows_on_user_cancel(self) -> None:
        payload = {
            "terminationReason": "USER_CANCELED",
            "continuationActive": False,
            "fullyIdle": True,
            "workspacePaths": [str(WORKSPACE)],
            "cwd": str(WORKSPACE),
        }
        proc = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "stop_docs_guard.py")],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out.get("decision"), "allow")

    def test_stop_hook_blocks_when_docs_out_of_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "scripts").mkdir(parents=True)
            (ws / "scripts" / "check_docs_sync.py").write_text(
                (WORKSPACE / "scripts" / "check_docs_sync.py").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            payload = {
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "fullyIdle": True,
                "workspacePaths": [str(ws)],
                "cwd": str(ws),
            }
            proc = subprocess.run(
                [sys.executable, str(HOOKS_DIR / "stop_docs_guard.py")],
                input=json.dumps(payload),
                text=True,
                capture_output=True,
                check=True,
            )
            out = json.loads(proc.stdout)
            self.assertEqual(out.get("decision"), "continue")
            self.assertIn("reason", out)


if __name__ == "__main__":
    unittest.main()
