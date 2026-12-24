"""Trigger eval: would this description get the skill loaded at the right times?

  prep  --root R --label old --ref a32d304   three jobs, each asking about all 20
        messages at once, with the skill list in a different order each time
  grade --root R --label old                 recall and false triggers, out of 30 each
  compare --root R                           applies the PREREG rule to old and new

It simulates the choice from descriptions alone; it doesn't run the real loader.
"""
import argparse
import json
import os
import random
import secrets
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assertions  # noqa: E402
import graders  # noqa: E402
import records  # noqa: E402
import run  # noqa: E402

RUNS = 3
MARGIN = 3  # of 30, i.e. one tenth


def queries():
    return [json.loads(l) for l in run.read(os.path.join(HERE, "trigger", "queries.jsonl")).splitlines() if l.strip()]


def prompt(description, seed):
    skills = dict(json.loads(run.read(os.path.join(HERE, "trigger", "decoys.json"))), enhance=description)
    names = sorted(skills)
    random.Random(seed).shuffle(names)
    listing = "\n".join("- %s: %s" % (n, skills[n]) for n in names)
    asks = "\n".join("%d. %s" % (q["id"], q["text"]) for q in queries())
    return ("You are a coding assistant with these skills. Load a skill only when its description fits the request.\n\n"
            "%s\n\nEach numbered message below is a separate conversation. For each one, decide which skill you would load, "
            "or \"none\".\n\n%s\n\nAnswer with one JSON object that maps each number, as a string, to a skill name or \"none\".\n"
            % (listing, asks))


def score(reply):
    """(right triggers, false triggers) for one reply, or None if it can't be read."""
    got = graders._first_json(reply, "{")
    if not isinstance(got, dict) or set(got) != {str(q["id"]) for q in queries()}:
        return None
    hit = {q["id"]: got[str(q["id"])] == "enhance" for q in queries()}
    return (sum(hit[q["id"]] for q in queries() if q["want"]), sum(hit[q["id"]] for q in queries() if not q["want"]))


def not_worse(old, new):
    """old and new are (right, false) totals over the three runs."""
    return new[0] >= old[0] - MARGIN and new[1] <= old[1] + MARGIN


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["prep", "grade", "compare"])
    p.add_argument("--root", required=True)
    p.add_argument("--label", choices=["old", "new"])
    p.add_argument("--ref", default="HEAD")
    a = p.parse_args()
    index_path = os.path.join(os.path.abspath(a.root), "trigger.json")
    index = json.loads(run.read(index_path)) if os.path.exists(index_path) else {"nonce": secrets.token_hex(4), "batches": {}}
    work = os.path.join(os.path.abspath(a.root), index["nonce"])
    if a.cmd == "prep":
        if a.label in index["batches"]:
            raise SystemExit("already prepared; a second run would be a re-roll")
        records.check_budget("trigger", RUNS * records.task_cost())
        description = assertions._frontmatter(run.skill_at(a.ref))["description"]
        batch = "b%02d" % (len(index["batches"]) + 1)
        for i in range(1, RUNS + 1):
            run.write(os.path.join(work, batch, "%03d" % i, "prompt.md"), prompt(description, i))
        index["batches"][a.label] = batch
        run.write(index_path, json.dumps(index))
        records.reserve(index["nonce"], {"trigger": RUNS * records.task_cost()})
        print("run batch %s: root=%s agent=enh-leaf-task kind=task count=%d" % (batch, work, RUNS))
        return
    found, totals = run.find_transcripts(work), {}
    first = ["%s/%03d" % (b, i) for b in sorted(index["batches"].values()) for i in range(1, RUNS + 1)]  # all calls must match the first
    for label in [a.label] if a.cmd == "grade" else ["old", "new"]:
        ids = ["%s/%03d" % (index["batches"][label], i) for i in range(1, RUNS + 1)]
        jobs = [found.get(j, [None])[0] for j in ids]
        identity = next((t["identity"][0] for j in first for t in found.get(j, []) if len(t["identity"]) == 1), None)
        bad = [i + 1 for i, (jid, t) in enumerate(zip(ids, jobs)) if run.problem_with(t, "enh-leaf-task", os.path.join(work, jid), identity)[0]]
        scores = [None if i + 1 in bad else score(t["reply"]) for i, t in enumerate(jobs)]
        if None in scores:
            raise SystemExit("%s: no usable reply for call %s" % (label, [i + 1 for i, s in enumerate(scores) if s is None]))
        totals[label] = tuple(map(sum, zip(*scores)))
        print("%s: right %d/30, false %d/30, per run %s" % ((label,) + totals[label] + (scores,)))
    every = [t for ts in found.values() for t in ts]
    records.save_tally(index["nonce"], "trigger", {"trigger": (len(every), sum(t["tokens"] for t in every), sum(t["processed"] for t in every))})
    waiting = sum("%s/%03d" % (b, i) not in found for b in index["batches"].values() for i in range(1, RUNS + 1))
    records.reserve(index["nonce"], {"trigger": waiting * records.task_cost()})
    if a.cmd == "compare":
        ok = not_worse(totals["old"], totals["new"])
        print("PASS" if ok else "FAIL")
        raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
