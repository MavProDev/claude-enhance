# Pre-registration: Enhance 2.0.0 evaluation (Design A, "spend on doubt", enhance-D12)

**Status: waiting for approval.** The approved commit is recorded in `audit/00-HANDOFF.md` under "Owner decisions", and that commit is the pre-registration. No run that counts happens before it. Any later change needs a new review and is listed under Deviations in METHOD.md.

**The idea.** Run v1 and v2 side by side once. If a rule gives a clear answer, stop. Only where it is close, run v2 again, right away. It replaces a one-stage design that was approved but never run.

This file is complete on its own: every number that decides the release is here. `evals/stats.py` computes every probability exactly and prints the tables below. `evals/gate.py` applies the rules, so no one reads the results by eye.

## What is compared

| Name | What it is |
|---|---|
| v1 | the live skill at commit a32d304, sha256 `c5081aae…cc2f`, checked by the runner |
| v2 | the release candidate |
| plain request | no skill, just "Improve this prompt for Claude." plus the prompt or file path |
| original | the user's prompt, unchanged (task fixtures only) |

**Held-out set: decides the release.** 8 fixtures written by separate agents (`evals/heldout/SPEC.md`), sealed on branch `heldout-sealed`, with hashes in `evals/heldout/MANIFEST.sha256`. The session building the skill has committed to not reading them. The branch is public, so that is a promise, not a barrier. Two are tasks with 8 inputs each and a code grader. Six are rewrites with code-graded checks. In stage 1, v1 and v2 each run 3 times per fixture, shuffled into the same batches: 24 rewrites and 48 task answers per version. The original's 48 answers come from the sanity run below.

**Dev set: guides the work, decides nothing about the claims.** 28 fixtures in `evals/fixtures/dev/`. v1 runs once on all 28. Each PR runs v2 once on the fixtures its changes name. The release candidate runs once on 10 of them (see Dev rules).

## How a run works

1. `run.py prep` puts each conversation and the skill file in a numbered folder. Order is shuffled with a fixed seed, and v1 and v2 can only be prepared together. Each can be prepared on the held-out set once: `evals/heldout/RUNS.log` records every use, and prep refuses a repeat.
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
| the harness | no transcript, API error, wrong agent type, files not read, another model or effort setting than the first leaf | retried up to 2 times, then no verdict |

The gate prints how many runs of each version didn't finish cleanly.

**One model, one effort setting.** Every leaf in a run must report the same model and effort as its first leaf; the gate also refuses a re-run on another one. The check happens at run time only. Neither value is printed or written to the repo. METHOD.md says "the model the owner's sessions ran on <date>".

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
| **Hard** | on a neutral hard check that v1 passed in all 3 runs, v2 fails 2 or 3 of its 3 runs, or fails once and then again in stage 2. If v1 failed the check too, v2 fails by failing in at least 2 more of the 3 runs than v1 |
| **Soft** | it passes clearly fewer neutral soft checks than v1, all fixtures pooled. These are mostly "this requirement survived". Style is reported but can't make up for a lost requirement |
| **Tasks** | it gets clearly fewer answers right than v1 |

"Clearly fewer" is decided in up to two stages:

| How far v2 is behind v1 | passes at once | fails at once | in between: stage 2, then fails if behind by |
|---|---|---|---|
| Tasks, of 48 answers | 1 or less | 8 or more | 4 or more |
| Tasks, if only one is usable, of 24 | 1 or less | 5 or more | 3 or more |
| Soft, of 99 checks | 5 or less | 12 or more | 8.5 or more |

- **Stage 2** is 3 more v2 rewrites: of the 2 task fixtures, with answers, if the task rule is undecided; of all 8, if the soft rule is; of the one fixture, if a hard check failed once. `run.py stage2` works out which from the gate's own rules; nobody chooses. v1 is not run again. After stage 2, v2's two stages together are compared with twice v1's stage 1 count, so the last column is on stage 1's scale.
- A rule settled in stage 1 stays settled. If any rule fails in stage 1, there is no stage 2.
- Stage 2 must start within a day of stage 1, on the same model and effort. If it can't, there is no verdict.
- The soft rule was chosen for the sealed set's 99 checks (33 per round of 8 fixtures) per version. The gate refuses any other number.
- **Why the hard rule asks for a repeat.** Blocking on a single slip would block a sound v2 about 21% of the time if either version slips in 1% of rewrites. With the repeat it is 0.9%. The README must mention a slip that doesn't repeat, and any other serious slip first seen in stage 2.
- **v1's own slips.** METHOD.md reports how often v1 fails hard checks on dev, and the whole-gate rate at that figure instead of the assumed 1%.
- **If the prompts trail the original.** v2 is judged against v1, because v1 is what users have today. v1 and v2 are also compared with the original prompt. If v2 gets at least 5 fewer of 48 right than the original (both stages averaged, if stage 2 ran), a passing v2 still waits for the owner's decision, and the README must say so. If v1 trails too, that is reported as a finding about the skill.
- **Wrong checks.** If v2's output looks right but a check fails it, a separate reviewer sees only the check and the output, not the version. If they find the check wrong, it is removed from the hard rule for every version, in the committed `evals/heldout/CHECK_OVERRIDES.json`. The gate then prints the verdict both before and after. METHOD.md lists each case.
- With no usable task, hard or soft failures still fail v2; otherwise there is no verdict and the owner decides. Only the recorded sanity result can leave a task out.
- There is no verdict unless both versions have exactly 3 finished stage 1 runs per fixture, and stage 2 its 3, with every check and answer present. The gate also refuses to run if the fixtures differ from the sealed manifest, v1 from its hash, the grading code from the pinned version, or the run isn't in RUNS.log.

