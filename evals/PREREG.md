# Pre-registration: Enhance 2.0.0 evaluation (lean design, enhance-D11)

**Status: waiting for approval.** The approved commit is recorded in `audit/00-HANDOFF.md` under "Owner decisions", and that commit is the pre-registration. No run that counts happens before it. Any later change needs a new review and is listed under Deviations in METHOD.md.

This file is complete on its own: every number that decides the release is here. `evals/stats.py` computes every probability exactly and prints the tables below. `evals/gate.py` applies the rules, so no one reads the results by eye.

## What is compared

| Name | What it is |
|---|---|
| v1 | the live skill at commit a32d304, sha256 `c5081aae…cc2f`, checked by the runner |
| v2 | the release candidate |
| plain request | no skill, just "Improve this prompt for Claude." plus the prompt or file path |
| original | the user's prompt, unchanged (task fixtures only) |

**Held-out set: decides the release.** 8 fixtures written by separate agents (`evals/heldout/SPEC.md`), sealed on branch `heldout-sealed`, with hashes in `evals/heldout/MANIFEST.sha256`. The session building the skill has committed to not reading them. The branch is public, so that is a promise, not a barrier. Two are tasks with 8 inputs each and a code grader. Six are rewrites with code-graded checks. v1, v2 and the plain request each run 3 times per fixture: 24 rewrites and 48 task answers per version. The original's 48 answers come from the sanity run below.

**Dev set: guides the work, decides nothing about the claims.** 28 fixtures in `evals/fixtures/dev/`. v1 runs once on all 28. Each PR runs v2 once on the fixtures its changes name. The release candidate runs once on all 28.

## How a run works

1. `run.py prep` puts each conversation and the skill file in a numbered folder. Order is shuffled with a fixed seed. Each version can be prepared on the held-out set once: `evals/heldout/RUNS.log` records every use, and prep refuses a repeat.
2. A workflow starts one fresh leaf agent per folder. Its prompt holds folder paths only and is the same for every version. Rewrite leaves can only read files; write-back fixtures add Write and Edit.
   Agent instructions load only when a session starts. So before a held-out run, one leaf of each type is asked for its first instruction sentence, and `run.py leafcheck` records it. Prep refuses without that record.
3. `run.py collect` reads the exact reply from the leaf's transcript. If a batch is run twice, the first finished reply counts, so nothing can be re-rolled.
4. **Finding the prompt** (same rules for every version, and the code isn't told which one it's reading):
   - the fenced block under an "Enhanced prompt"-style heading, else the longest fenced block. Blocks that keep the original's input slot come first. Score lines, empty blocks and the original quoted back don't count. Real v1 replies don't label the block, so v1 needs the second rule.
   - a code block inside the prompt doesn't end it, even if the outer fence is too short;
   - with no fence, the reply's text minus its opening line and closing notes, if it is about the original;
   - if two unlabelled blocks are of similar length, the pick is flagged, and the gate gives no verdict until a blind reviewer has confirmed it.
5. A reply that mostly asks questions gets one more turn: the fixture's fixed `answers.md`, the same for every version. Questions again after that, or no real prompt, is a hard failure.
6. For tasks, each input goes into the delivered prompt and a fresh leaf answers it. A prompt that lost its input slot fails all its inputs.
7. Code grades everything from the stored replies and finds each prompt again while doing so. The grading code is pinned by hash when a run is prepared. There is no model judge.

**When a leaf fails, the cause decides.**

| Cause | Examples | Result |
|---|---|---|
| the version | cut off at the token limit, empty answer, a tool or path outside its folder | that rewrite is a hard failure; a task answer is wrong for that input only. No retry |
| the harness | no transcript, API error, wrong agent type, files not read | retried up to 2 times, then no verdict |

The gate prints how many runs of each version didn't finish cleanly.

Each check carries a tag. **neutral**: any good rewrite passes, whoever wrote it. **style**: a guidance choice. **feature**: behaviour only v2 has. Features never count in a comparison. Every fixture also has three built-in neutral hard checks: a real prompt was delivered, the leaf finished cleanly, and the prompt's fence is intact.

## Before the comparison: is the held-out set able to detect anything?

| Check | Rule | If it fails |
|---|---|---|
| S-a | on each task, the original's pass rate (24 answers) beats a deliberately worse prompt's (8 answers) by 25 points or more | repair the fixture |
| S-b | on each task, the original gets at least 21 of 24 right, so a drop stands out from noise | repair the fixture |
| S-c | every check and grader passes a good answer and fails a bad one; every neutral check also passes a second good reply written without any skill's style | the seal tool refuses the set |

The tasks are built to notice a **damaged prompt**, not to be hard: short inputs, each decided by a specific rule in the prompt. A good prompt should score near 100%, and a rewrite that loses a rule gets the inputs that depend on it wrong.

