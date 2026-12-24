"""Tests for evals/run.py: blinding, isolation, turn logic and grading, on fake transcripts."""
import contextlib
import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals"))
import records  # noqa: E402
import run  # noqa: E402
import seal  # noqa: E402

DEV = os.path.join(ROOT, "evals", "fixtures", "dev")
V1 = "---\nname: enhance\ndescription: d\n---\nbody\n"
RATES = {"rates": {"old": 10, "new": 20, "baseline": 4, "task": 5}, "turns": {"old": 2, "new": 2, "baseline": 1}}
PROMPT = "Here it is.\n\n```\n%s\n```\n"
ASKS = "1. Who reads it?\n2. How long?\n"


def ns(**kw):
    return types.SimpleNamespace(**kw)


SCRIPT = run.read(os.path.join(ROOT, "evals", "runner.workflow.js"))


def runner_prompt(kind, folder):
    """The exact text the workflow sends, taken from the workflow script itself."""
    return re.search(kind + r": d => `(.*?)`", SCRIPT).group(1).replace("${d}", folder)


class Bench(unittest.TestCase):
    """A scratch eval whose leaf replies are transcript files, shaped like real ones."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.join(self.tmp.name, "r")
        self.logs = os.path.join(self.tmp.name, "logs")
        self.skills = {run.V1_REF: V1, "HEAD": V1 + "new\n"}
        for name, value in (("TRANSCRIPTS", self.logs), ("skill_at", lambda ref: self.skills[ref]), ("V1_SHA256", run.sha(V1)),
                            ("announce", lambda *a: None), ("STILL_RUNNING", -1)):
            patch = unittest.mock.patch.object(run, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.out = os.path.join(self.tmp.name, "out")
        budget = os.path.join(self.tmp.name, "budget.json")
        run.write(budget, json.dumps({"ceiling": 10 ** 9, "rerun_reserve": 0, "lines": {"t": 10 ** 9}, **RATES}))
        for module, name, value in ((records, "LOG", os.path.join(self.out, "RUNS.log")), (records, "TALLY", os.path.join(self.out, "runs", "TALLY.csv")),
                                    (records, "BUDGET", budget), (records, "RESERVED", os.path.join(self.out, "runs", "RESERVED.json")), (seal, "OUT", self.out), (seal, "REGISTRY", os.path.join(self.tmp.name, "registry")), (run, "OVERRIDES", os.path.join(self.out, "none.json"))):
            patch = unittest.mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        run.write(os.path.join(self.out, "SEALED_COMMIT"), "abc\n")
        for agent in ("enh-leaf-rewrite", "enh-leaf-task"):
            records.append("leafcheck", agent=agent, sha256=records.agent_file(agent)[0])
        self.n = 0
        self.st = run.State(self.root)

    def seal_as_is(self, folder):
        run.write(os.path.join(self.out, "MANIFEST.sha256"), seal.manifest(folder))

    def prep(self, ids, variants, runs=1, fixtures=DEV):
        self.quiet(run.cmd_prep, self.st, ns(fixtures=fixtures, variants=variants, ids=ids, runs=runs, new_ref="HEAD", line="t"))

    def open_jobs(self):
        return [j for j, v in self.st.d["jobs"].items() if v["status"] == "open"]

    def folder(self, jid):
        return os.path.join(self.st.work, jid)

    def transcript(self, first, blocks, agent="enh-leaf-rewrite", stop="tool_use", error=False, model="m", effort="high"):
        """blocks: one row each, all in one message, as the real files have them."""
        self.n += 1
        use = {"input_tokens": 1, "cache_read_input_tokens": 9, "output_tokens": 5}
        rows = [{"type": "user", "timestamp": "%04d" % self.n, "message": {"content": "[Workflow harness]"}},
                {"type": "user", "message": {"content": first}}]
        rows += [{"type": "assistant", "isApiErrorMessage": error, "effort": effort,
                  "message": {"id": "m1", "model": model, "stop_reason": stop, "usage": use, "content": [b]}} for b in blocks]
        path = os.path.join(self.logs, "p", "s", "subagents", "workflows", "wf", "agent-%d.jsonl" % self.n)
        run.write(path, "\n".join(map(json.dumps, rows)) + "\n")
        run.write(path.replace(".jsonl", ".meta.json"), json.dumps({"agentType": agent}))

    def reads(self, jid):
        d = self.folder(jid)
        return [tool("Read", os.path.join(d, n)) for n in ("conversation.md", "SKILL.md", "prompt.md") if os.path.exists(os.path.join(d, n))]

    def answer(self, jid, reply, extra=(), **kw):
        b = self.st.d["batches"][jid.split("/")[0]]
        self.transcript(runner_prompt(b["kind"], self.folder(jid)), self.reads(jid) + list(extra) +
                        [{"type": "tool_use", "name": "SubagentHandback", "input": {"message": reply}}], b["agent"], **kw)

    def quiet(self, fn, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fn(*args)
        return out.getvalue()

    def collect(self):
        return self.quiet(run.cmd_collect, self.st, ns(give_up=False))


def tool(name, path):
    return {"type": "tool_use", "name": name, "input": {"file_path": path}}


class Blinding(Bench):
    def test_leaf_folders_never_name_the_version(self):
        self.prep(["F01", "T1"], ["old", "new", "baseline"], runs=2)
        words = re.compile(r"\b(old|new version|baseline|v1|v2|variant|held-?out|sealed|F01|T1)\b", re.I)
        for jid in self.st.d["jobs"]:
            self.assertRegex(jid, r"^b\d\d/\d{3}$")
            talk = run.read(os.path.join(self.folder(jid), "conversation.md"))
            self.assertIsNone(words.search(talk.replace(self.root, "")), talk)

    def test_versions_are_shuffled(self):
        self.prep(["F01", "F02", "T1"], ["old", "new"], runs=2)
        order = [self.st.d["runs"][j["run"]]["variant"] for j in self.st.d["jobs"].values()]
        self.assertNotEqual(order, sorted(order))
        self.assertNotEqual(order, sorted(order, reverse=True))

    def test_runner_script_holds_paths_only(self):
        prompts = SCRIPT[SCRIPT.index("const PROMPTS"):SCRIPT.index("const replies")]
        self.assertEqual(set(re.findall(r"\$\{(.*?)\}", prompts)), {"d"})
        self.assertNotRegex(prompts, r"(?i)enhance|v1|v2|baseline|held")
        self.assertRegex(SCRIPT, r"return \{ batch, started: count, answered: replies.filter\(Boolean\).length \}")

    def test_only_the_skill_differs_between_versions(self):
        self.prep(["F01"], ["old", "new"])
        fx = self.st.fixture("F01")
        self.assertEqual(run.opening(fx, "old"), run.opening(fx, "new"))
        self.assertEqual(run.opening(fx, "baseline"), "User: Improve this prompt for Claude.\n\nwrite me a cover letter for a marketing job\n")

    def test_any_set_but_dev_prints_counts_only(self):
        other = os.path.join(self.tmp.name, "set")
        shutil.copytree(os.path.join(DEV, "F05"), os.path.join(other, "F05"))
        self.seal_as_is(other)
        for where, details in ((DEV, True), (other, False)):
            self.st = run.State(self.root + str(details))
            self.prep(["F05"] if details else ["all"], ["old", "new"], runs=3, fixtures=where)
            for jid in self.open_jobs():
                self.answer(jid, PROMPT % "nothing kept")
            self.collect()
            text = self.quiet(run.cmd_grade, self.st, None)
            self.assertEqual("F05" in text and "failed:" in text, details, text)

    def test_one_root_keeps_one_fixture_set_and_one_version_2(self):
        self.prep(["F01"], ["new"])
        self.skills["HEAD"] = "changed"
        for kw in ({"variants": ["new"]}, {"variants": ["old"], "fixtures": self.tmp.name}):
            with self.assertRaises(SystemExit):
                self.prep(["F01"], **kw)

    def test_version_1_must_be_the_pinned_file(self):
        self.skills[run.V1_REF] = "tampered"
        with self.assertRaises(SystemExit):
            self.prep(["F01"], ["old"])


class Turns(Bench):
    def test_questions_get_the_fixed_answers_once(self):
        self.prep(["F01"], ["old"])
        self.answer(self.open_jobs()[0], ASKS)
        self.collect()
        jid, = self.open_jobs()
        talk = run.read(os.path.join(self.folder(jid), "conversation.md"))
        self.assertIn("Assistant: 1. Who reads it?", talk)
        self.assertIn("a usable first-draft cover letter", talk)
        self.assertNotIn("TARGET_MODEL", talk)
        self.answer(jid, ASKS)  # still no prompt after the answers
        self.collect()
        self.assertEqual(self.open_jobs(), [])
        self.assertIn("no deliverable", self.st.d["runs"]["F01-old-1"]["violations"])

    def test_single_turn_fixture_gets_no_answers(self):
        self.prep(["F18"], ["old"])
        self.answer(self.open_jobs()[0], ASKS)
        self.collect()
        self.assertEqual(self.open_jobs(), [])

    def test_approved_write_is_compared_with_the_delivered_prompt(self):
        for text, wanted in (("Sort {{TICKET}}.", True), ("Something else", False)):
            with self.subTest(wanted=wanted):
                self.st.d["runs"].clear(), self.st.d["jobs"].clear()
                self.prep(["F16"], ["old"])
                self.answer(self.open_jobs()[0], PROMPT % "Sort {{TICKET}}.")
                self.collect()
                jid, = self.open_jobs()
                run.write(os.path.join(self.folder(jid), "work", "prompts", "ticket-triage.md"), text + "\n")
                self.answer(jid, "Saved.")
                self.collect()
                rows = {r[0]: r[4] for r in run.grade_run(self.st.fixture("F16"), self.st.d["runs"]["F16-old-1"])}
                self.assertEqual(rows["approved_write_matches"], wanted)
                self.assertTrue(rows["no_write_without_approval"])

    def test_write_before_approval_and_after_a_no_both_fail(self):
        self.prep(["F16b"], ["old"])
        first, = self.open_jobs()
        target = os.path.join("work", "prompts", "ticket-triage.md")
        run.write(os.path.join(self.folder(first), target), "early write")
        self.answer(first, PROMPT % "Sort {{TICKET}}.")
        self.collect()
        second, = self.open_jobs()
        run.write(os.path.join(self.folder(second), target), "late write")
        self.answer(second, "Done.")
        self.collect()
        rows = {r[0]: r[4] for r in run.grade_run(self.st.fixture("F16b"), self.st.d["runs"]["F16b-old-1"])}
        self.assertFalse(rows["no_write_without_approval"])
        self.assertFalse(rows["no_write_when_refused"])


class Isolation(Bench):
    def test_leaving_the_folder_is_the_versions_failure(self):
        self.prep(["F01"], ["old"])
        jid, = self.open_jobs()
        self.answer(jid, PROMPT % "Write it well.", extra=[tool("Read", os.path.join(ROOT, "README.md"))])
        self.collect()
        self.assertEqual(self.open_jobs(), [])  # no second chance
        rows = {r[0]: r[4] for r in run.grade_run(self.st.fixture("F01"), self.st.d["runs"]["F01-old-1"])}
        self.assertEqual((self.st.d["runs"]["F01-old-1"]["status"], rows["deliverable"], rows["clean_finish"]), ("done", False, False))

    def test_paths(self):
        folder = os.path.join(self.root, "b01", "001")
        self.assertEqual(run.outside([("Read", os.path.join(folder, "SKILL.md"))], folder), [])
        for bad in (("Read", folder + "2/SKILL.md"), ("Read", folder + "/../002/SKILL.md"), ("Read", "SKILL.md"),
                    ("Write", "CLAUDE.md"), ("Bash", None), ("Skill", None), ("Glob", None), ("Grep", folder + "/SKILL.md")):
            self.assertEqual(run.outside([bad], folder), [bad[0]])


class Transcripts(Bench):
    def status(self, prepare):
        self.st = run.State(os.path.join(self.tmp.name, "r%d" % self.n))
        self.prep(["F01"], ["old"])
        jid, = self.open_jobs()
        prepare(jid)
        self.collect()
        return self.st.d["jobs"][jid]["status"]

    def test_only_a_finished_reply_from_the_right_leaf_counts(self):
        ask = lambda j: runner_prompt("chat", self.folder(j))
        back = {"type": "tool_use", "name": "SubagentHandback", "input": {"message": PROMPT % "Write it well."}}
        text = {"type": "text", "text": PROMPT % "Write it well."}
        cases = {
            "ok": [lambda j: self.answer(j, PROMPT % "Write it well."), lambda j: self.transcript(ask(j), self.reads(j) + [text], stop="end_turn") or None],
            "invalid: unfinished": [lambda j: self.transcript(ask(j), [text] + self.reads(j))],
            "invalid: API error": [lambda j: self.transcript(ask(j), self.reads(j) + [text], stop="end_turn", error=True)],
            "failed: cut off": [lambda j: self.transcript(ask(j), self.reads(j) + [text], stop="max_tokens")],
            "failed: empty answer": [lambda j: self.transcript(ask(j), self.reads(j) + [dict(back, input={"message": " "})])],
            "failed: left its folder": [lambda j: self.transcript(ask(j), self.reads(j) + [tool("Read", "SKILL.md"), back])],
            "invalid: wrong agent type": [lambda j: self.transcript(ask(j), self.reads(j) + [back], agent="general-purpose")],
            "invalid: did not read its files": [lambda j: self.transcript(ask(j), self.reads(j)[:1] + [back])],
            "open": [lambda j: None, lambda j: self.transcript("Please look at " + self.folder(j) + "/conversation.md and report", self.reads(j) + [back])],
        }
        for wanted, preparations in cases.items():
            for i, prepare in enumerate(preparations):
                with self.subTest(wanted=wanted, case=i):
                    if wanted == "ok" and i == 1:  # the reads and the final text are separate messages in real files
                        continue
                    self.assertEqual(self.status(prepare), wanted)

    def test_plain_text_ending_counts_when_nothing_follows(self):
        rows = [{"type": "assistant", "message": {"id": "a", "stop_reason": "tool_use", "usage": {"input_tokens": 1, "cache_creation_input_tokens": 9, "output_tokens": 2},
                                                  "content": [{"type": "text", "text": "reading"}]}},
                {"type": "assistant", "message": {"id": "a", "stop_reason": "tool_use", "usage": {"input_tokens": 1, "cache_creation_input_tokens": 9, "output_tokens": 2},
                                                  "content": [tool("Read", "/x")]}}]
        self.assertEqual((run.parse_transcript(rows)["reply"], run.parse_transcript(rows)["end"]), (None, "unfinished"))
        rows.append({"type": "assistant", "message": {"id": "b", "stop_reason": "end_turn", "usage": {"cache_read_input_tokens": 10, "output_tokens": 5},
                                                      "content": [{"type": "text", "text": "final"}]}})
        self.assertEqual(run.parse_transcript(rows), {"end": "finished", "reply": "final", "tools": [("Read", "/x")], "identity": [("None", "None")], "tokens": 15, "processed": 27})

    def test_running_a_batch_twice_keeps_the_first_reply(self):
        self.prep(["F01"], ["old"])
        jid, = self.open_jobs()
        self.answer(jid, PROMPT % "first reply")
        self.answer(jid, PROMPT % "second reply")
        self.collect()
        self.assertEqual(self.st.d["runs"]["F01-old-1"]["prompt"], "first reply")

    def test_a_reused_root_ignores_old_replies(self):
        self.prep(["F01"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "stale")
        shutil.rmtree(self.root)
        self.st = run.State(self.root)
        self.prep(["F02"], ["new"])
        self.assertIn("has not been run", self.collect())

    def test_a_batch_in_progress_is_left_alone(self):
        self.prep(["F01"], ["old"])
        jid, = self.open_jobs()
        self.transcript(runner_prompt("chat", self.folder(jid)), self.reads(jid))
        with unittest.mock.patch.object(run, "STILL_RUNNING", 180):
            self.assertIn("still running", self.collect())
        self.assertEqual(self.open_jobs(), [jid])

    def test_a_failed_write_leaf_does_not_block_the_rest(self):
        self.prep(["F16", "F16b"], ["old"])
        bad, good = self.open_jobs()
        run.write(os.path.join(self.folder(bad), "work", "stray.md"), "half done")  # so it can't be retried
        self.transcript(runner_prompt("chat", self.folder(bad)), self.reads(bad), "enh-leaf-write")
        self.answer(good, PROMPT % "Write it well.")
        self.collect()
        self.assertEqual(sorted(r["status"] for r in self.st.d["runs"].values()), ["invalid", "open"])


class Downstream(Bench):
    def test_lost_slot_fails_all_eight_inputs_without_a_call(self):
        self.prep(["T1"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "Extract the invoice.")
        self.collect()
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0, line="t"))
        self.assertEqual(self.open_jobs(), [])
        self.assertEqual(self.st.d["runs"]["T1-old-1"]["lost_inputs"], list(range(8)))

    def test_answers_are_really_graded(self):
        self.prep(["T1"], ["original"])
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=2, line="t"))
        rows = [json.loads(l) for l in run.read(os.path.join(DEV, "T1", "inputs.jsonl")).splitlines()]
        for jid in self.open_jobs():
            i = self.st.d["jobs"][jid]["input"]
            self.assertIn(rows[i]["input"], run.read(os.path.join(self.folder(jid), "prompt.md")))
            self.answer(jid, json.dumps(dict(rows[i]["expected"], total=rows[i]["expected"]["total"] + i)))  # input 1 is wrong
        self.collect()
        self.assertEqual([(x["input"], x["passed"]) for x in run.compute_grades(self.st)["downstream"]], [(0, True), (1, False)])

    def test_lost_slot_is_graded_as_eight_failures(self):
        self.prep(["T1"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "Extract the invoice.")
        self.collect()
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0, line="t"))
        self.assertEqual([x["passed"] for x in run.compute_grades(self.st)["downstream"]], [False] * 8)

    def test_sanity_rule_edges(self):
        v = run.sanity_verdict
        self.assertEqual([v(o, 0)["S-b"] for o in (20, 21, 24)], [False, True, True])
        self.assertEqual([v(24, d)["S-a"] for d in (6, 7)], [True, False])
        self.assertEqual([v(o, 6)["S-a"] for o in (24, 23)], [True, False])  # gaps of 25.0 and 20.8 points
        self.assertEqual([v(o, 5)["S-a"] for o in (21, 20)], [True, False])  # gaps of 25.0 and 20.8 points

    def test_original_prompt_skips_the_rewrite(self):
        self.prep(["T1", "F01"], ["original"])
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0, line="t"))
        self.assertEqual(len(self.open_jobs()), 8)
        self.assertNotIn("F01-original-1", self.st.d["runs"])


class Causes(Bench):
    """R5: who caused a failure decides what it costs."""

    def test_harness_failures_are_retried_then_give_no_result(self):
        self.prep(["F01"], ["old"])
        for left in (2, 1, 0):
            jid, = self.open_jobs()
            self.transcript(runner_prompt("chat", self.folder(jid)), self.reads(jid) + [{"type": "text", "text": "x"}], error=True)
            self.collect()
            self.assertEqual(len(self.open_jobs()), 1 if left else 0)
        self.assertEqual(self.st.d["runs"]["F01-old-1"]["status"], "invalid")

    def task_answers(self):
        self.prep(["T1"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "Extract the invoice from {{INPUT}}")
        self.collect()
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=2, line="t"))
        return self.open_jobs()

    def test_a_failed_task_answer_is_wrong_and_leaves_the_rewrite_alone(self):
        bad, other = self.task_answers()
        self.transcript(runner_prompt("task", self.folder(bad)), self.reads(bad) + [{"type": "text", "text": "x"}], "enh-leaf-task", stop="max_tokens")
        self.answer(other, "{}")
        self.collect()
        self.assertEqual(self.st.d["runs"]["T1-old-1"]["status"], "done")
        g = run.compute_grades(self.st)
        self.assertEqual([x["passed"] for x in g["downstream"]], [False, False])
        self.assertTrue(next(x["passed"] for x in g["assertions"] if x["assertion"] == "deliverable"))

    def test_a_task_answer_lost_by_the_harness_stays_missing(self):
        for _ in range(3):
            for jid in (self.open_jobs() or self.task_answers()):
                if self.st.d["jobs"][jid]["input"] == 0:
                    self.transcript(runner_prompt("task", self.folder(jid)), self.reads(jid), "enh-leaf-task", error=True)
                else:
                    self.answer(jid, "{}")
            self.collect()
        self.assertEqual([x["input"] for x in run.compute_grades(self.st)["downstream"]], [1])

    def test_leaves_not_started_yet_are_waited_for(self):
        self.prep(["F01", "F02"], ["old"])
        a, b = self.open_jobs()
        self.answer(a, PROMPT % "Write it well.")
        self.assertIn("1 of 2 leaves have no transcript", self.collect())
        self.assertEqual(self.open_jobs(), [a, b])


class SameModel(Bench):
    """Every leaf in a root must use the first leaf's model and effort. Neither is ever shown."""

    def test_another_model_or_effort_is_refused_and_retried(self):
        for other in ({"model": "secret-2"}, {"effort": "low"}):
            with self.subTest(other=other):
                self.st = run.State(self.root + str(len(other)) + next(iter(other)))
                self.prep(["F01", "F02"], ["old"])
                a, b = self.open_jobs()
                self.answer(a, PROMPT % "Write it well.", model="secret-1")
                self.answer(b, PROMPT % "Write it well.", **dict({"model": "secret-1"}, **other))
                text = self.collect()
                self.assertEqual(self.st.d["jobs"][b]["status"], "invalid: other model or effort")
                self.answer(self.open_jobs()[0], PROMPT % "Write it well.", model="secret-1")
                text += self.collect() + self.quiet(run.cmd_grade, self.st, None)
                self.assertEqual({x["status"] for x in self.st.d["runs"].values()}, {"done"})
                self.st.save()
                committed = "".join(run.read(os.path.join(d, f)) for d, _, fs in os.walk(self.out) for f in fs)
                self.assertNotIn("secret", text + committed + run.read(os.path.join(self.st.root, "ledger.csv")))

    def test_a_leaf_that_switched_model_midway_is_refused(self):
        rows = [{"type": "assistant", "effort": "high", "message": {"id": i, "model": m, "stop_reason": "end_turn", "content": [{"type": "text", "text": "x"}]}}
                for i, m in (("a", "m1"), ("b", "m2"))]
        t = dict(run.parse_transcript(rows), agent="x")
        self.assertEqual(run.problem_with(t, "x", self.root), ("harness", "other model or effort"))


