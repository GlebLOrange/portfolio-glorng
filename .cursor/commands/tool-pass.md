# Tool pass (one slug)

Clean and deslop one tool page. Do **not** enable that tool on production.

User request (after the command):

```text
$ARGUMENTS
```

Treat `$ARGUMENTS` as **one** slug (first word only). Empty or unknown: print the inventory below and stop. Do not guess.

## Inventory (pass order)

1. `calculator` — `/calculator`
2. `password-generator` — `/password-generator`
3. `qr-generator` — `/qr-generator`
4. `weather` — `/weather`
5. `url-shortener` — `/shortener`
6. `recipes` — `/recipes`
7. `news` — `/news` and news admin pages
8. Signed-in tools: `expenses`, `file-share`, `email`, `data-extract`, `health-checker`, `ai-chat`
9. Admin ops: `feedback`, `audit`, `app-logs`, `search`, `news-sources`, `db-maintenance`

## Rules

- Work from the **repo root** only.
- Scope: that slug's page, `*Panel`, related composables, and tests. Do not restyle unrelated tools.
- Keep behavior. Local/dev stays the full site. Do **not** change `VITE_PUBLIC_SURFACE`, Compose, or production flags.
- Do **not** commit, push, or open a PR unless the user already asked in this chat.
- `/template-chart` is a URL-only mock — skip it.

## Pass

1. Read [`CODING_STANDARDS.md`](../../CODING_STANDARDS.md), [`.cursor/skills/vue/SKILL.md`](../skills/vue/SKILL.md), and [`.cursor/skills/client-ui/SKILL.md`](../skills/client-ui/SKILL.md).
2. Clean page chrome: `PageShell` + one [`ItemCard`](../../client/src/components/tools/ItemCard.vue) size from [`docs/guide/frontend.md`](../../docs/guide/frontend.md) (`sm` calculator, `md` password generator, `lg` QR and send-email, `full` list tools). Drop a redundant `ToolLayout` when the card already owns width.
3. Deslop: extra comments, one-off helpers, mixed card wrappers, unused branches. Reuse `BaseInput`, `FilterBar`, `useApiAction`, and other existing primitives.
4. Keep the workbench in the existing `*Panel` under `client/src/components/tools/` when one exists.
5. Browser-check the tool page on the local full site. Confirm `/` is unchanged.
6. Stop. Do not start the next slug. Do not enable the tool on production.
