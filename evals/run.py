"""Runs the Enhance eval around the leaf agents (stdlib only).

Leaves are started by evals/runner.workflow.js, which knows only folder paths.
This script does everything else, so no model decides what counts:

  prep        lay out turn-1 job folders, shuffled and numbered so that nothing in
              a path or prompt says which version is being tested
  collect     read each leaf's exact reply from its transcript, then queue turn 2,
              approval or a retry, or finish the run; updates the ledger
  downstream  put each test input into the extracted prompt, one job per input
  stage2      queue 3 more version 2 rewrites where gate.py says stage 1 left a doubt
  grade       apply assertions and graders to the stored replies
  sanity      S-a and S-b for the held-out tasks
  leafcheck   record that a leaf type runs the committed instructions
  budget      planned and used tokens per line

Everything lives under --root, outside the repo. Any fixture folder other than the
repo's dev set is treated as sealed: only counts are printed, it must match the
manifest, and each version may run on it once (see records.py). One root holds one
eval; its fixtures, skill files and grading code are fixed at the first prep.

When a leaf fails, the cause decides what happens:
  the version (cut off at the token limit, empty answer, a tool call or path outside
    its folder)  -> that rewrite is a hard failure; a task answer counts as wrong
  the harness (no transcript, API error, wrong agent, files not read, another model or
    effort setting than the root's first leaf) -> retried; if it keeps failing there is
    no verdict

The model and effort are compared at run time only. They stay in the scratch root and
are never printed or written to the repo.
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
import records  # noqa: E402
import seal  # noqa: E402

REPO = os.path.dirname(HERE)
V1_REF = "a32d304"
V1_SHA256 = "c5081aaec50f5f5fc3ff6ebeb53eb3a980e9b37ebd051f0cc07386993adfcc2f"
SEED = 20261223
TRANSCRIPTS = os.path.expanduser("~/.claude/projects")
MAX_RETRIES = 2
RUNS = 3  # rewrites per version and fixture on the held-out set, in each stage
STAGE_2_WITHIN = 24 * 3600  # seconds after stage 1; later, the service may have changed
BLINDING = re.compile(r"(?i)(?:^|[^a-z])(?:old|new|v\d|baseline|plain|original|degraded|held-?out|sealed|version|variant)(?:[^a-z]|$)")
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
            "fixtures": None, "sealed": True, "code": None, "identity": None, "nonce": secrets.token_hex(4), "skills": {}, "runs": {}, "jobs": {}, "batches": {}}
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

    def new_batch(self, agent, kind, jobs, line):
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
        self.d["batches"][name] = {"agent": agent, "kind": kind, "count": len(jobs), "line": line}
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


def code_hashes():
    return {n: sha(read(os.path.join(HERE, n))) for n in ("harness.py", "assertions.py", "graders.py")}


def cmd_prep(st, a):
    fixtures = os.path.realpath(a.fixtures)
    lock(st.d, "fixtures", fixtures, "fixture folder")
    lock(st.d, "code", code_hashes(), "version of the grading code")
    st.d["sealed"] = fixtures != os.path.realpath(DEV)
    v1 = skill_at(V1_REF)
    if sha(v1) != V1_SHA256:
        raise SystemExit("v1 SKILL.md is not the pinned file")
    lock(st.d["skills"], "old", v1, "version 1")
    if "new" in a.variants:
        lock(st.d["skills"], "new", skill_at(a.new_ref), "version 2")
    if st.d["sealed"]:
        open_sealed_set(st, a)
    ids = sorted(os.listdir(a.fixtures)) if a.ids == ["all"] else a.ids
    planned = [(fid, v) for fid in ids for v in a.variants if runs_on(v, st.fixture(fid)["kind"], st.d["sealed"])]
    records.check_budget(a.line, prep_cost(planned, a.runs), dev=not st.d["sealed"])
    queue_rewrites(st, planned, a.runs, a.line)
    reserve(st)
    if st.d["sealed"]:
        records.append("prep", sealed_commit=sealed_commit(), root=st.d["nonce"], variants=sorted(a.variants), runs=a.runs,
                       v1=V1_SHA256, v2=sha(st.d["skills"]["new"]) if "new" in a.variants else None)
        print("logged in evals/heldout/RUNS.log; commit it now")


def runs_on(variant, kind, sealed):
    """The original only answers tasks. On the held-out set the plain request gets no answers, so no tasks."""
    if variant in NO_REWRITE:
        return kind == "task"
    return not (sealed and variant == "baseline" and kind == "task")


def prep_cost(planned, runs):
    return sum(runs * records.rewrite_cost(v) for _, v in planned if v not in NO_REWRITE)


def job_cost(st, job):
    """Tokens to expect from a queued job, with the later turns its run will probably take."""
    if "input" in job:
        return records.task_cost()
    variant = st.d["runs"][job["run"]]["variant"]
    return records.rewrite_cost(variant, None if job["turn"] == 1 else 1)


def reserve(st):
    by_line = {}
    for jid, job in st.d["jobs"].items():
        if job["status"] == "open":
            line = st.d["batches"][jid.split("/")[0]]["line"]
            by_line[line] = by_line.get(line, 0) + job_cost(st, job)
    records.reserve(st.d["nonce"], by_line)


def sealed_commit():
    return read(os.path.join(seal.OUT, "SEALED_COMMIT")).strip()


def open_sealed_set(st, a):
    """Everything that must hold before a version may run on the held-out set."""
    seal.refuse_local_copy()
    if not seal.manifest_matches(st.d["fixtures"]):
        raise SystemExit("this folder is not the sealed set; unpack it with seal.py fetch")
    if a.ids != ["all"] and set(a.variants) - set(NO_REWRITE):
        raise SystemExit("versions run on the whole held-out set, not on chosen fixtures")
    if a.runs != (1 if a.variants == ["degraded"] else RUNS):
        raise SystemExit("the held-out set takes %d runs per version (1 for degraded)" % RUNS)
    records.leaves_checked(["enh-leaf-task"] if set(a.variants) <= set(NO_REWRITE) else ["enh-leaf-rewrite", "enh-leaf-task"])
    records.refuse_repeat(sealed_commit(), st.d["nonce"], a.variants, sha(st.d["skills"].get("new") or ""))
    seal.register(st.root)


def queue_rewrites(st, planned, runs, line, extra=False, answers=False):
    todo = []
    for fid, variant in planned:
        fx = st.fixture(fid)
        done = sum(1 for r in st.d["runs"].values() if (r["fixture"], r["variant"]) == (fid, variant))
        for n in range(done + 1, done + runs + 1):
            rid = "%s-%s-%d" % (fid, variant, n)
            run = st.d["runs"][rid] = {"fixture": fid, "variant": variant, "run": n, "replies": [], "status": "open", "prompt": None,
                                       "deliver_turn": None, "ambiguous": False, "violations": [], "extra": extra, "answers": answers or not extra}
            if variant in NO_REWRITE:  # the prompt goes straight to the inputs
                prompt = fx["original"] if variant == "original" else read(os.path.join(fx["dir"], "refs", "degraded.md"))
                run.update(status="done", prompt=prompt)
                continue
            files = dict(work_files(fx), **{"conversation.md": opening(fx, variant)})
            if variant != "baseline":
                files["SKILL.md"] = st.d["skills"][variant]
            todo.append((needs_write_tools(fx), {"run": rid, "turn": 1, "files": files}))
    random.Random(SEED + len(st.d["jobs"])).shuffle(todo)
    announce(st, [st.new_batch("enh-leaf-rewrite", "chat", [j for w, j in todo if not w], line),
                  st.new_batch("enh-leaf-write", "chat", [j for w, j in todo if w], line)])


def announce(st, names):
    for n in filter(None, names):
        b = st.d["batches"][n]
        print("run batch %s: root=%s agent=%s kind=%s count=%d" % (n, st.work, b["agent"], b["kind"], b["count"]))


# --- transcripts ---

def find_transcripts(work):
    """Every leaf the workflow started on this folder: {job id: [parsed, ...]}, usable reply first.

    Only a first message that is exactly the runner's prompt counts, so another agent
    that mentions the folder can't stand in for a leaf. If a batch was run twice, the
    first finished reply is used: running again never re-rolls a result.
    """
    pat = re.compile(r"(?:Act as the assistant in|Read) " + re.escape(work) + r"/(b\d+/\d{3})/(?:conversation|prompt)\.md and ")
    out = {}
    for path in sorted(glob.glob(os.path.join(TRANSCRIPTS, "*", "*", "subagents", "workflows", "*", "agent-*.jsonl"))):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
        m = next(filter(None, (pat.search(first_text(r)) for r in rows if r.get("type") == "user")), None)
        if not m:
            continue
        t = parse_transcript(rows)
        meta = path[:-len(".jsonl")] + ".meta.json"
        t.update(id=os.path.basename(path)[:-len(".jsonl")], age=time.time() - os.path.getmtime(path), started=str(rows[0].get("timestamp", "")),
                 agent=json.loads(read(meta)).get("agentType") if os.path.exists(meta) else None)
        out.setdefault(m.group(1), []).append(t)
    for ts in out.values():
        ts.sort(key=lambda t: (t["end"] in ("unfinished", "API error"), t["started"]))
    return out


def first_text(row):
    content = (row.get("message") or {}).get("content")
    if isinstance(content, list):
        return " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return content or ""


def parse_transcript(rows):
    """How the leaf ended, its reply, its tool calls and its tokens.

    A message is spread over several rows that share an id, so rows are grouped first.
    A finished leaf ends with a hand-back, or with plain text and stop reason end_turn.
    tokens is the size of the last request (its input, cached input and output);
    processed adds up every request, so it counts re-read input again.
    """
    messages, tools = {}, []
    for r in rows:
        if r.get("type") == "assistant":
            msg = r["message"]
            m = messages.setdefault(msg.get("id"), {"blocks": [], "error": False})
            m["blocks"] += [c for c in msg.get("content", []) if isinstance(c, dict)]
            m["stop"], m["usage"] = msg.get("stop_reason"), msg.get("usage", {})
            m["error"] = m["error"] or bool(r.get("isApiErrorMessage"))
    identity = sorted({(str(r["message"].get("model")), str(r.get("effort"))) for r in rows
                       if r.get("type") == "assistant" and not r.get("isApiErrorMessage")})
    end, reply = "unfinished", None
    for m in messages.values():
        calls = [c for c in m["blocks"] if c.get("type") == "tool_use"]
        tools += [(c["name"], c["input"].get("file_path")) for c in calls if c["name"] != "SubagentHandback"]
        backs = [c["input"].get("message") or "" for c in calls if c["name"] == "SubagentHandback"]
        text = "\n".join(c["text"] for c in m["blocks"] if c.get("type") == "text")
        reply = None
        if m["error"]:
            end = "API error"
        elif m["stop"] == "max_tokens":
            end = "cut off"
        elif backs or (m["stop"] == "end_turn" and not calls):
            reply = backs[0] if backs else text
            end = "finished" if reply.strip() else "empty answer"
        else:
            end = "unfinished"
    keys = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    totals = [sum(m["usage"].get(k) or 0 for k in keys) for m in messages.values()]
    return {"end": end, "reply": reply if end == "finished" else None, "tools": tools, "identity": identity,
            "tokens": totals[-1] if totals else 0, "processed": sum(totals)}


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


def problem_with(t, agent, folder, identity=None):
    """(who caused it, what) if this transcript has no usable reply, else (None, None)."""
    if t is None:
        return "harness", "no transcript"
    if t["agent"] != agent:
        return "harness", "wrong agent type"
    if t["end"] in ("API error", "unfinished"):
        return "harness", t["end"]
    if len(t["identity"]) != 1 or (identity and list(t["identity"][0]) != list(identity)):
        return "harness", "other model or effort"
    must = [n for n in ("conversation.md", "SKILL.md", "prompt.md") if os.path.exists(os.path.join(folder, n))]
    got = {os.path.realpath(p) for n, p in t["tools"] if n == "Read" and p and os.path.isabs(p)}
    if any(os.path.realpath(os.path.join(folder, n)) not in got for n in must):
        return "harness", "did not read its files"
    if outside(t["tools"], folder):
        return "version", "left its folder"
    if t["end"] != "finished":
        return "version", t["end"]
    return None, None


def retry_job(st, job, folder):
    """A fresh copy of a failed job, or None when retries are used up or its files changed."""
    work = os.path.join(folder, "work")
    if job.get("retries", 0) >= MAX_RETRIES or tree_hash(work) != job["work_before"]:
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
    queues, counts = {}, {}
    for name, batch in list(st.d["batches"].items()):
        ids = [j for j in st.d["jobs"] if j.startswith(name + "/") and st.d["jobs"][j]["status"] == "open"]
        if not ids:
            continue
        started = [found[j][0] for j in ids if j in found]
        if not started:
            print("batch %s has not been run" % name)
            continue
        if any(t["end"] == "unfinished" and t["age"] < STILL_RUNNING for t in started):
            print("batch %s is still running" % name)
            continue
        if len(started) < len(ids) and not a.give_up:
            print("batch %s: %d of %d leaves have no transcript yet; wait, or use --give-up to retry them" % (name, len(ids) - len(started), len(ids)))
            continue
        for jid in ids:
            job, folder, t = st.d["jobs"][jid], os.path.join(st.work, jid), found.get(jid, [None])[0]
            if st.d["identity"] is None and t and len(t["identity"]) == 1:
                st.d["identity"] = list(t["identity"][0])  # the root's first leaf sets it for all
            cause, what = problem_with(t, batch["agent"], folder, st.d["identity"])
            if t and not cause:
                st.d["last_reply"] = max(st.d.get("last_reply", 0), time.time() - t["age"])
            job["status"], nxt = "ok", None
            if cause == "harness":
                job["status"] = "invalid: " + what
                nxt = retry_job(st, job, folder)
                if nxt is None and batch["kind"] == "chat":
                    st.d["runs"][job["run"]]["status"] = "invalid"
            elif batch["kind"] == "task":
                job["status"], job["reply"] = ("failed: " + what if cause else "ok"), (t["reply"] or "")
            elif cause == "version":
                job["status"] = "failed: " + what
                run = st.d["runs"][job["run"]]
                run["replies"].append("")
                run["violations"].append("did not finish cleanly: " + what)
                run["status"] = "done"
            else:
                nxt = advance(st, job, folder, t["reply"])
            counts[job["status"]] = counts.get(job["status"], 0) + 1
            if nxt:
                queues.setdefault((batch["agent"], batch["kind"], batch["line"]), []).append(nxt)
    ledger(st, found)
    reserve(st)  # what is still open now; the follow-ups below come on top
    more = {}
    for (_, _, line), jobs in queues.items():
        more[line] = more.get(line, 0) + sum(job_cost(st, j) for j in jobs)
    for line, estimate in more.items():
        records.check_budget(line, estimate, dev=not st.d["sealed"])  # a stop leaves state.json as it was: collect again later
    names = [st.new_batch(agent, kind, jobs, line) for (agent, kind, line), jobs in sorted(queues.items())]
    reserve(st)
    print("collected:", counts)
    states = {}
    for r in st.d["runs"].values():
        key = "%s %s" % (r["variant"], r["status"])
        states[key] = states.get(key, 0) + 1
    print("runs:", states)
    announce(st, names)


def last_turn(fx, turn):
    return turn >= fx.get("max_turns", 2)


def reextract(fx, run):
    """(prompt, turn, ambiguous) worked out again from the stored replies."""
    for n, reply in enumerate(run["replies"], 1):
        ex = harness.extract(reply, fx["original"], final=last_turn(fx, n))
        if ex.status == "prompt":
            return ex.prompt, n, ex.ambiguous
        if ex.status == "no_deliverable":
            break
    return None, None, False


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
    ex = harness.extract(reply, fx["original"], final=last_turn(fx, job["turn"]))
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
    jobs, line = [], a.line
    for rid, run in st.d["runs"].items():
        fx = st.fixture(run["fixture"])
        if (fx["kind"] != "task" or run["status"] != "done" or run.get("queued") or not run["answers"]
                or (a.ids != ["all"] and run["fixture"] not in a.ids)):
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
    records.check_budget(line, len(jobs) * records.task_cost(), dev=not st.d["sealed"])
    random.Random(SEED + len(st.d["jobs"])).shuffle(jobs)
    announce(st, [st.new_batch("enh-leaf-task", "task", jobs, line)])
    reserve(st)


OVERRIDES = os.path.join(HERE, "heldout", "CHECK_OVERRIDES.json")


def overrides():
    """Committed outcomes of the blind review: checks found wrong, and prompt picks confirmed
    (each as {"root", "run", "reply_sha256"}, so a confirmation fits one reply only)."""
    return json.loads(read(OVERRIDES)) if os.path.exists(OVERRIDES) else {"removed": [], "picks_confirmed": []}


def hard_flags(rows, removed=()):
    """{(fixture, check): v2 failures} where v1 passed the hard check in every run.
    One failure asks for a repeat; two or more block at once.
    rows: stage 1 only."""
    failed = {"old": {}, "new": {}}
    for x in rows:
        if x["variant"] in failed and (x["tier"], x["tag"]) == ("hard", "neutral") and (x["fixture"], x["assertion"]) not in removed:
            key = (x["fixture"], x["assertion"])
            failed[x["variant"]][key] = failed[x["variant"]].get(key, 0) + (not x["passed"])
    return {k: n for k, n in sorted(failed["new"].items()) if n and failed["old"].get(k) == 0}


def cmd_stage2(st, a):
    """Queue what gate.py asks for, in this root, right after stage 1. Nobody chooses the fixtures.
    For a re-run root, --first names v1's root."""
    import gate
    needs = gate.stage_two_needs(st, State(a.first) if a.first else None)
    if any(r["extra"] for r in st.d["runs"].values()):
        raise SystemExit("stage 2 was already queued in this root")
    print("fixtures for stage 2: %d, with answers: %d" % (len(needs), sum(needs.values())))
    if not needs:
        return
    if time.time() - st.d["last_reply"] > STAGE_2_WITHIN:
        raise SystemExit("stage 1 ended more than a day ago, so stage 2 could be measuring another service; no verdict")
    cost = prep_cost([(f, "new") for f in needs], RUNS) + sum(needs.values()) * RUNS * 8 * records.task_cost()
    records.check_budget(a.line, cost, dev=not st.d["sealed"])
    for answers in (False, True):
        chosen = [(f, "new") for f, w in sorted(needs.items()) if w == answers]
        if chosen:
            queue_rewrites(st, chosen, RUNS, a.line, extra=True, answers=answers)
    reserve(st)
    if st.d["sealed"]:
        records.append("stage 2", sealed_commit=sealed_commit(), root=st.d["nonce"], fixtures=len(needs), with_answers=sum(needs.values()), v2=sha(st.d["skills"]["new"]))


