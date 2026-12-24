"""Unit tests for tests/check_skill.py.

Each rule gets at least one input that must pass and one that must fail, so a
rule that silently stops firing (or fires on everything) is caught.

Run: python3 -I -m unittest discover -s tests -v
"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_skill as cs  # noqa: E402


GOOD_FM = (
    "---\n"
    "name: enhance\n"
    "description: >\n"
    "  Rewrites a prompt, skill or instruction file to current Claude guidance.\n"
    "  Use when the user asks to improve, enhance, optimize, refine or bulletproof a prompt.\n"
    "---\n"
)


def skill(body, fm=GOOD_FM):
    return fm + body


def rules(findings):
    return sorted({f.rule for f in findings})


class FrontmatterTests(unittest.TestCase):
    def test_good_frontmatter_passes(self):
        self.assertEqual(rules(cs.check_skill_text(skill("# T\n\nBody.\n"))), [])

    def test_missing_frontmatter_fails(self):
        self.assertIn("frontmatter", rules(cs.check_skill_text("# no frontmatter\n")))

    def test_yaml_a_parser_would_reject_or_cut_fails(self):
        for desc in ("Deploys it. Use when: the user says so", "Fixes issue #12 refs", '"Ship it" runs this', "[a] list", "- item", "~", ""):
            fm = "---\nname: enhance\ndescription: %s\n---\n" % desc
            self.assertIn("yaml", rules(cs.check_skill_text(skill("x\n", fm))), desc)
        for fm in (GOOD_FM.replace("  Use when", "Use when"), GOOD_FM.replace("name: enhance", "name: enhance\nname: enhance"), GOOD_FM.replace("  Use when", "\tUse when")):
            self.assertIn("yaml", rules(cs.check_skill_text(skill("x\n", fm))), fm)

    def test_nested_metadata_is_checked_too(self):
        good = "---\nname: enhance\nmetadata:\n  version: \"2.0.0\"\ndescription: Rewrites\n---\n"
        self.assertEqual(cs.yaml_problems(good), [])
        self.assertTrue(cs.yaml_problems(good.replace('"2.0.0"', "a: b")))
        self.assertTrue(cs.yaml_problems(good.replace("description: Rewrites", "  version: 3")))

    def test_safe_yaml_passes(self):
        for desc in ("Rewrites prompts", '"Rewrites prompts: all of them #1"', "'Rewrites prompts: all'", ">\n  Rewrites prompts: all of them #1"):
            self.assertEqual(cs.yaml_problems("---\nname: enhance\ndescription: %s\n---\n" % desc), [], desc)

    def test_wrong_name_fails(self):
        fm = GOOD_FM.replace("name: enhance", "name: enhancer")
        self.assertIn("name", rules(cs.check_skill_text(skill("x\n", fm))))

    def test_reserved_word_in_name_fails(self):
        self.assertTrue(cs.name_problems("claude-helper"))
        self.assertTrue(cs.name_problems("Bad_Name"))
        self.assertEqual(cs.name_problems("enhance"), [])

    def test_description_too_long_fails(self):
        fm = GOOD_FM.replace("Use when", "x" * 1100 + " Use when")
        self.assertIn("description", rules(cs.check_skill_text(skill("x\n", fm))))

    def test_angle_brackets_in_description_fail(self):
        fm = GOOD_FM.replace("Rewrites a prompt", "Rewrites a <prompt>")
        self.assertIn("description", rules(cs.check_skill_text(skill("x\n", fm))))

    def test_imperative_description_fails(self):
        # The v1 description starts with a bare imperative verb.
        fm = GOOD_FM.replace("Rewrites a prompt", "Transform any prompt")
        self.assertIn("third-person", rules(cs.check_skill_text(skill("x\n", fm))))

    def test_spec_keys_pass(self):
        fm = GOOD_FM.replace("---\n", "---\nlicense: MIT\nmetadata:\n  version: \"2.0.0\"\n", 1)
        self.assertEqual(rules(cs.check_skill_text(skill("x\n", fm))), [])

    def test_claude_code_only_key_fails(self):
        # argument-hint makes a claude.ai upload fail (enhance-D10).
        fm = GOOD_FM.replace("---\nname", '---\nargument-hint: "[x]"\nname', 1)
        self.assertIn("frontmatter-keys", rules(cs.check_skill_text(skill("x\n", fm))))

    def test_support_page_dependencies_key_fails(self):
        # A support page lists `dependencies`; the spec does not. The spec wins.
        fm = GOOD_FM.replace("---\nname", "---\ndependencies: x\nname", 1)
        self.assertIn("frontmatter-keys", rules(cs.check_skill_text(skill("x\n", fm))))

    def test_folded_scalar_is_joined(self):
        fm, _, _ = cs.parse_frontmatter(GOOD_FM + "body\n")
        self.assertTrue(fm["description"].startswith("Rewrites a prompt"))
        self.assertIn("bulletproof a prompt.", fm["description"])


class SelfSafetyTests(unittest.TestCase):
    def test_injection_line_fails(self):
        self.assertIn("self-safety", rules(cs.check_skill_text(skill("Run !`ls` now\n"))))

    def test_mid_word_bang_passes(self):
        self.assertEqual(rules(cs.check_skill_text(skill("KEY=!`cmd` is inert\n"))), [])

    def test_bang_fence_fails(self):
        self.assertIn("self-safety", rules(cs.check_skill_text(skill("```!\nls\n```\n"))))

    def test_unescaped_argument_placeholder_fails(self):
        self.assertIn("self-safety", rules(cs.check_skill_text(skill("Use $ARGUMENTS here\n"))))
        self.assertIn("self-safety", rules(cs.check_skill_text(skill("Use $1 here\n"))))

    def test_escaped_placeholder_passes(self):
        self.assertEqual(rules(cs.check_skill_text(skill("Keep \\$1 and \\$ARGUMENTS as written\n"))), [])

    def test_claude_variable_fails(self):
        self.assertIn("self-safety", rules(cs.check_skill_text(skill("See ${CLAUDE_SKILL_DIR}/x\n"))))

    def test_long_body_fails(self):
        self.assertIn("length", rules(cs.check_skill_text(skill("line\n" * 501))))


class VolatileFactTests(unittest.TestCase):
    def test_unsourced_percent_fails(self):
        self.assertIn("volatile-fact", rules(cs.check_skill_text(skill("Cuts errors by 37%.\n"))))

    def test_percent_word_fails(self):
        self.assertIn("volatile-fact", rules(cs.check_skill_text(skill("Up to 30 percent better.\n"))))

    def test_inline_primary_url_passes(self):
        line = "Up to 30 percent for long inputs (https://platform.claude.com/docs/x).\n"
        self.assertEqual(rules(cs.check_skill_text(skill(line))), [])

    def test_allow_comment_passes(self):
        line = "Costs \\$5.00. <!-- allow: price example; https://code.claude.com/docs/en/x -->\n"
        self.assertEqual(rules(cs.check_skill_text(skill(line))), [])

    def test_allow_comment_without_source_fails(self):
        line = "Costs \\$5.00. <!-- allow: price example -->\n"
        self.assertIn("volatile-fact", rules(cs.check_skill_text(skill(line))))

    def test_weights_table_is_exempt(self):
        body = "<!-- weights -->\n| Clarity | 20% |\n<!-- /weights -->\n"
        self.assertEqual(rules(cs.check_skill_text(skill(body))), [])

    def test_as_of_date_and_cve_fail(self):
        self.assertIn("volatile-fact", rules(cs.check_skill_text(skill("As of March 2026 it works.\n"))))
        self.assertIn("volatile-fact", rules(cs.check_skill_text(skill("See CVE-2026-1234.\n"))))

    def test_plain_numbers_pass(self):
        self.assertEqual(rules(cs.check_skill_text(skill("Ask 2-5 questions in 3 stages.\n"))), [])


class CountTests(unittest.TestCase):
    def test_stage_count_mismatch_fails(self):
        body = "A 3-stage pipeline.\n### Stage 1: A\n### Stage 2: B\n"
        self.assertIn("count", rules(cs.check_skill_text(skill(body))))

    def test_stage_count_match_passes(self):
        body = "A 2-stage pipeline.\n### Stage 1: A\n### Stage 2: B\n"
        self.assertEqual(rules(cs.check_skill_text(skill(body))), [])


class SuperlativeTests(unittest.TestCase):
    def test_body_superlatives_fail(self):
        for word in ["maximally effective", "bulletproof the prompt", "proven techniques",
                     "empirically validated", "research-backed"]:
            with self.subTest(word=word):
                self.assertIn("superlative", rules(cs.check_skill_text(skill(word + "\n"))))

    def test_bulletproof_as_trigger_verb_in_description_passes(self):
        self.assertEqual(rules(cs.check_skill_text(skill("ok\n"))), [])

    def test_word_boundary(self):
        self.assertEqual(rules(cs.check_skill_text(skill("improven is not a word\n"))), [])


class ModelNameTests(unittest.TestCase):
    def test_model_names_fail_and_clean_text_passes(self):
        # Built from the encoded denylist so this file never spells a name out.
        family = cs.model_families()[0]
        self.assertTrue(cs.model_hits("Use " + family.capitalize() + " 9 for this"))
        self.assertTrue(cs.model_hits("model: claude-" + family + "-9-9"))
        self.assertEqual(cs.model_hits("Use the per-model guide for your target model."), [])

    def test_scan_repo_finds_hit(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "a.md")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("ok\nthe " + cs.model_families()[1] + " guide\n")
            with open(os.path.join(d, "b.md"), "w", encoding="utf-8") as f:
                f.write("clean\n")
            hits = cs.check_models_files(d, ["a.md", "b.md"])
            self.assertEqual([(h.path, h.line) for h in hits], [("a.md", 2)])


class ReadmeTests(unittest.TestCase):
    SKILL = skill("### Stage 1: ANALYZE\n### Stage 2: ASK\n")

    def readme(self, url_line, stages=("Analyze", "Ask")):
        rows = "".join("| %d. %s | x |\n" % (i + 1, s) for i, s in enumerate(stages))
        return "# R\n\n```bash\n" + url_line + "\n```\n\n| Stage | What |\n|---|---|\n" + rows

    def run_readme(self, text, files=("SKILL.md",)):
        with tempfile.TemporaryDirectory() as d:
            for name in files:
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(self.SKILL)
            with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
                f.write(text)
            return rules(cs.check_readme(d))

    GOOD_URL = "curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md \\"

    def test_good_readme_passes(self):
        self.assertEqual(self.run_readme(self.readme(self.GOOD_URL)), [])

    def test_main_branch_url_fails(self):
        self.assertIn("install-url", self.run_readme(self.readme(self.GOOD_URL.replace("/master/", "/main/"))))

    def test_only_the_rollback_commit_may_be_pinned(self):
        url = "curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/%s/SKILL.md -o x"
        self.assertNotIn("install-url", self.run_readme(self.readme(url % "a32d304")))
        self.assertIn("install-url", self.run_readme(self.readme(url % "a32d305")))

    def test_curl_without_f_fails(self):
        self.assertIn("install-url", self.run_readme(self.readme(self.GOOD_URL.replace("-fsSL", "-sL"))))

    def test_missing_install_path_fails(self):
        url = self.GOOD_URL.replace("master/SKILL.md", "master/references/x.md")
        self.assertIn("install-path", self.run_readme(self.readme(url)))

    def test_stage_mismatch_fails(self):
        self.assertIn("stages", self.run_readme(self.readme(self.GOOD_URL, ("Analyze", "Identify"))))

    def test_broken_relative_link_fails(self):
        text = self.readme(self.GOOD_URL) + "\nSee [the plan](audit/missing.md).\n"
        self.assertIn("link", self.run_readme(text))

    def test_results_claim_inactive_without_method(self):
        self.assertEqual(self.run_readme(self.readme(self.GOOD_URL)), [])

    def test_results_claim_required_once_method_exists(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "evals", "results", "2.0.0-x"))
            with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(self.SKILL)
            sha = cs.sha256_file(os.path.join(d, "SKILL.md"))
            with open(os.path.join(d, "evals", "results", "2.0.0-x", "METHOD.md"), "w", encoding="utf-8") as f:
                f.write("SKILL.md sha256: " + sha + "\n")
            with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
                f.write(self.readme(self.GOOD_URL))
            self.assertIn("results-claim", rules(cs.check_readme(d)))
            with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
                f.write("# R\n\nMeasured: see [METHOD](evals/results/2.0.0-x/METHOD.md).\n"
                        + self.readme(self.GOOD_URL)[4:])
            self.assertEqual(rules(cs.check_readme(d)), [])
            with open(os.path.join(d, "SKILL.md"), "a", encoding="utf-8") as f:
                f.write("changed after the gate\n")
            self.assertIn("results-claim", rules(cs.check_readme(d)))


class ReleaseReviewTests(unittest.TestCase):
    """Bugs the 2.0.0 release review found in these checks."""

    def test_newest_method_is_picked_by_version_number(self):
        paths = ["evals/results/2.0.%s-2027-01-01/METHOD.md" % n for n in ("10", "9", "2")]
        self.assertEqual(cs.newest_method(paths), paths[0])

    def test_readme_must_link_the_newest_method(self):
        with tempfile.TemporaryDirectory() as d:
            for n in ("9", "10"):
                os.makedirs(os.path.join(d, "evals", "results", "2.0.%s-x" % n))
                open(os.path.join(d, "evals", "results", "2.0.%s-x" % n, "METHOD.md"), "w").close()
            open(os.path.join(d, "SKILL.md"), "w").close()
            with open(os.path.join(d, "README.md"), "w") as f:
                f.write("# R\n\nSee [it](evals/results/2.0.9-x/METHOD.md).\n")
            self.assertIn("must link evals/results/2.0.10-x/METHOD.md", " ".join(x.msg for x in cs.check_readme(d)))

    def test_files_with_non_ascii_names_are_listed(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "\u00e9.md"), "w").close()
            for args in (["init", "-q"], ["add", "."]):
                subprocess.run(["git", "-C", d] + args, check=True)
            self.assertEqual(cs.tracked_files(d), ["\u00e9.md"])


class ClaimsTests(unittest.TestCase):
    SOURCED = {"id": "C1", "text": "Tags help Claude", "kind": "source", "source": "https://platform.claude.com/docs/x",
               "fetched": "2026-12-24", "quote": "XML tags help Claude"}

    def run_claims(self, body, *rows):
        return rules(cs.check_claims(skill(body), rows))

    def test_listed_sentence_passes(self):
        self.assertEqual(self.run_claims("Tags help Claude.\n", self.SOURCED), [])

    def test_unlisted_facts_fail(self):
        for line in ("Research says so.", "It shows gains.", "Use 7 words.", "This outperforms lists.", "It reduces errors.", "Tags help Claude.",
                     "Tags cut errors in half.", "The docs recommend tags.", "According to Anthropic, tags win.", "Roles boost accuracy.",
                     "```\ncode\n```\nIt reduces errors.", "See Stage 3; it reduces errors.", "Use ```` ```xml ```` since research says so."):
            self.assertEqual(self.run_claims(line + "\n"), ["claims"], line)

    def test_a_second_fact_on_a_listed_line_fails(self):
        self.assertEqual(self.run_claims("Tags help Claude. It reduces errors.\n", self.SOURCED), ["claims"])

    def test_plain_advice_references_and_code_pass(self):
        self.assertEqual(self.run_claims("Say it once.\nSee Stage 3 and `X/10`.\n### Stage 1: ANALYZE\n1. First\n```\n5 of 6\n```\n"), [])

    def test_a_number_must_be_in_the_quote(self):
        row = dict(self.SOURCED, text="gains of up to 90 percent", quote="gains of up to 30 percent")
        self.assertEqual(self.run_claims("We saw gains of up to 90 percent.\n", row), ["claims"])

    def test_a_fact_in_the_description_fails(self):
        fm = GOOD_FM.replace("Use when", "Research says it wins. Use when")
        self.assertEqual(rules(cs.check_claims(skill("x\n", fm), [])), ["claims"])

    def test_a_broken_repeated_or_tiny_row_fails(self):
        self.assertEqual(self.run_claims("Tags help Claude.\n", self.SOURCED, self.SOURCED), ["claims"])
        self.assertEqual(self.run_claims("Tags help Claude.\n", dict(self.SOURCED, quote=None)), ["claims"])
        self.assertEqual(self.run_claims("It often works.\n", dict(self.SOURCED, text="often", kind="design")), ["claims"])

    def test_the_skill_job_runs_the_claims_check(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "evals"))
            with open(os.path.join(d, "evals", "claims.csv"), "w") as f:
                f.write("id,text,kind,source,fetched,quote\n")
            for body, status in (("Say it once.\n", 0), ("It reduces errors.\n", 1)):
                with open(os.path.join(d, "SKILL.md"), "w") as f:
                    f.write(skill(body))
                self.assertEqual(cs.main(["--job", "skill", "--root", d]), status)

    def test_stale_or_unsourced_row_fails(self):
        self.assertEqual(self.run_claims("Nothing here.\n", self.SOURCED), ["claims"])
        for key, bad in (("source", "https://example.com/x"), ("quote", " "), ("fetched", "today"), ("kind", "opinion")):
            self.assertEqual(self.run_claims("Tags help Claude.\n", dict(self.SOURCED, **{key: bad})), ["claims"], key)

    def test_legacy_statistics_are_caught(self):
        for line in LegacyLintProof.SKILL_LINES[4:7]:
            self.assertEqual(self.run_claims(line + "\n"), ["claims"], line)


class LegacyLintProof(unittest.TestCase):
    """Standard C: known-bad lines taken verbatim from v1 (a32d304) must be caught."""

    SKILL_LINES = [
        "Take any prompt and transform it into a maximally effective, Claude-optimized version.",
        "it bulletproofs structure, fills gaps, and ensures Claude gets the clearest possible instructions.",
        "| **Clarity** | 20% | Intent is unambiguous; a colleague could follow it cold |",
        "These are empirically validated, highest-impact techniques.",
        "Single highest-impact formatting technique for Claude — reduces factual errors by 37% vs unstructured prompts.",
        "Move all background, reference material, and setup ABOVE the task/question. Up to 30% improvement in response quality.",
        '"If unsure about X, say so and explain what information would increase certainty rather than guessing." Reduces hallucination by 40-60%.',
        "These are research-backed anti-patterns. Applying them makes prompts worse.",
        '- **Sound confidently useful** — "Applies proven techniques" not "attempts to apply some techniques"',
        '- **Calibrated confidence** — "When confidence is below 80%, say so and explain what would increase certainty"',
    ]

    def test_every_legacy_skill_line_is_caught(self):
        caught = [line for line in self.SKILL_LINES if cs.check_skill_text(skill(line + "\n"))]
        print("\nlint proof: caught %d of %d legacy SKILL.md lines" % (len(caught), len(self.SKILL_LINES)))
        self.assertEqual(len(caught), len(self.SKILL_LINES))

    def test_legacy_description_is_caught(self):
        fm = GOOD_FM.replace("Rewrites a prompt, skill or instruction file to current Claude guidance.",
                             "Transform any prompt into a maximally effective, Claude-optimized version.")
        self.assertEqual(rules(cs.check_skill_text(skill("ok\n", fm))), ["superlative", "third-person"])

    def test_legacy_readme_install_line_is_caught(self):
        line = "curl -sL https://raw.githubusercontent.com/MavProDev/claude-enhance/main/SKILL.md \\"
        self.assertIn("install-url", ReadmeTests().run_readme(ReadmeTests().readme(line)))


class MeasuredBlockTests(unittest.TestCase):
    def test_block_must_equal_the_gates_sentences(self):
        import hashlib
        import json
        import os
        import tempfile
        block = "<!-- measured -->\n%s<!-- /measured -->\n"
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(cs.check_measured(d, "No results yet."), [])
            self.assertEqual(len(cs.check_measured(d, block % "Faster!\n")), 1)
            os.makedirs(os.path.join(d, "evals", "results"))
            with open(os.path.join(d, "evals", "results", "gate.json"), "w") as f:
                json.dump({"sentences": ["A.", "B."], "v2_sha256": hashlib.sha256(b"skill").hexdigest()}, f)
            with open(os.path.join(d, "SKILL.md"), "w") as f:
                f.write("skill")
            self.assertEqual(cs.check_measured(d, block % "- A.\n- B.\n"), [])
            for text in ("nothing", block % "A.\n", block % "A.\nB, and better!\n"):
                self.assertEqual(len(cs.check_measured(d, text)), 1)
            with open(os.path.join(d, "SKILL.md"), "w") as f:
                f.write("edited after the gate")
            self.assertIn("another SKILL.md", cs.check_measured(d, block % "- A.\n- B.\n")[0].msg)


if __name__ == "__main__":
    unittest.main()
