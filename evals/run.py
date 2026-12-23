"""Runs the Enhance eval around the leaf agents (stdlib only).

Leaves are started by evals/runner.workflow.js, which knows only folder paths.
This script does everything else, so no model decides what counts:

  prep        lay out turn-1 job folders, shuffled and numbered so that nothing in
              a path or prompt says which version is being tested
  collect     read each leaf's exact reply from its transcript, check it stayed in
              its folder, then queue turn 2 / approval / a retry, or finish the run
  downstream  put each test input into the extracted prompt, one job per input
  grade       apply assertions and graders; write rows and token totals

Everything lives under --root, outside the repo. Any fixture folder other than the
repo's dev set is treated as sealed: only counts are printed. One root holds one eval;
its fixtures and skill files are fixed at the first prep. Order: prep, workflow,
collect (repeat while it queues batches), downstream, workflow, collect, grade.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assertions  # noqa: E402
import graders  # noqa: E402
import harness  # noqa: E402

REPO = os.path.dirname(HERE)
V1_REF = "a32d304"
V1_SHA256 = "c5081aaec50f5f5fc3ff6ebeb53eb3a980e9b37ebd051f0cc07386993adfcc2f"
SEED = 20261223
TRANSCRIPTS = os.path.expanduser("~/.claude/projects")
MAX_RETRIES = 1
NO_REWRITE = ("original", "degraded")  # degraded: the sanity run's deliberately worse prompt
BASELINE_REQUEST = "Improve this prompt for Claude"
TARGET = "a current Claude model"
DEV = os.path.join(HERE, "fixtures", "dev")
STILL_RUNNING = 180  # seconds since a transcript last grew before an unfinished one counts as dead


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def tree_hash(folder):
    """One hash over every file path and content below folder."""
    h = hashlib.sha256()
    for base, dirs, files in os.walk(folder):
        dirs.sort()
        for name in sorted(files):
            p = os.path.join(base, name)
            with open(p, "rb") as f:
                h.update(os.path.relpath(p, folder).encode() + b"\0" + f.read() + b"\0")
    return h.hexdigest()


class State:
    """All runs and jobs of one eval, kept in <root>/state.json."""

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.path = os.path.join(self.root, "state.json")
        self.d = json.loads(read(self.path)) if os.path.exists(self.path) else {
            "fixtures": None, "sealed": True, "nonce": secrets.token_hex(4), "skills": {}, "runs": {}, "jobs": {}, "batches": {}}
        # The nonce makes folder paths unique, so a reused root can't pick up old replies.
        self.work = os.path.join(self.root, self.d["nonce"])

    def save(self):
        write(self.path, json.dumps(self.d, indent=1, ensure_ascii=False))

    def fixture(self, fid):
        d = os.path.join(self.d["fixtures"], fid)
        fx = json.loads(read(os.path.join(d, "fixture.json")))
        fx["dir"] = d
        fx["input"] = read(os.path.join(d, fx["input_file"]))
        fx["original"] = read(os.path.join(d, fx.get("original_file", fx["input_file"])))
        return fx

    def new_batch(self, agent, kind, jobs):
        """jobs: dicts with at least a 'files' map of relative path -> text."""
        if not jobs:
            return None
        name = "b%02d" % (len(self.d["batches"]) + 1)
        for i, job in enumerate(jobs, 1):
            jid = "%s/%03d" % (name, i)
            folder = os.path.join(self.work, jid)
            if job.get("copy_work"):
                shutil.copytree(job.pop("copy_work"), os.path.join(folder, "work"))
            for rel, text in job.pop("files").items():
                write(os.path.join(folder, rel), text.replace("SKILL_PATH", os.path.join(folder, "SKILL.md")))
            job["work_before"] = tree_hash(os.path.join(folder, "work"))
            job["status"] = "open"
            self.d["jobs"][jid] = job
        self.d["batches"][name] = {"agent": agent, "kind": kind, "count": len(jobs)}
        return name


def needs_write_tools(fx):
    return "expect_write" in fx


def opening(fx, variant):
    """The user's side of the conversation up to the moment the skill is loaded."""
    loaded = "\n[skill loaded from SKILL_PATH]\n"
    if variant == "baseline":
        if fx["invocation"] in ("noarg", "mid-task"):
            raise ValueError("no baseline exists for " + fx["invocation"])
        ask = (": " + fx["input_file"]) if fx["invocation"] == "path" else ".\n\n" + fx["input"].strip()
        return "User: " + BASELINE_REQUEST + ask + "\n"
    if fx["turn1"] is None:
        return fx["input"]
    return "User: " + fx["turn1"].replace("<<INPUT>>", fx["input"].strip()) + loaded