def grade_run(fx, run):
    """[(name, tier, tag, from, passed)] for one finished rewrite run."""
    replies = run["replies"]
    reply = replies[run["deliver_turn"] - 1] if run["deliver_turn"] else (replies[-1] if replies else "")
    clean = not any(v.startswith("did not finish") for v in run["violations"])
    whole = run["prompt"] is not None and harness.fence_intact(harness.chosen_block(reply, fx["original"])[0])
    rows = [("deliverable", "hard", "neutral", "PR-B", run["prompt"] is not None),
            ("clean_finish", "hard", "neutral", "PR-B", clean),
            ("fence_intact", "hard", "neutral", "PR-C3", whole)]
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
        base = {"run": rid, "fixture": run["fixture"], "variant": run["variant"], "extra": run["extra"]}
        if run["variant"] not in NO_REWRITE:
            if reextract(fx, run) != (run["prompt"], run["deliver_turn"], run["ambiguous"]):
                raise SystemExit("a stored prompt no longer matches its reply: the grading code changed after collection")
            rows += [dict(base, **dict(zip(("assertion", "tier", "tag", "from", "passed"), r))) for r in grade_run(fx, run)]
        if fx["kind"] == "task" and run.get("queued"):
            kind, args = graders.load_grader(fx["dir"])
            if kind == "python_tests" and seal.unpacked():
                raise SystemExit("this grader runs model-written code; first remove the folders with held-out text (seal.py remove)")
            data = inputs_of(fx)
            results = {i: False for i in run.get("lost_inputs", [])}
            for job in st.d["jobs"].values():
                if job["run"] == rid and "input" in job and job["status"].startswith("failed"):
                    results[job["input"]] = False
                elif job["run"] == rid and "input" in job and job["status"] == "ok":
                    results[job["input"]] = graders.grade(kind, job["reply"], data[job["input"]]["expected"], args)
            down += [dict(base, input=i, passed=p) for i, p in sorted(results.items())]
    return {"assertions": rows, "downstream": down}


