# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Review branch dev vs main (slop, edge cases, security, maintainability)
- Branch: dev
- Relevant files: server/app/services/auth.py, server/app/core/deps.py, server/tests/test_auth.py, server/tests/test_account.py, client/src/pages/LoginPage.vue, client/src/pages/ToolsPage.vue
- Decisions: Review only, no code changes. Highest risk is a 403 after a correct non-owner password, and get_current_user never applies the ALLOWED_EMAIL allowlist
- Open questions: whether to fix those auth findings
- Next action: wait until the user asks for fixes
- Test command: pytest server/tests/test_auth.py server/tests/test_account.py (ask before run)
- Key symbols: _assert_site_admin, get_current_user, _claim_payload, test_login_rejects_non_owner
- TODOs: none until asked
- Summary: dev vs main review filed; auth oracle, leftover access tokens, refresh-token burn, and non-owner login tests come first

## Durable project facts
- Architecture: Public CV download is PDF only — no `/api/resume/markdown`. Tasks web UI/admin API removed; Telegram todobot + Google Calendar sync + task tables remain.
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only). Resume-cut nginx 404s `POST /api/feedback` while the hero still opens the inquiry modal.
