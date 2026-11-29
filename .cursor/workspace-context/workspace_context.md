# Workspace context

Load **Active task** only at session start (or when resuming). Load **Durable project facts** only when the task needs them. Never dump this whole file plus transcripts into the prompt.

## Active task
- Goal: Resume-first production cut — implemented; PR to main
- Branch: ai/resume-first-to-main
- Relevant files: Makefile, docker-compose.resume*.yml, nginx/locations.resume.conf, nginx/nginx.prod.resume*.conf, client/public/404.html, client/src/utils/publicSurface.ts, docs/operations/deployment.md
- Decisions: Public cut is `/` + PDF/Markdown + robots; closed paths → custom 404 (SPA + nginx). Mongo stays. Hetzner/DNS deferred (#968). Roadmap board; tools unranked in Later.
- Open questions: tool order (move cards to Next); Hetzner SKU + domain
- Next action: merge PR; then #968 when buying the box
- Test command: `make prod-resume-nginx-test`
- Key symbols: VITE_PUBLIC_SURFACE, prod-resume, prod-resume-cloudflare, prod-resume-nginx-test
- TODOs: none for this plan
- Summary: Surface + docs + gitignore done. #966/#967 Done; #968 Now open. Project 5: 18 Later tools. Same commit already on `origin/dev`.

## Durable project facts
- Architecture:
- Conventions: Production tool rollout is tracked on GitHub Issues and a Project board, not a second list in the handbook.
- Known pitfalls: `main` rulesets require checks `gitleaks` and `dev-source-branch`; those Actions workflows can be `disabled_manually` and then block merges. Repo has `allow_merge_commit: false` (squash/rebase only).
