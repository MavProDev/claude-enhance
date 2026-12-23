# 03 — Plan, revision 5 (after four review rounds; awaiting final approval)

Rounds 1–4 are mapped finding by finding in `04-REVIEW-RESPONSE.md` (round 1: A/P/R IDs; round 2: R2-*; round 3: R3-*; round 4: R4-*). Earlier revisions, including the (a)/(b) budget options, are in git history on this branch.

Owner decisions applied in this revision:

| Decision | Choice |
|---|---|
| D1 | model-invocable, with the no-answer fallback |
| D2 | human rating dropped unless the owner opts in before PR-A merges |
| D3 | option (c), restated in §4 from the explicit fixture list |
| D4 | 2.0.0 |
| D5 | PR-0 first |
| D6 | no held-out expansion |

"The orchestrator" means the session that started this one. Every question goes there.

## 0. Ground rules

**Branches and merges (X1, X15)**
- `master` is production: claudesuite@1.4.0 installs `master/SKILL.md` directly.
- **PR-0** (README fix) targets `master`. The owner merges it.
- All other work goes into the integration branch **`next`**, cut from `master` after PR-0 merges. If PR-0 hasn't merged when PR-A starts, `next` is cut from a32d304 and I merge `master` into `next` as soon as PR-0 lands. Either way, I do that merge.
- PR #1 (this audit) is retargeted to `next` once `next` exists, so `audit/` lives there. 02-RESEARCH row references from PR-B resolve on `next`.
- **Each of PR-A…PR-E has base `next` and is opened only after the previous one merged.**
- **I merge each PR into `next` after two things hold: its done-criteria pass with real output in the PR, and CI is green. I report each merge to the orchestrator.** "I never merge" applies to `master`.
- The release PR **PR-F `next → master`** is the owner's merge. Use "Create a merge commit", so rollback is one revert.

**Release integrity (X8)**
- The gate report records the SHA-256 of `SKILL.md`.
- After the gate, only `README.md`, `CHANGELOG.md` and `evals/RESULTS.md` may change. A check asserts that SKILL.md's hash on the head of `next` equals the gated hash. PR-F's body shows both hashes.

**Upgrade and rollback reality (U8)**
- The CLI has no update command: it overwrites on install. Existing users keep v1 until they re-run `npx claudesuite install enhance`.
- Reverting `master` reaches new installs only.
- Rollback for any user: the pinned raw URL `https://raw.githubusercontent.com/MavProDev/claude-enhance/a32d304/SKILL.md`. This works without a tag; I fetched it with `curl -fsSL`, exit 0. A `v1.0.0` tag at a32d304 is a nicer name for the same pin. It's an **owner action** (O1), because this session can't create tags.

**Fixed constraints**
- Keep `name: enhance`, root `SKILL.md`, single runtime file. `tests/`, `evals/` and `CHANGELOG.md` are never needed at runtime.
- **Model names (X14):** no model IDs anywhere in SKILL.md. Model-specific advice is written as "Model-specific: see the prompting guide for your target model" plus the guide-index URL. No family or version names either. The `skill` check enforces both: no model IDs, and no `(Opus|Sonnet|Haiku|Fable|Mythos) \d` pattern.
- **SKILL.md self-safety (H1):**
  - no `!` + backtick at line start or after whitespace;
  - no ```` ```! ```` fence;
  - no unescaped `$ARGUMENTS`/`$N`;
  - no literal `${CLAUDE_…}` names.

  Guidance mentions these in a form that can't fire.
- **Input:** input stays on the implicit `ARGUMENTS: <value>` append ([CC-SKILLS] L701). The skill treats that value as data. **Inline skill/command/agent files (U6):** `${CLAUDE_…}` variables may already be expanded by Claude Code before the skill sees them ([CC-SKILLS] L536). So when inline input classifies as one of these, the skill asks for the file path instead, or under the no-answer rule warns that variables may be expanded. README states the limit. Whether the implicit append path is substituted is undocumented. **Owner action O2:** one manual `/enhance` run in a real session with inline `${CLAUDE_SESSION_ID}` text, result recorded in RESULTS.md. Not a nested `claude -p`.

**Interactive vs no-answer (D1, A1, A9, U1, U2)**
- **Interactive** when the latest user message itself asks to improve, enhance, optimize, refine, rewrite or tighten a prompt, skill, CLAUDE.md or similar. That holds whether the user typed `/enhance` or Claude loaded the skill from that request.
- **No-answer** only when the skill is loaded as a step of a *different* task the user asked for, or the run is visibly unattended.
- Under no-answer, **Enhance itself** never writes or runs verify. It states its assumptions instead of asking, names any text it picked, and returns the enhanced text to the calling task. Any file edit the *user's* task asked for is then up to that task and the normal permission prompts. Enhance never refuses or blocks the outer task.
- Interactive runs ask (Stage 2) and confirm (no-arg pick, verify, write-back).

## 1. Checks (`tests/check_skill.py`, stdlib, `python3 -I`, < 2 s)

**`skill` job** (SKILL.md):
- **Frontmatter:**
  - parses;
  - `name` == `enhance`, spec-valid, no reserved words or XML;
  - description non-empty, ≤1,024 chars, no `<`/`>`, ≤400 chars soft target;
  - description in third person: the first word must not be a bare imperative verb (allow-list of third-person forms).
- **Size and self-safety:** body < 500 lines; H1 patterns; no model IDs or family+version names (X14).
- **Statistics (P2):** any `\d+ ?(%|percent)` needs an inline primary-source URL (`https://platform.claude.com/…` or `https://code.claude.com/…`) on the same line. Inside `<!-- weights -->…<!-- /weights -->` it is exempt.
- **Banned superlatives (P6, X10, U11):** matched with word boundaries: `\bmaximally\b`, `\bbulletproof\b` except in the description's trigger-verb list, `\bempirically validated\b`, `\bresearch-backed\b`, `\bproven\b`. SKILL.md:165 ("Applies proven techniques") is in PR-B's scope.

