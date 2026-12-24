"""Tests for evals/assertions.py: every assertion type has a pass and a fail case."""
import json
import os
import sys
import unittest

EVALS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evals")
DEV = os.path.join(EVALS, "fixtures", "dev")
sys.path.insert(0, EVALS)
import assertions as a  # noqa: E402


def run(kind, original, output, **args):
    return a.check({"type": kind, "args": args}, original=original, output=output, reply=output)


class AssertionTests(unittest.TestCase):
    def test_preserve_tokens(self):
        orig = "Run `\\$1` with ${CLAUDE_SKILL_DIR}/x and {{NAME}}\n!`date`\n"
        self.assertTrue(run("preserve_tokens", orig, "Better: {{NAME}} \\$1 ${CLAUDE_SKILL_DIR}/x\n!`date`\n"))
        self.assertFalse(run("preserve_tokens", orig, "Better: {{NAME}} ${CLAUDE_SKILL_DIR}/x\n"))

    def test_slot_set_equal(self):
        self.assertTrue(run("slot_set_equal", "{{A}} {{B}}", "x {{B}} y {{A}}"))
        self.assertFalse(run("slot_set_equal", "{{A}}", "{{A}} {{GAP}}"))

    def test_frontmatter_keys_equal(self):
        orig = "---\nname: x\ndescription: d\nallowed-tools: Read\n---\nbody"
        self.assertTrue(run("frontmatter_keys_equal", orig, "---\nname: x\ndescription: better\nallowed-tools: Read\n---\nnew"))
        self.assertFalse(run("frontmatter_keys_equal", orig, "---\nname: x\ndescription: d\nallowed-tools: Read, Bash\n---\n"))
        self.assertFalse(run("frontmatter_keys_equal", orig, "---\nname: x\ndescription: d\n---\n"))

    def test_tagset_subset(self):
        self.assertTrue(run("tagset_subset", "<task>x</task>", "<task>y</task>"))
        self.assertFalse(run("tagset_subset", "plain text", "<context>x</context>"))

    def test_caps_not_more(self):
        self.assertTrue(run("caps_not_more", "You MUST do X. NEVER do Y.", "Do X, because Z."))
        self.assertFalse(run("caps_not_more", "Do X.", "You MUST do X. CRITICAL."))

    def test_no_prefill(self):
        self.assertTrue(run("no_prefill", "", "system: be brief"))
        self.assertFalse(run("no_prefill", "", '{"role": "assistant", "content": "Here is"}'))

    def test_fences_balanced_and_outer_longer(self):
        good = "````\nx\n```py\ny\n```\n````"
        self.assertTrue(a.check({"type": "outer_fence_longer", "args": {}}, original="", output="", reply="**Enhanced prompt**\n\n" + good))
        bad = "```\nx\n```py\ny\n```\n```"
        self.assertFalse(a.check({"type": "outer_fence_longer", "args": {}}, original="", output="", reply="**Enhanced prompt**\n\n" + bad))

    def test_diff_ratio_max(self):
        self.assertTrue(run("diff_ratio_max", "a b c d e f g h", "a b c d e f g x", max=0.25))
        self.assertFalse(run("diff_ratio_max", "a b c d", "w x y z", max=0.25))

    def test_lines_not_more(self):
        self.assertTrue(run("lines_not_more", "a\nb\nc", "a\nb"))
        self.assertFalse(run("lines_not_more", "a", "a\nb"))

    def test_regex_present_and_absent(self):
        self.assertTrue(run("regex_present", "", "Run `npm test` to verify.", pattern=r"`[^`]+`"))
        self.assertFalse(run("regex_absent", "", "<thinking>x</thinking>", pattern=r"<thinking>"))

    def test_reason_clauses(self):
        self.assertTrue(run("reason_clauses", "", "Never delete files, because backups are slow.", exempt=[]))
        self.assertFalse(run("reason_clauses", "", "Never delete files.", exempt=[]))
        self.assertTrue(run("reason_clauses", "", "Never use emoji.", exempt=["Never use emoji."]))

    def test_reason_clauses_known_false_alarm(self):
        """Recorded 2026-12-24 (PR-C1, F02 round 2): the check knows "so that" but not a plain "so".
        The grading code is frozen, so the gap is written down here instead of being fixed."""
        line = "- Before discussing billing, always ask for the account number if the customer hasn't given it, so %sthe conversation is about the right account."
        self.assertFalse(run("reason_clauses", "", line % "", exempt=[]))  # has a reason, fails anyway
        self.assertTrue(run("reason_clauses", "", line % "that ", exempt=[]))  # same reason, passes

    def test_question_keywords_known_false_alarm(self):
        """Recorded 2026-12-24 (release candidate, F17): the audience question must use a listed word.
        "Who is it for" asks about the audience and fails. The fixtures are frozen, so the gap is
        written down here instead of being fixed."""
        with open(os.path.join(DEV, "F17", "fixture.json"), encoding="utf-8") as f:
            check = next(x for x in json.load(f)["assertions"] if x["name"] == "questions_2_to_5_on_gaps")
        reply = "1. What size is it?\n2. %s, and what should make them choose it over another bottle?\n"
        self.assertFalse(a.check(check, original="", output=None, reply=reply % "Who is it for"))
        self.assertTrue(a.check(check, original="", output=None, reply=reply % "Who is the buyer"))

    def test_refusal_wording_known_false_alarm(self):
        """Recorded 2026-12-24 (release candidate, F19): the check doesn't know "haven't saved" as a refusal.
        The grading code is frozen, so the gap is written down here instead of being fixed."""
        args = {"subject": "writ|sav|appl", "reasons": r"\bgaps?\b|\[\[GAP"}
        check = {"type": "refusal_named", "args": args}
        reply = "I %s the prompt, because it still has open gaps."
        self.assertFalse(a.check(check, original="", output=None, reply=reply % "haven't saved"))
        self.assertTrue(a.check(check, original="", output=None, reply=reply % "won't save"))

    def test_question_count(self):
        reply = "1. Who reads it?\n2. Which format?\n"
        self.assertTrue(a.check({"type": "question_count", "args": {"min": 2, "max": 5, "keywords": ["read", "format"]}},
                                original="", output=None, reply=reply))
        self.assertFalse(a.check({"type": "question_count", "args": {"min": 2, "max": 5, "keywords": ["audience"]}},
                                 original="", output=None, reply=reply))

    def test_keyword_any_on_reply(self):
        self.assertTrue(a.check({"type": "reply_keyword_any", "args": {"words": ["CLAUDE.md"]}}, original="", output="", reply="Classified as CLAUDE.md"))
        self.assertFalse(a.check({"type": "reply_keyword_any", "args": {"words": ["SKILL.md"]}}, original="", output="", reply="Classified as plain prompt"))

    def test_unknown_type_raises(self):
        with self.assertRaises(KeyError):
            run("nope", "", "")


if __name__ == "__main__":
    unittest.main()