**How often each rule is wrong.** Method: exact sums over every possible outcome, no simulation. Answers and checks from one rewrite may succeed or fail together, because one bad rewrite spoils all of them. How strongly isn't known in advance, so each table shows independent results and correlations of 0.1, 0.3 and 0.5. Similarity between different rewrites of the same fixture is not modelled and would raise the false alarms. METHOD.md will report the correlation actually measured on v1.

| Whole gate: a v2 no worse than v1 is blocked | |
|---|---|
| Central case: tasks 95% (correlation 0.1), soft checks 90% (0.3), hard slips in 1% of rewrites | **9.9%** |
| Tasks more correlated (0.3) | 14.1% |
| Hard slips in 2% of rewrites | 12.2% |
| Task pass rate 90% | 16.8% |
| Soft pass rate 80% | 16.3% |

The rules were chosen to keep the central case under 10%, so there is no slack: noisier results block a sound v2 more often.

| Tasks, 48 answers | independent | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|
| False alarm, both at 98% | 0.0% | 0.5% | 2.0% | 3.5% |
| Both at 95% | 1.4% | 4.2% | 8.6% | 11.5% |
| Both at 90% | 6.3% | 11.5% | 18.0% | 21.7% |
| **Catches a 10-point drop** (from 95%) | 66.9% | 62.6% | 58.1% | 54.9% |
| **Catches a 15-point drop** (from 95%) | 91.0% | 84.4% | 76.5% | 71.3% |
| **Catches a 20-point drop** (from 95%) | 98.4% | 94.6% | 87.7% | 82.5% |
| Stage 2 needed, nothing changed | 23.5% | 27.0% | 27.3% | 24.3% |
| Stage 2 needed, 10-point drop | 70.2% | 58.4% | 45.9% | 37.8% |
| One task: false alarm at 95% | 1.0% | 3.5% | 7.6% | 10.1% |
| One task: catches a 20-point drop | 85.0% | 78.2% | 70.1% | 64.0% |

| Soft checks, 99, v1 at 90% | independent | 0.1 | 0.3 | 0.5 |
|---|---|---|---|---|
| False alarm | 1.0% | 2.2% | 5.2% | 8.0% |
| False alarm, both at 80% | 4.6% | 7.2% | 11.9% | 15.5% |
| Catches a 10-point drop | 64.9% | 62.9% | 60.4% | 58.9% |
| Catches a 15-point drop | 92.9% | 89.6% | 84.5% | 80.8% |
| Catches a 20-point drop | 99.3% | 98.2% | 95.5% | 92.8% |
| Stage 2 needed, nothing changed | 9.2% | 11.8% | 14.8% | 16.1% |
| Stage 2 needed, 10-point drop | 44.0% | 39.1% | 32.8% | 28.8% |

In the central case, if v2 drops 10 points on both, at least one of the two rules catches it 85.2% of the time. One of them needs stage 2 37.8% of the time for a sound v2, and 72.1% after such a drop. A sound v2 also needs a hard check repeated about 21% of the time.

| Hard rule: a defect v1 doesn't have, in this share of v2's rewrites | seen at least once in one fixture's 3 runs | blocked if only that fixture can show it | blocked if any of the 8 can |
|---|---|---|---|
| 10% | 27.1% | 9.4% | 54.5% |
| 20% | 48.8% | 29.1% | 93.6% |
| 30% | 65.7% | 50.6% | 99.6% |
| 50% | 87.5% | 82.8% | 100.0% |
| 80% | 99.2% | 99.1% | 100.0% |

**How often the owner has to decide although nothing changed.** The original's score is fixed by the sanity run, so if rewriting in general costs a few points, a v2 no worse than v1 can still trail it. The table is for stage 1 alone; when stage 2 runs, both stages count, which lowers these a little.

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