def cmd_grade(st, a):
    result = compute_grades(st)
    write(os.path.join(st.root, "grades.json"), json.dumps(result, indent=1))
    report(st, result)


SANITY = os.path.join(HERE, "heldout", "SANITY.json")
GAP = 0.25  # S-a: how far the original's pass rate must beat the worse prompt's
LOW = 21  # S-b: original passes, of 24


def sanity_verdict(original, degraded):
    """original: passes of 24. degraded: passes of 8. S-a needs a 25-point gap in pass rate."""
    return {"S-a": original / 24 - degraded / 8 >= GAP, "S-b": original >= LOW}


def cmd_sanity(st, a):
    """Per task, only pass or fail is printed; counts go to the committed SANITY.json."""
    if st.d["sealed"]:
        if not seal.manifest_matches(st.d["fixtures"]):
            raise SystemExit("fixtures differ from the sealed manifest")
        if os.path.exists(SANITY) and json.loads(read(SANITY))["sealed_commit"] == sealed_commit():
            raise SystemExit("SANITY.json already records this sealed set; a second sanity run would be a re-roll")
    down, out = compute_grades(st)["downstream"], {}
    for fid in sorted({x["fixture"] for x in down}):
        got = {v: [x["passed"] for x in down if (x["fixture"], x["variant"]) == (fid, v)] for v in NO_REWRITE}
        if (len(got["original"]), len(got["degraded"])) != (24, 8):
            raise SystemExit("%s: needs 24 original and 8 degraded answers, has %d and %d" % (fid, len(got["original"]), len(got["degraded"])))
        o, d = sum(got["original"]), sum(got["degraded"])
        out[fid] = dict(sanity_verdict(o, d), original=o, degraded=d)
        print(fid, {k: out[fid][k] for k in ("S-a", "S-b")})
    if st.d["sealed"]:
        graded = sha(json.dumps(down, sort_keys=True))
        write(SANITY, json.dumps({"sealed_commit": sealed_commit(), "root": st.d["nonce"], "answers_sha256": graded, "tasks": out}, indent=1) + "\n")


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


