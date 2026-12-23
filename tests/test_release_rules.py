"""Tests for the release rules (evals/stats.py), the seal checker and the trigger scorer."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "evals"), os.path.join(ROOT, "tests")]
import gate  # noqa: E402
import run  # noqa: E402
import seal  # noqa: E402
import stats  # noqa: E402
import trigger  # noqa: E402
from test_run import Bench, ns  # noqa: E402


class Rules(unittest.TestCase):
    def test_downstream_margin_edges(self):
        self.assertTrue(stats.gb_fails(new=40, old=45, original=44, trials=48))
        self.assertFalse(stats.gb_fails(new=41, old=45, original=45, trials=48))
        self.assertTrue(stats.gb_fails(new=40, old=36, original=45, trials=48))  # losing to the original is enough

    def test_claim_needs_more_than_a_majority(self):
        self.assertEqual([c for c in ((5, 0), (4, 0), (7, 1), (6, 1), (6, 2), (0, 0)) if stats.claim_holds(*c)], [(5, 0), (7, 1)])

    def test_soft_margin(self):
        self.assertEqual(stats.soft_margin([1] * 72, 0.9), 6)  # plan's worked example: independent checks
        sizes = [4] * 24
        m = stats.soft_margin(sizes, 0.9)
        self.assertLessEqual(stats.soft_fail_probability(sizes, 0.9, 0.9, m), 0.05)
        self.assertGreater(stats.soft_fail_probability(sizes, 0.9, 0.9, m - 1), 0.05)
        self.assertEqual([stats.ga_soft_fails(20, n, 6) for n in (14, 13)], [False, True])

    def test_two_tries_match_a_brute_force_sum(self):
        new, old = stats.clustered(3, 8, 0.7, 0.1), stats.clustered(3, 8, 0.9, 0.1)
        orig, m = stats.binom(24, 0.9), stats.GB_MARGIN[24]
        brute = sum(old[o] * orig[g] * sum(p for n, p in enumerate(new) if n <= max(o, g) - m) ** 2 for o in range(25) for g in range(25))
        self.assertAlmostEqual(stats.gb_fail_probability(0.7, 0.9, 0.9, 0.1, fixtures=1, tries=2), brute, places=12)

    def test_false_fail_matches_a_brute_force_sum(self):
        # Hand-checkable small case: 1 fixture x 3 runs x 8 inputs, no clustering.
        p, d = 0.7, stats.binom(24, 0.7)
        brute = sum(d[n] * d[o] * d[g] for n in range(25) for o in range(25) for g in range(25) if n <= o - 4 or n <= g - 4)
        self.assertAlmostEqual(stats.gb_fail_probability(p, p, p, 0, fixtures=1), brute, places=12)

    def test_distributions_sum_to_one_and_keep_their_mean(self):
        for icc in (0, 0.1, 0.3):
            d = stats.clustered(6, 8, 0.7, icc)
            self.assertAlmostEqual(sum(d), 1)
            self.assertAlmostEqual(sum(k * x for k, x in enumerate(d)), 48 * 0.7)


# --- one whole held-out eval, from transcript files to the gate's exit status ---

CHECKS = [("slot", "slot_set_equal", "hard", "neutral", {}),
          ("tone", "regex_present", "soft", "neutral", {"pattern": "polite"}),
          ("length", "regex_present", "soft", "neutral", {"pattern": "short"}),
          ("caps", "caps_not_more", "soft", "style", {}),
          ("wording", "regex_present", "hard", "feature", {"pattern": "rubric estimate", "where": "reply"})]
GOOD = "Write a polite, short reply to {{X}}."


def make_set(folder):
    """Eight tiny held-out fixtures with the real ids and file layout."""
    for fid in sorted(seal.IDS):
        task = fid in gate.TASKS
        put = lambda name, text: run.write(os.path.join(folder, fid, name), text)
        fx = {"id": fid, "kind": "task" if task else "rewrite", "invocation": "slash", "input_file": "input.md", "turn1": "/enhance <<INPUT>>",
              "assertions": [dict(zip(("name", "type", "tier", "tag", "args"), c)) for c in CHECKS]}
        if task:
            fx["inputs_file"] = "inputs.jsonl"
            put("inputs.jsonl", "".join(json.dumps({"id": str(i), "input": "mail %d" % i, "expected": {"label": "yes"}}) + "\n" for i in range(8)))
            put("grader.json", json.dumps({"type": "json_fields", "args": {"fields": ["label"]}}))
        put("fixture.json", json.dumps(fx))
        put("input.md", "Reply politely and briefly to {{X}}, for %s." % fid)
        put("answers.md", "Use your judgment.")


class WholeEval(Bench):
    def setUp(self):
        super().setUp()
        self.set = os.path.join(self.tmp.name, "set")
        out = os.path.join(self.tmp.name, "out")
        make_set(self.set)
        for module, name, value in ((seal, "OUT", out), (run, "SANITY", os.path.join(out, "SANITY.json")),
                                    (gate, "MARGIN_FILE", os.path.join(out, "SOFT_MARGIN.json")), (gate, "HERE", os.path.join(self.tmp.name, "x"))):
            p = unittest.mock.patch.object(module, name, value)
            p.start()
            self.addCleanup(p.stop)
        run.write(os.path.join(out, "MANIFEST.sha256"), seal.manifest(self.set))
        run.write(os.path.join(self.tmp.name, "x", "heldout", "SEALED_COMMIT"), "abc\n")
        run.write(os.path.join(out, "SOFT_MARGIN.json"), json.dumps({"m": 6}))
        self.sanity(original=16)

    def sanity(self, original, s_b=True, commit="abc"):
        run.write(run.SANITY, json.dumps({"sealed_commit": commit, "tasks": {t: {"S-a": True, "S-b": s_b, "original": original} for t in gate.TASKS}}))

    def play(self, root="r", variants=("old", "new", "baseline"), prompts=None, right=None):
        """prompts: version -> delivered prompt. right: version -> correct answers per 8 inputs."""
        prompts, right = prompts or {}, right or {}
        self.st = run.State(os.path.join(self.tmp.name, root))
        self.prep(["all"], list(variants), runs=3, fixtures=self.set)
        for jid in self.open_jobs():
            v = self.st.d["runs"][self.st.d["jobs"][jid]["run"]]["variant"]
            self.answer(jid, ("Rubric estimate by the model.\n\n" if v == "new" else "") + "```\n%s\n```" % prompts.get(v, GOOD))
        self.collect()
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=0))
        for jid in self.open_jobs():
            job = self.st.d["jobs"][jid]
            ok = job["input"] < right.get(self.st.d["runs"][job["run"]]["variant"], 5)
            self.answer(jid, json.dumps({"label": "yes" if ok else "no"}))
        self.collect()
        self.st.save()
        return self.st.root

    def gate(self, *args):
        """(exit status, printed result) of the real command."""
        with unittest.mock.patch.object(sys, "argv", ["gate.py", "--root"] + list(args)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stop:
                gate.main()
        return stop.exception.code, json.loads(out.getvalue()) if out.getvalue() else {}

    def test_no_change_passes_and_claims_nothing(self):
        code, out = self.gate(self.play())
        self.assertEqual((code, out["verdict"]), (0, "pass"))
        self.assertEqual(out["better_than_v1"], {"holds": False, "wins": 0, "ties": 8, "losses": 0})  # v2-only wording is no win
        self.assertEqual(out["tasks"]["left_out"], [])
        self.assertNotIn("H-R", json.dumps(out))

    def test_fewer_right_answers_fail_at_the_margin(self):
        for new, original, code in ((5, 17, 0), (4, 10, 1), (5, 18, 1)):  # v2 gets 30, 24, 30 of 48; v1 has 30, the original twice this
            with self.subTest(new=new, original=original):
                self.sanity(original)
                self.assertEqual(self.gate(self.play("r%s%s" % (new, original), right={"new": new}))[0], code)

    def test_lost_requirements_fail_even_with_style_gains(self):
        code, out = self.gate(self.play(prompts={"new": "Write a reply to {{X}}.", "old": "You MUST write a polite, short reply to {{X}}."}))
        self.assertEqual((code, out["soft"]["v2"], out["soft"]["v1"]), (1, 0, 48))
        self.assertGreater(out["style"]["v2"], out["style"]["v1"])

    def test_a_lost_slot_fails(self):
        code, out = self.gate(self.play(prompts={"new": "Write a polite, short reply."}))
        self.assertEqual((code, out["hard"]["v2_failures"], out["tasks"]["new"]), (1, 24, 0))

    def test_each_claim_uses_its_own_rival(self):
        _, out = self.gate(self.play(prompts={"baseline": "Write a reply to {{X}}."}))
        self.assertEqual((out["better_than_v1"]["wins"], out["beats_plain_request"]), (0, {"holds": True, "wins": 6, "ties": 2, "losses": 0}))

    def test_small_task_leads_are_ties(self):
        _, out = self.gate(self.play(right={"new": 6, "baseline": 4}))  # +3 of 24 against v1, +6 against the plain request
        self.assertEqual((out["better_than_v1"]["wins"], out["beats_plain_request"]["wins"]), (0, 2))

    def test_a_run_with_missing_checks_gives_no_verdict(self):
        st, grades = gate.load(self.play())
        expected = gate.expected_checks(st)
        self.assertIsNotNone(gate.arm(st.d["runs"], grades, "new", expected))
        for drop in (grades["assertions"][:-1], [], grades["assertions"] + grades["assertions"][-1:]):
            self.assertIsNone(gate.arm(st.d["runs"], dict(grades, assertions=drop), "old", expected) and
                              gate.arm(st.d["runs"], dict(grades, assertions=drop), "new", expected) and
                              gate.arm(st.d["runs"], dict(grades, assertions=drop), "baseline", expected))

    def test_an_unusable_task_counts_in_no_claim(self):
        tasks = {t: {"S-a": True, "S-b": t == "H-T2", "original": 16} for t in gate.TASKS}
        run.write(run.SANITY, json.dumps({"sealed_commit": "abc", "tasks": tasks}))
        code, out = self.gate(self.play(right={"new": 8, "old": 5}))
        self.assertEqual((code, out["tasks"]["of"], out["tasks"]["left_out"]), (0, 24, ["H-T1"]))
        self.assertEqual({k: out["better_than_v1"][k] for k in ("wins", "ties", "losses")}, {"wins": 1, "ties": 6, "losses": 0})

    def test_unusable_tasks_leave_the_decision_to_the_owner(self):
        self.sanity(original=23, s_b=False)
        code, out = self.gate(self.play(right={"new": 0}))
        self.assertEqual((code, out["verdict"]), (2, "none"))
        self.assertEqual(out["tasks"]["left_out"], list(gate.TASKS))

    def test_damaged_or_wrong_data_gives_no_verdict(self):
        root = self.play()
        good = run.read(os.path.join(root, "state.json"))

        def damage(change):
            d = json.loads(good)
            change(d)
            run.write(os.path.join(root, "state.json"), json.dumps(d))
            return self.gate(root)[0]
        first = lambda d, v: next(k for k, r in d["runs"].items() if r["variant"] == v and r["fixture"] == "H-R1")
        self.assertEqual(damage(lambda d: None), 0)
        self.assertEqual(damage(lambda d: d["runs"].pop(first(d, "new"))), 2)
        self.assertEqual(damage(lambda d: d["runs"].update(extra=dict(d["runs"][first(d, "new")]))), 2)
        self.assertEqual(damage(lambda d: d["runs"][first(d, "baseline")].update(status="invalid")), 2)
        self.assertEqual(damage(lambda d: next(j for j in d["jobs"].values() if "input" in j).update(status="open")), 2)
        self.assertIsInstance(damage(lambda d: d["skills"].update(old="tampered")), str)
        self.assertIsInstance(damage(lambda d: d["runs"].clear()), str)
        run.write(os.path.join(root, "state.json"), good)
        self.sanity(16, commit="other")
        self.assertIsInstance(self.gate(root)[0], str)
        self.sanity(16)
        run.write(os.path.join(self.set, "H-R1", "input.md"), "edited")
        self.assertIsInstance(self.gate(root)[0], str)

    def test_the_rerun_judges_a_changed_v2_against_the_first_v1(self):
        first = self.play("first", right={"new": 2})
        self.assertEqual(self.gate(first)[0], 1)
        again = self.play("same", variants=["new"])
        self.assertIsInstance(self.gate(again, "--first", first)[0], str)
        self.skills["HEAD"] = "fixed"
        code, out = self.gate(self.play("fixed", variants=["new"]), "--first", first)
        self.assertEqual((code, out["tasks"]["old"]), (0, 30))
        self.assertNotIn("better_than_v1", out)


class PreregMatchesCode(unittest.TestCase):
    """The document people approve must state the rules the code applies."""

    def test_margins_and_rates(self):
        doc = run.read(os.path.join(ROOT, "evals", "PREREG.md"))
        soft = json.loads(run.read(os.path.join(ROOT, "evals", "heldout", "SOFT_MARGIN.json")))
        sizes, m, m1 = soft["soft_checks_per_fixture"] * 3, stats.GB_MARGIN[48], stats.GB_MARGIN[24]
        self.assertEqual(soft["m"], stats.soft_margin(sizes, stats.SOFT_RATE))
        pc = lambda x: "%.1f%%" % (100 * x)
        rows = lambda new, old: " | ".join(pc(stats.gb_fail_probability(new, old, old, i)) for i in (0, 0.1, 0.3))
        for text in ("at least %d fewer of 48 answers right than v1, **or** at least %d fewer" % (m, m), "24 answers, margin %d. With none" % m1,
                     "`m` = **%d**" % soft["m"], "has %d of them" % sum(sizes), "at least %d of 24 right" % run.LOW,
                     "| 95% | " + rows(0.95, 0.95), "| 90% | " + rows(0.9, 0.9), "(from 95%) | " + rows(0.85, 0.95), "(from 95%) | " + rows(0.75, 0.95),
                     "Catches a 20-point drop | " + " | ".join(pc(stats.soft_fail_probability(sizes, 0.7, 0.9, soft["m"], i)) for i in (0, 0.3))):
            self.assertIn(text, doc)


class Seal(unittest.TestCase):
    def fixture(self, d, bad_reply, plain="Write one poem on {{X}}."):
        f = os.path.join(d, "H-R5")
        put = lambda name, text: run.write(os.path.join(f, name), text)
        put("input.md", "Write a poem about {{X}}")
        put("answers.md", "Any length.")
        put("fixture.json", json.dumps({"id": "H-R5", "kind": "rewrite", "invocation": "slash", "input_file": "input.md", "turn1": "/enhance <<INPUT>>",
                                        "assertions": [{"name": "slot", "type": "slot_set_equal", "tier": "hard", "tag": "neutral", "args": {}}]}))
        put("refs/good.md", "```\nWrite a short poem about {{X}}\n```")
        put("refs/good-plain.md", plain)
        put("refs/bad.json", json.dumps({"slot": bad_reply}))
        return f

    def test_accepts_a_check_that_can_fail(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(seal.check_fixture(self.fixture(d, "```\nWrite a poem\n```")), (1, []))

    def test_rejects_a_mutant_that_passes_or_has_no_prompt(self):
        for reply, why in (("```\nWrite about {{X}}\n```", "passes its bad reply"), ("Who is it for?", "wrong reason")):
            with tempfile.TemporaryDirectory() as d:
                self.assertIn(why, seal.check_fixture(self.fixture(d, reply))[1][0])


    def test_rejects_a_neutral_check_only_one_style_passes(self):
        with tempfile.TemporaryDirectory() as d:
            f = self.fixture(d, "```\nWrite a poem\n```", plain="Write one poem.")
            self.assertIn("plain-style", seal.check_fixture(f)[1][0])

    def test_seal_and_fetch_keep_the_text_out_of_this_clone(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            sh = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True).stdout
            remote, clone, draft = (os.path.join(d, n) for n in ("remote", "clone", "draft"))
            sh("git", "init", "-q", "--bare", remote)
            sh("git", "init", "-q", clone)
            for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
                sh("git", "-C", clone, "config", k, v)
            sh("git", "-C", clone, "remote", "add", "origin", remote)
            make_set(draft)
            a = lambda **kw: ns(**dict(dict(dir=draft, store=os.path.join(d, "store"), parent=None, verbose=False), **kw))
            with unittest.mock.patch.multiple(seal, REPO=clone, OUT=os.path.join(d, "out"), cmd_check=lambda a: True), contextlib.redirect_stdout(io.StringIO()) as out:
                seal.cmd_seal(a())
                seal.cmd_fetch(a(dir=os.path.join(d, "copy")))
                self.assertIn("manifest matches", out.getvalue())
                self.assertNotIn("politely", out.getvalue())
                sh("git", "-C", clone, "fetch", "-q", "origin")
                self.assertEqual(sh("git", "-C", clone, "count-objects").split()[0], "0")
                self.assertEqual(sh("git", "-C", clone, "for-each-ref"), "")
                manifest = os.path.join(d, "out", "MANIFEST.sha256")
                run.write(manifest, run.read(manifest).replace("a", "b"))
                with self.assertRaises(SystemExit):
                    seal.cmd_fetch(a(dir=os.path.join(d, "copy2")))


class Trigger(unittest.TestCase):
    def reply(self, **changes):
        want = {str(q["id"]): "enhance" if q["want"] else "none" for q in trigger.queries()}
        want.update(changes)
        return json.dumps(want)

    def test_scores(self):
        self.assertEqual(trigger.score(self.reply()), (10, 0))
        self.assertEqual(trigger.score(self.reply(**{"1": "none", "11": "enhance"})), (9, 1))
        self.assertIsNone(trigger.score('{"1": "enhance"}'))

    def test_rule(self):
        self.assertTrue(trigger.not_worse((28, 2), (25, 5)))
        self.assertFalse(trigger.not_worse((28, 2), (24, 2)))
        self.assertFalse(trigger.not_worse((28, 2), (30, 6)))

    def test_set_is_balanced_and_covers_the_old_verbs(self):
        qs = trigger.queries()
        self.assertEqual([sum(q["want"] for q in qs), len(qs)], [10, 20])
        text = " ".join(q["text"].lower() for q in qs if q["want"])
        for verb in ("improve", "enhance", "optimize", "refine", "bulletproof"):
            self.assertIn(verb, text)


if __name__ == "__main__":
    unittest.main()
