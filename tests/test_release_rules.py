"""Tests for the release rules (evals/stats.py), the seal checker and the trigger scorer."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals"))
import gate  # noqa: E402
import run  # noqa: E402
import seal  # noqa: E402
import stats  # noqa: E402
import trigger  # noqa: E402


class Rules(unittest.TestCase):
    def test_downstream_margin_edges(self):
        self.assertTrue(stats.gb_fails(new=28, old=36, original=30, trials=48))
        self.assertFalse(stats.gb_fails(new=29, old=36, original=36, trials=48))
        self.assertTrue(stats.gb_fails(new=28, old=20, original=36, trials=48))  # losing to the original is enough

    def test_claim_needs_more_than_a_majority(self):
        self.assertEqual([c for c in ((5, 0), (4, 0), (7, 1), (6, 1), (6, 2), (0, 0)) if stats.claim_holds(*c)], [(5, 0), (7, 1)])

    def test_soft_margin_matches_the_worked_example(self):
        self.assertEqual(stats.soft_margin(72, 0.9), 6)

    def test_false_fail_matches_a_brute_force_sum(self):
        # Hand-checkable small case: 1 fixture x 3 runs x 8 inputs, no clustering.
        p, d = 0.7, stats.binom(24, 0.7)
        brute = sum(d[n] * d[o] * d[g] for n in range(25) for o in range(25) for g in range(25) if n <= o - 6 or n <= g - 6)
        self.assertAlmostEqual(stats.gb_fail_probability(p, p, p, 0, fixtures=1), brute, places=12)

    def test_distributions_sum_to_one_and_keep_their_mean(self):
        for icc in (0, 0.1, 0.3):
            d = stats.clustered(6, 8, 0.7, icc)
            self.assertAlmostEqual(sum(d), 1)
            self.assertAlmostEqual(sum(k * x for k, x in enumerate(d)), 48 * 0.7)


def finished_eval(new_down=20, old_down=20, new_neutral=True, old_neutral=True, base_neutral=True, new_soft=True):
    """A synthetic finished held-out eval: 8 fixtures, 3 runs, every arm."""
    runs, rows, down = {}, [], []
    passed = {"new": new_neutral, "old": old_neutral, "baseline": base_neutral}
    for f in ("H-T1", "H-T2") + tuple("H-R%d" % i for i in range(1, 7)):
        for v in ("old", "new", "baseline") + (("original",) if "T" in f else ()):
            for n in range(1, 4):
                rid = "%s-%s-%d" % (f, v, n)
                runs[rid] = {"fixture": f, "variant": v, "run": n, "status": "done"}
                if v != "original":
                    base = {"run": rid, "fixture": f, "variant": v}
                    rows.append(dict(base, tier="hard", tag="neutral", passed=True))
                    rows.append(dict(base, tier="soft", tag="neutral", passed=passed[v]))
                    rows.append(dict(base, tier="soft", tag="style", passed=new_soft or v != "new"))
                    rows.append(dict(base, tier="hard", tag="feature", passed=v == "new"))
                if "T" in f:
                    k = {"new": new_down, "old": old_down}.get(v, 20)  # passes out of 24
                    down += [{"run": rid, "input": i, "passed": (n - 1) * 8 + i < k} for i in range(8)]
    return {"runs": runs}, {"assertions": rows, "downstream": down}


class Gate(unittest.TestCase):
    def test_no_change_passes_but_claims_nothing(self):
        out = gate.decide(*finished_eval(), soft_margin=6)
        self.assertTrue(out["pass"])
        self.assertFalse(out["better_than_v1"]["holds"] or out["beats_plain_request"]["holds"])

    def test_each_kind_of_regression_fails(self):
        self.assertFalse(gate.decide(*finished_eval(new_down=16), soft_margin=6)["gb"])       # 32 vs 40 of 48
        self.assertTrue(gate.decide(*finished_eval(new_down=17), soft_margin=6)["gb"])        # 34 vs 40
        self.assertFalse(gate.decide(*finished_eval(new_soft=False), soft_margin=6)["ga_soft"])
        state, grades = finished_eval()
        next(r for r in grades["assertions"] if r["variant"] == "new" and r["tier"] == "hard" and r["tag"] == "neutral")["passed"] = False
        self.assertFalse(gate.decide(state, grades, soft_margin=6)["pass"])

    def test_features_only_version_2_has_never_count_as_wins(self):
        out = gate.decide(*finished_eval(), soft_margin=6)
        self.assertEqual(out["better_than_v1"], {"holds": False, "wins": 0, "ties": 8, "losses": 0})

    def test_a_real_lead_is_claimed(self):
        out = gate.decide(*finished_eval(old_neutral=False), soft_margin=6)
        self.assertEqual(out["better_than_v1"], {"holds": True, "wins": 6, "ties": 2, "losses": 0})

    def test_missing_data_gives_no_verdict(self):
        state, grades = finished_eval()
        grades["downstream"].pop()
        self.assertEqual(gate.decide(state, grades, soft_margin=6), {"complete": False, "missing": 1})
        state, grades = finished_eval()
        state["runs"]["H-R1-new-1"]["status"] = "invalid"
        self.assertFalse(gate.decide(state, grades, soft_margin=6)["complete"])


class Seal(unittest.TestCase):
    def fixture(self, d, bad_reply):
        f = os.path.join(d, "H-R5")
        put = lambda name, text: run.write(os.path.join(f, name), text)
        put("input.md", "Write a poem about {{X}}")
        put("answers.md", "Any length.")
        put("fixture.json", json.dumps({"id": "H-R5", "kind": "rewrite", "invocation": "slash", "input_file": "input.md", "turn1": "/enhance <<INPUT>>",
                                        "assertions": [{"name": "slot", "type": "slot_set_equal", "tier": "hard", "tag": "neutral", "args": {}}]}))
        put("refs/good.md", "```\nWrite a short poem about {{X}}\n```")
        put("refs/bad.json", json.dumps({"slot": bad_reply}))
        return f

    def test_accepts_a_check_that_can_fail(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(seal.check_fixture(self.fixture(d, "```\nWrite a poem\n```")), (1, []))

    def test_rejects_a_mutant_that_passes_or_has_no_prompt(self):
        for reply, why in (("```\nWrite about {{X}}\n```", "passes its bad reply"), ("Sorry.", "wrong reason")):
            with tempfile.TemporaryDirectory() as d:
                self.assertIn(why, seal.check_fixture(self.fixture(d, reply))[1][0])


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
