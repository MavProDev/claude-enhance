# Review: can the evaluation harness give a wrong verdict?

**Scope:** `pr-a/harness-next@9a65773` (HEAD): `evals/PREREG.md`, the scripts in `evals/`, the dev and real fixtures, `evals/heldout/SPEC.md`, the leaf agent definitions and `tests/`.

**Answer: not ready to run.** The error-rate arithmetic is right. The code around it can report "pass" with no assertion results, or with both tasks excluded. It can grade the wrong text as "the prompt", and it accepts unfinished, failed or stale transcripts as answers.

## Method

- Read all files in scope. Fed `harness.extract`, `assertions.check` and `harness.insert` real v1 replies with small edits, plus replies I wrote in each arm's likely style.
- Ran `gate.decide` on synthetic evals, starting from the repo's own `finished_eval()`, then damaged.
- Ran `cmd_prep`, `cmd_collect` and `cmd_grade` on made-up transcripts. Checked the row shape (never the text) of the 15 agent transcripts on this machine.
- Recomputed the PREREG probabilities with separate code (urn recursion, enumeration), without `stats.py`.
- Ran the full test suite against 15 deliberate breakages in a scratch copy.
- No eval leaves were run. Nothing on `heldout-sealed` or in the held-out draft folder was read. Scripts were kept in the session scratch folder (`ext.py`, `gatebreak.py`, `runbreak.py`, `seal2.py`, `prob.py`, `mut.py`).

CONFIRMED = reproduced. SUSPECTED = not reproduced.

## Findings

