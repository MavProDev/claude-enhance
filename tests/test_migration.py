"""The migration ledger accounts for all of version 1 (audit/MIGRATION-skill.csv).

Every line of v1's SKILL.md that says something must be covered, every ledger row
must quote v1 exactly, and everything not dropped must have a place in SKILL.md.
"""
import csv
import hashlib
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1 = "tests/legacy/skill-v1.md"
V1_SHA256 = "c5081aaec50f5f5fc3ff6ebeb53eb3a980e9b37ebd051f0cc07386993adfcc2f"  # SKILL.md at a32d304


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def says_something(line):
    """False for blank lines, headings, rules, code fences and table separators."""
    return bool(line.strip()) and not re.match(r"^(#|---$|```|\|[-|]+$)", line)


def problems(rows, v1_lines, skill):
    """Every way the ledger can fail to account for v1."""
    out, covered, ids = [], set(), {}
    headings = {m.group(1).strip() for m in re.finditer(r"(?m)^#+ (.+)$", skill)} | {"frontmatter"}
    for r in rows:
        if r["legacy_id"] in ids:
            out.append("duplicate id " + r["legacy_id"])
        ids[r["legacy_id"]] = r
    quotes = [(r["legacy_file:line"], r["text"]) for r in rows]
    out += ["listed twice: %s" % (q,) for q in sorted(set(quotes)) if quotes.count(q) > 1]
    for r in rows:
        path, _, span = r["legacy_file:line"].partition(":")
        first, _, last = span.partition("-")
        lines = range(int(first), int(last or first) + 1)
        covered.update(lines)
        if path != V1 or r["text"] not in "\n".join(v1_lines[n - 1] for n in lines):
            out.append("%s: text is not at that place in v1" % r["legacy_id"])
        if not r["reason"].strip():
            out.append("%s: no reason" % r["legacy_id"])
        action, dest = r["action"], r["dest"]
        if action == "dropped":
            ok = dest == "dropped"
        elif action == "merged":
            target = ids.get(dest.partition("merged-into:")[2])
            ok = target is not None and target["action"] in ("kept", "moved")
        else:
            ok = action in ("kept", "moved") and dest.startswith("SKILL.md#") and dest.partition("#")[2] in headings
        if not ok:
            out.append("%s: destination '%s' does not fit '%s' or does not exist" % (r["legacy_id"], dest, action))
    out += ["v1 line %d is not in the ledger" % n for n, l in enumerate(v1_lines, 1) if says_something(l) and n not in covered]
    return out


class MigrationLedgerTests(unittest.TestCase):
    def setUp(self):
        self.v1 = read(V1).splitlines()
        self.rows = list(csv.DictReader(read("audit/MIGRATION-skill.csv").splitlines()))
        self.skill = read("SKILL.md")

    def test_the_copy_is_version_1(self):
        self.assertEqual(hashlib.sha256(read(V1).encode()).hexdigest(), V1_SHA256)

    def test_ledger_accounts_for_all_of_v1(self):
        self.assertEqual(problems(self.rows, self.v1, self.skill), [])

    def test_a_missing_or_repeated_item_is_caught(self):
        self.assertTrue(problems(self.rows[1:], self.v1, self.skill))
        self.assertTrue(problems(self.rows + self.rows[:1], self.v1, self.skill))

    def test_a_vanished_destination_is_caught(self):
        self.assertTrue(problems(self.rows, self.v1, self.skill.replace("## What NOT To Do", "## Other")))

    def test_merging_into_a_dropped_item_is_caught(self):
        rows = [dict(r) for r in self.rows]
        merged = next(r for r in rows if r["action"] == "merged")
        merged["dest"] = "merged-into:" + next(r["legacy_id"] for r in rows if r["action"] == "dropped")
        self.assertTrue(problems(rows, self.v1, self.skill))


if __name__ == "__main__":
    unittest.main()
