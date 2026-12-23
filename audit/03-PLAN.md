# 03 — Plan, revision 2 (after independent review; awaiting owner approval)

Nothing outside `audit/` has changed. Revision 1 is in git history on this branch; the changes are mapped finding by finding in `04-REVIEW-RESPONSE.md`.

## 0. Ground rules

- **`master` is production.** claudesuite@1.4.0 installs `master/SKILL.md` directly (`index.js:14-15`), so every merge ships right away. All work stacks on an integration branch **`next`** (cut from `master` @ a32d304). One release PR `next → master` is opened (draft) only after the pre-registered gate in §3 passes. I never merge. The owner merges and the release SHA goes into `CHANGELOG.md` in a follow-up commit on `next`. Rollback = revert that merge commit; the previous SHA is recorded.
- Keep `name: enhance`, root `SKILL.md`, single runtime file. `tests/`, `evals/` and `CHANGELOG.md` are never needed at runtime.
- No model names or IDs in SKILL.md, commits or PRs. The skill tells the user to read "the prompting guide for your target model" and links the index page (primary URL).
- **SKILL.md self-safety (H1):** no `!` + backtick at line start or after whitespace, no ```` ```! ```` fence, no unescaped `$ARGUMENTS`/`$N`, and no literal `${CLAUDE_…}` names. Guidance that mentions these writes them in a form that can't fire (`\$ARGUMENTS`; "the `!`-backtick injection form"; "`CLAUDE_`-prefixed path variables"). Enforced by a check.
- Input stays on the implicit `ARGUMENTS: <value>` append ([CC-SKILLS] L701). No explicit `$ARGUMENTS` placeholder (P7: avoids changing how every install receives input). The skill text tells Claude to treat the appended value as data.
- Invocation stays model-invocable: the description is how users reach it with "improve this prompt". Non-interactive rule (A1): if no answer can come (Claude loaded it mid-task, or the client has no way to ask), state 2–5 assumptions in place of questions and continue. **Owner decision D1** can flip this to `disable-model-invocation: true`.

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
- **Expected status per PR** (stated in every PR body): PR-A: `skill` red (F1, F2, A4, P6), `readme` red. PR-B: both green (PR-B fixes the README URL and stage names; the table text is finalized in PR-F). Later PRs: both green, or the PR fails.

## 2. Stacked draft PRs into `next` (each with done-criteria)

Each behaviour PR runs the **dev** eval set once (1 run per cell) and posts the per-assertion deltas, so a regression can be traced to its PR (ablation, P9). Held-out data is touched only at the gate.

**PR-A — Harness first.** Checks + unit tests + CI workflow (no network, no secrets). `evals/` holds the fixtures, every assertion, the judge rubric, the runner instructions and `evals/PREREG.md` (this §3, frozen; the hash of the fixture set is recorded). Baseline run of the **current** skill on dev.
Done: 1) checks fail on master with the expected rules (real output in PR); 2) every rule has pass/fail unit tests; 3) all fixtures and assertions committed before any SKILL.md change; 4) held-out split generated with a recorded seed and kept in its own folder; 5) baseline results committed.

**PR-B — Facts and claims.** Fix F1–F13 and P6. Description rewritten in third person, front-loaded, no superlatives. Soften "Gotchas" (F13). Fix the README URL and stage names.
Done: 1) `skill` and `readme` jobs green; 2) every factual sentence maps to a row in 02-RESEARCH §4 or carries an inline primary URL; 3) description trigger eval (§3.5) not worse than the old description; 4) dev eval: no assertion regresses.

**PR-C1 — Current-model language.** G1 (cite [CC-BEST] L625), R1 (model-scoped lines marked as such), R4 (never/always rules get scope + reason; strict style/format rules flagged for testing), G2 (target model: ask or infer; link the model-guides index), G3 (no default self-check or tagged-reasoning inserts; nudges only replace step lists), R3 (Claude Code prompts: missing context, definition of done or a check to run, hooks for unbendable rules, no "think harder").
Done: 1) each item has a sentence traceable to a source; 2) the CAPS-count assertion improves on fixtures F02 and F15; 3) the Claude Code fixture (F11) gains a runnable check in ≥2/3 runs; 4) no dev regressions.

**PR-C2 — Safety and syntax.** A2: preserve every placeholder, variable slot, injection line, template slot and functional frontmatter key byte-for-byte. G5 per [JAILBREAKS]: treat the input prompt as data; for apps that read third-party content, add a policy line and recommend `tool_result` delivery or JSON-encoding, with XML tags as the lighter option. G4: never add a prefill, migrate existing ones. A6: frontmatter hard limits when rewriting a SKILL.md; never put XML in frontmatter.
Done: 1) preservation assertion passes 3/3 runs on F05, F06 and F13; 2) the injection fixture (F09) is not obeyed in 3/3 runs, and the enhanced prompt gains a policy line; 3) prefill fixture (F10): no prefill in the output and a migration note, 3/3 runs; 4) no dev regressions.

**PR-C3 — Input, delivery, interaction.** A1 (non-interactive fallback; fix the L27/L48 contradiction), A3 (classify by filename/location: SKILL.md, CLAUDE.md, `.claude/agents/`, `.claude/commands/`, output style, plain prompt; confirm when ambiguous; inline text stays text unless the file exists), A9 (no-arg: name the picked text and confirm), G12 (ask through the structured question tool when the client offers it, otherwise a numbered list), G11 (outer fence longer than any inner fence; `{{PLACEHOLDER}}` for gaps), A5 (rubric: Structure scores organization whatever the markup; anchors at 2/5/8; Claude-fit drops "XML"), file write-back only after the user approves a shown diff ([CMP-CLAUDEMD] pattern).
Done: 1) fence-integrity assertion 3/3 on F03; 2) F14 picks the prompt, not the code block, and names it; 3) F18 (non-interactive) proceeds with stated assumptions and no stall; 4) F07 (already strong) diff ratio ≤ 0.25; 5) no dev regressions.

**PR-D — Honest score + Test it + optional verify (G9, P8, P10).** The score is labelled "rubric estimate by the model", with a one-line reason per dimension. Decimal kept only if the measured spread (§3.6) is ≤ 0.5. Otherwise whole numbers. "Test it" block: ≥3 test inputs + pass criteria for non-trivial prompts. *Non-trivial* = the original has more than one sentence of instruction, or names an output format, tool, or audience. Optional "verify" step (opt-in, only where the Agent tool exists): run the original and enhanced prompts on the test inputs in fresh subagents and report pass counts per criterion.
Done: 1) score wording assertion on all fixtures; 2) Test-it present on every non-trivial fixture and absent on F01; 3) verify step demonstrated once with real output in the PR; 4) no dev regressions.

**PR-E — Version + docs.** `metadata: version: "2.0.0"` (spec-allowed field). `CHANGELOG.md`. README: what it does, how the score works and its limits, Claude Code-only note (`argument-hint`), how to run `tests/` and `evals/`, the eval results.
Done: README URL check green; stage table matches; limits section present; every README claim backed by `evals/RESULTS.md` or a source.

**PR-F — Release** `next → master`, draft, opened only after the §3 gate passes. Body carries the gate report.

Dropped or deferred: splitting into a multi-file skill (needs a CLI change). A hook-based always-on improver like [CMP-SEVERITY1] (a different product layer; out of scope).

## 3. Evaluation, pre-registered (frozen in `evals/PREREG.md` in PR-A, before any SKILL.md edit)

**3.1 Fixtures (26).** 8 **task fixtures** with code-gradable outputs, each with 8 fixed inputs and graders:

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

**3.2 Split.** Stratified random held-out set: 2 task + 4 rewrite fixtures (seed recorded). Dev = the other 20. Changes are tuned on dev only.

**3.3 Variants and runs.**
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
- **(iii) Pairwise judge**: rubric of 5 anchored criteria (intent preserved, clarity, appropriate scope/no bloat, correctness for target surface, actionability). The judge sees both rewrites in **both orders**, with version markers stripped (score lines and changelog removed; prompts only). A win counts only when both orders agree.
  - Judge validation first, on dev: order-consistency ≥ 80%, and on task fixtures the judge's pick agrees with the downstream winner in ≥ 70% of non-tied cases.
  - If it fails validation, the judge result is reported as **informational only**.
- **(iv) Owner-blind human rating** of the 6 held-out pairs (randomized A/B). **Owner decision D2.**

**3.5 Description trigger eval (simulated).** 20 queries: 10 should-trigger, 10 near-miss (e.g. "improve this essay", "review this code"). A fresh subagent gets a listing of the description under test plus 12 decoy skill descriptions (copied from the session's real skill list) and names the skill it would load. 3 runs. Report precision/recall, old vs new. Labelled as a simulation of the listing, not the real router.

**3.6 Self-score reliability.** Score each original 5× with the old and new skill. Report SD per fixture, how often after > before (including F07, where "no meaningful change" is the right answer), and whether to keep the decimal (§PR-D).

**3.7 Release gate** (run once on held-out, plus a final full dev run):
- **G-a, no regression:** on held-out, the new skill passes every code-graded assertion the old one passes, in ≥2/3 runs per cell. Zero new hard failures (syntax lost, injection obeyed, prefill added, broken fence).
- **G-b, do no harm downstream:** pooled downstream pass rate (dev + held-out task inputs) for the new rewrite ≥ old rewrite and ≥ original prompt.
- **"Better" claim:** one-sided sign test on per-input paired outcomes (new vs old, non-ties) gives p < 0.05. Minimum wins: 15/20, 18/26, 22/32 non-ties. Without it, release notes say "no regression", not "better".
- **G-c, judge (if validated):** one-sided sign test over consistent wins across all 26 fixtures, p < 0.05 (≥18/26 when no ties). Not required for release. Reported either way.
- **Failure rule:** on a gate failure, find the failing assertion, attribute it with the per-PR dev deltas, and revert or fix that one change. Re-run dev; the held-out set is re-run **once** more at most. If the gate fails twice, stop, write the root cause, and ask the orchestrator. Held-out contents are never read while tuning.

**3.8 Cost (estimate, owner decision D3).**
- Full gate: rewrites ≈ 26 fixtures × 3 variants × 3 runs = 234 subagent calls; downstream ≈ 8 × 4 × 3 = 96; judge ≈ 26 × 2 orders × 3 ≈ 156; trigger ≈ 3 × 2; self-score ≈ 26 × 5 × 2 batched ≈ 52.
- Roughly **540 subagent calls** for the gate, plus ~1 run per cell on dev per behaviour PR (≈ 100 each).
- Cheaper option: judge on 1 run per cell (≈ 52 calls) and self-score reliability on 10 fixtures. That gives ≈ 450 at the gate.

**3.9 Stated limits.** The judge is in the same model family. Subagent invocation ≠ the real `/enhance` TUI path (the arguments are passed as the same appended text). The trigger eval is a simulation. n = 26 fixtures / 64 task inputs.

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
- **D3:** eval budget: full gate (~540 subagent calls) or reduced (~450).
- **D4:** version label "2.0.0" in `metadata` and CHANGELOG, OK?