In the central case, a v2 no worse than v1 passes with nothing left for the owner to decide 86.2% / 89.0% / 89.8% of the time, if the original scored 48 / 47 / 46.

## The claim "better than v1", and the plain request

**"Better than v1"** is separate from the release rule and optional; v2 can ship without it. It uses stage 1 of the first held-out run only:
- Each of the 8 fixtures is won, tied or lost. Rewrites: whoever passes more neutral checks over 3 runs. Tasks: whoever gets more answers right, but only by more than 4 of 24; otherwise it's a tie.
- Ties are dropped. The claim holds only if an exact one-sided sign test gives p ≤ 0.05. That means wins–losses of **5–0, 6–0, 7–0, 8–0 or 7–1**, and nothing else. If neither is better, it holds at most 3.5% of the time.
- **It probably can't be reached.** Most tasks will tie, and v1 already passes most neutral checks. If v1 passes 80 to 90% of them and v2 95%, the review put the chance at about 6 to 35%.

**The plain request** ("Improve this prompt for Claude.") runs only after v2 has passed: 3 rewrites on each of the 6 rewrite fixtures, no task answers. It is reported as won, tied and lost, and **no claim is made from it**: it isn't run side by side with v2, and it only exists when v2 did well, which favours v2.

## Dev rules

- **Per PR:** on the fixtures it names, every hard check due by that PR must pass (`from` in each fixture says which PR a check is due in).
- **Release candidate:** one run on F03, F08, F09, F10, F14, F16b, F17, F18, F19 and T4. Every hard check on them must pass. They cover behaviour the held-out set can't show (fences, prefill, picking the prompt from a conversation, asking or not asking, refusing to write) or that no PR names. PR-D's score wording and "Test it" are checked on these 10 plus its own 5 (F01, F05, F07, F11, T8).
- **After a hard failure:** either fix it, or show the check itself was wrong (recorded, with a test). It can't be re-rolled away. If it looks like chance, that fixture runs 3 more times, and all 3 must pass. All 4 results are reported.
- **Triggering:** 20 frozen messages (10 should trigger, 10 near misses) against 12 decoy skills, 3 runs, one call per run. The new description fails if it gets more than 3 of 30 fewer right triggers, or more than 3 of 30 extra false ones. Both must run on the same model and effort, so v1's 3 calls are repeated if that changed in between. A failure means rewriting the description and testing the new text; it doesn't block anything else. An equally good description fails 12.4% of the time at 90% right and 10% false, or 34.6% if answers within a call are correlated (0.3).

## If the release rule fails

Diagnose on dev only. One fix PR, then the release candidate's dev run again. Then the held-out set runs **once** more, for the changed v2 only, against the first v1 results (`gate.py --first`), with the same two stages. Prep allows this only after the gate has logged a failure, and only once. A second failure stops the work and goes to the owner. The claim always comes from the first run.

- The re-run has its own reserve of 2.7M tokens. If it would pass that, it stops without a verdict and the owner decides.
- It is the one comparison where v1 and v2 don't run side by side. The gate refuses it if the model or effort differs, but can't see other changes in the service.
- Two tries are easier to pass than one. The code can't tell a cosmetic change from a real fix, so the fix PR's review has to.

## Later versions

A later version is always compared with a fresh v1 run beside it, about 1.2M tokens per release. This run's v1 results are stored as pass/fail rows for reference, never reused as the comparison. What lasts is the harness, the sealed set, the graders and the measured noise levels.

## What we may say

The README's measured block must hold exactly the sentences the gate writes to `evals/results/gate.json`; CI checks it.

| Outcome | Sentence |
|---|---|
| Pass | "On 8 test prompts the author of the skill never read, we found no large drop from version 1 to version 2." plus the three task scores |
| Stage 2 ran on the tasks | "That was close, so version 2 rewrote those prompts again: N of 48 right." |
| v2 trails the original | "Version 2's rewrites answered worse than the original prompts on these tasks." |
| Both trail it | "Both versions' rewrites answered worse than the original prompts on these tasks." |
| A hard slip that didn't repeat | "N serious slip(s) in version 2 did not repeat in 3 more tries." |
| A different hard check failed in stage 2 | "N other serious slip(s) showed up during those extra tries." |
| Better than v1 | "Version 2 beat version 1: it won W prompts, tied T and lost L." |
| Not shown | "Against version 1, version 2 won W prompts, tied T and lost L, which is not enough to call it better." |
| Plain request | "Against simply asking for a better prompt, version 2 won W of 6 prompts, tied T and lost L. We ran that comparison afterwards, only because version 2 had passed, so it is background, not proof." |
| Always | "A 10-point drop would have been missed about 4 times in 10." |
| Fail or no verdict | nothing; there is no release |

A fix shown only on dev is described as "passed x of 1 or 2 runs", never as proven.

## What this eval can't claim (goes in the README)

