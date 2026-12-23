# Design A, "Spend on doubt": costing and rulings (2026-12-23)

**Status: waiting for the owner's answer on the budget. Nothing is built.** It would replace the lean rules in `evals/PREREG.md`, which stay the approved text (a2b3397) until then.

**Idea.** Run v1 and v2 side by side once. If a rule is clear, stop. Only if it lands in a grey zone, run v2 three more times on those fixtures, right away in the same session.

## Rules

| | Pass at once if v2 is behind v1 by | Fail at once if behind by | After stage 2, fail if behind by (scaled back to 48 or 99) |
|---|---|---|---|
| Tasks, of 48 | 1 or less | 8 or more | 4 |
| Soft checks, of 99 | 5 or less | 12 or more | 8.5 |

- Stage 1: v1 and v2, 3 runs each on all 8 sealed fixtures, shuffled into the same batches, with task answers.
- Stage 2 on a tasks grey zone: v2 × 3 on the 2 task fixtures, with answers. On a soft grey zone: v2 × 3 on all 8. A rule decided at stage 1 keeps its verdict.
- The hard rule stays as it is, including its repeat.

## Rates, exact, central case (tasks 95%, correlation 0.1; soft 90%, 0.3; hard slips 1%)

| | Lean | Design A |
|---|---|---|
| A sound v2 is blocked | 9.7% | 9.9% |
| Same, tasks 90% right / soft checks 80% | 15.8% / 14.7% | 16.8% / 16.3% |
| Task rule catches a 10 / 20-point drop | 51.9% / 88.1% | 62.6% / 94.6% |
| Soft rule catches a 10 / 20-point drop | 46.3% / 88.8% | 60.4% / 95.5% |
| Either catches it, if both drop 10 | 74.2% | 85.2% |
| Stage 2 needed: sound v2 / v2 down 10 points | n/a | 37.8% / 72.1% |

`two_stage.py` computes them; for example `two_stage(TASK*2, 3, .85, .95, .1, 8, 1, 4.0, 3, 0)` gives the task rule's rate for a 10-point drop.

## Cost, thousands of leaf tokens

| Line | Tokens |
|---|---|
| Harness proof (spent) | 863 |
| Sanity | 589 |
| v1 on dev | 916 |
| Trigger | 100 |
| Named fixtures per PR | 1,152 |
| Release candidate on 10 dev fixtures | 378 |
| Final rewrites, v1 and v2 | 1,622 |
| Final answers, v1 and v2 | 883 |
| Plain-request rewrites, 6 fixtures × 3, after a pass | 222 |
| Retries: dev repeats 324, redone PR fixtures 346, harness failures 90 | 760 |
| **Before stage 2** | **7,486** |
| Stage 2, expected for a sound v2 / worst case | 317 / 1,306 |
| **Total, expected / worst case** | **7,803 / 8,791** (processed: about 15.1M / 17.0M) |

## Rulings (orchestrator, pending the owner's yes)

1. No v1 sentinel. Stage 2 runs right after stage 1 in the same session. Rows with a different model or effort are refused.
2. v1's stored results are for reference only. Every released version is compared with a fresh v1 run beside it (about 1.2M per release). What lasts is the harness, the sealed set, the graders and the measured noise levels.
3. The "beats a plain request" claim is dropped. Won, tied and lost counts only, labelled as run after a pass and not interleaved.
4. No model identity in the repo, not even as a hash. Sameness is enforced at run time only. METHOD says "the model the owner's sessions ran on <date>".
5. Stored held-out results are pass/fail rows only, so they can't be regraded later. List it as a limit.
6. PREREG states the false-fail rates for tasks at 90% and soft checks at 80%.
7. Release candidate on dev: F03, F08, F09, F10, F14, F16b, F17, F18, F19 and T4, plus PR-D's 5 named fixtures from PR-D's own run. PR-D's "all fixtures" criterion is amended to match, and the lost coverage is listed as a limit.
8. The re-run reserve stays at 2.7M. A re-run that reaches it stops without a verdict, and the owner decides.

## Once the owner says yes

Set the ceiling to 8.8M. Implement this in PREREG, `gate.py`, `stats.py`, `run.py` and `budget.json`, with tests. Push, and send the orchestrator the head SHA for a focused review of the PREREG diff. The counted session starts after that.
