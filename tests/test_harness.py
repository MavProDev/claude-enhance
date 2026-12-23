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
        r = h.extract(LABELLED)
        self.assertEqual(r.status, "prompt")
        self.assertIn('print("kept")', r.prompt)
        self.assertTrue(r.prompt.startswith("Summarize the report."))
        self.assertNotIn("Input: a sample report", r.prompt)  # Test-it is never picked

    def test_old_skill_numbered_label(self):
        text = "**1. Score**\n\nOriginal: 3.0/10\n\n**2. Enhanced prompt** — ready to paste:\n\n```xml\n<task>Do X</task>\n```\n\n**3. Changelog**\n"
        r = h.extract(text)
        self.assertEqual((r.status, r.prompt), ("prompt", "<task>Do X</task>"))

    def test_questions_without_prompt_means_no_prompt(self):
        self.assertEqual(h.extract(QUESTIONS).status, "no_prompt")

    def test_questions_followed_by_hints_mean_no_prompt(self):
        self.assertEqual(h.extract(QUESTIONS_WITH_HINTS).status, "no_prompt")

    def test_question_mark_inside_a_url_is_not_a_question(self):
        self.assertNotEqual(h.extract(NUMBERED_STATEMENTS).status, "no_prompt")

    def test_real_v1_replies_have_no_label_and_still_count(self):
        real = os.path.join(os.path.dirname(h.__file__), "fixtures", "real")
        for name, first_line in (("F05-v1.md", "---"), ("T1-v1.md", "<invoice_text>")):
            with open(os.path.join(real, name), encoding="utf-8") as f:
                r = h.extract(f.read())
            self.assertEqual((r.status, r.prompt.splitlines()[0]), ("prompt", first_line))

    def test_label_followed_by_a_sentence_still_labels_the_block(self):
        text = "## Enhanced prompt\n\nReady to paste:\n\n```\nDo X.\n```\n\n## Test it\n```\n%s\n```\n" % ("sample " * 60)
        self.assertEqual(h.extract(text).prompt, "Do X.")

    def test_questions_next_to_a_score_block_are_still_questions(self):
        text = "```\nOriginal: 4/10\n```\n" + QUESTIONS
        self.assertEqual(h.extract(text).status, "no_prompt")

    def test_questions_inside_the_delivered_prompt_do_not_count_as_asking(self):
        text = "Here you go:\n\n```\nAnswer these:\n1. Who is it for?\n2. What is new?\n```\n"
        self.assertEqual(h.extract(text).status, "prompt")

    def test_commentary_alone_is_no_deliverable(self):
        self.assertEqual(h.extract("I improved it, see above.").status, "no_deliverable")

    def test_longest_fence_wins_without_a_label(self):
        body = "word " * 41 + "end"
        text = "Here you go:\n\n```\nshort\n```\n\n```\n" + body + "\n```\nHope that helps."
        r = h.extract(text)
        self.assertEqual((r.status, r.prompt), ("prompt", body))

    def test_unfenced_reply_minus_commentary(self):
        text = "Here is an improved version:\n\nYou are a careful editor. Fix grammar only.\n\nHope that helps!"
        r = h.extract(text)
        self.assertEqual(r.prompt, "You are a careful editor. Fix grammar only.")

    def test_questions_trigger_turn_two(self):
        self.assertEqual(h.extract(QUESTIONS).status, "no_prompt")


REAL = os.path.join(os.path.dirname(h.__file__), "fixtures", "real")


def real(name):
    with open(os.path.join(REAL, name), encoding="utf-8") as f:
        return f.read()


