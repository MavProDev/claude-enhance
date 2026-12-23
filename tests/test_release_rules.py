"""Tests for the release rules (evals/stats.py), the seal checker and the trigger scorer."""
import contextlib
import io
import itertools
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "evals"), os.path.join(ROOT, "tests")]
import gate  # noqa: E402
import records  # noqa: E402
import run  # noqa: E402
import seal  # noqa: E402
import stats  # noqa: E402
import trigger  # noqa: E402
from test_run import Bench, ns  # noqa: E402


class Rules(unittest.TestCase):
    def test_downstream_margin_edges(self):
        self.assertTrue(stats.gb_fails(new=40, old=45, trials=48))
        self.assertFalse(stats.gb_fails(new=41, old=45, trials=48))
        self.assertTrue(stats.gb_fails(new=18, old=22, trials=24))
        self.assertFalse(stats.gb_fails(new=19, old=22, trials=24))

    def test_claim_needs_more_than_a_majority(self):
        self.assertEqual([c for c in ((5, 0), (4, 0), (7, 1), (6, 1), (6, 2), (0, 0)) if stats.claim_holds(*c)], [(5, 0), (7, 1)])

    def test_soft_margin(self):
        self.assertEqual(stats.soft_margin([1] * 72, 0.9), 6)  # plan's worked example: independent checks
        sizes = [4] * 24
        m = stats.soft_margin(sizes, 0.9)
        self.assertLessEqual(stats.soft_fail_probability(sizes, 0.9, 0.9, m), 0.05)
        self.assertGreater(stats.soft_fail_probability(sizes, 0.9, 0.9, m - 1), 0.05)
        self.assertEqual([stats.ga_soft_fails(20, n, 6) for n in (14, 13)], [False, True])

    def test_task_rule_matches_a_brute_force_sum(self):
        new, old, m = stats.clustered(3, 8, 0.7, 0.1), stats.clustered(3, 8, 0.9, 0.1), stats.GB_MARGIN[24]
        for tries in (1, 2):
            brute = sum(p * sum(q for n, q in enumerate(new) if n <= o - m) ** tries for o, p in enumerate(old))
            self.assertAlmostEqual(stats.gb_fail_probability(0.7, 0.9, 0.1, fixtures=1, tries=tries), brute, places=12)

    def test_hard_rule_matches_the_gate_by_enumeration(self):
        """Every outcome of 3 v1, 3 v2 and 3 repeat rewrites of one fixture, judged by gate.hard_rule itself."""
        q_new, q_old, total = 0.2, 0.1, 0.0
        row = lambda v, ok: {"fixture": "H-R1", "variant": v, "assertion": "c", "tier": "hard", "tag": "neutral", "passed": ok}
        for bits in itertools.product((True, False), repeat=9):
            v1, v2, again = bits[:3], bits[3:6], bits[6:]
            weight = 1.0
            for ok, q in zip(bits, (q_old,) * 3 + (q_new,) * 6):
                weight *= 1 - q if ok else q
            arms = [{"rows": {"H-R1": [row(v, ok) for ok in oks]}} for v, oks in (("old", v1), ("new", v2))]
            blocking, pending, _, _ = gate.hard_rule(arms[0], arms[1], {"H-R1": [row("new", ok) for ok in again]})
            self.assertEqual(pending, 0)
            total += weight * (blocking > 0)
        self.assertAlmostEqual(stats.hard_block(q_new, q_old), total, places=12)

    def test_clean_pass_matches_a_brute_force_sum(self):
        d = stats.clustered(6, 8, 0.95, 0.1)
        tasks = sum(a * b for o, a in enumerate(d) for n, b in enumerate(d) if n > o - 5 and n > 47 - 5)
        self.assertAlmostEqual(stats.clean_pass(47, sizes=(), soft_m=0, q_hard=0), tasks, places=12)
        self.assertAlmostEqual(stats.trails_probability(47, 0.95, 0.1), sum(d[:43]), places=12)

    def test_whole_gate_target(self):
        soft = json.loads(run.read(os.path.join(ROOT, "evals", "heldout", "SOFT_MARGIN.json")))
        self.assertLessEqual(stats.gate_false_fail(sizes=soft["soft_checks_per_fixture"] * 3, soft_m=soft["m"]), 0.10)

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
        make_set(self.set)
        self.seal_as_is(self.set)
        for module, name, value in ((run, "SANITY", os.path.join(self.out, "SANITY.json")), (run, "OVERRIDES", os.path.join(self.out, "OVERRIDES.json")),
                                    (gate, "MARGIN_FILE", os.path.join(self.out, "SOFT_MARGIN.json")), (gate, "RESULT", os.path.join(self.out, "gate.json"))):
            p = unittest.mock.patch.object(module, name, value)
            p.start()
            self.addCleanup(p.stop)
        run.write(os.path.join(self.out, "SOFT_MARGIN.json"), json.dumps({"m": 6}))
        records.append("prep", sealed_commit="abc", root="s", variants=["original"], v2=None)
        self.sanity(original=22)

    def sanity(self, original, commit="abc", **wrong):
        """original: passes of 24 per task."""
        tasks = {t: dict(run.sanity_verdict(original, 0), original=original, degraded=0, **wrong) for t in gate.TASKS}
        run.write(run.SANITY, json.dumps({"sealed_commit": commit, "root": "s", "tasks": tasks}))

    def play(self, root="r", variants=("old", "new", "baseline"), prompts=None, right=None, slips=()):
        """prompts: version -> delivered prompt. right: version -> correct answers per 8 inputs (7 by default).
        slips: run ids whose prompt loses its slot."""
        prompts, right = prompts or {}, right or {}
        self.st = run.State(os.path.join(self.tmp.name, root))
        self.prep(["all"], list(variants), runs=3, fixtures=self.set)
        for jid in self.open_jobs():
            rid = self.st.d["jobs"][jid]["run"]
            v = self.st.d["runs"][rid]["variant"]
            text = prompts.get(v, GOOD)
            self.answer(jid, ("Rubric estimate by the model.\n\n" if v == "new" else "") + "```\n%s\n```" % (text.replace("{{X}}", "me") if rid in slips else text))
        self.collect()
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=0, line="t"))
        for jid in self.open_jobs():
            job = self.st.d["jobs"][jid]
            ok = job["input"] < right.get(self.st.d["runs"][job["run"]]["variant"], 7)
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

    def repeat(self, slips=()):
        """Run the confirmation step on the current root."""
        self.quiet(run.cmd_confirm, self.st, ns(first=None, line="t"))
        for jid in self.open_jobs():
            rid = self.st.d["jobs"][jid]["run"]
            self.answer(jid, "```\n%s\n```" % (GOOD.replace("{{X}}", "me") if rid in slips else GOOD))
        self.collect()
        self.st.save()

    def test_no_change_passes_and_claims_nothing(self):
        code, out = self.gate(self.play())
        self.assertEqual(seal.unpacked(), [os.path.realpath(self.st.root)])
        self.assertEqual((code, out["verdict"]), (0, "pass"))
        self.assertEqual(out["better_than_v1"], {"holds": False, "wins": 0, "ties": 8, "losses": 0})  # v2-only wording is no win
        self.assertNotIn("H-R", json.dumps(out))
        self.assertEqual(json.loads(run.read(gate.RESULT))["verdict"], "pass")
        last = records.entries()[-1]
        self.assertEqual((last["event"], last["verdict"], last["v2"]), ("gate", "pass", out["v2_sha256"]))

    def test_task_rule_compares_with_version_1_only(self):
        # v1 gets 7 of 8 everywhere: 42 of 48. Margin 5.
        for new, code in ((7, 0), (6, 1)):
            with self.subTest(new=new):
                self.fresh_log()
                self.assertEqual(self.gate(self.play("r%d" % new, right={"new": new}))[0], code)

    def fresh_log(self):
        if os.path.exists(records.LOG):
            os.remove(records.LOG)
        for agent in ("enh-leaf-rewrite", "enh-leaf-task"):
            records.append("leafcheck", agent=agent, sha256=records.agent_file(agent)[0])
        records.append("prep", sealed_commit="abc", root="s", variants=["original"], v2=None)

    def test_trailing_the_original_goes_to_the_owner_and_into_the_readme(self):
        self.sanity(original=24)
        code, out = self.gate(self.play(right={"new": 7, "old": 7}))  # 42 against 48
        self.assertEqual((code, out["verdict"], out["tasks"]["trails_original"]), (3, "owner decides", {"v1": True, "v2": True}))
        self.assertIn("Both versions' rewrites answered worse than the original prompts on these tasks.", out["sentences"])

    def test_lost_requirements_fail_even_with_style_gains(self):
        code, out = self.gate(self.play(prompts={"new": "Write a reply to {{X}}.", "old": "You MUST write a polite, short reply to {{X}}."}))
        self.assertEqual((code, out["soft"]["v2"], out["soft"]["v1"]), (1, 0, 48))
        self.assertGreater(out["style"]["v2"], out["style"]["v1"])

    def test_a_hard_failure_v1_does_not_have_must_repeat_to_block(self):
        for again, code, key in (((), 0, "did_not_repeat"), (("H-R1-new-5",), 1, "blocking")):
            with self.subTest(again=again):
                self.fresh_log()
                root = self.play("r" + key, slips=("H-R1-new-2",))
                first = self.gate(root)
                self.assertEqual((first[0], first[1]["verdict"]), (2, "repeat needed"))
                self.repeat(slips=again)
                got, out = self.gate(root)
                self.assertEqual((got, out["hard"][key], out["hard"]["first_seen_in_repeats"]), (code, 1, 0))

    def test_failing_twice_blocks_at_once(self):
        code, out = self.gate(self.play(slips=("H-R1-new-1", "H-R1-new-2")))
        self.assertEqual((code, out["hard"]["blocking"], out["hard"]["waiting_for_repeat"]), (1, 1, 0))
        self.assertIn("fixtures to repeat: 0", self.quiet(run.cmd_confirm, self.st, ns(first=None, line="t")))

    def test_another_failure_during_the_repeats_is_disclosed(self):
        root = self.play(slips=("H-R1-new-2",))
        self.gate(root)
        self.quiet(run.cmd_confirm, self.st, ns(first=None, line="t"))
        for n, jid in enumerate(self.open_jobs()):
            self.answer(jid, ("```\n%s\n```" if n else "```\n%s\n```text\nx\n```\n```") % GOOD)  # one broken fence
        self.collect()
        self.st.save()
        code, out = self.gate(root)
        self.assertEqual((code, out["hard"]["did_not_repeat"], out["hard"]["first_seen_in_repeats"]), (0, 1, 1))
        self.assertIn("1 other serious slip(s) showed up during those extra tries.", out["sentences"])

    def test_unclean_runs_are_counted_from_the_root_each_version_is_judged_in(self):
        first = self.play("first", right={"new": 2})
        self.gate(first)
        self.skills["HEAD"] = "fixed"
        again = self.play("fixed", variants=["new"])
        for root, variant in ((first, "new"), (again, "new"), (first, "old")):
            st = run.State(root)
            next(x for x in st.d["runs"].values() if x["variant"] == variant and not x["violations"])["violations"].append("did not finish cleanly: x")
            st.save()
        self.assertEqual(self.gate(again, "--first", first)[1]["runs_not_finished_cleanly"], {"new": 1, "old": 1, "baseline": 0})

    def test_a_failure_v1_shares_blocks_only_when_v2_is_clearly_worse(self):
        slips = lambda v, n: tuple("H-R1-%s-%d" % (v, i) for i in range(1, n + 1))
        for old, new, code in ((1, 2, 0), (1, 3, 1), (2, 3, 0)):
            with self.subTest(old=old, new=new):
                self.fresh_log()
                self.assertEqual(self.gate(self.play("r%d%d" % (old, new), slips=slips("old", old) + slips("new", new)))[0], code)

    def test_blind_review_can_remove_a_wrong_check_for_every_version(self):
        root = self.play(slips=("H-R1-new-2",))
        run.write(run.OVERRIDES, json.dumps({"removed": [{"fixture": "H-R1", "check": "slot", "reason": "x"}], "picks_confirmed": []}))
        code, out = self.gate(root)
        self.assertEqual((code, out["verdict"], out["verdict_before_review"]), (0, "pass", "repeat needed"))

    def test_unsure_prompt_picks_need_a_review(self):
        two = "Write a polite, short reply to {{X}}.\n```\nor\n```\nWrite a polite, short answer to {{X}}!"
        root = self.play(prompts={"old": two})
        self.assertEqual(self.gate(root)[0], 2)
        picks = [{"root": self.st.d["nonce"], "run": k, "reply_sha256": run.sha(r["replies"][0])} for k, r in self.st.d["runs"].items() if r["ambiguous"]]
        self.assertEqual(len(picks), 24)
        for change, code in (({}, 0), ({"root": "other"}, 2), ({"reply_sha256": "other"}, 2)):
            run.write(run.OVERRIDES, json.dumps({"removed": [], "picks_confirmed": [dict(picks[0], **change)] + picks[1:]}))
            self.assertEqual(self.gate(root)[0], code)

    def test_each_claim_uses_its_own_rival(self):
        _, out = self.gate(self.play(prompts={"baseline": "Write a reply to {{X}}."}))
        self.assertEqual((out["better_than_v1"]["wins"], out["beats_plain_request"]), (0, {"holds": True, "wins": 6, "ties": 2, "losses": 0}))
        self.assertTrue(any(x.startswith("Version 2 beat simply asking") for x in out["sentences"]))

    def test_a_task_lead_of_exactly_4_is_a_tie(self):
        a = lambda n: {"rows": {f: [] for f in gate.FIXTURES}, "down": {t: n for t in gate.TASKS}}
        self.assertEqual([gate.claim(a(20 + d), a(20), gate.TASKS)["wins"] for d in (3, 4, 5)], [0, 0, 2])

    def test_unusable_tasks(self):
        self.sanity(original=15)
        code, out = self.gate(self.play(right={"new": 0}))
        self.assertEqual((code, out["verdict"], out["tasks"]["left_out"]), (2, "none", list(gate.TASKS)))
        self.fresh_log()
        self.assertEqual(self.gate(self.play("r2", prompts={"new": "Write a reply to {{X}}."}))[0], 1)  # other rules still fail it

    def test_an_unusable_task_counts_in_no_claim(self):
        for t, bad in (("S-a", {"original": 24, "degraded": 7}), ("S-b", {"original": 20, "degraded": 0})):
            with self.subTest(fails=t):
                self.fresh_log()
                good = dict(run.sanity_verdict(22, 0), original=22, degraded=0)
                run.write(run.SANITY, json.dumps({"sealed_commit": "abc", "root": "s", "tasks": {"H-T1": dict(run.sanity_verdict(**bad), **bad), "H-T2": good}}))
                code, out = self.gate(self.play("r" + t, right={"new": 8, "old": 5}))
                self.assertEqual((code, out["tasks"]["of"], out["tasks"]["left_out"]), (0, 24, ["H-T1"]))
                self.assertEqual({k: out["better_than_v1"][k] for k in ("wins", "ties", "losses")}, {"wins": 1, "ties": 6, "losses": 0})

    def test_a_run_with_missing_checks_gives_no_verdict(self):
        st, grades = gate.load(self.play())
        expected = gate.expected_checks(st)
        self.assertIsNotNone(gate.arm(st.d["runs"], grades, "new", expected))
        for drop in ([], [x for x in grades["assertions"] if x["assertion"] != "tone"], grades["assertions"] * 2):
            self.assertIsNone(gate.arm(st.d["runs"], dict(grades, assertions=drop), "new", expected))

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
        for change in (lambda d: d["skills"].update(old="tampered"), lambda d: d["runs"].clear(), lambda d: d["code"].update({"harness.py": "x"}),
                       lambda d: d.update(nonce="another"), lambda d: d["skills"].update(new="swapped")):
            self.assertIsInstance(damage(change), str)
        run.write(os.path.join(root, "state.json"), good)
        for wrong in ({"commit": "other"}, {"S-b": False}):
            self.sanity(22, **wrong)
            self.assertIsInstance(self.gate(root)[0], str)
        self.sanity(22)
        run.write(os.path.join(self.set, "H-R1", "input.md"), "edited")
        self.assertIsInstance(self.gate(root)[0], str)

    def test_the_held_out_set_can_not_be_run_twice(self):
        first = self.play("first", right={"new": 2})
        with self.assertRaises(SystemExit):
            self.play("again")                                   # same versions, fresh folder
        self.skills["HEAD"] = "fixed"
        with self.assertRaises(SystemExit):
            self.play("early", variants=["new"])                 # the gate hasn't failed the first v2 yet
        self.assertEqual(self.gate(first)[0], 1)
        with self.assertRaises(SystemExit):
            self.play("more", variants=["old", "new"])           # v1 isn't re-rolled
        fixed = self.play("fixed", variants=["new"], right={"old": 0})
        self.assertIsInstance(self.gate(fixed)[0], str)          # without --first it isn't a full eval
        code, out = self.gate(fixed, "--first", first)
        self.assertEqual((code, out["tasks"]["v1"]), (0, 42))
        self.assertNotIn("better_than_v1", out)
        self.skills["HEAD"] = "fixed again"
        with self.assertRaises(SystemExit):
            self.play("third", variants=["new"])

    def test_the_rerun_uses_v1_from_the_first_root(self):
        first = self.play("first", right={"new": 2})
        self.gate(first)
        self.skills["HEAD"] = "fixed"
        again = self.play("fixed", variants=["new"])
        st = run.State(again)                                     # smuggle v1 runs into the new root
        for k, x in list(run.State(first).d["runs"].items()):
            if x["variant"] == "old":
                st.d["runs"][k] = dict(x, prompt=None, replies=[], deliver_turn=None)
        st.save()
        self.assertEqual(self.gate(again, "--first", first)[1]["tasks"]["v1"], 42)

    def test_sealed_prep_needs_the_real_set_all_of_it_and_checked_leaves(self):
        for kw in ({"runs": 1}, {"ids": ["H-R1"]}):
            with self.assertRaises(SystemExit):
                self.st = run.State(os.path.join(self.tmp.name, "x"))
                self.prep(**dict({"ids": ["all"], "variants": ["old"], "runs": 3, "fixtures": self.set}, **kw))
        os.remove(records.LOG)
        with self.assertRaises(SystemExit):
            self.play("y")
        self.fresh_log()
        with unittest.mock.patch.object(seal, "local_copy", lambda: "held"), self.assertRaises(SystemExit):
            self.play("z")
        run.write(os.path.join(self.set, "H-R1", "input.md"), "edited")
        with self.assertRaises(SystemExit):
            self.play("w")