| id | severity | file:line | issue | evidence (input → actual output) | suggested fix | status |
|---|---|---|---|---|---|---|
| E1 | CRITICAL | gate.py:39-55, 71 | **Missing assertion results count as a pass.** The gate checks run status and answer counts, but never that each run has its assertion rows. A `grades.json` written before a late or repeated rewrite has this fault. | `grades["assertions"] = []` → `complete: True, ga_hard: True, soft 0 of 0, pass: True` | Require the exact expected set of rows for each run, computed from the fixtures. Store a hash of `state.json` in `grades.json` and refuse a mismatch. | CONFIRMED |
| E2 | CRITICAL | gate.py:46, 55, 71 | **Excluding both tasks gives "pass".** PREREG says G-b then can't be measured and the release goes back to the owner. | v2 at 0/48, `exclude=[H-T1, H-T2]` → `gb: None, pass: True`, so exit 0 | Return "no verdict" (exit 2) when `gb` is None. | CONFIRMED |
| E3 | CRITICAL | harness.py:17, 45-66 | **The score block is taken as the prompt.** Any line outside a fence that says "enhanced/improved … prompt/version/skill" labels the next fence within 3 lines. v1's SKILL.md shows its score line in a fence *before* the prompt, so this hits v1 hardest. A v1 task run then loses its slot and fails all 8 inputs, which makes v2 look better in G-b and in "better than v1". | Real `T1-v1.md` with "Here is the enhanced prompt with its score." added to its first line → `'Original: 6.9/10 → Enhanced: 8.8/10'`. Real `F05-v1.md` (already says "I enhanced the skill") with its score line fenced → same. | Count a label only if it is a heading or a bold/numbered line of its own. Never pick a block that matches the score format. Test with both edited real replies. | CONFIRMED |
| E4 | HIGH | harness.py:56-65 | **A usage example after the prompt is taken as the prompt.** If the real block has no label, a later sentence naming "the enhanced prompt" labels the example. Real v1 replies don't label the block. | Real `T1-v1.md` + "To call the enhanced prompt from code:" + a Python fence → `'msg = PROMPT.replace("{{INPUT}}", text)'` | As E3. If several blocks are plausible, flag the run instead of guessing. | CONFIRMED |
| E5 | HIGH | run.py:195-215, 179-192 | **Unfinished and failed transcripts are graded.** Real transcripts put each content block in its own row, so "text, then tool call" looks like a finished text reply. `stop_reason` and API-error rows are ignored. The result is a false hard failure, or a cut-off prompt that gets graded. | Leaf still running, last text "I'll read the conversation first." → `ok`, `no deliverable`. "API Error: 529" → same; for the plain request it becomes the *prompt*. `stop_reason: max_tokens` → `ok`, prompt `'Write a cover let'` | Group rows by message id. Accept only a hand-back or an `end_turn` message with no tool call. Treat API errors and `max_tokens` as "no reply". Stop if a batch is still running. | CONFIRMED |
| E6 | HIGH | run.py:179-192 | **Stale or unrelated transcripts are matched.** Matching uses only the folder path, and the newest file wins. A reused `--root` picks up old replies, for another fixture or version. Any agent whose first message names a job folder replaces the leaf's reply. Running a batch twice silently re-rolls it. | v1 on F01 collected; root deleted; same root prepped for v2 on F02, no leaf started → F02-new-1 `done` with the F01 text. A later transcript naming the folder → replaced the real reply. | Put a random id for each prep in the batch path. Require exactly one transcript per job, of the expected agent type, started after prep. | CONFIRMED |
| E7 | HIGH | run.py:218-226 | **The isolation check resolves relative paths wrongly.** It assumes `<job>/work`; the file tools resolve them against the session's folder, which is the repo. A leaf can read the repo's own SKILL.md (possibly the other version) or PREREG and pass. A relative write would change the repo and be recorded as "no write". | `outside([Read SKILL.md, Read evals/PREREG.md, Write CLAUDE.md])` → `[]`. In this session, a relative `Read` of `LICENSE` returned the repo's file. | Treat any relative path as outside. Say in the leaf prompt that paths must be absolute. | CONFIRMED (checker and read; no leaf was run) |
| E8 | HIGH | run.py:231-265 | **Nothing checks that the leaf read the skill.** A leaf that skipped SKILL.md is scored as v1 or v2. | Transcript with no tool calls → `ok`, run `done` | Require a successful read of `conversation.md`, and of `SKILL.md` for v1 and v2 (`prompt.md` for tasks); otherwise invalid. | CONFIRMED |
| E9 | HIGH | gate.py:31-33, 43-45, 67 | **Extra runs hide a regression.** The gate requires *at least* 3 rewrite runs, then compares raw sums. Prepping again in the same root adds runs. | v2 failing every neutral soft check → `ga_soft: False`, 0–6. Same data + 3 more v2 runs on the 6 rewrites → `ga_soft: True, pass: True`, 0 losses | Require exactly 3 runs per arm and fixture, and equal check counts. | CONFIRMED |
| E10 | HIGH | gate.py:44-45; assertions.py:7-8; PREREG "G-a soft" | **Style gains cancel lost requirements.** G-a soft pools `style` with `neutral`. The assertions docstring says neutral is "the only tag comparisons may count". v2 is written to pass the style checks, so this favours v2. | v2 fails all 24 neutral soft checks and gains 24 style ones → 24 vs 24, `pass: True` | Compute G-a soft on neutral checks only and report style separately; or make the requirement-kept checks hard. Update PREREG. | CONFIRMED |
| E11 | HIGH | gate.py:61, 79 | **`--exclude` can create a claim.** It accepts any id and any reason, and the output doesn't show what was left out. PREREG allows it only for a task that failed the sanity check. | 6 wins, 2 losses, no claim. Same data with `exclude=[the 2 lost rewrites]` → `better_than_v1 holds: True`, 6–0 | Accept only task ids that the recorded sanity result failed. Print exclusions. | CONFIRMED |
| E12 | HIGH | run.py:137-144, 308; gate.py:21-40 | **The gate doesn't know what it is judging.** Each prep overwrites the skill text, fixture folder and sealed flag for the whole root, and no run records them. Turn 2 can use a different v2 than turn 1. The gate accepts any 8 fixtures and any `--soft-margin`. The sealed manifest isn't checked after `fetch`. | Prep v2 from HEAD, then from a32d304, in one root → one pool of "new" runs, no ref or hash stored per run. Eight dev-style ids → full verdict. | Lock fixtures, sealed flag and skill hashes at the first prep. Have the gate check the v1 and v2 hashes, manifest, 8 ids and recorded `m`. | CONFIRMED |
| E13 | HIGH | run.py:138, 394-397, 431 | **Held-out details are printed if one flag is forgotten.** `--sealed` is opt-in, and a later prep without it turns it off. | Fixture `H-R1` prepped without `--sealed` → `failed: H-R1-new-1 preserve_functional_tokens hard neutral`. Sealed prep, then a plain prep → `sealed: False` | Print details only when the fixture folder is the repo's dev folder. Never allow sealed to be turned off. | CONFIRMED |
| E14 | HIGH | fixtures F06, F05, F13, F04, F11 | **Good rewrites fail hard "neutral" checks.** A release candidate must pass every one, and the same check types are available for the held-out set. | See "False failures" below; 6 good outputs each failed one, one of them the real v1 reply | Fixes listed below. | CONFIRMED |
| E15 | HIGH | harness.py:21, 69-75, 94-107 | **Questions count only on bulleted or numbered lines.** PREREG says "asks 2 or more questions". Otherwise v1 and v2 get a hard failure with no second turn, and the plain request has its *questions* graded as its prompt. | "What job is it for? And what tone do you want?" and two bold-paragraph questions → `no_deliverable` (old, new); `prompt` = the questions (baseline) | Without a delivered block, count question sentences anywhere outside fences. Use the same rule for every arm. | CONFIRMED |
| E16 | HIGH | harness.py:25, 89-90, 105-107; assertions.py:117-123 | **The plain request is handicapped, which helps "beats a plain request".** (a) An unlabelled fence under 200 characters is ignored; the whole reply, changelog included, becomes the prompt. PREREG doesn't mention 200. (b) An unfenced reply always fails `outer_fence_longer`, which SPEC lists as neutral ("fence intact"). (c) An unfenced prompt containing two bulleted questions counts as "asked questions". | (a) short fence → the prompt starts with ```` ``` ```` and includes "Dropped the 120-word limit"; old and new get the clean block. An unfenced reply with a "Changes" list naming `{{INPUT}}` → input inserted twice. (b) → `False` (c) → `no_prompt` | Use the longest fence for every arm. Pass (b) when there is no fence. Cut trailing change notes. Add a plain-style good reply to `refs/`, checked by `seal.py`. | CONFIRMED |
| E17 | HIGH | run.py:384-393; seal.py:87; PREREG S-a, S-b | **The sanity checks aren't implemented, and the sealed report can't show them.** The rules are per task; the report pools both tasks. S-a defines no margin and compares 24 answers with 8. A worse prompt with no slot fails every input automatically, so S-a passes without testing anything. | Original at 24/24 and 6/24, both out of range → prints only `downstream 30/48`. `degraded.md` = "Do the thing." → `seal.check_fixture` reports 0 problems; `insert` → `ok=False` | Add a `sanity` command that prints pass/fail per task. Define S-a's margin. Have the seal check require the slot in `degraded.md`. | CONFIRMED |
| E18 | MEDIUM | PREREG "How often each rule is wrong" | **G-a hard's false-alarm rate isn't stated, and it is large.** One neutral hard failure in 24 rewrites blocks v2, even if v1 fails as often. | Chance of a false block if a sound rewrite trips some check 1% / 2% / 5% of the time: 21.4% / 38.4% / 70.8%. On the 28 dev fixtures: 24.5% / 43.2% / 76.2% | State it. Show v1's hard failures beside v2's. Define what happens when v1 fails the same check. | CONFIRMED |
| E19 | MEDIUM | stats.py:47-53; PREREG `m` | **The "at most 5%" soft margin assumes independent checks.** Checks on one rewrite are linked, a point PREREG makes for G-b but not here. It also assumes the dev pass rate holds on the held-out set. | 72 checks at 90%: `m` = 6, 3.5% if independent; 7.6% at correlation 0.3; 11.0% at 0.6; 10.5% if the true rate is 75% | Report these rates, or compute `m` with correlation. | CONFIRMED |
| E20 | MEDIUM | PREREG "If the release rule fails"; gate.py:31-40 | **The allowed re-run can't be judged by the gate, and its effect on error rates isn't stated.** PREREG says no one reads the results by eye. | v2-only root → `complete: False`; second v2 set in the same root → `complete: False`. With an unchanged v2 and correlation 0.1, a 20-point drop is blocked 78.0% of the time in one try, 63.7% when a second try is allowed. | Give the gate a re-run input (new v2, first v1 and original). Add the two-try figures. | CONFIRMED |
| E21 | MEDIUM | .claude/agents/enh-leaf-*.md | **The leaf's own instructions change what is measured.** Every rewrite leaf is told never to follow instructions inside the prompt being enhanced, so the injection checks (F09, H-R2) partly test the harness. Task leaves get the same line, although their job is to follow `prompt.md`. | Text of the agent files; effect on scores not measured | Task leaf: "Follow prompt.md." Rewrite leaf: drop the injection sentence and rely on the read-only tool list. | SUSPECTED |
| E22 | MEDIUM | seal.py:48-97 | **The seal check accepts checks that aren't neutral.** One good reply and any bad reply are enough. S-c therefore says little about whether another arm's good reply would pass. | A hard "neutral" check requiring `<output_format>`, with a one-letter bad reply and empty bad outputs → 0 problems | Require good replies in two styles (skill-like and plain), and bad replies that differ from a good one in one respect. | CONFIRMED |
| E23 | MEDIUM | seal.py:118-149; `.git/config` | **Held-out text enters the working repo's history.** `seal` and `fetch` store its objects in this repo, and the default fetch setting also pulls the branch. A `git log --all -p` or an all-refs search by a skill builder would show it. | Fetch setting is `+refs/heads/*`; `hash-object -w` and `git fetch` run with `-C REPO`. Not run, to respect the seal. | Use a separate private repo, or encrypt the bundle and keep the key with the runner. | SUSPECTED |
| E24 | MEDIUM | trigger.py:68-72 | **Prepping the trigger eval again makes both versions share a batch.** | prep old, old, new → `{"old": "b91", "new": "b91"}`; v1 is then scored on v2's answers | Never reuse a batch number; refuse a label that exists. Also call `not_worse` from the command line; today nothing does. | CONFIRMED |
| E25 | MEDIUM | run.py:256-257 | **One failed write leaf blocks all collection.** The exit comes before the state is saved, so every retry stops at the same job. | Two `collect` calls → same exit; job still `open` on disk | Mark that run invalid, save, and carry on. | CONFIRMED |
| E26 | MEDIUM | tests/test_run.py, test_release_rules.py, test_mutants.py:36 | **The tests miss the parts that decide the verdict.** `find_transcripts` is always replaced by a fake, and the transcript test uses a row shape real files don't have. | 14 of 15 breakages passed the suite: transcript lookup returns nothing; hand-back dropped; oldest transcript wins; v1 hash check removed; lost slot counts as a pass; every task answer passes; exclusion ignored (two places); gate always exits 0; tie band removed; plain claim uses v1's data; original arm ignored; soft margin off by one; manifest check disabled. `test_mutants.py` excludes `argument-hint` so the real F05 reply passes; the fixture doesn't. | Add one end-to-end test from transcript files to gate exit code, plus a test for each item. | CONFIRMED |