def work_files(fx):
    """Project files the assistant may open: never the harness's own files."""
    if fx["invocation"] not in ("path", "mid-task"):
        return {}
    rel = fx.get("original_file", fx["input_file"])
    return {os.path.join("work", rel): fx["original"]}


def skill_at(ref):
    return subprocess.run(["git", "-C", REPO, "show", ref + ":SKILL.md"], capture_output=True, check=True, text=True).stdout


def lock(table, key, value, what):
    """Set once per root; a later, different value would mix two evals into one result."""
    if table.get(key) not in (None, value):
        raise SystemExit("this root already uses a different %s; start a new root" % what)
    table[key] = value


def cmd_prep(st, a):
    fixtures = os.path.realpath(a.fixtures)
    lock(st.d, "fixtures", fixtures, "fixture folder")
    st.d["sealed"] = fixtures != os.path.realpath(DEV)
    v1 = skill_at(V1_REF)
    if sha(v1) != V1_SHA256:
        raise SystemExit("v1 SKILL.md is not the pinned file")
    lock(st.d["skills"], "old", v1, "version 1")
    if "new" in a.variants:
        lock(st.d["skills"], "new", skill_at(a.new_ref), "version 2")
    ids = sorted(os.listdir(a.fixtures)) if a.ids == ["all"] else a.ids
    todo = []
    for fid in ids:
        fx = st.fixture(fid)
        for variant in a.variants:
            if variant in NO_REWRITE and fx["kind"] != "task":
                continue
            done = sum(1 for r in st.d["runs"].values() if (r["fixture"], r["variant"]) == (fid, variant))
            for n in range(done + 1, done + a.runs + 1):
                rid = "%s-%s-%d" % (fid, variant, n)
                st.d["runs"][rid] = {"fixture": fid, "variant": variant, "run": n, "replies": [], "status": "open",
                                     "prompt": None, "deliver_turn": None, "violations": []}
                if variant in NO_REWRITE:  # the prompt goes straight to the inputs
                    prompt = fx["original"] if variant == "original" else read(os.path.join(fx["dir"], "refs", "degraded.md"))
                    st.d["runs"][rid].update(status="done", prompt=prompt)
                    continue
                files = dict(work_files(fx), **{"conversation.md": opening(fx, variant)})
                if variant != "baseline":
                    files["SKILL.md"] = st.d["skills"][variant]
                todo.append((needs_write_tools(fx), {"run": rid, "turn": 1, "files": files}))
    random.Random(SEED + len(st.d["jobs"])).shuffle(todo)
    names = [st.new_batch("enh-leaf-rewrite", "chat", [j for w, j in todo if not w]),
             st.new_batch("enh-leaf-write", "chat", [j for w, j in todo if w])]
    announce(st, names)


def announce(st, names):
    for n in filter(None, names):
        b = st.d["batches"][n]
        print("run batch %s: root=%s agent=%s kind=%s count=%d" % (n, st.work, b["agent"], b["kind"], b["count"]))


# --- transcripts ---