**Changed on 2026-12-23, before any counted run.** A 16-call pilot of the first two sealed tasks, using only the original prompt, scored 16 of 16: they were long puzzles that couldn't show a damaged prompt. They were replaced. A second pilot on the new ones: the original got 16 of 16 and the worse prompt 5 of 16. The margin went from 8 to 5, because at scores near 95% a margin of 8 would have missed too many real drops. S-b used to ask for 10 to 20 of 24. Both pilots used the older leaf instructions, are in RUNS.log, and don't count.

A repair is made by a separate agent, sealed as a new commit, and logged by category only. A task that still fails is left out of the task rule and of the claims, and that is reported.

## Release rule ("no regression")

v2 is released only if **all three** hold on the held-out set:

| Rule | v2 fails if |
|---|---|
| **Hard** | on a neutral hard check that v1 passed in all 3 runs, v2 fails 2 or 3 of its 3 runs, or fails once and then again in 3 more rewrites of that fixture. If v1 failed the check too, v2 fails by failing in at least 2 more of the 3 runs than v1 |
| **Soft** | it passes more than `m` fewer neutral soft checks than v1, all fixtures pooled. These are mostly "this requirement survived". Style is reported but can't make up for a lost requirement |
| **Tasks** | it gets at least 5 fewer of 48 answers right than v1 |

- `m` = **10**, fixed before any run: the smallest margin with at most 5% false alarms if v1 and v2 both pass 90% of these checks and checks on one rewrite are correlated (0.3). The sealed set has 99 of them (33 per round of 8 fixtures) per version. The 90% is an assumption.
- **Why the hard rule asks for a repeat.** Blocking on a single slip would block a sound v2 about 21% of the time if either version slips in 1% of rewrites. With the repeat it is 0.9%. The README must mention a slip that doesn't repeat, and any other serious slip first seen during the repeats.
- **v1's own slips.** METHOD.md reports how often v1 fails hard checks on dev, and the whole-gate rate at that figure instead of the assumed 1%.
- **If the prompts trail the original.** v2 is judged against v1, because v1 is what users have today. v1 and v2 are also compared with the original prompt. If v2 gets at least 5 fewer of 48 right than the original, a passing v2 still waits for the owner's decision, and the README must say so. If v1 trails too, that is reported as a finding about the skill.
- **Wrong checks.** If v2's output looks right but a check fails it, a separate reviewer sees only the check and the output, not the version. If they find the check wrong, it is removed from the hard rule for every version, in the committed `evals/heldout/CHECK_OVERRIDES.json`. The gate then prints the verdict both before and after. METHOD.md lists each case.
- With only one usable task: 24 answers, margin 4. With none, hard or soft failures still fail v2; otherwise there is no verdict and the owner decides. Only the recorded sanity result can leave a task out.
- There is no verdict unless every version has exactly 3 finished runs per fixture with every check and answer present. The gate also refuses to run if the fixtures differ from the sealed manifest, v1 from its hash, the grading code from the pinned version, or the run isn't in RUNS.log.

**How often each rule is wrong.** Method: exact sums over every possible outcome, no simulation. Answers and checks from one rewrite may succeed or fail together, because one bad rewrite spoils all of them. How strongly isn't known in advance, so each table shows independent results and correlations of 0.1, 0.3 and 0.5. Similarity between different rewrites of the same fixture is not modelled and would raise the false alarms. METHOD.md will report the correlation actually measured on v1.

| Whole gate: a v2 no worse than v1 is blocked | |
|---|---|
| Central case: tasks 95% (correlation 0.1), soft checks 90% (0.3), hard slips in 1% of rewrites | **9.7%** |
| Tasks more correlated (0.3) | 14.8% |
| Hard slips in 2% of rewrites | 12.0% |
| Task pass rate 90% | 15.8% |

| Tasks, 48 answers, margin 5 | independent | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|
| False alarm, both at 98% | 0.1% | 1.3% | 4.3% | 6.8% |
| Both at 95% | 1.8% | 5.2% | 10.6% | 14.5% |
| Both at 90% | 6.2% | 11.6% | 18.2% | 22.3% |
| **Catches a 10-point drop** (from 95%) | 53.5% | 51.9% | 50.3% | 49.5% |
| **Catches a 15-point drop** (from 95%) | 80.4% | 74.2% | 67.8% | 64.2% |
| **Catches a 20-point drop** (from 95%) | 93.8% | 88.1% | 80.6% | 75.8% |
| One task, margin 4: false alarm at 95% | 1.1% | 4.0% | 8.5% | 11.1% |
| One task: catches a 20-point drop | 70.5% | 65.4% | 60.0% | 56.8% |

