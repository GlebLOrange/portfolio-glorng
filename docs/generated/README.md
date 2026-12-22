# Generated documentation

Files in this directory are produced by [`scripts/generate_docs.py`](../../scripts/generate_docs.py).

```bash
make docs-generate
```

Do not edit these files by hand. [Docs Pages](../../.github/workflows/docs-pages.yml) regenerates them when publishing from `main`, and [`ci-extended.yml`](../../.github/workflows/ci-extended.yml) provides a reusable drift check.

| File | Source |
|------|--------|
| `../public/openapi.json` | FastAPI `create_app().openapi()` (served at `/openapi.json`) |
| `api-endpoints.md` | OpenAPI paths table |
| `architecture-inventory.md` | `PLATFORM_SERVICES` + Compose service names |