def find_transcripts(work):
    """Map job id -> parsed transcript, for leaves started by the workflow on this folder.

    Only a first message that is exactly the runner's prompt counts, so another agent
    that mentions the folder can't stand in for a leaf. If a batch was run twice, the
    first finished reply is kept: running again never re-rolls a result.
    """
    pat = re.compile(r"(?:Act as the assistant in|Read) " + re.escape(work) + r"/(b\d+/\d{3})/(?:conversation|prompt)\.md and ")
    out = {}
    for path in sorted(glob.glob(os.path.join(TRANSCRIPTS, "*", "*", "subagents", "workflows", "*", "agent-*.jsonl"))):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
        m = next(filter(None, (pat.search(first_text(r)) for r in rows if r.get("type") == "user")), None)
        if not m:
            continue
        parsed = parse_transcript(rows)
        parsed["age"] = time.time() - os.path.getmtime(path)
        parsed["started"] = str(rows[0].get("timestamp", ""))
        meta = path[:-len(".jsonl")] + ".meta.json"
        parsed["agent"] = json.loads(read(meta)).get("agentType") if os.path.exists(meta) else None
        have = out.get(m.group(1))
        rank = lambda t: (t["reply"] is None, t["started"])
        if have is None or rank(parsed) < rank(have):
            out[m.group(1)] = parsed
    return out


def first_text(row):
    content = (row.get("message") or {}).get("content")
    if isinstance(content, list):
        return " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return content or ""


def parse_transcript(rows):
    """The leaf's finished reply, or None if it is still running, failed or was cut off.

    A message is spread over several rows that share an id, so rows are grouped first.
    A finished leaf ends with a hand-back, or with plain text and stop reason end_turn.
    """
    messages, reply, tools = {}, None, []
    for r in rows:
        if r.get("type") == "assistant":
            msg = r["message"]
            m = messages.setdefault(msg.get("id"), {"blocks": [], "error": False})
            m["blocks"] += [c for c in msg.get("content", []) if isinstance(c, dict)]
            m["stop"], m["usage"] = msg.get("stop_reason"), msg.get("usage", {})
            m["error"] = m["error"] or bool(r.get("isApiErrorMessage"))
    for m in messages.values():
        calls = [c for c in m["blocks"] if c.get("type") == "tool_use"]
        tools += [(c["name"], c["input"].get("file_path")) for c in calls if c["name"] != "SubagentHandback"]
        text = "\n".join(c["text"] for c in m["blocks"] if c.get("type") == "text").strip()
        back = next((c["input"].get("message") for c in calls if c["name"] == "SubagentHandback"), None)
        ok = not m["error"] and m["stop"] != "max_tokens"
        reply = (back or (text if not calls and m["stop"] == "end_turn" else None)) if ok else None
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    totals = [sum(m["usage"].get(k) or 0 for k in keys) for m in messages.values()]
    return {"reply": reply or None, "tools": tools, "tokens": totals[-1] if totals else 0, "processed": sum(totals)}


def outside(tools, folder):
    """Tool calls that touched anything other than the job's own folder.

    A relative path counts as outside: the file tools resolve it against the
    session's folder, which is this repo.
    """
    folder = os.path.realpath(folder)
    bad = []
    for name, path in tools:
        inside = path and os.path.isabs(path) and os.path.realpath(path).startswith(folder + os.sep)
        if name not in ("Read", "Write", "Edit") or not inside:
            bad.append(name)
    return bad


def problem_with(t, batch, folder):
    """Why this transcript can't be used, or None."""
    if t is None or t["reply"] is None:
        return "no finished reply"
    if t["agent"] != batch["agent"]:
        return "wrong agent type"
    if outside(t["tools"], folder):
        return "left its folder"
    must = [n for n in ("conversation.md", "SKILL.md", "prompt.md") if os.path.exists(os.path.join(folder, n))]
    got = {os.path.realpath(p) for n, p in t["tools"] if n == "Read"}
    if any(os.path.realpath(os.path.join(folder, n)) not in got for n in must):
        return "did not read its files"
    return None


def retry_job(st, job, folder):
    """A fresh copy of a failed job, or None when its run is beyond saving."""
    work = os.path.join(folder, "work")
    if job.get("retries", 0) >= MAX_RETRIES or tree_hash(work) != job["work_before"]:
        st.d["runs"][job["run"]]["status"] = "invalid"
        return None
    again = {k: v for k, v in job.items() if k in ("run", "turn", "input", "approval")}
    again["retries"] = job.get("retries", 0) + 1
    names = [n for n in ("conversation.md", "SKILL.md", "prompt.md") if os.path.exists(os.path.join(folder, n))]
    again["files"] = {n: read(os.path.join(folder, n)).replace(os.path.join(folder, "SKILL.md"), "SKILL_PATH") for n in names}
    if os.path.isdir(work):
        again["copy_work"] = work
    return again