| Soft checks, 99, margin 10, v1 at 90% | independent | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|
| False alarm | 0.6% | 1.6% | 3.9% | 6.2% |
| Catches a 10-point drop | 45.1% | 45.6% | 46.3% | 46.7% |
| Catches a 15-point drop | 79.7% | 76.4% | 72.2% | 69.5% |
| Catches a 20-point drop | 95.6% | 93.1% | 88.8% | 85.4% |

| Hard rule: a defect v1 doesn't have, in this share of v2's rewrites | seen at least once in one fixture's 3 runs | blocked if only that fixture can show it | blocked if any of the 8 can |
|---|---|---|---|
| 10% | 27.1% | 9.4% | 54.5% |
| 20% | 48.8% | 29.1% | 93.6% |
| 30% | 65.7% | 50.6% | 99.6% |
| 50% | 87.5% | 82.8% | 100.0% |
| 80% | 99.2% | 99.1% | 100.0% |

**How often the owner has to decide although nothing changed.** The original's score is fixed by the sanity run, so if rewriting in general costs a few points, a v2 no worse than v1 can still trail it.

| Original's score, of 48 | a version right this often | independent | 0.1 | 0.3 |
|---|---|---|---|---|
| 48 | 97% | 1.4% | 4.8% | 9.6% |
| 48 | 95% | 9.1% | 14.2% | 19.2% |
| 48 | 92% | 33.8% | 34.8% | 35.6% |
| 47 | 97% | 0.3% | 2.2% | 6.1% |
| 47 | 95% | 3.2% | 7.6% | 13.2% |
| 47 | 92% | 18.3% | 22.8% | 26.9% |
| 46 | 97% | 0.1% | 0.9% | 3.6% |
| 46 | 95% | 0.9% | 3.9% | 8.7% |
| 46 | 92% | 8.6% | 14.0% | 19.7% |

In the central case, a v2 no worse than v1 passes with nothing left for the owner to decide 81.8% / 87.0% / 89.2% of the time, if the original scored 48 / 47 / 46.

## Claim rules ("better")

Each claim is separate from the release rule and optional. v2 can ship without either. The gate also counts them when it fails v2.

**"Better than v1"** and **"beats a plain request"** use the same rule, on the first held-out run only:
- Each of the 8 fixtures is won, tied or lost. Rewrites: whoever passes more neutral checks over 3 runs. Tasks: whoever gets more answers right, but only by more than 4 of 24; otherwise it's a tie.
- Ties are dropped. The claim holds only if an exact one-sided sign test gives p ≤ 0.05. That means wins–losses of **5–0, 6–0, 7–0, 8–0 or 7–1**, and nothing else.
- Either way, the counts are reported as won, tied and lost.

False claims: at most 3.5% each, so at most about 7% for the two together.

**Neither claim is likely to be reachable.** Most tasks will tie, and a good plain request or v1 already passes most neutral checks. If the rival passes 80 to 90% of the neutral checks and v2 passes 95%, the review put the chance of a claim at about 6 to 35%. The plain request stays because its counts are worth reporting, whichever way they go.

## Dev rules

- **Per PR:** on the fixtures it names, every hard check due by that PR must pass (`from` in each fixture says which PR a check is due in).
- **Release candidate:** every hard check on all 28 must pass. Checks for score wording and "Test it", which PR-D asks for on every fixture, are read from this run.
- **After a hard failure:** either fix it, or show the check itself was wrong (recorded, with a test). It can't be re-rolled away. If it looks like chance, that fixture runs 3 more times, and all 3 must pass. All 4 results are reported.
- **Triggering:** 20 frozen messages (10 should trigger, 10 near misses) against 12 decoy skills, 3 runs, one call per run. The new description fails if it gets more than 3 of 30 fewer right triggers, or more than 3 of 30 extra false ones. A failure means rewriting the description and testing the new text; it doesn't block anything else. An equally good description fails 12.4% of the time at 90% right and 10% false, or 34.6% if answers within a call are correlated (0.3).

## If the release rule fails

Diagnose on dev only. One fix PR, then the release candidate's dev run again. Then the held-out set runs **once** more, for the changed v2 only, against the first v1 results (`gate.py --first`). Prep allows this only after the gate has logged a failure, and only once. A second failure stops the work and goes to the owner. Claims always come from the first run.

Two tries are easier to pass than one. If a cosmetic change were re-run, a 20-point drop would still be caught 88.6% / 79.3% / 67.6% / 60.4% of the time, down from the table above. The code can't tell a cosmetic change from a real fix, so the fix PR's review has to.

## What we may say

The README's measured block must hold exactly the sentences the gate writes to `evals/results/gate.json`; CI checks it.

