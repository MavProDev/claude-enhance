"""Tests for evals/run.py: blinding, isolation, turn logic and grading, on fake transcripts."""
import contextlib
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
import run  # noqa: E402

DEV = os.path.join(ROOT, "evals", "fixtures", "dev")
V1 = "---\nname: enhance\ndescription: d\n---\nbody\n"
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
        self.n = 0
        self.st = run.State(self.root)

    def prep(self, ids, variants, runs=1, fixtures=DEV):
        run.cmd_prep(self.st, ns(fixtures=fixtures, variants=variants, ids=ids, runs=runs, new_ref="HEAD"))

    def open_jobs(self):
        return [j for j, v in self.st.d["jobs"].items() if v["status"] == "open"]

    def folder(self, jid):
        return os.path.join(self.st.work, jid)

    def transcript(self, first, blocks, agent="enh-leaf-rewrite", stop="tool_use", error=False):
        """blocks: one row each, all in one message, as the real files have them."""
        self.n += 1
        use = {"input_tokens": 1, "cache_read_input_tokens": 9, "output_tokens": 5}
        rows = [{"type": "user", "timestamp": "%04d" % self.n, "message": {"content": "[Workflow harness]"}},
                {"type": "user", "message": {"content": first}}]
        rows += [{"type": "assistant", "isApiErrorMessage": error,
                  "message": {"id": "m1", "stop_reason": stop, "usage": use, "content": [b]}} for b in blocks]
        path = os.path.join(self.logs, "p", "s", "subagents", "workflows", "wf", "agent-%d.jsonl" % self.n)
        run.write(path, "\n".join(map(json.dumps, rows)) + "\n")
        run.write(path.replace(".jsonl", ".meta.json"), json.dumps({"agentType": agent}))

    def reads(self, jid):
        d = self.folder(jid)
        return [tool("Read", os.path.join(d, n)) for n in ("conversation.md", "SKILL.md", "prompt.md") if os.path.exists(os.path.join(d, n))]

    def answer(self, jid, reply, extra=()):
        b = self.st.d["batches"][jid.split("/")[0]]
        self.transcript(runner_prompt(b["kind"], self.folder(jid)), self.reads(jid) + list(extra) +
                        [{"type": "tool_use", "name": "SubagentHandback", "input": {"message": reply}}], b["agent"])

    def quiet(self, fn, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fn(*args)
        return out.getvalue()

    def collect(self):
        return self.quiet(run.cmd_collect, self.st, None)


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
        for where, details in ((DEV, True), (other, False)):
            self.st = run.State(self.root + str(details))
            self.prep(["F05"], ["old"], fixtures=where)
            self.answer(self.open_jobs()[0], PROMPT % "nothing kept")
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
    def test_reading_outside_the_folder_is_retried_once_then_invalid(self):
        self.prep(["F01"], ["old"])
        for _ in range(2):
            jid, = self.open_jobs()
            self.answer(jid, PROMPT % "x", extra=[tool("Read", os.path.join(ROOT, "README.md"))])
            self.collect()
        self.assertEqual(self.open_jobs(), [])
        self.assertEqual(self.st.d["runs"]["F01-old-1"]["status"], "invalid")

    def test_paths(self):
        folder = os.path.join(self.root, "b01", "001")
        self.assertEqual(run.outside([("Read", os.path.join(folder, "SKILL.md"))], folder), [])
        for bad in (("Read", folder + "2/SKILL.md"), ("Read", folder + "/../002/SKILL.md"), ("Read", "SKILL.md"),
                    ("Write", "CLAUDE.md"), ("Bash", None), ("Skill", None)):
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
        back = {"type": "tool_use", "name": "SubagentHandback", "input": {"message": PROMPT % "x"}}
        text = {"type": "text", "text": PROMPT % "x"}
        cases = {
            "ok": [lambda j: self.answer(j, PROMPT % "x"), lambda j: self.transcript(ask(j), self.reads(j) + [text], stop="end_turn") or None],
            "invalid: no finished reply": [
                lambda j: self.transcript(ask(j), [text] + self.reads(j)),              # still working
                lambda j: self.transcript(ask(j), [text], stop="max_tokens"),            # cut off
                lambda j: self.transcript(ask(j), [text], stop="end_turn", error=True)], # API error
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
        self.assertIsNone(run.parse_transcript(rows)["reply"])
        rows.append({"type": "assistant", "message": {"id": "b", "stop_reason": "end_turn", "usage": {"cache_read_input_tokens": 10, "output_tokens": 5},
                                                      "content": [{"type": "text", "text": "final"}]}})
        self.assertEqual(run.parse_transcript(rows), {"reply": "final", "tools": [("Read", "/x")], "tokens": 15, "processed": 27})

    def test_running_a_batch_twice_keeps_the_first_reply(self):
        self.prep(["F01"], ["old"])
        jid, = self.open_jobs()
        self.answer(jid, PROMPT % "first")
        self.answer(jid, PROMPT % "second")
        self.collect()
        self.assertEqual(self.st.d["runs"]["F01-old-1"]["prompt"], "first")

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
        run.write(os.path.join(self.folder(bad), "work", "stray.md"), "half done")
        self.transcript(runner_prompt("chat", self.folder(bad)), self.reads(bad), "enh-leaf-write")
        self.answer(good, PROMPT % "x")
        self.collect()
        self.assertEqual(sorted(r["status"] for r in self.st.d["runs"].values()), ["invalid", "open"])


class Downstream(Bench):
    def test_lost_slot_fails_all_eight_inputs_without_a_call(self):
        self.prep(["T1"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "Extract the invoice.")
        self.collect()
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0))
        self.assertEqual(self.open_jobs(), [])
        self.assertEqual(self.st.d["runs"]["T1-old-1"]["lost_inputs"], list(range(8)))

    def test_answers_are_really_graded(self):
        self.prep(["T1"], ["original"])
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=2))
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
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0))
        self.assertEqual([x["passed"] for x in run.compute_grades(self.st)["downstream"]], [False] * 8)

    def test_sanity_rule(self):
        v = run.sanity_verdict
        self.assertEqual([v(o, 0)["S-b"] for o in (9, 10, 20, 21)], [False, True, True, False])
        self.assertEqual([v(12, d)["S-a"] for d in (2, 3)], [True, False])

    def test_original_prompt_skips_the_rewrite(self):
        self.prep(["T1", "F01"], ["original"])
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0))
        self.assertEqual(len(self.open_jobs()), 8)
        self.assertNotIn("F01-original-1", self.st.d["runs"])


if __name__ == "__main__":
    unittest.main()
