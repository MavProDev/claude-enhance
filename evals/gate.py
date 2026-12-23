"""Applies the PREREG release rules to one finished held-out eval (stdlib only).

  python3 -I evals/gate.py --root R                the first held-out run
  python3 -I evals/gate.py --root R2 --first R     the one allowed re-run: v2 from R2,
                                                   v1 from R; makes no claims

Everything it judges is pinned: the fixtures must match the sealed manifest, version 1
its hash, and the soft margin and the original prompt's answers come from committed
files. It regrades from the stored replies, refuses incomplete data, and prints counts
and outcomes only. Exit status: 0 pass, 1 fail, 2 no verdict.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402
import seal  # noqa: E402
import stats  # noqa: E402

RUNS, INPUTS, TASK_TIE = 3, 8, 4  # a task fixture is won or lost only by more than 4 of 24
TASKS = ("H-T1", "H-T2")
FIXTURES = tuple(sorted(seal.IDS))
MARGIN_FILE = os.path.join(HERE, "heldout", "SOFT_MARGIN.json")


def arm(runs, grades, variant, expected):
    """One version's results, or None unless every expected run, check and answer is there once."""
    rows, down = {}, {}
    for f in FIXTURES:
        mine = [k for k, r in runs.items() if (r["fixture"], r["variant"]) == (f, variant)]
        if len(mine) != RUNS or any(runs[k]["status"] != "done" for k in mine):
            return None
        rows[f] = []
        for k in mine:
            got = [x for x in grades["assertions"] if x["run"] == k]
            if sorted(x["assertion"] for x in got) != sorted(expected[f]):
                return None
            rows[f] += got
        if f in TASKS:
            got = [x for x in grades["downstream"] if x["run"] in mine]
            if sorted((x["run"], x["input"]) for x in got) != sorted((k, i) for k in mine for i in range(INPUTS)):
                return None
            down[f] = sum(x["passed"] for x in got)
    return {"rows": rows, "down": down}


def passes(a, fixture=None, **want):
    rows = [x for f, xs in a["rows"].items() if fixture in (None, f) for x in xs]
    picked = [x["passed"] for x in rows if all(x[k] == v for k, v in want.items())]
    return sum(picked), len(picked)


def decide(arms, original, usable, soft_margin, claims=True):
    """arms: {"old", "new", "baseline"} from arm(). original: {task: passes of 24}.
    usable: the tasks that passed the sanity checks."""
    new, old = arms["new"], arms["old"]
    if new is None or old is None or (claims and arms.get("baseline") is None) or set(original) != set(TASKS):
        return {"verdict": "none", "why": "incomplete data"}
    hard_ok, hard_n = passes(new, tier="hard", tag="neutral")
    old_hard_ok, _ = passes(old, tier="hard", tag="neutral")
    soft_new, soft_n = passes(new, tier="soft", tag="neutral")
    soft_old, _ = passes(old, tier="soft", tag="neutral")
    total = {"new": sum(new["down"][t] for t in usable), "old": sum(old["down"][t] for t in usable),
             "original": sum(original[t] for t in usable)}
    trials = RUNS * INPUTS * len(usable)
    out = {
        "hard": {"ok": hard_ok == hard_n, "v2_failures": hard_n - hard_ok, "v1_failures": hard_n - old_hard_ok, "of": hard_n},
        "soft": {"ok": not stats.ga_soft_fails(soft_old, soft_new, soft_margin), "v2": soft_new, "v1": soft_old, "of": soft_n, "margin": soft_margin},
        "tasks": dict(total, ok=bool(usable) and not stats.gb_fails(total["new"], total["old"], total["original"], trials),
                      of=trials, left_out=sorted(set(TASKS) - set(usable))),
        "style": {"v2": passes(new, tag="style")[0], "v1": passes(old, tag="style")[0], "of": passes(new, tag="style")[1]},
    }
    if claims:
        for name, rival in (("better_than_v1", old), ("beats_plain_request", arms["baseline"])):
            out[name] = claim(new, rival, usable)
    failed = [k for k in ("hard", "soft", "tasks") if not out[k]["ok"] and not (k == "tasks" and not usable)]
    out["verdict"] = "fail" if failed else "pass" if usable else "none"
    if not usable:
        out["why"] = "no usable task: the owner decides"
    return out


def claim(new, rival, usable):
    w = t = l = 0
    for f in FIXTURES:
        if f in TASKS:
            if f not in usable:
                continue
            gap = new["down"][f] - rival["down"][f]
            gap = 0 if abs(gap) <= TASK_TIE else gap
        else:
            gap = passes(new, f, tag="neutral")[0] - passes(rival, f, tag="neutral")[0]
        w, t, l = w + (gap > 0), t + (gap == 0), l + (gap < 0)
    return {"holds": stats.claim_holds(w, l), "wins": w, "ties": t, "losses": l}


def load(root):
    """(state, grades) after checking that the root judged the pinned files."""
    st = run.State(root)
    if not st.d["runs"]:
        raise SystemExit("no eval in this root")
    if not seal.manifest_matches(st.d["fixtures"]):
        raise SystemExit("fixtures differ from the sealed manifest")
    if run.sha(st.d["skills"].get("old") or "") != run.V1_SHA256:
        raise SystemExit("version 1 is not the pinned file")
    return st, run.compute_grades(st)


def expected_checks(st):
    """Fixture -> names of the checks every run of it must have."""
    blank = {"replies": [], "deliver_turn": None, "prompt": None, "violations": []}
    return {f: [r[0] for r in run.grade_run(st.fixture(f), blank)] for f in FIXTURES}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True)
    p.add_argument("--first", help="root of the first held-out run, when judging the re-run")
    a = p.parse_args()
    sanity, margin = json.loads(run.read(run.SANITY)), json.loads(run.read(MARGIN_FILE))
    if sanity["sealed_commit"] != run.read(os.path.join(HERE, "heldout", "SEALED_COMMIT")).strip():
        raise SystemExit("the sanity run used another version of the held-out set")
    tasks = sanity["tasks"]
    usable = [t for t in TASKS if tasks[t]["S-a"] and tasks[t]["S-b"]]
    st, grades = load(a.root)
    expected = expected_checks(st)
    first, first_grades = load(a.first) if a.first else (st, grades)
    if a.first and first.d["skills"].get("new") == st.d["skills"].get("new"):
        raise SystemExit("the re-run must judge a changed version 2")
    arms = {"new": arm(st.d["runs"], grades, "new", expected),
            "old": arm(first.d["runs"], first_grades, "old", expected),
            "baseline": arm(first.d["runs"], first_grades, "baseline", expected)}
    out = decide(arms, {t: tasks[t]["original"] for t in TASKS}, usable, margin["m"], claims=not a.first)
    out["v2_sha256"] = run.sha(st.d["skills"].get("new") or "")
    print(json.dumps(out, indent=1))
    raise SystemExit({"pass": 0, "fail": 1, "none": 2}[out["verdict"]])


if __name__ == "__main__":
    main()
