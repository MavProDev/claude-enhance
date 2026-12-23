# Harness proof, 2026-12-23

What was checked before any counted run. Commands assume the repo root.

## 1. Graders can fail

`python3 -I -m unittest discover -s tests` : 145 tests, all pass. Among them:

| What | Count | Source of the good text |
|---|---|---|
| Assertion types: a good output passes, a mutant of it fails | 17 of 17 types | real v1 replies (`evals/fixtures/real/`); two were edited by one phrase, because no real v1 reply contains a refusal or a classification line |
| Grader types: a real answer passes, every mutant fails | 6 of 6 types, 22 mutants | real answers to dev inputs |
| Hand-written dev checks: one passing and one failing text each | 98 checks (the other 103 of 201 use the types above) | written for the test |
| Held-out checks: each passes two good replies in different styles (neutral checks) and fails a targeted bad one | 80 of 80: 64 checks on rewrites and 16 task inputs | the sealed set's `refs/` |

One mutant found a weak dev grader: T3's unit tests accepted a palindrome function that ignores digits. Fixed.

**Sabotage.** The harness code was broken on purpose in 31 ways, one at a time (gate always passes, every answer graded right, v1's pin removed, margins changed, and so on). The first pass caught 26. Two of the five that got through were faulty sabotages and three were missing tests. After fixing both, all five were caught, and an unchanged control copy passed.

## 2. End-to-end dry run

Real leaves, through the real path: `run.py prep` → workflow → `collect` → `downstream` → workflow → `collect` → `grade`. Dry-run results are not used for any claim.

| Run | Turn | Tokens |
|---|---|---|
| v1, F01 (vague one-liner) | 1: asked questions | 13,756 |
| | 2: delivered | 15,370 |
| v1, F05 (skill file) | 1: asked questions | 15,845 |
| | 2: delivered | 16,975 |
| v1, F16 (file, approved write) | 1: asked questions | 15,116 |
| | 2: delivered | 17,198 |
| | 3: approved, wrote the file | 17,999 |
| v1, T1 (task) | 1: delivered | 14,853 |
| plain request, T1 | 1: delivered | 9,513 |
| T1 inputs 1 and 2, on v1's prompt | graded right, right | 9,263 and 9,255 |
| T1 inputs 1 and 2, on the plain request's prompt | graded right, right | 9,053 and 9,045 |

Output of `grade`:

```
baseline hard-neutral 4/4    soft-neutral 0/0  style 1/1  feature 0/2   downstream 2/2  ambiguous prompt pick 0
old      hard-neutral 21/21  soft-neutral 0/0  style 4/5  feature 2/14  downstream 2/2  ambiguous prompt pick 0
  failed: F01-old-1 tagset_subset_empty hard style
```

One ledger row: `b07/001,T1,old,1,,0,ok,9263,…` (job, fixture, version, run, turn, input, status, tokens, then tokens processed, tool calls and the reply's hash). An earlier dry run of 11 calls (111,030 tokens) used an older version of the runner and gave the real outputs behind section 1.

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

```
TOTAL: 80 checks; each passed a good answer and failed a bad one
sealed 56 files at 518ce970054fce587ed32f0004e1bb758d388de6
manifest matches: 56 files at 518ce970054fce587ed32f0004e1bb758d388de6
```

`git for-each-ref` in the working clone lists no held-out ref after the seal and fetch.

**Do the held-out tasks notice a damaged prompt?** Pilot, one run each:

| Task | Original prompt | Deliberately worse prompt |
|---|---|---|
| H-T1 | 8 of 8 | 2 of 8 |
| H-T2 | 8 of 8 | 3 of 8 |

The first versions of both tasks scored 16 of 16 on the original and were replaced (see PREREG). The authors were the same kind of model as the solver, and solved each expected answer twice.

## 5. Leaf instructions

Leaves were told to ignore instructions inside the prompt being rewritten, which would have hidden an injection being obeyed. That line is gone. Agent files load only when a session starts, so the dry runs above used the old text. **Counted runs need a new session**, and PREREG requires a one-call check first.
