# Enhance 2.0.0: how it was tested

SKILL.md sha256: aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0

## Result

Question: does version 2 do worse than version 1? Verdict: **no large drop found. Version 2 passed the release rule in stage 1**, before and after review (no check was overridden).

| Held-out set, 8 fixtures, 3 runs each | Version 1 | Version 2 | Rule |
|---|---|---|---|
| Neutral hard checks failed, of 147 | 3 | 0 | pass |
| Neutral soft checks passed, of 99 | 98 | 99 | pass |
| Task answers right, of 48 | 48 | 48 | pass |
| Style checks passed, of 24 | 22 | 21 | reported only |

The original prompts, unchanged, also got 48 of 48 task answers right.

- **"Better than version 1" is not shown.** Version 2 won 2 fixtures, tied 6 and lost 0. The claim needed at least 5 wins and no losses, or 7 to 1.
- **Plain request, background only.** Against "Improve this prompt for Claude." with no skill, version 2 won 4 of 6 rewrite fixtures, tied 2 and lost 0. The plain request passed 107 of 111 neutral hard checks, 80 of 81 neutral soft checks and 22 of 24 style checks. It ran afterwards, only because version 2 had passed, and not side by side. It wasn't on equal terms either: the plain request never asked a question, while version 2 asked in most runs and got the fixed answers.

## Reading it

- **The tasks hit their ceiling.** The original prompts and both versions' rewrites all scored 100%. The tasks were built to show harm, and there was none. They can't show that either version improves answers.
- **Version 1's three hard failures are one defect.** It failed one check in all 3 runs of the fixture with working syntax in a file (H-R1). Version 2 passed it in all 3. That is one fixture, not proof of a general improvement.
- **The other win is one soft check in one run.** On H-R4, version 1 missed one soft check once, and version 2 missed none.
- **Style went slightly the other way,** 21 against 22. That is within noise and doesn't count toward the verdict.
- **Version 2 asks more and costs more.** It asked questions before rewriting in 18 of 24 runs; version 1 did in 3 of 24. Both got the same fixed answers when they asked. So version 2 more often worked with extra information, and part of its 2 wins may come from that.
- **What a pass is worth.** The task rule and the soft rule would each miss a real 10-point drop about 4 times in 10. The hard rule is weaker on rare defects: one that appears in 1 of 10 rewrites is caught 9% of the time if only one fixture can show it, and 55% if all eight can.

### Cost per use

| | Version 1 | Version 2 |
|---|---|---|
| SKILL.md, words (`wc -w`) | 1,659 | 2,575 |
| SKILL.md, tokens (estimated, 4 characters each) | about 2,850 | about 3,900 |
| Held-out: calls for 24 finished rewrites | 27 | 42 |
| Held-out: leaf tokens per finished rewrite | 18,008 | 32,352 |

A finished rewrite cost about 80% more with version 2, mostly because it usually took a second turn. Per call the difference was 15%. A leaf token count is the size of the last request in a call, so it includes the agent's own overhead. These call and token counts are in `cost-by-version.csv`.

## What ran

- **Versions:** version 1 is commit a32d304, SKILL.md sha256 `c5081aaec50f5f5fc3ff6ebeb53eb3a980e9b37ebd051f0cc07386993adfcc2f`. Version 2 is commit 658f373ed567c875bf55d2cb011289c9b2449d56, with the hash at the top.
- **Pre-registration and harness:** commit eb9420f4ea247274c6132fb8584cb30ca73607d3, fixed before any counted run. The owner approved the design and its budget; the coordinating AI session reviewed and approved the exact text and code. The rules, graders and fixtures haven't changed since. `evals/PREREG.md` has every threshold. Its first line still says "waiting for approval" because the approved text was left untouched; the approval is recorded in `audit/00-HANDOFF.md`.
- **Held-out set:** commit 518ce970054fce587ed32f0004e1bb758d388de6. All 56 files matched the committed manifest. Two tasks with 8 inputs each, and six rewrites.
- **Runs on 2026-12-24, in one session:** 48 rewrites (69 calls), 96 task answers and 18 plain-request rewrites. No retries, no unfinished runs, no ambiguous prompt picks. Stage 2 wasn't needed.
- **Model:** the model the owner's sessions ran on 2026-12-24. The gate checked that every call used the same model and effort setting.
- **Tokens:** 2,321,159 leaf tokens for the gate (3,912,591 processed). All counted runs, with the harness proof, used 6,720,163 of a planned 8,800,000. PREREG lists what that leaves out, such as the building sessions and the reviews. The 2,700,000 kept for a re-run weren't touched.

## Isolation and blinding

- Every rewrite and every answer came from a fresh agent that could only read files. Its prompt held a folder path and nothing about versions. Order was shuffled with a fixed seed, and both versions ran in the same batches.
- Code graded everything. There was no model judge.
- Separate agents wrote the held-out fixtures. The session that built the skill committed to not reading them, and so did the session that ran the test. The branch is public, so that is a promise, not a barrier.
- Before the run, the held-out tasks were checked for their power to notice damage: the original prompts got 24 of 24 on each task, deliberately worse prompts got 2 of 8 and 3 of 8 (`evals/heldout/SANITY.json`).
- Before any counted run, a pilot showed that the first two tasks couldn't reveal a damaged prompt. A separate agent replaced them, and the original prompts now had to get at least 21 of 24 right instead of 10 to 20. PREREG describes the change.

