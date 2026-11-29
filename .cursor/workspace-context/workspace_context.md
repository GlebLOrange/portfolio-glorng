# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Drop remaining resume Markdown export
- Branch: ai/drop-resume-markdown
- Relevant files: server/app/routers/resume.py, server/app/services/resume_export.py, nginx/locations.resume.conf, server/tests/test_resume_export.py, docs/operations/deployment.md
- Decisions: Removed GET /api/resume/markdown + renderer + resume nginx allowlist; keep JSON/PDF/recruiter; Telegram Markdown untouched
- Open questions: none
- Next action: Await PR review / CI
- Test command: pytest server/tests/test_resume_export.py (ask before run)
- Key symbols: download_resume_pdf, resume_json_bytes, locations.resume.conf
- TODOs: optional pytest
- Summary: API/nginx/docs/tests cleared; OpenAPI regenerated; PR to dev

## Durable project facts
- Architecture: Public CV download is PDF only — no `/api/resume/markdown`. Tasks web UI/admin API removed; Telegram todobot + Google Calendar sync + task tables remain.
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only). Resume-cut nginx 404s `POST /api/feedback` while the hero still opens the inquiry modal.
