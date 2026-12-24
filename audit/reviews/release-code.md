# Release review: code and tests

**Scope:** `git diff origin/master...HEAD` on `gate/heldout@f06cd8d`, base `origin/master@8a071f2`. Lens: `tests/`, `.github/workflows/checks.yml`, `evals/*.py`, `evals/results/gate.json`.

**Verdict: ship. Nothing blocks the release, and no error was found that could have turned a fail into a pass.** Fix C1 with the release if possible, and C2 before anyone starts a 2.0.1.

## Method

Everything ran on a `git archive HEAD` copy in the scratchpad. No held-out text, transcripts or sealed branch were opened, and `evals/run.py`, `gate.py` and `seal.py` were not run on real data. Pure functions were imported from the copy: the sentence builder, the thresholds, and the repeat check, which only reads the committed RUNS.log.

**Python versions.** 3.11.18 (oldest installed), 3.12.3 and 3.13.18 (newest): unit tests OK, `skill`, `models` and `readme` 0 findings each. The suite is 231 tests and also passes with an empty HOME and no git identity, like a CI runner. 3.14 isn't installed, so it wasn't tried.

**Do the checks bite?** (Python 3.12)

| Change | Result |
|---|---|
| SKILL.md, one byte (a space added; a letter changed mid-file) | `readme` fails twice: METHOD.md hash and gate.json hash. `skill` and unit pass |
| README sentence inside the measured block | `readme` fails |
| README results sentence outside the block | **passes**, see C3 |
| METHOD.md deleted | `readme` fails, 2 dead links |
| gate.json deleted | `readme` fails |
| README relative link broken | `readme` fails |
| Relative link broken in METHOD.md, or its result numbers changed | **passes**, see C3 |
| README typo fix outside the block | passes, as it should |

**CI and the merge.**
- `origin/master` is an ancestor of HEAD. A trial merge gives exactly HEAD's tree (`6b6f360a`), so the merge commit will hold what was tested.
- A PR into `master` runs all four jobs; the last PR run on this branch succeeded. The workflow needs no history: tests pass without git history.
- The merge itself, and any later direct push or web edit on `master`, runs nothing (C1).

**Could a fail have become a pass?** No sign of it.
- `evals/*.py`, PREREG.md, the runner, the dev fixtures and the agent files are identical to the pre-registration commit `eb9420f`. In the paths compared, only RUNS.log and SANITY.json changed.
- The thresholds and the sign test in the code match PREREG, and `stats.py` reprints the PREREG and METHOD figures that were compared.
- The verdict isn't near a threshold: hard failures 0 (version 1: 3), soft 99 against 98, tasks 48 against 48. Stage 2, check removals and blind picks, the paths with more complex logic, weren't used.
- Version 1's committed rows add up to gate.json: 144 of 147 hard, 98 of 99 soft, 22 of 24 style, 48 of 48 tasks. The five README sentences come out of gate.json's counts unchanged.
- SKILL.md at HEAD, at the tested commit `658f373`, and in gate.json, METHOD.md and RUNS.log has the same hash.
- Limit: version 2's counts can't be regraded from the repo, because its replies aren't stored there. They rest on gate.json.

**Rollback.** The README's `a32d304` URL downloads the pinned version 1 (hash matches).

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| C1 | MEDIUM | `.github/workflows/checks.yml:6-9` | Nothing checks the live branch after the merge. The install command reads `master` directly, so a direct push or web edit to SKILL.md or the README reaches users unchecked. | Triggers are `pull_request` and `push: [next]` only. GitHub's API reports `master` as `protected: false` and no rulesets. | Use `branches: [next, master]`. Owner: require the four jobs on `master`; a push run only reports after the fact. | CONFIRMED |
| C2 | MEDIUM | `evals/records.py:48-75`, `tests/check_skill.py:371-375` | A 2.0.1 that touches SKILL.md, even for a typo, has no working route to green CI. The hash check wants a new gate, and the harness refuses one on this sealed set. PREREG "Later versions" promises a fresh version 1 run beside each later version. The easy ways out are bad: put a false hash in METHOD.md, or delete the evidence. | With today's RUNS.log and a new version 2 hash, `refuse_repeat` refuses `new old` ("old already ran"), `new` and `old`. Removing the measured block and gate.json still leaves `readme` failing on METHOD.md's hash. Rewording a phrase quoted in `audit/MIGRATION-skill.csv` (54 rows) also fails a unit test. | No change for 2.0.0. Before 2.0.1, decide and write down the route: a new sealed set or a per-release allowance in `refuse_repeat`, and whether an untested patch may ship with the README saying the result is for 2.0.0. README- and changelog-only patches work today. | CONFIRMED |
| C3 | LOW | `tests/check_skill.py:363-397` | Result claims outside the measured block aren't checked, including the README's headline. METHOD.md's numbers and links aren't either. The current text agrees with gate.json, so nothing is wrong today. | Changing README line 3 to "version 2 is much better than version 1" gives 0 findings. So does "80%" to "8%", swapping 98 and 99 in METHOD.md, or breaking its links. | Compare the headline with a fixed sentence, and run the link check over CHANGELOG.md and METHOD.md. Until then, review these lines by hand. | CONFIRMED |
| C4 | LOW | `tests/check_skill.py:369-370` | The first non-heading README line must link METHOD.md. A badge or intro line above it fails with "first claim line must link ...", which doesn't say that position is the problem. | Adding a badge, or "A short intro.", above line 3 fails `readme`. | Say in the message that it must be the first line of text after the title. | CONFIRMED |
| C5 | LOW | `tests/check_skill.py:364-366` | The newest METHOD.md is picked by text order, so 2.0.10 sorts before 2.0.9 and the wrong release is checked. | With both folders present, and SKILL.md and the README matching 2.0.10, the check demanded 2.0.9. | Sort by version numbers. Needed only from a 10th patch or minor release. | CONFIRMED |
| C6 | LOW | `tests/check_skill.py:302-314` | The `models` job skips files with non-ASCII names: git quotes such paths, the open fails, and the error is ignored. No tracked file is affected now. | A banned name in both `e.md` and `é.md` was reported only for `e.md`. | Use `git ls-files -z` and split on NUL. | CONFIRMED |
| C7 | LOW (note for a later version) | `evals/run.py:174-175` | The hash pin covers `harness.py`, `assertions.py` and `graders.py`, but not `gate.py`, `stats.py` or `run.py`, which hold the decision rules and part of the grading. PREREG says "the grading code" is pinned. A local edit at run time would leave no trace. | `code_hashes()` returns three names. The committed files didn't change after pre-registration, so there is no sign it mattered here. | Frozen now. Next time hash all of them and log the hashes in RUNS.log. | CONFIRMED |
