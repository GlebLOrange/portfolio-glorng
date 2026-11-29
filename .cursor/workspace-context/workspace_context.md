# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Remove Tasks site surface (catalog, /tasks, Vue UI, tasks_admin); keep Telegram + calendar sync + DB
- Branch: ai/remove-tasks-surface
- Relevant files: server/app/platform/registry.py, client/src/platform/services.ts, client/src/router/index.ts, server/app/routers/tools/__init__.py, docs/guide/telegram-tasks-calendar.md
- Decisions: Surface-only cut. Calendar was the Tasks calendar tab, not a separate tool. No table-drop migration.
- Open questions: whether to run tests; commit/PR
- Next action: user decides tests / commit
- Test command: none run yet
- Key symbols: PLATFORM_SERVICES, TOOLS_PAGE_EXTRA_SLUGS, tasks_admin
- TODOs: optional targeted tests; commit when asked
- Summary: Implemented on ai/remove-tasks-surface; docs regenerated; e2e create-task removed; stash left on ai/client-structure-cleanup

## Durable project facts
- Architecture: Tasks web UI/admin API removed; Telegram todobot + Google Calendar sync + task tables remain.
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only).
