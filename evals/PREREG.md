# Pre-registration: Enhance 2.0.0 evaluation (lean design, enhance-D11)

**Status: DRAFT, waiting for the orchestrator's review.** The commit that review approves is the pre-registration. No results that count are collected before it, apart from the held-out sanity check. Any later change needs a new review and is listed under Deviations in METHOD.md.

This file is complete on its own: every number that decides the release is here. `evals/stats.py` computes every probability exactly, and `evals/gate.py` applies the rules, so no one reads the results by eye.

## What is compared

| Name | What it is |
|---|---|
| v1 | the live skill at commit a32d304, sha256 `c5081aae…cc2f`, checked by the runner |
| v2 | the release candidate |
| plain request | no skill, just "Improve this prompt for Claude." plus the prompt or file path |
| original | the user's prompt, unchanged (task fixtures only) |

**Held-out set: decides the release.** 8 fixtures nobody building the skill has read (`evals/heldout/SPEC.md`), sealed on branch `heldout-sealed`; hashes in `evals/heldout/MANIFEST.sha256`. Two are tasks with 8 inputs each and a code grader. Six are rewrites with code-graded assertions. v1, v2 and the plain request each run 3 times per fixture, and so does the original on the tasks. That gives 24 rewrites per version, and 48 task answers per version and for the original.

**Dev set: guides the work, decides nothing about the claims.** 28 fixtures in `evals/fixtures/dev/`. v1 runs once on all 28. Each PR runs v2 once on the fixtures its changes name. The release candidate runs once on all 28.

## How a run works

1. `run.py prep` puts each conversation and the skill file in a numbered folder. Order is shuffled with a fixed seed.
2. A workflow starts one fresh leaf agent per folder. Its prompt holds folder paths only and is the same for every version. The rewrite leaves can only read files; write-back fixtures add Write and Edit.
   Agent instructions load only when a session starts. So before the first counted batch of any session, one leaf is asked for its first instruction sentence; it must match `.claude/agents/`. The instructions stay the same for every counted run, including the sanity check, because its original-prompt answers are reused at the gate.
3. `run.py collect` reads the exact reply from the leaf's transcript. A leaf that was cut off, failed, skipped its files, or touched anything outside its folder is thrown away and re-run once. If the same batch is run twice, the first finished reply counts, so nothing can be re-rolled.
4. **Finding the prompt** (same rules for every version, and the code isn't told which one it's reading):
   - the fenced block under an "Enhanced prompt"-style heading, else the longest fenced block. Score lines and the original quoted back don't count. Real v1 replies don't label the block, so v1 needs the second rule.
   - with no fence, the reply's text minus its opening line and closing change notes;
   - if two unlabelled blocks are of similar length, the pick is flagged, and METHOD.md reports how many per version.
5. A reply that asks questions instead of delivering gets one more turn: the fixture's fixed `answers.md`, the same for every version. Questions again after that, with no prompt, is a hard failure.
6. For tasks, each input goes into the delivered prompt and a fresh leaf answers it. A prompt that lost its input slot fails all its inputs.
7. Code grades everything from the stored replies. There is no model judge.

Each check carries a tag. **neutral**: any good rewrite passes, whoever wrote it. **style**: a guidance choice. **feature**: behaviour only v2 has. Features never count in a comparison.

## Before the comparison: is the held-out set able to detect anything?

| Check | Rule | If it fails |
|---|---|---|
| S-a | on each task, the original's pass rate (24 answers) beats a deliberately worse prompt's (8 answers) by 25 points or more | repair the fixture |
| S-b | on each task, the original gets at least 21 of 24 right, so a drop stands out from noise | repair the fixture |
| S-c | every assertion and grader passes a good answer and fails a bad one; every neutral check also passes a second good reply written without any skill's style | the seal tool refuses the set |

The tasks are built to notice a **damaged prompt**, not to be hard: short inputs, each decided by a specific rule in the prompt. A good prompt scores near 100%, and a rewrite that loses a rule gets the inputs that depend on it wrong.

**Changed on 2026-12-23, before any counted run.** A 16-call pilot of the first two sealed tasks, using only the original prompt, scored 16 of 16: they were long puzzles that couldn't show a damaged prompt. They were replaced (repair commit in `evals/heldout/SEALED_COMMIT`). With scores expected near 95%, the old margin of 8 would have caught a 20-point drop only about 77% of the time, so the margin is now 5. S-b used to ask for 10 to 20 of 24. A second pilot on the new tasks: the original got 16 of 16 and the worse prompt 5 of 16.

A repair is made by a separate agent, sealed as a new commit, and logged by category only. A task that still fails is left out of G-b and of the claims, and that is reported.

