# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Resume-first simplify; PDF-only CV download; publish prep
- Branch: ai/resume-simplify
- Relevant files: client/src/pages/PortfolioPage.vue, client/src/components/resume/HeroBlock.vue, client/src/utils/resumeDownload.ts, nginx/locations.resume.conf
- Decisions: SPA CV download is PDF only; keep GET /api/resume/markdown for now; PR #997 → `dev`
- Open questions: Tools next step (Canva vs stubs vs roadmap); inquiry allowlist before publish?
- Next action: Merge conflict with `dev` resolved; await review / CI
- Test command: client vitest HeroBlock / resumeDownload (ask before run)
- Key symbols: downloadCv, downloadResumeExport, isResumeSurface
- TODOs: Optional nginx drop of /resume/markdown; Swarm Board API later; tools rollout after CV
- Summary: Resume UI simplified; MD download removed; Canva Swarm Board mock done; publish gaps = inquiry POST + sitemap

## Durable project facts
- Architecture: Public CV SPA offers PDF download only; markdown export may stay on the API for scripts. Tasks web UI/admin API removed; Telegram todobot + Google Calendar sync + task tables remain.
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only). Resume-cut nginx 404s `POST /api/feedback` while the hero still opens the inquiry modal.
