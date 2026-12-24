# Release review: install, upgrade and facts

**Verdict: nothing here blocks the release.** No HIGH findings. One MEDIUM (a wrong date in the README) is worth fixing before merge; the rest are LOW.

## Scope

- `gate/heldout@f06cd8d` against `origin/master@8a071f2`. Lens: installing, upgrading, rolling back, and whether facts match primary sources.
- `SKILL.md` is `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`. No finding needs a change to it.

## Method

- **Install, upgrade, rollback:** took the two `curl` blocks out of README.md, changed only the host to a local server holding this checkout's files, and ran them in bash and dash with `HOME` in a scratch folder. Also tried a missing branch, an existing error-page file, and a symlinked skill folder.
- **Live URLs, downloaded and hashed, not run:** `master` and `a32d304` both return 200 with sha256 `c5081aae...` (version 1); `main` returns 404.
- **`npx claudesuite`:** read the published 1.4.0 package. Not run.
- **Frontmatter:** parsed it, compared its keys with the documented six, and ran `claude plugin validate` (2.1.358) on both versions.
- **Facts:** downloaded the pages from code.claude.com, platform.claude.com, agentskills.io and support.claude.com on 2026-12-24 and searched them. Docs line numbers below refer to the `.md` form of each page.
- **Not checked:** a real claude.ai upload, `/enhance` typed in any app, the commands in zsh or on Windows, and the README's test-result numbers beyond a quick comparison with METHOD.md.
- **No direct source found:** the "no" for repo skills in Cowork and app chat (README.md:64). The docs only say that Cowork loads the skills enabled for your account.

## What works

| Case | Result |
|---|---|
| Fresh install; version 1 to 2; 2 back to 1; back to 2 | Exit 0 each time, one file, expected hash |
| Download fails (404) | Exit 22, the installed file is untouched |
| An error page was saved earlier | Replaced by the real skill |
| Symlinked skill folder | Followed, link kept |
| `npx claudesuite install enhance` (read only) | Fetches `master/SKILL.md` and overwrites `~/.claude/skills/enhance/SKILL.md`, so it also upgrades. It stops on any non-200 answer before writing |
| Frontmatter | `name`, `description` (381 characters), `metadata`. No blocked key, valid YAML, no XML tag |

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| I1 | MEDIUM | README.md:30 | The cutoff "before December 2026" is wrong. The broken command stayed on `master` until 23 December 2026, so people who used it from 1 to 23 December are told, in effect, that they're fine | `a32d304:README.md` uses `/main/SKILL.md` with `curl -sL`; `main` returns 404. The fix, a6a598a, was merged by 8a071f2, dated 2026-12-23 21:41 -0500. The old command, run locally, exits 0 and saves the error page | "If you installed with the manual command before 24 December 2026, ..." | CONFIRMED |
| I2 | LOW | README.md:61 | "Not verified" for a claude.ai account skill is too vague for two of the products in this row | Desktop: "Local and cloud sessions also load the skills enabled for your claude.ai account" (code.claude.com/docs/en/desktop, :788; an organization can turn this off). JetBrains: "The plugin runs the `claude` command in your IDE's integrated terminal" (/jetbrains, :40), so the terminal rule applies. No such sentence was found for Remote Control or desktop scheduled tasks | Split the row. Desktop local sessions: "yes, unless your organization turns it off". JetBrains: same as the terminal. Keep "not verified" for the other two | CONFIRMED |
| I3 | LOW | README.md:62 | The VS Code cells for "installed" and "committed to a repo" are more cautious than the docs, and differ from each other for no stated reason | Personal skills load in "All your projects on this machine, but not Cowork or cloud sessions"; project skills in "Sessions in this repository" (/skills, "Choose where skills load"). Neither excludes VS Code, and its settings page lists a `/skills` command (/vs-code-settings, :178). No page names VS Code outright | Use "likely, but the docs don't say so directly" in both cells | CONFIRMED |
| I4 | LOW | README.md:54, :64 | Two things about uploading are missing: it needs code execution turned on, and "claude.ai skill settings" is hard to find in the current app | "This feature requires code execution to be enabled." and "Click "Plugins" in the sidebar, or go to claude.ai/plugins. Click "Add," then select "Upload plugin."" Older sidebars: Customize > Skills (support.claude.com/en/articles/12512180-use-skills-in-claude) | Add: "Turn on code execution first. Upload under Plugins > Add > Upload plugin, or Customize > Skills in an older sidebar" | CONFIRMED |
| I5 | LOW | README.md:99, :111-116 | Upgrade and rollback cover only the copy on one computer. A copy uploaded to claude.ai or committed to a repo stays as it was, and version 1 can't be uploaded, because it has `argument-hint` | The key check gives `argument-hint` for a32d304 and none for 2.0.0. The docs show the error "Unexpected key(s) in SKILL.md frontmatter: argument-hint" (/skills, "Using skill frontmatter outside Claude Code") | Add: "Replace uploaded or committed copies yourself. To upload version 1, first delete its `argument-hint` line" | CONFIRMED (keys); the upload itself was not tried |
| I6 | LOW | README.md:111-116 | Windows users get no way back that we checked. The only rollback is the Mac/Linux form of `curl`, which :23 says isn't verified on Windows, and `npx` always installs `master` | README.md:23; package 1.4.0 has only the `master` URL for enhance | Say the rollback command is for Mac or Linux, and that on Windows you can save the linked a32d304 file over the installed one | CONFIRMED |
| I7 | LOW | README.md:122-123 | The related commands need recent versions, which isn't said. `/doctor prompt-audit` also checks your personal files, not only the repo's | "`/doctor prompt-audit` requires Claude Code v2.1.283 or later"; it covers files "under `.claude/` and `~/.claude/`" (/memory, :106-108). `build-eval` needs v2.1.259 (/skills, :107) | "...checks a repo's and your own instruction files and skills... (needs a recent Claude Code)" | CONFIRMED |

