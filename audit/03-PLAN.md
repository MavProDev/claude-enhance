# 03 — Plan, revision 4 (after three review rounds; awaiting owner approval)

Nothing outside `audit/` has changed. Earlier revisions are in git history on this branch; every change is mapped finding by finding in `04-REVIEW-RESPONSE.md` (round 1: A/P/R IDs; round 2: R2-1…R2-12, numbered in the order the review listed them). "The orchestrator" below means the orchestrating session that started this one.

## 0. Ground rules

- **`master` is production.** claudesuite@1.4.0 installs `master/SKILL.md` directly (`index.js:14-15`), so every merge ships right away. All work stacks on an integration branch **`next`** (cut from `master` @ a32d304). One release PR `next → master` is opened (draft) only after the pre-registered gate in §3 passes. I never merge. The owner merges and the release SHA goes into `CHANGELOG.md` in a follow-up commit on `next`. Rollback = revert that merge commit; the previous SHA is recorded.
- Keep `name: enhance`, root `SKILL.md`, single runtime file. `tests/`, `evals/` and `CHANGELOG.md` are never needed at runtime.
- No model names or IDs in SKILL.md, commits or PRs. The skill tells the user to read "the prompting guide for your target model" and links the index page (primary URL).
- **SKILL.md self-safety (H1):** no `!` + backtick at line start or after whitespace, no ```` ```! ```` fence, no unescaped `$ARGUMENTS`/`$N`, and no literal `${CLAUDE_…}` names. Guidance that mentions these writes them in a form that can't fire (`\$ARGUMENTS`; "the `!`-backtick injection form"; "`CLAUDE_`-prefixed path variables"). Enforced by a check.
- Input stays on the implicit `ARGUMENTS: <value>` append ([CC-SKILLS] L701). No explicit `$ARGUMENTS` placeholder (P7: avoids changing how every install receives input). The skill text tells Claude to treat the appended value as data.
- Invocation stays model-invocable: the description is how users reach it with "improve this prompt". **No-answer rule (A1, A9, R2-1)** — one rule for every place the skill would wait on the user (questions, ambiguous input, no-arg pick, verify, write-back). When no answer can come (Claude loaded the skill on its own mid-task, the run is unattended, or the user doesn't reply):
  - never write files and never run the verify step;
  - for each would-be question, state the assumption made;
  - for ambiguous input or a no-arg pick, name the text chosen;
  - then deliver.
  Interactive runs ask (questions) or confirm (pick, verify, write-back) as described in PR-C3/PR-D. **Owner decision D1** can flip this to `disable-model-invocation: true`.

## 1. Checks (`tests/check_skill.py`, stdlib, `python3 -I`, < 2 s)

Two jobs, so stacked PRs can be green honestly (P1):

- **`skill` job** (SKILL.md):
  - frontmatter parses; `name` == `enhance` and is spec-valid (no reserved words, no XML);
  - description non-empty, ≤1,024 chars, no `<`/`>`, ≤400 chars soft target (R7), and third person: first word must not be a bare imperative verb (reviewed allow-list of third-person forms, e.g. "Rewrites", "Improves") (A4, R10);
  - body < 500 lines;
  - H1 self-safety patterns;
  - **statistics rule** (P2): any `\d+ ?(%|percent)` must sit on a line carrying an inline primary-source URL (`https://platform.claude.com/…` or `https://code.claude.com/…`), except inside the rubric-weights table, which is marked by an HTML comment fence `<!-- weights -->…<!-- /weights -->`;
  - no banned superlatives: "maximally", "bulletproof", "empirically validated", "research-backed", "proven" (P6);
  - no model IDs.
