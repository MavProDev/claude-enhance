# Claims and limits: Enhance

## §A Access limits

| Host | Result (2026-12-23) | Notes |
|---|---|---|
| code.claude.com, platform.claude.com, agentskills.io | 200 | `.md` variants used |
| raw.githubusercontent.com | 200 | anthropics/skills, claude-plugins-official, community skills, this repo |
| registry.npmjs.org | 200 | claudesuite tarball, read with `python3 -I`, not run |
| claudesuite.xyz | 200 | site text read |
| github.com web pages | 403 via curl | `gh api` used for this repo |
| claude.com/blog → claude.dev | **blocked by proxy** | the "Gotchas" blog post couldn't be read |
| MavProDev/ClaudeSuite | read via `add_repo` (pre-approved) | cloned at master 45b6b67 |

## §B Claims to verify ("I believe…", never stated as fact elsewhere)

- **B1.** I believe the "Gotchas is the highest-signal section" advice comes from Anthropic's skills blog post. Status: unverified (claude.dev blocked). The plan softens SKILL.md:172 to plain guidance with no attribution.
- **B2.** I believe Claude Code passes the implicit `ARGUMENTS:` value without `${CLAUDE_*}` substitution. Status: undocumented; owner check O2 was skipped by owner choice. Handled with a mitigation instead (U6: pass files by path).
- **B3.** I believe subagent nesting depth ≥3 is available in this environment. Status: the docs say three layers by default ([CC-SUBAGENTS] L1100); PR-A's smoke test checks it here.
- **B4.** I believe a Console "prompt improver" may no longer be documented. Status: not in the current docs index (`llms.txt`, 2026-12-23). Not relied on.

## §C Owner decisions asked and answered

See `00-HANDOFF.md` "Owner decisions" and `03-PLAN.md` §9:
- enhance-D1…D6, answered 2026-12-23;
- enhance-D7 (PR-0 merge), open;
- enhance-D8 (PR #1 squash), open.

## §E Still unverified

| Item | Why | What would settle it |
|---|---|---|
| B1 Gotchas wording | host blocked | the owner pastes the blog text, or the host is allowed |
| B2 append-path substitution | needs a real interactive session | one manual `/enhance` run (skipped by owner) |
| Same-family bias in held-out authoring and grading | inherent to in-session evals | a different-vendor or human grader (out of scope) |
