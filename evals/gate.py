"""Applies the PREREG release rules to one finished held-out eval (stdlib only).

  python3 -I evals/gate.py --root R                the first held-out run
  python3 -I evals/gate.py --root R2 --first R     the one allowed re-run: v2 from R2,
                                                   v1 from R; makes no claims

Stage 1 is 3 runs of each version. Each rule then passes, fails, or asks for stage 2:
3 more runs of version 2 (`run.py stage2`). A rule settled at stage 1 stays settled.
After a pass, `run.py prep --variants baseline` adds the plain request, and running the
gate again adds its won, tied and lost counts. They change nothing else.

Everything it judges is pinned: the fixtures must match the sealed manifest, version 1
its hash, the grading code the version both roots were run with, every leaf the same
model and effort, and every held-out prep must be in RUNS.log. The original prompt's
answers come from a committed file. It regrades from the stored replies, refuses
incomplete data, prints counts and outcomes only, writes evals/results/gate.json and
logs its verdict.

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
REWRITES = tuple(f for f in FIXTURES if f not in TASKS)
RESULT = os.path.join(HERE, "results", "gate.json")
EXIT = {"pass": 0, "fail": 1, "none": 2, "stage 2 needed": 2, "owner decides": 3}


def arm(runs, grades, variant, expected, root="", fixtures=FIXTURES):
    """One version's stage 1 runs, or None unless every expected run, check and answer is there once."""
    rows, down = {}, {}
    for f in fixtures:
        mine = [k for k, r in runs.items() if (r["fixture"], r["variant"], r["extra"]) == (f, variant, False)]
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


def second_stage(runs, grades, expected):
    """{fixture: {"rows", "down"}} for version 2's finished stage 2 runs; None for a fixture whose set is incomplete.
    down is None where stage 2 asked for no answers."""
    out = {}
    for f in {r["fixture"] for r in runs.values() if r["extra"]}:
        mine = [k for k, r in runs.items() if r["extra"] and r["fixture"] == f]
        rows = [x for x in grades["assertions"] if x["run"] in mine]
        whole = len(mine) == RUNS and all(runs[k]["status"] == "done" for k in mine) and len(rows) == RUNS * len(expected[f])
        down = None
        if f in TASKS and any(runs[k]["answers"] for k in mine):
            got = [x for x in grades["downstream"] if x["run"] in mine]
            whole = whole and sorted((x["run"], x["input"]) for x in got) == sorted((k, i) for k in mine for i in range(INPUTS))
            down = sum(x["passed"] for x in got)
        out[f] = {"rows": rows, "down": down} if whole else None
    return out


def passes(a, fixture=None, **want):
    rows = [x for f, xs in a["rows"].items() if fixture in (None, f) for x in xs]
    picked = [x["passed"] for x in rows if all(x[k] == v for k, v in want.items())]
    return sum(picked), len(picked)


def hard_rule(old, new, again, removed=()):
    """(blocking, pending, one-off, extra) counts of hard checks, each a (fixture, check) pair.

    v1 passed it in all 3 runs: v2 failing 2 or 3 of its 3 is blocked at once; one
    failure asks for stage 2 on that fixture, and a second failure blocks.
    v1 failed it too: v2 is blocked if it fails in at least 2 more runs than v1.
    extra: other hard checks that failed for the first time in stage 2.
    """
    rows = [x for a in (old, new) for xs in a["rows"].values() for x in xs]
    flagged = run.hard_flags(rows, removed)
    blocking = pending = one_off = 0
    for (f, check), n in flagged.items():
        if n >= 2:
            blocking += 1
        elif not again.get(f):
            pending += 1
        elif any(x["assertion"] == check and not x["passed"] for x in again[f]["rows"]):
            blocking += 1
        else:
            one_off += 1
    fails = lambda a, f, c: sum(x["assertion"] == c and not x["passed"] for x in a["rows"][f])
    for f, check in {(x["fixture"], x["assertion"]) for x in rows if (x["tier"], x["tag"]) == ("hard", "neutral")} - set(removed):
        v1 = fails(old, f, check)
        if v1 and fails(new, f, check) >= v1 + 2:
            blocking += 1
    extra = {(f, x["assertion"]) for f, xs in again.items() for x in (xs or {"rows": []})["rows"]
             if (x["tier"], x["tag"]) == ("hard", "neutral") and not x["passed"]} - set(flagged) - set(removed)
    return blocking, pending, one_off, len(extra)