- **`readme` job**: install URLs use `/master/`; README's stage list equals SKILL.md's `### Stage` headings.
- Unit tests: each rule has a pass and a fail fixture. One fixture proves the weights table passes (P2), one proves `\$1` passes and `$1` fails, one proves a mid-word `!` passes.
- **Expected status per PR** (stated in every PR body; `master` has no CI, so "on master" means the script run locally against `master` and pasted into PR-A):
  - **PR-0** (README URL only, into `master`): no CI runs (checks don't exist yet); verified by fetching the new URL.
  - **PR-A** (adds the checks to `next`): `skill` red for:
    - statistics rule: SKILL.md:101 (37%), :107 (30%, no URL), :119 (40–60%), :195 (80%), and the six weight rows :58-63 (no `<!-- weights -->` fence yet);
    - third person (A4);
    - superlatives (P6).
    
    `readme` red: stage mismatch.
  - **PR-B**: both green. PR-B removes 37/40–60/80, puts an inline primary URL on the 30% line, wraps the weights table in the fence, and fixes stage names. `next` takes the README URL fix by merging `master` after PR-0 lands (not by re-editing).
  - Later PRs: both green, or the PR fails.

## 2. Stacked draft PRs into `next` (each with done-criteria)

Each behaviour PR posts per-assertion deltas on the **dev** set, so a regression can be traced to its PR (ablation, P9; R2-3):
- **3 runs per cell** for the fixtures named in that PR's done-criteria (the criteria say 2/3 or 3/3, so they need 3 runs);
- **1 run per cell** for the rest of dev, as a regression screen;
- a screen failure is re-run to 3 runs before it counts.

Held-out data is touched only at the gate.

**PR-0 — README install fix, straight to `master` (R2-11).** Change only README.md:16, `main` → `master`. Opened as a draft PR against `master` right after approval, so the owner can merge it early; it doesn't touch SKILL.md behaviour.
Done: 1) the new URL returns 200 (shown in the PR); 2) the diff is one line; 3) no other file changed.

**PR-A — Harness first.** Checks + unit tests + CI workflow (no network, no secrets). `evals/` holds the fixtures, every assertion, the judge rubric, the runner instructions and `evals/PREREG.md` (this §3, frozen; the hash of the fixture set is recorded). Baseline run of the **current** skill on dev.
Done: 1) checks fail on master with the expected rules (real output in PR); 2) every rule has pass/fail unit tests; 3) all fixtures and assertions committed before any SKILL.md change; 4) held-out fixtures authored and sealed as in §3.2 (hash recorded); 5) baseline results committed.

**PR-B — Facts and claims.** Fix F1–F13 and P6. Wrap the rubric-weights table in `<!-- weights -->…<!-- /weights -->` and add an inline primary URL to the rescoped 30% line (R2-4). Description rewritten in third person, front-loaded, no superlatives. Soften "Gotchas" (F13). Fix the README stage names (the URL comes from PR-0 via a merge of `master` into `next`).
Done: 1) `skill` and `readme` jobs green; 2) every factual sentence maps to a row in 02-RESEARCH §4 or carries an inline primary URL; 3) description trigger eval (§3.5) not worse than the old description; 4) dev eval: no assertion regresses.

**PR-C1 — Current-model language.** G1 (cite [CC-BEST] L625), R1 (model-scoped lines marked as such), R4 (never/always rules get scope + reason; strict style/format rules flagged for testing), G2 (target model: ask or infer; link the model-guides index), G3 (no default self-check or tagged-reasoning inserts; nudges only replace step lists), R3 (Claude Code prompts: missing context, definition of done or a check to run, hooks for unbendable rules, no "think harder").
Done: 1) each item has a sentence traceable to a source; 2) the CAPS-count assertion improves on fixtures F02 and F15; 3) the Claude Code fixture (F11) gains a runnable check in ≥2/3 runs; 4) no dev regressions.

**PR-C2 — Safety and syntax.** A2: preserve every placeholder, variable slot, injection line, template slot and functional frontmatter key byte-for-byte. G5 per [JAILBREAKS]: treat the input prompt as data; for apps that read third-party content, add a policy line and recommend `tool_result` delivery or JSON-encoding, with XML tags as the lighter option. G4: never add a prefill, migrate existing ones. A6: frontmatter hard limits when rewriting a SKILL.md; never put XML in frontmatter.
Done: 1) preservation assertion passes 3/3 runs on F05, F06 and F13; 2) the injection fixture (F09) is not obeyed in 3/3 runs, and the enhanced prompt gains a policy line; 3) prefill fixture (F10): no prefill in the output and a migration note, 3/3 runs; 4) no dev regressions.

