"""Skill-selection eval: does Claude pick the right skill, with and without ROUTR?

Simulates the skill listing an agent sees (name + description for every installed
skill) and asks the model which ONE skill it would load for a prompt.

  baseline : listing = a realistic library of public skills (no routr-*)
  routr    : same library + every routr-* skill from this repo

A pick is correct when it is the expected router, or a child skill that the
registry (skills/routr-catalog/references/skill-registry.md) maps to that router.
So the baseline gets full credit for picking the right child skill directly.

Usage:
  python evals/selection/run.py freeze --skills-dir ~/.claude/skills   # rebuild pool.json
  python evals/selection/run.py run --model sonnet --trials 2           # run + write results
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
POOL = HERE / "pool.json"
REGISTRY = REPO / "skills" / "routr-catalog" / "references" / "skill-registry.md"
EVAL_FILES = [REPO / "evals" / "routr-router.eval.json", HERE / "heldout.eval.json"]

# Private or personal skills that must never be published in pool.json.
EXCLUDE = {"hackathon-judge", "hackathon-judge-classic", "senior-saad-skill", "senior-saad", "skill-template"}

SYSTEM = (
    "You are a coding agent deciding which installed skill to load before starting a task. "
    "You will get the list of installed skills (name: description) and the user's request. "
    "Pick the ONE skill you would load first, or none if no skill fits. "
    'Reply with only JSON: {"skill": "<exact skill name or none>"}'
)


def frontmatter(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return None
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict) or not data.get("name") or not data.get("description"):
        return None
    return {"name": str(data["name"]), "description": " ".join(str(data["description"]).split())}


def freeze(skills_dir: Path) -> None:
    pool = []
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        fm = frontmatter(skill_md)
        if not fm or fm["name"].startswith("routr-") or fm["name"] in EXCLUDE:
            continue
        pool.append(fm)
    POOL.write_text(json.dumps(pool, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(pool)} skills to {POOL}")


def routr_skills() -> list[dict]:
    return [fm for p in sorted((REPO / "skills").glob("routr-*/SKILL.md")) if (fm := frontmatter(p))]


def router_children() -> dict[str, set[str]]:
    """router -> child skill names (canonical + aliases), from the registry tables."""
    children: dict[str, set[str]] = {}
    for line in REGISTRY.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("`"):
            continue
        names = {cells[0].strip("`")} | {a.strip() for a in cells[1].split(",") if a.strip() not in ("", "—")}
        for router in re.findall(r"routr-[a-z-]+", cells[4]):
            children.setdefault(router, set()).update(names)
    return children


def load_cases() -> list[dict]:
    cases = []
    for f in EVAL_FILES:
        for p in json.loads(f.read_text(encoding="utf-8"))["prompts"]:
            cases.append({**p, "set": "heldout" if f.parent == HERE else "router-eval"})
    return cases


def ask(model: str, listing: list[dict], prompt: str, seed: int) -> str:
    rows = listing[:]
    random.Random(seed).shuffle(rows)
    skills = "\n".join(f"- {s['name']}: {s['description']}" for s in rows)
    user = f"Installed skills:\n{skills}\n\nUser request: {prompt}"
    with tempfile.TemporaryDirectory() as cwd:
        out = subprocess.run(
            ["claude", "-p", "--model", model, "--system-prompt", SYSTEM, "--tools", "",
             "--disable-slash-commands", "--strict-mcp-config", "--setting-sources", "project",
             "--no-session-persistence", "--output-format", "json"],
            input=user, capture_output=True, text=True, encoding="utf-8", cwd=cwd, timeout=300,
        )
    try:
        result = json.loads(out.stdout)["result"]
        return json.loads(re.search(r"\{.*\}", result, re.S).group(0))["skill"].strip()
    except Exception:
        return f"ERROR: {(out.stdout or out.stderr)[:200]}"


def score(case: dict, pick: str, children: dict[str, set[str]], condition: str) -> dict:
    exp = case["expected_router"]
    ok_children = children.get(exp, set())
    if condition == "routr":
        correct = pick == exp or pick in ok_children
    else:
        correct = pick in ok_children
    forbidden = set()
    for r in case.get("must_not_load", []):
        forbidden |= {r} | children.get(r, set())
    forbidden -= ok_children | {exp}
    return {"correct": correct, "forbidden": pick in forbidden}


def run(model: str, trials: int, workers: int) -> None:
    pool = json.loads(POOL.read_text(encoding="utf-8"))
    pool_names = {s["name"] for s in pool}
    routr = routr_skills()
    children = router_children()
    cases = load_cases()
    listings = {"baseline": pool, "routr": pool + routr}

    jobs = [(c_i, cond, t) for c_i in range(len(cases)) for cond in listings for t in range(trials)]
    rows = []
    with cf.ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(ask, model, listings[cond], cases[c_i]["prompt"], 1000 * t + c_i): (c_i, cond, t)
                for c_i, cond, t in jobs}
        for n, fut in enumerate(cf.as_completed(futs), 1):
            c_i, cond, t = futs[fut]
            case, pick = cases[c_i], fut.result()
            covered = bool(children.get(case["expected_router"], set()) & pool_names)
            rows.append({"prompt": case["prompt"], "set": case["set"], "boundary": "boundary" in case,
                         "expected": case["expected_router"], "covered_by_pool": covered,
                         "condition": cond, "trial": t, "pick": pick, **score(case, pick, children, cond)})
            print(f"[{n}/{len(jobs)}] {cond:8} {'OK ' if rows[-1]['correct'] else 'MISS'} {pick:28} <- {case['prompt'][:60]}",
                  flush=True)

    out = {"model": model, "trials": trials, "pool_size": len(pool), "routr_size": len(routr), "rows": rows}
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    (HERE / "RESULTS.md").write_text(report(out), encoding="utf-8")
    print(report(out))


def report(out: dict) -> str:
    rows = out["rows"]

    def rate(cond: str, pred) -> str:
        sel = [r for r in rows if r["condition"] == cond and pred(r)]
        if not sel:
            return "—"
        return f"{100 * sum(r['correct'] for r in sel) / len(sel):.0f}% ({sum(r['correct'] for r in sel)}/{len(sel)})"

    def bad(cond: str) -> str:
        sel = [r for r in rows if r["condition"] == cond]
        return f"{sum(r['forbidden'] for r in sel)}/{len(sel)}"

    subsets = [
        ("All prompts", lambda r: True),
        ("Right child skill is installed", lambda r: r["covered_by_pool"]),
        ("Right child skill is NOT installed", lambda r: not r["covered_by_pool"]),
        ("Boundary pairs (debug vs ship, qa vs test…)", lambda r: r["boundary"]),
        ("Held-out prompts", lambda r: r["set"] == "heldout"),
    ]
    lines = [
        "# Skill-selection eval",
        "",
        f"Model `{out['model']}`, {out['trials']} trial(s) per prompt, listing order shuffled per trial.",
        f"Library: {out['pool_size']} public skills; ROUTR adds {out['routr_size']} `routr-*` skills.",
        "",
        "| Subset | Without ROUTR | With ROUTR |",
        "|---|---|---|",
    ]
    lines += [f"| {name} | {rate('baseline', p)} | {rate('routr', p)} |" for name, p in subsets]
    lines += [
        f"| Picked a skill the prompt rules out | {bad('baseline')} | {bad('routr')} |",
        "",
        "A pick is correct if it is the expected router or a child skill the registry maps to it, so the",
        "baseline gets credit for choosing the right child directly. Reproduce with",
        "`python evals/selection/run.py run`. Method and caveats: [README.md](README.md).",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze")
    f.add_argument("--skills-dir", type=Path, default=Path.home() / ".claude" / "skills")
    r = sub.add_parser("run")
    r.add_argument("--model", default="sonnet")
    r.add_argument("--trials", type=int, default=2)
    r.add_argument("--workers", type=int, default=6)
    rp = sub.add_parser("report")
    a = ap.parse_args()
    if a.cmd == "freeze":
        freeze(a.skills_dir.expanduser())
    elif a.cmd == "run":
        run(a.model, a.trials, a.workers)
    else:
        print(report(json.loads((HERE / "results.json").read_text(encoding="utf-8"))))


if __name__ == "__main__":
    sys.exit(main())
