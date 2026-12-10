# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Merge origin/main into local `dev` and clear conflicts
- Branch: `dev` (ahead of origin/dev after merge; do not PR into `main`)
- Relevant files: .cursor/workspace-context/index.yaml, client/package-lock.json, client/package.json
- Decisions: Drop duplicate resume-markdown index entry (keep ours). Lockfile: ours + transitive `cross-spawn` 7.1.2 / `websocket-driver` 0.8.3; never add those as direct package.json deps. `git push origin dev HEAD` is invalid (two srcs → same dst)
- Open questions: none
- Next action: push `dev` only if asked; release PR `dev`→`main` is human-only
- Test command: none
- Key symbols: MERGE_HEAD, package-lock.json, index.yaml sessions
- TODOs: none
- Summary: 08.12.2026 merge `090509ba`; both conflicts simple; remote `dev` created earlier this session

## Durable project facts
- Architecture: Public CV download is PDF only — no `/api/resume/markdown`. Tasks web UI/admin API removed; Telegram todobot + Google Calendar sync + task tables remain.
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only). Resume-cut nginx 404s `POST /api/feedback` while the hero still opens the inquiry modal.
