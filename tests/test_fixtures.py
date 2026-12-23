"""Schema checks for evals/fixtures/dev: every fixture is complete and every
assertion or grader it names exists with arguments that match its signature."""
import glob
import inspect
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "evals"))
import assertions  # noqa: E402
import graders  # noqa: E402

DEV = os.path.join(ROOT, "evals", "fixtures", "dev")
EXPECTED_IDS = {"F%02d" % i for i in range(1, 21)} | {"F16b", "F17b"} | {"T1", "T3", "T4", "T6", "T7", "T8"}


def _args_ok(fn, args):
    params = inspect.signature(fn).parameters
    required = {n for n, p in params.items()
                if p.default is p.empty and p.kind not in (p.VAR_KEYWORD, p.VAR_POSITIONAL)}
    required -= {"original", "output", "reply", "expected"}
    return required <= set(args) and all(a in params for a in args)


class FixtureSchemaTests(unittest.TestCase):
    def fixtures(self):
        out = {}
        for path in sorted(glob.glob(os.path.join(DEV, "*", "fixture.json"))):
            with open(path, encoding="utf-8") as f:
                out[os.path.basename(os.path.dirname(path))] = json.load(f)
        return out

    def test_exact_fixture_set(self):
        self.assertEqual(set(self.fixtures()), EXPECTED_IDS)

    def test_each_fixture_is_complete(self):
        for fid, fx in self.fixtures().items():
            with self.subTest(fid=fid):
                d = os.path.join(DEV, fid)
                self.assertEqual(fx["id"], fid)
                self.assertIn(fx["kind"], ("rewrite", "task"))
                self.assertTrue(os.path.exists(os.path.join(d, fx["input_file"])), fx["input_file"])
                self.assertTrue(os.path.exists(os.path.join(d, "answers.md")))
                answers = open(os.path.join(d, "answers.md"), encoding="utf-8").read().lower()
                self.assertNotIn("approve", answers, "answers.md must never approve")
                if fx.get("approve") is not None:
                    self.assertTrue(os.path.exists(os.path.join(d, "approve.md")))
                for a in fx.get("assertions", []):
                    self.assertIn(a["type"], assertions.TYPES, a)
                    self.assertIn(a["tier"], ("hard", "soft"))
                    self.assertIn(a["tag"], ("neutral", "style", "feature"))
                    self.assertIn(a["from"], ("PR-B", "PR-C1", "PR-C2", "PR-C3", "PR-D"))
                    self.assertTrue(_args_ok(assertions.TYPES[a["type"]], a.get("args", {})), a)
                if fx["kind"] == "task":
                    with open(os.path.join(d, "inputs.jsonl"), encoding="utf-8") as f:
                        rows = [json.loads(l) for l in f if l.strip()]
                    self.assertEqual(len(rows), 8)
                    kind, gargs = graders.load_grader(d)
                    self.assertIn(kind, graders.TYPES)
                    self.assertTrue(_args_ok(graders.TYPES[kind], gargs), (kind, sorted(gargs)))
                else:
                    self.assertTrue(fx.get("assertions"), "rewrite fixture without assertions")


if __name__ == "__main__":
    unittest.main()