def soft_passes(rows):
    return sum(x["passed"] for x in rows if (x["tier"], x["tag"]) == ("soft", "neutral"))


def two_stage(old, new, rule, more):
    """(outcome, decided in stage). more: version 2's stage 2 count, or None if there isn't one."""
    first = stats.stage_one(old, new, rule)
    if first != "more":
        return first, 1
    return (first, None) if more is None else (stats.stage_two(old, new + more, rule), 2)


def judge(old, new, again, usable, removed=()):
    """The three rules on what is there so far: {"hard" | "soft" | "tasks": "pass" | "fail" | "more"}, with counts."""
    blocking, pending, one_off, extra = hard_rule(old, new, again, removed)
    soft_old, soft_n = passes(old, tier="soft", tag="neutral")
    if soft_n != stats.SOFT_CHECKS:
        raise SystemExit("the soft rule was chosen for %d checks per version, not %d" % (stats.SOFT_CHECKS, soft_n))
    soft_new = passes(new, tier="soft", tag="neutral")[0]
    whole = lambda fs: all(again.get(f) for f in fs)
    soft_more = sum(soft_passes(again[f]["rows"]) for f in FIXTURES) if whole(FIXTURES) else None
    down = lambda a: sum(a["down"][t] for t in usable)
    task_more = sum(again[t]["down"] for t in usable) if usable and whole(usable) and all(again[t]["down"] is not None for t in usable) else None
    rule = stats.TASK_RULES.get(RUNS * INPUTS * len(usable))
    soft, soft_stage = two_stage(soft_old, soft_new, stats.SOFT_RULE, soft_more)
    tasks, task_stage = two_stage(down(old), down(new), rule, task_more) if usable else ("none", None)
    return {"hard": "fail" if blocking else "more" if pending else "pass", "soft": soft, "tasks": tasks,
            "counts": {"blocking": blocking, "waiting": pending, "one_off": one_off, "extra": extra, "soft_old": soft_old, "soft_new": soft_new,
                       "soft_n": soft_n, "soft_more": soft_more if soft_stage == 2 else None, "soft_stage": soft_stage,
                       "task_old": down(old), "task_new": down(new), "task_more": task_more if task_stage == 2 else None, "task_stage": task_stage}}


def decide(arms, again, original, usable, claims=True, removed=(), confirmed=()):
    """arms: {"old", "new"} from arm(), and "baseline" once it has run. again: from second_stage().
    original: {task: passes of 24}. usable: tasks that passed the sanity checks.
    removed, confirmed: outcomes of the blind review."""
    new, old, plain = arms["new"], arms["old"], arms.get("baseline")
    if new is None or old is None or set(original) != set(TASKS):
        return {"verdict": "none", "why": "incomplete data"}
    unsure = [k for a in arms.values() if a for k in a["ambiguous"] if k not in confirmed]
    j = judge(old, new, again, usable, removed)
    c = j["counts"]
    trials = RUNS * INPUTS * len(usable)
    first = sum(original[t] for t in usable)
    trails = {"v1": bool(usable) and stats.trails(first, c["task_old"], trials),
              "v2": bool(usable) and stats.trails(first, c["task_new"], trials, c["task_more"])}
    hard_n = passes(new, tier="hard", tag="neutral")
    hard_old = passes(old, tier="hard", tag="neutral")[0]
    out = {
        "hard": {"result": j["hard"], "blocking": c["blocking"], "waiting_for_stage_2": c["waiting"], "did_not_repeat": c["one_off"], "first_seen_in_stage_2": c["extra"],
                 "v2_failures": hard_n[1] - hard_n[0], "v1_failures": hard_n[1] - hard_old, "of": hard_n[1], "checks_removed_by_review": len(removed)},
        "soft": {"result": j["soft"], "decided_in_stage": c["soft_stage"], "v1": c["soft_old"], "v2": c["soft_new"], "of": c["soft_n"], "v2_stage_2": c["soft_more"]},
        "tasks": {"result": j["tasks"], "decided_in_stage": c["task_stage"], "v1": c["task_old"], "v2": c["task_new"], "original": first, "of": trials,
                  "v2_stage_2": c["task_more"], "left_out": sorted(set(TASKS) - set(usable)), "trails_original": trails},
        "style": {"v2": passes(new, tag="style")[0], "v1": passes(old, tag="style")[0], "of": passes(new, tag="style")[1]},
    }
    if claims:
        w, t, l = versus(new, old, usable)
        out["better_than_v1"] = {"holds": stats.claim_holds(w, l), "wins": w, "ties": t, "losses": l}
        if plain:
            out["plain_request"] = dict(zip(("wins", "ties", "losses"), versus(new, plain, (), REWRITES)))
    failed = [k for k in ("hard", "soft", "tasks") if j[k] == "fail"]
    doubt = [k for k in ("hard", "soft", "tasks") if j[k] == "more"]
    if unsure:
        out.update(verdict="none", why="%d prompt picks need a blind review" % len(unsure))
    elif failed:
        out.update(verdict="fail", why="failed: " + ", ".join(failed))
    elif doubt:
        out.update(verdict="stage 2 needed", why="undecided: " + ", ".join(doubt))
    elif not usable:
        out.update(verdict="none", why="no usable task: the owner decides")
    elif trails["v2"]:
        out.update(verdict="owner decides", why="version 2 passes, but its prompts answer worse than the original prompt")
    else:
        out.update(verdict="pass", why="")
    return out


