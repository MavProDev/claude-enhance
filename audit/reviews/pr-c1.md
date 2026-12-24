# PR-C1 review: source fidelity, plan conformance, bloat

**Scope:** `pr-c1/arsenal` @ 6187f5b against `origin/next` @ e4c65d1. Files: SKILL.md, evals/claims.csv, audit/MIGRATION-skill.csv, evals/runs/RESERVED.json. Out of scope: placeholders, injection, prefill, file classification, write-back, score wording, Test it and verify (PR-C2, C3, D).

**Method**
- Read all of SKILL.md against the plan section, the listed audit findings and the six downloaded docs.
- Matched every `source` row in claims.csv by script: each `text` is in SKILL.md and each `quote` is in the downloads (dashes, quote marks and links normalized). No misses.
- Compared ledger rows marked "unchanged" with SKILL.md by script.
- Ran `check_skill.py --job all` (0 findings) and the ledger and skill-check tests (62 pass). Everything below passes the current checks.
- No model was run. "CONFIRMED" means the text conflict or source mismatch was reproduced by reading or script. The effect on a rewrite is inferred.

Short names: PE = prompting best practices, CC = Claude Code best practices, CS = Claude Code skills page. Numbers after them are lines in the downloaded copies.

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| V1 | HIGH | SKILL.md:196, :198 (C13) | The cut rule can delete what the source says to keep. "Script lists" are cut, and only conventions and decisions that Claude "can't see in the code" are kept. | CC:145 puts "the exact test, typecheck, and lint commands, and how to run a single test file" first among things to keep. The CC sample file has a Commands section, misleading-code notes and gotchas. CC:91-98 also keeps repo facts that take digging, using two questions: could Claude find it, and would it go and look? The skill applies only the first. The plan lists derivable content and layout, not script lists. Step 4 restores one check, not the rest. | "**Cut** what Claude would quickly find by itself: file layout, stack lists. **Keep** exact commands, misleading places in the code, gotchas, and decisions that aren't in the repo." If the repo can't be read, propose the cuts and don't make them. | CONFIRMED |
| V2 | HIGH | SKILL.md:197 | "Move" can lose rules. The moved rule leaves the file, but the skill only has to "list each move". It delivers one file, so the rule's new home is never written. A rule with no exceptions goes unenforced until someone writes the hook. | Stage 5 delivers one enhanced prompt plus notes. No step asks for the moved text or for the rule to stay until the hook exists. | Give each moved block in full, ready to paste, with its target path. Keep a rule that needs a hook in the file until the hook exists. | CONFIRMED |
| V3 | MEDIUM | SKILL.md:194, :197 | The moves are unsafe for AGENTS.md. `.claude/rules/`, hooks and CLAUDE.local.md belong to Claude Code, and other tools that read AGENTS.md lose what is moved there. Creating CLAUDE.local.md can also stop Claude reading AGENTS.md. | CC:178: Claude reads AGENTS.md "until you add a `CLAUDE.md` or `CLAUDE.local.md`", unless that file imports it. | For AGENTS.md: suggest moves, don't make them. Say that a new CLAUDE.md or CLAUDE.local.md must import AGENTS.md. | CONFIRMED |
| V4 | MEDIUM | SKILL.md:113 | The rule tells the model to invent a reason and put it in the user's prompt: "ask, or give the likely one". The changelog note doesn't travel with the prompt, so a deployed prompt states a guess as fact (for example, a made-up legal or business reason a support bot may repeat). | Text as quoted. Compare :199, "ask for it; don't invent it", and :135, which labels made-up examples. | "If the reason isn't clear, ask. With no answer, keep the rule, use only a reason the prompt supports, and list the missing one in the usage notes." This interacts with Done-when 4, whose keyword test rewards an invented reason. | CONFIRMED |
| V5 | MEDIUM | SKILL.md:194 vs :107-119, :111, :113, :66 | Instruction files get opposite orders, with no precedence: "cut first and add little", not longer than the original; but Tier 1 "always" adds a reason to each rule and an output contract, and Tier 2 adds success criteria and 3-5 failure modes when missing. The rubric also rewards edge cases and failure modes, so a good cut can score lower. | No sentence says which section wins. | Add to :194: "This section wins over the Arsenal: apply only Clarify Intent, Plain Wording and reasons that aren't obvious." | CONFIRMED |
| V6 | MEDIUM | SKILL.md:79 vs :107, :119 | "A short, simple request stays short plain text" conflicts with "Tier 1: always", which includes a binding output contract, and with "Tier 2: when missing": a short prompt lacks nearly all of Tier 2. | Heading :109 "Always Apply"; :119 "Your response follows this structure: ..."; :131 "List 3-5 specific failure behaviors". | :107: "Tier 1: check every prompt. Tier 2: when missing and the prompt needs it." Name the Stage 4 size rule as the limit. | CONFIRMED |
| V7 | MEDIUM | SKILL.md:127 vs :113 | Format Steering tells the model to replace "Don't use markdown", while :113 says pure style rules "can stay as written". The swap can also drop a hard ban: "flowing paragraphs" still allows bold, links and code formatting. | Both lines read literally. PE:362-363 gives the swap as a way to steer format, not as equal to a ban. | "Say what the output should be; keep the ban too when it is a hard limit (plain-text channel, no emoji)." | CONFIRMED |
| V8 | MEDIUM | SKILL.md:127 vs :78, :209-216 | "If the output should have no headers, the prompt has none either" is absolute. A long system prompt for a plain-text chat widget would lose its section headers, against "keep its wording, order and tags" and the layout section. | PE:371 is weaker: formatting "might influence" the output, and removing Markdown "can reduce" it. The hedge is kept in the reason but not in the rule. | Limit it: "For short prompts, drop headers; for long ones, separate the parts with tags instead." Done-when 6 still holds. | CONFIRMED |
| V9 | MEDIUM | SKILL.md:117 | "Fix the function", not "Can you suggest some changes?" is Tier 1 "always". For a user who wants suggestions only, it turns a review into an edit, against "without changing what it asks for". | PE:462 limits the point to cases where "making changes might be what you intended". The leading "If Claude should do something" doesn't say what to do when that is unclear. | Add: "If the user may want only suggestions, ask, or keep it as a request for suggestions." | CONFIRMED |
| V10 | MEDIUM | SKILL.md:123, :78, :160 | Existing risky text is protected. The new ban covers only adding thinking tags; "keep the tags a prompt already has" then tells the model to keep an existing instruction to write reasoning in `<thinking>`, the case that can be declined. | PE:604 gives `<thinking>` tags as its example of a prompt that might be declined. | At :160: "Don't add them; if the prompt already asks for written-out reasoning, flag it in the usage notes, or remove it when the target model is one that declines." | CONFIRMED |
| V11 | LOW | SKILL.md:141 (C11) | A finding about one model is stated as "some models". | PE:600 names one model and says to remove such instructions there. The claims.csv quote itself begins "That model". | "but at least one model over-verifies when told to check". | CONFIRMED |
| V12 | LOW | SKILL.md:160 (C08, C09) | "No ... think step by step" has no exception, but the source keeps one: when thinking is off, asking for reasoning first is a valid fallback on models that don't decline it. | PE:602: "When thinking is off, you can fall back on chain-of-thought (CoT) prompting." | Add "unless the prompt runs with thinking off on a model that allows it", or keep the ban and mention the exception in the usage notes. | CONFIRMED |
| V13 | LOW | SKILL.md:105 vs :115, :133, :160 | The attribution line credits PE for "several" techniques and calls "the rest" this skill's own. Plain Wording, new in this diff, comes from CC, and Confidence Calibration from the hallucination page, so sourced advice reads as the skill's own. | CC:625; neither page is linked in the body. | "Several of these techniques come from Anthropic's docs (linked where used)", with a CC link at :115. | CONFIRMED |
| V14 | LOW | SKILL.md:113 | The rule asks for scope and reason. Its example has a reason and no scope, so a model that copies it skips "when it applies". | "Never promise a visit date, because dispatch sets the schedule." | "When a customer asks about a visit, never promise a date, because dispatch sets the schedule." | CONFIRMED |
| V15 | LOW | SKILL.md:213, :225 vs :113 | The style-rule exemption is lost for system prompts: "Every rule includes its reason" has no exception. | Compare :113, "Pure style rules ... can stay as written". | Delete :225 (see V20). | CONFIRMED |
| V16 | LOW | SKILL.md:35, :141 | Both lines depend on the target model's guide, with no fallback when it can't be opened or the model is unknown. A model may then recite model-specific advice from memory. "Advice that applies to one model only comes from that model's guide" can also be read two ways. | No other line covers it. | "Take model-specific advice only from that model's guide. If you can't open it, use the general advice and say so." | CONFIRMED (gap); effect SUSPECTED |
| V17 | LOW | SKILL.md:231-232 | The commands need recent Claude Code versions, which isn't said, and :232 doesn't say its commands run in Claude Code at all. | CS:60: v2.1.283 or later. CS table: `prompt-audit` v2.1.221, `build-eval` v2.1.259. | "In a recent version of Claude Code:" as the lead-in for both bullets. | CONFIRMED |
| V18 | LOW | audit/MIGRATION-skill.csv, L-143 | The row still says "unchanged", but this diff changed "THIS prompt" to "this prompt". L-48, L-117a and L-198 record the same kind of edit. | Script comparison with v1:143. | "capitals removed (G1)". | CONFIRMED |
| V19 | LOW | audit/MIGRATION-skill.csv, L-111 | "Limited to format" hides that the v1 example, a content rule ("Include error context in all responses"), was dropped. | v1:111; the example isn't in SKILL.md. | Add "the content example is dropped". | CONFIRMED |
| V20 | LOW | SKILL.md (lines listed below) | Repeated text that every run pays for. SKILL.md grew from 1,770 to 2,395 words (+35%). | `wc -w` on both versions. | See "Lines that can go". | CONFIRMED |