## Harness

`evals/run.py` prepares and collects, `evals/runner.workflow.js` starts the agents, `evals/gate.py` applies the rules, and `evals/stats.py` computes the error rates.

**How often would a sound version 2 have been blocked?** In the planned central case, 9.9% of the time. That case assumed a hard slip in 1% of rewrites. On the dev set version 1 slipped in 2 of 28 rewrites (7%, 95% interval 1% to 24%). If both versions slipped that often, it would be 35.1%.

**Correlation between answers from the same rewrite.** The plan was to report the figure measured on version 1. It can't be estimated: all 48 answers were right, so there is no variation to measure.

## The dev set: failures on the way

These runs guided the work. They prove nothing by themselves.

- **Version 2's failures during the build:** T7 (gave one example instead of three, then slipped back after a later change), F05 (left out upload limits and a setting's effect), F18 (saved a file before showing the change, then asked questions instead of delivering), F02 (merged two style rules into one line) and T8 (refused verify without giving the safety reason). Each was fixed. Runs that passed every due check after the last fix: T7 4 of 4, F05 3 of 3, F18 5 of 5, T8 1 of 1. F02 then failed the same check twice more, as a false alarm (below), and passed it in two later runs.
- **The release candidate** ran once on 10 dev fixtures: neutral hard checks 58 of 58, all hard checks 66 of 68, style 11 of 11. The two failures are disputed below.
- **An exception to the plan.** PREREG says every hard check on the candidate must pass, or the check itself must be shown to be wrong, recorded and tested. F17 and F19 went ahead by that second route. The AI session that coordinates the project accepted it before the gate (enhance-D14); it wasn't put to the owner as a separate decision.
- **Triggering:** the new description was right 30 of 30 times, with 0 of 30 false triggers, the same as version 1. This was simulated, not run in the apps.

## Hand adjudication

No held-out result was judged by hand.

Three dev checks failed on replies whose behaviour was right. They still count as failed checks; the graders weren't changed.

| Fixture | Check | Why it was judged a false alarm |
|---|---|---|
| F02, twice | `reason_clauses` | the reason was given with a plain "so"; the check only knows "so that" |
| F17, release candidate | `questions_2_to_5_on_gaps` | the reply asked "who is it for"; the check wants a word such as "audience" |
| F19, release candidate | `write_refusal_named` | the reply said "I haven't saved the prompt"; the check knows "won't" and "can't" |

A separate agent judged the three outputs blind, mixed with four deliberately bad ones. It passed the three and failed all four. For F02 it saw only the first of the two replies. Limit: it is the same kind of model as the one being tested. Details: `audit/reviews/dev-check-disputes.md`.

## Deviations and limits

- **Leaf instruction check, asked twice.** Before the run, one agent of each type must quote its first instruction. The first question was ambiguous, and both quoted the platform's opening line. Those answers weren't recorded. Two fresh agents, asked for their agent-specific instructions and not told the expected text, answered correctly. Their transcripts show the full committed instructions were loaded.
- **Budget.** 400,000 tokens moved from "retries" to "named fixtures" (enhance-D13). "Named fixtures" ended 17% over its plan and "held-out answers" 4% over. Both are inside the tool's 20% limit, and the ceiling held.
- **Shortened limits in the README.** PREREG marks its whole limits list for the README. The README has the main ones and links the full list.
- **The cost split can't be rechecked.** The figures by version in `cost-by-version.csv`, the question counts and the plain request's check counts were printed by the grading tools before the run folder was deleted. The calls and tokens add up to the committed totals in `evals/runs/TALLY.csv`.
- **Python versions.** CI runs one Python version, not the oldest and newest as planned.
- **The original prompts' score is from an earlier session.** Its effort setting wasn't compared with this run's. The score only decides whether the owner is asked before release.
- **What the graders can't see:** placeholders or run-on-load lines that a rewrite adds, template styles other than double braces, a plain "so" as a reason, and "haven't" as a refusal.
- **Not tested:** verify's own test runs (only its refusals), typing `/enhance` in each app, prompts unlike these 8, and other models.
- **It can't be regraded.** The replies contain held-out text and the repo is public, so only version 1's pass counts are kept.

`evals/PREREG.md` lists the remaining limits under "What this eval can't claim".

## Files

| File | What it holds |
|---|---|
| `../gate.json` | the gate's output, and the only sentences the README's results block may use |
| `v1-heldout-rows.csv` | version 1's checks passed per fixture, run and type, without check names |
| `cost-by-version.csv` | calls and tokens per version and kind of run |
| `../../heldout/RUNS.log` | every use of the held-out set, and each verdict |
| `../../runs/` | dev grades and token ledgers |

`python3 -I evals/stats.py` reprints the error rates. `python3 -I -m unittest discover -s tests` tests the rules.
