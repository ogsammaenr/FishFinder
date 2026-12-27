---
name: git-workflow
description: >-
  Use this skill when starting a new feature, pipeline stage, experiment, or
  multi-file refactor, when creating Git branches, preparing local commits, or
  cleaning up merged PR branches in the balik-tahmin repository.
---

# Git Workflow (Branch-Per-Feature & Controlled Commits)

Follow this workflow to keep `main` stable, isolate new features on short-lived
branches, and avoid noisy commits or accidental pushes.

## 1. Decide Whether a New Branch Is Needed

| Change Scope | Create New Branch? | Branch Naming |
| :--- | :---: | :--- |
| New pipeline stage or feature (e.g., Copernicus loader, features, SDM training, inference) | **Yes** | `feat/<short-slug>` |
| Modeling / feature experiment | **Yes** | `exp/<short-slug>` |
| Multi-file architecture refactor | **Yes** | `refactor/<short-slug>` |
| Single-file doc/typo edit or 1–2 line minor bug fix | **No** | Stay on current branch |
| Follow-up work belonging to an already-open feature branch | **No** | Continue on that branch |

## 2. Starting a Feature Branch

1. Inspect repository state before branching:
   ```bash
   git status -sb && git branch --show-current
   ```
2. Ensure `main` has no unrelated uncommitted edits (commit or stash first).
3. Create and switch to the new branch from up-to-date `main`:
   ```bash
   git checkout -b feat/<short-slug>
   ```

## 3. Committing Only When Ready

Do **not** commit after every small edit. Create a **local commit** only when a
logical unit or stage milestone is complete:

1. Update relevant files under `docs/agents/` (`ARCHITECTURE.md`, `PROGRESS.md`,
   `DATA_CONTRACTS.md`, and — *only for major irreversible architectural/scientific
   decisions* — `DECISIONS.md`).
2. Run verification checks and confirm they pass:
   ```bash
   python3 scripts/check_docs_sync.py && python3 -m unittest discover -s tests -v
   ```
3. Stage intended files and verify no secrets or ignored artifacts are staged:
   ```bash
   git status -sb
   git diff --cached --stat
   ```
   Never stage `.env`, `data/`, `models/`, `mlruns/`, `runs/`, or large data binaries.
4. Commit locally with a Conventional Commit message:
   ```bash
   git commit -m "feat(stage-2): <concise summary>"
   ```

## 4. Push, PR, and Post-Merge Cleanup

- **Never run `git push` or merge into `main` without explicit user approval.**
- When the feature branch is ready, summarize the commits and changed files so
  the user can review, push, and open/merge a PR.
- After the user merges the PR on GitHub, sync `main` and remove the merged
  local branch:
  ```bash
  git checkout main && git pull --prune && git branch -d feat/<short-slug>
  ```
  (Use `git branch -D feat/<short-slug>` if the PR was squash-merged.)
