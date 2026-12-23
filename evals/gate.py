"""Applies the PREREG release rules to one finished held-out eval (stdlib only).

  python3 -I evals/gate.py --root R                the first held-out run
  python3 -I evals/gate.py --root R2 --first R     the one allowed re-run: v2 from R2,
                                                   v1 from R; makes no claims

Everything it judges is pinned: the fixtures must match the sealed manifest, version 1
its hash, the grading code the version both roots were run with, and every held-out
prep must be in RUNS.log. The soft margin and the original prompt's answers come from
committed files. It regrades from the stored replies, refuses incomplete data, prints
counts and outcomes only, writes evals/results/gate.json and logs its verdict.

Exit status: 0 pass; 1 fail; 2 no verdict; 3 pass, but the owner must decide first.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import records  # noqa: E402
import run  # noqa: E402
import seal  # noqa: E402
import stats  # noqa: E402

RUNS, INPUTS, TASK_TIE = run.RUNS, 8, 4  # a task fixture is won or lost only by more than 4 of 24
TASKS = ("H-T1", "H-T2")
FIXTURES = tuple(sorted(seal.IDS))
MARGIN_FILE = os.path.join(HERE, "heldout", "SOFT_MARGIN.json")
RESULT = os.path.join(HERE, "results", "gate.json")
EXIT = {"pass": 0, "fail": 1, "none": 2, "repeat needed": 2, "owner decides": 3}


def arm(runs, grades, variant, expected, root=""):
    """One version's planned runs, or None unless every expected run, check and answer is there once."""
    rows, down = {}, {}
    for f in FIXTURES:
        mine = [k for k, r in runs.items() if (r["fixture"], r["variant"], r["confirm"]) == (f, variant, False)]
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
    return {"rows": rows, "down": down, "ambiguous": sorted((root, k, run.sha(r["replies"][r["deliver_turn"] - 1])) for k, r in runs.items()
                                                                if r["variant"] == variant and r["ambiguous"])}


def repeats(runs, grades, expected):
    """{fixture: rows} for version 2's finished confirmation runs; None for a fixture whose set is incomplete."""
    out = {}
    for f in {r["fixture"] for r in runs.values() if r["confirm"]}:
        mine = [k for k, r in runs.items() if r["confirm"] and r["fixture"] == f]
        rows = [x for x in grades["assertions"] if x["run"] in mine]
        whole = len(mine) == RUNS and all(runs[k]["status"] == "done" for k in mine) and len(rows) == RUNS * len(expected[f])
        out[f] = rows if whole else None
    return out


def passes(a, fixture=None, **want):
    rows = [x for f, xs in a["rows"].items() if fixture in (None, f) for x in xs]
    picked = [x["passed"] for x in rows if all(x[k] == v for k, v in want.items())]
    return sum(picked), len(picked)


def hard_rule(old, new, again, removed=()):
    """(blocking, pending, one-off, extra) counts of hard checks, each a (fixture, check) pair.

    v1 passed it in all 3 runs: v2 failing 2 or 3 of its 3 is blocked at once; one
    failure asks for 3 more v2 rewrites of that fixture, and a second failure blocks.
    v1 failed it too: v2 is blocked if it fails in at least 2 more runs than v1.
    extra: other hard checks that failed for the first time during the repeats.
    """
    rows = [x for a in (old, new) for xs in a["rows"].values() for x in xs]
    flagged = run.hard_flags(rows, removed)
    blocking = pending = one_off = 0
    for (f, check), n in flagged.items():
        if n >= 2:
            blocking += 1
        elif again.get(f) is None:
            pending += 1
        elif any(x["assertion"] == check and not x["passed"] for x in again[f]):
            blocking += 1
        else:
            one_off += 1
    fails = lambda a, f, c: sum(x["assertion"] == c and not x["passed"] for x in a["rows"][f])
    for f, check in {(x["fixture"], x["assertion"]) for x in rows if (x["tier"], x["tag"]) == ("hard", "neutral")} - set(removed):
        v1 = fails(old, f, check)
        if v1 and fails(new, f, check) >= v1 + 2:
            blocking += 1
    extra = {(f, x["assertion"]) for f, xs in again.items() for x in xs or []
             if (x["tier"], x["tag"]) == ("hard", "neutral") and not x["passed"]} - set(flagged) - set(removed)
    return blocking, pending, one_off, len(extra)