## Lines that can go

- **:111, from "Give the reason" to the end, or :113's reason half.** Two Tier 1 entries give the same rule with the same kind of example. Merge them.
- **:225** "Every rule includes its reason": repeats :111, :113 and :213.
- **:223** Anti-hallucination: the same rule as the example at :131.
- **:221** a pointer to Confidence Calibration, which already applies.
- **:161** "Don't over-decompose simple tasks": repeats :143, with a second "10-step plan" example.
- **:159** overlaps :75 and :107. Keep one.

## Checked, no problem found

- **Plan items:** G1, G2, G3, G6, G7, G8, M1, A5, R3/S3 and S1 are all present. R4 (scope and reason) is covered, with the problems in V4 and V14 above.
- **Rubric:** no longer rewards tags by themselves (A5).
- **Wording that matches its source:** Plain Wording (CC:625), more than the minimum (PE:39), prompt formatting (PE:371), effort (CC:117), declined reasoning prompts (PE:604), `paths:` rules, CLAUDE.local.md, hook or deny rule, and what the three routed commands do.
- **Ledger:** the other changed rows are accurate, and all their "moved" targets are right.
- **For PR-C3, not a finding here:** files in `.claude/rules/` can carry `paths:` frontmatter, and :23 and :170 still send any file with frontmatter to the skill-file section. The plan gives classification to C3.

## Resolution (author, 2026-12-24)

All 20 are accepted and fixed in the commit that adds this report.

- **V1, V2, V3:** exact commands, gotchas and hard-to-find facts are kept. Moves are only suggested, with the text ready to paste, and the lines stay until the user agrees. AGENTS.md has its own warning.
- **V4:** only a reason that follows from the prompt or is common knowledge; otherwise ask, or keep the rule and say so. The keyword check on F02 can still be met that way.
- **V5, V6:** Stage 4's size rule limits every tier, Tier 1 is "check", not "always apply", and instruction files use only part of it.
- **V7 to V19:** reworded as suggested, and the ledger rows corrected.
- **V20:** the repeated lines are gone. The safeguards above cost more than that saved: 2,550 words now, 2,395 when reviewed, 1,770 in version 1.

The dev run of the reviewed text failed one check: F02 merged two style rules into one line. They are now to be kept as their own lines, word for word.
