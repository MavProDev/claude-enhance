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
AGENTS = os.path.join(REPO, ".claude", "agents")
PROOF_LINE = "harness proof"  # the only line that may spend before a ceiling is approved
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

def refuse_repeat(commit, nonce, variants, v2):
    """Raise unless these held-out runs are the planned first run or the one allowed re-run."""
    log = [e for e in entries() if e.get("sealed_commit") == commit]
    void = {e["root"] for e in log if e["event"] == "void"}
    preps = [e for e in log if e["event"] == "prep" and e["root"] not in void]
    for v in variants:
        for e in preps:
            if v in e["variants"] and (v != "new" or e["v2"] == v2):
                raise SystemExit("%s already ran on the held-out set (root %s, %s); a second run would be a re-roll" % (v, e["root"], e["time"]))
    if "new" in variants:
        earlier = {e["v2"] for e in preps if "new" in e["variants"]}
        if len(earlier) >= 2:
            raise SystemExit("the one allowed re-run has been used; the owner decides what happens next")
        if earlier:
            failed = [e for e in log if e["event"] == "gate" and e["v2"] in earlier and e["verdict"] == "fail"]
            if not failed:
                raise SystemExit("a re-run is allowed only after the gate has failed the first version 2")
            if list(variants) != ["new"]:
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


def spent(line=None):
    return sum(r["tokens"] for r in tally() if line in (None, r["line"]))


def check_budget(line, estimate):
    """Raise if this work would pass the ceiling, or its own line by more than 20%."""
    b = json.loads(read(BUDGET))
    if line not in b["lines"]:
        raise SystemExit("unknown budget line %r; choose one of: %s" % (line, ", ".join(b["lines"])))
    if line == PROOF_LINE:
        return
    if b["ceiling"] is None:
        raise SystemExit("no token ceiling is approved yet (enhance-D12)")
    ceiling = b["ceiling"] + (b["rerun_reserve"] if any(e["event"] == "gate" and e["verdict"] == "fail" for e in entries()) else 0)
    if spent() + estimate > ceiling:
        raise SystemExit("STOP: %d spent + about %d would pass the ceiling of %d; tell the orchestrator" % (spent(), estimate, ceiling))
    if spent(line) + estimate > 1.2 * b["lines"][line]:
        raise SystemExit("STOP: line %r would be over its %d tokens by more than 20%%; tell the orchestrator" % (line, b["lines"][line]))


def rate(kind):
    return json.loads(read(BUDGET))["rates"][kind]


def print_budget():
    b = json.loads(read(BUDGET))
    for line, planned in b["lines"].items():
        used = spent(line)
        print("%-32s planned %9d  used %9d%s" % (line, planned, used, "  OVER by more than 20%" if used > 1.2 * planned else ""))
    print("%-32s planned %9d  used %9d  ceiling %s" % ("total", sum(b["lines"].values()), spent(), b["ceiling"]))
