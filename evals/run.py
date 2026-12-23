"""Runs the Enhance eval around the leaf agents (stdlib only).

Leaves are started by evals/runner.workflow.js, which knows only folder paths.
This script does everything else, so no model decides what counts:

  prep        lay out turn-1 job folders, shuffled and numbered so that nothing in
              a path or prompt says which version is being tested
  collect     read each leaf's exact reply from its transcript, check it stayed in
              its folder, then queue turn 2 / approval / a retry, or finish the run
  downstream  put each test input into the extracted prompt, one job per input
  grade       apply assertions and graders; write rows and token totals

Everything lives under --root, outside the repo. With a sealed set, only counts are
printed. Order: prep, workflow, collect (repeat while it queues batches),
downstream, workflow, collect, grade.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys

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
            "fixtures": None, "sealed": False, "skills": {}, "runs": {}, "jobs": {}, "batches": {}}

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
            folder = os.path.join(self.root, jid)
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


def cmd_prep(st, a):
    st.d["fixtures"], st.d["sealed"] = os.path.abspath(a.fixtures), a.sealed
    v1 = subprocess.run(["git", "-C", REPO, "show", V1_REF + ":SKILL.md"], capture_output=True, check=True, text=True).stdout
    assert sha(v1) == V1_SHA256, "v1 SKILL.md is not the pinned file"
    st.d["skills"]["old"] = v1
    if "new" in a.variants:
        st.d["skills"]["new"] = subprocess.run(["git", "-C", REPO, "show", a.new_ref + ":SKILL.md"],
                                               capture_output=True, check=True, text=True).stdout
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
        print("run batch %s: agent=%s kind=%s count=%d" % (n, b["agent"], b["kind"], b["count"]))


# --- transcripts ---

def find_transcripts(root):
    """Map job id -> newest finished transcript whose first message names that job's folder."""
    pat = re.compile(re.escape(root) + r"/(b\d+/\d{3})/")
    out = {}
    for path in sorted(glob.glob(os.path.join(TRANSCRIPTS, "*", "**", "agent-*.jsonl"), recursive=True), key=os.path.getmtime):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
        first = next((r for r in rows if r.get("type") == "user"), None)
        m = pat.search(json.dumps(first, ensure_ascii=False)) if first else None
        if m:
            parsed = parse_transcript(rows)
            if parsed["reply"]:
                out[m.group(1)] = parsed
    return out


def parse_transcript(rows):
    reply, tools, usage = None, [], {}
    for r in rows:
        if r.get("type") != "assistant":
            continue
        msg = r["message"]
        usage[msg.get("id")] = msg.get("usage", {})
        texts = [c["text"] for c in msg.get("content", []) if c.get("type") == "text" and c["text"].strip()]
        for c in msg.get("content", []):
            if c.get("type") != "tool_use":
                continue
            if c["name"] == "SubagentHandback":
                reply = c["input"].get("message")
            else:
                tools.append((c["name"], c["input"].get("file_path")))
        if texts and not any(c.get("type") == "tool_use" for c in msg.get("content", [])):
            reply = texts[-1]
    last = list(usage.values())[-1] if usage else {}
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    total = lambda u: sum(u.get(k) or 0 for k in keys)
    return {"reply": reply, "tools": tools, "tokens": total(last), "processed": sum(map(total, usage.values()))}


def outside(tools, folder):
    """Tool calls that touched anything other than the job's own folder."""
    folder = os.path.realpath(folder)
    bad = []
    for name, path in tools:
        full = os.path.realpath(os.path.join(folder, "work", path)) if path else ""
        if name not in ("Read", "Write", "Edit") or not (full + os.sep).startswith(folder + os.sep):
            bad.append(name)
    return bad


# --- collect ---