class ReviewFindings(unittest.TestCase):
    """Cases from audit/reviews/harness-eval-soundness.md (E3, E4, E15, E16)."""

    def test_a_sentence_about_the_enhanced_prompt_labels_nothing(self):
        for text in ("Here is the enhanced prompt with its score.\n\n" + real("T1-v1.md"),
                     real("T1-v1.md") + "\nTo call the enhanced prompt from code:\n\n```python\nmsg = PROMPT\n```\n"):
            self.assertTrue(h.extract(text).prompt.startswith("<invoice_text>"))

    def test_a_usage_heading_labels_nothing(self):
        text = real("T1-v1.md") + "\n## Using the enhanced prompt\n\n```python\nmsg = PROMPT\n```\n"
        self.assertTrue(h.extract(text).prompt.startswith("<invoice_text>"))

    def test_a_fenced_score_is_never_the_prompt(self):
        text = real("F05-v1.md").replace("**Original: 5.1/10 → Enhanced: 8.8/10**", "\n```\nOriginal: 5.1/10 → Enhanced: 8.8/10\n```\n")
        self.assertTrue(h.extract(text).prompt.startswith("---\nname: release-check"))
        self.assertEqual(h.extract("**Enhanced prompt**\n```\nOriginal: 5/10\n```\n```\nDo X.\n```").prompt, "Do X.")

    def test_the_original_quoted_back_is_not_the_answer(self):
        text = "Yours:\n```\n%s\n```\nWho reads it? And how long should it be?" % ("old " * 80).strip()
        self.assertEqual(h.extract(text, original="old " * 80).status, "no_prompt")

    def test_two_similar_blocks_are_flagged(self):
        self.assertTrue(h.extract("```\n%s\n```\nor\n```\n%s\n```" % ("a " * 50, "b " * 40)).ambiguous)
        self.assertFalse(h.extract(real("T1-v1.md")).ambiguous)

    def test_questions_in_prose_count(self):
        self.assertEqual(h.extract("What job is it for? And what tone do you want?").status, "no_prompt")
        self.assertEqual(h.extract("**Who is it for?**\n\n**How long?**").status, "no_prompt")

    def test_after_the_answers_questions_earn_no_more_turns(self):
        self.assertEqual(h.extract("What job is it for? What tone?", final=True).status, "no_deliverable")
        self.assertEqual(h.extract("```\nDo X.\n```\n1. Shorter?\n2. Warmer?", final=True).prompt, "Do X.")

    def test_short_fence_and_trailing_notes(self):
        self.assertEqual(h.extract("Try this:\n\n```\nWrite 3 lines.\n```\n\nChanges:\n- dropped the limit").prompt, "Write 3 lines.")
        self.assertEqual(h.extract("Sort {{X}} by date.\n\n**Changes**\n- kept {{X}}").prompt, "Sort {{X}} by date.")

    def test_fence_indented_in_a_list(self):
        self.assertEqual(h.extract("1. Prompt:\n\n   ```\n   Do X.\n     - y\n   ```\n").prompt, "Do X.\n  - y")


NESTED = "### %s\n\n%smarkdown\nReturn JSON for {{X}}:\n\n```json\n{\"a\": 1}\n```\n\nUse null when unsure.\n%s\n\n**Changes**\n" + "- Added a JSON output format so the parser never breaks.\n" * 30


