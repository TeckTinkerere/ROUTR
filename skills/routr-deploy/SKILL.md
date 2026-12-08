---
name: routr-deploy
description: "Deploy to Vercel, preview environments, or app stores. Use when: deploy, go live, preview URL, production release, EAS submit, TestFlight; deploy-then-verify requests start here. Not for: writing the code (→ routr-ship); QA of an already-live site (→ routr-qa)."
---

# routr-deploy

**Goal:** safe deploy with working preview/production URL.

## When to activate

- Deploy, go live, preview URL, production release, push to Vercel
- Mobile EAS build/submit

## Do not activate

- Writing the code or fix itself → `routr-ship`
- Post-deploy browser QA → `routr-qa`

## Core rule

**Never deploy without the pre-deploy gate passing — tests, build, env vars, migrations.**

## 0. Bootstrap

| Skill | When |
|-------|------|
| `deploy-to-vercel` | Vercel (default Next.js) |
| `vercel-cli-with-tokens` | CI token auth |
| `vercel-optimize` | Post-deploy tuning |
| `finishing-a-development-branch` | Merge vs PR |
| `expo-deployment` | Mobile EAS |

## 1. Pre-deploy gate

- [ ] Tests pass (`routr-test`)
- [ ] `npm run build` succeeds
- [ ] Env vars documented
- [ ] Migrations if needed (`routr-database`)

## 2. Deploy

Read `deploy-to-vercel`; capture preview URL; smoke-test.

Preview is the default target. Production deploys, alias promotion and store submission (EAS submit, TestFlight) go out only after the user approves that release in this conversation: name the target, project and commit before asking.

## 3. Post-deploy

- `vercel-optimize` for cost/CWV
- Frontend regression → `routr-qa` on preview URL

## Output format

```markdown
## Deploy report
**Target:** preview / production
**URL:** …
**Pre-deploy gate:** tests / build / env vars / migrations — pass/fail
**Verified:** smoke-tested yes/no
```

## Handoff

- Deploy broke prod → `routr-debug`
- Browser verification → `routr-qa`

## References

- [boundaries](./references/boundaries.md)

## Anti-patterns

- Deploy without build check
- Force-push main to fix deploy
- Promoting to production because the preview looked fine, without the user's go-ahead
- Skipping env var parity preview ↔ production
