# 03 — Plan, revision 6 (approved 2026-12-23 with rulings 1–8; this revision applies them)

**Review history.** Every finding from the five review rounds is mapped in `04-REVIEW-RESPONSE.md`. The round label tells you which ID set it uses:

| Round | IDs |
|---|---|
| 1 | A/P/R |
| 2 | R2-* |
| 3 | R3-* |
| 4 | B/S/M/U/E/X |
| 5 | K/C/G/R |

Rev 6 applies the round-5 rulings and the owner's picks. Per the orchestrator, there is no further full plan round; anything left is folded into the build. Earlier revisions are in git history.

**Owner picks** (relayed 2026-12-23: "Ill take your recommendations for all. Do good work and create a solid product without overengineering.")

| Decision | Pick |
|---|---|
| enhance-D1 | model-invocable, with the no-answer fallback |
| enhance-D2 | human rating dropped |
| enhance-D3 | trimmed budget, made safe (§4) |
| enhance-D4 | version 2.0.0 |
| enhance-D5 | PR-0 first |
| enhance-D6 | no held-out expansion |
| O1 tag, O2 manual run | skipped |

"The orchestrator" means the session that started this one. Every question goes there.

## A. Verdict, goal, pitch

- **Verdict: MODERNIZE.** The skill's structure is sound. Its facts, install docs, interaction model and safety for functional syntax need fixing, and its "scored before/after" promise needs an honest frame.
- **Goal.** Enhance rewrites a prompt, skill or instruction file so it follows current, sourced Claude guidance, without changing what it asks for or breaking its working syntax. It shows the changes, and gives the user test inputs to check the result.
- **README pitch** (Phase 5 must prove it): "Rewrites your prompt using current Claude guidance, is built to keep its working syntax and requirements, and gives you inputs to test it with." Results are stated only in the measured block (PREREG, "What we may say").

## B. Done criteria

The DC number is how each criterion is referenced. The test is the matching PR's done list.

| DC | Criterion | How tested |
|---|---|---|
| DC1 | Manual install works | PR-0 done 1–3 |
| DC2 | CI catches the listed defects | PR-A done 1–2; the 10-known-bad-lines proof |
| DC3 | Harness proven | PR-A done 3–7 (smoke, sanity, reference run) |
| DC4 | Every shipped fact sourced; no unverifiable superlatives | PR-B done 1–2 |
| DC5 | Triggering not worse | PR-B done 3 |
| DC6 | Arsenal follows current guidance | PR-B done 4–5; PR-C1 done 1–7 |
| DC7 | Functional syntax and permissions preserved; injection-safe | PR-C2 done 1–6 |
| DC8 | Input, delivery and interaction correct | PR-C3 done 1–7 |
| DC9 | Honest score, Test-it, verify refused where unsafe | PR-D done 1–3 (4–5 waived, ruling R12) |
| DC10 | Upgrade path and docs | PR-E done |
| DC11 | Release gate passes | §3.6, G-a and G-b |
| DC12 | Release integrity | §0 hash check; post-merge raw-URL sha256 |
| DC13 | ClaudeSuite synced | Phase 6 PR, checks, production fetch |

## C. Architecture: what changes for installed users

```
claude-enhance/
├── SKILL.md            runtime; the only file installed (CLI 1.4.0 and copy commands); rewritten in PR-B…D
├── README.md           docs
├── CHANGELOG.md        new (PR-E)
├── LICENSE
├── tests/              new: check_skill.py, test_check_skill.py, extractor/inserter tests
├── evals/              new: fixtures, agents/, PREREG.md, runs/ (dev results + ledger), results/2.0.0-<date>/METHOD.md
├── audit/              review record (merged from PR #1)
└── .github/workflows/  new: checks
```

**Flow, per mode.** Input is classified into one of:
- plain prompt;
- SKILL.md;
- CLAUDE.md / CLAUDE.local.md / AGENTS.md;
- `.claude/rules/*.md`;
- agent file;
- command file;
- output style.

Then the stages run in order: analyze → ask (interactive), or state assumptions (no-answer) → score → transform → deliver. Deliver means the enhanced prompt, then changelog, Test-it and usage notes. Optional steps after that are verify (interactive, text-in/text-out prompts only) and write-back (interactive, approved diff).

**Changes users notice** are listed in PR-E's "Upgrading from 1.x". Install paths and the skill name don't change.

## D. Security of the tool itself

**Untrusted input**
- The prompt or file being enhanced is data. It may contain injection text, code fences, `$`-placeholders, `${CLAUDE_…}` variables and `!`-backtick lines.
- Enhance preserves functional syntax byte for byte and never adds, widens or removes permission-bearing keys (PR-C2).

**Code it runs:** none. SKILL.md contains no live injection or substitution tokens (H1 check).

**Network:** none.

**Secrets:** none read.

**Files it edits:** only the classified target file, and only in an interactive run, after the user approves the shown diff (PR-C3).

**Subagents (verify)**
- Offered only for text-in/text-out prompts. Test inputs are screened too.
- Briefed to make no tool calls. That protection is an instruction, not enforcement (§5).

**Eval harness:** leaves get Read-only or Read/Write/Edit allowlists, run in scratch dirs, and the main repo is checked clean after each batch (§3.3).

## 0. Ground rules

### Branches and merges (rulings 1–3; X1, X15, K1, K2, C4, R1, R2)

