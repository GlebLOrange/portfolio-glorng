# First-visitor QA

Durable notes for the public portfolio surface. Historical round 1 / round 2 screenshot evidence was removed; contact regression lives in Playwright.

## Intentional product decisions

| Decision | Expected public behavior | Source |
| -------- | ------------------------ | ------ |
| Pricing page is intentionally absent | `/pricing` displays the app's not-found page; hiring is discussed through inquiry | [intentional-gaps.md](intentional-gaps.md), [security reference](../../docs/reference/security.md) |
| Terms page is intentionally absent | `/terms` displays the app's not-found page; this portfolio is not a packaged product | [intentional-gaps.md](intentional-gaps.md), [security reference](../../docs/reference/security.md) |
| Public signup is intentionally disabled | Operator accounts are provisioned by the owner; public registration returns 403 | [intentional-gaps.md](intentional-gaps.md), [security reference](../../docs/reference/security.md) |

Do not file these as bugs or add public routes/signup without a product decision.

## Regression

From `client/`, run:

```bash
npm run e2e -- e2e/contact-journey.spec.ts
```

That suite covers the contact / inquiry journey and attaches a current mobile dialog capture. Tests intentionally do not submit inquiries.
