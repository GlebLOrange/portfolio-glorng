# Maintain (repo preflight checklist)

Run this preflight checklist before maintenance work or releasing changes. Keep it repo-local and deterministic; do **not** invent ad-hoc shell automation. Fleet backups, cross-repo auditing, and log/service maintenance belong in `swarm-board` (`/ops`).

User request (after the command):

```text
$ARGUMENTS
```

## Rules

- Work from the **repo root** only.
- Do **not** commit, push, or open a PR unless the user explicitly asked in this chat.
- Do **not** launch cloud/remote agents or upload repository source.
- Stop and report if a hard step fails (fetch/auth error or unexplained red CI).

## Ordered steps

### 1. Git freshness

```bash
git fetch origin
git status -sb
git rev-list --left-right --count HEAD...origin/HEAD
gh pr list --state open --label dependencies --limit 10
```

Report how far behind/ahead of the remote default branch (`origin/dev` or `origin/main`) this checkout is, plus any open Dependabot PRs. Do **not** auto-merge.

### 2. CI status

If on a PR branch:

```bash
gh pr checks
```

Otherwise summarize the latest Actions run on the current branch and call out any failing checks.

### 3. Local code & security review

If there are uncommitted changes or an open PR with code delta: run local lint/typecheck and security review checks on that diff. If there is no code delta: skip and note "no code delta".

### 4. Repo-specific hygiene & drift

Check the repository's `AGENTS.md` for repo-specific checks (for example docs build/freshness, schema validation, or `config` `sync-repo.sh --check` drift).

For fleet-wide backups (`~/projects/db`), service health, log inspection, or catalog drift audits, switch to `swarm-board` and use its `/ops` workflow rather than running cross-repo ops from an app checkout.

## Final message

```text
## Maintain result
- Updated: …
- CI: …
- Review/security: ran | skipped (no code delta)
- Hygiene/drift: …
- Notes: …
```