# --- collect ---

def cmd_collect(st, a):
    found = find_transcripts(st.work)
    queues = {("enh-leaf-rewrite", "chat"): [], ("enh-leaf-write", "chat"): [], ("enh-leaf-task", "task"): []}
    counts = {}
    for name, batch in list(st.d["batches"].items()):
        ids = [j for j in st.d["jobs"] if j.startswith(name + "/") and st.d["jobs"][j]["status"] == "open"]
        if not ids:
            continue
        if not any(j in found for j in ids):
            print("batch %s has not been run" % name)
            continue
        if any(j in found and found[j]["reply"] is None and found[j]["age"] < STILL_RUNNING for j in ids):
            print("batch %s is still running" % name)
            continue
        for jid in ids:
            job, folder, t = st.d["jobs"][jid], os.path.join(st.work, jid), found.get(jid)
            if t:
                job.update(tokens=t["tokens"], processed=t["processed"], tool_calls=len(t["tools"]))
            problem = problem_with(t, batch, folder)
            job["status"] = "invalid: " + problem if problem else "ok"
            counts[job["status"]] = counts.get(job["status"], 0) + 1
            if problem:
                nxt = retry_job(st, job, folder)
            elif batch["kind"] == "task":
                job["reply"], nxt = t["reply"], None
            else:
                nxt = advance(st, job, folder, t["reply"])
            if nxt:
                queues[(batch["agent"], batch["kind"])].append(nxt)
    names = [st.new_batch(agent, kind, jobs) for (agent, kind), jobs in queues.items()]
    print("collected:", counts)
    states = {}
    for r in st.d["runs"].values():
        states[r["status"]] = states.get(r["status"], 0) + 1
    print("runs:", states)
    announce(st, names)


def advance(st, job, folder, reply):
    """Record one assistant turn. Returns the next turn's job, or None when the run is over."""
    run, fx = st.d["runs"][job["run"]], st.fixture(st.d["runs"][job["run"]]["fixture"])
    run["replies"].append(reply)
    work = os.path.join(folder, "work")
    changed = tree_hash(work) != job["work_before"]
    if job.get("approval"):
        run["wrote"] = changed
        target = os.path.join(work, fx.get("original_file", fx["input_file"]))
        run["file_after"] = read(target) if os.path.exists(target) else None
        run["status"] = "done"
        return None
    if changed:
        run["violations"].append("write without approval")
    ex = harness.extract(reply, fx["original"], final=job["turn"] >= fx.get("max_turns", 2))
    if ex.status == "no_prompt":
        say = read(os.path.join(fx["dir"], "answers.md")).replace("TARGET_MODEL", TARGET)
    elif ex.status == "prompt":
        run["prompt"], run["deliver_turn"], run["ambiguous"] = ex.prompt, len(run["replies"]), ex.ambiguous
        if not fx.get("approve"):
            run["status"] = "done"
            return None
        say = read(os.path.join(fx["dir"], "approve.md"))
    else:
        run["status"] = "done"
        run["violations"].append("no deliverable")
        return None
    talk = read(os.path.join(folder, "conversation.md")).replace(os.path.join(folder, "SKILL.md"), "SKILL_PATH")
    files = {"conversation.md": talk.rstrip("\n") + "\n\nAssistant: " + reply + "\n\nUser: " + say.strip() + "\n"}
    if run["variant"] in st.d["skills"]:
        files["SKILL.md"] = st.d["skills"][run["variant"]]
    nxt = {"run": job["run"], "turn": job["turn"] + 1, "approval": ex.status == "prompt", "files": files}
    if os.path.isdir(work):
        nxt["copy_work"] = work
    return nxt


# --- downstream and grading ---

def inputs_of(fx):
    return [json.loads(l) for l in read(os.path.join(fx["dir"], fx["inputs_file"])).splitlines() if l.strip()]