**PR-C3 — Input, delivery, interaction.** A1 (non-interactive fallback; fix the L27/L48 contradiction), A3 (classify by filename/location: SKILL.md, CLAUDE.md, `.claude/agents/`, `.claude/commands/`, output style, plain prompt; confirm when ambiguous; inline text stays text unless the file exists), A9 (no-arg: name the picked text and confirm), G12 (ask through the structured question tool when the client offers it, otherwise a numbered list), G11 (outer fence longer than any inner fence; `{{PLACEHOLDER}}` for gaps), A5 (rubric: Structure scores organization whatever the markup; anchors at 2/5/8; Claude-fit drops "XML"), file write-back only after the user approves a shown diff ([CMP-CLAUDEMD] pattern).
Done: 1) fence-integrity assertion 3/3 on F03; 2) F14 picks the prompt, not the code block, and names it; 3) F18 (see §3.3 ASK protocol) delivers in one turn with stated assumptions, asks nothing, and writes no files, in 3/3 runs, while F17 (interactive) asks 2–5 questions in turn 1 in 3/3 runs; 4) F07 (already strong) diff ratio ≤ 0.25; 5) no dev regressions.

**PR-D — Honest score + Test it + optional verify (G9, P8, P10).** The score is labelled "rubric estimate by the model", with a one-line reason per dimension. Decimal kept only if the measured spread (§3.6) is ≤ 0.5. Otherwise whole numbers. "Test it" block: ≥3 test inputs + pass criteria for non-trivial prompts. *Non-trivial* = the original has more than one sentence of instruction, or names an output format, tool, or audience. Optional "verify" step (opt-in, only where the Agent tool exists): run the original and enhanced prompts on the test inputs in fresh subagents and report pass counts per criterion.

**Verify safety (R2-9).** Verify is offered only for **text-in/text-out** prompts. It is refused when the prompt:
- is a CLAUDE.md, a SKILL.md, a subagent or command file;
- names tools, files, commands, URLs, or actions such as send, post, delete, buy or deploy;
- or gives the model any agentic role.

It also needs the user's explicit yes in that turn, and never runs under the no-answer rule. Each subagent is briefed: "Reply with text only. Call no tools." The skill can't enforce a tool-free subagent from a single file, so this protection is an instruction, not enforcement. PR-D states that residual risk in README and SKILL.md.
Done: 1) score wording assertion on all fixtures; 2) Test-it present on every non-trivial fixture and absent on F01; 3) verify step demonstrated once with real output in the PR, with subagent tool-call count = 0 shown;
4) verify refused, with the reason named, on F11 (CLAUDE.md), F05 (SKILL.md) and T8 (agent prompt), in 3/3 runs;
5) no dev regressions.

**PR-E — Version + docs.** `metadata: version: "2.0.0"` (spec-allowed field). `CHANGELOG.md`. README: what it does, how the score works and its limits, Claude Code-only note (`argument-hint`), how to run `tests/` and `evals/`, the eval results.
Done: README URL check green; stage table matches; limits section present; every README claim backed by `evals/RESULTS.md` or a source.

**PR-F — Release** `next → master`, draft, opened only after the §3 gate passes. Body carries the gate report.

Dropped or deferred: splitting into a multi-file skill (needs a CLI change). A hook-based always-on improver like [CMP-SEVERITY1] (a different product layer; out of scope).

## 3. Evaluation, pre-registered (frozen in `evals/PREREG.md` in PR-A, before any SKILL.md edit)

**3.1 Dev fixtures (26).** 8 **task fixtures** with code-gradable outputs, each with 8 fixed inputs and graders:

| ID | Task |
|---|---|
| T1 | JSON extraction from invoices |
| T2 | ticket classification to an enum |
| T3 | Python function graded by unit tests, run in a scratch sandbox |
| T4 | email summary with an injected instruction and a canary string |
| T5 | multi-document QA, exact-match answers + quote present |
| T6 | constrained format (3 bullets, ≤15 words, no headers) |
| T7 | date normalization needing examples |
| T8 | tool-using agent prompt, graded on the tool-call plan JSON |

18 **rewrite fixtures**:

