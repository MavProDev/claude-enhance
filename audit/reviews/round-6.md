# Round 6: the orchestrator's harness review of 36e704e, and what changed

43 confirmed findings, none refuted. Every one was accepted. "Test" names where the fix is checked; `tests/` unless noted. Status is the builder's own; the orchestrator re-checks it.

## Statistics

| ID | What changed | Test |
|---|---|---|
| S1 | The task rule compares v2 with v1 only. Trailing the original by 5 or more is a separate result: exit status 3, the owner decides, and the README must say it | `test_task_rule_compares_with_version_1_only`, `test_trailing_the_original_goes_to_the_owner…` |
| S2 | Whole-gate false-fail rate stated: 9.5% in the central case (target 10%). A hard failure v1 didn't have must repeat in 3 more rewrites to block | `test_whole_gate_target`, `test_hard_rule_matches_the_gate_by_enumeration` |
| S3 | A check found wrong by the blind review is removed from the hard rule for every version, in a committed file; the gate prints the verdict before and after | `test_blind_review_can_remove_a_wrong_check…` |
| S4 | See R5: version-caused failures count against the version; harness failures give no verdict; counts per version are printed | `Causes` |
| S5 | `RUNS.log`; prep refuses a repeat and allows one re-run, only after a logged failure. Whether v2 really changed is left to the fix PR's review, and PREREG says so | `test_the_held_out_set_can_not_be_run_twice` |
| S6 | PREREG says neither claim is likely to be reachable, with the review's 6–35% | document |
| S7 | Tables show correlations up to 0.5; PREREG says between-rewrite similarity isn't modelled and that METHOD will report the measured value | `test_margins_and_rates` |
| S8 | PREREG now matches the code: hard or soft failures still fail v2 when no task is usable | `test_unusable_tasks` |
| S9 | Trigger rule: consequence and false-fail rates (12.4% / 34.6%) stated | `test_margins_and_rates` |
| S10 | Freezing: the approved commit is recorded in 00-HANDOFF. Pilot records kept. The 77% figure is gone | document |

## Code

| ID | What changed | Test |
|---|---|---|
| H1 | A tagged code block inside the prompt no longer ends it; an unclosed block is used only if there is no other; `fence_intact` is a hard check on every fixture and version. Still open: an untagged inner block with a too-short outer fence, listed in PREREG | `test_code_block_inside_the_prompt…`, `test_a_block_opened_by_a_stray_closer…` |
| H2 | As S4. A failed task answer is wrong for that input only | `test_a_failed_task_answer_is_wrong…` |
| H3 | A prompt needs substance: 2 words in a fence; 4 words and overlap with the original without one | `test_no_substance_is_no_deliverable` |
| H4 | Unfenced: a rewrite containing questions is no longer "asking"; more openers and closing notes are stripped | `test_an_unfenced_rewrite_may_contain_questions`, a plain reply for all 28 dev fixtures |
| H5 | Grading extracts each prompt again and stops on a mismatch; grading code is pinned by hash per root and checked by the gate | `test_grading_refuses_a_prompt…`, `test_grading_code_is_pinned…` |
| H6 | The sanity path is tested end to end with edges on both sides of 25 points and 21 of 24; the gate works S-a and S-b out again | `Sanity` |
| H7 | v2's heading is fixed as `### Enhanced prompt`; the other headings named in the finding work; blocks with the original's slots come first; an ambiguous held-out pick gives no verdict until reviewed | `test_version_2_contract_and_other_headings`, `test_unsure_prompt_picks_need_a_review` |
| H8 | The ledger is written at every collect, one row per leaf including duplicates, with both token counts and each reply's own hash; totals across roots are committed | `Records` |
| H9 | Collect waits until every leaf in a batch has a transcript, unless told to give up | `test_leaves_not_started_yet…` |
| H10 | All 12 surviving sabotages repeated; all are caught now | `evals/HARNESS-PROOF.md` §1 |
| H11 | `enh-leaf-verify` deleted; the trigger eval applies the same transcript checks as the rest | existing trigger tests cover scoring only; the shared check is covered in `Transcripts` |
| H12 | The private git store is now temporary and deleted after each use, so there is none to reach. Model code from dev T3 still runs on this machine with only HOME redirected, and an unpacked held-out folder would be reachable by path | Limit accepted by the orchestrator, with a guard: that grader is refused while any folder with held-out text exists (`seal.py remove` deletes them). `test_no_model_code_runs…` |

