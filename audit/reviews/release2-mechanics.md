# Second-pass release review: checks, merge, statistics, handoff

**Verdict: ship. Nothing here blocks the merge into `next` or `master`. Rewrite the handoff's resume section (M1) before anyone starts a new session from it.**

## Scope

`gate/heldout@fa10048`, with most attention on `git diff f06cd8d HEAD`. Bases: `origin/next@d94d97e`, `origin/master@8a071f2`; read-only ref queries showed GitHub still has the same three heads. No held-out text, transcript or sealed branch was opened, and `run.py`, `gate.py` and `seal.py` were not run on real data.

The branch moved to `0a1c2e8` while this review ran. That commit changes only README.md, CHANGELOG.md, METHOD.md and two review files. It isn't reviewed here, beyond one run of `check_skill.py` (all jobs, 0 findings).

## Method and results

**1. Checks and CI** (scratch copies)
- The suite passes: 233 tests, in a normal clone, in a depth-1 clone of the trial-merged `master` (what CI checks out), and under an ASCII locale. `skill`, `models` and `readme`: 0 findings each on the merged tree.
- A bare `git archive` copy gives 44 errors, all because some tests call git and there is no repo. After `git init` and a commit it passes. CI has a repo, so this doesn't affect it.
- Reverting each fix, one at a time:

| Reverted | Test result |
|---|---|
| `newest_method` back to text order | fails, as it should |
| `check_readme` no longer calls `newest_method` | **passes**, see M2 |
| `ls-files -z` | fails, as it should. Passes only if the machine sets git's `core.quotepath` to false, which isn't the default |

- `tracked_files` has one caller, the `models` job. It now reports a banned name in `é.md` and in a file with a newline in its name.
- A push to `master` now runs all four jobs. The last CI run on `fa10048` succeeded.

**2. Release mechanics**
- `origin/master` and `origin/next` are both ancestors of HEAD.
- Trial merge with `--no-ff`, HEAD into `next`, then `next` into `master`: both trees equal HEAD's, `0716573c`.
- SKILL.md has sha256 `aec320d6…3d73b0` at HEAD, at `658f373`, in `gate.json` and in METHOD.md.
- Every file on `master` (LICENSE, README.md, SKILL.md) still exists, at the same path. Both raw URLs in the README answer, with version 1's hash: right for the rollback, and expected for `master` before the merge.

**3. Statistics.** Own script, without importing `evals/stats.py`. Exact sums; answers in one rewrite follow a beta-binomial, my reading of "correlation", since PREREG names no distribution. The soft checks per fixture came from `evals/heldout/SOFT_CHECKS.json` (counts only).

| Claim | Mine | Match |
|---|---|---|
| Central case, a sound version 2 blocked: 9.9% | 9.93% (tasks 4.16%, soft 5.16%, hard 0.91%) | yes |
| Slips in 2 of 28 rewrites: 35.1% | 35.10% | yes |
| Slips in 2%: 12.2%; tasks at correlation 0.3: 14.1% | 12.19%; 14.09% | yes |
| 10-point drop missed "about 4 times in 10" | tasks missed 33% to 45%, soft 35% to 41%, over correlations 0 to 0.5; 37% and 40% at the central correlations | yes |
| METHOD.md: defect in 1 of 10 rewrites caught 9% or 55% | 9.4%, 54.5% | yes |

The catch and stage 2 rates for a 10-point drop also match PREREG's tables at all four correlations. The new `cost-by-version.csv` adds up to `TALLY.csv`, and METHOD.md's per-rewrite figures follow from it.

**4. Handoff and ledger**
- L-197: marking it dropped is right. No equivalent sentence is in SKILL.md, and the ledger test passes.
- The id removal is complete: no session, scheduled-task or event id is left in tracked files outside the token ledgers, which were kept on purpose (S2).
- The handoff doesn't work as a resume point: M1 and M3.

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| M1 | MEDIUM | audit/00-HANDOFF.md, "How to resume" (from line 362) | The resume message still says "Your one job is the held-out release test", which has already run and passed. A fresh session would stop at step 3 or be sent to repeat the gate. It would not learn the real next step. It is also told to get the ids from the orchestrator and report to it, but nothing says how to reach it. | Step 3 wants `run.py budget` to match "Budget before the gate" (4,399,004 used); `TALLY.csv` adds up to 6,720,163. Step 5 says to follow the gate steps exactly. By its source, `refuse_repeat` in `evals/records.py` blocks a second run, so the damage is lost time, not a second result. | Rewrite the message for the current state: the gate is done, never prepare the held-out set again, continue at "If it passes" from the first open step. Drop the budget check or use 6,720,163. Say that the person starting the session must add the orchestrator's session id and the prompt's ids. | CONFIRMED (contradictions); the refusal was read, not run |
| M2 | LOW | tests/test_check_skill.py:269 | The C5 test covers the helper only. If `check_readme` stopped using it, the original bug would return and no test would fail. | Put `sorted(methods)[-1]` back in `check_readme`: 233 tests, OK. | Add a `check_readme` test with 2.0.9 and 2.0.10 folders. Can wait: only one release folder exists. | CONFIRMED |
| M3 | LOW | audit/00-HANDOFF.md:12, 20, "Owner actions", "Gate record" | The tables disagree. Phase 4 says "in progress", PR-0 "open", "next: the held-out gate"; phase 5 says the gate passed. "Owner actions" still asks the owner to merge PR-0. Line 20, edited in the last commit, dates that merge 2026-12-23, but the approval is logged as 2026-12-24. PR #11 has no row under "Open PRs". "Gate record" still says METHOD.md and the README must be added. | GitHub: PR #2 merged 2026-12-24T02:41:47Z. | Mark phase 4 done, close the PR-0 action, correct the date, add #11, and drop the finished to-do. | CONFIRMED |

## First pass, checked again

Its findings C1, C5, C6, P2 and S1 were right, and their fixes work, with the test gap in M2. I found none of its findings that I checked to be wrong. Its other findings (README, surfaces, claims) were outside this review.