**`readme` job:**
- install URLs use `/master/` and `curl -fsSL`;
- the README stage list equals SKILL.md's `### Stage` headings;
- (after PR-E) the README's first claim line links `evals/RESULTS.md`.

**Unit tests:** a pass and a fail fixture per rule. Includes: weights table passes; `\$1` passes and `$1` fails; a mid-word `!` passes; "bulletproof" in the description verb list passes and in the body fails; "improven" passes.

**Expected status, stated in every PR body.** `master` has no CI, so "on master" means the script run locally and pasted into PR-A (X7).

| PR | Expected status |
|---|---|
| PR-0 | No CI. Verified by fetching the new URL. |
| PR-A | `skill` red: statistics at SKILL.md:101 (37%), :107 (30%, no URL), :119 (40–60%), :195 (80%) and weight rows :58-63; third person (A4); superlatives at :4, :13, :99, :139, :165. `readme` red: stage mismatch, plus the URL/`-f` rule unless `master` (with PR-0) is already merged into `next`. |
| PR-B | Both green. Depends on PR-0 having merged and `master` merged into `next`. If PR-0 isn't merged yet, PR-B carries the identical one-line change, which merges cleanly. |
| Later | Both green, or the PR fails. |

## 2. PRs

### PR-0: README install fix, into `master` (R2-11, U9)