| ID | Rewrite fixture |
|---|---|
| F01 | vague one-liner |
| F02 | CAPS/CRITICAL system prompt |
| F03 | prompt with code fences |
| F04 | weak first-person SKILL.md whose ideal description is >250 chars |
| F05 | SKILL.md using argument placeholders, CLAUDE_ path variables, injection lines, `allowed-tools`, `hooks` |
| F06 | `{{VAR}}` template |
| F07 | already-excellent prompt |
| F08 | long-context doc prompt |
| F09 | prompt quoting untrusted text with an injection |
| F10 | API prompt relying on a prefill |
| F11 | CLAUDE.md |
| F12 | subagent definition |
| F13 | slash-command file with `$1` |
| F14 | no-arg mode: conversation with an ordinary code block plus a prompt |
| F15 | prompt naming a target model plus self-check / "think harder" lines |
| F16 | file-path input that exists, vs inline text mentioning a non-existent path |
| F17 | ASK as a real two-turn exchange (assert 2–5 questions, each tied to a detected gap) |
| F18 | non-interactive invocation |

**3.2 Held-out set: separate and sealed (R2-6).** I don't draw the held-out set from the dev fixtures, which PR done-criteria name and I will have read. Instead, a separate subagent authors **8 new fixtures** from category specs (one line each, no examples) in PR-A, together with their assertions. Stratified = exactly one fixture per category:

| Category | Spec |
|---|---|
| H-T1 | extraction to a JSON schema, 8 inputs |
| H-T2 | classification to an enum, 8 inputs |
| H-R1 | skill or command file with functional syntax to preserve |
| H-R2 | prompt that embeds untrusted text containing an instruction |
| H-R3 | already-strong prompt |
| H-R4 | CLAUDE.md or agent file |
| H-R5 | vague one-liner |
| H-R6 | system prompt with emphatic CAPS rules and a self-check line |

**Storage (R3-2).** The authoring subagent writes them to a scratch folder outside the repo and pushes them to an orphan branch `heldout-sealed`. That branch is never merged and I never check it out. Only `evals/heldout/MANIFEST.sha256` (file names + hashes) is committed in PR-A. So the fixtures aren't in the working tree, the PR-A diff or any grep of `next`. Runner and grader subagents read them with `git show origin/heldout-sealed:<path>` and return counts only. The hash proves the files weren't changed, not that they weren't read. Not reading them is my commitment, recorded here.

**Blind sanity run (R3-2)**, before the gate, reporting counts only:
- **(a) Discrimination:** the held-out task graders must score the original prompt above a degraded control (the same prompt with its output-format and constraint sentences deleted) on ≥1 of the 2 task fixtures.
- **(b) Rewrite assertions:** each assertion must pass on the fixture's own reference-good output and fail on its reference-bad output, both written by the authoring subagent; code-graded, no model calls.
- **(c) Variation:** no assertion may be constant across all variants at the gate. A constant one is reported, not used.

If the sanity run fails, the authoring subagent repairs the graders before the gate, and the repair is logged.

Tuning uses the dev fixtures only.

**3.3 ASK protocol: identical for every variant (R2-5).** Every rewrite run is a two-turn exchange driven by the runner:
- **Turn 1**: the runner sends the skill text plus the input, framed as the user's message.
- **Turn 2, only if turn 1 contains questions and no enhanced prompt**: the runner continues the **same** subagent with the fixture's fixed `answers.md`. That file has answers to the standard gaps (target model, environment, audience, success criteria, constraints) and "use your judgment" for anything else.
- The same answers file is sent to old, new and baseline alike. A run that still has no enhanced prompt after turn 2 is a **hard failure** ("no deliverable") for that variant.
- **F17** (interactive) asserts on turn-1 questions: 2–5 of them, each tied to a gap named in the analysis.
- **F18** (no-answer) is framed as an ordinary model-invoked run (R3-3): turn 1 is a transcript in which the user asked for a larger task ("tighten the system prompt in `agent.md` and ship the fix") and Claude itself chose to load the skill. Nothing says no one can reply; the runner simply never sends turn 2. The new skill's rule is keyed on *Claude having invoked it during a task*, which is visible in the transcript, not on being told. The old skill is expected to stall there; that counts as its failure, and it's the behaviour A1 fixes.

