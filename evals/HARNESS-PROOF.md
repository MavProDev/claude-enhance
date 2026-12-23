# Harness proof, 2026-12-23

What was checked before any counted run. Commands assume the repo root.

## 1. Graders can fail

`python3 -I -m unittest discover -s tests` : 144 tests, all pass. Among them:

| What | Count | Source of the good text |
|---|---|---|
| Assertion types: a good output passes, a mutant of it fails | 17 of 17 types | real v1 replies (`evals/fixtures/real/`); two were edited by one phrase, because no real v1 reply contains a refusal or a classification line |
| Grader types: a real answer passes, every mutant fails | 6 of 6 types, 23 mutants | real answers to dev inputs |
| Hand-written dev checks: one passing and one failing text each | DEV_CHECKS | written for the test |
| Held-out checks: each passes two good replies in different styles (neutral checks) and fails a targeted bad one | HELD_CHECKS | the sealed set's `refs/` |

One mutant found a weak dev grader: T3's unit tests accepted a palindrome function that ignores digits. Fixed.

**Sabotage.** The harness code was broken on purpose in 31 ways, one at a time (gate always passes, every answer graded right, v1's pin removed, margins changed, and so on). The first pass caught 26. Two of the five that got through were faulty sabotages and three were missing tests. After fixing both, all five were caught, and an unchanged control copy passed.

## 2. End-to-end dry run

Real leaves, through the real path: `run.py prep` → workflow → `collect` → `downstream` → workflow → `collect` → `grade`. Dry-run results are not used for any claim.

DRYRUN_TABLE

What it exercised: a reply with questions, then fixed answers, then a prompt (F01, F05); an approved file write, where the saved file equals the delivered prompt (F16); a task with test inputs graded (T1); the plain request (T1). `collect` also refused a batch that was still running.

**Defects that real replies exposed, all fixed:**
- v1's questions weren't recognised, because each had a hint after the "?".
- Neither of v1's first two rewrites labelled its prompt. The old rule scored both as "no deliverable".

**Independent review.** A separate reviewer found 26 problems, 3 of them critical; each one's fix is listed in `audit/reviews/harness-eval-soundness.md`.

## 3. Decision rule

In `evals/PREREG.md`; computed by `evals/stats.py`; applied by `evals/gate.py`.

## 4. Blindness

- **Leaves:** the prompts in `evals/runner.workflow.js` contain one variable, the folder path. Folders are numbered in shuffled order. A test checks that no version word appears in any path or conversation, and that v1 and v2 conversations are identical.
- **The building session:** the held-out set was written by a separate agent that was told not to read the skill. Its files are stored in a private git store, never in the working clone. The runner returns only counts, and grading prints only totals for any set but dev.
- **What this rests on:** not opening the files is a commitment, not a technical barrier. The branch is public, and the building session could read it.

SEAL_BLOCK

## 5. Leaf instructions

Leaves were told to ignore instructions inside the prompt being rewritten, which would have hidden an injection being obeyed. That line is gone. Agent files load only when a session starts, so the dry runs above used the old text. **Counted runs need a new session**, and PREREG requires a one-call check first.