def versus(new, rival, usable, fixtures=FIXTURES):
    """(won, tied, lost) over the fixtures, on stage 1 runs only."""
    w = t = l = 0
    for f in fixtures:
        if f in TASKS:
            if f not in usable:
                continue
            gap = new["down"][f] - rival["down"][f]
            gap = 0 if abs(gap) <= TASK_TIE else gap
        else:
            gap = passes(new, f, tag="neutral")[0] - passes(rival, f, tag="neutral")[0]
        w, t, l = w + (gap > 0), t + (gap == 0), l + (gap < 0)
    return w, t, l


def sentences(out):
    """The only wording the README may use for these results (PREREG, "What we may say")."""
    if out["verdict"] not in ("pass", "owner decides"):
        return []
    t = out["tasks"]
    say = ["On 8 test prompts the author of the skill never read, we found no large drop from version 1 to version 2.",
           "Prompts rewritten by version 2 gave %d of %d right answers, version 1's gave %d, and the original prompts gave %d." % (t["v2"], t["of"], t["v1"], t["original"])]
    if t["v2_stage_2"] is not None:
        say.append("That was close, so version 2 rewrote those prompts again: %d of %d right." % (t["v2_stage_2"], t["of"]))
    trails = t["trails_original"]
    if trails["v1"] and trails["v2"]:
        say.append("Both versions' rewrites answered worse than the original prompts on these tasks.")
    elif trails["v2"]:
        say.append("Version 2's rewrites answered worse than the original prompts on these tasks.")
    if out["hard"]["did_not_repeat"]:
        say.append("%d serious slip(s) in version 2 did not repeat in 3 more tries." % out["hard"]["did_not_repeat"])
    if out["hard"]["first_seen_in_stage_2"]:
        say.append("%d other serious slip(s) showed up during those extra tries." % out["hard"]["first_seen_in_stage_2"])
    if "better_than_v1" in out:
        c = out["better_than_v1"]
        say.append(("Version 2 beat version 1: it won %d prompts, tied %d and lost %d." if c["holds"] else
                    "Against version 1, version 2 won %d prompts, tied %d and lost %d, which is not enough to call it better.") % (c["wins"], c["ties"], c["losses"]))
    if "plain_request" in out:
        c = out["plain_request"]
        say.append("Against simply asking for a better prompt, version 2 won %d of 6 prompts, tied %d and lost %d. We ran that comparison afterwards, only because version 2 had passed, so it is background, not proof." % (c["wins"], c["ties"], c["losses"]))
    say.append("A 10-point drop would have been missed about 4 times in 10.")
    return say


def load(root):
    """The state, after checking that the root judged the pinned files."""
    st = run.State(root)
    if not st.d["runs"]:
        raise SystemExit("no eval in this root")
    if not seal.manifest_matches(st.d["fixtures"]):
        raise SystemExit("fixtures differ from the sealed manifest")
    if run.sha(st.d["skills"].get("old") or "") != run.V1_SHA256:
        raise SystemExit("version 1 is not the pinned file")
    if st.d["code"] != run.code_hashes():
        raise SystemExit("the grading code changed since this root was prepared")
    if st.d["identity"] is None:
        raise SystemExit("this root has no finished leaves")
    return st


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


