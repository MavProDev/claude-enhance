# PR-B review: code, tests and install compatibility

**Scope:** `pr-b/facts@3703c1a` against `origin/next@e017633` (`git diff origin/next...HEAD`), read against `audit/03-PLAN.md` section 1 and "PR-B: facts and claims" (Done items 1, 2 and 6).

**Method:** a scratch clone of the branch. Each probe made one change to a fresh copy, then ran `check_skill.py`, `tests.test_migration` and `tests.test_check_skill`. "Survives" means all three passed. The full suite and every `check_skill.py` job were also run on a depth-1 clone.

**Result:** no HIGH findings. The branch passes as it stands. The main weakness is that both new checks can pass while the thing they guard is wrong, which matters most for the edits planned in PR-C1 to PR-C3.

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| B1 | MEDIUM | tests/check_skill.py:231 | A claim's numbers are never compared with its quote, so a wrong figure passes as sourced | Changed "up to 30 percent" to "up to 90 percent" in SKILL.md:111 and in C04's `text`, leaving the quote at 30: survives. So does 1,536 changed to 9,999 (C13) | Require every number in a source row's `text` to appear in its `quote`. On today's rows only C03 fails ("20,000" against "20k+"); reword or normalise it | CONFIRMED |
| B2 | MEDIUM | tests/test_migration.py:53 | For a kept or moved row the test checks only that the heading exists, not that the rule does. The docstring promises "a place in SKILL.md" | Survive: deleting "Wait for the user's answers before proceeding to Stage 3" from SKILL.md (row L-50, "kept, unchanged"); deleting the "Don't sanitize the user's voice" bullet; pointing L-141 at "Body Optimization"; marking the live rule L-50 as dropped; marking the dropped 37% claim L-101b as kept | For rows whose reason is "unchanged", require `text` inside the destination section, and for dropped rows require it to be absent. All current "unchanged" rows have their text in the right section. Reworded rows need a new-text column or a manual check | CONFIRMED |
| B3 | MEDIUM | tests/check_skill.py:217 | Ordinary factual wording gets past `FACT` | 19 of 20 seeded unsourced sentences survive, including "XML tags cut hallucinations in half.", "Adding a role boosts accuracy.", "Tags improve accuracy.", "The docs recommend putting rules last.", "According to Anthropic, prefilling works best." and "Claude Code truncates long descriptions." Near-misses of listed words also pass: `improve`, `showed`, `cut`, `helps Claude` | Add word forms and common verbs: helps Claude, improve(s), increase(s), boost(s), degrade(s), truncate(s), recommend(s), according to, evidence, benchmark(s), twice, half, works best, usually. A similar list tripped only two current lines (123 "increase", 208 "showed"), both harmless | CONFIRMED |
| B4 | MEDIUM | SKILL.md:135, 137, 161, 183 | Done item 2 says every factual sentence is in claims.csv. These are not, and the check is silent | "Prevents scope creep on open-ended tasks"; "changes how Claude explains things"; "The description decides whether the skill gets used"; "highest leverage prompt type". Also :133, "changes what gets flagged" | Source them, soften them, or list them. Otherwise restate Done item 2 as "every sentence the pattern matches" | CONFIRMED |
| B5 | MEDIUM | tests/check_skill.py:360, 238 | No test covers the claims check's wiring or its fence reset, so either can break unnoticed | Survive: removing `+ check_claims(text, rows)` from `main` (the CI job then checks no claims); changing `skip = not skip` to `skip = True` (nothing after the first fence is checked); widening the Stage/Tier exemption to the rest of the line; removing `docs say`, `often` or `sees only` from `FACT` | Add a test that runs `main` on a temporary root with an unlisted fact and expects exit 1, one with a fact after a closed fence, one with a fact after "Stage 3", and one case per `FACT` alternative | CONFIRMED |
| B6 | LOW | tests/check_skill.py:219, 237 | Backtick handling hides prose | On the existing line SKILL.md:89, "(use ```` ```xml ```` since research shows it reduces errors 3x, ...": survives, because the inline triple backticks pair up around the prose. A line that starts with an inline ```` ```xml``` ```` opens a skip that hides later facts: survives | Match code spans by equal backtick runs, and treat a line as a fence only if no backticks follow the opening run | CONFIRMED |
| B7 | LOW | tests/check_skill.py:226, 219 | Facts in the description and in headings are not checked | "reduces errors by 40% as research shows" added to the description: survives (the volatile-fact rule also reads only the body). "### XML reduces errors": survives | Run `FACT` and `VOLATILE` on the description, and on heading text after removing the Stage/Tier number | CONFIRMED |
| B8 | LOW | tests/check_skill.py:242, 228-234 | Row validation is loose | A design row whose text is the single word "often" exempts that word on every line: survives. C04 relabelled `design` with no source: survives. Fetch date 2026-99-99 and a duplicate id: survive | Require a minimum text length, unique ids and a real date. Reject `design` rows that match the word part of `FACT` (D05 would need an exception) | CONFIRMED |
| B9 | LOW | tests/check_skill.py:231 | A malformed CSV row crashes instead of giving a finding | A three-column row raises `TypeError`; a missing `quote` column raises `KeyError`. The job still fails, but without naming the row | Report "wrong number of columns" with the row id | CONFIRMED |
| B10 | LOW | tests/check_skill.py:217-219 | False alarms on plain instructions that later PRs may add | Flagged: "Ask how often the prompt runs.", "Write tests for the function first.", "Research the codebase before editing.", "Go back to Stages 1 and 2", "See Step 2.", indented numbered lists, and numbers in indented or `~~~` fences | Exempt `Stages`, `Step N`, indented list numbers and indented fences. The rest can be listed as design rows | CONFIRMED |
| B11 | LOW | audit/MIGRATION-skill.csv:30, 39-41, 58 | Some ledger entries are incomplete or inaccurate | No row for two items on covered lines that are gone from SKILL.md: "Nudge thinking, don't micromanage it" (v1:109) and "examples can actually degrade performance" (v1:127). L-162 says "unchanged", but "first 20 words matter most" became "put it in the first 20 words". L-129a says "unchanged", but a sourced sentence was added | Add the two dropped rows and correct the two reasons | CONFIRMED |
| B12 | LOW | tests/test_migration.py:42, 72 | Coverage is by line, so part of a line can go missing, and the ledger rules are thinly tested | Survive: deleting row L-107b; an empty `text`; one row spanning v1:141-148 with rows 142-146 deleted. Removing the quote check, the reason check, the duplicate-id check or the listed-twice check from `problems()` also survives | Reject empty or very short text and ranges that cross separate list items. Add one failing case per rule in `problems()` | CONFIRMED |