## Release rule ("no regression")

v2 is released only if **all three** hold on the held-out set:

| Rule | v2 fails if |
|---|---|
| **G-a hard** | any neutral hard check fails in any of its 24 rewrites |
| **G-a soft** | it passes more than `m` fewer neutral soft checks than v1, all fixtures pooled. These are mostly "this requirement survived". Style is reported but can't make up for a lost requirement |
| **G-b tasks** | it gets at least 5 fewer of 48 answers right than v1, **or** at least 5 fewer than the original prompt |

- `m` = **10**, fixed before any run: the smallest margin with at most 5% false alarms if v1 and v2 both pass 90% of these checks and checks on one rewrite are correlated (0.3). The sealed set has 99 of them (33 per round of 8 fixtures) per version. If the true rate is lower, false alarms rise; nothing gets easier to pass unnoticed.
- **A hard failure stands unless the check is wrong.** v1's hard failures are shown next to v2's, but v1 failing too is no excuse. If v2's output looks right, a separate reviewer sees only the check and the output, not the version. If they find the check wrong, it is fixed and every version is regraded from the stored replies. METHOD.md lists each case.
- With only one usable task: 24 answers, margin 4. With none, the gate gives no verdict and the owner decides. Only the recorded sanity result can leave a task out.
- The gate gives no verdict unless every version has exactly 3 finished runs per fixture with every check and answer present. It also refuses to run if the fixtures differ from the sealed manifest or v1 from its hash.

**How often each rule is wrong.** Method: exact sums over every possible outcome, treating the 8 answers from one rewrite as either independent or correlated (0.1 and 0.3), because one bad rewrite spoils all of its answers. The two original-vs-v1 comparisons share v2's result, and the sum accounts for that.

| G-b, 48 answers, margin 5 | independent | correlation 0.1 | correlation 0.3 |
|---|---|---|---|
| False alarm, nothing changed, pass rate 98% | 0.2% | 1.6% | 5.0% |
| 95% | 2.9% | 7.1% | 13.1% |
| 90% | 10.1% | 16.1% | 23.1% |
| **Catches a 10-point drop** (from 95%) | 65.3% | 62.1% | 58.7% |
| **Catches a 15-point drop** (from 95%) | 88.5% | 83.1% | 76.4% |
| **Catches a 20-point drop** (from 95%) | 97.3% | 93.9% | 87.9% |

With one task (24 answers, margin 4, from 95%): 1.7% / 5.3% / 10.2% false alarms, and a 20-point drop is caught 79.6% / 73.8% / 66.9% of the time.

| G-a soft, 99 checks, margin 10, v1 passing 90% | independent | correlation 0.3 |
|---|---|---|
| False alarm, nothing changed | 0.6% | 3.9% |
| Catches a 10-point drop | 45.1% | 46.3% |
| Catches a 15-point drop | 79.7% | 72.2% |
| Catches a 20-point drop | 95.6% | 88.8% |

If both versions pass only 70%, false alarms are 5.2% / 12.4%.

**False alarms on the hard rule.** One wrong hard check in 24 rewrites blocks a sound v2. If good rewrites trip some check by accident 0.5% of the time, that's 11.3% of releases; 1%: 21.4%; 2%: 38.4%. That's why hard checks are limited to failures nobody could argue with, and why the blind review above exists.

**The allowed re-run weakens the test.** If someone re-ran an unchanged v2, a 20-point drop (from 95%) would still be blocked 94.7% / 88.4% / 77.6% of the time (independent / 0.1 / 0.3), down from 97.3% / 93.9% / 87.9%. So the gate refuses a re-run of the same version.

A false alarm costs a re-run; it doesn't let a worse version out. The misses are the other direction: they are listed under what this eval can't claim.

| G-a hard: a defect that shows up in this share of rewrites | is seen if only one fixture can trigger it (3 runs) | is seen if any fixture can (24 runs) |
|---|---|---|
| 10% | 27.1% | 92.0% |
| 20% | 48.8% | 99.5% |
| 30% | 65.7% | 100% |
| 50% | 87.5% | 100% |

## Claim rules ("better")

Each claim is separate from the release rule and optional. v2 can ship without either.

**"Better than v1"** and **"beats a plain request"** use the same rule, on the first held-out run only:
- Each of the 8 fixtures is won, tied or lost. Rewrites: whoever passes more neutral checks over 3 runs. Tasks: whoever gets more answers right, but only by more than 4 of 24; otherwise it's a tie.
- Ties are dropped. The claim holds only if an exact one-sided sign test gives p ≤ 0.05. That means wins–losses of **5–0, 6–0, 7–0, 8–0 or 7–1**, and nothing else.
- Anything else is reported as plain counts, for example "won 4, tied 3, lost 1", with no claim.