| Outcome | Sentence |
|---|---|
| Pass | "On 8 test prompts the author of the skill never read, we found no large drop from version 1 to version 2." plus the three task scores |
| v2 trails the original | "Version 2's rewrites answered worse than the original prompts on these tasks." |
| Both trail it | "Both versions' rewrites answered worse than the original prompts on these tasks." |
| A hard slip that didn't repeat | "N serious slip(s) in version 2 did not repeat in 3 more tries." |
| A different hard check failed during the repeats | "N other serious slip(s) showed up during those extra tries." |
| A claim holds | "Version 2 beat …: it won W prompts, tied T and lost L." |
| A claim doesn't hold | "Against …, version 2 won W prompts, tied T and lost L, which is not enough to call it better." |
| Always | "A 10-point drop would have been missed about half the time." |
| Fail or no verdict | nothing; there is no release |

A fix shown only on dev is described as "passed x of 1 or 2 runs", never as proven.

## What this eval can't claim (goes in the README)

- **It can't say v2 is as good as v1 in every case.** It says no large drop was found. A 10-point drop would be missed about half the time.
- **It can miss rare defects.** Something that goes wrong in 1 of 10 rewrites of one kind of file would probably not show up, or not repeat.
- **It can't say v2's rewrites get more answers right than the original prompt.** The original should already score near 100% on these tasks. They can show harm, not improvement.
- **It says nothing about prompts unlike the 8 tested,** and nothing about other models than the one that ran it.
- **"Better than v1" and "beats a plain request" probably can't be shown with 8 fixtures, even if true.**
- **The held-out set is public.** Not reading it was a commitment, not a barrier. The public manifest also lists file names, two of which hint at a fixture's subject.
- **Verify's own test runs were not exercised by the eval; only its refusals were.** Leaves can't start subagents in this environment.
- **One kind of broken fence can be misread.** If a prompt contains a code block with no language tag and the outer fence is too short, the reply reads as separate blocks. It shows up only through the slot or a lost requirement.
- **One dev grader (T3) runs model-written code on the same machine, without full isolation.** It is refused while a known folder with held-out text exists. Leaf transcripts, which hold such text after a held-out run, stay readable by path. The lean plan never runs this grader for a counted result.
- **Dev results aren't proof.** They're "passed x of 1 or 2 runs".
- **Triggering and invocation are simulated.** The eval doesn't run the real `/enhance` command in every app.

## What lean leaves out, and the risk of each

| Dropped from the full plan | Risk it leaves |
|---|---|
| Dev prompts' outputs run on real inputs (6 tasks) | Harm to code writing, summaries, bullet formats, dates or tool plans isn't measured. The held-out tasks cover JSON extraction and label choice only. |
| Full dev run on every PR | A side effect outside a PR's named fixtures is found only at the release candidate, when it's harder to trace. |
| v1 and v2 dev runs 2 and 3 | A fix that works most of the time can look solid. A defect in 30% of rewrites is seen in 2 runs only 51% of the time. |
| Margins tuned to measured pass rates and correlation | False alarms could be more common than the central case, as the tables show. |
| 20 trigger messages in separate calls | Answers within one call may influence each other. It's the same for both versions. |
| Verify's own runs | Its no-tools rule is untested. |

## Budget

`evals/budget.json` holds the plan and `run.py budget` shows it against what was used. **No ceiling is set until the owner answers enhance-D12**, and until then prep refuses any counted work.

- **Unit.** A leaf's tokens are the size of its last request: input, cached input and output. The ledger also records `tokens_processed`, which adds up every request and so counts re-read input again.
- **Both totals.** The plan is about 8.8M leaf tokens, which is about 17M processed tokens; the re-run reserve of 2.7M is about 5.5M processed. In the dry runs, rewrites processed 2.17 times their leaf tokens and task answers 1.44 times.
- **Not included:** the building session itself, the agents that wrote and reviewed fixtures (about 0.6M), an early general-purpose smoke test (about 0.19M), the one-call instruction checks (about 4k each), and the orchestrator's reviews.
- **Stops.** Work that is queued but not collected counts as spent. Prep, downstream, confirm, trigger and collect refuse to queue anything that would pass the ceiling, or take a line more than 20% over its plan. The "harness proof" line works only for dev runs, within its plan, and closes once a ceiling is set.
- **Measured rates:** v1 rewrite 15.8k per call (mean of 10), plain request 9.5k (1 call), task answer 8.9k (mean of 13), all in `evals/runs/dry-run-*.csv`; one trigger call 9.9k (measured with a made-up description). v2 is planned at 18k, because its replies are longer. v1 and v2 are planned at 2 calls per rewrite, since v1 often asks questions first. The plain request is planned at 1.3; its one measured rewrite took 1.

Human rating: dropped (enhance-D2). Model judge: none.