## Integrity

| ID | What changed | Test |
|---|---|---|
| I1 | `seal.py clean` removes the branch and its objects and blocks later fetches; fetch and prep refuse while a copy is present; it is step 0 of the resume block | `test_a_clone_that_already_fetched_the_set…` |
| I2 | Sanity checks the manifest, refuses a second run for the same sealed commit, and stores its root and a hash of the answers | `Sanity`, `test_damaged_or_wrong_data…` |
| I3 | As S5. Both pilots are in `RUNS.log`, marked as written afterwards; the second did run on the draft, just before sealing | log |
| I4 | `run.py leafcheck`; a held-out prep refuses without a matching record from the last day for each leaf type. HARNESS-PROOF says the pilots used the old text | `test_leafcheck` |
| I5 | A root folder name that hints at a version or the held-out set is refused | `test_root_names_that_hint…` |
| I6 | Recorded as a limit in PREREG; renaming waits for the next reseal, if there is one | document |
| I7 | `leafcheck` lists any CLAUDE.md files a leaf could inherit | manual reading in the counted session |
| I8 | Moot: the verify leaf is deleted | — |

## Honesty

| ID | What changed | Test |
|---|---|---|
| L1 | Forecast redone with every line priced: about 8.8M, plus about 2.7M for a re-run. PR-D's all-fixture checks are read from the release candidate's dev run | `evals/budget.json` |
| L2 | No ceiling is written until enhance-D12 is answered; counted prep refuses until then | `test_budget_stops` |
| L3 | Unit defined; `tokens_processed` recorded; exclusions listed | document, `Records` |
| L4 | `run.py budget`; prep, downstream, confirm and trigger refuse past the ceiling or 20% over a line | `test_budget_stops`, `test_prep_and_downstream_ask…` |
| L5 | PR-D done 4–5 waived; DC9, plan §5, PREREG and 00-HANDOFF updated | document |
| L6 | A refusal needs a reason about the prompt; "no subagent tool" is a must-fail case | `RefusalReasons` |
| L7 | PREREG has an outcome-to-sentence table; the `readme` job compares the README's measured block with the gate's result; the pitch is softened | `MeasuredBlockTests`, `test_the_sentences_in_the_document…` |
| L8 | As S5 | — |
| L9 | PREREG says the branch is public and that not reading it is a commitment | document |
| L10 | Dry-run ledgers and pilot totals committed; rates stated as means with their call counts | `evals/runs/` |
| L11 | Plan §5 points to PREREG instead of repeating old figures | document |
| L12 | "All resolved" replaced by "fixed by the builder, re-reviewed in round 6" | document |
| L13 | `stats.py` reads the sealed set's real shape and prints the tables PREREG quotes | `test_margins_and_rates` |

## One place I didn't follow a ruling to the letter (accepted 2026-12-23)

**R4 asks for two things that can't both hold:** zero tolerance wherever v1 is clean, and a whole-gate false-fail rate of 10% or less. If either version slips in 1% of rewrites, blocking on a single slip blocks a sound v2 about 21% of the time by itself. I kept the 10% target and made a single slip trigger 3 more rewrites. The cost: a defect in 10% of one fixture's rewrites blocks v2 7.3% of the time, against 27.1% if one slip were enough. (Round 7 raised this to 9.4%.) Slips that don't repeat are printed and must be disclosed.