| | chance the claim holds |
|---|---|
| Neither is better, no ties (false claim) | 3.5% |
| Neither is better, half the fixtures tie (false claim) | 0.9% |
| v2 wins 70% of fixtures and loses 10% | 46.2% |
| v2 wins 80%, loses 10% | 59.5% |
| v2 wins 90%, loses 5% | 85.4% |

With two claims tested, the chance of at least one false claim is at most about 7% (twice 3.5%).

## Dev rules

- **Per PR:** on the fixtures it names, every hard check due by that PR must pass (`from` in each fixture says which PR a check is due in).
- **Release candidate:** every hard check on all 28 must pass.
- **After a hard failure:** either fix it, or show the check itself was wrong (recorded, with a test). It can't be re-rolled away. If it looks like chance, that fixture runs 3 more times, and all 3 must pass. All 4 results are reported.
- **Triggering:** 20 frozen messages (10 should trigger, 10 near misses) against 12 decoy skills, 3 runs, one call per run. The new description fails if it gets more than 3 of 30 fewer right triggers, or more than 3 of 30 extra false ones.

## If the release rule fails

Diagnose on dev only. One fix PR, then the release candidate's dev run again. Then the held-out set runs **once** more, for the changed v2 only, against the first v1 and original results (`gate.py --first`). A second failure stops the work and goes to the owner. Claims always come from the first run.

## What this eval can't claim (goes in the README)

- **It can't say v2 is as good as v1 in every case.** It says no large drop was found. A 10-point drop would be missed about 4 times in 10 on the tasks, and more than half the time on the requirement checks.
- **It can miss rare defects.** Something that goes wrong in 1 of 10 rewrites of one kind of file would probably not show up.
- **It can't say v2 gets more answers right than the original prompt.** The original should already score near 100% on these tasks. They can show harm, not improvement.
- **It says nothing about prompts unlike the 8 tested,** and nothing about other models than the one that ran it.
- **"Better than v1" and "beats a plain request" may not be provable with 8 fixtures even if true.** If the rule isn't met, the README gives the counts and makes no claim.
- **It can miss one kind of broken fence.** If a prompt in a three-backtick fence contains a bare three-backtick block, the reply reads as two separate blocks. It shows up only if the cut-off prompt also lost its input slot or a checked requirement.
- **Dev results aren't proof.** They're "passed x of 1 or 2 runs".
- **Triggering and invocation are simulated.** The eval doesn't run the real `/enhance` command in every app.

## What lean leaves out, and the risk of each

| Dropped from the full plan | Risk it leaves |
|---|---|
| Dev prompts' outputs run on real inputs (6 tasks) | Harm to code writing, summaries, bullet formats, dates or tool plans isn't measured. The held-out tasks cover JSON extraction and label choice only. |
| Full dev run on every PR | A side effect outside a PR's named fixtures is found only at the release candidate, when it's harder to trace. |
| v1 and v2 dev runs 2 and 3 | A fix that works most of the time can look solid. A defect in 30% of rewrites is seen in 2 runs only 51% of the time. |
| Margins tuned to measured pass rates and correlation | False alarms could be more common than planned: up to about 23% for G-b if the pass rate is 90%. That errs on the safe side. |
| 20 trigger messages in separate calls | Answers within one call may influence each other. It's the same for both versions. |

## Budget

Approved ceiling: about 6.7M leaf tokens, plus about 2.1M only if the held-out re-run is used. Work stops, and the orchestrator is told, if a batch goes more than 20% over its line, or before any batch that would pass the ceiling. `run.py` writes each call's tokens to a ledger. Measured rates: 15.4k per rewrite call (9 calls, all v1 turns included), 9.0k per task call (52 calls on short inputs).

| Line | Calls | Tokens |
|---|---|---|
| Harness proof: probe, 2 dry runs, 2 pilots, 1 instruction check | 75 | **0.85M spent** |
| Held-out sanity: original 3 × 16, worse prompt 1 × 16 | 64 | 0.58M |
| v1 on dev, 1 run | ≈51 | 0.79M |
| Trigger, v1 and v2 | 6 | 0.05M |
| Named fixtures, PR-B to PR-D | ≈54 | 0.83M |
| Release candidate on dev, 1 run | ≈51 | 0.79M |
| Held-out rewrites, 3 versions × 3 | ≈104 | 1.60M |
| Held-out task answers, 3 versions × 48 | 144 | 1.30M |
| **Forecast** | ≈549 | **≈6.8M, with no contingency left** |
| 10% contingency on what remains (enhance-D12) | | 0.6M |

Human rating: dropped (enhance-D2). Model judge: none.