def decide(arms, again, original, usable, soft_margin, claims=True, removed=(), confirmed=()):
    """arms: {"old", "new", "baseline"} from arm(). again: from repeats(). original: {task: passes of 24}.
    usable: tasks that passed the sanity checks. removed, confirmed: outcomes of the blind review."""
    new, old = arms["new"], arms["old"]
    if new is None or old is None or (claims and arms.get("baseline") is None) or set(original) != set(TASKS):
        return {"verdict": "none", "why": "incomplete data"}
    unsure = [k for a in arms.values() if a for k in a["ambiguous"] if k not in confirmed]
    blocking, pending, one_off, extra = hard_rule(old, new, again, removed)
    hard_new, hard_n = passes(new, tier="hard", tag="neutral")
    hard_old, _ = passes(old, tier="hard", tag="neutral")
    soft_new, soft_n = passes(new, tier="soft", tag="neutral")
    soft_old, _ = passes(old, tier="soft", tag="neutral")
    total = {"v2": sum(new["down"][t] for t in usable), "v1": sum(old["down"][t] for t in usable), "original": sum(original[t] for t in usable)}
    trials = RUNS * INPUTS * len(usable)
    margin = stats.GB_MARGIN.get(trials)
    trails = {v: bool(usable) and total[v] <= total["original"] - margin for v in ("v1", "v2")}
    out = {
        "hard": {"ok": not blocking, "blocking": blocking, "waiting_for_repeat": pending, "did_not_repeat": one_off, "first_seen_in_repeats": extra,
                 "v2_failures": hard_n - hard_new, "v1_failures": hard_n - hard_old, "of": hard_n, "checks_removed_by_review": len(removed)},
        "soft": {"ok": not stats.ga_soft_fails(soft_old, soft_new, soft_margin), "v2": soft_new, "v1": soft_old, "of": soft_n, "margin": soft_margin},
        "tasks": dict(total, ok=bool(usable) and not stats.gb_fails(total["v2"], total["v1"], trials), of=trials, margin=margin,
                      left_out=sorted(set(TASKS) - set(usable)), trails_original=trails),
        "style": {"v2": passes(new, tag="style")[0], "v1": passes(old, tag="style")[0], "of": passes(new, tag="style")[1]},
    }
    if claims:
        for name, rival in (("better_than_v1", old), ("beats_plain_request", arms["baseline"])):
            out[name] = claim(new, rival, usable)
    failed = [k for k in ("hard", "soft") if not out[k]["ok"]] + (["tasks"] if usable and not out["tasks"]["ok"] else [])
    if unsure:
        out.update(verdict="none", why="%d prompt picks need a blind review" % len(unsure))
    elif failed:
        out.update(verdict="fail", why="failed: " + ", ".join(failed))
    elif pending:
        out.update(verdict="repeat needed", why="run `run.py confirm`")
    elif not usable:
        out.update(verdict="none", why="no usable task: the owner decides")
    elif trails["v2"]:
        out.update(verdict="owner decides", why="version 2 passes, but its prompts answer worse than the original prompt")
    else:
        out.update(verdict="pass", why="")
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


def sentences(out):
    """The only wording the README may use for these results (PREREG, "What we may say")."""
    if out["verdict"] not in ("pass", "owner decides"):
        return []
    t = out["tasks"]
    say = ["On 8 test prompts the author of the skill never read, we found no large drop from version 1 to version 2.",
           "Prompts rewritten by version 2 gave %d of %d right answers, version 1's gave %d, and the original prompts gave %d." % (t["v2"], t["of"], t["v1"], t["original"])]
    trails = t["trails_original"]
    if trails["v1"] and trails["v2"]:
        say.append("Both versions' rewrites answered worse than the original prompts on these tasks.")
    elif trails["v2"]:
        say.append("Version 2's rewrites answered worse than the original prompts on these tasks.")
    if out["hard"]["did_not_repeat"]:
        say.append("%d serious slip(s) in version 2 did not repeat in 3 more tries." % out["hard"]["did_not_repeat"])
    if out["hard"]["first_seen_in_repeats"]:
        say.append("%d other serious slip(s) showed up during those extra tries." % out["hard"]["first_seen_in_repeats"])
    for name, rival in (("better_than_v1", "version 1"), ("beats_plain_request", "simply asking Claude to improve the prompt")):
        if name in out:
            c = out[name]
            say.append(("Version 2 beat %s: it won %d prompts, tied %d and lost %d." if c["holds"] else
                        "Against %s, version 2 won %d prompts, tied %d and lost %d, which is not enough to call it better.") % (rival, c["wins"], c["ties"], c["losses"]))
    say.append("A 10-point drop would have been missed about half the time.")
    return say