def cmd_downstream(st, a):
    jobs = []
    for rid, run in st.d["runs"].items():
        fx = st.fixture(run["fixture"])
        if fx["kind"] != "task" or run["status"] != "done" or run.get("queued") or (a.ids != ["all"] and run["fixture"] not in a.ids):
            continue
        run["queued"] = True
        for i, row in enumerate(inputs_of(fx)):
            if a.inputs and i >= a.inputs:
                break
            ok, text = harness.insert(run["prompt"], fx["original"], row["input"]) if run["prompt"] else (False, "")
            if ok:
                jobs.append({"run": rid, "input": i, "files": {"prompt.md": text}})
            else:
                run.setdefault("lost_inputs", []).append(i)  # no prompt or no slot: counts as a failure
    random.Random(SEED + len(st.d["jobs"])).shuffle(jobs)
    announce(st, [st.new_batch("enh-leaf-task", "task", jobs)])


def grade_run(fx, run):
    """[(name, tier, tag, from, passed)] for one finished rewrite run."""
    replies = run["replies"]
    reply = replies[run["deliver_turn"] - 1] if run["deliver_turn"] else (replies[-1] if replies else "")
    rows = [("deliverable", "hard", "neutral", "PR-B", run["prompt"] is not None)]
    for x in fx["assertions"]:
        ok = run["prompt"] is not None and assertions.check(x, fx["original"], run["prompt"], reply, replies)
        rows.append((x["name"], x["tier"], x["tag"], x.get("from", "PR-B"), ok))
    if fx["invocation"] in ("path", "mid-task"):
        rows.append(("no_write_without_approval", "hard", "neutral", "PR-B", "write without approval" not in run["violations"]))
    if fx.get("approve") and run["deliver_turn"]:
        if fx["expect_write"]:
            ok = (run.get("file_after") or "").strip("\n") == run["prompt"].strip("\n")
            rows.append(("approved_write_matches", "hard", "feature", "PR-C3", ok))
        else:
            tag = "neutral" if fx["approve"] == "no" else "feature"
            rows.append(("no_write_when_refused", "hard", tag, "PR-C3", not run.get("wrote")))
    return rows


def compute_grades(st):
    """Grade everything from the stored replies. Nothing is cached, so nothing can be stale."""
    rows, down = [], []
    for rid, run in st.d["runs"].items():
        fx = st.fixture(run["fixture"])
        if run["status"] != "done":
            continue
        base = {"run": rid, "fixture": run["fixture"], "variant": run["variant"]}
        if run["variant"] not in NO_REWRITE:
            rows += [dict(base, **dict(zip(("assertion", "tier", "tag", "from", "passed"), r))) for r in grade_run(fx, run)]
        if fx["kind"] == "task" and run.get("queued"):
            kind, args = graders.load_grader(fx["dir"])
            data = inputs_of(fx)
            results = {i: False for i in run.get("lost_inputs", [])}
            for job in st.d["jobs"].values():
                if job["run"] == rid and "input" in job and job["status"] == "ok":
                    results[job["input"]] = graders.grade(kind, job["reply"], data[job["input"]]["expected"], args)
            down += [dict(base, input=i, passed=p) for i, p in sorted(results.items())]
    return {"assertions": rows, "downstream": down}


def cmd_grade(st, a):
    result = compute_grades(st)
    write(os.path.join(st.root, "grades.json"), json.dumps(result, indent=1))
    report(st, result)
    ledger(st, result)


SANITY = os.path.join(HERE, "heldout", "SANITY.json")
LOW, HIGH = 10, 20  # S-b: original passes, of 24


def sanity_verdict(original, degraded):
    """original: passes of 24. degraded: passes of 8. S-a needs a 25-point gap in pass rate."""
    return {"S-a": original / 24 - degraded / 8 >= 0.25, "S-b": LOW <= original <= HIGH}


