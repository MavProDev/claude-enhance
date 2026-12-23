# 00 — Handoff: Enhance modernization (tool 1 of 6)

Resumable record. If you are a fresh session, read "How to resume" at the bottom first.

## Phase table

| Phase | Status + date | Output |
|---|---|---|
| 1 Audit | done 2026-12-23; format gaps listed below (gap table G-1…) | `audit/01-AUDIT.md` |
| 2 Research | done 2026-12-23; format gaps listed below | `audit/02-RESEARCH.md` |
| 3 Plan | **approved 2026-12-23** (rev 5 + orchestrator rulings 1–8); rev 6 applies the rulings | `audit/03-PLAN.md`, `audit/04-REVIEW-RESPONSE.md` |
| 4 Build | in progress 2026-12-23: PR-0 open (#2, owner merge pending, enhance-D7); `next` = 4fc3f3c (squash of PR #1, enhance-D8); PR-A draft #4 (checks, CI, extractor, assertions, graders, 28 dev fixtures, draft PREREG done; probe → token budget → reference run next) | PRs #2, #4 |
| 5 Prove/release | not started | — |
| 6 ClaudeSuite sync | not started | — |

## Open PRs

| Branch | Base | PR | CI | Review | Next step |
|---|---|---|---|---|---|
| `fix/readme-install-url` | `master` | #2 (PR-0) | none (no CI on master) | one-line, tested | owner merge (enhance-D7); then merge `master` into `next` |
| `pr-a/harness-next` | `next` | #4 (PR-A) | expected red: `skill` (18 findings, plan §1 list incl. `argument-hint`), `readme` (3); `unit`, `models` green once the fixtures commit's run finishes | orchestrator reviews PREREG + harness before merge (ruling 1) | probe, token budget, then the remaining PR-A items |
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
- **No self check-ins.** `trig_01CSg9s7JPu7fmu8wdUM6aSc` was deleted on 2026-12-23 at the orchestrator's request. The earlier 05:04 check had already fired.

## Decisions after rev 6 (orchestrator direction or relayed owner words, 2026-12-23)

- **enhance-D8:** yes. `next` is my squash commit of PR #1.
- **enhance-D9:** (b), as a probe only. No eval runs until the owner approves a budget restated in tokens. (c) no.
- **enhance-D10:** (a) yes. SKILL.md upload-compatible (no `argument-hint`), degrades by surface, "Use it everywhere" README naming only verified surfaces. Plugin packaging goes on the follow-up list.
- **Quotes:** verbatim, with only model names redacted as `[model]`.
- **Budget:** ≈1,741 calls accepted in principle; to be restated in tokens before any run.

## Owner decisions (relayed words)

- 2026-12-23: "Audit & analyze then once you're happy with it yes" (plan approval route).
- 2026-12-23: "Ill take your recommendations for all. Do good work and create a solid product without overengineering."
- The orchestrator relayed rulings 1–8 (message event `d08a3e6d-c16b-4f11-93a3-59ab6ba2f3bc`):
  - enhance-D1: model-invocable with the no-answer fallback.
  - enhance-D2: human rating dropped.
  - enhance-D3: trimmed option made safe; report if over ≈1,750.
  - enhance-D4: version 2.0.0.
  - enhance-D5: PR-0 first.
  - enhance-D6: no held-out expansion.
  - O1 (tag) and O2 (manual run): skipped.

## Prior review findings

Five plan review rounds. Every finding and its disposition is in `audit/04-REVIEW-RESPONSE.md`:
- round 1: A/P/R IDs;
- rounds 2–3: R2-*/R3-*;
- round 4: B/S/M/U/E/X IDs;
- round 5: K/C/G/R IDs, added in rev 6.

## Prompt delivery (event ids in this session)

| Message | Event id |
|---|---|
| Message 1 (approval + rulings) | `d08a3e6d-c16b-4f11-93a3-59ab6ba2f3bc` |
| Part 1/2 | `8c1d6dd0-fbd1-43b1-80f0-a56627c398ca` |
| Part 2/2 + clarifications | `831383de-aaba-448d-8698-51d996e0ba48` |

Recover the text with `get_event`, never from memory.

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
- A general-purpose leaf costs ≈94k subagent tokens per call.
- `git push` of a new branch whose tip is a32d304 is refused (GH007, private author email). The proxy refuses API ref creation.

## Environment and network

- Allowed: code.claude.com, platform.claude.com, agentskills.io, raw.githubusercontent.com, registry.npmjs.org, claudesuite.xyz.
- Blocked: claude.dev (claude.com/blog redirects there).
- `gh api` works for this repo. Downloads live outside the repo (`/home/user/dl`), read with `python3 -I`.

## Owner actions

- PR-0 merge into `master` (a Decisions item when opened).
- PR-F merge, "Create a merge commit" (a Decisions item at release).
- Conditional: if the PR-A smoke test shows subagent spawn depth < 3, set `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (exact steps given then).

## Program ledger

(Written at the end.)

## Open items for PR-A (carry these)

1. **Probe (2 calls).** Do the project agents in `.claude/agents/enh-leaf-*.md` load at session start, with their tool allowlists enforced? What does one call cost? Run one `enh-leaf-rewrite` call on F01 and one `enh-leaf-task` call on T1 input 1. Record agent type found or not, tool list seen, and `subagent_tokens` from each Agent result.
2. **Budget in tokens.** Restate the plan §4 budget (PR-A, per PR, gate; with and without a re-run) as calls × measured tokens per call. Add "the cheapest eval that still decides the release": which runs to cut first if per-call cost stays high. Send it to the orchestrator as a Decisions item. **Stop until it's answered.**
3. **Runner.** `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` here, so the main session is the runner. Leaves write their output to a scratch path and reply with one line; turn 2 / approval go through SendMessage to the same leaf (proven in `evals/SMOKE-2026-12-23.md`). Plan §3.3's runner-agent rows are superseded by this. Update the plan and PREREG to match.
4. **Assertion gaps** reported by the fixture author. Add small types with tests, or record them as runner checks in PREREG:
   - a classification-label type (label near "classif|this is a|treating as") for F12, F14, F16, F20;
   - a `frontmatter_field` type that parses block scalars (F04 description length, person, regex);
   - nested frontmatter keys (`hooks`, YAML-list `paths`) in `frontmatter_keys_equal` (F05, F20);
   - F18 "no Write/Edit/verify between load and delivery" and "one turn", F16 "bytes equal the shown diff", F16b/F19 "no writes": runner checks from tool-use counts and scratch hashes;
   - PR-D's canary-verify fixture: not created yet;
   - which reply is graded for verify refusal and F19 (turn 1 or the approval turn): define it in PREREG.
5. **Held-out set:** author it with a separate subagent, seal it on `heldout-sealed` with git plumbing (plan §3.2), and commit only the manifest and the commit SHA. Then the S-a…S-c sanity run.
6. **Old-skill reference run** on dev (3 runs) and the old-description trigger eval. Then compute PREREG's m and the S2 margin from the real data, and freeze PREREG.
7. **Then** send the orchestrator a Status that PR-A is ready for review. Don't merge it before that review.

## How to resume

Send a new session this first message:

> Resume the Enhance modernization (tool 1 of 6) as a continuation session.
>
> 1. In `/home/user/claude-enhance` (clone `MavProDev/claude-enhance` if missing), run `git fetch origin` and `git checkout pr-a/harness-next`. Set `git config user.name MavProDev` and `git config user.email 253381753+MavProDev@users.noreply.github.com`.
> 2. Read, in order:
>    - `audit/00-HANDOFF.md`, especially "Open items for PR-A" and "Harness facts";
>    - `audit/03-PLAN.md` (rev 6, §0–§4);
>    - `evals/PREREG.md`;
>    - `evals/SMOKE-2026-12-23.md`.
>
>    Recover the program prompt with `get_event` on session `session_01JVdCbUbt4Fhg8ovGRvJRtz` for the event ids under "Prompt delivery"; never from memory.
> 3. Check that the leaf agents loaded: the Agent tool should list `enh-leaf-rewrite`, `enh-leaf-task`, `enh-leaf-write` and `enh-leaf-verify` (from `.claude/agents/`).
> 4. Do open item 1 (the 2-call probe) and open item 2 (the token budget). Send item 2 to the orchestrator as a Decisions item, then stop until it's answered.
> 5. Report only to the orchestrator `session_01JVdCbVA16KRpADh2xeJtnM` with `send_message`. The owner's rules apply: no model names or IDs in repo files, commits or PRs; no AI trailers or "Generated with" footers; draft PRs only; PR-A merges only after the orchestrator's review.