def cmd_collect(st, a):
    found = find_transcripts(st.root)
    chat, write_, task = [], [], []
    counts = {}
    for jid, job in list(st.d["jobs"].items()):
        if job["status"] != "open":
            continue
        folder = os.path.join(st.root, jid)
        t = found.get(jid)
        kind = st.d["batches"][jid.split("/")[0]]
        problem = "no reply" if t is None else "left its folder" if outside(t["tools"], folder) else None
        if t:
            job.update(tokens=t["tokens"], processed=t["processed"], tool_calls=len(t["tools"]))
        if problem:
            job["status"] = "invalid: " + problem
            counts[job["status"]] = counts.get(job["status"], 0) + 1
            retry = {k: v for k, v in job.items() if k in ("run", "turn", "input", "approval")}
            retry["retries"] = job.get("retries", 0) + 1
            if retry["retries"] > MAX_RETRIES:
                run = st.d["runs"][job["run"]]
                run["status"] = "invalid"
                continue
            names = [n for n in ("conversation.md", "SKILL.md", "prompt.md") if os.path.exists(os.path.join(folder, n))]
            retry["files"] = {n: read(os.path.join(folder, n)).replace(os.path.join(folder, "SKILL.md"), "SKILL_PATH") for n in names}
            if os.path.isdir(os.path.join(folder, "work")):
                if tree_hash(os.path.join(folder, "work")) != job["work_before"]:
                    raise SystemExit("job %s changed files before failing; re-prep its run by hand" % jid)
                retry["copy_work"] = os.path.join(folder, "work")
            (task if kind["kind"] == "task" else write_ if kind["agent"] == "enh-leaf-write" else chat).append(retry)
            continue
        job["status"] = "ok"
        counts["ok"] = counts.get("ok", 0) + 1
        if kind["kind"] == "task":
            job["reply"] = t["reply"]
            continue
        nxt = advance(st, job, folder, t["reply"])
        if nxt:
            (write_ if kind["agent"] == "enh-leaf-write" else chat).append(nxt)
    names = [st.new_batch("enh-leaf-rewrite", "chat", chat), st.new_batch("enh-leaf-write", "chat", write_),
             st.new_batch("enh-leaf-task", "task", task)]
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
    ex = harness.extract(reply, run["variant"])
    if ex.status == "no_prompt" and job["turn"] < min(2, fx.get("max_turns", 2)):
        say = read(os.path.join(fx["dir"], "answers.md")).replace("TARGET_MODEL", TARGET)
    elif ex.status == "prompt":
        run["prompt"], run["deliver_turn"] = ex.prompt, len(run["replies"])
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


def cmd_grade(st, a):
    rows, down = [], {}
    for rid, run in st.d["runs"].items():
        fx = st.fixture(run["fixture"])
        if run["status"] != "done":
            continue
        if run["variant"] not in NO_REWRITE:
            rows += [dict(zip(("run", "fixture", "variant", "assertion", "tier", "tag", "from", "passed"),
                              (rid, run["fixture"], run["variant"]) + r)) for r in grade_run(fx, run)]
        if fx["kind"] == "task" and run.get("queued"):
            kind, args = graders.load_grader(fx["dir"])
            data = inputs_of(fx)
            for i in run.get("lost_inputs", []):
                down[(rid, i)] = False
            for job in st.d["jobs"].values():
                if job["run"] == rid and "input" in job and job["status"] == "ok":
                    down[(rid, job["input"])] = graders.grade(kind, job["reply"], data[job["input"]]["expected"], args)
    result = {"assertions": rows, "downstream": [{"run": r, "input": i, "passed": p} for (r, i), p in sorted(down.items())]}
    write(os.path.join(st.root, "grades.json"), json.dumps(result, indent=1))
    report(st, result)
    ledger(st, result)


def report(st, result):
    """Counts per version. For a sealed set this is all that is ever printed."""
    for v in sorted({r["variant"] for r in st.d["runs"].values()}):
        mine = [r for r in result["assertions"] if r["variant"] == v]
        c = lambda f: "%d/%d" % (sum(r["passed"] for r in mine if f(r)), sum(1 for r in mine if f(r)))
        d = [x["passed"] for x in result["downstream"] if st.d["runs"][x["run"]]["variant"] == v]
        print("%-8s hard-neutral %s  soft (not feature) %s  style %s  feature %s  downstream %d/%d" % (
            v, c(lambda r: r["tier"] == "hard" and r["tag"] == "neutral"),
            c(lambda r: r["tier"] == "soft" and r["tag"] != "feature"),
            c(lambda r: r["tag"] == "style"), c(lambda r: r["tag"] == "feature"), sum(d), len(d)))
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
    for name, fn in (("prep", cmd_prep), ("collect", cmd_collect), ("downstream", cmd_downstream), ("grade", cmd_grade)):
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        s.add_argument("--root", required=True)
        if name in ("prep", "downstream"):
            s.add_argument("--ids", nargs="+", default=["all"])
        if name == "prep":
            s.add_argument("--fixtures", default=os.path.join(HERE, "fixtures", "dev"))
            s.add_argument("--variants", nargs="+", required=True, choices=["old", "new", "baseline", "original", "degraded"])
            s.add_argument("--runs", type=int, default=1)
            s.add_argument("--new-ref", default="HEAD")
            s.add_argument("--sealed", action="store_true")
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