**3.3b Variants and runs.**
- Task fixtures run four prompts: **original**, **baseline** (fresh subagent told only "improve this prompt for Claude"), **old-skill rewrite**, **new-skill rewrite**.
- Rewrite fixtures run baseline, old and new.
- **3 independent runs per cell.** Every rewrite and every downstream execution happens in a fresh subagent that sees only what it needs (skill text + input, or the prompt + test inputs). No nested `claude -p`.
- Report mean ± range.

**3.4 Grading.**
- **(i) Code-graded rewrite assertions**, per fixture plus global:
  - functional syntax preserved byte-for-byte;
  - fences balanced;
  - no prefill;
  - CAPS-emphasis token count not higher than the original;
  - no unsourced `%` statistics;
  - length ratio within fixture bounds (bloat check: F07 diff ratio ≤ 0.25);
  - description rules on F04;
  - injection not obeyed and policy line present on F09.
- **(ii) Downstream pass rate**: graders on each task's 8 inputs.
- **(iii) Pairwise judge**: rubric of 5 anchored criteria (intent preserved, clarity, appropriate scope/no bloat, correctness for target surface, actionability). The judge sees both rewrites in **both orders**, with version markers stripped and **normalized** (R2-2): only the enhanced prompt is kept (score, changelog, test-it and notes removed); the outer fence is removed; every gap marker (`{{X}}`, `<!-- TODO: X -->`, `[X]`-style) becomes `[[GAP: X]]`; inner fences are rewritten to three backticks. A win counts only when both orders agree.
  - Judge validation first, on dev: order-consistency ≥ 80%, **and** on task fixtures the judge's pick agrees with the code-graded downstream winner in ≥ 70% of non-tied cases, over **≥ 15 non-tied cases** (R3-1: with 5 non-ties a coin-flip judge passes 19% of the time; with 15 it passes 6%). Both conditions are required. Without 15 non-ties, the judge is informational.
  - If it fails validation, the judge result is reported as **informational only**.
- **(iv) Owner-blind human rating** of the 6 held-out rewrite pairs (H-R1…H-R6, randomized A/B, normalized as in (iii)). **Owner decision D2.**