class Sanity(WholeEval):
    """The path the counted session takes first, end to end."""

    def sanity_run(self, original, degraded):
        os.remove(records.LOG)
        os.remove(run.SANITY)
        self.seal_as_is(self.set)
        for agent in ("enh-leaf-task",):
            records.append("leafcheck", agent=agent, sha256=records.agent_file(agent)[0])
        self.st = run.State(os.path.join(self.tmp.name, "s%d%d" % (original, degraded)))
        self.prep(["all"], ["original"], runs=3, fixtures=self.set)
        self.prep(["all"], ["degraded"], runs=1, fixtures=self.set)
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=0, line="t"))
        for jid in self.open_jobs():
            job = self.st.d["jobs"][jid]
            x = self.st.d["runs"][job["run"]]
            k = (x["run"] - 1) * 8 + job["input"]
            self.answer(jid, json.dumps({"label": "yes" if k < (original if x["variant"] == "original" else degraded) else "no"}))
        self.collect()
        return self.quiet(run.cmd_sanity, self.st, None)

    def setUp(self):
        super().setUp()
        for t in gate.TASKS:
            run.write(os.path.join(self.set, t, "refs", "degraded.md"), "Reply to {{X}}.")

    def test_verdicts_at_the_edges(self):
        for original, degraded, a, b in ((24, 6, True, True), (24, 7, False, True), (21, 5, True, True), (20, 0, True, False)):
            with self.subTest(original=original, degraded=degraded):
                text = self.sanity_run(original, degraded)
                self.assertIn("{'S-a': %s, 'S-b': %s}" % (a, b), text)
                self.assertNotIn(str(original), text)
                self.assertEqual(gate.sanity_counts(), ({t: original for t in gate.TASKS}, list(gate.TASKS) if a and b else []))

    def test_no_second_sanity_run(self):
        self.sanity_run(24, 0)
        with self.assertRaises(SystemExit):
            self.quiet(run.cmd_sanity, self.st, None)

    def test_needs_every_answer(self):
        self.sanity_run(24, 0)
        os.remove(run.SANITY)
        next(j for j in self.st.d["jobs"].values()).update(status="open")
        with self.assertRaises(SystemExit):
            self.quiet(run.cmd_sanity, self.st, None)