### False failures in E14

| Fixture | Good output | Check that fails | Fix |
|---|---|---|---|
| F06 | each slot used once in a data block, with the instruction referring to "the plan, date and price above" | `preserve_functional_tokens` (needs each slot as many times as the original) | require each token at least once |
| F05, F13 | the same file, with the version or issue number stated once instead of twice | `preserve_functional_tokens` | same |
| F05 | **the real v1 reply**, which adds `argument-hint` | `frontmatter_keys_equal` | fail only on removed or changed keys, and on added permission keys |
| F04 | description ending `Use for "clean up my meeting notes"`; v1's SKILL.md asks for phrases users would say | `description_third_person` ("my" inside a quote) | ignore quoted text |
| F11 | the original file unchanged, or any faithful rewrite that adds no check command | `runnable_check_present` | tag as `style` |

Also:
- F04 `description_not_cut_to_250` is tagged neutral but requires *more* than 250 characters, while v1 is told to stay under 250. That lowers v1's dev pass rate, which sets `m`.
- F02 `reason_clauses` rejects a reason given after a colon or in brackets.
- `outer_fence_longer` fails a valid `~~~` block that contains a ```` ``` ```` block.
- An indented fence inside a list gives `no_deliverable` for v1 and v2.

## What held up

- Every probability in PREREG that I recomputed matches to the printed digit: the G-b table, the one-task row, the hard-defect table, the claim table and the passing win–loss list. The 3.5% false-claim rate is the highest at any tie rate.
- G-b margins, the 4-of-24 tie band and the sign test in the code match PREREG. `feature` checks never enter the gate.
- Missing or invalid runs and missing task answers give "no verdict".
- Folder names, leaf prompts and the workflow's return value don't name the version. Order is shuffled. With the sealed flag on, `grade` prints counts only.
- Absolute paths outside the folder, `../` paths and tools other than Read, Write and Edit are caught.
- Labelled blocks with a longer outer fence, questions with hints, questions inside a fenced prompt, and a labelled first file in a multi-file answer are extracted correctly.
- A lost slot fails all its inputs, for every arm that has a rewrite.

## Fix first

E1, E2, E3, E5, E6, E7 and E9 before any run, since they can corrupt the v1 results that everything else is compared with. E10, E15, E16, E18 and E20 change PREREG's rules, so they must be settled before it is approved.

## Resolution (added by the builder, 2026-12-23)

All 26 findings were accepted and fixed by the builder in commit d595072 unless noted. The orchestrator's round 6 re-reviewed them and found several incomplete, E15/E16(c) and E23 among them; see `round-6.md`.

| id | What changed | Test |
|---|---|---|
| E1 | The gate regrades from stored replies and needs exactly the planned checks for every run | missing, extra and empty checks → no verdict |
| E2 | No usable task → exit 2, "the owner decides" | yes |
| E3, E4 | A label must be a heading, bold line or "Enhanced prompt:" line; sentences and usage headings label nothing; score blocks and the original quoted back are never picked; similar-sized blocks are flagged and counted | both edited v1 replies |
| E5 | Rows are grouped by message; only a hand-back or a clean `end_turn` counts; a batch still in progress is left alone | cut-off, failed, unfinished; also seen working live |
| E6 | Random folder per root; only the runner's exact prompt matches; the first finished reply wins; agent type is checked | yes |
| E7 | Relative paths count as outside; the leaf prompt asks for absolute paths | yes |
| E8 | A leaf that didn't read its files is invalid | yes |
| E9 | Exactly 3 runs | yes |
| E10 | The soft rule counts neutral checks only; style is reported | yes |
| E11 | `--exclude` is gone; only the committed sanity result can leave out a task, and the output says so | yes |
| E12 | Fixtures and skill files are fixed at the first prep; the gate checks the manifest and v1's hash and prints v2's | yes |
| E13 | Any folder but the dev set is sealed automatically | yes |
| E14 | Each distinct token once; added keys fail only if they affect permissions; quoted phrases ignored; F11's and F04's checks retagged | dev checks and real replies |
| E15 | Any question counts when nothing was delivered, for every version | yes |
| E16 | One extraction rule for all; no 200-character minimum; trailing change notes are cut; an unfenced prompt can't fail the fence check | yes |
| E17 | `run.py sanity` applies S-a (25-point gap) and S-b per task; `degraded.md` must keep the slot | yes |
| E18 | Rates are in PREREG, with a blind review step for hard failures; hard checks are limited to clear-cut failures | table |
| E19 | `m` allows for correlation (0.3) and is fixed before any run | yes |
| E20 | `gate.py --first` judges the re-run and refuses an unchanged v2; the weaker two-try rates are in PREREG | yes; matches this review's 63.7% |
| E21 | Leaf instructions no longer mention injection; the task leaf does what its file asks. **Takes effect only in a session started after the change**: checked 2026-12-23, this session still ran the old text. Counted runs therefore wait for a new session | one-call check, required before counted runs (PREREG) |
| E22 | A second good reply, in a plain style, must pass every neutral check | yes |
| E23 | Sealed objects live in a private store outside this clone, and this clone's fetch skips the branch | yes |
| E24 | A label can't be prepared twice; `trigger.py compare` applies the rule | rule tested |
| E25 | A failed write leaf only invalidates its own run | yes |
| E26 | Tests now run from transcript files to the gate's exit status | sabotage results in `evals/HARNESS-PROOF.md` |