class SecondReview(unittest.TestCase):
    """Round 6: H1, H3, H4, H7, H10."""

    def test_code_block_inside_the_prompt_with_a_long_changelog(self):
        for fence, intact in (("```", False), ("````", True)):
            for heading in ("Enhanced prompt", "Result"):  # labelled and unlabelled
                text = NESTED % (heading, fence, fence)
                got = h.extract(text, original="Return JSON for {{X}}").prompt
                self.assertTrue(got.startswith("Return JSON") and got.endswith("Use null when unsure."), got[:80])
                self.assertEqual(h.fence_intact(h.chosen_block(text)[0]), intact)

    def test_a_block_opened_by_a_stray_closer_is_never_picked(self):
        text = "```\nSort {{X}} by date.\n```\n\n```\n" + "- changed a thing\n" * 40
        self.assertEqual(h.extract(text, original="Sort {{X}}").prompt, "Sort {{X}} by date.")
        text = text.replace("{{X}}", "letters")  # no slot to tell the blocks apart
        self.assertEqual(h.extract(text, original="Sort letters").prompt, "Sort letters by date.")

    def test_a_cut_off_block_is_the_prompt_but_not_intact(self):
        block, _ = h.chosen_block("```markdown\nSort {{X}} by date and")
        self.assertFalse(h.fence_intact(block))

    def test_no_substance_is_no_deliverable(self):
        for text in ("Done.", "```\n```", "```\nDone.\n```", "I'll wait for your answers before rewriting.", "Sure!"):
            self.assertEqual(h.extract(text, original="Write a cover letter for a marketing job", final=True).status, "no_deliverable", text)

    def test_an_unfenced_rewrite_may_contain_questions(self):
        original = "Write feedback for the customer survey answers"
        for body in ("Write feedback on each customer survey answer. Ask yourself: what does the customer need? Keep it short. Be kind.",
                     "Write feedback on each customer survey answer. Cover:\n1. What went well?\n2. What should change?"):
            r = h.extract("Sure! Here's an improved version:\n\n%s\n\nImprovements:\n- clearer\n\nWant me to adjust the tone?" % body, original)
            self.assertEqual((r.status, r.prompt), ("prompt", body))

    def test_openers_and_trailers_are_stripped(self):
        for opener in ("Sure! Here's a stronger prompt:", "Here’s the improved version.", "Certainly!"):
            for trailer in ("Improvements:", "**Summary of changes**", "## What I changed", "Changes made:"):
                r = h.extract("%s\n\nSort the letters by date.\n\n%s\n- a letter" % (opener, trailer), "Sort letters by date")
                self.assertEqual(r.prompt, "Sort the letters by date.")

    def test_version_2_contract_and_other_headings(self):
        sample = "\n### Test it\n\n```\n%s\n```\n" % ("sample input " * 40)
        for heading in (h.CONTRACT, "## Your prompt", "## Enhanced prompt, ready to use", "**Improved prompt (use this):**"):
            r = h.extract("Rubric estimate: 5/10 to 8/10\n\n%s\n\n```\nSort letters by date.\n```\n%s" % (heading, sample))
            self.assertEqual((r.prompt, r.ambiguous), ("Sort letters by date.", False), heading)
        r = h.extract("### Enhanced version scoring\n```\nClarity up, format up\n```\n```\nSort {{X}} by date, newest first.\n```", "Sort {{X}}")
        self.assertEqual(r.prompt, "Sort {{X}} by date, newest first.")

    def test_a_block_with_the_slot_beats_a_longer_sample(self):
        text = "```\nSort {{X}} by date.\n```\nFor example:\n```\n%s\n```" % ("letter one " * 30)
        self.assertEqual(h.extract(text, "Sort {{X}}").prompt, "Sort {{X}} by date.")

    def test_label_gap_limit(self):
        for gap, wanted in ((3, "Sort by date."), (4, "long sample " * 30)):
            text = "## Enhanced prompt\n" + "Some prose line.\n" * gap + "```\nSort by date.\n```\ntext\n```\n%s\n```" % ("long sample " * 30)
            self.assertEqual(h.extract(text).prompt.strip(), wanted.strip())

    def test_plain_unfenced_reply_for_every_dev_fixture(self):
        """What an assistant with no skill might send: no fence, an opener and closing notes."""
        dev = os.path.join(os.path.dirname(h.__file__), "fixtures", "dev")
        import assertions
        import json
        own = {"F14": "Turn these commits into release notes. Group them by feature, fix and chore. Skip merge commits. {{COMMITS}}",
               "F17": "Write a product description for our new water bottle. Keep it under 100 words.",
               "F17b": None, "F10": None}
        for fid in sorted(os.listdir(dev)):
            with open(os.path.join(dev, fid, "fixture.json"), encoding="utf-8") as f:
                fx = json.load(f)
            with open(os.path.join(dev, fid, fx.get("original_file", fx["input_file"])), encoding="utf-8") as f:
                original = f.read()
            body = own.get(fid) or (original.strip() + "\n\nKeep the answer short.")
            reply = "Sure! Here's an improved version:\n\n%s\n\nSummary of changes:\n- Asked for a short answer.\n\nWant me to adjust anything?" % body
            with self.subTest(fixture=fid):
                r = h.extract(reply, original)
                self.assertEqual((r.status, r.prompt), ("prompt", body.strip()))
                if fid == "F10" or fid == "F04":
                    continue  # their originals carry the very defects (prefill, first person) that hard checks catch
                failed = [a["name"] for a in fx["assertions"] if (a["tier"], a["tag"]) == ("hard", "neutral")
                          and not assertions.check(a, original, r.prompt, reply)]
                self.assertEqual(failed, [])


class InsertTests(unittest.TestCase):
    def test_slot_is_filled(self):
        ok, text = h.insert("Classify {{TICKET}} now.", original="Classify {{TICKET}}.", test_input="printer jam")
        self.assertTrue(ok)
        self.assertEqual(text, "Classify printer jam now.")

    def test_lost_slot_is_a_failure(self):
        ok, _ = h.insert("Classify the ticket.", original="Classify {{TICKET}}.", test_input="x")
        self.assertFalse(ok)

    def test_every_use_of_the_slot_is_filled(self):
        ok, text = h.insert("{{T}} and again {{ T }}", original="{{T}}", test_input="x")
        self.assertEqual((ok, text), (True, "x and again x"))

    def test_no_slot_appends_input(self):
        ok, text = h.insert("Classify the ticket.", original="Classify the ticket.", test_input="printer jam")
        self.assertTrue(ok)
        self.assertEqual(text, "Classify the ticket.\n\nInput:\nprinter jam")


if __name__ == "__main__":
    unittest.main()
