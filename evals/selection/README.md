# Skill-selection eval

**Question:** when an agent has a realistic library of skills installed, does adding ROUTR make it pick the right skill more often?

## Method

1. **Library** (`pool.json`): the names and descriptions of 68 real, public skills: Anthropic, Vercel, obra/superpowers, HyperFrames, caveman, the context-engineering pack and others. No `routr-*` skills. Rebuild it from your own install with `python evals/selection/run.py freeze --skills-dir ~/.claude/skills`.
2. **Prompts**: the 26 prompts in [`../routr-router.eval.json`](../routr-router.eval.json) (18 of them boundary pairs such as debug vs ship, QA vs test and perf vs debug), plus 24 held-out prompts in [`heldout.eval.json`](heldout.eval.json). The held-out prompts are vague and terse on purpose, and they were not used to tune the router descriptions. They live here rather than in `evals/` so they don't change the main suite's counts.
3. **Two conditions**, each shown to the model as a skill listing of `name: description` lines, shuffled on every trial:
   - **Without ROUTR**: the library only
   - **With ROUTR**: the library plus the 29 `routr-*` skills in this repo (v2.2.0)
4. The model is asked which **one** skill it would load first, or `none`. Each call runs through `claude -p` with tools, MCP servers, slash commands and the default system prompt turned off.

## Scoring

A pick counts as correct if it is the expected router **or** a child skill that [`skill-registry.md`](../../skills/routr-catalog/references/skill-registry.md) maps to that router. So the run without ROUTR gets full credit for going straight to the right child skill, such as `systematic-debugging` for a bug.

Results are split by whether the right child skill is in the library at all. When it isn't (database, Expo or SEO prompts, for example), the run without ROUTR cannot score, so that subset shows the value of the depth fallbacks rather than better selection.

"Picked a skill the prompt rules out" counts picks that land on a router the prompt's `must_not_load` list excludes, or on one of that router's children.

## Caveats

- The eval simulates the skill listing; it doesn't watch a live agent session. Real agents also see their system prompt, CLAUDE.md and the conversation so far.
- The prompts were written by the ROUTR author. The held-out set reduces tuning bias but doesn't remove it. PRs that add prompts are welcome.
- Each prompt has one expected answer. Some prompts reasonably fit two routers, which lowers both scores a little.

## What the misses show (Sonnet, v2.2.0, December 2026)

- **One pushy description dominates.** Without ROUTR, `brainstorming` (*"You MUST use this before any creative work"*) was picked for 20 of the 56 misses, including landing pages, database columns and an Expo screen.
- **`graphify` and code-understanding prompts.** 6 misses without ROUTR, and 6 of the 7 with it, were `graphify` picked for "how does X work" prompts. That's a reasonable choice the registry doesn't map to `routr-explore`. Counting it as correct would raise both columns.
- **The remaining ROUTR miss** sent "I'm not sure where to start — fix a bug and then commit" to `routr-router` instead of `routr-debug`. That's arguable either way.
- **Perf vs debug.** Without ROUTR, both performance prompts (LCP regression, excess re-renders) went to `systematic-debugging` in every trial: the only picks a prompt explicitly ruled out. With ROUTR they went to `routr-perf`.

## Run it

```bash
claude auth login      # once, so `claude -p` can make calls
python evals/selection/run.py run --model sonnet --trials 2
```

This writes `results.json` (every pick) and `RESULTS.md` (the summary table).
