# PR-B review: source fidelity and plan conformance

**Scope:** `pr-b/facts` @ 3703c1a against `origin/next` @ e017633. Files: SKILL.md, README.md, evals/claims.csv, audit/MIGRATION-skill.csv, and the claims and migration checks. Out of scope: run records and budget files, and work the plan gives to PR-C1, C2, C3 or D.

**Method**
- Read all of SKILL.md against v1 and the five downloaded docs, sentence by sentence.
- Matched all 14 `source` quotes in claims.csv to the downloads by script (dashes, quote marks and spaces normalized). All 14 were found on the page cited.
- Compared every ledger row marked "unchanged" with SKILL.md by script, line by line.
- Ran `check_skill.py --job all` (0 findings) and the test suite (218 pass). Every finding below passes the current checks.

Short names: PE = prompting best practices, SB = skill best practices, RH = reduce hallucinations, CC = Claude Code skills page. Line numbers after them are for the downloaded copies.

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| B1 | MEDIUM | SKILL.md:99 | "This follows Anthropic's prompting best practices" is a new claim about the whole arsenal, and it isn't true of all of it. It is not in claims.csv. It gives unsourced techniques the source's authority, the kind of defect PR-B removes. | PE has nothing on "binding contract" framing, a 3-5 item failure registry, scope boundaries or audience specs (searched; F8 already found no source for the contract claim). Confidence Calibration comes from RH, not PE. PE:600 says to remove self-check instructions for one model; SKILL.md:127 has no exception. | "Several of these techniques come from Anthropic's [prompting best practices](…); the rest are this skill's own advice." Add a claims.csv row. | CONFIRMED |
| B2 | MEDIUM | SKILL.md:173, :177 | "This follows Anthropic's skill best practices" introduces a list that includes the Gotchas advice. That attributes it to Anthropic again, on a page that doesn't contain it. F13 is only partly fixed. | "gotcha" occurs 0 times in all five downloads. 02-RESEARCH.md:163 plans to soften it "without attributing a quote". The sentence has no claims.csv row. | Attribute only the first two bullets, or mark Gotchas as this skill's own advice. | CONFIRMED |
| B3 | MEDIUM | SKILL.md:161 (C11) | "At startup, Claude sees **only** each skill's name and `description`" is too strong for Claude Code, and line 164 implies otherwise by counting `when_to_use` in the listing. F12 is only partly fixed. | SB:22 supports it for skills in general. CC:423: `when_to_use` is "Appended to `description` in the skill listing". CC, "Skill descriptions are cut short": with many skills, some descriptions are dropped. CC:611: with `disable-model-invocation: true` the description isn't in context. | "At startup, Claude normally sees a skill's name and `description` (in Claude Code, also `when_to_use`), not its body." Cite CC as well in C11. | CONFIRMED |
| B4 | LOW | SKILL.md:183 | An unsourced superlative remains: system prompts are the "highest leverage prompt type". Not in claims.csv. | No support in PE, SB or RH. Unchanged from v1:178, and the ledger row L-178 passes it as "unchanged". | Delete "— highest leverage prompt type". | CONFIRMED |
| B5 | LOW | evals/claims.csv; tests/check_skill.py:217 | "Done when" item 2 says every factual sentence is listed. It isn't. The check finds only certain words and reads only the body, so its pass doesn't show this. | Unlisted: :99, :173, :183 (above); :111 "Shorter prompts don't need reordering for this reason" (PE gives no finding for short prompts); :133 "changes what gets flagged"; :137 "changes how Claude explains things"; :161 "The description decides whether the skill gets used"; and :5 "follows current Claude guidance" in the frontmatter. | Source, soften or remove each one, or list it as `design`. Settle :5 before the description is frozen. | CONFIRMED |
| B6 | LOW | evals/claims.csv:4 (C03) | The quote doesn't support the claim. It says only to structure large inputs carefully, not to put documents first and the question last. | PE:259 has the right text: "Place your long documents and inputs near the top of your prompt, above your query, instructions, and examples." | Quote PE:259 as well as the 20k+ sentence. | CONFIRMED |
| B7 | LOW | SKILL.md:125 (C08) | "Examples are one of the most reliable ways to steer Claude's output" is wider than the source. | PE:84 limits it to "output format, tone, and structure". | Add "format, tone and structure". | CONFIRMED |
| B8 | LOW | MIGRATION-skill.csv:30 (L-109); SKILL.md:113 | The row says only the claim was limited. The rule itself was narrowed: v1 told the skill to add nudges; now it only replaces step lists. That is G3, which the plan gives to PR-C1. | v1:109 `Add "Analyze X before responding"…`; new text: "Where a prompt spells out how to think step by step, prefer…". Plan, PR-C1: "nudges only replace step lists". | Say in the row and the PR body that the rule was narrowed and G3 partly brought forward, or restore the v1 scope until C1. | CONFIRMED |
| B9 | LOW | MIGRATION-skill.csv:42 (L-129b) | "the docs say the opposite (F6)" is too strong. | PE:107 says a role focuses behavior and one sentence helps. It doesn't compare roles with task descriptions. | "no source found; the docs recommend a role (F6)". | CONFIRMED |
| B10 | LOW | MIGRATION-skill.csv:41, :58, :61 (L-129a, L-162, L-165) | Three reasons hide a change. | L-162 "unchanged": "first 20 words matter most" became "put it in the first 20 words". L-129a "unchanged": a sourced sentence (C10) was added. L-165 "example no longer claims proof": the rule itself changed, from "Sound confidently useful" to "State plainly what it does". | Correct the three reasons. | CONFIRMED |

## Defects checked

| Result | IDs |
|---|---|
| Fixed | F1-F11, A4, and P6 at the places the audit lists |
| Partly fixed | F12 (B3), F13 (B2) |

- **30% line:** scoped to long inputs, with an inline source, as planned.
- **Limits:** 1,024 and 1,536 match the docs. The 1,536 cap is a default that a setting can change (CC, "Skill descriptions are cut short").
- **Rules from v1:** none of value was lost. The dropped items are unsourced claims, or advice the docs contradict or don't support. B8 is the one rule whose scope changed without being recorded.
- **README:** the stage table matches SKILL.md's five stages. No mismatch found.
- **Unsafe instructions:** none newly added by this diff.

**Limits:** only the five downloads were used as sources. That a phrase is absent from them doesn't show it is absent from all Anthropic material. Files in `evals/runs/` changed in the working tree during the review; they were not reviewed.

## Resolution (author, 2026-12-24)

All ten are accepted and fixed in the commit that adds this report.

- **B1, B2:** the arsenal line now says which advice is Anthropic's and which is this skill's own; the skill section links its source on the length limit only.
- **B3, B4, B6, B7:** reworded or re-quoted as suggested.
- **B5:** every sentence listed there is now sourced, turned into plain advice, or removed. The description's "follows current Claude guidance" stays: it is the skill's purpose, and claims.csv is its evidence.
- **B8, B9, B10:** ledger reasons corrected. G3 is partly done here; PR-C1 finishes it.
