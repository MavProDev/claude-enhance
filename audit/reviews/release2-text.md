# Release review, second pass: README, CHANGELOG, METHOD.md

**Verdict: no blocker, and SKILL.md needs no change. The published numbers are right. Fix T-1 to T-4 before the merge: each leaves something out that a new Windows user or a sceptic would want to know.**

## Scope

`gate/heldout@fa10048`: README.md, CHANGELOG.md, SKILL.md (sha256 `aec320d6...`, checked) and `evals/results/2.0.0-2026-12-24/METHOD.md` (METHOD below), with extra attention to `git diff f06cd8d HEAD`.

## Method

- Recomputed from committed files: version 1's rows, the gate and token totals, the cost split, budget overruns, size and token estimates, plain-request denominators, trigger counts.
- Listed every failed check in all `evals/runs/*-grades.json`, and used each check's `from` field to decide whether it was due in that round.
- Ran `evals/stats.py`, `tests/check_skill.py` (0 findings) and the unit tests.
- Downloaded and searched the live docs on 2026-12-24: code.claude.com (skills, desktop, jetbrains, memory, commands, setup, cloud-environments, remote-control and the scheduled-task pages) and two support.claude.com articles on skills.
- Read the published `claudesuite` 1.4.0 package. Not run.
- Compared README and CHANGELOG with SKILL.md and with version 1's SKILL.md.
- Not done: held-out text, transcripts, `run.py`, `gate.py`, `seal.py`, any fetch; a real claude.ai upload; any command on Windows. Version 2's held-out counts rest on `gate.json`.

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| T-1 | MEDIUM | README.md:6-7, 85-87 | The README never says that only 2 of the 8 test prompts were ever run to get answers. "On 8 test prompts ..." followed by "48 of 48 right answers", and "The original prompts already got every test question right", read as if all 8 were answered. The other six were only checked by code for things like kept requirements. | METHOD:45: "Two tasks with 8 inputs each, and six rewrites." `v1-heldout-rows.csv` has `task,answers` rows for H-T1 and H-T2 only. PREREG: "original: the user's prompt, unchanged (task fixtures only)". | The measured block is fixed, so add a limit: "**Only 2 of the 8 prompts were run to get answers** (8 inputs, 3 rewrites each). For the other 6, code checked the rewritten text, for example that every requirement was still there." | CONFIRMED |
| T-2 | MEDIUM | README.md:9; METHOD:19, 27 | The plain-request comparison wasn't on equal terms, and this isn't said. Version 2 usually got answers to its questions; the plain request never did. METHOD gives this caveat for version 1 only. | `cost-by-version.csv`: plain request, 18 calls for 18 rewrites, so no question turn. Version 2: 42 calls for 24 rewrites, 18 with a question turn. | METHOD:19, add: "The plain request never asked questions, so it never got the fixed answers that version 2 got in 18 of its 24 runs. Part of these wins may come from that." Add a short form to the README's limits. | CONFIRMED (the difference; its effect is unknown) |
| T-3 | MEDIUM | README.md:17-23 | A new Windows user without Node.js has no way to install. The only route given for Windows is `npx`, the README doesn't say it needs Node.js 18, and Claude Code's recommended installer doesn't need Node. The rollback section has a save-the-file route for Windows; the install section doesn't. "Use the one above there" also suggests `npx` was checked on Windows; no record says it was. | Package 1.4.0: `"node": ">=18"`. Setup docs: the native install (`irm https://claude.ai/install.ps1 \| iex`) is "Recommended", and Node isn't among the requirements. The package's paths look right for Windows (`os.homedir()`, `path.join`). | "`npx` needs Node.js 18 or later. On Windows without it, save [SKILL.md](https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md) as `.claude\skills\enhance\SKILL.md` in your user folder." Say neither route was tested on Windows. | CONFIRMED (missing requirement and route); Windows itself not tried |
| T-4 | MEDIUM | README.md:17 | The recommended install command reports each install to a website, and the README doesn't say so. | Package `index.js`, `pingInstall`: after a successful install it sends a POST with the skill's name to `https://claudesuite.xyz/api/install-count`. It has no opt-out. The package's own README doesn't mention it either. | "The `npx` command also adds one to an install counter on claudesuite.xyz (it sends the skill's name). The manual command doesn't." | CONFIRMED (read, not run) |
| T-5 | LOW | METHOD:72 | The new exception text says "the program's coordinator accepted it". A reader will take that for a person. It was another AI session. The same session approved the pre-registration, under the owner's yes to the design and budget. | `audit/00-HANDOFF.md`:85, 266-267, 378: the orchestrator is a session reached with `send_message`; line 84 has the owner's answer. | "The coordinating AI session accepted it ...". In "What ran", say who approved the pre-registration: "by the coordinating AI session, after the owner approved the design and budget". | CONFIRMED |
| T-6 | LOW | METHOD:70 | "T7, F05, F18 and T8 passed their due checks in every run after the last fix" is true, but for T8 that is one run. PREREG says a fix shown only on dev is described as "passed x of 1 or 2 runs". | Runs after the last fix, from the grade files: T7 4 of 4, F05 3 of 3, F18 5 of 5, T8 1 of 1. | Give those counts in the sentence. | CONFIRMED |
| T-7 | LOW | README.md:54 | The fix for I4 kept only the new menu. Accounts with the older sidebar have no "Upload plugin". Being told to upload a skill as a plugin is also confusing without a word of explanation. | support.claude.com, "Use Skills in Claude": "If you still see Customize in your sidebar, go to Customize > Skills, click the "+" button, click "+ Create skill," then select "Upload a skill."" | Add: "If you see Customize in the sidebar instead, use Customize > Skills > + > Create skill > Upload a skill." | CONFIRMED (docs); not tried in the app |
| T-8 | LOW | README.md:105-113; CHANGELOG.md | The upgrade list leaves out what a version 1 user will notice first: version 2 asks questions far more often and uses more tokens. It is only under Limits, and not in the changelog. | METHOD:27, 39: questions in 18 of 24 runs against 3 of 24; about 80% more tokens per finished rewrite. | Add to both: "Asks questions first much more often, and uses more tokens (about 80% more per finished rewrite in our test)." | CONFIRMED |
| T-9 | LOW | README.md:60-61 | "Yes, when signed in with that account" needs a recent Claude Code, which isn't said. The README does give the version for `/doctor prompt-audit`. | /skills: "Syncing in terminal sessions requires Claude Code v2.1.273 or later." | Add "(Claude Code 2.1.273 or later)". | CONFIRMED |

