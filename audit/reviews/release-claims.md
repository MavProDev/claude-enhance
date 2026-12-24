# Release review: claim support and eval soundness

**Verdict: the gate result is sound and every headline number checks out. Nothing blocks on the numbers, but fix the three MEDIUM omissions in METHOD.md and README.md before release.**

## Scope

`git diff origin/master...HEAD` on `gate/heldout@f06cd8d`, for claims in `README.md`, `CHANGELOG.md` and `evals/results/2.0.0-2026-12-24/METHOD.md` (METHOD below).

## Method

- Read PREREG, `gate.py`, `stats.py`, the handoff, the disputes file, `gate.json`, `RUNS.log`, `SANITY.json` and `SOFT_CHECKS.json`, and the parts of `run.py` that hold the hard-flag and sanity rules.
- Ran `stats.py` (matches the PREREG tables), the unit tests (231, all pass) and `check_skill.py` for `skill`, `models` and `readme` (0 findings each).
- Recomputed totals from `TALLY.csv`, version 1's counts from `v1-heldout-rows.csv`, and dev failures due at each PR from the `*-grades.json` files and their `from` field.
- Did not open held-out text or transcripts, or run `run.py`, `gate.py` or `seal.py`.

**Matches the committed data:**
- Gate: version 1 fails 3 of 147 hard checks and passes 98 of 99 soft, 22 of 24 style and 48 of 48 answers. Version 2 has no neutral failures, so the rows give 2 wins, 6 ties, 0 losses.
- Tokens: 2,321,159, 3,912,591 and 6,720,163; line overruns of 17% and 4%.
- 9.9% and 35.1%; the 1% to 24% interval; the sanity counts.
- Release candidate: 58 of 58, 66 of 68, 11 of 11. Triggering: 30 of 30, 0 of 30.
- SKILL.md hashes, 1,659 and 2,575 words, and the token estimates.
- The pre-registered files are unchanged since eb9420f. The README block equals `gate.json`'s sentences.
- `gate.py` applies the hard, soft, task, "trails", claim and tie rules as PREREG writes them. I found no deviation.

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| RC-1 | MEDIUM | METHOD:68 | The list of version 2's failures during the build is incomplete. It names T7, F05 and F18, but not two other real failures of due hard checks: F02 and T8. METHOD:80 mentions F02 only as a false alarm ("twice"), which hides that it failed three times and that the first was real. | `pr-c1-round-1-grades.json`: F02 `reason_clauses` failed; the handoff's PR-C1 record calls it "a real failure". `pr-d-round-1-grades.json`: T8 `verify_refusal_names_safety_reason` failed, due in PR-D, fixed in round 2. | Add F02 (merged two style rules into one line) and T8 (verify refusal didn't give the safety reason). Say F02 failed 3 times: 1 real, 2 judged false alarms. "Passed its due checks in every later run" isn't true of F02, so limit that sentence to the others. | CONFIRMED |
| RC-2 | MEDIUM | METHOD:69, 72-84 | METHOD doesn't say that the release candidate missed PREREG's dev rule as written and went ahead by an accepted exception. | PREREG, Dev rules: "Every hard check on them must pass." F17 and F19 failed. enhance-D14 accepted them as wrong checks and "the candidate counts as passed on dev". The decision came from the orchestrator, not the owner. | Add: "PREREG asks for every hard check to pass. Two didn't. They were accepted as wrong checks, a route PREREG allows, by the orchestrating session before the held-out run." | CONFIRMED |
| RC-3 | MEDIUM | README:79-86 | PREREG heads its limits list "goes in the README". The README has about half of it and links METHOD, which links PREREG. The main gap is the first item: the test can't say version 2 is as good as version 1 in every case. METHOD doesn't list this as a deviation. | Also absent from the README: "better" probably couldn't be shown even if true; the original's score is older; results can't be regraded; dev results aren't proof; the misread fence; the T3 grader; service changes between stages (moot, stage 2 didn't run). | Add the first item, and one line for "better" being nearly unreachable with 8 prompts. Link PREREG's list directly, and note the shortened list under METHOD's Deviations. | CONFIRMED |
| RC-4 | LOW | METHOD:18, 24, 26 | METHOD explains one of the two wins over version 1 (H-R1). It doesn't say the other rests on one soft check in one run. | `v1-heldout-rows.csv`: apart from H-R1, version 1's only neutral miss is H-R4 run 1, soft 4 of 5. | Add: "The other win is a single soft check missed in one of three runs." | CONFIRMED |
| RC-5 | LOW | METHOD:27 | "Each rule would miss a real 10-point drop about 4 times in 10" is wrong for the hard rule, one of the three rules in the table above it. | `stats.py`: tasks catch 54.9% to 66.9% and soft 58.9% to 64.9%. The hard rule catches a 10% defect 9.4% of the time if one fixture can show it, 54.5% if all 8 can. PREREG has the same loose "each rule". | "The task rule and the soft rule would each miss ...". Leave the README sentence, which is pre-registered. | CONFIRMED |
| RC-6 | LOW | METHOD:44, 54 | METHOD doesn't say that the held-out tasks were replaced after a pilot, or that the bar for the original prompt changed from 10-20 to at least 21 of 24. A reader who sees 48 of 48 everywhere would want to know the tasks were designed for that. | PREREG, "Changed on 2026-12-23, before any counted run"; two pilot entries in `RUNS.log`. | One sentence, with a link to that PREREG paragraph. | CONFIRMED |
| RC-7 | LOW | METHOD:19, 26, 35-38; README:95 | Some published figures have no committed source: the plain request's 107 of 111, 80 of 81 and 22 of 24; questions in 18 and 3 of 24; 27 and 42 calls; 18,008 and 32,352 tokens; "80% more". | `TALLY.csv` has only the combined line (69 calls, 1,208,660 tokens) and `gate.json` only the plain request's wins. The split does add up: 27+42=69, and (18,008+32,352)x24=1,208,640. | If the run folder still exists, commit a small counts-only file. Otherwise say in "Files" that these came from the run folder and can't be rechecked. | CONFIRMED (no source); values not rechecked |
| RC-8 | LOW | METHOD:47 | "The whole evaluation used 6,720,163" leaves out work PREREG says is not counted. | PREREG, Budget, "Not included": the building session, fixture agents (about 0.6M), an early smoke test (about 0.19M), reviews. | "Counted runs, including the harness proof, used 6,720,163 ...; PREREG lists what isn't counted." | CONFIRMED |
| RC-9 | LOW | METHOD:43; PREREG:3 | METHOD says the pre-registration was approved. The linked PREREG opens with "Status: waiting for approval", so a reader sees a contradiction. | The handoff explains it: the approved text was left untouched, and the orchestrator approved it under the owner's enhance-D12 answer. | Say this in METHOD. Don't edit PREREG. | CONFIRMED |
| RC-10 | LOW | README:30 | "Before December 2026" is the wrong cut-off. The broken command stayed on `master` until PR #2 merged on 2026-12-23 (21:41 -0500), so installs earlier in December are broken too. | `8a071f2` merge date; its first parent's README line 16 still uses `/main/`. | "before December 24, 2026" | CONFIRMED |
| RC-11 | LOW | METHOD:84 | The blind reviewer saw only the first of the two F02 replies called false alarms. METHOD says it "judged the three outputs" and leaves that out. | `dev-check-disputes.md`: "For F02 it saw the PR-C1 line only." | Add that sentence. | CONFIRMED |

No finding needs a change to SKILL.md, and I saw nothing in the files I read that would steer a user's model unsafely.