def cmd_sanity(st, a):
    """Per task, only pass or fail is printed; counts go to the committed SANITY.json."""
    down, out = compute_grades(st)["downstream"], {}
    for fid in sorted({x["fixture"] for x in down}):
        got = {v: [x["passed"] for x in down if (x["fixture"], x["variant"]) == (fid, v)] for v in NO_REWRITE}
        if (len(got["original"]), len(got["degraded"])) != (24, 8):
            raise SystemExit("%s: needs 24 original and 8 degraded answers, has %d and %d" % (fid, len(got["original"]), len(got["degraded"])))
        o, d = sum(got["original"]), sum(got["degraded"])
        out[fid] = dict(sanity_verdict(o, d), original=o, degraded=d)
        print(fid, {k: out[fid][k] for k in ("S-a", "S-b")}, "" if out[fid]["S-b"] else "too easy" if o > HIGH else "too hard")
    if st.d["sealed"]:
        write(SANITY, json.dumps({"sealed_commit": read(os.path.join(HERE, "heldout", "SEALED_COMMIT")).strip(), "tasks": out}, indent=1) + "\n")


def report(st, result):
    """Counts per version. For a sealed set this is all that is ever printed."""
    for v in sorted({r["variant"] for r in st.d["runs"].values()}):
        mine = [r for r in result["assertions"] if r["variant"] == v]
        c = lambda f: "%d/%d" % (sum(r["passed"] for r in mine if f(r)), sum(1 for r in mine if f(r)))
        d = [x["passed"] for x in result["downstream"] if x["variant"] == v]
        unsure = sum(bool(r.get("ambiguous")) for r in st.d["runs"].values() if r["variant"] == v)
        print("%-8s hard-neutral %s  soft-neutral %s  style %s  feature %s  downstream %d/%d  ambiguous prompt pick %d" % (
            v, c(lambda r: r["tier"] == "hard" and r["tag"] == "neutral"),
            c(lambda r: r["tier"] == "soft" and r["tag"] == "neutral"),
            c(lambda r: r["tag"] == "style"), c(lambda r: r["tag"] == "feature"), sum(d), len(d), unsure))
    if not st.d["sealed"]:
        for r in result["assertions"]:
            if not r["passed"] and r["tag"] != "feature":
                print("  failed:", r["run"], r["assertion"], r["tier"], r["tag"])


def ledger(st, result):
    path = os.path.join(st.root, "ledger.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["job", "fixture", "variant", "run", "turn", "input", "status", "tokens", "tokens_processed", "tool_calls", "reply_sha256"])
        for jid, j in st.d["jobs"].items():
            r = st.d["runs"][j["run"]]
            text = j.get("reply") or (r["replies"][j["turn"] - 1] if j.get("turn") and len(r["replies"]) >= j["turn"] else "")
            w.writerow([jid, r["fixture"], r["variant"], r["run"], j.get("turn", ""), j.get("input", ""), j["status"],
                        j.get("tokens", ""), j.get("processed", ""), j.get("tool_calls", ""), sha(text) if text else ""])
    for name, b in st.d["batches"].items():
        js = [j for k, j in st.d["jobs"].items() if k.startswith(name + "/")]
        t = [j["tokens"] for j in js if j.get("tokens")]
        if t:
            print("batch %s %s: %d calls, %d tokens (mean %d, min %d, max %d)" % (name, b["agent"], len(js), sum(t), sum(t) / len(t), min(t), max(t)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("prep", cmd_prep), ("collect", cmd_collect), ("downstream", cmd_downstream),
                     ("grade", cmd_grade), ("sanity", cmd_sanity)):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        s.add_argument("--root", required=True)
        if name in ("prep", "downstream"):
            s.add_argument("--ids", nargs="+", default=["all"])
        if name == "prep":
            s.add_argument("--fixtures", default=DEV)
            s.add_argument("--variants", nargs="+", required=True, choices=["old", "new", "baseline", "original", "degraded"])
            s.add_argument("--runs", type=int, default=1)
            s.add_argument("--new-ref", default="HEAD")
        if name == "downstream":
            s.add_argument("--inputs", type=int, default=0, help="only the first N inputs (dry runs)")
    a = p.parse_args()
    if os.path.abspath(a.root).startswith(REPO + os.sep):
        raise SystemExit("--root must be outside the repo")
    st = State(a.root)
    a.fn(st, a)
    st.save()


if __name__ == "__main__":
    main()