# WholeEval's own tests run once, in WholeEval.
for name in [n for n in vars(WholeEval) if n.startswith("test_")]:
    setattr(Sanity, name, None)


class PreregMatchesCode(unittest.TestCase):
    """The document people approve must state the rules the code applies."""

    def test_margins_and_rates(self):
        doc = run.read(os.path.join(ROOT, "evals", "PREREG.md"))
        soft = json.loads(run.read(os.path.join(ROOT, "evals", "heldout", "SOFT_MARGIN.json")))
        sizes, sm = soft["soft_checks_per_fixture"] * 3, soft["m"]
        self.assertEqual(sm, stats.soft_margin(sizes, stats.SOFT_RATE))
        pc = lambda x: "%.1f%%" % (100 * x)
        iccs = (0, 0.1, 0.3, 0.5)
        row = lambda f, sep=" | ": sep.join(pc(f(i)) for i in iccs)
        g, gate_rate = stats.gb_fail_probability, lambda **k: pc(stats.gate_false_fail(sizes=sizes, soft_m=sm, **k))
        hard = lambda q: "%s | %s | %s" % (pc(stats.detect(q, 3)), pc(stats.hard_block(q)), pc(1 - (1 - stats.hard_block(q)) ** 8))
        wanted = [
            "at least %d fewer of 48 answers right than v1" % stats.GB_MARGIN[48], "24 answers, margin %d. With none" % stats.GB_MARGIN[24],
            "`m` = **%d**" % sm, "has %d of them" % sum(sizes), "at least %d of 24 right" % run.LOW, "by %d points or more" % (100 * run.GAP),
            "**%s**" % gate_rate(), "(0.3) | %s" % gate_rate(icc_task=0.3), "2% of rewrites | " + gate_rate(q_hard=0.02), "rate 90% | " + gate_rate(p_task=0.9),
            "98% | " + row(lambda i: g(0.98, 0.98, i)), "Both at 95% | " + row(lambda i: g(0.95, 0.95, i)), "Both at 90% | " + row(lambda i: g(0.9, 0.9, i)),
            "One task, margin 4: false alarm at 95% | " + row(lambda i: g(0.95, 0.95, i, fixtures=1)),
            "One task: catches a 20-point drop | " + row(lambda i: g(0.75, 0.95, i, fixtures=1)),
            row(lambda i: g(0.75, 0.95, i, tries=2), " / "), "| False alarm | " + row(lambda i: stats.soft_fail_probability(sizes, 0.9, 0.9, sm, i)),
            "slips in 1% of rewrites. With the repeat it is " + pc(stats.hard_false_block(0.01)),
            "fails %s of the time" % pc(stats.trigger_false_fail(0.9, 0.1, 0)), "or %s if answers" % pc(stats.trigger_false_fail(0.9, 0.1, 0.3))]
        wanted += ["**Catches a %d-point drop** (from 95%%) | " % d + row(lambda i: g(0.95 - d / 100, 0.95, i)) for d in (10, 15, 20)]
        wanted += ["| Catches a %d-point drop | " % d + row(lambda i: stats.soft_fail_probability(sizes, 0.9 - d / 100, 0.9, sm, i)) for d in (10, 15, 20)]
        wanted += ["| %d%% | %s |" % (q, hard(q / 100)) for q in (10, 20, 30, 50, 80)]
        wanted += ["| %d | %d%% | " % (o, round(100 * p)) + " | ".join(pc(stats.trails_probability(o, p, i)) for i in (0, 0.1, 0.3))
                   for o in (48, 47, 46) for p in (0.97, 0.95, 0.92)]
        wanted.append(" / ".join(pc(stats.clean_pass(o, sizes=sizes, soft_m=sm)) for o in (48, 47, 46)) + " of the time")
        for text in wanted:
            self.assertIn(text, doc)

    def test_the_sentences_in_the_document_are_the_gates(self):
        doc = run.read(os.path.join(ROOT, "evals", "PREREG.md"))
        out = {"verdict": "pass", "tasks": {"v1": 1, "v2": 2, "original": 3, "of": 48, "trails_original": {"v1": False, "v2": False}},
               "hard": {"did_not_repeat": 0, "first_seen_in_repeats": 0}}
        for text in (gate.sentences(out)[0], gate.sentences(out)[-1]):
            self.assertIn(text, doc)
        for v1, text in ((False, "Version 2's rewrites answered worse"), (True, "Both versions' rewrites answered worse")):
            out["tasks"]["trails_original"] = {"v1": v1, "v2": True}
            self.assertIn(text, doc)
            self.assertTrue(any(x.startswith(text) for x in gate.sentences(out)))
        self.assertEqual(gate.sentences(dict(out, verdict="fail")), [])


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

    def test_a_clone_that_already_fetched_the_set_is_refused_then_cleaned(self):
        with tempfile.TemporaryDirectory() as d:
            sh = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True).stdout
            remote, first, clone, draft, out = (os.path.join(d, n) for n in ("remote", "first", "clone", "draft", "out"))
            sh("git", "init", "-q", "--bare", "-b", "main", remote)
            sh("git", "init", "-q", "-b", "main", first)
            who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
            sh("git", "-C", first, *who, "commit", "-q", "--allow-empty", "-m", "start")
            sh("git", "-C", first, "push", "-q", remote, "main")
            for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
                sh("git", "-C", first, "config", k, v)
            sh("git", "-C", first, "remote", "add", "origin", remote)
            make_set(draft)
            a = lambda **kw: ns(**dict(dict(dir=draft, parent=None, verbose=False), **kw))
            quiet = contextlib.redirect_stdout(io.StringIO())
            with unittest.mock.patch.multiple(seal, REPO=first, OUT=out, cmd_check=lambda a: True), quiet as text:
                seal.cmd_seal(a())
                self.assertIsNone(seal.local_copy())  # sealing leaves nothing behind
            self.assertNotIn("politely", text.getvalue())
            sh("git", "clone", "-q", remote, clone)
            for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
                sh("git", "-C", clone, "config", k, v)
            sh("git", "-C", clone, "fetch", "-q", "origin")
            self.assertIn("politely", sh("git", "-C", clone, "log", "--all", "-p"))  # the leak itself
            with unittest.mock.patch.multiple(seal, REPO=clone, OUT=out, REGISTRY=os.path.join(d, "registry")), contextlib.redirect_stdout(io.StringIO()) as text:
                with self.assertRaises(SystemExit):
                    seal.cmd_fetch(a(dir=os.path.join(d, "copy0")))
                sh("git", "-C", clone, "update-ref", "-d", "refs/remotes/origin/heldout-sealed")
                self.assertIsNotNone(seal.local_copy())  # deleting the branch alone isn't enough
                seal.cmd_clean(None)
                self.assertIsNone(seal.local_copy())
                sh("git", "-C", clone, "fetch", "-q", "origin")
                self.assertIsNone(seal.local_copy())
                self.assertNotIn("politely", sh("git", "-C", clone, "log", "--all", "-p"))
                seal.cmd_fetch(a(dir=os.path.join(d, "copy")))
                self.assertIsNone(seal.local_copy())
                self.assertIn("manifest matches", text.getvalue())
                self.assertEqual(seal.unpacked(), [os.path.realpath(os.path.join(d, "copy"))])
                self.assertNotIn("politely", text.getvalue())
                manifest = os.path.join(out, "MANIFEST.sha256")
                run.write(manifest, run.read(manifest).replace("a", "b"))
                with self.assertRaises(SystemExit):
                    seal.cmd_fetch(a(dir=os.path.join(d, "copy2")))