## The first pass's findings and fixes

I found no first-pass finding to be wrong. Two fixes are incomplete: I4 (T-7) and RC-2 (T-5). RC-1's fix is accurate but hides a sample of one (T-6).

**The statements about the dev failures, checked against the grade files**

| Fixture | Due checks, in order | METHOD |
|---|---|---|
| T7 | PR-B: fail, pass. PR-C2: fail, then pass twice. PR-C3 and PR-D: pass | correct |
| F05 | PR-C2 round 1: two fail. Round 2, PR-C3, PR-D: pass | correct. The verify check also failed before PR-D, when it wasn't due |
| F18 | PR-C3 round 1: fail. Round 2: fail twice. Round 3: pass twice. PR-D twice and the candidate: pass | correct |
| F02 | PR-C1: fail, fail. PR-C2: fail. PR-C3 and PR-D: pass | correct: one real failure, two judged false alarms, two later passes |
| T8 | PR-D round 1: fail. Round 2: pass | correct, but one run (T-6) |

No other version 2 check failed when it was due, apart from F17 and F19 on the candidate, which METHOD reports.

## Checked, no finding

- **Numbers.** Version 1: 144 of 147, 98 of 99, 22 of 24, 48 of 48. Plain-request denominators 111, 81 and 24. The cost split adds up to `TALLY.csv` in calls, tokens and processed tokens. 6,720,163 in total; overruns of 17% and 4%. 80% per rewrite and 15% per call. Sizes 2,575 and 1,659 words, about 3,900 and 2,850 tokens.
- **Error rates.** 9.9%; and 35.1% if both versions slip in 2 of 28 rewrites (9.1% for the task or soft rule, 28.6% for the hard rule); interval 1% to 24%.
- **"Can't be rechecked" (METHOD).** Fair for the version split. The question counts do follow from the committed calls: 42 - 24 = 18 and 27 - 24 = 3.
- **The new surface table.** Desktop: "Local and cloud sessions also load the skills enabled for your claude.ai account, except local sessions when your organization sets `disableSideloadFlags`". JetBrains: "The plugin runs the `claude` command in your IDE's integrated terminal". The rest matches the docs or says it isn't verified.
- **Upload.** "This feature requires code execution to be enabled"; "Click "Add," then select "Upload plugin.""; the ZIP must hold the skill folder. `argument-hint` is rejected, as the README says.
- **`/doctor prompt-audit`.** Covers files "under `.claude/` and `~/.claude/`" and "requires Claude Code v2.1.283 or later".
- **README and CHANGELOG against SKILL.md.** Asking, saving, gaps, unattended runs, verify's refusals and the new self-check, autonomy-budget and step-splitting line all match SKILL.md and version 1's text.

No note for a later SKILL.md beyond those already in the handoff.
