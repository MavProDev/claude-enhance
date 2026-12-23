"""Trigger eval: would this description get the skill loaded at the right times?

  prep  --root R --label old --ref a32d304   three jobs, each asking about all 20
        messages at once, with the skill list in a different order each time
  grade --root R --label old                 recall and false triggers, out of 30 each

It simulates the choice from descriptions alone; it doesn't run the real loader.
"""
import argparse
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assertions  # noqa: E402
import graders  # noqa: E402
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
    p.add_argument("cmd", choices=["prep", "grade"])
    p.add_argument("--root", required=True)
    p.add_argument("--label", required=True)
    p.add_argument("--ref", default="HEAD")
    a = p.parse_args()
    root = os.path.abspath(a.root)
    index_path = os.path.join(root, "trigger.json")
    index = json.loads(run.read(index_path)) if os.path.exists(index_path) else {}
    if a.cmd == "prep":
        text = subprocess.run(["git", "-C", run.REPO, "show", a.ref + ":SKILL.md"], capture_output=True, check=True, text=True).stdout
        batch = "b%02d" % (90 + len(index))
        for i in range(1, RUNS + 1):
            run.write(os.path.join(root, batch, "%03d" % i, "prompt.md"), prompt(assertions._frontmatter(text)["description"], i))
        index[a.label] = batch
        run.write(index_path, json.dumps(index))
        print("run batch %s: agent=enh-leaf-task kind=task count=%d" % (batch, RUNS))
        return
    found = run.find_transcripts(root)
    jobs = [found.get("%s/%03d" % (index[a.label], i)) for i in range(1, RUNS + 1)]
    scores = [score(j["reply"]) if j else None for j in jobs]
    if None in scores:
        raise SystemExit("unreadable or missing replies: %s" % [i + 1 for i, s in enumerate(scores) if s is None])
    print("%s: right %d/30, false %d/30, per run %s, tokens %d" % (
        a.label, sum(s[0] for s in scores), sum(s[1] for s in scores), scores, sum(j["tokens"] for j in jobs)))


if __name__ == "__main__":
    main()
