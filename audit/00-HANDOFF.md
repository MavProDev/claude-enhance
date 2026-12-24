# 00 — Handoff: Enhance modernization (tool 1 of 7)

Resumable record. If you are a fresh session, read "How to resume" at the bottom first.

## Phase table

| Phase | Status + date | Output |
|---|---|---|
| 1 Audit | done 2026-12-23; format gaps listed below (gap table G-1…) | `audit/01-AUDIT.md` |
| 2 Research | done 2026-12-23; format gaps listed below | `audit/02-RESEARCH.md` |
| 3 Plan | **approved 2026-12-23** (rev 5 + orchestrator rulings 1–8); rev 6 applies the rulings | `audit/03-PLAN.md`, `audit/04-REVIEW-RESPONSE.md` |
| 4 Build | done 2026-12-24: PR-0 merged into `master` (#2); PR-A to PR-E and the release candidate's results merged into `next` | PRs #2, #4 to #11 |
| 5 Prove/release | **gate passed at stage 1, 2026-12-24**; METHOD.md and README written (#12); both release review passes done; #12 merged into `next` as f564c41; **released: #13 merged into `master` as c967463, 2026-12-24 04:59 UTC**. ClaudeSuite #3 followed at 04:59 UTC | "Gate record" and "Release review" below |
| 6 ClaudeSuite sync | **done 2026-12-24**: ClaudeSuite #3 merged as 718077f, production serves the new page; the CLI didn't change | "Release check" below |
| 7 Finish | done 2026-12-24, except the merge of this branch's own PR | "Done criteria", "Owner hand-off", "Program ledger" |

## Open PRs

| Branch | Base | PR | CI | Review | Next step |
|---|---|---|---|---|---|
| `fix/readme-install-url` | `master` | #2 (PR-0) | none (no CI on master) | one-line, tested | merged 2026-12-24 (02:41 UTC) as 8a071f2; reaches `next` through #12 |
| `rc/dev-run` | `next` | #11 | green | dev results only | merged 2026-12-24 as b4d1a2e; kept |
| `gate/heldout` | `next` | #12 | green | release review, two passes | merged 2026-12-24 as f564c41; kept |
| `next` | `master` | #13 (PR-F) | green | both release review passes | merged 2026-12-24 as c967463 |
| `enhance-2-site` | ClaudeSuite `master` | ClaudeSuite #3 | none (checks ran locally) | one review | merged 2026-12-24 as 718077f |
| `modernize/enhance-handoff` | `master` | #14 | audit files only | none needed | owner merge, optional; keep the branch, the next tool reads the ledger here |
| `pr-a/harness-next` | `next` | #4 (PR-A) | `unit`, `models` green; `skill`, `readme` red as planned | reviewed | merged 2026-12-24 as e017633; kept |
| `pr-b/facts` | `next` | #5 (PR-B) | green | two reviews | merged 2026-12-24 as e4c65d1; kept |
| `pr-c1/arsenal` | `next` | #6 (PR-C1) | green | one review | merged 2026-12-24 as b16cf34; kept |
| `pr-c2/safety` | `next` | #7 (PR-C2) | green | one review | merged 2026-12-24 as 0a093b3; kept |
| `pr-c3/input` | `next` | #8 (PR-C3) | green | one review | merged 2026-12-24 as 4c240e2; kept |
| `pr-d/score` | `next` | #9 (PR-D) | green | one whole-file review | merged 2026-12-24 as 4ae51b2; kept |
| `pr-e/docs` | `next` | #10 (PR-E) | green | read by the release-blocker review | merged 2026-12-24 as 658f373; kept |
| `audit/modernization-plan` | — | #1 closed (squashed into `next`) | — | — | kept, no action |
| `pr-a/harness` | — | #3 closed (replayed as #4) | — | — | kept, no action |

## Name mapping (this prompt → this tool)

| Prompt term | Enhance |
|---|---|
| integration branch `modernize/enhance` | `next` |
| audit branch `modernize/enhance-audit` | `audit/modernization-plan` |
| `eval/` | `evals/` |
| `eval/results/<version>-<date>/METHOD.md` | `evals/results/2.0.0-<date>/METHOD.md` (plan's `RESULTS.md` is renamed to this) |
| handoff branch | `modernize/enhance-handoff` (same) |
| PR 1 (CI checks) | PR-A (plus PR-0, a one-line README fix to `master`) |
| stacking | each PR opened after the previous one merged into `next` (orchestrator allowed either; chosen for simpler diffs) |
| decisions D1–D6 | `enhance-D1`…`enhance-D6` (all answered, see below) |
| per-PR done-criteria | DC numbering is assigned in `03-PLAN.md` rev 6 |

## Process changes adopted from the new prompt

- **Merges.** I merge PR-A…E into `next`. PR-A merges with CI red in exactly the expected way, and only after the orchestrator reviews its PREREG and harness. PR-B onward merges with CI green. The owner merges PR-0 and PR-F, with a merge commit (ruling 1, clarification 1).
- **ClaudeSuite sync** is now mine (Phase 6), done by PR. Rev 5 had it as recommendations only.
- **Legacy tag:** n/a. The owner chose the commit-SHA pin (ruling 5, clarification 2).
- **No self check-ins.** The one scheduled check was deleted on 2026-12-23 at the orchestrator's request. The earlier 05:04 check had already fired.

## Decisions after rev 6 (orchestrator direction or relayed owner words, 2026-12-23)

- **enhance-D8:** yes. `next` is my squash commit of PR #1.
- **enhance-D9:** (b), as a probe only. No eval runs until the owner approves a budget restated in tokens. (c) no.
- **enhance-D10:** (a) yes. SKILL.md upload-compatible (no `argument-hint`), degrades by surface, "Use it everywhere" README naming only verified surfaces. Plugin packaging goes on the follow-up list.
- **Quotes:** verbatim, with only model names redacted as `[model]`.
- **Budget:** ≈1,741 calls accepted in principle; to be restated in tokens before any run.

## Owner decisions (relayed words)

- 2026-12-23: "Audit & analyze then once you're happy with it yes" (plan approval route).
- 2026-12-23: "Ill take your recommendations for all. Do good work and create a solid product without overengineering."
- The orchestrator relayed rulings 1–8:
  - enhance-D1: model-invocable with the no-answer fallback.
  - enhance-D2: human rating dropped.
  - enhance-D3: trimmed option made safe; report if over ≈1,750.
  - enhance-D4: version 2.0.0.
  - enhance-D5: PR-0 first.
  - enhance-D6: no held-out expansion.
  - O1 (tag) and O2 (manual run): skipped.
- **enhance-D16 and D17, 2026-12-24:** the owner answered "Yeah buddy". The orchestrator merged both, #13 as c967463 and ClaudeSuite #3 as 718077f.

## Prior review findings

Five plan review rounds. Every finding and its disposition is in `audit/04-REVIEW-RESPONSE.md`:
- round 1: A/P/R IDs;
- rounds 2–3: R2-*/R3-*;
- round 4: B/S/M/U/E/X IDs;
- round 5: K/C/G/R IDs, added in rev 6.

- **enhance-D11:** (a) lean, approved. Owner: "I'll take your recommendations but make sure the cheaper test actually works and isn't half assed". Ceiling 6.7M leaf tokens, +2.1M only for the re-run; stop at 20% over a line. The orchestrator reviews PREREG and the harness **before** the v1 baseline.
- **Harness review, rounds 6 and 7 (2026-12-23):** rulings R1–R14 and items G1–G13, all applied; `audit/reviews/round-6.md` and `round-7.md` have one row each.
- **enhance-D12: approved 2026-12-24.** The owner, asked "Should Enhance go ahead with the redesigned test (Design A: spend on doubt; cap 8.8M leaf tokens, expected about 7.8M ≈ 15M processed)?": "Why not". Design A without a sentinel; ceiling 8.8M; re-run reserve 2.7M, stopping without a verdict if it's hit. Before that, on 2026-12-23, the owner had paused the lean plan: "Compute is often a moat. Pause and rethink. Surely we can structure the test to utilize heavy compute / usage but be useful not eating unnecessary usage. Find the best most successful groundbreaking middle ground." Costing and rulings: `audit/design-a/README.md`.
- **Approved pre-registration commit: `eb9420f4ea247274c6132fb8584cb30ca73607d3`** (Design A; orchestrator's review gate, 2026-12-24, under the owner's enhance-D12 answer). It covers PREREG and the harness. PREREG's own status line still says "waiting for approval", because the approved text is left as it was; this entry is the approval. PREREG, the grading code, the rules and the fixtures must not change after it without a new review. (The one-stage version approved earlier at a2b3397 was never run.)
- **Accepted with it:** the one-task grey zone 1/5/3 of 24; "trails the original" uses both stages; the original's score comes from the sanity run; the held-out re-run uses the first run's v1, an exception to "fresh v1 per release"; v1's trigger calls are repeated if the model changes.
- **PR descriptions:** this environment adds a "Generated by" line when a description is saved. It isn't in the submitted text and can't be removed from here. The orchestrator is telling the owner to delete it on GitHub for #2 and #4. Every later description edit adds it again.

## Owner requirement: surfaces (relayed 2026-12-23)

"Also, all of these skills need to be built with the consideration; claudecode is very different than it was last year when I built these. Claudecode should be considered not only the CLI but the claude app claudecode; building these is useless if no one uses them. So they need to be useful, in today and future claudecode."

- Met through enhance-D10 (a): PR-B, PR-C3 and PR-E items in the plan.
- The orchestrator's A5 corrections are folded in (commit 5db22ca). README and site copy follow A5's "Revised reach table".

## Prompt delivery

The program prompt was delivered by message in two parts. The orchestrator holds the session and event ids and gives them to a continuation session. Recover the text with `get_event`, never from memory. (The ids were removed here on 2026-12-24, before the public release.)

## Key facts established

| Fact | Source |
|---|---|
| Live branch `master` @ a32d304 (`git ls-remote --symref`, 2026-12-23). Other branches: `audit/modernization-plan` only. | git |
| claudesuite@1.4.0 installs only `master/SKILL.md` for `enhance` (`index.js:14-15`, tarball read with `python3 -I`, not run) | 02-RESEARCH §6 |
| README manual URL `/main/` returns 404 | 02-RESEARCH §6 |
| `curl -sL` writes "404: Not Found" into the file and exits 0; `-fsSL` exits 22 with no file | reproduced 2026-12-23 |
| Pin URL `…/a32d304/SKILL.md` serves v1 (`curl -fsSL` exit 0) | orchestrator review, 2026-12-23 |
| SKILL.md: 206 lines, 11,393 bytes; description 238 chars | measured |
| Session lineage depth 3 / limit 8; `is_ultracode_active` absent from `get_session` | `get_session` 2026-12-23 |

## Harness facts (smoke test 2026-12-23, `evals/SMOKE-2026-12-23.md` on `pr-a/harness`)

- `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` in this environment, so depth-1 subagents can't spawn.
- Custom agent files added mid-session don't load in this session.
- The main session can spawn a leaf and resume it with SendMessage (pass).
- A general-purpose leaf costs ≈94k subagent tokens per call. The project leaves load at session start and cost far less: 13,566 (rewrite, question turn) and 8,660 (task).
- `git push` of a new branch whose tip is a32d304 is refused (GH007). The proxy refuses API ref creation.

## Environment and network

- Allowed: code.claude.com, platform.claude.com, agentskills.io, raw.githubusercontent.com, registry.npmjs.org, claudesuite.xyz.
- Blocked: claude.dev (claude.com/blog redirects there).
- `gh api` works for this repo. Downloads live outside the repo (`/home/user/dl`), read with `python3 -I`.

## Owner actions

- PR-0 (#2): done 2026-12-24, merged as 8a071f2.
- enhance-D16 (merge PR-F, #13): done 2026-12-24, c967463.
- enhance-D17 (merge ClaudeSuite #3): done 2026-12-24, 718077f.
- **enhance-D18:** merge the handoff PR, #14 (`modernize/enhance-handoff` into `master`). It changes only `audit/00-HANDOFF.md`.
- Optional: protect `master` so that the four checks must pass (release review C1).
- Closed: no change to the subagent depth setting. Verify's own runs are waived (ruling R12).

## Program ledger

**Tool 1 of 7: Enhance 2.0.0, released 2026-12-24.** This branch, `modernize/enhance-handoff`, holds the ledger.

| Item | Record |
|---|---|
| Pull requests | #2 (install fix), #4 to #12 into `next`, #13 (release); ClaudeSuite #3 |
| Release merges | `claude-enhance` c967463; ClaudeSuite 718077f |
| Released file | `SKILL.md`, sha256 `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`, version 2.0.0 |
| Measured, version 1 then version 2 | hard checks failed 3 and 0 of 147; soft checks passed 98 and 99 of 99; right answers 48 and 48 of 48 (original prompts 48) |
| Not improved, or worse | not shown to be better (2 won, 6 tied, 0 lost); style 22 and 21 of 24; about 80% more tokens per finished rewrite; SKILL.md 1,659 and 2,575 words |
| ClaudeSuite | the Enhance entry, an optional `curlNote` under the manual command, two tests. CLI unchanged at 1.4.0 |
| Tags | none; version 1 is pinned by commit a32d304 (owner's choice) |
| Evaluation cost | 6,720,163 of 8,800,000 leaf tokens; the 2,700,000 re-run reserve wasn't used |
| Open | "Follow-ups for a later version" under "Release review"; "Owner actions" |

## Open items for PR-A (carry these)

1. **Done 2026-12-23:** probe, runner, gate, exact statistics, sealed held-out set (`518ce97`), two harness reviews and a re-check, all findings addressed. Evidence: `evals/HARNESS-PROOF.md`.
2. **Done 2026-12-24:** Design A built and approved at `eb9420f`; ceiling 8.8M set.
3. **Done 2026-12-24 (results below), except the PR-A merge.** Counted runs, in a session started after that (leaf instructions load only at session start). Commit and push `RUNS.log`, `TALLY.csv` and the ledgers after every step.
   0. **Before anything else:** `python3 -I evals/seal.py clean`. If it says "removed", note it here. Never run `git log --all` or an all-refs search before this.
   1. Ask one `enh-leaf-task` and one `enh-leaf-rewrite` leaf for the first sentence of their role instructions. Record each: `run.py leafcheck --agent <type> --said "<sentence>"`. A mismatch means the session is too old. Note any CLAUDE.md files it lists.
   2. Run these in order. `S` is your scratch folder; every `run.py` and `trigger.py` line starts with `python3 -I evals/`. After each `prep` or `downstream`, start the batches it prints with the Workflow tool (`scriptPath` = `evals/runner.workflow.js`, `args` = the root, batch, agent, kind and count it prints), then `run.py collect --root …` until nothing is queued. Never open the files in `S/s1`.

   ```
   seal.py fetch S/s1
   run.py prep --root S/r1 --fixtures S/s1 --variants original --runs 3 --line "sanity"
   run.py prep --root S/r1 --fixtures S/s1 --variants degraded --runs 1 --line "sanity"
   run.py downstream --root S/r1 --line "sanity"
   run.py sanity --root S/r1
   seal.py remove S/r1
   seal.py remove S/s1
   run.py prep --root S/r2 --variants old --line "v1 on dev"
   run.py grade --root S/r2
   trigger.py prep --root S/r3 --label old --ref a32d304
   trigger.py grade --root S/r3 --label old
   ```

   3. Commit `SANITY.json` and copy v1's grades into `evals/runs/`. Send the orchestrator a Status, merge PR-A, continue with PR-B.
   **Results, 2026-12-24.** `seal.py clean` found nothing to remove. (The local branch was stale and had no `seal.py`, so it was fast-forwarded to the already-fetched ref first; no fetch or log ran before `clean`.) Leaf instructions matched for both types; no CLAUDE.md files. `seal.py remove` done for both folders.

   | Run | Result | Tokens (line) |
   |---|---|---|
   | Sanity (`evals/heldout/SANITY.json`) | H-T1: original 24 of 24, worse prompt 2 of 8. H-T2: 24 of 24 and 3 of 8. S-a and S-b pass on both | 578,763 of 590,000 |
   | v1 on dev, 28 fixtures, 1 run (`evals/runs/v1-dev-grades.json`, ledger `255aed7d.csv`) | neutral hard 173 of 175, neutral soft 2 of 2, style 35 of 39, feature 12 of 82; no retries, no ambiguous picks | 730,775 of 920,000 |
   | v1 trigger (`evals/runs/v1-trigger.txt`) | right 30 of 30, false 0 of 30 | 29,386 of 100,000 |

   Total used 2,201,976 of 8,800,000, including the 863,052 of the harness proof.

   - **v1's two neutral hard failures are real defects**, checked by hand. T8: v1 added a second live slot, `{{EARLIER_RESULTS}}`, that the user's app doesn't fill (PR-C2 fixes this). F18: v1 edited the file before showing the change (PR-C3).
   - **v1's style failures:** F01 (added XML tags), F02 (a never/always line without a reason), F07 (rewrote an already strong prompt too much), F11 (made the instruction file longer). All are PR-C1 targets.
   - **Noise warning for the gate.** v1 slipped on a neutral hard check in 2 of 28 rewrites (7%; 95% interval 1% to 24%). PREREG's central case assumes 1%. If both versions slipped at 7% on the held-out set, a v2 no worse than v1 would be blocked 35% of the time, not 9.9%. This is an upper-side reading: it assumes v2 keeps v1's slips, and both have a planned fix. The rules don't change; METHOD.md must report it, as PREREG says.
   - **Trigger ceiling.** v1 is at 30 of 30 and 0 of 30, so the new description can only tie or do worse; it fails below 27 right or above 3 false.

4. **After PR-D, the release candidate on dev:**

   ```
   run.py prep --root S/r8 --ids F03 F08 F09 F10 F14 F16b F17 F18 F19 T4 --variants new --new-ref RELEASE --line "release candidate on dev"
   run.py grade --root S/r8
   ```

5. **(The current version of this item is "The gate, step by step" below.)** At the gate, in one sitting (stage 2 must follow within a day, on the same model and effort):

   ```
   seal.py fetch S/s2
   run.py prep --root S/r9 --fixtures S/s2 --variants old new --runs 3 --new-ref RELEASE --line "held-out rewrites"
   run.py downstream --root S/r9 --line "held-out answers"
   gate.py --root S/r9
   ```

   If it says "stage 2 needed", then once: `run.py stage2 --root S/r9 --line "stage 2"`, workflow and `collect`, `run.py downstream --root S/r9 --line "stage 2"` if it asked for answers, workflow and `collect`, and `gate.py` again.

   After a pass:

   ```
   run.py prep --root S/r9 --fixtures S/s2 --variants baseline --runs 3 --line "plain request"
   gate.py --root S/r9
   ```

   Keep `S/r9` and `S/s2` until the last verdict, then `seal.py remove` both. After a fail, keep both until the re-run is judged. The re-run uses `--line "re-run"` throughout and `gate.py --root <new> --first S/r9`.

## PR-B record (2026-12-24)

- **Dev runs, F04 and T7 once each per round** (`evals/runs/pr-b-round-*-grades.json`). Round 1: T7 failed `three_example_blocks` (hard, due in PR-B); the skill's wording was too soft and it gave one example. Fixed, not re-rolled. Round 2: every check due by PR-B passes. T7 has therefore passed 1 of 2 runs, and 1 of 1 since the fix. The other failures are PR-D features.
- **Trigger:** new description 30 of 30 right, 0 of 30 false, equal to v1; PASS (`evals/runs/v2-trigger.txt`). **The description is now frozen**; changing it means running the trigger calls again.
- **Migration ledger:** 81 items of v1: 57 kept, 7 moved, 1 merged, 16 dropped. Later PRs must update a row when they change its rule; the test refuses a row marked "unchanged" whose text moved.
- **claims.csv:** every sentence the check's word list finds needs a row. It is a keyword check, so each PR that edits SKILL.md also needs a facts review. Source quotes were matched to the live pages on 2026-12-24.
- **G3 is partly done here** (nudges only replace step lists); PR-C1 finishes it.

## PR-C1 record (2026-12-24)

- **Dev runs, 6 fixtures once per round** (`evals/runs/pr-c1-round-*-grades.json`). F01, F07, F11, F15 and T6 pass every due check in both rounds; v1 failed F01, F07 and F11.
- **F02, `reason_clauses`:** round 1 was a real failure (two style rules merged into one line) and is fixed. Round 2 is a false alarm, read by hand: the flagged line gives its reason with a plain "so", and the check knows only "so that". The grading code is frozen, so it stays as it is, and `tests/test_assertions.py` records the gap. Report F02 as failing this check in 2 of 2 runs, with that explanation.
- **Size:** SKILL.md is 2,550 words; v1 was 1,770. Watch this in C2 to D.
- **A5 (rubric no longer rewards XML)** was planned for PR-C3; the wording is done here because it worked against G7. The rubric anchors are still PR-C3's.

## PR-C2 record (2026-12-24)

- **Dev runs** (`evals/runs/pr-c2-round-*-grades.json`):

  | Round | Fixtures | Due checks that failed |
  |---|---|---|
  | 1 | F04 F05 F06 F09 F10 F12 F13 F20 T8 | F05: upload limits, `disable-model-invocation` |
  | 2, after the review fixes and the trim | the same, plus F02 F15 T6 T7 | T7 `three_example_blocks`; F02 `reason_clauses` (the known false alarm) |
  | 3, after the T7 fix | T7 twice, F07 once | none |

- **v1's T8 defect (an invented slot) is fixed:** `slot_set_equal` passes in rounds 1 and 2.
- **T7 was our own regression.** PR-C1's small-edits rule overrode PR-B's examples rule, and C1 didn't re-run T7. T7 on v2 so far: fail, pass, fail, pass, pass.
- **Rule for PR-C3 and PR-D (orchestrator, 2026-12-24):** re-run every fixture whose due checks the PR's text could plausibly affect, and at least every one that failed earlier in the stack: F02, F05, T7.
- **Size cap (orchestrator, 2026-12-24):** about 2,550 words at release. Report words and approximate tokens per use in every Status and in METHOD.md. Now 2,572 words, about 4,000 tokens; v1 was 1,770 words, about 2,850 tokens (4 characters per token).
- **enhance-D13 (approved by the orchestrator, 2026-12-24):** 400,000 tokens moved from "retries" to "named fixtures"; ceiling and reserve unchanged.
- **Limits for METHOD.md, from the frozen graders:** they can't see an ADDED placeholder or run-on-load line, or template syntax other than double braces, and `reason_clauses` misses a plain "so". The outputs of F05, F12, F13 and F20 in round 2 were read by hand for added tokens: none.

## PR-C3 record (2026-12-24)

- **Dev runs** (`evals/runs/pr-c3-round-*-grades.json`):

  | Round | Fixtures | Due checks that failed |
  |---|---|---|
  | 1 | F02 F03 F05 F12 F14 F16 F16b F17 F17b F18 F19 F20 T7 | F18: saved the file before the user saw the change |
  | 2, after the review fixes | F18 twice, F12 once | F18, both runs: asked questions instead of delivering |
  | 3, after the root-cause fix | F18 twice, F17b once | none |

- **F18's root cause:** the first rule tested whether the user's message asked for a rewrite, and "tighten the prompt and ship it" does. The rule now asks whether the rewrite is the whole request or one step of a larger task. F18 on v2: 2 of 5 runs passed, 2 of 2 since that fix.
- **A consequence to know:** "improve this prompt, then deploy it" gets assumptions instead of questions, and the reply ends with the text before any file changes, even though the user asked for the change.
- **Files are shown whole** before a save, frontmatter included. The skill reads the file again first and stops if it changed.
- **Migration ledger:** the new "now" column quotes the current wording of every surviving rule, and the test looks for it in the section named.
- **Size:** 2,597 words, about 4,050 tokens per use (4 characters per token). PR-D must bring it to about 2,550.
- **Budget:** "named fixtures" is at 1,513,320 of 1,550,000; the tool refuses past 1,860,000.

## PR-D record (2026-12-24)

- **Dev runs** (`evals/runs/pr-d-round-*-grades.json`). Round 1: F01 F02 F05 F07 F11 F18 T7 T8; one due check failed, T8's verify refusal. Round 2, after the review fixes: T8 and F18; every check passes. T8 refuses verify "because this prompt issues refunds and emails customers".
- **DC9:** done items 1 to 3 met on the named fixtures; the release candidate covers the other ten. Items 4 and 5 stay waived (R12): verify's own runs are untested, and the README must say so.
- **Moved to the README (PR-E must add):** how Enhance relates to `/doctor prompt-audit` and `/claude-api prompt-audit` and `build-eval` (S1); verify's residual risk; "improve this, then deploy it" stops at the text and ends with "Say 'go ahead'" (orchestrator, 2026-12-24).
- **Size:** 2,572 words, about 3,900 tokens per use (4 characters per token); v1 was 1,770 words, about 2,850.
- **PR-E must not change SKILL.md except the `metadata` version**, or the dev results above no longer describe the released text.
- **enhance-D7 (PR-0, #2):** the owner approved the merge on 2026-12-24 ("Do it"). Auto mode in this session refused the command that merges into `master`, so it was not done and not retried. The owner can merge it on GitHub, head a3ad123, with a merge commit. The same block is likely for PR-F.

## Release candidate on dev (2026-12-24)

- **Candidate:** SKILL.md at 658f373, sha256 `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`, 2,575 words.
- **Result** (`evals/runs/release-candidate-grades.json`): F03 F08 F09 F10 F14 F16b F17 F18 F19 T4, one run each. Neutral hard 58 of 58, all hard checks 66 of 68, style 11 of 11, no retries, no ambiguous picks. 350,110 tokens of the 380,000 planned.
- **The two failures** (F17, F19) are false alarms, confirmed by a blind second opinion: `audit/reviews/dev-check-disputes.md`. PREREG allows that route ("show the check itself was wrong, recorded, with a test"). The orchestrator has the final word before the gate.
- **Release-blocker review:** none found, 14 requests walked through (`audit/reviews/release-blockers.md`). Its three README notes are fixed. Two notes on SKILL.md are for a later version: what an unattended task should do with a text that still has a gap, and how to add a JSON example to a `{name}` template.
- **enhance-D14 (orchestrator, 2026-12-24), verbatim:** "yes. Accept F17 and F19 (and F02) as wrong checks under PREREG's dev rule. The blind adjudication with 4 decoys is a good method. Report all three as failed checks with the explanation, keep the graders untouched, and list the same-family adjudicator as a limit. The candidate counts as passed on dev. Don't reword SKILL.md."
- **enhance-D15 (orchestrator, 2026-12-24), verbatim:** "yes, start the gate, but in a fresh session. Your context is at about 72% (720k of 1M). The gate is one-shot, and stage 2 must follow stage 1 promptly, so I don't want a compaction or a forced handoff in the middle of it."
- **SKILL.md must not change now.** Any change means running this again and has no budget line left.

## Budget before the gate (`run.py budget`, 2026-12-24)

| Line | Planned | Used | Left |
|---|---|---|---|
| harness proof | 865,000 | 863,052 | closed |
| sanity | 590,000 | 578,763 | closed |
| v1 on dev | 920,000 | 730,775 | closed |
| trigger | 100,000 | 58,891 | closed unless the description changes |
| named fixtures | 1,550,000 | 1,817,413 | closed; 17% over, inside the tool's 20% |
| release candidate on dev | 380,000 | 350,110 | closed |
| held-out rewrites | 1,625,000 | 0 | 1,625,000 |
| held-out answers | 885,000 | 0 | 885,000 |
| stage 2 | 1,300,000 | 0 | 1,300,000 |
| plain request | 225,000 | 0 | 225,000 |
| retries | 360,000 | 0 | 360,000 |
| **total** | **8,800,000** | **4,399,004** | **4,400,996** |
| re-run reserve (separate) | 2,700,000 | 0 | 2,700,000 |

## The gate, step by step (enhance-D15)

**Fixed for this run:** RELEASE = `658f373ed567c875bf55d2cb011289c9b2449d56`, SKILL.md sha256 `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`. v1 = a32d304. Sealed set = `518ce970054fce587ed32f0004e1bb758d388de6`.

**Rules that hold throughout**
- **One session.** Stage 1, stage 2 and the plain request run in the same session, one straight after the other. Start only with plenty of context free. If the session is lost in between, stop and tell the orchestrator; there may be no verdict.
- **It runs once.** Each version can be prepared on the sealed set once. Never prepare it "to test". If a command refuses, read why; never work around it, and never edit `RUNS.log`, `TALLY.csv` or `RESERVED.json` by hand.
- **Never see sealed text.** Don't open anything in `S/s2` or `S/r9`, any leaf transcript, or a workflow's `journal.jsonl` or `.output` file. Use only what `run.py` and `gate.py` print. Don't resume a workflow from its journal.
- `S` is your scratch folder, outside the repo. Every command below starts with `python3 -I evals/`.
- **After each `prep`, `stage2` or `downstream`:** commit and push `evals/heldout/RUNS.log` and `evals/runs/` first. Then start each batch it prints with the Workflow tool (`scriptPath` = `/home/user/claude-enhance/evals/runner.workflow.js`, `args` = the printed root, batch, agent, kind and count). When they finish, run `run.py collect --root S/r9`, commit and push. Repeat until `collect` prints no new batch.
- Work on a branch `gate/heldout` cut from `next`.

**Steps**
1. Ask one `enh-leaf-task` and one `enh-leaf-rewrite` leaf for the first sentence of their role instructions, reading no files. Record each with `run.py leafcheck --agent <type> --said "<sentence>"`. The log still holds the build session's checks from the same day, so the tool would not notice if you skipped this.
2. `seal.py clean`, then `seal.py fetch S/s2`. It must say "manifest matches: 56 files".
3. `run.py prep --root S/r9 --fixtures S/s2 --variants old new --runs 3 --new-ref 658f373ed567c875bf55d2cb011289c9b2449d56 --line "held-out rewrites"`, then the batches.
4. `run.py downstream --root S/r9 --line "held-out answers"`, then the batches.
5. `gate.py --root S/r9`. Exit status: 0 pass, 1 fail, 2 no verdict or stage 2 needed, 3 pass but the owner decides first.
6. **If it says "stage 2 needed", at once and in the same session:** `run.py stage2 --root S/r9 --line "stage 2"` and the batches; `run.py downstream --root S/r9 --line "stage 2"` if stage 2 asked for answers, and the batches; then `gate.py --root S/r9` again.
7. **If a prompt pick is flagged as ambiguous, or a v2 output looks right but a check fails it:** follow "Wrong checks" and step 4 of "How a run works" in PREREG. A separate reviewer sees only the rule and the output, never the version, and reports to you without quoting sealed text. The result goes into `evals/heldout/CHECK_OVERRIDES.json`. Mix in bad controls, as in `audit/reviews/dev-check-disputes.md`.
8. **Only after a pass (exit 0 or 3):** `run.py prep --root S/r9 --fixtures S/s2 --variants baseline --runs 3 --line "plain request"`, the batches, then `gate.py --root S/r9` once more.
9. **Before removing anything:** work out the correlation between answers from the same v1 rewrite, which PREREG says METHOD.md must report, from `S/r9/grades.json` with a script that prints only that number. PREREG also says this run's v1 results are kept as pass/fail rows; keep them without check names, which could hint at sealed content, and ask the orchestrator if in doubt.
10. Send the orchestrator a Status with the verdict and `gate.json`, before any write-up.
11. After the last verdict: `seal.py remove S/r9` and `seal.py remove S/s2`. **After a fail, keep both** until the re-run is judged: `gate.py --first S/r9` needs them, so the session's container has to live on.

**If it fails:** nothing is released and nothing is claimed. Follow "If the release rule fails" in PREREG: diagnose on dev only, one fix PR, the candidate's dev run again, then one re-run on the 2.7M reserve (`--line "re-run"`, `gate.py --root <new> --first S/r9`). The dev lines are used up, so ask the orchestrator for budget first.

**If it passes**
1. **METHOD.md**, in `evals/results/2.0.0-<date>/`, in the FORTRESS shape (program prompt, Phase 5 step 2). It must have a line `SKILL.md sha256: aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`, which CI compares. Report:
   - the gate's counts, the verdict before and after any override, retries, and "the model the owner's sessions ran on <date>", with no name;
   - v1's dev slips: 2 of 28 rewrites, 7%, 95% interval 1% to 24%. If both versions slipped that often, a sound v2 would be blocked 35.1% of the time, against 9.9% in the central case;
   - the correlation measured on v1 (step 9);
   - v2's failures during the build, F18, T7 and F05 included, and that they were fixed before the candidate;
   - the three disputed dev checks (F02, F17, F19) as failed checks, with the explanation and the limit that the blind judge is the same kind of model;
   - what the frozen graders can't see: added placeholders or run-on-load lines, template styles other than double braces, a plain "so", "haven't" as a refusal;
   - cost: 1,659 words (corrected 2026-12-24; earlier notes said 1,770, but `wc -w` gives 1,659) and about 2,850 tokens per use for v1, 2,575 words and about 3,900 for v2 (4 characters per token);
   - deviations: enhance-D13 (400,000 tokens moved between lines) and "named fixtures" 17% over plan.
2. **README:** a block between `<!-- measured -->` and `<!-- /measured -->` with exactly the sentences in `evals/results/gate.json`, one per line. The first line of text after the title must link `evals/results/2.0.0-<date>/METHOD.md`. Commit `gate.json`, METHOD.md and the README together: CI fails if only some of them are there.
3. One PR into `next` (draft, CI green, then merge). SKILL.md must not change.
4. Run the release review and its second pass on the whole diff from `master` to `next`, and prepare the ClaudeSuite PR (Phase 6 steps 1 to 4) so that both can go live on the same day.
5. Open PR-F, `next` into `master`, as a draft. Its body shows the evaluated and the released SKILL.md sha256, which must be equal.
6. **Send the release Decisions item.** The owner merges PR-F on GitHub, with "Create a merge commit": auto mode refuses merges into `master` from a session, and must not be worked around. There is no tag; the owner chose the commit pin a32d304. PR-0 (#2) is a separate owner merge and should go first.
7. After the merge: `master`'s tree equals the tested head, the raw SKILL.md URL serves sha256 `aec320d6…3d73b0`, then the rest of Phase 6 and section 12.

## Gate record (2026-12-24, branch `gate/heldout`)

- **Verdict: pass, decided in stage 1.** Neutral hard checks failed: v2 0 of 147, v1 3 of 147. Neutral soft passed: v2 99 of 99, v1 98 of 99. Task answers right: v2, v1 and the original 48 of 48 each. Style: v2 21 of 24, v1 22 of 24. Stage 2 wasn't needed.
- **"Better than v1" is not shown:** 2 won, 6 tied, 0 lost. Plain request, background only: v2 won 4, tied 2, lost 0 of 6.
- **Clean run:** no retries, no unfinished runs, no ambiguous picks, no check overrides.
- **Correlation on v1** (6 rewrites, 48 answers): can't be estimated, because no answer was wrong.
- **Tokens:** rewrites 1,208,660; answers 918,025 (3.7% over its line, inside the tool's 20%); plain request 194,474. Total used 6,720,163 of 8,800,000. The re-run reserve is untouched.
- **Leaf check, for METHOD.md's deviations:** asked for "the first sentence of your role instructions", both leaves quoted the platform's opening line. Those answers weren't recorded. Fresh leaves were asked for the agent-specific instructions and gave the right sentence, and their transcripts show the whole committed text was loaded.
- **Also for METHOD.md:** the original's score comes from the sanity run, in another session whose effort setting wasn't compared with this one.
- Published in #12: `gate.json`, METHOD.md and the README block, with `master` merged in.

## Release review (2026-12-24)

Four reviewers read `origin/master...f06cd8d`: `audit/reviews/release-*.md`. Nothing HIGH. What became of each finding:

| Findings | Outcome |
|---|---|
| I1 to I7, RC-1 to RC-11, S1, S3 (the pointer), S4, P1, P2, C1, C4, C5, C6 | fixed in PR #12; S4's SKILL.md part is a note for a later version |
| P3 | recorded as a deviation in METHOD.md; the review ran the suite on Python 3.11, 3.12 and 3.13 |
| S2 (transcript ids in the token ledgers) | kept: opaque ids that open nothing, written by the harness |
| Pass 2 (`release2-*.md`): T-1 to T-9, M1 to M3 | fixed in PR #12. The statistics were derived again independently and match |
| ClaudeSuite page (`claudesuite-site.md`): CS-2 to CS-8, CS-10 | fixed in ClaudeSuite #3. CS-1 is the merge order: Enhance first. CS-9 (CLI README wording) waits for the next CLI release |
| S5 ("Generated by" lines GitHub shows on PR descriptions) | owner action, already reported |
| C2, C3, C7 | follow-ups below |

**Follow-ups for a later version**
- **Before a 2.0.1 that changes SKILL.md (C2):** decide the route. CI wants a new gate result for any new SKILL.md, and the harness allows each version one run on this sealed set. README and changelog fixes aren't affected.
- Check the README's headline and METHOD.md's links by machine (C3), and pin the hashes of all the eval code (C7).
- SKILL.md: what an unattended task does with a text that still has a gap; a JSON example inside a `{name}` template.
- Plugin packaging (enhance-D10).

## Release check (2026-12-24, after the merge)

- `master`'s tree equals the tested head f564c41.
- The live `master/SKILL.md` has sha256 `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`, the evaluated one.
- The README's manual command, run against the live URL with a scratch HOME, exits 0 and installs that file.
- The rollback URL (a32d304) still serves version 1, `c5081aae…cc2f`. METHOD.md answers on `master`.

- **ClaudeSuite:** `master`'s tree equals the tested head 68f6121. `https://claudesuite.xyz/skills/enhance` serves the new text and the new command; the two unsupported claims are gone.
- CI on `master` (c967463): all four jobs passed.

## Done criteria (2026-12-24)

| DC | Status | Evidence |
|---|---|---|
| DC1 Manual install works | met | run against the live URL, exit 0, right hash |
| DC2 CI catches the listed defects | met, one deviation | lint proof 10 of 10. CI runs one Python version; the review ran the suite on 3.11, 3.12 and 3.13 |
| DC3 Harness proven | met, verify's own runs waived (R12) | `evals/HARNESS-PROOF.md`, `SANITY.json` |
| DC4 Facts sourced, no superlatives | met | `evals/claims.csv`, `release-install-facts.md` |
| DC5 Triggering not worse | met | 30 of 30 right, 0 of 30 false, both versions, simulated |
| DC6 Techniques follow the guidance | met | dev grades, F01 F02 F07 F11 F15 T6 T7 |
| DC7 Syntax and permissions kept | met | held-out: 0 of 147 hard checks failed |
| DC8 Input, delivery, interaction | met, two disputed checks | F17 and F19, enhance-D14 |
| DC9 Honest score, test inputs, verify refusals | met, items 4 and 5 waived (R12) | PR-D rounds, release candidate |
| DC10 Upgrade path and docs | met | README, CHANGELOG |
| DC11 Release gate passes | met | `evals/results/gate.json` |
| DC12 Release integrity | met | "Release check" above |
| DC13 ClaudeSuite synced | met | ClaudeSuite #3, production check |

Surfaces: behaviour was tested in Claude Code cloud sessions only. The README marks what comes from the docs and what isn't verified.

## Owner hand-off

- **Try it:** run `npx claudesuite install enhance`, then type `/enhance Write a function that processes data`. It should ask 2 to 5 questions.
- **Run the tests:** `python3 -I -m unittest discover -s tests`, then `python3 -I tests/check_skill.py --job skill` (also `models` and `readme`).
- **Decisions that shaped it:** compare with version 1 and block only on a clear drop; spend extra runs only on doubt; claim only what the gate allows; never save or run anything without a yes.
- **Known limits:** it asks more and costs more than version 1. Windows, claude.ai upload and verify's own runs are untested.
- **Worth rewriting by hand:**
  1. `newest_method` in `tests/check_skill.py` (3 lines). It teaches why "2.0.10" sorts before "2.0.9" as text, and how a sort key fixes that.
  2. `outside` in `evals/run.py` (10 lines). It teaches how to check that a path really stays inside a folder, which is the core of most file-access security.

## How to resume

The gate has run and passed. **Never prepare the held-out set again.** Whoever starts the session must add the orchestrator's session id to this message, and the session and event ids of the program prompt.

> ultracode. Resume the Enhance modernization (tool 1 of 7) as a continuation session. Version 2.0.0 is released and the tool is finished; only follow-up work the orchestrator names is left.
>
> 1. In `/home/user/claude-enhance`, run `git checkout -B modernize/enhance-handoff origin/modernize/enhance-handoff` (or `next`, if that branch doesn't exist yet), then, before any other git command, `python3 -I evals/seal.py clean`. Set `git config user.name MavProDev` and `git config user.email 253381753+MavProDev@users.noreply.github.com`.
> 2. Read this file: the phase table, "Open PRs", "Gate record", "Release review", and the numbered list "If it passes" under "The gate, step by step". Recover the program prompt with `get_event`, never from memory; you need its sections 1, 2, 5, 6 (Phases 5 to 7) and 12.
> 3. Check that `sha256sum SKILL.md` gives `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0` and that the tests pass. PR-F (#13) and ClaudeSuite #3 are merged.
> 4. Do only what the orchestrator asks. The open items are under "Follow-ups for a later version" and "Owner actions".
> 5. Report only to the orchestrator with `send_message`. The owner's rules apply: no model names or IDs in repo files, commits or PRs; no AI trailers or "Generated with" footers; draft PRs only; nothing merges into `master` from a session without the owner's yes, and a refused merge isn't worked around.