LEDGER_FIELDS = ["job", "fixture", "variant", "run", "turn", "input", "line", "used", "status", "tokens", "tokens_processed", "tool_calls", "reply_sha256", "transcript"]


def ledger(st, found):
    """One row per leaf that ran, including duplicates and failures, plus the committed tally."""
    rows, by_line = [], {}
    for jid in sorted(found):
        j = st.d["jobs"].get(jid)
        if j is None or j["status"] == "open":
            continue
        r, line = st.d["runs"][j["run"]], st.d["batches"][jid.split("/")[0]]["line"]
        for n, t in enumerate(found[jid]):
            rows.append([jid, r["fixture"], r["variant"], r["run"], j.get("turn", ""), j.get("input", ""), line, "yes" if n == 0 else "duplicate",
                         j["status"], t["tokens"], t["processed"], len(t["tools"]), sha(t["reply"]) if t["reply"] else "", t["id"]])
            c = by_line.setdefault(line, [0, 0, 0])
            c[0], c[1], c[2] = c[0] + 1, c[1] + t["tokens"], c[2] + t["processed"]
    kind = "held-out" if st.d["sealed"] else "dev"
    for path in [os.path.join(st.root, "ledger.csv")] + ([] if st.d["sealed"] else [os.path.join(os.path.dirname(records.TALLY), "%s.csv" % st.d["nonce"])]):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(LEDGER_FIELDS)
            w.writerows(rows)
    records.save_tally(st.d["nonce"], kind, by_line)
    for line, (n, tokens, processed) in sorted(by_line.items()):
        print("line %r: %d calls, %d tokens (%d processed) in this root" % (line, n, tokens, processed))


