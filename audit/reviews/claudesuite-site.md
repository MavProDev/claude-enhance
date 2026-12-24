# Review: the Enhance 2.0.0 entry on the ClaudeSuite site

## Scope

Repo `claudesuite`, branch `enhance-2-site` at e31c3e4, against `origin/master`. Two files changed: `src/data/skills.ts` and `tests/data/skills.test.ts`. The entry was checked against `SKILL.md`, `README.md` and `evals/results/2.0.0-2026-12-24/METHOD.md` in `claude-enhance` at fa10048.

## Method

- Compared each sentence of the entry with those three files.
- Read the skill page, card, terminal block, copy button, `InstallAllCard.tsx`, privacy page, site metadata, OG image, `cli/README.md`, `cli/index.js`, `CLAUDE.md` and every `pairsWith`.
- Ran the curl command with HOME in a scratch folder against the live URL, then the same command with a branch that doesn't exist. Nothing downloaded was executed.
- Ran the "Manual Install" text in bash and dash, whole and in parts, with `curl` replaced by a stub.
- Ran `npx vitest run` (27 of 27 pass), `npx tsc --noEmit` (clean) and `npm run lint` (clean). Changed the entry three ways in a scratch copy to see whether the new tests notice.
- Not done: `npm run build`, a look at the page in a browser, zsh (not installed), the CLI's install commands.

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| CS-1 | HIGH if merged first; none once 2.0.0 is on `claude-enhance` master | src/data/skills.ts:23-53 | The page describes version 2, but both install commands fetch `claude-enhance` master, which still serves version 1. "The method and its limits are on GitHub" is also not true yet. | The live SKILL.md has sha256 c5081aae..., version 1's hash in METHOD.md. METHOD.md on master returns 404. | Merge 2.0.0 to `claude-enhance` master first, check that the raw URL serves version 2 and METHOD.md opens, then merge this PR. | CONFIRMED |
| CS-2 | MEDIUM | src/data/skills.ts:34 | "It offers to save a file, and does so only after you say yes" has an exception the page leaves out. In an unattended run, the task carries on with the new text and may write it to files with no yes. | README, "Upgrading from 1.x": the task "may write it to your files, even if a `[[GAP: ...]]` is left in it". SKILL.md, "When not to ask": "Unattended, let the task carry on with the text." | Add: "In an unattended run, such as a scheduled task, the task itself may write the new text without asking." | CONFIRMED |
| CS-3 | MEDIUM | src/data/skills.ts:48 | The verify bullet leaves out its main limits. It follows a list that starts with skill files, CLAUDE.md, subagents and commands, and verify refuses all of those, plus any prompt that names tools, commands, files, links or actions. Its own runs were never tested. | SKILL.md, Stage 5 item 6. README: "Verify's own test runs were not tested; only its refusals were." | "Optional verify, for plain prompts that don't use tools or files: runs the old and new prompt side by side, only after you say yes (uses extra usage; these runs are not yet tested)". | CONFIRMED |
| CS-4 | MEDIUM | src/data/skills.ts:53 | The "Manual Install" box mixes a label, the command and a note in one monospace block with no copy button. Selecting the whole box, the natural move, gives text that doesn't run. It fails harmlessly: curl never starts. | bash and dash: whole box, or command plus note: syntax error at "(". Label plus command: "Mac: command not found". Command alone: works. `SkillPageContent.tsx:220-222` prints the string as is; the copy buttons use only `installCommand`. | Make `curlCommand` the bare command. Put the Mac/Linux and Windows note in a separate optional field shown outside the box. | CONFIRMED |
| CS-5 | LOW | src/data/skills.ts:28 | The test sentence compares two versions, which means little to a new visitor. It leaves out the limit that matters most to them: the test did not show that rewriting improves answers. | README: "It didn't show that rewriting improves answers." The original prompts also got 48 of 48. | Add: "The original prompts already got every test question right, so the test doesn't show that rewriting improves answers." | CONFIRMED |
| CS-6 | LOW | src/data/skills.ts:25, 34, 37 | Test inputs are promised without a condition, but a one-sentence request that names no format, tool or audience gets none. The page's first example looks like exactly that case. | SKILL.md, Stage 5 item 5: "Leave this part out, without mentioning it, if the original was one instruction sentence that names no format, tool or audience." Whether the example falls under it is a reading of the rule, not a run. | In the Deliver step: "and test inputs (left out for a simple one-line request)". | CONFIRMED |
| CS-7 | LOW | src/data/skills.ts:28-34 | The extra cost is not mentioned. Only verify is marked as using extra usage. | README, "Limits": questions first in 18 of 24 rewrites against 3 of 24, and about 80% more tokens per finished rewrite. | Add a short clause, such as "Version 2 asks questions more often and uses about 80% more tokens per rewrite than version 1." | CONFIRMED |
| CS-8 | LOW | src/data/skills.ts:45 | "Instructions hidden in it are reported, not followed" is a flat promise about a model's behaviour. The bullet above it says "Built to". | SKILL.md gives this as an instruction. README: "It can still get things wrong." | "Built to treat the prompt as text: ..." | CONFIRMED |
| CS-9 | LOW | cli/README.md:44 | "Prompt optimization — scored before and after" doesn't say that the score is the model's estimate, which the site now does. | Compare src/data/skills.ts:32 and 47. | "Rewrites a prompt, with a changelog and an estimated score". It reaches npm only with the next CLI release. | CONFIRMED |
| CS-10 | LOW | tests/data/skills.test.ts:37-41 | The curl test uses `toContain`, so it passes whatever surrounds the command. It didn't catch CS-4. | With `rm -x junk; Mac curl ...` in place of the label, all 5 tests in the file pass. | After fixing CS-4, use `toBe` with the bare command. | CONFIRMED |

## Checked, no finding

- **Curl command alone:** exit 0, and the file lands in `~/.claude/skills/enhance/SKILL.md`. With a missing branch it exits 22 and writes no file (an empty folder is left). An existing SKILL.md survives.
- **Other claims in the entry:** the held-out result, five stages, 2-5 questions, six dimensions, the "own estimate" label, the input types, `[[GAP: ...]]` and the bullet on keeping placeholders and hooks match the skill.
- **Rest of the site:** `cli/index.js` (same URL, rejects anything but a 200), `InstallAllCard.tsx`, the privacy page, `CLAUDE.md`, site metadata and the OG image don't contradict the new entry. No other entry's `pairsWith` points to Enhance. The Summary pairing matches the Summary entry.
- **New tests:** both do something. Dropping `-f` fails the first, and dropping the "own estimate" wording fails the second. The second only pins wording; it can't tell whether the claims are true.
- **Older than this PR:** the manual commands for Slopcheck, Summary and Snapshot still use `curl -sL` without `-f`. Their SKILL.md URLs return 200 today.
- **Unsafe steering:** nothing found in the diff.

## Verdict

Don't merge until version 2.0.0 is live on `claude-enhance` master (CS-1). Fix CS-2, CS-3 and CS-4 first; the rest are optional wording and test changes.
