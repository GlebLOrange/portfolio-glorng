# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Tighten public CV UI (contrast, focus, scan order); keep slate + #d97724
- Branch: dev (plan only, no ai/ branch yet)
- Relevant files: client/src/styles/main.css, client/src/components/layout/NavBar.vue, client/src/components/layout/NavMobileMenu.vue, client/src/pages/PortfolioPage.vue, client/src/pages/ProfilePage.vue, client/src/pages/LoginPage.vue, client/src/pages/ToolsPage.vue, client/src/components/feedback/FeedbackModal.vue, client/src/components/resume/CaseStudies.vue, client/src/components/resume/ExperienceList.vue
- Decisions: ProfilePage is a CV twin (own downloadCv). Pin header via NavBar disabled@47 only. Reuse setPageInert. Do not edit useScrollDirection, ScrollControls, or NavSection. News stays in FooterBar. Chip/link CSS is unindexed
- Open questions: none — waiting to implement
- Next action: implement after the user confirms the plan
- Test command: ask before useScrollDirection.test.ts (composable unchanged)
- Key symbols: downloadCv, setPageInert, disabled@47, FeedbackModal, CaseStudies, isResumeSurface
- TODOs: none until asked
- Summary: 08.12.2026 Gortex edit order filed; no code changes yet

## Durable project facts
- Architecture: Public CV download is PDF only — no `/api/resume/markdown`. Tasks web UI/admin API removed; Telegram todobot + Google Calendar sync + task tables remain.
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only). Resume-cut nginx 404s `POST /api/feedback` while the hero still opens the inquiry modal.