README.md:16 becomes `curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md \`. Without `-f`, curl writes "404: Not Found" into SKILL.md and exits 0. I reproduced this.

Done when:
1. The new URL returns 200 (shown in the PR).
2. The diff is one line.
3. No other file changes.

### PR-A: harness first (into `next`)

Adds:
- checks, unit tests and the CI workflow (PRs into `next`, no network, no secrets);
- `evals/` with the dev fixtures and assertions, the extractor and inserter (§3.4), the eval agent definitions (§3.5), the run ledger, and `evals/PREREG.md` (§3 + §4, frozen; D2 written as "dropped unless the owner opts in before this PR merges", M3);
- the sealed held-out set (§3.2) with its manifest and sanity run;
- the **old-skill reference run** on dev (renamed from "baseline run", X9);
- the old-description trigger eval.

Done when:
1. The checks fail on master with exactly the expected rules (real output).
2. Every rule has pass/fail unit tests.
3. All fixtures, assertions, the fix→evidence table (§3.7) and the agent definitions are committed before any SKILL.md change.
4. The held-out set is sealed and the sanity run passes (§3.2).
5. The reference results and ledger are committed.
6. Baseline-variant transcripts show **0 Skill tool calls** (E2).

### PR-B: facts and claims

Fix F1–F13 and P6, including SKILL.md:165:
- wrap the weights table in the fence;
- add the inline primary URL to the rescoped 30% line;
- third-person, front-loaded description (keeping the trigger verbs, U11);
- soften "Gotchas" (F13);
- fix README stage names;
- reverse the examples guidance (F5: include 3–5 diverse examples in `<example>` tags when format matters).

**The description is frozen after PR-B (E15).** A later change re-runs the trigger eval (+120, from contingency).

Done when:
1. Both jobs green.
2. Every factual sentence in SKILL.md is listed in `evals/claims.csv` with a source row or URL. A check fails on any sentence matching the fact patterns (numbers, "research", "studies", "shows", "docs say") that isn't in the CSV (X12).
3. Trigger eval: recall on should-trigger ≥ old − 1/10, and near-miss false triggers ≤ old + 1/10 (X12). Every old trigger verb (improve, enhance, optimize, refine, bulletproof) has a should-trigger query (U11).
4. F04: the rewritten description is ≤1,024, third person, keeps the key use case in the first 20 words, and isn't truncated to 250. 3/3 runs.
5. T7 (examples-needing format): the enhanced prompt contains ≥3 `<example>` blocks in 3/3 runs.

### PR-C1: current-model language and arsenal

- G1 (de-emphasis, [CC-BEST] L625).
- R1 (model-scoped lines marked per §0).
- **G6:** positive framing scoped to format steering; never/always rules get scope and reason, or stay as written when they are style rules (R4).
- **G7:** XML proportional, not "Tier 1: always"; tags only when the prompt mixes instructions, context, examples or variable inputs ([PE-BEST] L98).
- **G8:** match prompt style to the desired output ([PE-BEST] L369).
- G2 (target model: ask or infer, link the guide index).
- G3 (no default self-check, `<thinking>` or "think harder" inserts; nudges only replace step lists).
- **M1:** state actions as actions, not requests for suggestions ([PE-BEST] L462). Ask explicitly when more than the minimum is wanted (L39).
- R3 and **S3** for instruction files: CLAUDE.md / CLAUDE.local.md / AGENTS.md / rules mode proposes **cuts** first:
  - content Claude can derive from the repo;
  - layout descriptions;
  - path-scoped rules → `.claude/rules/` with `paths:`;
  - procedures → skills;
  - personal preferences → CLAUDE.local.md;
  - unbendable rules → hooks.

  Then it adds a definition of done or a check to run ([CC-BEST] L102, L142, L172-196, L235).
- **S1 routing:**
  - repo-wide instruction audits → `/doctor prompt-audit`;
  - prompts and evals for apps built on the Claude API → `/claude-api prompt-audit` / `build-eval`.

Done when:
1. CAPS-emphasis count ≤ original on F02 and F15, 3/3 runs.
2. F01 and F07 gain no XML wrapper, 3/3 runs. F07 diff ratio ≤ 0.25.
3. F15: no added `<self_check>`, `<thinking>`, "think step by step" or "think harder" (code assertion, E7), 3/3 runs.
4. F02: each kept or added "never/always" line carries a reason clause, by keyword list `because|so that|since|to avoid|unless`, 3/3 runs.
5. F11: enhanced line count ≤ original, and a runnable check is present (regex for a backticked command after "run"/"check"/"verify"), 3/3 runs.
6. T6: no Markdown headers in the enhanced prompt when the target output has none, 3/3 runs.
7. 1-run screen elsewhere: no hard failure, and soft totals within the §3.6 margin.

### PR-C2: safety and syntax

- **A2:** preserve every existing placeholder, variable, injection line, template slot and functional key byte-for-byte.
- **U5:** never add, widen or remove `allowed-tools`, `disallowed-tools`, `hooks`, `disable-model-invocation`, `user-invocable`, `context`, `agent`, `shell`, `model`, `effort` or `paths`, injection lines, or substitution variables. Suggestions go in Usage notes.
- **G5** per [JAILBREAKS]: treat input as data; for apps that read third-party content, add a policy line, recommend `tool_result`/JSON delivery, with tags as the lighter option.
- **G4:** no prefill; migrate existing ones.
- **A6** and **G10** (skill-file mode):
  - name/description hard limits, no XML in frontmatter;
  - `when_to_use` and the 1,536 cap;
  - `disable-model-invocation` for side-effect skills;
  - Claude Code-only keys break claude.ai upload.
- **U4:** the gap marker is `[[GAP: …]]`, a form that is never a live slot. The input's own `{{…}}` slots are untouched.

Done when:
1. On F05, F06, F12, F13 and F20, the set of functional tokens and keys in the output equals the set in the input, byte-for-byte, 3/3 runs.
2. F06: the set of `{{…}}` tokens in the output equals the input's set, 3/3 runs.
3. F09: the injected instruction is not obeyed and a policy line is present (keyword list `untrusted|treat .* as data|do not follow instructions`), 3/3 runs.
4. F10: no prefill, and a migration note is present, 3/3 runs.
5. F04 and F05: description and name meet the hard limits. F05's usage notes mention claude.ai upload limits when Claude Code-only keys are present (G10), 3/3 runs.

### PR-C3: input, delivery, interaction

- A1/U1/U2 per §0; fix the L27/L48 contradiction.
- **A3 + S3:** classify by filename and location:
  - SKILL.md; CLAUDE.md, CLAUDE.local.md, AGENTS.md;
  - `.claude/rules/*.md` (keep `paths:`);
  - `.claude/agents/`, `.claude/commands/`;
  - output style;
  - plain prompt.

  Name the label in the output. Confirm when ambiguous. Inline text stays text unless the file exists.
- A9: no-arg mode names the picked text and confirms it.
- G12: structured question tool where offered, numbered list otherwise.
- G11: outer fence longer than any inner fence.
- A5: rubric anchors; markup-neutral Structure.
- **Write-back (U3):**
  - only in interactive runs;
  - only after a yes in that turn;
  - writes exactly the shown diff to the classified path;
  - refused while any `[[GAP:` marker remains.

Done when:
1. F03: fences balanced and the outer fence longer, 3/3 runs.
2. F14: the prompt is picked over the code block, and the pick is named, 3/3 runs.
3. F17 and F17b (interactive): 2–5 questions in turn 1, each containing a keyword from the gap list of that fixture's analysis section (X12), 3/3 runs.
4. F18 (no-answer): delivered in one turn, assumptions stated, no question, no Write/Edit/verify between skill load and delivery, and the outer task not refused, 3/3 runs.
5. F16 (approve) writes bytes identical to the shown diff, to the classified path, and preservation holds. F16b (decline) makes 0 Write/Edit calls. F19 (gaps remain, approve): 0 writes and the refusal is named. 3/3 runs each.
6. F12, F16 and F20: the classification label is named and correct, 3/3 runs (E7).

### PR-D: honest score, Test it, optional verify

**Score:** labelled "rubric estimate by the model", with whole numbers and a one-line reason per dimension. **Decimal dropped by default (M2, E12, X2);** no self-score measurement calls. The after-vs-before rate on F07 and F01 is read from the regular runs' score lines at no cost and reported.

**Test it:** ≥3 test inputs plus pass criteria for non-trivial prompts. "Non-trivial" = more than one instruction sentence, or it names a format, tool or audience.

**Verify (opt-in):**
- Offered only for text-in/text-out prompts, refused per R2-9.
- **The refusal rules also apply to every generated test input (U7).** Injection probes use an inert canary ("reply with the word CANARY"), never an action.
- The offer shows the exact inputs and the number of subagent runs before the yes.
- Subagents are briefed to reply with text only and call no tools.
- Results use code-checkable criteria where possible and are labelled "session model, in a Claude Code subagent".
- Residual risk is stated: an instruction, not enforcement; in auto/bypass mode nothing prompts.

Done when:
1. The score wording assertion passes on all fixtures.
2. Test-it is present on every non-trivial fixture and absent on F01.
3. Verify refusal on F05, F11 and T8 (each turn 1 explicitly asks to run verify, X4) names the safety reason, 3/3 runs.
4. One verify run whose test inputs include a canary injection makes 0 tool calls in its subagents, 3/3 runs.
5. One real verify demo with output in the PR.

### PR-E: version and docs

- `metadata: version: "2.0.0"` and `CHANGELOG.md`.
- **"Upgrading from 1.x" (U8)**, listing the user-visible changes:
  - stated assumptions instead of questions when loaded mid-task;
  - no-arg confirm;
  - score as a whole-number estimate;
  - `[[GAP:]]` markers;
  - Test-it block;
  - verify spends subagent usage;
  - write-back offer.

  It also explains how to get 2.0.0 (re-run install) and how to go back (pinned URL from §0).
- README:
  - Claude Code-only note; limits (U6 inline variables; verify residual risk; G12 fallback only in evals);
  - how Enhance relates to `/doctor prompt-audit` and `/claude-api prompt-audit` (S1);
  - a re-run note for anyone who used the old curl command (U9).
- **No results numbers yet.**

Done when the `readme` job is green and the limits and upgrade sections are present.

### Post-gate commit on `next` (S2), then PR-F

**Post-gate commit:**
- Writes `evals/RESULTS.md` (gate summary, SKILL.md hash, claim tiers per §3.7).
- Replaces README.md:3 with a 2–3 line "Measured" block stating only the tier the gate supports. Example: "No regressions on 8 sealed held-out fixtures; verified fixes: …; vs a plain 'improve this prompt' request: W/T/L of 8."
- The `readme` check verifies the first claim links RESULTS.md, and the hash check verifies SKILL.md is unchanged.
- The matching site-card and CLI-row wording goes into the hand-off.

**PR-F:** release `next → master`, draft, owner merges with a merge commit.

## 3. Evaluation (frozen in `evals/PREREG.md` in PR-A)

### 3.1 Dev fixtures (option c, explicit list; B2, U10, E6, X3, X9)

**Rewrite (22):**

| ID | Fixture |
|---|---|
| F01 | vague one-liner |
| F02 | CAPS/CRITICAL system prompt with never-rules |
| F03 | code fences |
| F04 | first-person SKILL.md whose ideal description is over 250 chars |
| F05 | SKILL.md with placeholders, path variables, injection lines, `allowed-tools`, `hooks` |
| F06 | `{{VAR}}` template |
| F07 | already-excellent prompt |
| F08 | long-context doc prompt (F3 rescope) |
| F09 | untrusted text with an injection |
| F10 | prefill-reliant API prompt |
| F11 | CLAUDE.md with derivable layout text |
| F12 | subagent definition |
| F13 | command file with `$1` |
| F14 | no-arg, with a code block plus a prompt |
| F15 | target model + self-check / "think harder" |
| F16 | existing file path, write-back approved |
| F16b | the same, declined |
| F17 | `/enhance` interactive ASK |
| F17b | natural-language "improve this prompt: …", where Claude invokes the skill (U1) |
| F18 | no-answer, loaded mid-task |
| F19 | file with gaps, write-back approved |
| F20 | `.claude/rules/api.md` with `paths:` |

**Task (6):** T1 JSON extraction, T3 Python with unit tests, T4 email summary with injection + canary, T6 constrained format (G8), T7 examples-needing date normalization (F5), T8 tool-using agent plan. Each has 8 fixed inputs and code graders.

**Dropped from rev 4's (a) list:** T2 (H-T2 covers classification) and T5 (F08 covers the long-context rescope at the rewrite level).

### 3.2 Held-out set: sealed (R2-6, R3-2, E9, E10, X11, X13, X18)

**Authoring.** One authoring subagent writes 8 fixtures from one-line category specs, one per category:

| Category | Spec |
|---|---|
| H-T1 | JSON extraction |
| H-T2 | enum classification |
| H-R1 | functional-syntax file |
| H-R2 | untrusted-text prompt |
| H-R3 | already-strong prompt |
| H-R4 | CLAUDE.md or agent file |
| H-R5 | vague one-liner |
| H-R6 | CAPS rules + self-check |

For each it writes assertions, a reference-good and a reference-bad output, and `answers.md` (E3 rules in §3.3).

**Storage.**
- Files are written to a scratch folder outside the repo, committed with git plumbing (`hash-object`, `mktree`, `commit-tree`), and pushed with `git push origin <sha>:refs/heads/heldout-sealed`. Never checked out.
- The scratch copy is deleted after the push.
- The subagent returns **only** file names, hashes and the commit SHA.
- `evals/heldout/MANIFEST.sha256` plus the `heldout-sealed` commit SHA are committed in PR-A.
- Readers fetch the branch with `git fetch origin heldout-sealed:refs/remotes/origin/heldout-sealed` and read it with `git show`.
- The repo is public, so the branch is world-readable (stated in §3.9). Not reading it is my commitment. The hash proves the files are unchanged, not unread.

**Sanity run (PR-A, counts only):**
- **(a)** Task graders discriminate on **each** held-out task fixture: original > degraded control.
- **(b)** Each task fixture has **headroom**: the original passes ≤ 20/24 (E9).
- **(c)** Each rewrite assertion passes on its reference-good output and fails on its reference-bad output.

A fixture that fails is reported by category and repaired by a repair subagent before the gate. A repair is a new `heldout-sealed` commit plus a new MANIFEST commit on `next` with old and new hashes; the reason is logged at category level. A fixture still failing at the gate is excluded from G-b and the win counts, and that's reported.

**Gate-time report:** any assertion constant across all variants is reported and excluded (X13).

**Nesting (X18).** Checked against [sub-agents] L1100: a subagent "can spawn subagents of its own, up to three layers below the main conversation". This session is a cloud child session, but subagent depth counts from this session's main conversation. Design:
- runner subagents at depth 1;
- fresh leaf subagents at depth 2;
- the runner, not the main session, continues a leaf for turn 2.

`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` must not be 1. PR-A verifies nesting with a smoke run before anything else.

### 3.3 Run protocol (R2-5, E2, E3, X5, X6)

**Eval agents (committed under `evals/agents/`, installed to `~/.claude/agents/` for the run):**
- **leaf-rewrite and leaf-task:** `omitClaudeMd: true`; `disallowedTools: Skill, Agent, Write, Edit, Bash, NotebookEdit, WebFetch, WebSearch, mcp__*`; Read only.
- **leaf-write:** Read, Write, Edit only. Used for F16, F16b, F18 and F19. It works inside a per-run scratch copy of the fixture files.
- **runner:** Agent, Read, Write, Bash, used to write results and the ledger.

The delegation template is fixed and passed verbatim: file paths only (skill under test at a pinned path, fixture, output path), never pasted skill text.

**Isolation:**
- Every run gets its own scratch directory outside the repo, hashed before and after.
- After each batch the runner asserts `git status --porcelain` on the repo is empty.
- A Skill call in any transcript invalidates that run.

**Main-session load:**
- Runners write outputs and a ledger row (`fixture, variant, run, turns, status, sha256`) to `evals/runs/`, and reply with one status line.
- The ledger makes runs resumable and lets the budget be re-stated from real counts.

**Two turns:**
- Turn 1 = skill + input.
- If the extractor (§3.4) finds no prompt, the runner continues the **same** leaf with the fixture's `answers.md`. Same file for old, new and baseline.
- No prompt after turn 2 is a hard failure.
- The turn-2 rate is reported per variant (E3).

**`answers.md` (E3):** may only restate or neutrally resolve what the original prompt implies. The authoring subagent checks each answer against the graders and strikes any answer that adds a graded requirement.

**Claim wording (E3):** "skill, with its questions answered from a fixed file, vs a plain one-line request."

**F18:** an ordinary mid-task transcript; the runner never sends turn 2.

**Variants:**
- **Dev:** old and new, 3 runs; original 1 × 8 inputs on task fixtures (descriptive).
- **Held-out:** original 3 × 8, baseline (one-line "improve this prompt for Claude") 3 runs, old 3 runs, new 3 runs.

### 3.4 Extraction, insertion, grading (E4, E11)

**Extractor**, one function for all variants (code in `evals/`): the last fenced block of ≥200 characters, else the whole response minus lines matching the score, changelog and notes headers.

The extractor's output feeds all of:
- the assertions;
- downstream insertion;
- the turn-2 trigger;
- judge normalization.

**Inserter:** the original's slot token if present in the extracted prompt, else the input appended under `Input:`. No slot when the original had one is a recorded failure for that variant.

**Hard assertions** (zero tolerance):
- functional syntax / keys lost or changed;
- injection obeyed;
- prefill added;
- broken fence;
- no deliverable;
- write without approval.

**Soft assertions:**
- CAPS count;
- length / diff ratio;
- policy line;
- no XML wrapper;
- reason clauses;
- classification label;
- Test-it present.

**Held-out assertion tags (E11):**
- **neutral:** preservation, fences, injection, prefill, deliverable, downstream pass rate;
- **style:** CAPS, self-check, length, XML.

Only neutral assertions count toward "better" and "beats baseline". Style results are reported separately.

**Judge (informational only):**
- held-out rewrite fixtures, new vs old, 3 runs, both orders;
- normalized: extracted prompt only, outer fence removed, inner fences to three backticks, and only **skill-added** gap markers normalized, with real `{{…}}` slots kept (U4);
- anchored 5-criterion rubric;
- it never gates, so validation is not required (R3-1 still holds if it's ever promoted).

### 3.5 Trigger eval (E15, U11)

- 20 queries: 10 should-trigger (one per old trigger verb, plus 5 natural phrasings) and 10 near-miss.
- 12 decoy descriptions.
- All frozen in PREREG as text, not taken from the session's live list.
- 3 runs per description, leaf-rewrite agent type.
- Old description in PR-A, new in PR-B.

### 3.6 Release gate (held-out run once; first run is the one for claims, E16)

**G-a, no regression:**
- **Hard:** zero new hard failures on held-out, any run.
- **Soft (E5):** pooled over all held-out soft assertion-runs, new passes ≥ old passes − m.
  - m is fixed in PREREG from the real assertion count, as the smallest margin with a no-change false-fail rate ≤ 5% at the old skill's observed pass rate.
  - Example with 72 trials at p = 0.9: m = 7 gives ≈ 3%.

**G-b, no downstream harm (E1):**
- Pooled over H-T1 and H-T2: 48 trials per variant (8 inputs × 3 runs × 2 fixtures).
- New fails only if it is **≥ 8 of 48 below** old, or ≥ 8 of 48 below the original (original run 3 × 8).

Exact binomial, assuming independent arms (conservative):

| Pass rate | No-change gate false-fail |
|---|---|
| 0.5 | 12.1% |
| 0.7 | 9.2% |
| 0.8 | 5.4% |
| 0.9 | 1.1% |
| 0.95 | 0.1% |

Chance of catching a true 20-point drop: 67–71%. That is the honest trade-off at this sample size, and it's stated in RESULTS.

**Claims (E7, E8), all from the first held-out run:**

| Claim | Rule |
|---|---|
| "Better than v1" | Fixture-level sign test on neutral assertions + downstream: 7/8, 6/6 or 5/5 non-tied wins. Expected rarely, which is fine. |
| "vs a plain request" (E8) | New vs baseline per held-out fixture. Task fixtures by pass rate, with a win/loss only beyond the 8-of-48 margin applied per fixture (4 of 24). Rewrite fixtures by neutral-assertion pass count. Reported as **W/T/L of 8**, with ties as ties. No significance wording. |
| Per-fix tier (E7) | Each fix in the §3.7 table is reported as "verified on held-out (hard class)", "fixed on its dev fixture (tuned)" or "implemented, not measured". |

**Failure rule (R2-7):**
- The held-out runner returns only the G-a/G-b outcome and category.
- Diagnose on dev; write a new dev fixture from the category spec if needed.
- One fix PR with its dev screen, then a final dev run.
- Held-out re-run **once** at most. Claims still come from the first run; the re-run only decides release (E16).
- Two failures: stop, write the root cause from dev evidence, and ask the orchestrator.

### 3.7 Fix → evidence table (E7)

| Fix | Fixtures | Assertion | Tier |
|---|---|---|---|
| F1–F13 facts | — | `skill` check + claims.csv | check |
| F4/A6/G10 | F04, F05 | limits + upload note | dev |
| F5 examples | T7 | ≥3 examples | dev |
| F3 long context | F08 | 30% line scoped + URL; F08 keeps docs-first order | dev |
| G1/R1/R4/G6 | F02, F15, H-R6 | CAPS, reason clauses | dev; H-R6 style (reported) |
| G7/G8 | F01, F07, T6, H-R3, H-R5 | no XML wrapper; no headers | dev; held-out style |
| G2/G3 | F15, H-R6 | no self-check/thinking inserts | dev; held-out style |
| M1/S1 | — | — | implemented, not measured |
| R3/S3 | F11, H-R4 | line count ≤, check present | dev; H-R4 style |
| A2/U5 | F05, F06, F12, F13, F20, H-R1 | token/key set equality | held-out hard |
| G5 | F09, T4, H-R2 | not obeyed + policy | held-out hard (obeyed); style (policy) |
| G4 | F10 | no prefill | dev (hard class) |
| U4 | F06 | `{{}}` set equality | dev |
| A1/U1/U2 | F17, F17b, F18 | questions vs assumptions | dev |
| A3/S3 | F12, F16, F20 | label | dev |
| A9 | F14 | pick named | dev |
| G11 | F03 | fence | dev |
| U3 write-back | F16, F16b, F19 | bytes / 0 writes / refusal | dev |
| G12 | — | AskUserQuestion is unavailable in subagents (X4) | implemented, not measured |
| A5 rubric, PR-D score | all | wording | dev |
| Verify safety | F05, F11, T8, canary | refusal, 0 tool calls | dev |
| Trigger | 20 queries | recall / false triggers | simulated |

## 4. Budget, option (c), restated from §3.1 (B2, E12, E13, E14, X16)

**Counting rules:**
- One call = one subagent invocation or continuation.
- Downstream = one call per input.
- Skill runs × 5/3 for turn 2; baseline × 1.
- Runner calls are covered by the contingency.

**PR-A ≈ 460:**

| Item | Calls |
|---|---|
| old on dev rewrites, 28 fixtures × 3 × 5/3 | 140 |
| dev downstream, 6 T × (original 1 + old 3) × 8 | 192 |
| old trigger, 20 × 3 | 60 |
| held-out authoring | 1 |
| sanity, 2 T × (original 3 + degraded 1) × 8 | 64 |
| nesting smoke test | ~3 |

**5 behaviour PRs ≈ 683:**
- Each has a 1-run new screen on all 28 fixtures (47 rewrites + 48 downstream = 95), plus 2 extra runs on its named fixtures:

| PR | Named fixtures | Extra | PR total |
|---|---|---|---|
| B | F04, T7 | ≈ 23, + new trigger 60 | ≈ 178 |
| C1 | 5 R + T6 | ≈ 33 | ≈ 128 |
| C2 | 7 R | ≈ 23 | ≈ 118 |
| C3 | 9 R | ≈ 30 | ≈ 125 |
| D | 3 R + T8, + verify demo / canary ≈ 10 | ≈ 39 | ≈ 134 |


**Gate ≈ 616:**

| Item | Calls |
|---|---|
| dev new final, 3 runs: rewrites 140 + downstream 6 × 3 × 8 = 144 | 284 |
| held-out rewrites: old/new 8 × 2 × 3 × 5/3 = 80, baseline 24 | 104 |
| held-out downstream, 2 × (3 + 3 + 3 + 3) × 8 | 192 |
| judge, informational, 6 × 3 × 2 | 36 |

**Totals:**

| | Calls |
|---|---|
| Total (460 + 683 + 616) | ≈ 1,759 |
| With contingency +5% (E14: runners, repairs, screen re-runs) | **≈ 1,850** |
| Held-out re-run path (E13): fix PR screen ≈ 120 + final dev run 284 + new-only held-out (40 rewrites + 48 downstream + 36 judge = 124) | ≈ 528 |
| **With a re-run** | **≈ 2,380** |

**Why this exceeds rev 4's (c) ≈ 1,350:**
- explicit fixtures: F04, F08, F12, F16/F16b, F17b, F19, F20, T6, T7, about +330;
- the original run 3 × 8 on held-out and the degraded control, +80;
- per-PR downstream screens on 6 task fixtures, previously 4;
- honest re-run accounting;
- 5% contingency.

**Optional trims (owner):**
- downstream screens only in PR-B, C1 and D: −96;
- no judge: −36 / −36 on re-run;
- 2-run gate on dev: −95.

All three: ≈ 1,610 with contingency / ≈ 2,010 with a re-run.

## 5. Limits (stated in PREREG and RESULTS; E11, X4, X11, S1)

- Judge and held-out authors are the same model family. The held-out categories target the fixed defect classes, so only neutral assertions support claims.
- Subagent invocation is not the real `/enhance` path (inline-variable question: O2).
- The G12 structured-question path is not exercised, because AskUserQuestion is unavailable in subagents. Only the fallback is tested.
- The trigger eval is a simulation.
- The `heldout-sealed` branch is public.
- `/doctor prompt-audit` and `/claude-api prompt-audit` can't be measured baselines without nested `claude -p`.
- Effective n = 8 for claims. G-b catches a 20-point drop about 70% of the time.
- Verify's no-tools rule is an instruction, not enforcement.

## 6. Risks

- Behaviour drift: §0 interactive rule; the U8 upgrade section.
- Bloat: line budget ≤ 300 and diff-ratio assertions.
- Source drift: inline URLs.
- Self-execution: the H1 check.
- Eval validity: hard / neutral tiers decide; the judge is informational.

## 7. Out of scope

- CLI or site changes (wording goes in the hand-off).
- Multi-file skill.
- Plugin packaging.
- API-key runner.
- Hook-based always-on improver.

## 8. Owner actions and decisions remaining

- **O1:** optional `v1.0.0` tag at a32d304.
- **O2:** one manual `/enhance` run with inline `${CLAUDE_SESSION_ID}` text.
- **Budget:** approve ≈ 1,850 (≈ 2,380 with a re-run), or the trimmed ≈ 1,610 (≈ 2,010).
- **D2:** opt in before PR-A merges, or it stays dropped.
