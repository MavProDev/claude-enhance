# PR-C3 review: input, delivery, interaction

**Scope:** `pr-c3/input` @ dbfe56b against `origin/next` @ 0a093b3. Files: SKILL.md, audit/MIGRATION-skill.csv, evals/claims.csv, tests/test_migration.py, evals/runs/RESERVED.json. Not reported as missing: score wording, Test it, verify (PR-D).

**Method**
- Read all of SKILL.md against the plan (PR-C3, "Interactive vs no-answer", U1-U3, U6) and findings A1, A3, A5, A9, G11, G12.
- Walked through the 17 requested cases, taking the text literally. Results are under the table.
- Compared the cuts with `origin/next:SKILL.md`, and every ledger `now` quote with the v1 line it stands for.
- Checked new or reworded factual statements against the downloaded docs.
- `check_skill.py --job all`: 0 findings. `test_migration.py`: 7 pass. Everything below passes the current checks.
- No model was run. CONFIRMED means the text conflict, omission or source mismatch was reproduced by reading or script. How often a model would act on it is not measured. SUSPECTED means it also depends on model behaviour the text only makes possible.

Short names: CS = Claude Code skills page, CC = Claude Code best practices, with line numbers in the downloaded copies.

**Size:** 2,565 words now, already at the cap of about 2,550. Cuts offered below, by letter:
- **(a)** :46 ", each in proportion to the prompt" (6 words; Stage 4 says it)
- **(b)** :224 "Settle anything that could be read two ways." (8; Clarify Intent says it)
- **(c)** :115 "; the rest are this skill's own" (6; "Some techniques" implies it)
- **(d)** :157 the two quoted role and audience examples (5; the ledger quotes one, so update L-133)
- **(e)** :143 "(leads to phantom bugs)" (4)

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| I1 | HIGH | SKILL.md:103, :109, with :16, :22 | A save can destroy the rest of the file. Saving writes "exactly the text you showed, to that same file", but nothing says the text shown must be the whole file. Three ways to lose content: (1) for a subagent, command or output style, the model is told to improve "the text below the frontmatter", so it may show only the body; saving it then deletes `hooks`, `tools` and `paths`; (2) the prompt is a string in a code file, and the prompt overwrites the code; (3) a long file is shown with "rest unchanged". | :103 asks only for the "Enhanced prompt". :109 defines the write as the text shown. :40 protects frontmatter in the rewrite, but not from being left out of the block. No line says "whole file" or "replace only that part". The plan's U3 says "writes exactly the shown diff", which doesn't have this problem. | :103: "**2. Enhanced prompt** — for a file, all of it, frontmatter included; in one fenced code block...". :109: "...exactly the text you showed, to that same file; if the prompt is only part of the file, replace only that part." Cut (a), (b), (c). | Text gap CONFIRMED; data loss SUSPECTED |
| I2 | MEDIUM | SKILL.md:15-16 | A request that names a file plus a direction is treated as inline text. `/enhance make .claude/agents/reviewer.md stricter` "mentions a path", so the literal result is a rewrite of that sentence. The file is never read, and no save is offered. | :15 "inline text, even if it mentions a path"; :16 covers only a bare path. The plan says "Inline text stays text unless the file exists", and that exception was dropped. | :15 "inline text; a path inside the prompt itself is just text". :16 "a path, with or without directions about the rewrite: read the file. If it doesn't exist, say so". Cut (d) and (e). | CONFIRMED |
| I3 | MEDIUM | SKILL.md:27 vs :61, also :17, :25, :123, :205 | The contradiction A1 reported is back in a new form. :27 says "ask nothing"; :61, in bold and later, says to wait for answers and skip the questions "**only** if they would be redundant". Four more places say "ask" with no exception. An unattended run that follows :61 ends with questions and no result. | Neither rule says which one wins. | :27: "ask nothing, whatever the steps below say". :61: "Skip the questions only if nobody can answer or they would be redundant". Cut (b). | CONFIRMED |
| I4 | MEDIUM | SKILL.md:27 | The test for "nobody can answer" can be read two ways. "A step of another task" also fits "improve this prompt, then commit it", where the user asked for the rewrite and is present, so questions and the save offer disappear. The heading "When nobody is there to answer" is also false for a step of a bigger task with the user present. | The plan's test is whether "the latest user message itself asks to improve [...] a prompt". That test is not in SKILL.md. | "**When you can't ask.** If the user's message didn't ask for a rewrite and you loaded this skill for another task, or the run is unattended (scheduled, CI), ask nothing..." Cut (a). | CONFIRMED (missing test); effect SUSPECTED |
| I5 | MEDIUM | SKILL.md:27 | "Save no files, and carry on with the task" can block the outer task. If that task is "create the bot, with its prompt in prompts/bot.txt", the ban has no end, so the file is not written, or the two orders conflict. | The plan limits the ban to the skill ("Enhance itself never writes") and adds that it "never refuses or blocks the outer task". Neither limit is in the text. | "don't save it as part of this skill, and carry on with the task, which may use the text". Cut (c). | CONFIRMED (missing limit); effect SUSPECTED |
| I6 | MEDIUM | SKILL.md:25, :27 | A pasted skill, command or subagent hits a dead end. (1) In claude.ai or without file tools there may be no path to give, and the stated reason is about Claude Code only. (2) When nothing may be asked, the plan's replacement (warn that variables may already be filled in) is missing. | :25 has no condition or fallback. Plan, U6: "warn that `${CLAUDE_…}`-style variables may already be expanded (no-answer)". CS:536 shows the replacement happens to `/enhance` arguments in Claude Code. | "In Claude Code, if a skill, command or subagent is pasted as text, ask for its path, because its variables may already be filled in. If you can't ask or there is no path, go on and say so in the usage notes." Cut (d), (e). | CONFIRMED |
| I7 | MEDIUM | SKILL.md:17 | No-argument mode excludes a prompt Claude just drafted. After "write me a prompt for X", a bare `/enhance` should improve that draft, but "not [...] your own messages" rules it out. The model then picks the user's request sentence, or asks. The same happens to a second `/enhance` on the enhanced version. | A9 objected to picking "Claude's own message"; a prompt inside that message is a different thing. | "the most recent prompt in the conversation, including one you drafted, but not ordinary code or replies". Same length. | CONFIRMED |
| I8 | MEDIUM | SKILL.md:27, :42, :109 | Unattended run with gaps: two answers. :27 says to state assumptions; :42 says missing information gets a `[[GAP]]` marker. The outer task then "carries on" with a prompt that may still contain markers, and only the file save is stopped by them. | No line links the two. | :42: "**Missing information** you can't ask about or safely assume gets the marker...". :27, after "carry on with the task": "but tell it about any gaps left". Cut (b). | CONFIRMED (conflict); effect SUSPECTED |
| I9 | LOW | SKILL.md:109 | A yes with a change is not covered. "Yes, but shorten the intro" is a yes to the offer, and the text to write has not been shown. "Exactly the text you showed" forbids both applying the change and ignoring it. The same applies when the user fills the gaps. | The rule covers the write, not the next step. | "If the text changes after that, show it and offer again." Cut (a) plus (e). | CONFIRMED (gap); effect SUSPECTED |
| I10 | LOW | SKILL.md:109 | The user edits the file between the offer and the yes. Writing the shown text overwrites that edit where the client doesn't check for changes. | No re-read before the write. | "Read the file again first; if it changed, say so instead." Cut (c). Skip if the budget is tight. | SUSPECTED |
| I11 | LOW | SKILL.md:206, :109 | "Leave those lines in the file until the user agrees" has no next step. Saving allows only "that same file", so after a yes to the moves the lines can leave the file while the new files are never written. One "yes" can also answer both the moves and the save offer. | Both rules are in the same reply. | "leave those lines in the file; the user moves them" (shorter than now). | CONFIRMED (text); loss SUSPECTED |
| I12 | LOW | SKILL.md:17 | Two prompts in the conversation: "the most recent prompt" gives an answer, "if several fit [...] ask" gives another. Most conversations hold several. | Same bullet. The plan says to name the pick and confirm it, and confirming is also missing. | "Name the one you picked; ask if it isn't clear which one is meant, or there is none." Same length. | CONFIRMED |
| I13 | LOW | SKILL.md:19 vs :25 | "Judged by file name and location, not by frontmatter" can't work for pasted text, which has neither. Read literally, a pasted skill is a "plain prompt", so :25 never applies. | :23 "Plain prompt: everything else". | "For a file, judge by name and location, not by frontmatter". Two more words; cut from (e). | CONFIRMED |
| I14 | LOW | SKILL.md:189; claims.csv C30 | A cut widened a fact. The base said subagents can't *preload* the skill; now it "blocks subagents and scheduled tasks from using it". The source covers preloading, and only session-scoped scheduled tasks. The claim's quote supports neither wider half. | CS:426 "prevents the skill from being [preloaded into subagents] and from running when a [session-scoped scheduled task] fires with the skill as its prompt". | "That also stops subagents from preloading it and `/loop`-style scheduled tasks from running it." Cut (e). Extend C30's quote. | CONFIRMED |
| I15 | LOW | SKILL.md:206 | The lead-in "For an AGENTS.md" was cut, so the advice now reads as general: "a new CLAUDE.md or CLAUDE.local.md must import AGENTS.md", even in a repo without one. | CC:178 begins "If your repo already has an `AGENTS.md`". | "If the repo has an AGENTS.md, other tools won't see what moves..., and a new CLAUDE.md...". About the same length. | CONFIRMED |
| I16 | LOW | MIGRATION-skill.csv L-23 | The quote doesn't carry the rule. v1: "If input looks like a file path, read it". Quote: "judged by file name and location", which is about classification. | Ledger row against SKILL.md:16, :19. | Quote "read the file" and say the rule was narrowed. | CONFIRMED |
| I17 | LOW | MIGRATION-skill.csv L-17-21, L-31-36, L-75-83, L-204-206 | Rows that cover several lines quote one item. L-17-21 quotes the file form, though its reason is about no-argument mode. L-31-36 quotes "Core intent", one of the Stage 1 items. L-75-83 quotes a heading, not the per-dimension table. L-204-206 quotes the test but not the lost clause about closing off an obvious bad result; its reason points to Failure Mode Registry, which is Tier 2 and not always applied. | The other items could be deleted with the check still passing. | Quote the part the reason talks about, or split the row. For L-204-206, record the last clause as dropped. | CONFIRMED |
| I18 | LOW | MIGRATION-skill.csv L-184, L-188, L-129a, L-85 | Quotes too weak to prove anything. "role" and "instructions" are common words, and the four-letter minimum in test_migration.py lets them pass. L-129a quotes "Add a role" without the condition that is the rule ("only when it changes the output"), and its reason claims "a sourced sentence on one-line roles added", which is not in SKILL.md. L-85's quote omits the gap marker and fence length its reason describes. | Text search: no such sentence on roles. | Quote "role, context" and "tool policy, instructions, format contract". Quote the condition for L-129a and correct its reason. Give L-85's marker rule its own row. | CONFIRMED |
| I19 | LOW | MIGRATION-skill.csv L-40-46, L-171 | L-40-46 says "same rule", but v1's question "Where will this prompt live?" was cut in this diff. Stage 1 now lists where the prompt will run as something to identify, not to ask. L-171 says the 500-line limit's source "is linked"; SKILL.md links three pages, and the skills page isn't one of them. | List of links in SKILL.md; :59. | Correct both reasons. In :59, "what context and tools Claude will have" could be "where it will run and with what tools" (same length). | CONFIRMED |

