# 00 — Handoff: Enhance modernization (tool 1 of 6)

Resumable record. If you are a fresh session, read "How to resume" at the bottom first.

## Phase table

| Phase | Status + date | Output |
|---|---|---|
| 1 Audit | done 2026-12-23; format gaps listed below (gap table G-1…) | `audit/01-AUDIT.md` |
| 2 Research | done 2026-12-23; format gaps listed below | `audit/02-RESEARCH.md` |
| 3 Plan | **approved 2026-12-23** (rev 5 + orchestrator rulings 1–8); rev 6 applies the rulings | `audit/03-PLAN.md`, `audit/04-REVIEW-RESPONSE.md` |
| 4 Build | started 2026-12-23: PR-0 open (#2); `next` blocked (GH007, enhance-D8); PR-A in progress (#3, checks + CI done, harness design waiting on enhance-D9) | PRs #2, #3 |
| 5 Prove/release | not started | — |
| 6 ClaudeSuite sync | not started | — |

## Open PRs

| Branch | Base | PR | CI | Review | Next step |
|---|---|---|---|---|---|
| `audit/modernization-plan` | `master` | #1 | none | five rounds done; dispositions in `audit/04-REVIEW-RESPONSE.md` | squash into new `next` (enhance-D8) |
| `fix/readme-install-url` | `master` | #2 (PR-0) | none (no CI on master) | one-line, tested | owner merge (enhance-D7) |
| `pr-a/harness` | `audit/modernization-plan` (temporary) | #3 (PR-A) | run 51256037816: unit ✓, models ✓, skill ✗ (17, expected), readme ✗ (3, expected) | not yet | finish harness after enhance-D9; retarget to `next` |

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

## How to resume

Send a new session this first message:

> Resume the Enhance modernization. Run `git fetch origin` and check out the branch that holds `audit/00-HANDOFF.md`: `next` once it exists, else `audit/modernization-plan`. Read, in order:
> 1. `audit/00-HANDOFF.md`
> 2. `audit/03-PLAN.md`
> 3. `audit/04-REVIEW-RESPONSE.md`
> 4. `audit/01-AUDIT.md`
> 5. `audit/02-RESEARCH.md`
>
> Recover the orchestrator prompt with `get_event` using the event ids above, in session `session_01JVdCbUbt4Fhg8ovGRvJRtz`. Then continue from the phase table's next step. Report only to the orchestrator `session_01JVdCbVA16KRpADh2xeJtnM`.
