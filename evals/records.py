"""Committed records of the eval: which held-out runs happened, and what they cost.

RUNS.log is append-only, one JSON object per line. Every use of the held-out set is
written there before any leaf starts, so a repeat can't go unnoticed.
"""
import csv
import datetime
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LOG = os.path.join(HERE, "heldout", "RUNS.log")
TALLY = os.path.join(HERE, "runs", "TALLY.csv")
BUDGET = os.path.join(HERE, "budget.json")
RESERVED = os.path.join(HERE, "runs", "RESERVED.json")  # queued work that has no transcript yet
AGENTS = os.path.join(REPO, ".claude", "agents")
RERUN_LINE = "re-run"  # the held-out re-run's own reserve, outside the ceiling
PROOF_LINE = "harness proof"  # may spend on dev, within its plan, until a ceiling is approved; closed after that
TALLY_FIELDS = ["root", "set", "line", "calls", "tokens", "tokens_processed"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def entries():
    return [json.loads(l) for l in read(LOG).splitlines() if l.strip()] if os.path.exists(LOG) else []


def append(event, **fields):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(dict({"time": now(), "event": event}, **fields)) + "\n")


# --- held-out runs: each version once ---

FIRST_RUN = ["new", "old"]  # both versions in one shuffled batch, never one alone


def refuse_repeat(commit, nonce, variants, v2):
    """Raise unless these held-out runs are the planned first run, the plain request after
    a pass, or the one allowed re-run of version 2."""
    log = [e for e in entries() if e.get("sealed_commit") == commit]
    preps = [e for e in log if e["event"] == "prep"]
    variants = sorted(variants)
    for v in variants:
        for e in preps:
            if v in e["variants"] and (v != "new" or e["v2"] == v2):
                raise SystemExit("%s already ran on the held-out set (root %s, %s); a second run would be a re-roll" % (v, e["root"], e["time"]))
    if variants in (["original"], ["degraded"]):
        return
    if variants == ["baseline"]:
        last = [e for e in log if e["event"] == "gate" and e["root"] == nonce][-1:]
        if not last or last[0]["verdict"] not in ("pass", "owner decides"):
            raise SystemExit("the plain request runs only after version 2 passed the gate, in the same root")
        return
    earlier = {e["v2"] for e in preps if "new" in e["variants"]}
    if not earlier:
        if variants != FIRST_RUN:
            raise SystemExit("the first held-out run needs version 1 and version 2 together, in one shuffled batch")
        return
    if len(earlier) >= 2:
        raise SystemExit("the one allowed re-run has been used; the owner decides what happens next")
    if not [e for e in log if e["event"] == "gate" and e["v2"] in earlier and e["verdict"] == "fail"]:
        raise SystemExit("a re-run is allowed only after the gate has failed the first version 2")
    if variants != ["new"]:
        raise SystemExit("the re-run is for version 2 only")


def agent_file(agent):
    text = read(os.path.join(AGENTS, agent + ".md"))
    body = text.split("---\n", 2)[2].strip()
    return hashlib.sha256(text.encode()).hexdigest(), body.split(". ")[0].rstrip(".") + "."


def leaves_checked(agents):
    """Raise unless each agent type confirmed the committed instructions in the last day."""
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen = {(e["agent"], e["sha256"]) for e in entries() if e["event"] == "leafcheck" and e["time"] >= since}
    for a in agents:
        if (a, agent_file(a)[0]) not in seen:
            raise SystemExit("run `run.py leafcheck` for %s first: this session may have loaded older instructions" % a)


# --- budget ---

def tally():
    if not os.path.exists(TALLY):
        return []
    with open(TALLY, newline="", encoding="utf-8") as f:
        return [dict(r, calls=int(r["calls"]), tokens=int(r["tokens"]), tokens_processed=int(r["tokens_processed"])) for r in csv.DictReader(f)]


def save_tally(root, kind, by_line):
    """by_line: {line: (calls, tokens, processed)} for one root; replaces that root's rows."""
    rows = [r for r in tally() if r["root"] != root]
    rows += [dict(zip(TALLY_FIELDS, (root, kind, line) + tuple(v))) for line, v in sorted(by_line.items())]
    os.makedirs(os.path.dirname(TALLY), exist_ok=True)
    with open(TALLY, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, TALLY_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def reservations():
    return json.loads(read(RESERVED)) if os.path.exists(RESERVED) else {}


def reserve(root, by_line):
    """Replace one root's estimate for queued work: {line: tokens}. Empty once all is collected."""
    all_roots = dict(reservations(), **{root: {k: int(v) for k, v in by_line.items() if v}})
    os.makedirs(os.path.dirname(RESERVED), exist_ok=True)
    with open(RESERVED, "w", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in sorted(all_roots.items()) if v}, indent=1) + "\n")


def spent(line=None):
    """Tokens used plus tokens reserved for queued work."""
    used = sum(r["tokens"] for r in tally() if line in (None, r["line"]))
    return used + sum(v for lines in reservations().values() for k, v in lines.items() if line in (None, k))


def check_budget(line, estimate, dev=False):
    """Raise if this work would pass the ceiling, or its own line by more than 20%."""
    b = json.loads(read(BUDGET))
    if line == RERUN_LINE:
        if not any(e["event"] == "gate" and e["verdict"] == "fail" for e in entries()):
            raise SystemExit("the re-run reserve opens only after the gate has failed version 2")
        if spent(line) + estimate > b["rerun_reserve"]:
            raise SystemExit("STOP: the re-run would pass its reserve of %d. It ends without a verdict; the owner decides" % b["rerun_reserve"])
        return
    if line not in b["lines"]:
        raise SystemExit("unknown budget line %r; choose one of: %s" % (line, ", ".join(b["lines"])))
    if line == PROOF_LINE:
        if b["ceiling"] is not None or not dev:
            raise SystemExit("the %r line is only for uncounted dev runs before a ceiling is approved" % PROOF_LINE)
        if spent(line) + estimate > b["lines"][line]:
            raise SystemExit("STOP: the %r line is used up (%d of %d)" % (PROOF_LINE, spent(line), b["lines"][line]))
        return
    if b["ceiling"] is None:
        raise SystemExit("no token ceiling is approved yet (enhance-D12)")
    used = spent() - spent(RERUN_LINE)
    if used + estimate > b["ceiling"]:
        raise SystemExit("STOP: %d spent + about %d would pass the ceiling of %d; tell the orchestrator" % (used, estimate, b["ceiling"]))
    if spent(line) + estimate > 1.2 * b["lines"][line]:
        raise SystemExit("STOP: line %r would be over its %d tokens by more than 20%%; tell the orchestrator" % (line, b["lines"][line]))


def rewrite_cost(variant, turns=None):
    """Planned tokens for one rewrite run, or for a given number of its turns."""
    b = json.loads(read(BUDGET))
    return b["rates"][variant] * (b["turns"][variant] if turns is None else turns)


def task_cost():
    return json.loads(read(BUDGET))["rates"]["task"]


def print_budget():
    b = json.loads(read(BUDGET))
    for line, planned in b["lines"].items():
        used = spent(line)  # includes queued work
        print("%-32s planned %9d  used %9d%s" % (line, planned, used, "  OVER by more than 20%" if used > 1.2 * planned else ""))
    print("%-32s planned %9d  used %9d  ceiling %s" % ("total", sum(b["lines"].values()), spent() - spent(RERUN_LINE), b["ceiling"]))
    print("%-32s reserve %9d  used %9d" % (RERUN_LINE, b["rerun_reserve"], spent(RERUN_LINE)))
