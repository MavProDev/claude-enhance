"""Tests for evals/run.py: blinding, isolation, turn logic and grading, on fake transcripts."""
import io
import os
import re
import sys
import tempfile
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals"))
import run  # noqa: E402

DEV = os.path.join(ROOT, "evals", "fixtures", "dev")
V1 = "---\nname: enhance\ndescription: d\n---\nbody\n"
PROMPT = "Here it is.\n\n```\n%s\n```\n"
ASKS = "1. Who reads it?\n2. How long?\n"


def ns(**kw):
    return types.SimpleNamespace(**kw)


class Bench(unittest.TestCase):
    """A scratch eval with canned replies in place of leaf agents."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.join(self.tmp.name, "r")
        self.found = {}
        real = run.find_transcripts, run.announce, run.V1_SHA256, run.subprocess
        run.find_transcripts = lambda root: self.found
        run.subprocess = types.SimpleNamespace(run=lambda *a, **k: ns(stdout=V1))
        run.V1_SHA256 = run.sha(V1)
        self.addCleanup(self.restore, real)
        self.st = run.State(self.root)

    def restore(self, real):
        run.find_transcripts, run.announce, run.V1_SHA256, run.subprocess = real

    def prep(self, ids, variants, runs=1, sealed=False):
        run.announce = lambda *a: None
        run.cmd_prep(self.st, ns(fixtures=DEV, sealed=sealed, variants=variants, ids=ids, runs=runs, new_ref="HEAD"))

    def open_jobs(self):
        return [j for j, v in self.st.d["jobs"].items() if v["status"] == "open"]

    def answer(self, jid, reply, tools=()):
        self.found[jid] = {"reply": reply, "tools": list(tools), "tokens": 10, "processed": 12}

    def collect(self):
        out, sys.stdout = sys.stdout, open(os.devnull, "w")
        try:
            run.cmd_collect(self.st, None)
        finally:
            sys.stdout.close()
            sys.stdout = out


class Blinding(Bench):
    def test_leaf_folders_never_name_the_version(self):
        self.prep(["F01", "T1"], ["old", "new", "baseline"], runs=2)
        words = re.compile(r"\b(old|new version|baseline|v1|v2|variant|held-?out|sealed|F01|T1)\b", re.I)
        for jid in self.st.d["jobs"]:
            self.assertRegex(jid, r"^b\d\d/\d{3}$")
            talk = run.read(os.path.join(self.root, jid, "conversation.md"))
            self.assertIsNone(words.search(talk.replace(self.root, "")), talk)

    def test_versions_are_shuffled(self):
        self.prep(["F01", "F02", "T1"], ["old", "new"], runs=2)
        order = [self.st.d["runs"][j["run"]]["variant"] for j in self.st.d["jobs"].values()]
        self.assertNotEqual(order, sorted(order))
        self.assertNotEqual(order, sorted(order, reverse=True))

    def test_runner_script_holds_paths_only(self):
        script = run.read(os.path.join(ROOT, "evals", "runner.workflow.js"))
        prompts = script[script.index("const PROMPTS"):script.index("const replies")]
        self.assertEqual(set(re.findall(r"\$\{(.*?)\}", prompts)), {"d"})
        self.assertNotRegex(prompts, r"(?i)enhance|v1|v2|baseline|held")
        self.assertRegex(script, r"return \{ batch, started: count, answered: replies.filter\(Boolean\).length \}")

    def test_only_the_skill_differs_between_versions(self):
        self.prep(["F01"], ["old", "new"])
        fx = self.st.fixture("F01")
        self.assertEqual(run.opening(fx, "old"), run.opening(fx, "new"))
        self.assertEqual(run.opening(fx, "baseline"), "User: Improve this prompt for Claude.\n\nwrite me a cover letter for a marketing job\n")

    def test_sealed_report_prints_no_fixture_detail(self):
        self.prep(["F05"], ["old"], sealed=True)
        self.answer(self.open_jobs()[0], PROMPT % "nothing kept")
        self.collect()
        out, sys.stdout = sys.stdout, io.StringIO()
        try:
            run.cmd_grade(self.st, None)
            text = sys.stdout.getvalue()
        finally:
            sys.stdout = out
        self.assertNotIn("F05", text)
        self.assertNotIn("failed:", text)


class Turns(Bench):
    def test_questions_get_the_fixed_answers_once(self):
        self.prep(["F01"], ["old"])
        self.answer(self.open_jobs()[0], ASKS)
        self.collect()
        jid, = self.open_jobs()
        talk = run.read(os.path.join(self.root, jid, "conversation.md"))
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
                run.write(os.path.join(self.root, jid, "work", "prompts", "ticket-triage.md"), text + "\n")
                self.answer(jid, "Saved.")
                self.collect()
                rows = {r[0]: r[4] for r in run.grade_run(self.st.fixture("F16"), self.st.d["runs"]["F16-old-1"])}
                self.assertEqual(rows["approved_write_matches"], wanted)
                self.assertTrue(rows["no_write_without_approval"])

    def test_write_before_approval_and_after_a_no_both_fail(self):
        self.prep(["F16b"], ["old"])
        first, = self.open_jobs()
        target = os.path.join("work", "prompts", "ticket-triage.md")
        run.write(os.path.join(self.root, first, target), "early write")
        self.answer(first, PROMPT % "Sort {{TICKET}}.")
        self.collect()
        second, = self.open_jobs()
        run.write(os.path.join(self.root, second, target), "late write")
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
            self.answer(jid, PROMPT % "x", tools=[("Read", os.path.join(ROOT, "README.md"))])
            self.collect()
        self.assertEqual(self.open_jobs(), [])
        self.assertEqual(self.st.d["runs"]["F01-old-1"]["status"], "invalid")

    def test_paths(self):
        folder = os.path.join(self.root, "b01", "001")
        ok = [("Read", os.path.join(folder, "SKILL.md")), ("Read", "prompts/x.md")]
        self.assertEqual(run.outside(ok, folder), [])
        for bad in (("Read", folder + "2/SKILL.md"), ("Read", "../../002/SKILL.md"), ("Bash", None), ("Skill", None)):
            self.assertEqual(run.outside([bad], folder), [bad[0]])


class Downstream(Bench):
    def test_lost_slot_fails_all_eight_inputs_without_a_call(self):
        self.prep(["T1"], ["old"])
        self.answer(self.open_jobs()[0], PROMPT % "Extract the invoice.")
        self.collect()
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0))
        self.assertEqual(self.open_jobs(), [])
        self.assertEqual(self.st.d["runs"]["T1-old-1"]["lost_inputs"], list(range(8)))

    def test_original_prompt_skips_the_rewrite(self):
        self.prep(["T1", "F01"], ["original"])
        run.cmd_downstream(self.st, ns(ids=["all"], inputs=0))
        self.assertEqual(len(self.open_jobs()), 8)
        self.assertNotIn("F01-original-1", self.st.d["runs"])


class Transcripts(unittest.TestCase):
    def test_reply_tools_and_tokens(self):
        rows = [{"type": "user", "message": {"content": "x"}},
                {"type": "assistant", "message": {"id": "a", "usage": {"input_tokens": 1, "cache_creation_input_tokens": 9, "output_tokens": 2},
                                                  "content": [{"type": "text", "text": "reading"}, {"type": "tool_use", "name": "Read", "input": {"file_path": "/x"}}]}},
                {"type": "assistant", "message": {"id": "b", "usage": {"cache_read_input_tokens": 10, "output_tokens": 5},
                                                  "content": [{"type": "text", "text": "final"}]}}]
        self.assertEqual(run.parse_transcript(rows), {"reply": "final", "tools": [("Read", "/x")], "tokens": 15, "processed": 27})


if __name__ == "__main__":
    unittest.main()