## Notes 3 to 5 in release-blockers.md

| Note | Fixed? |
|---|---|
| 3: unattended tasks may write files | Yes. README.md:105 says so |
| 4: VS Code and claude.ai account skills | Yes. The cell now says "yes". It rests on "In a terminal or VS Code session, a synced skill's `!` lines..." (/skills, :323), because the docs' location table lists only Cowork, cloud and terminal sessions |
| 5: terminal, JetBrains and desktop | Partly. The overconfident "yes" is gone, but the new "not verified" is too vague for desktop and JetBrains (I2) |

## Facts that match

| Statement | Source sentence |
|---|---|
| Terminal loads account skills when signed in (README.md:60) | "Claude Code syncs the skills in sessions where you sign in with your claude.ai account" (/skills). Needs v2.1.273 or later |
| Desktop scheduled tasks load the installed copy (:61) | "run locally on your machine, so they do load `~/.claude/skills/`" (/skills) |
| Remote Control uses the installed copy (:61) | "Remote Control sessions run directly on your machine and interact with your local filesystem" (/remote-control) |
| Cowork and cloud sessions don't load the installed copy (:63-64) | "don't read `~/.claude/skills/` on your machine" (/skills) |
| Cloud sessions load a repo's skills (:63) | "Your repo's `.claude/skills/` ... Yes ... Part of the clone" (/cloud-environments). Some cloud threads in a claude.ai project skip them (/claude-projects, :442) |
| Six upload keys (README.md:66, SKILL.md:179) | "`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`"; any other key "fails with a hard error" (/skills) |
| 1,024 and 1,536 characters, no XML tags (SKILL.md:168) | "Maximum 1,024 characters", "Cannot contain XML tags" (platform.claude.com, Agent Skills best practices); "truncated at 1,536 characters" (/skills) |
| Name limits (SKILL.md:176) | "Maximum 64 characters", reserved words `anthropic` and `claude` (same page); "Must not contain consecutive hyphens" (agentskills.io/specification) |
| Broken YAML (SKILL.md:44) | "the skill still loads with no fields set" (/skills) |
| Prefill (SKILL.md:159) | "Requests with prefilled assistant messages to these models return a 400 error" (platform.claude.com, prompting best practices) |
| AGENTS.md import (SKILL.md:193) | "Claude reads it until you add a `CLAUDE.md` or `CLAUDE.local.md`" (/best-practices, :178). This is the default; a setting can load both |
| `/claude-api` commands (README.md:123) | `prompt-audit` and `build-eval` are both listed (/skills, "Work on Claude API projects") |