def collect_arms(st, first=None):
    """(arms, stage 2, expected checks) from a checked root, and v1's root for a re-run."""
    expected = expected_checks(st)
    grades = run.compute_grades(st)
    v1, v1_grades = (first, run.compute_grades(first)) if first else (st, grades)
    if v1.d["code"] != st.d["code"]:
        raise SystemExit("the two roots were graded by different code")
    if v1.d["identity"] != st.d["identity"]:
        raise SystemExit("the two roots used another model or effort, so they can't be compared")
    arms = {"new": arm(st.d["runs"], grades, "new", expected, st.d["nonce"]), "old": arm(v1.d["runs"], v1_grades, "old", expected, v1.d["nonce"])}
    if not first and any(r["variant"] == "baseline" for r in st.d["runs"].values()):
        arms["baseline"] = arm(st.d["runs"], grades, "baseline", expected, st.d["nonce"], REWRITES)
    return arms, second_stage(st.d["runs"], grades, expected)


def review_outcomes():
    review = run.overrides()
    return {(x["fixture"], x["check"]) for x in review["removed"]}, {(x["root"], x["run"], x["reply_sha256"]) for x in review["picks_confirmed"]}


def stage_two_needs(st, first=None):
    """{fixture: needs answers} that stage 1 leaves undecided. Empty if a rule has already failed or none is in doubt."""
    st = load(st.root)
    first = load(first.root) if first else None
    arms, again = collect_arms(st, first)
    if arms["new"] is None or arms["old"] is None:
        raise SystemExit("stage 1 is incomplete")
    usable, (removed, _) = sanity_counts()[1], review_outcomes()
    j = judge(arms["old"], arms["new"], again, usable, removed)
    if "fail" in (j["hard"], j["soft"], j["tasks"]):
        return {}
    rows = [x for a in ("old", "new") for xs in arms[a]["rows"].values() for x in xs]
    needs = {f: False for (f, _), n in run.hard_flags(rows, removed).items() if n == 1}
    if j["soft"] == "more":
        needs.update({f: False for f in FIXTURES})
    if j["tasks"] == "more":
        needs.update({t: True for t in usable})
    return needs


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", required=True)
    p.add_argument("--first", help="root of the first held-out run, when judging the re-run")
    a = p.parse_args()
    original, usable = sanity_counts()
    st, first = load(a.root), load(a.first) if a.first else None
    if first and first.d["skills"].get("new") == st.d["skills"].get("new"):
        raise SystemExit("the re-run must judge a changed version 2")
    check_logged(st, ["new"] if first else ["new", "old"])
    if first:
        check_logged(first, ["new", "old"])
    arms, again = collect_arms(st, first)
    if "baseline" in arms:
        check_logged(st, ["baseline"])
        if arms["baseline"] is None:
            raise SystemExit("the plain request's runs are incomplete")
    removed, confirmed = review_outcomes()
    result = lambda gone: decide(arms, again, original, usable, claims=not first, removed=gone, confirmed=confirmed)
    out = result(removed)
    if removed:
        out["verdict_before_review"] = result(())["verdict"]
    out["v2_sha256"] = run.sha(st.d["skills"].get("new") or "")
    counts = {}
    for d, variants in ((st, ("new",) if first else ("new", "old", "baseline")), (first, ("old",))):
        for r in d.d["runs"].values() if d else ():
            if r["variant"] in variants:
                bad = r["status"] == "invalid" or any(v.startswith("did not finish") for v in r["violations"])
                counts[r["variant"]] = counts.get(r["variant"], 0) + bad
    out["runs_not_finished_cleanly"] = counts
    out["sentences"] = sentences(out)
    print(json.dumps(out, indent=1))
    run.write(RESULT, json.dumps(out, indent=1) + "\n")
    records.append("gate", sealed_commit=run.sealed_commit(), root=st.d["nonce"], first=(first or st).d["nonce"], v2=out["v2_sha256"], verdict=out["verdict"])
    raise SystemExit(EXIT[out["verdict"]])


if __name__ == "__main__":
    main()