## The requested cases

| case | result with the text as written |
|---|---|
| Path that doesn't exist | No rule. The path itself could be rewritten as a prompt (I2) |
| Path in a sentence of inline text | Right when the prompt mentions a path; wrong when the sentence points at the file to improve (I2) |
| SKILL.md outside `.claude/skills/` | Right: matched by name |
| `.claude/agents/` file with hooks | Type and rewrite right; the save can drop the hooks (I1) |
| Rules file | Right: `paths:` is protected by :40 |
| Output style | Type right; same save risk (I1) |
| No argument, two prompts | Two readings (I12) |
| No argument, none | Right: asks. Wrong if Claude drafted the prompt (I7) |
| "Enhance this and save it" | Safe: still needs a yes to the offer. For inline text there is no target, and the text doesn't say to tell the user so |
| Yes that answers another question | Safe: "yes to that offer". One overlap (I11) |
| Yes after the text changed | Unclear (I9) |
| Gaps left | Right: refuses and names them |
| No file tools | No save offered, right. Pasted skill: dead end (I6) |
| No subagents | Nothing depends on them |
| Step of a bigger task, user present | Asks nothing, as planned; test and write ban too loose (I4, I5) |
| Scheduled run | Contradiction with :61 (I3) |
| Unattended with gaps | Saves nothing, right; marker or assumption unclear (I8) |

