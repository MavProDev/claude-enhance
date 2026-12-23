"""Applies the PREREG release rules to one finished held-out eval (stdlib only).

  python3 -I evals/gate.py --root R --soft-margin M [--exclude ID ...]

It refuses to decide on incomplete data, and prints counts and outcomes only.
Exit status: 0 pass, 1 fail, 2 incomplete.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stats  # noqa: E402

RUNS, INPUTS, TASK_TIE = 3, 8, 4  # a task fixture is won or lost only by more than 4 of 24
ARMS = ("old", "new", "baseline")


def decide(state, grades, soft_margin, exclude=()):
    runs = state["runs"]
    kinds = {}
    for r in runs.values():
        kinds.setdefault(r["fixture"], set()).add(r["variant"])
    fixtures = sorted(f for f in kinds)
    tasks = [f for f in fixtures if "original" in kinds[f]]
    missing = []
    for f in fixtures:
        for v in ARMS + (("original",) if f in tasks else ()):
            done = [r for r in runs.values() if (r["fixture"], r["variant"], r["status"]) == (f, v, "done")]
            if len(done) < RUNS:
                missing.append((f, v))
    down = {}
    for x in grades["downstream"]:
        r = runs[x["run"]]
        down.setdefault((r["fixture"], r["variant"]), []).append(x["passed"])
    missing += [(f, v) for f in tasks for v in ARMS + ("original",) if len(down.get((f, v), [])) != RUNS * INPUTS]
    if missing or len(fixtures) != 8 or len(tasks) != 2:
        return {"complete": False, "missing": len(missing)}

    rows = [r for r in grades["assertions"] if r["tag"] != "feature"]
    pick = lambda v, **kw: [r["passed"] for r in rows if r["variant"] == v and all(r[k] == x for k, x in kw.items())]
    hard = pick("new", tier="hard", tag="neutral")
    soft_old, soft_new = pick("old", tier="soft"), pick("new", tier="soft")
    used = [t for t in tasks if t not in exclude]
    total = {v: sum(sum(down[(t, v)]) for t in used) for v in ARMS + ("original",)}
    trials = RUNS * INPUTS * len(used)
    out = {
        "complete": True,
        "ga_hard": hard.count(False) == 0,
        "ga_hard_failures": hard.count(False),
        "ga_soft": not stats.ga_soft_fails(sum(soft_old), sum(soft_new), soft_margin),
        "soft": {"old": sum(soft_old), "new": sum(soft_new), "of": len(soft_new)},
        "gb": None if not used else not stats.gb_fails(total["new"], total["old"], total["original"], trials),
        "downstream": dict(total, of=trials),
    }
    for rival, claim in (("old", "better_than_v1"), ("baseline", "beats_plain_request")):
        w = t = l = 0
        for f in fixtures:
            if f in exclude:
                continue
            if f in tasks:
                gap = sum(down[(f, "new")]) - sum(down[(f, rival)])
                gap = 0 if abs(gap) <= TASK_TIE else gap
            else:
                score = lambda v: sum(r["passed"] for r in rows if (r["fixture"], r["variant"], r["tag"]) == (f, v, "neutral"))
                gap = score("new") - score(rival)
            w, t, l = w + (gap > 0), t + (gap == 0), l + (gap < 0)
        out[claim] = {"holds": stats.claim_holds(w, l), "wins": w, "ties": t, "losses": l}
    out["pass"] = out["ga_hard"] and out["ga_soft"] and out["gb"] is not False
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True)
    p.add_argument("--soft-margin", type=int, required=True)
    p.add_argument("--exclude", nargs="*", default=[])
    a = p.parse_args()
    load = lambda name: json.load(open(os.path.join(a.root, name), encoding="utf-8"))
    out = decide(load("state.json"), load("grades.json"), a.soft_margin, a.exclude)
    print(json.dumps(out, indent=1))
    raise SystemExit(2 if not out["complete"] else 0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
