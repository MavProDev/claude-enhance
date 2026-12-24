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
    def test_two_stage_edges(self):
        for rule, passes, fails, final in ((stats.TASK_RULES[48], 1, 8, 4.0), (stats.TASK_RULES[24], 1, 5, 3.0), (stats.SOFT_RULE, 5, 12, 8.5)):
            one = lambda behind: stats.stage_one(60, 60 - behind, rule)
            self.assertEqual([one(passes), one(passes + 1), one(fails - 1), one(fails)], ["pass", "more", "more", "fail"])
            # v1 had 60; version 2's two stages together must stay above 120 - 2 x final
            both = int(120 - 2 * final)
            self.assertEqual([stats.stage_two(60, n, rule) for n in (both, both + 1)], ["fail", "pass"])

    def test_trailing_the_original(self):
        self.assertEqual([stats.trails(45, n, 48) for n in (40, 41)], [True, False])
        self.assertEqual([stats.trails(45, 40, 48, x) for x in (40, 41)], [True, False])
        self.assertEqual([stats.trails(22, n, 24) for n in (18, 19)], [True, False])

    def test_claim_needs_more_than_a_majority(self):
        self.assertEqual([c for c in ((5, 0), (4, 0), (7, 1), (6, 1), (6, 2), (0, 0)) if stats.claim_holds(*c)], [(5, 0), (7, 1)])

    def test_two_stage_rates_match_a_brute_force_sum(self):
        """Every outcome of v1, v2 and v2's second stage, judged by the functions the gate uses."""
        rule = stats.TASK_RULES[24]
        old, new = stats.total([8] * 3, 0.9, 0.1), stats.total([8] * 3, 0.8, 0.1)
        fail = more = 0.0
        for o, a in enumerate(old):
            for n, b in enumerate(new):
                first = stats.stage_one(o, n, rule)
                if first == "more":
                    more += a * b
                    fail += sum(a * b * c for x, c in enumerate(new) if stats.stage_two(o, n + x, rule) == "fail")
                elif first == "fail":
                    fail += a * b
        got = stats.tasks(0.8, 0.9, 0.1, 1)
        self.assertAlmostEqual(got[0], fail, places=12)
        self.assertAlmostEqual(got[1], more, places=12)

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
            blocking, pending, _, _ = gate.hard_rule(arms[0], arms[1], {"H-R1": {"rows": [row("new", ok) for ok in again], "down": None}})
            self.assertEqual(pending, 0)
            total += weight * (blocking > 0)
        self.assertAlmostEqual(stats.hard_block(q_new, q_old), total, places=12)

    def test_clean_pass_matches_a_brute_force_sum(self):
        d, rule = stats.total([8] * 6, 0.95, 0.1), stats.TASK_RULES[48]
        ok = 0.0
        for o, a in enumerate(d):
            for n, b in enumerate(d):
                first = stats.stage_one(o, n, rule)
                if first == "more":
                    ok += a * b * sum(c for x, c in enumerate(d) if stats.stage_two(o, n + x, rule) == "pass" and not stats.trails(47, n, 48, x))
                elif first == "pass":
                    ok += a * b * (not stats.trails(47, n, 48))
        self.assertAlmostEqual(stats.clean_pass(47, sizes=[1], p_soft=1, q_hard=0), ok, places=12)
        self.assertAlmostEqual(stats.trails_probability(47, 0.95, 0.1), sum(d[:43]), places=12)

    def test_whole_gate_target(self):
        sizes = json.loads(run.read(os.path.join(ROOT, "evals", "heldout", "SOFT_CHECKS.json")))["per_fixture"] * 3
        self.assertEqual(sum(sizes), stats.SOFT_CHECKS)
        self.assertLessEqual(stats.gate_false_fail(sizes=sizes), 0.10)

    def test_distributions_sum_to_one_and_keep_their_mean(self):
        for icc in (0, 0.1, 0.3):
            d = stats.total([8] * 6, 0.7, icc)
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
                                    (stats, "SOFT_CHECKS", 48), (gate, "RESULT", os.path.join(self.out, "gate.json"))):
            p = unittest.mock.patch.object(module, name, value)
            p.start()
            self.addCleanup(p.stop)
        records.append("prep", sealed_commit="abc", root="s", variants=["original"], v2=None)
        self.sanity(original=22)

    def sanity(self, original, commit="abc", **wrong):
        """original: passes of 24 per task."""
        tasks = {t: dict(run.sanity_verdict(original, 0), original=original, degraded=0, **wrong) for t in gate.TASKS}
        run.write(run.SANITY, json.dumps({"sealed_commit": commit, "root": "s", "tasks": tasks}))

    def play(self, root="r", variants=("old", "new"), prompts=None, right=None, slips=(), **leaf):
        """prompts: version -> delivered prompt. right: version -> correct answers per 8 inputs (7 by default).
        slips: run ids whose prompt loses its slot."""
        prompts, right = prompts or {}, right or {}
        self.st = run.State(os.path.join(self.tmp.name, root))
        self.prep(["all"], list(variants), runs=3, fixtures=self.set)
        for jid in self.open_jobs():
            rid = self.st.d["jobs"][jid]["run"]
            v = self.st.d["runs"][rid]["variant"]
            text = prompts.get(v, GOOD)
            self.answer(jid, ("Rubric estimate by the model.\n\n" if v == "new" else "") + "```\n%s\n```" % (text.replace("{{X}}", "me") if rid in slips else text), **leaf)
        self.collect()
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=0, line="t"))
        for jid in self.open_jobs():
            job = self.st.d["jobs"][jid]
            ok = job["input"] < right.get(self.st.d["runs"][job["run"]]["variant"], 7)
            self.answer(jid, json.dumps({"label": "yes" if ok else "no"}), **leaf)
        self.collect()
        self.st.save()
        return self.st.root

    def second(self, slips=(), right=7, prompt=GOOD, broken=()):
        """Run stage 2 on the current root. right: correct answers per 8 inputs. Returns what it printed."""
        text = self.quiet(run.cmd_stage2, self.st, ns(first=None, line="t"))
        for jid in self.open_jobs():
            rid = self.st.d["jobs"][jid]["run"]
            body = prompt.replace("{{X}}", "me") if rid in slips else prompt
            self.answer(jid, ("```\n%s\n```text\nx\n```\n```" if rid in broken else "```\n%s\n```") % body)
        self.collect()
        self.quiet(run.cmd_downstream, self.st, ns(ids=["all"], inputs=0, line="t"))
        for jid in self.open_jobs():
            self.answer(jid, json.dumps({"label": "yes" if self.st.d["jobs"][jid]["input"] < right else "no"}))
        self.collect()
        self.st.save()
        return text

    def plain(self, prompt):
        """The plain request, after a pass, in the same root."""
        self.prep(["all"], ["baseline"], runs=3, fixtures=self.set)
        fixtures = {self.st.d["runs"][self.st.d["jobs"][j]["run"]]["fixture"] for j in self.open_jobs()}
        for jid in self.open_jobs():
            self.answer(jid, "```\n%s\n```" % prompt)
        self.collect()
        self.st.save()
        return fixtures

    def gate(self, *args):
        """(exit status, printed result) of the real command."""
        with unittest.mock.patch.object(sys, "argv", ["gate.py", "--root"] + list(args)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stop:
                gate.main()
        return stop.exception.code, json.loads(out.getvalue()) if out.getvalue() else {}

    def test_no_change_passes_and_claims_nothing(self):
        code, out = self.gate(self.play())
        self.assertEqual(seal.unpacked(), [os.path.realpath(self.st.root)])
        self.assertEqual((code, out["verdict"]), (0, "pass"))
        self.assertEqual(out["better_than_v1"], {"holds": False, "wins": 0, "ties": 8, "losses": 0})  # v2-only wording is no win
        self.assertNotIn("H-R", json.dumps(out))
        self.assertEqual(json.loads(run.read(gate.RESULT))["verdict"], "pass")
        last = records.entries()[-1]
        self.assertEqual((last["event"], last["verdict"], last["v2"]), ("gate", "pass", out["v2_sha256"]))

    def test_task_rule_compares_with_version_1_and_settles_clear_cases_at_once(self):
        # v1 gets 7 of 8 everywhere: 42 of 48. Behind by 0, 6 and 12.
        for new, code, verdict in ((7, 0, "pass"), (6, 2, "stage 2 needed"), (5, 1, "fail")):
            with self.subTest(new=new):
                self.fresh_log()
                got, out = self.gate(self.play("r%d" % new, right={"new": new}))
                self.assertEqual((got, out["verdict"]), (code, verdict))

    def test_stage_2_settles_a_close_task_result(self):
        # Stage 1: 36 against 42. Stage 2 adds 48 (84 in all) or 36 (72): 84 - 84 = 0 passes, 84 - 72 = 12 fails.
        for right, code in ((8, 0), (6, 1)):
            with self.subTest(right=right):
                self.fresh_log()
                root = self.play("r%d" % right, right={"new": 6})
                self.assertEqual(self.gate(root)[0], 2)
                self.assertIn("fixtures for stage 2: 2, with answers: 2", self.second(right=right))
                got, out = self.gate(root)
                self.assertEqual((got, out["tasks"]["decided_in_stage"], out["tasks"]["v2_stage_2"], out["soft"]["decided_in_stage"]), (code, 2, right * 6, 1))
                self.assertEqual(any(x.startswith("That was close") for x in out["sentences"]), code == 0)
                self.assertEqual([e["fixtures"] for e in records.entries() if e["event"] == "stage 2"], [2])

    def test_stage_2_for_soft_checks_repeats_every_fixture_without_answers(self):
        # 3 rewrites lose both soft checks: 42 of 48 against 48, behind by 6.
        for prompt, code in ((GOOD, 0), ("Write a reply to {{X}}.", 1)):
            with self.subTest(prompt=prompt):
                self.fresh_log()
                root = self.play("r%d" % code)
                for n in (1, 2, 3):
                    self.weaken("H-R%d-new-1" % n)
                self.assertEqual(self.gate(root)[1]["why"], "undecided: soft")
                self.assertIn("fixtures for stage 2: 8, with answers: 0", self.second(prompt=prompt))
                got, out = self.gate(root)
                self.assertEqual((got, out["soft"]["decided_in_stage"], out["tasks"]["decided_in_stage"], out["tasks"]["v2_stage_2"]), (code, 2, 1, None))

    def weaken(self, rid):
        """Replace one stored reply by a rewrite that lost both soft requirements."""
        x = self.st.d["runs"][rid]
        x["replies"], x["prompt"] = ["```\nWrite a reply to {{X}}.\n```"], "Write a reply to {{X}}."
        self.st.save()

    def test_a_rule_settled_in_stage_1_stays_settled(self):
        root = self.play(right={"new": 6})
        self.second(right=8, prompt="Write a reply to {{X}}.")  # stage 2 rewrites now lose soft checks
        code, out = self.gate(root)
        self.assertEqual((code, out["soft"]["result"], out["soft"]["decided_in_stage"]), (0, "pass", 1))

    def test_stage_2_is_refused_when_nothing_is_in_doubt_or_a_rule_failed(self):
        for right, root in ((7, "clear"), (5, "failed")):
            self.fresh_log()
            self.play(root, right={"new": right})
            self.assertIn("fixtures for stage 2: 0", self.second())
            self.assertFalse(any(x["extra"] for x in self.st.d["runs"].values()))

    def test_a_failed_rule_stops_stage_2_even_if_another_is_in_doubt(self):
        self.play(right={"new": 5}, slips=("H-R1-new-2",))  # tasks fail; one hard check failed once
        self.assertIn("fixtures for stage 2: 0", self.second())

    def test_stage_2_counts_can_not_reopen_a_settled_rule(self):
        rule = stats.TASK_RULES[48]
        self.assertEqual([gate.two_stage(42, n, rule, more) for n, more in ((42, 0), (30, 48), (38, None), (38, 48), (38, 30))],
                         [("pass", 1), ("fail", 1), ("more", None), ("pass", 2), ("fail", 2)])

    def test_stage_2_runs_once_and_soon(self):
        self.play(right={"new": 6})
        with unittest.mock.patch.object(run, "STAGE_2_WITHIN", -10), self.assertRaises(SystemExit):
            self.second()
        self.second(right=6)
        with self.assertRaises(SystemExit):
            self.quiet(run.cmd_stage2, self.st, ns(first=None, line="t"))

    def test_unfinished_stage_2_gives_no_verdict(self):
        root = self.play(right={"new": 6})
        self.second(right=8)
        good = run.read(os.path.join(root, "state.json"))
        for change in (lambda d: next(x for x in d["runs"].values() if x["extra"]).update(status="invalid"),
                       lambda d: d["runs"].pop(next(k for k, x in d["runs"].items() if x["extra"])),
                       lambda d: next(j for j in d["jobs"].values() if "input" in j and d["runs"][j["run"]]["extra"]).update(status="open")):
            d = json.loads(good)
            change(d)
            run.write(os.path.join(root, "state.json"), json.dumps(d))
            self.assertEqual(self.gate(root)[0], 2)

    def test_the_soft_rule_refuses_another_number_of_checks(self):
        root = self.play()
        with unittest.mock.patch.object(stats, "SOFT_CHECKS", 99):
            self.assertIsInstance(self.gate(root)[0], str)

    def test_first_run_needs_both_versions_together(self):
        for variants in (["old"], ["new"], ["old", "new", "baseline"]):
            with self.assertRaises(SystemExit):
                self.play("x", variants=variants)

    def test_plain_request_only_after_a_pass_and_never_a_claim(self):
        root = self.play()
        with self.assertRaises(SystemExit):
            self.plain(GOOD)
        before = self.gate(root)
        self.assertNotIn("plain_request", before[1])
        self.assertEqual(self.plain("Write a reply to {{X}}."), set(gate.REWRITES))  # no tasks, so no answers
        code, out = self.gate(root)
        self.assertEqual((code, out["plain_request"]), (0, {"wins": 6, "ties": 0, "losses": 0}))  # no "holds", even at 6-0
        self.assertTrue(any("background, not proof" in x for x in out["sentences"]))
        self.assertEqual({k: out[k] for k in ("hard", "soft", "tasks")}, {k: before[1][k] for k in ("hard", "soft", "tasks")})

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
                self.assertEqual((first[0], first[1]["why"]), (2, "undecided: hard"))
                self.assertIn("fixtures for stage 2: 1, with answers: 0", self.second(slips=again))
                got, out = self.gate(root)
                self.assertEqual((got, out["hard"][key], out["hard"]["first_seen_in_stage_2"]), (code, 1, 0))

    def test_failing_twice_blocks_at_once(self):
        code, out = self.gate(self.play(slips=("H-R1-new-1", "H-R1-new-2")))
        self.assertEqual((code, out["hard"]["blocking"], out["hard"]["waiting_for_stage_2"]), (1, 1, 0))
        self.assertIn("fixtures for stage 2: 0", self.second())

    def test_another_failure_during_the_repeats_is_disclosed(self):
        root = self.play(slips=("H-R1-new-2",))
        self.second(broken=("H-R1-new-4",))
        code, out = self.gate(root)
        self.assertEqual((code, out["hard"]["did_not_repeat"], out["hard"]["first_seen_in_stage_2"]), (0, 1, 1))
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
        self.assertEqual(self.gate(again, "--first", first)[1]["runs_not_finished_cleanly"], {"new": 1, "old": 1})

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
        self.assertEqual((code, out["verdict"], out["verdict_before_review"]), (0, "pass", "stage 2 needed"))

    def test_unsure_prompt_picks_need_a_review(self):
        two = "Write a polite, short reply to {{X}}.\n```\nor\n```\nWrite a polite, short answer to {{X}}!"
        root = self.play(prompts={"old": two})
        self.assertEqual(self.gate(root)[0], 2)
        picks = [{"root": self.st.d["nonce"], "run": k, "reply_sha256": run.sha(r["replies"][0])} for k, r in self.st.d["runs"].items() if r["ambiguous"]]
        self.assertEqual(len(picks), 24)
        for change, code in (({}, 0), ({"root": "other"}, 2), ({"reply_sha256": "other"}, 2)):
            run.write(run.OVERRIDES, json.dumps({"removed": [], "picks_confirmed": [dict(picks[0], **change)] + picks[1:]}))
            self.assertEqual(self.gate(root)[0], code)

    def test_a_task_lead_of_exactly_4_is_a_tie(self):
        a = lambda n: {"rows": {f: [] for f in gate.FIXTURES}, "down": {t: n for t in gate.TASKS}}
        self.assertEqual([gate.versus(a(20 + d), a(20), gate.TASKS)[0] for d in (3, 4, 5)], [0, 0, 2])

    def test_one_usable_task_has_its_own_rule(self):
        good = dict(run.sanity_verdict(22, 0), original=22, degraded=0)
        bad = dict(run.sanity_verdict(20, 0), original=20, degraded=0)
        run.write(run.SANITY, json.dumps({"sealed_commit": "abc", "root": "s", "tasks": {"H-T1": bad, "H-T2": good}}))
        root = self.play(right={"new": 6})  # 18 against 21 of 24: behind by 3, between 1 and 5
        self.assertEqual(self.gate(root)[0], 2)
        self.assertIn("fixtures for stage 2: 1, with answers: 1", self.second(right=7))  # 42 - 39 = 3, below 6
        self.assertEqual(self.gate(root)[0], 0)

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
        st = gate.load(self.play())
        grades = run.compute_grades(st)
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
        self.assertEqual(damage(lambda d: d["runs"][first(d, "old")].update(status="invalid")), 2)
        self.assertEqual(damage(lambda d: next(j for j in d["jobs"].values() if "input" in j).update(status="open")), 2)
        for change in (lambda d: d["skills"].update(old="tampered"), lambda d: d["runs"].clear(), lambda d: d["code"].update({"harness.py": "x"}),
                       lambda d: d.update(nonce="another"), lambda d: d["skills"].update(new="swapped"), lambda d: d.update(identity=None)):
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
        st = run.State(fixed)
        st.d["identity"] = ["other", "high"]
        st.save()
        self.assertIsInstance(self.gate(fixed, "--first", first)[0], str)  # another model can't be compared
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
                self.prep(**dict({"ids": ["all"], "variants": ["old", "new"], "runs": 3, "fixtures": self.set}, **kw))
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

    def setUp(self):
        self.doc = run.read(os.path.join(ROOT, "evals", "PREREG.md"))

    def test_rules_and_rates(self):
        sizes = json.loads(run.read(os.path.join(ROOT, "evals", "heldout", "SOFT_CHECKS.json")))["per_fixture"] * 3
        pc = lambda x: "%.1f%%" % (100 * x)
        row = lambda f: " | ".join(pc(f(i)) for i in (0, 0.1, 0.3, 0.5))
        soft = lambda new, old, i: stats.two_stage(stats.SOFT_RULE, sizes, new, old, i)
        g = lambda **k: pc(stats.gate_false_fail(sizes=sizes, **k))
        rule = lambda name, x: "| %s | %d or less | %d or more | %g or more |" % (name, x.passes_at, x.fails_at, x.final_half / 2)
        wanted = [rule("Tasks, of 48 answers", stats.TASK_RULES[48]), rule("Tasks, if only one is usable, of 24", stats.TASK_RULES[24]),
                  rule("Soft, of 99 checks", stats.SOFT_RULE), "sealed set's %d checks" % stats.SOFT_CHECKS,
                  "at least %d of 24 right" % run.LOW, "by %d points or more" % (100 * run.GAP), "at least %d fewer of 48 right than the original" % stats.TRAILS[48],
                  "**%s**" % g(), "(0.3) | " + g(icc_task=0.3), "2% of rewrites | " + g(q_hard=0.02), "Task pass rate 90% | " + g(p_task=0.9), "Soft pass rate 80% | " + g(p_soft=0.8),
                  "slips in 1% of rewrites. With the repeat it is " + pc(stats.hard_false_block(0.01)),
                  "fails %s of the time" % pc(stats.trigger_false_fail(0.9, 0.1, 0)), "or %s if answers" % pc(stats.trigger_false_fail(0.9, 0.1, 0.3)),
                  "| False alarm, both at 98% | " + row(lambda i: stats.tasks(0.98, 0.98, i)[0]), "Both at 95% | " + row(lambda i: stats.tasks(0.95, 0.95, i)[0]),
                  "Both at 90% | " + row(lambda i: stats.tasks(0.9, 0.9, i)[0]), "nothing changed | " + row(lambda i: stats.tasks(0.95, 0.95, i)[1]),
                  "10-point drop | " + row(lambda i: stats.tasks(0.85, 0.95, i)[1]), "false alarm at 95% | " + row(lambda i: stats.tasks(0.95, 0.95, i, 1)[0]),
                  "One task: catches a 20-point drop | " + row(lambda i: stats.tasks(0.75, 0.95, i, 1)[0]),
                  "| False alarm | " + row(lambda i: soft(0.9, 0.9, i)[0]), "| False alarm, both at 80% | " + row(lambda i: soft(0.8, 0.8, i)[0]),
                  "nothing changed | " + row(lambda i: soft(0.9, 0.9, i)[1]), "10-point drop | " + row(lambda i: soft(0.8, 0.9, i)[1])]
        either = lambda d, n: pc(1 - (1 - stats.tasks(0.95 - d, 0.95, 0.1)[n]) * (1 - soft(0.9 - d, 0.9, 0.3)[n]))
        wanted += ["catches it %s of the time" % either(0.1, 0), "stage 2 %s of the time for a sound v2, and %s after" % (either(0, 1), either(0.1, 1))]
        wanted += ["**Catches a %d-point drop** (from 95%%) | " % d + row(lambda i: stats.tasks(0.95 - d / 100, 0.95, i)[0]) for d in (10, 15, 20)]
        wanted += ["| Catches a %d-point drop | " % d + row(lambda i: soft(0.9 - d / 100, 0.9, i)[0]) for d in (10, 15, 20)]
        wanted += ["| %d%% | %s | %s | %s |" % (100 * q, pc(stats.detect(q, 3)), pc(stats.hard_block(q)), pc(1 - (1 - stats.hard_block(q)) ** 8)) for q in (0.1, 0.2, 0.3, 0.5, 0.8)]
        wanted += ["| %d | %d%% | " % (o, round(100 * p)) + " | ".join(pc(stats.trails_probability(o, p, i)) for i in (0, 0.1, 0.3))
                   for o in (48, 47, 46) for p in (0.97, 0.95, 0.92)]
        wanted.append(" / ".join(pc(stats.clean_pass(o, sizes=sizes)) for o in (48, 47, 46)) + " of the time")
        for text in wanted:
            self.assertIn(text, self.doc)

    def test_the_sentences_in_the_document_are_the_gates(self):
        out = {"verdict": "pass", "hard": {"did_not_repeat": 0, "first_seen_in_stage_2": 0},
               "tasks": {"v1": 1, "v2": 2, "original": 3, "of": 48, "v2_stage_2": None, "trails_original": {"v1": False, "v2": False}}}
        for text in (gate.sentences(out)[0], gate.sentences(out)[-1]):
            self.assertIn(text, self.doc)
        for v1, text in ((False, "Version 2's rewrites answered worse"), (True, "Both versions' rewrites answered worse")):
            out["tasks"]["trails_original"] = {"v1": v1, "v2": True}
            self.assertIn(text, self.doc)
            self.assertTrue(any(x.startswith(text) for x in gate.sentences(out)))
        full = dict(out, tasks=dict(out["tasks"], v2_stage_2=4), hard={"did_not_repeat": 5, "first_seen_in_stage_2": 6}, plain_request={"wins": 1, "ties": 2, "losses": 3})
        letters = lambda x: re.sub(r"\b\d+\b", "#", re.sub(r"\b[NWTL]\b", "#", x))
        for holds in (True, False):
            full["better_than_v1"] = {"holds": holds, "wins": 1, "ties": 2, "losses": 3}
            for text in gate.sentences(full):
                if not text.startswith("Prompts rewritten"):  # the document describes that one as "the three task scores"
                    self.assertIn(letters(text), letters(self.doc))
        self.assertEqual(gate.sentences(dict(out, verdict="fail")), [])

    def test_the_plan_fits_the_ceiling(self):
        b = json.loads(run.read(os.path.join(ROOT, "evals", "budget.json")))
        self.assertEqual((b["ceiling"], b["rerun_reserve"]), (8_800_000, 2_700_000))
        self.assertLessEqual(sum(b["lines"].values()), b["ceiling"])
        both = 8 * 3 * b["rates"]["new"] * b["turns"]["new"] + 48 * b["rates"]["task"]  # stage 2 for every rule at once
        self.assertLessEqual(both, 1.01 * b["lines"]["stage 2"])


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
        run.write(records.BUDGET, json.dumps(plan))
        text = run.read(os.path.join(ROOT, "audit", "00-HANDOFF.md"))
        commands = [shlex.split(l) for l in re.findall(r"^\s+run\.py (.+)$", text, re.M)]
        commands += [shlex.split(l) for l in re.findall(r"`run\.py ((?:stage2|downstream) .+?)`", text)]
        checked = []
        for argv in commands:
            a = run.parser().parse_args(argv)
            held = getattr(a, "fixtures", "S/") != run.DEV
            if a.cmd == "prep":
                ids = [(f, "task" if f in gate.TASKS else "rewrite") for f in gate.FIXTURES] if held else \
                      [(f, "task" if f[0] == "T" else "rewrite") for f in (os.listdir(run.DEV) if a.ids == ["all"] else a.ids)]
                self.assertTrue(held or set(a.ids) - {"all"} <= set(os.listdir(run.DEV)))
                cost = run.prep_cost([(f, v) for f, kind in ids for v in a.variants if run.runs_on(v, kind, held)], a.runs)
            elif a.cmd == "downstream" and a.line != "stage 2":
                answers = {"sanity": 3 + 1, "held-out answers": 3 * 2}[a.line]  # rewrites or fixed prompts per task
                cost = answers * len(gate.TASKS) * gate.INPUTS * records.task_cost()
            else:
                checked.append((a.cmd, a.line) if hasattr(a, "line") else (a.cmd,))
                continue
            records.check_budget(a.line, cost, dev=not held)
            checked.append((a.cmd, a.line))
        self.assertEqual(sorted(set(checked)), sorted({
            ("prep", "sanity"), ("downstream", "sanity"), ("sanity",), ("prep", "v1 on dev"), ("grade",), ("prep", "release candidate on dev"),
            ("prep", "held-out rewrites"), ("downstream", "held-out answers"), ("stage2", "stage 2"), ("downstream", "stage 2"), ("prep", "plain request")}))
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