**Unsafe writes:** a write without a yes, or to another path, is not allowed by the text. The write that is allowed can still remove content the user never saw go (I1).

**Facts:** the other reworded claims (C02, C05, C10, C36, C41) still match their quotes. Only C30 (I14) and the AGENTS.md sentence (I15) went wider than the source.

## Resolution (author, 2026-12-24)

All 19 are accepted; the fixes are in the commit that adds this report.

- **I1:** for a file, the whole file is shown, frontmatter included; if the prompt is only part of a file, only that part is replaced.
- **I2 to I8, I12, I13:** Input Handling is reworded. The first version of the test (did the user's message ask for a rewrite in itself?) failed on F18 twice: "tighten the prompt and ship it" does ask for one. The test is now whether the rewrite is the whole request or one step of a larger task, as the plan intended. So "improve this prompt, then deploy it" gets no questions, which I4 had questioned; this is the plan's rule (enhance-D1), now stated openly.
- **I9, I11, I14, I15:** reworded as suggested. **I10** (re-reading the file before a save) was first left out, on a belief that Claude Code always refuses to overwrite a file it hasn't re-read. The tools reference (https://code.claude.com/docs/en/tools-reference, fetched 2026-12-24) says otherwise: with some models it can overwrite an unread file. So it is fixed: the skill reads the file again and stops if it changed.
- **I16 to I19:** ledger quotes and reasons corrected.

Round 1 of the dev run failed one check: on F18 the file was saved before the user had seen the change. With a user in the conversation, the reply now ends with the text; an unattended run lets the task go on.
