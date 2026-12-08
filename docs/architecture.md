# Architecture

## Problem

Installing dozens of agent skills creates **discovery noise**: the model picks the wrong skill, loads too many at once, or skips the right workflow order. When child skills are missing, thin routers feel weak.

## Solution

**ROUTR v2** uses standardized `routr-*` router skills that:

1. Match a **situation** (debug, ship, frontend, motion, …)
2. **Order** child skills to read (canonical names from registry)
3. **Skip** irrelevant skills explicitly
4. **Fallback** via `routr-depth-*` or `references/fallback.md` when children missing
5. Point to **`routr-catalog`** for install bundles and aliases

Routers route. They do not replace child skills — but they stay useful without them.

## Layers

```
┌─────────────────────────────────────────────────────────────┐
│  routr-router             Meta: pick a situation            │
├─────────────────────────────────────────────────────────────┤
│  routr-* routers          debug | ship | frontend | …       │
│  routr-depth-*            Fallback when child missing       │
├─────────────────────────────────────────────────────────────┤
│  routr-catalog            Registry, bundles, resolution     │
├─────────────────────────────────────────────────────────────┤
│  Child skills             frontend-design, systematic-debug │
│  (installed separately)   ai-sdk, symdex, lean-ctx, …      │
└─────────────────────────────────────────────────────────────┘
```

## Two-layer model

| Layer | Role | Example |
|-------|------|---------|
| ROUTR routers | Situation → ordered children + core rules | `routr-debug` |
| Child skills | Domain depth | `systematic-debugging`, `frontend-design` |
| Depth fallbacks | Minimum expertise if child not installed | `routr-depth-debug` |

**ROUTR without child bundles feels weak** — install `routr-bundle-core` / `routr-bundle-frontend` from [skill-registry.md](../skills/routr-catalog/references/skill-registry.md).

## Product specification reconciliation

`routr-spec` owns **current product reality, historical drift, and the living specification**. `routr-plan` owns intended future work; `routr-explore` explains the codebase. The word "PRD" does not decide between them: an as-built PRD reconstructed from an existing product belongs to `routr-spec`.

The router sits above evidence sources:

```text
Original intent (PRD / requirements / ADRs / docs)
                         │
                    routr-spec
                         │
          ┌──────────────┴────────────────┐
          │                               │
 Source reality                    Shipped/runtime reality
 code + tests + Git                 REA when justified
          └──────────────┬────────────────┘
                  Current product model
                         │
              Baseline ↔ current reconciliation
                         │
       Current spec + drift report + product changelog
```

For a normal source repository, `symdex-code-search` and `lean-ctx` help locate relevant behavior without a whole-codebase walkthrough. The local fallback uses ordinary source search, targeted reads, tests and Git history when those helpers are missing. No new depth skill or runtime is required.

`reverse-engineer-anything` is an optional child from `morluto/rea`, not a domain selector. Load it only when a claim depends on a shipped binary/package, decompilation, passive/runtime evidence, version comparison, browser/application behavior, or behavior not established by available source. Skip it for complete source-repository architecture analysis, including requests phrased as "reverse engineer my app" when source is sufficient. Low-level artifact analysis without a specification deliverable stays with REA directly.

REA's skill instructions and its MCP/tool registration are separate. ROUTR delegates connection/recovery to REA's own skill rather than embedding setup instructions or silently installing engines. An unavailable REA path leaves only its dependent claims unverified; source-based reconciliation can continue.

The evidence contract distinguishes **OBSERVED FACT**, **INFERRED INTENT**, and **UNKNOWN**. Code can show what changed; Git can show when; a commit explanation, PR, issue or ADR may establish why. A plausible implementation rationale is never recorded as confirmed intent. A current source claim also does not establish that the same behavior is deployed.

Use an existing specification directory when it has equivalent roles; otherwise default to `.product-spec/`:

| Artifact | Role |
|----------|------|
| `BASELINE.md` | Original intent snapshot and provenance, preserved across updates |
| `CURRENT.md` | As-built product behavior and contracts, with evidence and uncertainty |
| `DRIFT.md` | Deterministic baseline-versus-current reconciliation |
| `PRODUCT_CHANGELOG.md` | Product evolution and unresolved intent, separate from the release changelog |
| `ledger.json` | Stable requirement identities, states, statuses, evidence and reason provenance |
| `manifest.json` | Schema version, baseline provenance and reconciliation checkpoints |

The first run establishes coverage. Later runs use `last_reconciled_commit..HEAD`, map changed files to product areas and requirement evidence, and revalidate affected areas plus any wider assumptions they invalidate. Missing history, changed baselines or runtime inputs require an explicit coverage decision; they never justify silently declaring the whole product current. A deliberate full reconciliation remains available. The [router workflow](../skills/routr-spec/references/workflow.md) defines the detailed process and links the artifact contract.

Reconciliation edits only requested specification artifacts. Missing requirements become drift, and implementation is a separate handoff when requested. Baseline text is not rewritten to erase the discrepancy.

## Frontend stack

| Router | Scope |
|--------|--------|
| `routr-frontend` | Layout, typography, components, design system |
| `routr-motion` | Framer Motion, scroll, micro-interactions |

## Video stack (v2)

Single entry: `routr-video`. It routes on two axes:

- **Workflow** — owns the deliverable end to end (`brag`, `product-launch-video`, `pr-to-video`, `website-to-video`, `faceless-explainer`, `motion-graphics`, `music-to-video`, `talking-head-recut`, `embedded-captions`, `slideshow`, `general-video`, or a Remotion project). Exactly one per task.
- **Capability layer** — pulled in mid-flight, never owns the task (`media-use`, `hyperframes-core`, `hyperframes-animation`, `hyperframes-keyframes`, `hyperframes-creative`, `hyperframes-registry`). Several per task is normal.

