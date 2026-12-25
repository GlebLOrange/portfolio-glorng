# Agent context bus

Short durable notes shared by Cursor, Claude, and Antigravity. Newest first. No secrets.

Agents: open this file when a task needs prior decisions. Session-start only names this path; it does not inject the body.

## Notes

- 25.12.2026: Ecosystem boundaries locked ([ADR 0003](adr/0003-ecosystem-boundaries-cv-and-demo-tools.md)): `portfolio-glorng` is public CV + curated demo tools only. Do not add admin ops, audit/log viewers, DB backup orchestration, or personal bot/expense features here — those belong in `swarm-board` backed by `config/catalog/`. Demo-tool visibility is governed by `config/catalog/portfolio-tools.yaml` via `swarm-board` `/api/public/*`.
- 23.12.2026: Public production stays resume-only (`make prod-resume` / `VITE_PUBLIC_SURFACE=resume`). Local/dev keeps the full site. Re-open tools one slug at a time after `/tool-pass`.