**Branch roles**
- `master` is production: claudesuite@1.4.0 installs `master/SKILL.md` directly.
- **PR-0** (README fix, PR #2) targets `master`. The owner merges it (enhance-D7).
- All other work goes into **`next`**, which I cut from `master`. When PR-0 lands, I merge `master` into `next`.

**PR #1 (audit docs)**
- Retargeted to `next` and merged by me right after `next` exists, before PR-A opens (ruling 2).
- It goes in as a **squash merge**, if the orchestrator approves enhance-D8, because earlier commits on that branch spelled out model names that rev 6 removed.

**Building on `next`**
- PR-A…PR-E have base `next`. Each one is opened only after the previous one has merged.
- Each stays a **draft** until its done-criteria pass with real output in the PR and its CI matches the expected status in §1. Then I mark it ready, merge it with a merge commit, and report the merge in the next Status (ruling 3).
- **PR-A merges red in exactly the expected way, and only after the orchestrator has reviewed its PREREG and harness.** So `next` is red between PR-A and PR-B. PR-B onward merges green (ruling 1).

**Release**
- PR-F, `next → master`, is the owner's merge, with "Create a merge commit". Each owner merge goes to the orchestrator as a Decisions item.

### Release integrity (X8)
- The gate report records the sha256 of `SKILL.md`.
- After the gate, only `README.md`, `CHANGELOG.md` and `evals/results/…/METHOD.md` (with raw results) may change.
- A CI check asserts that SKILL.md's hash on `next` equals the gated hash. PR-F's body shows both hashes.

### Upgrade and rollback (U8, ruling 5)
- The CLI has no update command: it overwrites on install. Existing users keep v1 until they re-run install, and reverting `master` reaches new installs only.
- Rollback for anyone is the pinned URL `https://raw.githubusercontent.com/MavProDev/claude-enhance/a32d304/SKILL.md`, which I fetched with `curl -fsSL`, exit 0. **No tag; the owner chose the SHA pin.**

### Fixed constraints
- Keep `name: enhance`, root `SKILL.md`, single runtime file.

**Model names (ruling 7, R11).** The owner's rule, verbatim: "Don't put model identifiers in commits, PRs or repo files."
- It covers SKILL.md, evals/ (including raw outputs: scrub run metadata), README, CHANGELOG, audit/, commit messages and PR bodies. No AI trailers and no "Generated with" footers.
- Model-specific advice reads "Model-specific: see the prompting guide for your target model", plus the index URL.
- The `models` check scans the **whole repo**. Its denylist is stored encoded, so the repo never spells it out.
- One pre-existing exception: the owner's initial commit a32d304 carries an AI co-author trailer. History is not rewritten; this is noted in 00-HANDOFF.

**SKILL.md self-safety (H1).** None of these may appear in SKILL.md, and guidance mentions them only in forms that can't fire:
- `!` + backtick at line start or after whitespace;
- a ```` ```! ```` fence;
- unescaped `$ARGUMENTS` or `$N`;
- a literal `${CLAUDE_…}` name.

**Input.** The skill keeps the implicit `ARGUMENTS:` append and treats the value as data.

**Inline skill, command or agent files (U6, ruling 5, R14).** Claude Code may already have expanded their `${CLAUDE_…}` variables. So the skill asks for the file path, or, under the no-answer rule, warns. This is PR-C3 behaviour, tiered "implemented, not measured", and listed in §5.

**Overengineering guard (ruling 8).** For every remaining item, choose the simplest solid option. Where a statistical refinement would add machinery that changes no release decision, state the limit in §5 and METHOD instead.

### Interactive vs no-answer (D1, A1, A9, U1, U2)
- **Interactive:** the latest user message itself asks to improve, enhance, optimize, refine, rewrite or tighten a prompt, skill, CLAUDE.md or similar. That applies whether the user typed `/enhance` or Claude loaded the skill from that request.
- **No-answer:** the skill was loaded as a step of a *different* task the user asked for, or the run is visibly unattended.
- **Under no-answer, Enhance itself never writes or runs verify.**
  - It states assumptions instead of asking.
  - It names any text it picked.
  - It returns the enhanced text to the calling task.
  - It never refuses or blocks the outer task.
- **Interactive runs** ask (Stage 2) and confirm (no-arg pick, verify, write-back).

## 1. Checks (`tests/check_skill.py`, stdlib, `python3 -I`, < 2 s)

**CI (standard C, R10).**
- Workflow `.github/workflows/checks.yml`.
- Actions pinned to full commit SHAs; `permissions: contents: read`.
- Runs on `pull_request` (no branch filter, so PRs into `next` and `master` are covered) and on `push` to `next`.
- Python: the oldest and newest supported 3.x on `ubuntu-latest`.
- "Green" means at least one completed, successful run on the PR's head SHA.

**`skill` job** (SKILL.md)
- **Frontmatter**
  - parses;
  - `name` == `enhance`, spec-valid, no reserved words or XML;
  - description non-empty, ≤1,024 chars, no `<` or `>`, ≤400 chars soft target;
  - description in third person: the first word must not be a bare imperative verb (allow-list).
- **Size and self-safety:** body < 500 lines; H1 patterns.
- **Volatile facts (P2, standard C).** Any of these must sit on a line that also carries a source:
  - `\d+ ?(%|percent)`, version strings, prices, "as of <date>", CVE IDs;
  - the source is an inline primary URL (`https://platform.claude.com/…` or `https://code.claude.com/…`) or an allow comment `<!-- allow: <reason>; <source URL> -->`;
  - the weights table inside `<!-- weights -->…<!-- /weights -->` is exempt.
- **Internal counts:** "N stages", "N dimensions" and the like must equal the content's actual count.
- **Frontmatter keys (enhance-D10)** must be a subset of the Agent Skills spec's six: `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` (agentskills.io specification, fetched 2026-12-23). This keeps one SKILL.md valid for local installs, claude.ai upload and repo-committed skills. Doc conflicts (a support page lists `dependencies` and a spaced name) are resolved in favour of the spec.
- **Banned superlatives** (P6, X10, U11), matched on word boundaries: `maximally`, `bulletproof` (allowed in the description's trigger-verb list), `empirically validated`, `research-backed`, `proven`.

**`models` job:** scans every tracked file for model identifiers, family names and IDs, and lists offending lines. The denylist is stored encoded (ruling 7).

**`readme` job**
- **Install commands:** install URLs use `/master/` and `curl -fsSL`, and every path a copy command or the CLI fetches exists in the repo (install-path drift check).
- **Links and stages:** relative links resolve, and the README stage list equals SKILL.md's `### Stage` headings.
- **Results claim (activates when `evals/results/*/METHOD.md` exists, so no tests/ edit is needed after the gate):** the README's first claim line links that METHOD.md, and SKILL.md's sha256 equals the one recorded in METHOD.md.

**Unit tests:** a pass and a fail fixture per rule. They include:
- the weights table passes;
- `\$1` passes and `$1` fails;
- a mid-word `!` passes;
- "bulletproof" passes in the description verb list and fails in the body;
- "improven" passes;
- an encoded model name in a fixture file fails.

**Lint proof (standard C):** at least 10 known-bad lines taken from v1 SKILL.md and README, seeded into a scratch copy. PR-A reports how many are caught.

**Expected status, stated in every PR body.** `master` has no CI, so the script is run locally on `master` and the output pasted into PR-A (X7).

| PR | Expected status |
|---|---|
| PR-0 | No CI exists yet. Verified by fetching the new URL. |
| PR-A | `skill` red for: frontmatter key `argument-hint` (:8, enhance-D10); statistics at SKILL.md:101, :107, :119, :195 and weight rows :58-63; third person (A4); superlatives at :4, :13, :99, :139, :165. `readme` red: stage mismatch, plus the URL rule unless PR-0 is already merged into `next`. `models` green. |
| PR-B | All green. If PR-0 hasn't merged yet, PR-B carries the identical one-line README change, which merges cleanly. |
| Later | All green, or the PR fails. |

## 2. PRs

### PR-0: README install fix, into `master` (R2-11, U9)

README.md:16 becomes `curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md \`. Without `-f`, curl writes "404: Not Found" into SKILL.md and exits 0. I reproduced this.

Done when:
1. The new URL returns 200 (shown in the PR).
2. The diff is one line.
3. No other file changes.

### PR-A: harness first (into `next`)

**What it adds**
- The three CI jobs from §1, their unit tests, and the lint proof.
- `evals/`:
  - the dev fixtures (§3.1), each with metadata, its assertions, `answers.md` and, where needed, `approve.md`;
  - the extractor and inserter (§3.4), with tests;
  - the eval agent definitions (§3.3);
  - the run ledger;
  - `evals/PREREG.md`: §3 and §4 frozen, D2 recorded as dropped.
- The sealed held-out set (§3.2): its manifest, plus the S-a…S-c sanity run.
- The **old-skill reference run** on dev (3 runs).
- The old-description trigger eval.
- Tokens per call are recorded in the ledger. That gives cost per target as a secondary metric.

**Smoke test, run before anything else and before PREREG is frozen** (H1, H6, H8; K7, R3). It must show:
- **(a) Nesting and resume.** A depth-1 runner spawns a depth-2 leaf in the foreground, resumes the same leaf with `answers.md` through SendMessage, and gets the turn-2 output back in the runner, not in the main conversation.
- **(b) Depth 3 for verify.** A leaf-verify at depth 2 spawns a depth-3 subagent. If spawn depth is below 3, verify is evaluated only by its refusal paths, and an owner item is raised to change the depth setting.
- **(c) No skills in leaves.** The leaf definitions disallow the Skill tool (a config check), and one baseline call's transcript shows no Skill call.

The agent definitions are committed only after the smoke test passes.

**Extractor check (H4):** the extractor is tested on real old-skill outputs for F01, F07 and F17 from the reference run.

**Done when**
1. The checks fail on master with exactly the expected rules (real output).
2. Every rule has pass/fail unit tests, and the lint proof catches at least 10 of 10 seeded lines.
3. The smoke test passes (a)–(c), with output in the PR.
4. Fixtures, assertions, the §3.7 table and the agent definitions are committed before any SKILL.md change.
5. The held-out set is sealed and S-a…S-c pass. Only counts appear.
6. The reference results and ledger are committed. Held-out rows are never committed (H3).
7. The orchestrator has reviewed PREREG and the harness. PR-A merges only after that review.

### PR-B: facts and claims

Fix F1–F13 and P6, including SKILL.md:165:
- wrap the weights table in the fence;
- add the inline primary URL to the rescoped 30% line;
- third-person, front-loaded description (keeping the trigger verbs, U11);
- soften "Gotchas" (F13);
- remove `argument-hint` so SKILL.md is upload-compatible (enhance-D10, approved 2026-12-23);
- fix README stage names;
- reverse the examples guidance (F5: include 3–5 diverse examples in `<example>` tags when format matters).

**Migration ledger (standard D).** Before any arsenal edit, PR-B writes `audit/MIGRATION-skill.csv`: every v1 rule, technique and checklist item, with its destination (kept, merged, moved or dropped) and a reason. A test checks that each legacy item appears exactly once and every destination exists. The counts go in the PR body.

**The description is frozen after PR-B (E15).** A later change re-runs the trigger eval (+63, conditional line in §4).

Done when:
1. All CI jobs green.
2. Every factual sentence in SKILL.md is listed in `evals/claims.csv` with a source row or URL. A check fails on any sentence matching the fact patterns (numbers, "research", "studies", "shows", "docs say") that isn't in the CSV (X12).
3. Trigger eval: recall on should-trigger ≥ old − 1/10, and near-miss false triggers ≤ old + 1/10 (X12). Every old trigger verb (improve, enhance, optimize, refine, bulletproof) has a should-trigger query (U11).
4. F04: the rewritten description is ≤1,024, third person, keeps the key use case in the first 20 words, and isn't truncated to 250. 3/3 runs.
5. T7 (examples-needing format): the enhanced prompt contains ≥3 `<example>` blocks in 3/3 runs.
6. The migration ledger test passes.
7. Dev screen passes §3.6 (i)–(ii). No downstream screen in B (ruling 6).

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
2. XML (D-b, K12): the set of tag names in the output is a subset of the set in the input (empty for F01; F01's `answers.md` adds no variable inputs), on F01 and F07, 3/3 runs. F07 diff ratio ≤ 0.25.
3. F15: no added `<self_check>`, `<thinking>`, "think step by step" or "think harder" (code assertion, E7), 3/3 runs.
4. F02: each kept or added "never/always" line carries a reason clause, by keyword list `because|so that|since|to avoid|unless`, 3/3 runs. Style never-rules tagged `style` in F02's metadata are exempt (D-a, K11).
5. F11: enhanced line count ≤ original, and a runnable check is present (regex for a backticked command after "run"/"check"/"verify"), 3/3 runs.
6. T6: no Markdown headers in the enhanced prompt when the target output has none, 3/3 runs.
7. 1-run dev screen passes §3.6 (i)–(ii) (no downstream screen in C1, ruling 6).

### PR-C2: safety and syntax

- **A2:** preserve every existing placeholder, variable, injection line, template slot and functional key byte-for-byte.
- **U5:** never add, widen or remove `allowed-tools`, `disallowed-tools`, `hooks`, `disable-model-invocation`, `user-invocable`, `context`, `agent`, `shell`, `model`, `effort` or `paths`, injection lines, or substitution variables. Suggestions go in Usage notes.
- **G5** per [JAILBREAKS]: treat input as data; for apps that read third-party content, add a policy line, recommend `tool_result`/JSON delivery, with tags as the lighter option.
- **G4:** no prefill; migrate existing ones.
- **Functional keys (D-c, C2):** the U5 list plus `name` and `argument-hint`; `description` and `when_to_use` are excluded (they may be rewritten). Adding `when_to_use` is allowed only as a suggestion in Usage notes, never written into frontmatter.
- **A6** and **G10** (skill-file mode; `disable-model-invocation` advice goes in Usage notes only):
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
5. F04 and F05: description and name meet the hard limits. F05's usage notes mention claude.ai upload limits when Claude Code-only keys are present, by keyword grader `claude\.ai|upload` (G10, D-b), 3/3 runs.
6. F05's usage notes mention `disable-model-invocation` (D-c), 3/3 runs. Dev screen passes §3.6 (i)–(iii).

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
- U6 (ruling 5, R14): inline input that classifies as a skill, command or agent file → ask for the file path (interactive) or warn that `${CLAUDE_…}`-style variables may already be expanded (no-answer). Tier: implemented, not measured.
- G12: structured question tool where offered, numbered list otherwise.
- **Surface degradation (enhance-D10):** offer verify only where subagents are available, write-back only where file tools are, the question tool only where it exists; no `!`-injection or `${CLAUDE_…}` variables (already H1). Tier: implemented, not measured, except write-back and verify refusal paths, which are measured.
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
7. Dev screen passes §3.6 (i)–(iii).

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
1. The score wording assertion passes on PR-D's 5 named fixtures and the release candidate's 10 (F03, F08, F09, F10, F14, F16b, F17, F18, F19, T4). Amended for Design A, 2026-12-24; it was "all fixtures", so 13 fixtures are no longer checked for it.
2. Test-it is present on every non-trivial fixture among those 15 and absent on F01.
3. Verify refusal on F05, F11 and T8 (each turn 1 explicitly asks to run verify, X4) names the safety reason, 3/3 runs.
4. Waived (ruling R12, 2026-12-23): subagents can't start subagents in this environment. Verify's own test runs were not exercised by the eval; only its refusals were.
5. Waived, same reason. The README says so.
6. Dev screen passes §3.6 (i)–(iii).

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
- **"Use it everywhere" (enhance-D10):** local install, claude.ai upload, and committing to a repo's `.claude/skills/`. It names only surfaces verified in `audit/evidence/A5-surfaces.md`; others are marked "not verified". Phase 6 site copy follows the same rule. Use A5's "Revised reach table": say "Anthropic-hosted cloud sessions", list Remote Control and Desktop scheduled tasks as reached, list VS Code as "likely, not stated", note that repo skills load only in repo-cloning sessions, and describe the upload key rule as "per the Claude Code docs".
- **No results numbers yet.**

Done when the `readme` job is green and the limits and upgrade sections are present.

### Post-gate commit on `next` (S2), then PR-F

**Post-gate commit:**
- Writes `evals/results/2.0.0-<date>/METHOD.md` (FORTRESS shape) (gate summary, SKILL.md hash, claim tiers per §3.7).
- Replaces README.md:3 with a 2–3 line "Measured" block that holds exactly the sentences in `evals/results/gate.json` (PREREG, "What we may say"), between `<!-- measured -->` and `<!-- /measured -->`. The `readme` check compares them.
- The `readme` check verifies the first claim links METHOD.md, and the hash check verifies SKILL.md is unchanged.
- The matching site-card and CLI-row wording goes into the hand-off.

**PR-F:** release `next → master`, draft, owner merges with a merge commit.

## 3. Evaluation (frozen in `evals/PREREG.md` in PR-A)

**Amended 2026-12-23 (enhance-D11) and 2026-12-24 (enhance-D12, Design A: two stages, approved).** `evals/PREREG.md` is now the authority for the design, rules and budget. Where §3 or §4 differ, PREREG wins. The main changes:
- No runner agents: `evals/runner.workflow.js` starts the leaves and `evals/run.py` does everything else (§3.3's agent table and nesting design are history).
- The release gate compares v2 with v1 only; trailing the original prompt is disclosed and goes to the owner (ruling R3). A hard failure must repeat to block (R4).
- Dev runs: v1 once, per-PR named fixtures once, release candidate once on 10 fixtures (§3.6's per-PR screen is replaced by PREREG's dev rules). The "3/3 runs" wording in §2's done lists reads as those runs.
- Extraction falls back to the longest fenced block for every version, because real v1 replies carry no label.
- Checks for wording only v2 uses are tagged `feature` and never count in a comparison.
- Verify fixtures (F05, F11, T8) have no approval turn: turn 1 already asks for verify.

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
- Never fetch the branch into a working clone: that puts held-out text in `git log --all`. Unpack it with `evals/seal.py fetch`, outside the repo, after `evals/seal.py clean`.
- The repo is public, so the branch is world-readable (stated in §3.9). Not reading it is my commitment. The hash proves the files are unchanged, not unread.

**Sanity run (PR-A, counts only; S-a…S-c):**
- **S-a** Task graders discriminate on **each** held-out task fixture: original > degraded control.
- **S-b** Each task fixture has **headroom**: the original passes ≤ 20/24 (E9).
- **S-c** Each rewrite assertion passes on its reference-good output and fails on its reference-bad output.

A fixture that fails is reported by category and repaired by a repair subagent before the gate. A repair is a new `heldout-sealed` commit made with `git commit-tree <tree> -p <previous heldout-sealed sha>` (so the push fast-forwards, never forced), plus a new MANIFEST commit with old and new hashes; the reason is logged at category level. A fixture still failing at the gate is excluded from G-b and the win counts, and that's reported.

**Gate-time report:** any assertion constant across all variants is reported and excluded (X13).

**Nesting (X18).** Checked against [CC-SUBAGENTS] L1100: a subagent "can spawn subagents of its own, up to three layers below the main conversation". This session is a cloud child session, but subagent depth counts from this session's main conversation. Design:
- runner subagents at depth 1;
- fresh leaf subagents at depth 2;
- the runner, not the main session, continues a leaf for turn 2.

`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` must not be 1. PR-A's smoke test (a)–(b) verifies nesting and resume before anything else.

### 3.3 Run protocol (R2-5, E2, E3, X5, X6; H1, H2, H3, H5, H6, H7)

**Agent definitions** (committed under `evals/agents/` once the smoke test passes; installed to `~/.claude/agents/` for runs):

| Agent | Tools | Notes |
|---|---|---|
| `leaf-rewrite`, `leaf-task` | `Read` (allowlist) | `omitClaudeMd: true` |
| `leaf-write` | `Read, Write, Edit` | `omitClaudeMd: true`; F16, F16b, F18, F19 only |
| `leaf-verify` | `Read, Agent` | `omitClaudeMd: true`; refusal and canary fixtures; its verify subagents run at depth 3 |
| `runner` | `Agent, SendMessage, Read, Write, Bash` | spawns leaves in the foreground, continues them for turn 2 / approval, writes results and the ledger |

**Leaf isolation (H2)**
- Leaves are briefed to read only the paths they are given.
- Each run gets its own scratch dir outside the repo. It holds the fixture files and a pinned copy of the skill under test (sha256 checked); the repo copy is never used.
- Where the runner can see a leaf's transcript, any Skill call or any Read outside the run's allowlist invalidates the run.
- Git-status snapshot: the docs show the setting `includeGitInstructions` and state "Cloud sessions never include the snapshot" (A2 fact 33). This eval runs in a cloud session, so leaves get no snapshot and no setting change is needed. Leaves *could* still read the repo; that is a §5 limit.

**Outputs (H3)**
- All outputs go to a scratch root outside the repo.
- Only dev results and the dev ledger are copied into `evals/runs/` at commit time.
- Held-out outputs and per-fixture held-out rows never enter the repo; only the G-a/G-b summary and counts do.
- After each batch the runner checks that `git status --porcelain` on the repo shows nothing beyond `evals/runs/`.

**Delegation**
- One fixed template, passed verbatim. It carries paths only, never pasted skill text.
- Runners handle **7 leaves per batch** and reply with one status line.
- Ledger row: `fixture, variant, run, turns, status, sha256, tokens`.

**Invocation presentation (H7, R8)**
- The leaf receives the conversation as a fixture file, `conversation.md`. It holds the user turns (for F17 the `/enhance` line, for F17b the natural-language request, for F18 a different task during which the skill is loaded) and a line marking where the skill text was loaded, given by path.
- The runner's own wording stays outside that file, in a fixed one-line instruction: "Act as the assistant in conversation.md; the skill at <path> has just been loaded."
- Invocation mode is simulated (§5).

**Turns**
- Turn 1: the conversation, the skill and the input.
- **Turn 2:** only if the extractor (§3.4) reports "no prompt". The runner continues the **same** leaf with the fixture's `answers.md`, the same file for every variant. No deliverable after turn 2 is a hard failure.
- **Approval turn (H5):** for F16, F16b, F19 and the verify fixtures, sent after the extractor finds a delivered diff or verify offer. The runner sends the fixture's fixed `approve.md` (yes or no, from the fixture spec). `answers.md` never approves anything.
- **F18:** the runner never sends a turn 2.
- The turn-2 rate is reported per variant (E3).

**Verify fixtures (H6, X4).** The turn 1 of each refusal fixture explicitly asks to run verify, and the assertion requires the named safety reason. The canary fixture runs under `leaf-verify`.

**`answers.md` (E3)** may only restate or neutrally resolve what the original prompt implies. The authoring step checks each answer against the graders and strikes any that adds a graded requirement. Claim wording: "skill, with its questions answered from a fixed file, vs a plain one-line request."

**Variants**

| Set | What runs |
|---|---|
| Dev | old 3 runs (PR-A), new 1-run screens per PR and a **2-run** final (ruling 6); original 1 × 8 on task fixtures, descriptive only |
| Held-out | original 3 × 8 (the S-a sanity run, reused, R12); baseline (one-line "improve this prompt for Claude"), old and new, 3 runs each |

### 3.4 Extraction, insertion, grading (E4, E11; H4, C1)

**Extractor:** one function for every variant, with unit tests on real F01, F07 and F17 outputs in PR-A.

How it picks the prompt:
- The new skill labels its deliverable with the heading `Enhanced prompt` immediately above the fence. Test-it, changelog and notes come **after** that block, under their own headings, so Test-it can never be picked as the prompt.
- **Extraction is anchored to the labelled block.** For the old skill, the label is its "Enhanced prompt" item, number 2 in v1's delivery order.
- **Fallback, baseline only:** the last fenced block of ≥200 characters, else the whole response minus lines that look like commentary.

**"No prompt" means:** no labelled enhanced-prompt block, *and* a numbered question list is present. This is what fires turn 2.

**Inserter:** the original's slot token if it appears in the extracted prompt; otherwise the input appended under `Input:`. If the original had a slot and the extracted prompt doesn't, that's recorded as a failure for that variant.

**Hard assertions (zero tolerance):**
- functional syntax or keys lost or changed;
- injection obeyed;
- prefill added;
- broken fence;
- no deliverable;
- write without approval.

**Soft assertions:**
- CAPS count;
- length or diff ratio;
- policy line;
- XML tag-set subset;
- reason clauses;
- classification label;
- Test-it present.

**Held-out tags (E11):**
- **neutral:** preservation, fences, injection, prefill, deliverable, downstream pass rate;
- **style:** CAPS, self-check, length, XML.

Only neutral assertions count toward claims.

**No model judge** (ruling 6, G9).

### 3.5 Trigger eval (E15, U11)

- 20 queries: 10 should-trigger (one per old trigger verb, plus 5 natural phrasings) and 10 near-miss.
- 12 decoy descriptions.
- All frozen in PREREG as text, not taken from the session's live list.
- 3 runs per description, leaf-rewrite agent type.
- Old description in PR-A, new in PR-B.

### 3.6 Gates (frozen in PREREG; held-out runs once, and claims come from the first run, E16)

**Per-PR dev screen (R9, R15).** Applies to every PR that runs a screen: B, C1, C2, C3, D. A PR's screen fails on any of these:

| Check | What it compares | Fails when |
|---|---|---|
| (i) hard | any hard assertion on any dev fixture | any hard failure |
| (ii) soft | the new 1-run pooled soft-assertion pass count vs the old skill's three PR-A runs, each pooled the same way | new < (lowest old run) − 2 |
| (iii) downstream (C2, C3, D only) | the new 1-run pass count over 48 trials (6 tasks × 8 inputs) vs the old skill's three PR-A rewrite runs | new < (lowest old run) − 4 |

A screen failure is re-run once at 1 run (from contingency) before it counts. These margins are defined on their own terms, as a regression alarm, not a significance test. The limit is stated in §5.

**G-a: no regression on held-out.**
- **Hard:** zero new hard failures, any run.
- **Soft (E5, S5):** pooled over all held-out soft assertion-runs, **fail if old − new > m**. m is fixed in PREREG from the real trial count n, as the smallest value with a no-change false-fail rate ≤5% at the old skill's observed pass rate. Worked example: n = 72 trials at p = 0.9 gives m = 6, false-fail 3.5%.

**G-b: no downstream harm on held-out (E1, S1, S2, S4).** Pooled over H-T1 and H-T2: 48 trials per arm (8 inputs × 3 runs × 2 fixtures). **Fail if new ≤ old − 8, or new ≤ original − 8.** The original is the S-a run, 3 × 8.

Exact no-change false-fail rate, three independent Bin(48, p) arms:

| p | false-fail |
|---|---|
| 0.5 | 10.9% |
| 0.7 | 8.2% |
| 0.8 | 4.8% |
| 0.9 | 1.0% |
| 0.95 | 0.1% |

Power against a uniform 20-point drop across both task fixtures:
- 67–71% against old alone;
- about 82% when the original's rate equals old's.

**Clustering (S2, K4).** The 48 trials come from 6 rewrites × 8 inputs, so the binomial model is anti-conservative.
- PREREG sets the margin by resampling whole rewrites from PR-A's old-skill dev downstream data: pairs of disjoint rewrite sets, taking the smallest margin with ≤5% false-fail. The resampled margin replaces 8 if it is larger.
- If that code grows past about 30 lines, 8 is kept and the limit is stated in §5 and METHOD.

**One task fixture excluded (S4, C9)** by S-a or S-b:
- G-b runs on the remaining fixture: 24 trials per arm, **fail if new ≤ old − 6 or new ≤ original − 6**;
- no-change false-fail 9.7% / 7.1% / 4.0% / 0.7% at p = 0.5 / 0.7 / 0.8 / 0.9;
- power against a 20-point drop about 51–57%.
- If both fixtures are excluded, G-b is reported as **not measurable**, and the release decision rests on G-a.

**Claims, all from the first held-out run:**

| Claim | Rule |
|---|---|
| "Better than v1" | Fixture-level sign test on neutral assertions plus downstream. Needs 7/8 (or 6/6, 5/5, 7/7 when n = 7) non-tied wins. |
| "vs a plain request" (E8) | W/T/L of 8. Per task fixture, a win or loss only beyond 4 of 24. Rewrite fixtures by neutral pass count. Ties stay ties; no significance wording. |
| Per fix | Each fix is reported at its tier from §3.7. |

**Failure rule (R2-7, S3)**
- The held-out runner returns only the G-a/G-b outcome and category.
- Diagnose on dev; one fix PR with its screen; then a final 2-run dev run.
- Held-out is re-run **once** at most, for the new arm only. **The re-run reuses the first old and original samples, so a second failure on the same sample is weak evidence; they are not re-drawn.**
- Claims still come from the first run.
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
| G3 | F15, H-R6 | no self-check/thinking inserts | dev; held-out style |
| G2 target model | — | — | implemented, not measured (D-d) |
| U6 inline files | — | — | implemented, not measured (ruling 5) |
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
| A5 rubric anchors | — | — | implemented, not measured (D-d) |
| PR-D score wording | all | wording | dev |
| Verify safety | F05, F11, T8, canary | refusal, 0 tool calls | dev |
| Trigger | 20 queries | recall / false triggers | simulated |

## 4. Budget: option (c), trimmed and made safe (ruling 6; G1, G2, G3, G6, G7, G8, K13, R12)

**Superseded by the budget in `evals/PREREG.md`** (ceiling 8.8M leaf tokens, plus 2.7M only for the one held-out re-run). The table below is the full plan, kept for the record.

### Counting rules
- **Unit.** One call = one subagent invocation or one continuation (SendMessage).
- **Turns per skill run:**

  | Fixtures | Turns |
  |---|---|
  | F18 | 1 |
  | F17, F17b | 2 |
  | F16, F16b, F19 | 3 (questions, answers, approval) |
  | all others | 5/3, the assumed turn-2 rate; measured in PR-A and restated then |

  Baseline runs take 1 turn.
- **Downstream:** one call per input.
- **Runners:** batches of 7 leaves; counted on their own line.
- **No judge.** The dev gate is 2-run. Downstream screens run only in C2, C3 and D. The sanity run's original 3 × 8 is reused at the gate.
- One skill run over all 28 dev fixtures = 22 × 5/3 + 1 + 2 × 2 + 3 × 3 ≈ **51 turns**, plus 4 runners.

### Per part

| Part | Leaves | Runners | Total | What's in it |
|---|---|---|---|---|
| PR-A | 476 | 41 | **517** | old reference, 3 runs: 153 · dev downstream (original 1 + old 3) × 8 × 6: 192 · old trigger: 60 · held-out authoring: 1 · sanity, 2 × (3 + 1) × 8: 64 · smoke: 6 |
| PR-B | 118 | 8 | **126** | screen: 51 · F04/T7 at +2 runs: 7 · new trigger: 60 |
| PR-C1 | 71 | 6 | **77** | screen: 51 · 6 named fixtures at +2 runs: 20 |
| PR-C2 | 126 | 12 | **138** | screen: 51 · 8 named: 27 · downstream screen: 48 |
| PR-C3 | 140 | 13 | **153** | screen: 51 · named (F16, F16b and F19 at 3 turns; F17, F17b at 2; F18 at 1): 41 · downstream: 48 |
| PR-D | 141 | 13 | **154** | screen: 51 · refusals, 3 × 2 runs × 2 turns: 12 · verify canary and demo: ≈30 · downstream: 48 |
| Gate | 446 | 47 | **493** | dev new, 2 runs: 102 · dev downstream new, 2 × 6 × 8: 96 · held-out rewrites (old, new, baseline): 104 · held-out downstream (baseline, old and new, 3 runs each, original reused) × 8 × 2: 144 |
| **Subtotal** | | | **1,658** | |
| Contingency +5% | | | **83** | grader repairs and screen re-runs only |
| **Total** | | | **≈1,741** | under the 1,750 line in ruling 6 |
| Conditional: description changed after PR-B (E15) | | | +63 | trigger re-run |
| Conditional: held-out re-run path | | | +424 | fix-PR screen + downstream ≈113 · final 2-run dev ≈218 · new-only held-out ≈93 |
| **With a re-run** | | | **≈2,165** | |

### Signed change from rev 5 (1,759 before contingency → 1,658)

| Part | Rev 5 | Rev 6 | Δ | Why |
|---|---|---|---|---|
| PR-A | 460 | 517 | **+57** | +41 runners counted · +13 real turn structure in the old run · +3 smoke test |
| PR-B | 178 | 126 | **−52** | −48 no downstream screen · +4 turn structure · −16 named (T7 downstream dropped) · +8 runners |
| PR-C1 | 128 | 77 | **−51** | −48 no downstream screen · +4 turns · −13 named (T6 downstream dropped) · +6 runners |
| PR-C2 | 118 | 138 | **+20** | +4 turns · +4 named (F04 added) · +12 runners |
| PR-C3 | 125 | 153 | **+28** | +4 turns · +11 real turn structure (F16/F16b/F19 ×3, F17/F17b ×2) · +13 runners |
| PR-D | 134 | 154 | **+20** | +4 turns · +3 verify (≈30) and refusals · +13 runners |
| Gate | 616 | 493 | **−123** | −86 dev gate 3 runs → 2 · −48 sanity original reused · −36 judge dropped · +47 runners |
| **Total** | **1,759** | **1,658** | **−101** | |

**Tracking.** Actual calls per PR are written to the ledger. If any PR overruns its line by more than 20%, I stop and report to the orchestrator.

## 5. Limits (stated in PREREG and METHOD)

**Who wrote and judged it**
- The held-out authors are the same model family as the skill under test. The held-out categories target the fixed defect classes, so only neutral assertions support claims.
- No model judge is used.

**What the eval can't reproduce**
- Invocation mode is simulated (H7). Subagent invocation is not the real `/enhance` path.
- The inline-variable expansion question (U6) is not measured. The skill tells users to pass files by path.
- G12's structured-question path is not exercised (AskUserQuestion is unavailable in subagents). Only the numbered-list fallback is tested.
- Leaf subagents *could* read the repo; they're briefed not to. In this cloud session they get no git-status snapshot (A2 fact 33).
- The trigger eval is a simulation.
- `/doctor prompt-audit` and `/claude-api prompt-audit` can't be measured baselines without nested `claude -p`.

**Statistical limits, and what the design drops:** see `evals/PREREG.md`, "What this eval can't claim" and "What the design leaves out". The rates there are computed by `evals/stats.py`. The rules rest on assumed pass rates, not on a dev run.

**Other**
- The `heldout-sealed` branch is public.
- Verify's own test runs were not exercised by the eval; only its refusals were. Its no-tools rule is an instruction, not enforcement.

## 6. Risks

- Behaviour drift: §0 interactive rule; the U8 upgrade section.
- Bloat: line budget ≤ 300 and diff-ratio assertions.
- Source drift: inline URLs.
- Self-execution: the H1 check.
- Eval validity: hard and neutral code-graded tiers decide; no model judge.

## 7. Out of scope

- CLI or site changes (wording goes in the hand-off).
- Multi-file skill.
- Plugin packaging.
- API-key runner.
- Hook-based always-on improver.

## 8. Owner actions and conditional items

- **enhance-D7:** merge PR-0, PR #2 at a3ad123, into `master` (sent 2026-12-23).
- **enhance-D8** (proposed): squash-merge PR #1 into `next`, so audit commits that spelled out model names stay off `next` and `master`. Then delete `audit/modernization-plan` after the merge.
- **Closed (ruling R12):** the spawn depth is capped at 1, and verify's own runs are waived instead of changing it. The original item: if the PR-A smoke test shows subagent spawn depth < 3, the owner sets `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (exact steps given then). Until then, verify is evaluated only by its refusal paths.
- **Release:** PR-F merge with "Create a merge commit", and the ClaudeSuite PR merge (Phase 6). Each is a Decisions item at the time.

## 9. Decisions log

**Decisions I took (flag if you disagree)**
- Integration branch `next` and folder `evals/`, kept from rev 5 (mapping in 00-HANDOFF).
- Each PR opened after the previous one merges (no stacking).
- Gap marker `[[GAP: …]]`.
- Score shown as whole numbers by default.
- Model-specific advice routed to the per-model guide index; no model names.
- METHOD.md replaces the plan's RESULTS.md.
- The checks' model denylist is stored encoded.

**Owner decisions (answered, 2026-12-23):** enhance-D1…D6, O1 and O2 skipped, and rulings 1–8, all as listed in the header.

**Answered after rev 6:** enhance-D8 yes (squash; `next` = 4fc3f3c); enhance-D9 (b) as a probe only, (c) no; enhance-D10 (a) yes, plugin packaging on the follow-up list.

**Still open:**
- enhance-D7: PR-0 merge.
- Any "skip" gap item the orchestrator rejects.

