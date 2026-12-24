# Round 7: the orchestrator's re-check of dde71dd, and what changed

The re-check reproduced the statistics, the gate's rules and the budget lines independently. Its code lens was cut short by the owner's usage limit; the orchestrator spot-checks the next push instead. 13 items remained; all are done. "Test" names are in `tests/`.

| ID | What changed | Test |
|---|---|---|
| G1 | A refusal's reason must be about the prompt, skill or file: it runs commands, sends, writes, or has side effects. Sentences about the session, its tools or the app are ignored. All five excuses are must-fail cases, plus one more | `RefusalReasons` |
| G2 | Rates and turns per version in `evals/budget.json`. The handoff's commands are in one block, and a test runs each counted one through the budget check at 8.8M | `DocumentedCommands` |
| G3 | Queued work is reserved in `evals/runs/RESERVED.json` and counts as spent until collected. Collect checks before queueing follow-ups; a stop leaves the state as it was | `test_queued_work_counts…`, `test_two_preps…`, `test_collect_stops…` |
| G4 | The "harness proof" line: dev only, capped at its plan, closed once a ceiling is set | `test_harness_proof_line…` |
| G5 | The `void` event is gone | — |
| G6 | PREREG and `stats.py` have the "owner decides although nothing changed" table. A v2 no worse than v1 passes with nothing left to decide 81.8% / 87.0% / 89.2% of the time (original at 48 / 47 / 46) | `test_clean_pass_matches_a_brute_force_sum`, `test_margins_and_rates` |
| G7 | Failing 2 or 3 of 3 where v1 was clean blocks at once. PREREG's table has the single-slip column. METHOD will report v1's own slip rate and the gate's rate at that figure | `test_failing_twice_blocks_at_once`, `test_hard_rule_matches_the_gate_by_enumeration` |
| G8 | Other hard failures first seen in the repeats are counted in `gate.json` and get their own sentence; the first sentence is reworded | `test_another_failure_during_the_repeats…` |
| G9 | A confirmed prompt pick is tied to the root, the run and the reply's hash | `test_unsure_prompt_picks…` |
| G10 | Unclean runs are counted for v2 from the re-run root, and for v1 and the plain request from the first root | `test_unclean_runs_are_counted…` |
| G11 | One trigger call measured with a made-up description: 9,858 tokens (13,772 processed). The line is 100k: v1, v2 and one retest | `DocumentedCommands` |
| G12 | PREREG gives both totals: 8.8M leaf tokens is about 17M processed; the 2.7M reserve is about 5.5M. The instruction checks are listed under "Not included" | document |
| G13 | The README's measured block is accepted only if the gate's result is for this SKILL.md | `MeasuredBlockTests` |

**Effect on the rates.** G7's immediate block catches more: a defect in 10% of one fixture's rewrites is blocked 9.4% of the time (7.3% before), and in 50%, 82.8% (76.6% before). The whole-gate false-fail rate goes from 9.5% to 9.7% in the central case, still under the 10% target.

**Budget lines.** Trigger went from 60k to 100k and the harness proof from 853k to 865k (for G11's call); repeats and retries went from 940k to 890k, since trigger retests now have their own allowance. The total is 8,795,000.

**Also in this push:** f00eb7f, the guard that stops model-written code from running while held-out text is unpacked.