def cmd_leafcheck(st, a):
    """Record what a leaf said its first instruction is, if it matches the committed file."""
    digest, sentence = records.agent_file(a.agent)
    if " ".join(a.said.split()).rstrip(".") != " ".join(sentence.split()).rstrip("."):
        raise SystemExit("MISMATCH: this session runs other instructions for %s; start a new session" % a.agent)
    folders, seen = [os.path.expanduser("~/.claude"), REPO], []
    while os.path.dirname(folders[-1]) != folders[-1]:
        folders.append(os.path.dirname(folders[-1]))
    seen = [os.path.join(d, n) for d in folders for n in ("CLAUDE.md", "CLAUDE.local.md") if os.path.exists(os.path.join(d, n))]
    records.append("leafcheck", agent=a.agent, sha256=digest, claude_md_files=len(seen))
    print("recorded; CLAUDE.md files a leaf could inherit: %s" % (seen or "none"))


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    commands = {"prep": cmd_prep, "collect": cmd_collect, "downstream": cmd_downstream, "stage2": cmd_stage2,
                "grade": cmd_grade, "sanity": cmd_sanity}
    for name, fn in commands.items():
        s = sub.add_parser(name)
        s.set_defaults(fn=fn)
        s.add_argument("--root", required=True)
        if name in ("prep", "downstream"):
            s.add_argument("--ids", nargs="+", default=["all"])
        if name in ("prep", "downstream", "stage2"):
            s.add_argument("--line", required=True, help="budget line, from evals/budget.json")
        if name == "prep":
            s.add_argument("--fixtures", default=DEV)
            s.add_argument("--variants", nargs="+", required=True, choices=["old", "new", "baseline", "original", "degraded"])
            s.add_argument("--runs", type=int, default=1)
            s.add_argument("--new-ref", default="HEAD")
        if name == "downstream":
            s.add_argument("--inputs", type=int, default=0, help="only the first N inputs (dry runs)")
        if name == "collect":
            s.add_argument("--give-up", action="store_true", help="retry leaves that never started")
        if name == "stage2":
            s.add_argument("--first", help="root that holds v1's runs, for the held-out re-run")
    sub.add_parser("budget").set_defaults(fn=lambda st, a: records.print_budget())
    s = sub.add_parser("leafcheck")
    s.set_defaults(fn=cmd_leafcheck)
    s.add_argument("--agent", required=True)
    s.add_argument("--said", required=True, help="the first sentence the leaf reported")
    return p


def main():
    a = parser().parse_args()
    if not hasattr(a, "root"):
        return a.fn(None, a)
    if os.path.abspath(a.root).startswith(REPO + os.sep):
        raise SystemExit("--root must be outside the repo")
    if BLINDING.search(os.path.basename(os.path.abspath(a.root))):
        raise SystemExit("leaves see --root, so its name must not hint at a version or the held-out set")
    st = State(a.root)
    a.fn(st, a)
    st.save()


if __name__ == "__main__":
    main()