class DocumentedCommands(Bench):
    """G2: every counted command in 00-HANDOFF fits the plan when it is reached."""

    def test_each_command_parses_and_passes_the_budget(self):
        plan = json.loads(run.read(os.path.join(ROOT, "evals", "budget.json")))
        run.write(records.BUDGET, json.dumps(dict(plan, ceiling=8_800_000)))
        text = run.read(os.path.join(ROOT, "audit", "00-HANDOFF.md"))
        commands = [shlex.split(l) for l in re.findall(r"^\s+run\.py (.+)$", text, re.M)]
        checked = []
        for argv in commands:
            a = run.parser().parse_args(argv)
            held = getattr(a, "fixtures", "S/") != run.DEV
            if a.cmd == "prep":
                ids = [(f, f in gate.TASKS) for f in gate.FIXTURES] if held else [(f, f[0] == "T") for f in os.listdir(run.DEV)]
                cost = run.prep_cost([(f, v) for f, task in ids for v in a.variants if v not in run.NO_REWRITE or task], a.runs)
                last = (held, a.variants, a.runs)
            elif a.cmd == "downstream":
                answers = 4 if a.line == "sanity" else last[2] * len(last[1])  # sanity: 3 original + 1 degraded
                cost = answers * len(gate.TASKS) * gate.INPUTS * records.task_cost()
            else:
                continue
            records.check_budget(a.line, cost, dev=not held)
            checked.append((a.cmd, a.line, cost))
        self.assertEqual([c[:2] for c in checked], [("prep", "sanity"), ("prep", "sanity"), ("downstream", "sanity"), ("prep", "v1 on dev"),
                                                    ("prep", "held-out rewrites"), ("downstream", "held-out answers")])
        self.assertTrue(all(c > 0 for cmd, line, c in checked if line != "sanity" or cmd == "downstream"))
        records.check_budget("trigger", trigger.RUNS * records.task_cost() * 3)  # v1, v2 and one retest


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
