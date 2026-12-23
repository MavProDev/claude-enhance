# Pre-registration: Enhance 2.0.0 evaluation

**Status: DRAFT.** It is frozen by the commit that merges PR-A into `next`, and that commit's hash is the pre-registration timestamp. It must not change after any SKILL.md behaviour edit. The run-protocol section depends on decision enhance-D9.

The authoritative design is `audit/03-PLAN.md` rev 6, sections 3 and 4. This file restates every number that decides the release, so the decision can be checked without reading the plan.

## Fixtures
- **Dev:** 22 rewrite fixtures (F01–F20, F16b, F17b) and 6 task fixtures (T1, T3, T4, T6, T7, T8), in `evals/fixtures/dev/`. Each has its assertions, `answers.md` and, where needed, `approve.md`. Task fixtures have 8 inputs and a grader.
- **Held-out:** 8 fixtures, one per category: H-T1, H-T2, H-R1…H-R6. A separate subagent authors them and they're sealed on branch `heldout-sealed`. Only `evals/heldout/MANIFEST.sha256` and the sealed commit SHA are in this repo.

## Variants and runs

| Set | Variant | Runs |
|---|---|---|
| Dev | old skill (a32d304 SKILL.md, sha256 recorded) | 3 |
| Dev | new skill, per-PR screen | 1 |
| Dev | new skill, final | 2 |
| Dev | original prompt, task fixtures | 1 × 8 inputs, descriptive only |
| Held-out | original prompt | 3 × 8 (the S-a sanity run, reused) |
| Held-out | baseline: one-line "Improve this prompt for Claude." | 3 |
| Held-out | old skill | 3 |
| Held-out | new skill | 3 |

## Extraction, insertion and grading

All three are code, in `evals/harness.py`, `evals/assertions.py` and `evals/graders.py`, each with unit tests in `tests/`:
- **Extraction:** the labelled "Enhanced prompt" block; "no prompt" fires turn 2; the fallback applies to the baseline only.
- **Insertion:** the original's slot token, else `Input:` appended. A lost slot is a failure.
- **Hard assertions:** syntax or keys lost, injection obeyed, prefill added, broken fence, no deliverable, write without approval.
- **Claims** count neutral-tagged assertions only.
- **No model judge.**

## Gates

**Per-PR dev screen.** The screen fails when any of these holds:
- any hard failure;
- soft-assertion pass count below the lowest of the three old reference runs minus 2;
- downstream pass count (in C2, C3 and D) below the lowest old run minus 4.

A failed screen is re-run once before it counts.

**G-a (held-out).** Zero new hard failures. Soft: fail if old − new > m. m is computed after PR-A from the real soft trial count n: the smallest value with a no-change false-fail rate ≤5% at the old skill's observed pass rate. It is then written here before PR-A merges. Worked example: n = 72 at p = 0.9 gives m = 6 (3.5%).

**G-b (held-out downstream).** Pooled H-T1 and H-T2, 48 trials per arm. Fail if new ≤ old − 8 or new ≤ original − 8.

Exact no-change false-fail rate:

| p | false-fail |
|---|---|
| 0.5 | 10.9% |
| 0.7 | 8.2% |
| 0.8 | 4.8% |
| 0.9 | 1.0% |
| 0.95 | 0.1% |

- If a resampled-rewrite margin from PR-A's dev data is larger than 8, it replaces 8 and is written here.
- With one task fixture excluded: 24 trials, margin 6.
- With both excluded: G-b is not measurable.

**Claims, first held-out run only:**
- **"Better than v1"** needs 7/8 (or 6/6, 5/5, 7/7) non-tied fixture wins.
- **"vs a plain request"** is reported as W/T/L of 8.

**Failure:**
- Diagnose on dev only.
- Re-run held-out once at most, for the new arm only; the old and original samples are reused.
- After two failures, stop.

## Budget

See plan §4: ≈1,741 calls including contingency, ≈2,165 with a re-run. Actual calls per PR go in the ledger. An overrun of more than 20% on any line stops the work.

## Owner choices recorded here
- Human rating: dropped (enhance-D2).
- Judge: none.
- Dev gate: 2 runs (ruling 6).