References: `launch.md`, `product-marketing.md`, `data-video.md`, `remotion.md`, `hyperframes.md`, `media.md`, plus the standard fallback/gotchas/examples/boundaries set. Old `video-*-playbook` folders were removed in v2.

## Naming

All ROUTR-owned skills use `routr-` prefix. See [naming.md](naming.md). Old `*-playbook` names were removed in v2 (see the rename map).

## Progressive disclosure

Top routers include `references/` (workflow, fallback, gotchas, examples, boundaries). Keep `SKILL.md` ≤150 lines.

## Quality loop

Two mechanical gates run before release, both callable from CI:

**Validator** (`scripts/validate-skills.sh`), 13 checks:

1. Frontmatter `name:` matches folder name
2. Router description contains `Use when:`
3. Every backticked child-skill reference resolves to a `skill-registry.md` row (canonical name or alias)
4. No duplicate canonical rows in the registry
5. Every situational router is listed in `routr-router`'s decision tree and `resolution.md`'s precedence list
6. Description ≤ 320 chars (FAIL), > 280 chars (WARN)
7. Situational routers include `Not for:` (FAIL); depth/catalog skills exempt
8. `SKILL.md` ≤ 150 lines for routers, ≤ 200 lines for `routr-depth-*` (FAIL)
9. Every relative markdown link under `skills/**.md` resolves to a real file (FAIL)
10. Every `evals/*.eval.json` parses, and every `expected_router`/`expected_chain`/`must_not_load` entry names an existing `skills/routr-*` folder (FAIL)
11. Every situational router has at least one eval prompt as `expected_router` somewhere in `evals/` (WARN)
12. `routes.json` parses; every router it names exists and every situational router has an entry; chains <= `max_chain`; companion `section` anchors resolve to a heading (FAIL); handoff targets appear in the router's `## Handoff` section (WARN)
13. `.plugin/plugin.json`, `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` parse with their required fields; the marketplace's `routr` entry uses source `./`; both manifest versions match the latest released `CHANGELOG.md` heading (FAIL)

**Eval runner** (`scripts/run-evals.py`, stdlib only): builds the router menu from each `SKILL.md` frontmatter, then scores every prompt in `evals/`.

- `--mode static` (default): offline, deterministic — a lexical scorer over `Use when:` triggers minus `Not for:` phrases. A smoke test for description overlap, no model call.
- `--mode claude`: shells out to `claude -p --model <model>` with the router menu + prompt, asks for a route plan on one line (`routr-a > routr-b`), takes the first item as the router, scores against `expected_router` (or any `acceptable_routers`).
- `--mode predictions`: scores a predictions file; values may be a router name or `{"router", "chain"}`.
- `--mode host`: runs a real, signed-in Claude Code session per prompt and records which ROUTR skills it invokes (see [Host mode](#host-mode)).
- Chain metrics over prompts with `expected_chain`: exact-match and prefix-match (first two steps).
- Reports accuracy per file, per-boundary failures, and `must_not_load` violations. `--json` for machine output; non-zero exit under `--min-accuracy` gates CI.

### Host mode

`--mode claude` shows the model a clean menu of routers. A real session instead sees every installed skill, so routing has to survive a crowded list. `--mode host` measures that.

Per prompt it starts a fresh `claude -p --output-format stream-json --verbose` session in a temp sandbox whose `.claude/skills/` holds copies of the repo's `routr-*` skills. The session is limited to the Skill tool (`--tools Skill`), with MCP servers (`--strict-mcp-config`) and hooks disabled, so it cannot change anything. The runner reads the stream for the init event (how many skills the agent could see) and the Skill tool calls (which it invoked, in order). The first situational router invoked is the router; the situational routers in order are the chain. If `routr-router` came first, the prompt is counted as routed via the router.

- `--host-env isolated` (default) loads only the sandbox's skills plus Claude Code's bundled ones. `--host-env user` also loads your installed `~/.claude` skills.
- `--noise-dir DIR` copies the non-`routr-*` skill folders from `DIR` into the sandbox, for a crowded list you can reproduce.
- The report adds: skills visible to the agent (min/max), prompts where no ROUTR skill was invoked, prompts routed via `routr-router`, and the other skills invoked instead.
- It needs a signed-in `claude` CLI and runs one real session per prompt, so it costs tokens and time. A signed-out CLI fails the preflight with exit 2. No host-mode results are published yet.

The runner itself is tested offline: `python -m unittest discover -s scripts/tests -v` drives `scripts/tests/fake_claude.py`, a fake CLI that emits stream-json, and CI runs it.

Evals in `evals/` now cover every situational router (one `*.eval.json` file per router, plus `routr-router` for cross-cutting chain tests) — not just the original three.

## Multi-route planning

One router is active at a time, but the agent plans the whole route (max 3 steps) upfront and re-routes at each handoff. Chains, companion pairings and handoff targets are defined in `skills/routr-catalog/references/routes.json`. User-facing explanation and worked examples: [routing.md](routing.md).

## Compatibility

Works anywhere the [Agent Skills](https://skills.sh) format is supported: Cursor, Claude Code, Codex, Kiro, OpenCode, Windsurf, and 70+ agents via `npx skills@1.7.4 add`.

## Authoring new routers

See [authoring.md](authoring.md):

1. Name: `routr-{domain}`
2. Register in `routr-router`
3. Add row to `skill-registry.md`
4. Add `references/` if overlaps siblings