def load(root):
    """(state, grades) after checking that the root judged the pinned files."""
    st = run.State(root)
    if not st.d["runs"]:
        raise SystemExit("no eval in this root")
    if not seal.manifest_matches(st.d["fixtures"]):
        raise SystemExit("fixtures differ from the sealed manifest")
    if run.sha(st.d["skills"].get("old") or "") != run.V1_SHA256:
        raise SystemExit("version 1 is not the pinned file")
    if st.d["code"] != run.code_hashes():
        raise SystemExit("the grading code changed since this root was prepared")
    return st, run.compute_grades(st)


def check_logged(st, variants):
    """The log must show exactly these versions prepared in this root."""
    v2 = run.sha(st.d["skills"].get("new") or "")
    mine = [e for e in records.entries() if e["event"] == "prep" and e["root"] == st.d["nonce"] and e["sealed_commit"] == run.sealed_commit()]
    logged = {v for e in mine for v in e["variants"] if v != "new" or e["v2"] == v2}
    if not set(variants) <= logged:
        raise SystemExit("RUNS.log has no record of preparing %s in this root" % ", ".join(sorted(set(variants) - logged)))


def expected_checks(st):
    """Fixture -> names of the checks every run of it must have."""
    blank = {"replies": [], "deliver_turn": None, "prompt": None, "violations": []}
    return {f: [r[0] for r in run.grade_run(st.fixture(f), blank)] for f in FIXTURES}


def sanity_counts():
    """{task: original passes} and the usable tasks, with S-a and S-b worked out again."""
    d = json.loads(run.read(run.SANITY))
    if d["sealed_commit"] != run.sealed_commit():
        raise SystemExit("the sanity run used another version of the held-out set")
    if not any(e["event"] == "prep" and e["root"] == d["root"] and "original" in e["variants"] for e in records.entries()):
        raise SystemExit("RUNS.log has no record of the sanity run")
    for t in TASKS:
        x = d["tasks"][t]
        if {k: x[k] for k in ("S-a", "S-b")} != run.sanity_verdict(x["original"], x["degraded"]):
            raise SystemExit("SANITY.json: the stored result for a task doesn't follow from its counts")
    return {t: d["tasks"][t]["original"] for t in TASKS}, [t for t in TASKS if d["tasks"][t]["S-a"] and d["tasks"][t]["S-b"]]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True)
    p.add_argument("--first", help="root of the first held-out run, when judging the re-run")
    a = p.parse_args()
    original, usable = sanity_counts()
    margin = json.loads(run.read(MARGIN_FILE))["m"]
    st, grades = load(a.root)
    first, first_grades = load(a.first) if a.first else (st, grades)
    if a.first and first.d["code"] != st.d["code"]:
        raise SystemExit("the two roots were graded by different code")
    if a.first and first.d["skills"].get("new") == st.d["skills"].get("new"):
        raise SystemExit("the re-run must judge a changed version 2")
    check_logged(st, ["new"] if a.first else ["new", "old", "baseline"])
    if a.first:
        check_logged(first, ["new", "old", "baseline"])
    expected = expected_checks(st)
    arms = {"new": arm(st.d["runs"], grades, "new", expected, st.d["nonce"]), "old": arm(first.d["runs"], first_grades, "old", expected, first.d["nonce"]),
            "baseline": arm(first.d["runs"], first_grades, "baseline", expected, first.d["nonce"])}
    review = run.overrides()
    removed = {(x["fixture"], x["check"]) for x in review["removed"]}
    judge = lambda gone: decide(arms, repeats(st.d["runs"], grades, expected), original, usable, margin,
                                claims=not a.first, removed=gone, confirmed={(x["root"], x["run"], x["reply_sha256"]) for x in review["picks_confirmed"]})
    out = judge(removed)
    if removed:
        out["verdict_before_review"] = judge(())["verdict"]
    out["v2_sha256"] = run.sha(st.d["skills"].get("new") or "")
    counts = {}
    for d, variants in ((st, ("new",)), (first, ("old", "baseline"))):
        for r in d.d["runs"].values():
            if r["variant"] not in variants:
                continue
            bad = r["status"] == "invalid" or any(v.startswith("did not finish") for v in r["violations"])
            counts[r["variant"]] = counts.get(r["variant"], 0) + bad
    out["runs_not_finished_cleanly"] = counts
    out["sentences"] = sentences(out)
    print(json.dumps(out, indent=1))
    run.write(RESULT, json.dumps(out, indent=1) + "\n")
    records.append("gate", sealed_commit=run.sealed_commit(), root=st.d["nonce"], first=first.d["nonce"], v2=out["v2_sha256"], verdict=out["verdict"])
    raise SystemExit(EXIT[out["verdict"]])


if __name__ == "__main__":
    main()