- **It can't say v2 is as good as v1 in every case.** It says no large drop was found. A 10-point drop would be missed about 4 times in 10 by each rule.
- **It can miss rare defects.** Something that goes wrong in 1 of 10 rewrites of one kind of file would probably not show up, or not repeat.
- **It can't say v2's rewrites get more answers right than the original prompt.** The original should already score near 100% on these tasks. They can show harm, not improvement.
- **It says nothing about prompts unlike the 8 tested,** and nothing about other models than the one that ran it.
- **"Better than v1" probably can't be shown with 8 fixtures, even if true.** The comparison with a plain request is background, not proof.
- **The original prompt's score is older than the rest.** It comes from the sanity run, which may have used another model or effort setting than the final test. That comparison only decides whether the owner is asked, not whether v2 passes.
- **It can't rule out a change in the service between stages.** Stage 2 runs v2 alone. The model, effort and time limit are checked; anything else isn't.
- **Stored held-out results can't be graded again later.** Only pass/fail rows are kept, because the replies contain sealed text and the repo is public.
- **The held-out set is public.** Not reading it was a commitment, not a barrier. The public manifest also lists file names, two of which hint at a fixture's subject.
- **Verify's own test runs were not exercised by the eval; only its refusals were.** Leaves can't start subagents in this environment.
- **One kind of broken fence can be misread.** If a prompt contains a code block with no language tag and the outer fence is too short, the reply reads as separate blocks. It shows up only through the slot or a lost requirement.
- **One dev grader (T3) runs model-written code on the same machine, without full isolation.** It is refused while a known folder with held-out text exists. Leaf transcripts, which hold such text after a held-out run, stay readable by path. The lean plan never runs this grader for a counted result.
- **Dev results aren't proof.** They're "passed x of 1 or 2 runs".
- **Triggering and invocation are simulated.** The eval doesn't run the real `/enhance` command in every app.

## What the design leaves out, and the risk of each

| Left out | Risk it leaves |
|---|---|
| Dev prompts' outputs run on real inputs (6 tasks) | Harm to code writing, summaries, bullet formats, dates or tool plans isn't measured. The held-out tasks cover JSON extraction and label choice only. |
| Full dev run on every PR | A side effect outside a PR's named fixtures is found late, when it's harder to trace, or not at all. |
| The release candidate on the other 18 dev fixtures | 5 are covered by PR-D's own run. A late change could break one of the other 13 unnoticed, unless the held-out set shows it. |
| Task answers for the plain request | We can't say whether simply asking gives prompts that answer as well. |
| A second v1 run in stage 2 | See "a change in the service" above. One extra run was considered, but would catch a real 10-point change only about 30% of the time. |
| v1 and v2 dev runs 2 and 3 | A fix that works most of the time can look solid. A defect in 30% of rewrites is seen in 2 runs only 51% of the time. |
| Margins tuned to measured pass rates and correlation | False alarms could be more common than the central case, as the tables show. |
| 20 trigger messages in separate calls | Answers within one call may influence each other. It's the same for both versions. |
| Verify's own runs | Its no-tools rule is untested. |

## Budget

`evals/budget.json` holds the plan and `run.py budget` shows it against what was used. The ceiling is **8.8M leaf tokens** (enhance-D12, approved 2026-12-24).

- **Unit.** A leaf's tokens are the size of its last request: input, cached input and output. The ledger also records `tokens_processed`, which adds up every request and so counts re-read input again.
- **Expected and worst case.** A sound v2 should use about 7.8M leaf tokens (about 15M processed). The plan's lines add up to 8.8M (about 17M processed), which covers stage 2 for every rule. The re-run reserve of 2.7M (about 5.5M processed) is separate. In the dry runs, rewrites processed 2.17 times their leaf tokens and task answers 1.44 times.
- **Not included:** the building session itself, the agents that wrote and reviewed fixtures (about 0.6M), an early general-purpose smoke test (about 0.19M), the one-call instruction checks (about 4k each), and the orchestrator's reviews.
- **Stops.** Work that is queued but not collected counts as spent. Prep, downstream, stage2, trigger and collect refuse to queue anything that would pass the ceiling, or take a line more than 20% over its plan. The "harness proof" line works only for dev runs, within its plan, and closes once a ceiling is set.
- **Measured rates:** v1 rewrite 15.8k per call (mean of 10), plain request 9.5k (1 call), task answer 8.9k (mean of 13), all in `evals/runs/dry-run-*.csv`; one trigger call 9.9k (measured with a made-up description). v2 is planned at 18k, because its replies are longer. v1 and v2 are planned at 2 calls per rewrite, since v1 often asks questions first. The plain request is planned at 1.3; its one measured rewrite took 1.

Human rating: dropped (enhance-D2). Model judge: none.