## Checked and sound

- **Ledger sabotages that were caught:** a deleted row that alone covers its line, a wrong line number, a typo in a quote, a merge into a missing row, a blank reason, and an edited v1 copy. The v1 copy matches SKILL.md at a32d304 byte for byte.
- **Frontmatter:** parses with a full YAML parser. The keys are `name` and `description` only; the name is valid and the description is 381 characters, in third person, with no angle brackets.
- **Load-time safety:** the body has no `$`, no `!` followed by a backtick, no ```` ```! ```` fence and no `@`. Nothing in it would steer a user's model unsafely.
- **Install compatibility:** the skill name and `/enhance` are unchanged. Dropping `argument-hint` loses only the autocomplete hint, as the plan intends. The README install URL now uses `master` and `-f`.
- **CI:** the `skill` job runs the claims check, and neither it nor the ledger test needs git history. The `skill`, `models` and `readme` jobs and the unit tests pass on a depth-1 clone. The hosted run itself was not checked.
- **Suite:** 218 tests pass; `check_skill.py` reports 0 findings.

## Resolution (author, 2026-12-24)

| id | What was done |
|---|---|
| B1 | Fixed: every number in a sourced claim must be in its quote |
| B2 | Fixed for unchanged and dropped rows. For reworded rows only the section is checked; the docstring says the PR review must judge the wording |
| B3 | Word list widened. It stays a keyword check: each PR that edits SKILL.md also gets a facts review |
| B4 | Fixed in SKILL.md (see pr-b-facts.md, B5) |
| B5 | Fixed: tests run the whole job, a fact after a closed fence, and a fact after "Stage 3" |
| B6 | Fixed for both cases shown |
| B7 | Fixed for the description. Headings are left out: they are labels, and reviewed by hand |
| B8 | Fixed: unique ids and a minimum text length. A false "design" label is left to review |
| B9 | Fixed: reported as a finding |
| B10 | "Stages" and "Step N" exempt; the rest can be listed as design rows |
| B11 | Fixed: two rows added, reasons corrected |
| B12 | Fixed: empty text refused, one failing case per rule. Ranges across list items are allowed; the three in use were checked by hand |

Replayed on scratch copies: 9 of the sabotages, all caught after the last test fix, and an unchanged control passed.
