# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Add production-tool issue form and drop local agent dirs; resume cut already implemented
- Branch: ai/resume-first-to-main
- Relevant files: .github/ISSUE_TEMPLATE/feature_request.yml, client/src/pages/ToolsPage.vue, client/src/constants/smallToolTabs.ts, client/src/components/tools/ToolTileGrid.vue, AGENTS.md, .gitignore, .claude/, .wt/
- Decisions: New form records display (page, utils pill, content/server tile, footer, cookie banner). No second favicon. Untrack .claude/. Gitignore .kimicode/. Remove .wt/ only if both worktrees are clean. Delete local .vscode/. Do not refile the 18 Later issues.
- Open questions: whether .wt worktrees are dirty; tool order; Hetzner SKU + domain
- Next action: implement the form and folder cleanup only after the user says so
- Test command: `make prod-resume-nginx-test` (resume cut); none for the form
- Key symbols: production_tool.yml, SMALL_TOOL_TABS, ToolTileGrid
- TODOs: add production_tool.yml; untrack .claude and fix AGENTS.md; gitignore .kimicode; remove clean .wt worktrees; delete local .vscode
- Summary: Plan only for the form and folder drop. Resume surface, #966/#967, and Project 5 Later tools already exist. #968 stays open.

## Durable project facts
- Architecture:
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only).
