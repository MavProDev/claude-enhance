"""Tests for evals/harness.py: the extractor (which text counts as the enhanced
prompt) and the inserter (how a test input goes into a rewritten prompt).

Run: python3 -I -m unittest discover -s tests -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evals"))
import harness as h  # noqa: E402

LABELLED = """**Score:** 4/10 -> 8/10

**Enhanced prompt**

````markdown
Summarize the report.

```python
print("kept")
```
````

### Changelog
- Added context.

### Test it
```
Input: a sample report
```
"""

QUESTIONS = """Before I rewrite this, a few questions:

1. Who reads the output?
2. What format do you need?
3. Any length limit?
"""


# Shortened from a real v1 reply to F01 (cost probe, 2026-12-23): each question is
# followed by a hint on the same line, so the line doesn't end in "?".
QUESTIONS_WITH_HINTS = """A few questions before I score and rewrite it:

1. **What's the job?** Give me the title, the company, and the type of marketing.
2. **What's your background?** Share your current role and years of experience.
3. **Why this role or company?** Even one honest sentence helps.
"""

NUMBERED_STATEMENTS = """I changed three things:

1. Added context (see https://example.com/guide?page=2 for why).
2. Set a length limit.
3. Named the audience (see https://example.com/guide?page=3).
"""


class ExtractTests(unittest.TestCase):
    def test_labelled_block_with_nested_fence(self):
        r = h.extract(LABELLED, variant="new")
        self.assertEqual(r.status, "prompt")
        self.assertIn('print("kept")', r.prompt)
        self.assertTrue(r.prompt.startswith("Summarize the report."))
        self.assertNotIn("Input: a sample report", r.prompt)  # Test-it is never picked

    def test_old_skill_numbered_label(self):
        text = "**1. Score**\n\nOriginal: 3.0/10\n\n**2. Enhanced prompt** — ready to paste:\n\n```xml\n<task>Do X</task>\n```\n\n**3. Changelog**\n"
        r = h.extract(text, variant="old")
        self.assertEqual((r.status, r.prompt), ("prompt", "<task>Do X</task>"))

    def test_questions_without_prompt_means_no_prompt(self):
        self.assertEqual(h.extract(QUESTIONS, variant="new").status, "no_prompt")

    def test_questions_followed_by_hints_mean_no_prompt(self):
        self.assertEqual(h.extract(QUESTIONS_WITH_HINTS, variant="old").status, "no_prompt")

    def test_question_mark_inside_a_url_is_not_a_question(self):
        self.assertEqual(h.extract(NUMBERED_STATEMENTS, variant="new").status, "no_deliverable")

    def test_real_v1_replies_have_no_label_and_still_count(self):
        real = os.path.join(os.path.dirname(h.__file__), "fixtures", "real")
        for name, first_line in (("F05-v1.md", "---"), ("T1-v1.md", "<invoice_text>")):
            with open(os.path.join(real, name), encoding="utf-8") as f:
                r = h.extract(f.read(), variant="old")
            self.assertEqual((r.status, r.prompt.splitlines()[0]), ("prompt", first_line))

    def test_label_followed_by_a_sentence_still_labels_the_block(self):
        text = "## Enhanced prompt\n\nReady to paste:\n\n```\nDo X.\n```\n\n## Test it\n```\n%s\n```\n" % ("sample " * 60)
        self.assertEqual(h.extract(text, variant="new").prompt, "Do X.")

    def test_questions_next_to_a_score_block_are_still_questions(self):
        text = "```\nOriginal: 4/10\n```\n" + QUESTIONS
        self.assertEqual(h.extract(text, variant="old").status, "no_prompt")

    def test_questions_inside_the_delivered_prompt_do_not_count_as_asking(self):
        text = "Here you go:\n\n```\nAnswer these:\n1. Who is it for?\n2. What is new?\n```\n"
        self.assertEqual(h.extract(text, variant="new").status, "prompt")

    def test_skill_variant_without_label_or_questions_is_no_deliverable(self):
        self.assertEqual(h.extract("I improved it, see above.", variant="new").status, "no_deliverable")

    def test_baseline_fallback_last_long_fence(self):
        body = "x" * 210
        text = "Here you go:\n\n```\nshort\n```\n\n```\n" + body + "\n```\nHope that helps."
        r = h.extract(text, variant="baseline")
        self.assertEqual((r.status, r.prompt), ("prompt", body))

    def test_baseline_fallback_whole_response_minus_commentary(self):
        text = "Here is an improved version:\n\nYou are a careful editor. Fix grammar only.\n\nHope that helps!"
        r = h.extract(text, variant="baseline")
        self.assertEqual(r.prompt, "You are a careful editor. Fix grammar only.")

    def test_baseline_questions_still_trigger_turn_two(self):
        self.assertEqual(h.extract(QUESTIONS, variant="baseline").status, "no_prompt")


class InsertTests(unittest.TestCase):
    def test_slot_is_filled(self):
        ok, text = h.insert("Classify {{TICKET}} now.", original="Classify {{TICKET}}.", test_input="printer jam")
        self.assertTrue(ok)
        self.assertEqual(text, "Classify printer jam now.")

    def test_lost_slot_is_a_failure(self):
        ok, _ = h.insert("Classify the ticket.", original="Classify {{TICKET}}.", test_input="x")
        self.assertFalse(ok)

    def test_no_slot_appends_input(self):
        ok, text = h.insert("Classify the ticket.", original="Classify the ticket.", test_input="printer jam")
        self.assertTrue(ok)
        self.assertEqual(text, "Classify the ticket.\n\nInput:\nprinter jam")


if __name__ == "__main__":
    unittest.main()