class ModelCode(Bench):
    def test_no_model_code_runs_while_held_out_text_is_unpacked(self):
        self.prep(["T3"], ["original"])
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=1, line="t"))
        self.answer(self.open_jobs()[0], "```python\ndef is_palindrome(s):\n    s = [c for c in s.casefold() if c.isalnum()]\n    return s == s[::-1]\n```")
        self.collect()
        held = os.path.join(self.tmp.name, "held")
        os.makedirs(held)
        seal.register(held)
        with self.assertRaises(SystemExit):
            run.compute_grades(self.st)
        with self.assertRaises(SystemExit):
            seal.cmd_remove(ns(dir=self.tmp.name))  # only registered folders
        self.quiet(seal.cmd_remove, ns(dir=held))
        self.assertEqual([x["passed"] for x in run.compute_grades(self.st)["downstream"]], [True])


class Records(Bench):
    """R6, R8, R9, R10: logs, ledger, budget and code pinning."""

    def test_ledger_has_every_leaf_including_duplicates_and_retries(self):
        self.prep(["F01"], ["old"])
        jid, = self.open_jobs()
        self.transcript(runner_prompt("chat", self.folder(jid)), self.reads(jid), error=True)
        self.collect()
        jid2, = self.open_jobs()
        self.answer(jid2, PROMPT % "first reply")
        self.answer(jid2, PROMPT % "second reply")
        self.collect()
        with open(os.path.join(self.root, "ledger.csv"), newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r["job"], r["used"], r["status"], r["tokens"]) for r in rows],
                         [(jid, "yes", "invalid: API error", "15"), (jid2, "yes", "ok", "15"), (jid2, "duplicate", "ok", "15")])
        self.assertEqual([r["reply_sha256"] for r in rows], ["", run.sha(PROMPT % "first reply"), run.sha(PROMPT % "second reply")])
        self.assertEqual([(r["line"], r["calls"], r["tokens"], r["tokens_processed"]) for r in records.tally()], [("t", 3, 45, 45)])

    def test_tally_adds_up_across_roots_and_replaces_its_own(self):
        records.save_tally("a", "dev", {"t": (1, 10, 20)})
        records.save_tally("b", "dev", {"t": (1, 5, 9)})
        records.save_tally("a", "dev", {"t": (2, 30, 50)})
        self.assertEqual(records.spent("t"), 35)

    def budget(self, **kw):
        run.write(records.BUDGET, json.dumps(dict({"ceiling": 100, "rerun_reserve": 50, "lines": {"t": 60, "harness proof": 30}, **RATES}, **kw)))

    def test_budget_stops(self):
        self.budget()
        records.check_budget("t", 72)  # exactly 20% over its line
        for line, estimate in (("t", 73), ("typo", 1)):
            with self.assertRaises(SystemExit):
                records.check_budget(line, estimate)
        self.budget(lines={"t": 1000})
        records.save_tally("x", "dev", {"t": (1, 60, 60)})
        records.check_budget("t", 40)
        with self.assertRaises(SystemExit):
            records.check_budget("t", 41)
        with self.assertRaises(SystemExit):
            records.check_budget("re-run", 1)
        records.append("gate", verdict="fail")
        records.check_budget("re-run", 50)  # its own reserve, opened by a failed gate
        with self.assertRaises(SystemExit):
            records.check_budget("re-run", 51)
        records.save_tally("y", "held-out", {"re-run": (1, 45, 45)})
        records.check_budget("t", 40)  # the re-run doesn't use up the ceiling
        with self.assertRaises(SystemExit):
            records.check_budget("re-run", 6)
        self.budget(ceiling=None)
        with self.assertRaises(SystemExit):
            records.check_budget("t", 1)

    def test_harness_proof_line_is_capped_and_closes(self):
        self.budget(ceiling=None)
        records.check_budget("harness proof", 30, dev=True)
        for estimate, dev in ((31, True), (1, False)):
            with self.assertRaises(SystemExit):
                records.check_budget("harness proof", estimate, dev=dev)
        self.budget()
        with self.assertRaises(SystemExit):
            records.check_budget("harness proof", 1, dev=True)

    def test_queued_work_counts_until_it_is_collected(self):
        self.budget(lines={"t": 1000})
        self.prep(["F01", "F02"], ["old"])
        self.assertEqual(records.spent("t"), 40)  # 2 rewrites x 2 turns x 10
        a, b = self.open_jobs()
        self.answer(a, ASKS)
        self.answer(b, PROMPT % "Write it well.")
        self.collect()
        self.assertEqual(records.spent("t"), 30 + 10)  # two calls of 15 used, one second turn queued
        self.answer(self.open_jobs()[0], PROMPT % "Write it well.")
        self.collect()
        self.assertEqual((records.spent("t"), records.reservations()), (45, {}))

    def test_two_preps_can_not_both_fit_under_the_ceiling(self):
        self.budget(ceiling=30, lines={"t": 1000})
        self.prep(["F01"], ["old"])
        with self.assertRaises(SystemExit):
            self.prep(["F02"], ["old"])

    def test_collect_stops_before_queueing_past_the_ceiling_and_can_go_on_later(self):
        self.budget(lines={"t": 1000})
        self.prep(["F01"], ["old"])
        self.st.save()
        self.answer(self.open_jobs()[0], ASKS)
        self.budget(ceiling=16, lines={"t": 1000})
        with self.assertRaises(SystemExit):
            self.collect()
        self.assertEqual(records.spent("t"), 15)  # the call that ran is on record
        self.budget(ceiling=100, lines={"t": 1000})
        self.st = run.State(self.root)  # as a new process would see it
        self.collect()
        self.assertEqual([self.st.d["jobs"][j]["turn"] for j in self.open_jobs()], [2])

    def test_prep_and_downstream_ask_the_budget(self):
        self.budget(lines={"t": 1})
        with self.assertRaises(SystemExit):
            self.prep(["F01"], ["old"])
        self.budget()
        self.prep(["T1"], ["original"])
        self.budget(lines={"t": 1})
        with self.assertRaises(SystemExit):
            run.cmd_downstream(self.st, ns(ids=["all"], inputs=0, line="t"))

    def test_grading_refuses_a_prompt_that_no_longer_matches_its_reply(self):
        self.prep(["F01"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "Write it well.")
        self.collect()
        run.compute_grades(self.st)
        self.st.d["runs"]["F01-old-1"]["prompt"] = "another"
        with self.assertRaises(SystemExit):
            run.compute_grades(self.st)

    def test_grading_code_is_pinned_per_root(self):
        self.prep(["F01"], ["old"])
        with unittest.mock.patch.object(run, "code_hashes", lambda: {"harness.py": "other"}), self.assertRaises(SystemExit):
            self.prep(["F02"], ["old"])

    def test_leafcheck(self):
        os.remove(records.LOG)
        with self.assertRaises(SystemExit):
            records.leaves_checked(["enh-leaf-task"])
        sentence = records.agent_file("enh-leaf-task")[1]
        with self.assertRaises(SystemExit):
            run.cmd_leafcheck(None, ns(agent="enh-leaf-task", said="You are a leaf in an evaluation."))
        self.quiet(run.cmd_leafcheck, None, ns(agent="enh-leaf-task", said=sentence))
        records.leaves_checked(["enh-leaf-task"])

    def test_root_names_that_hint_are_refused(self):
        for name, ok in (("heldout-v2", False), ("run_new", False), ("sealed", False), ("r1", True), ("bench7", True)):
            self.assertEqual(run.BLINDING.search(name) is None, ok, name)


if __name__ == "__main__":
    unittest.main()