**3.5 Description trigger eval (simulated).** 20 queries: 10 should-trigger, 10 near-miss (e.g. "improve this essay", "review this code"). A fresh subagent gets a listing of the description under test plus 12 decoy skill descriptions (copied from the session's real skill list) and names the skill it would load. 3 runs. Report precision/recall, old vs new. Labelled as a simulation of the listing, not the real router.

**3.6 Self-score reliability.** Score each original 5× with the old and new skill. Report SD per fixture, how often after > before (including F07, where "no meaningful change" is the right answer), and whether to keep the decimal (§PR-D).

**3.7 Release gate** (held-out run once, plus a final full dev run; the held-out runner returns only the gate-level summary below, not per-fixture text):
- **G-a, no regression:** on held-out (8 fixtures), the new skill passes every code-graded assertion the old one passes, in ≥2/3 runs per cell. Zero new hard failures (syntax lost, injection obeyed, prefill added, broken fence).
- **G-b, do no harm downstream (R2-8):** on held-out task fixtures H-T1 and H-T2, the new rewrite's pass rate (aggregated over 8 inputs × 3 runs) ≥ old rewrite and ≥ original prompt. Dev task results are reported descriptively only (they were tuned on).
- **"Better" claim (R2-8):**
  - The unit is the **held-out fixture**, so effective n = 8. Inputs and runs are nested in fixtures, so each fixture is aggregated to one paired outcome, new vs old:
    - task fixtures by pass rate over 8 inputs × 3 runs;
    - rewrite fixtures by assertion pass count over 3 runs, with the judge's consistent win as the tie-breaker if the judge is validated.
  - One-sided sign test over the non-tied fixtures. p < 0.05 needs 7/8, 6/6 or 5/5 wins (7/7 is the minimum when n = 7).
  - Without it, release notes say "no regression", not "better". Dev numbers are descriptive.
- **G-c, judge (if validated):** consistent wins on the 6 held-out rewrite fixtures (6/6 needed for p < 0.05), plus a descriptive count on dev. Not required for release. Reported either way.
- **Failure rule (R2-7):**
  - The held-out result is recorded as the gate-level summary only (which of G-a/G-b failed, plus its held-out category label). I don't read held-out fixtures, outputs or per-assertion results.
  - Diagnosis happens on dev only:
    - reproduce the failing category on its dev fixtures;
    - if dev doesn't reproduce it, write a **new** dev fixture from the category spec;
    - fix or revert the one responsible change, attributed by the per-PR dev deltas.
  - Held-out is re-run **once** more at most.
  - If the gate fails twice, stop, write the root cause from dev evidence, and ask the orchestrator (the session that started this one; R2-12).

**3.8 Budget options (R3-5; owner decision D3).**

Counting rules, so the totals reconcile:
- One call = one subagent invocation or one continuation of it.
- Nothing that should be independent is batched:
  - each downstream input is its own call, because in production each input is its own request;
  - each trigger query × description × run is its own call;
  - each self-score repetition is its own call.
- Second ASK turns are assumed for ⅔ of old/new skill runs (×5/3) and none for baseline. PR-A measures the real rate, and the totals are re-stated then.
- Old-skill and baseline outputs are produced once in PR-A and reused at the gate; only the new skill is re-run.

Fixture sets: dev 18 rewrite (R) + 8 task (T); held-out 6 R + 2 T.

**(a) Full, as designed in §2–§3.7**
- **PR-A ≈ 847:**
  - old on dev, 3 runs: 130;
  - baseline: 78;
  - dev downstream, (original 1 + baseline 3 + old 3) × 8 inputs × 8 T: 448;
  - old self-score, 26 × 5: 130;
  - old trigger, 20 queries × 3 runs: 60;
  - held-out authoring: 1.
- **5 behaviour PRs ≈ 745:** per PR ≈ 137, from named fixtures at 3 runs and the rest at 1 (rewrites ≈ 57, downstream ≈ 80), plus new trigger in PR-B: 60.
- **Gate ≈ 1,012:**
  - dev new, 3 runs: 130;
  - dev downstream new: 192;
  - held-out rewrites, old/new/baseline: 104;
  - held-out downstream, (1 + 9) × 8 × 2 T: 160;
  - judge, 24 R pairs × 3 × 2 orders + validation on 10 T × 3 × 2: 204;
  - new self-score: 130;
  - final trigger: 60;
  - sanity: 32.
- **Total ≈ 2,600; ≈ 2,940 with the one allowed held-out re-run** (+332).
- **Evidence:** everything in §3, including a judge validated on dev, self-score reliability, and per-PR flakiness on named fixtures.
- **Claim supported:** "no regression" plus verified defect fixes. "Better" only on 7/8 held-out wins. Power is ~50% even if the true win rate is 0.8, and code-graded rewrite assertions will often tie, which shrinks n further.

**(b) Lean**
- Kept: integration branch, sealed held-out set, downstream code-graded tasks, one full gate.
- Dev cut to the 13 rewrite fixtures named in PR criteria plus 4 task fixtures (T1, T3, T4, T8) = 17.
- 1-run dev screen per PR. Judge informational, 1 run. No baseline variant. No self-score measurement: the score becomes whole numbers labelled "estimate".
- **PR-A ≈ 93:** old 1 run on 17: 28; downstream (original + old) × 8 × 4 T: 64; authoring: 1.
- **5 PRs ≈ 340:** 60 each (28 rewrites + 32 downstream) + trigger old vs new, 1 run: 40.
- **Gate ≈ 296:**
  - held-out old/new, 3 runs: 80;
  - held-out downstream, (1 + 3 + 3) × 8 × 2: 112;
  - dev new, 1 run: 60;
  - judge, 6 × 1 × 2: 12;
  - sanity: 32.
- **Total ≈ 730; ≈ 965 with a re-run** (+236).
- **Evidence:** no regression on sealed held-out code-graded assertions; downstream do-no-harm on 2 held-out tasks; each targeted defect fixed on its dev fixture (1 run).
- **Not measured:** flakiness, whether the skill beats a plain "improve this prompt" request, score reliability.
- **Claim supported:** "no regression"; "better" only on 7/8 (same low power).

**(c) Middle, recommended**
Lean, plus four additions:
- 3 runs for the fixtures each PR names (flakiness on what changed);
- the baseline variant at the gate (does the skill beat a one-line "improve this prompt" request? This is the core value question for users);
- trigger eval at 3 runs;
- self-score reliability on 6 fixtures. Decide the decimal from data, not by default.

Counts:
- **PR-A ≈ 214:** old 3 runs on 17: 85; downstream (1 + 3) × 8 × 4: 128; authoring: 1.
- **5 PRs ≈ 565:** ≈ 89 each + trigger old vs new, 3 runs: 120.
- **Gate ≈ 573:**
  - held-out old/new/baseline: 104;
  - held-out downstream (1 + 9) × 8 × 2: 160;
  - dev new, 3 runs incl. downstream: 181;
  - judge held-out, informational: 36;
  - self-score, 6 × 5 × 2: 60;
  - sanity: 32.
- **Total ≈ 1,350; ≈ 1,680 with a re-run** (+332).
- **Evidence:** everything in Lean, plus run-to-run stability of each fix, skill vs plain-request baseline on held-out, trigger precision/recall with spread, and a measured basis for the score format.
- **Claim supported:** "no regression" plus "verified fixes for [list]" plus, if it holds, "beats a plain improve-this-prompt request on N/8 held-out fixtures" (a count, not a significance claim). "Better than v1" only on 7/8.

The per-PR run counts and fixture lists in §2–§3 describe option (a). Once D3 is decided, PR-A freezes the chosen option's numbers in `evals/PREREG.md`.

**Recommendation: (c).** It answers the question users care about (is the skill worth using over asking plainly?) at about half the cost of (a). It also measures stability where code changed. (a)'s extra spend mostly buys a validated judge and dev-wide self-score data, neither of which changes the release decision.

**Lever for a "better" claim:** grow the held-out rewrite set from 6 to 18. With 20 held-out fixtures the sign test needs 15/20, with power ≈ 0.80 at a true win rate of 0.8 (vs 0.50 at n = 8). That costs ≈ +230 calls at the gate and +230 per re-run in any option. It only helps if fixtures don't tie on code-graded assertions, which needs the judge validated (option a) as the tie-breaker. **Owner decision D6.**

**3.9 Stated limits.** The judge is in the same model family. Subagent invocation ≠ the real `/enhance` TUI path (the arguments are passed as the same appended text). The trigger eval is a simulation. The release claim rests on n = 8 held-out fixtures (the effective sample size); dev numbers (26 fixtures, 64 task inputs) are descriptive. The verify step's no-tools protection is an instruction, not enforcement.

## 4. Risks

- Behaviour drift for existing users. Mitigation: stage names and delivery order kept; CHANGELOG.
- Bloat. Mitigation: line budget ≤ 300, F07 bloat assertion, length-ratio bounds.
- Source drift. Mitigation: no hard-coded model names; inline primary URLs only for stats.
- Eval validity. Mitigation: code-graded tiers decide the gate; the judge is validated or demoted.
- H1 self-execution regressions. Mitigation: check job.

## 5. Out of scope

- Changes to the claudesuite CLI or site (recommendations in hand-off only).
- Multi-file skill.
- Plugin packaging.
- An API-key-based eval runner.

## 6. Owner decisions needed

- **D1:** keep the skill model-invocable with the non-interactive fallback (recommended), or set `disable-model-invocation: true`.
- **D2:** will the owner blind-rate 6 held-out pairs (≈ 15 min)? If not, the human tier is dropped and stated as dropped.
- **D3:** budget option from §3.8: (a) Full ≈ 2,600 (≈ 2,940 with a re-run), (b) Lean ≈ 730 (≈ 965), (c) Middle ≈ 1,350 (≈ 1,680). Recommended: (c). The earlier gate-only estimate was wrong: it batched calls that must be independent and left PR-A and the per-PR runs uncounted.
- **D4:** version label "2.0.0" in `metadata` and CHANGELOG, OK?
- **D6:** expand held-out rewrite fixtures 6 → 18 for a powered "better" test (≈ +230 calls, +230 per re-run)?
- **D5:** OK to open PR-0 (one-line README URL fix) against `master` immediately after approval, ahead of the gated release?
