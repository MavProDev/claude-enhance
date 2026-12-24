# Enhance

In a held-out test, we found no large drop in quality from version 1 to version 2: [how we tested it](evals/results/2.0.0-2026-12-24/METHOD.md).

<!-- measured -->
- On 8 test prompts the author of the skill never read, we found no large drop from version 1 to version 2.
- Prompts rewritten by version 2 gave 48 of 48 right answers, version 1's gave 48, and the original prompts gave 48.
- Against version 1, version 2 won 2 prompts, tied 6 and lost 0, which is not enough to call it better.
- Against simply asking for a better prompt, version 2 won 4 of 6 prompts, tied 2 and lost 0. We ran that comparison afterwards, only because version 2 had passed, so it is background, not proof.
- A 10-point drop would have been missed about 4 times in 10.
<!-- /measured -->

Rewrites your prompt using current Claude guidance, is built to keep its working syntax and requirements, and gives you inputs to test it with.

You get the new version, a changelog of what changed and why, and the model's own estimate of the score before and after. It works on plain prompts, system prompts, skill files, CLAUDE.md and other instruction files, subagents and commands.

## Install

```bash
npx claudesuite install enhance
```

This needs Node.js 18 or later. It also adds one to a public install count: it sends the skill's name, `enhance`, to claudesuite.xyz. The manual ways below don't.

Or manually, in a Mac or Linux shell:

```bash
curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md \
  --create-dirs -o ~/.claude/skills/enhance/SKILL.md
```

On Windows without Node.js, save [SKILL.md](https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md) as `.claude\skills\enhance\SKILL.md` in your user folder. We haven't tested any of these on Windows.

If you installed with the manual command before December 24, 2026, run one of these again. The old command pointed to a branch that doesn't exist and saved an error page instead of the skill.

## Usage

```
/enhance Write a function that processes data
/enhance path/to/system-prompt.md
/enhance
```

The third form (no argument) enhances the most recent prompt in your conversation, including one Claude drafted for you. You can also just ask: "improve this prompt: ...".

## What It Does

| Stage | What Happens |
|-------|--------------|
| 1. Analyze | Finds what the prompt is for, where it will run, what's missing and what's already strong |
| 2. Ask | Asks 2-5 short questions to fill the gaps. Skipped when the prompt is already detailed, when nobody is there to answer, or when the rewrite is one step of a larger task |
| 3. Score | Rates the original on 6 dimensions: clarity, specificity, context, structure, completeness, Claude-fit. This is the model's own estimate, not a measurement |
| 4. Transform | Rewrites the prompt with the techniques it needs, then scores it again |
| 5. Deliver | Gives you both scores, the new prompt ready to copy, a changelog, notes on what to check, and test inputs to try it on. It offers to save a file, and does so only after you say yes |

## Use it everywhere

The commands above install it on one computer. For Cowork, cloud sessions and Claude app chat, put SKILL.md in a folder named `enhance`, zip the folder, and add it on [claude.ai/plugins](https://claude.ai/plugins) with "Add", then "Upload plugin". If your sidebar still shows "Customize", go to Customize > Skills, then "+", "Create skill", "Upload a skill". Either way, code execution must be turned on in your claude.ai settings. To share it with a team, commit it to your repo as `.claude/skills/enhance/SKILL.md`.

Where a skill loads depends on how you add it:

| Where you use Claude | Installed on your computer | Added to your claude.ai account | Committed to a repo's `.claude/skills/enhance/` |
|---|---|---|---|
| Claude Code in the terminal | yes | yes, when signed in with that account (Claude Code 2.1.273 or later) | in that repo |
| JetBrains (it runs the terminal version) | yes | same as the terminal | in that repo |
| The desktop app's local sessions | yes | yes, unless your organization turns it off | in that repo |
| The desktop app's scheduled tasks, Remote Control | yes | not verified | in that repo |
| VS Code | likely, but the docs don't say so directly | yes | likely, but the docs don't say so directly |
| Anthropic-hosted cloud sessions and cloud scheduled tasks | no | yes | yes, in sessions that clone the repo |
| Cowork and Claude app chat | no | yes | no |

This table comes from the Claude Code docs ([skills](https://code.claude.com/docs/en/skills), [desktop](https://code.claude.com/docs/en/desktop), [JetBrains](https://code.claude.com/docs/en/jetbrains)), read in December 2026. We tested the skill's behavior in Claude Code cloud sessions only, by giving it to agents as a file, not by typing `/enhance` in each app. SKILL.md uses only the settings that the docs say a claude.ai upload accepts.

Some steps need tools that not every app has. Without file tools, Enhance can't read or save files. Without subagents, it doesn't offer verify.

## Verify, and its limits

Verify runs your original prompt and the new one on the same test inputs, so you can compare the answers. It is optional and starts only after you say yes.

- **It costs usage.** Each run is a separate subagent. Enhance shows you how many before it starts.
- **"Use no tools" is an instruction, not a lock.** The subagents still have their tools, and depending on your permission mode a tool call may run without asking you.
- **It refuses anything that could act:** prompts that name tools, commands, files, links or actions, and every skill, command, subagent or instruction file.
- **Verify's own test runs were not tested; only its refusals were.** The environment we test in doesn't let a subagent start another one.

## What the test can't tell you

- **It can't say version 2 is as good as version 1 in every case.** It says we found no large drop.
- **It probably couldn't have shown "better", even if that were true.** 8 prompts are too few.
- **Only 2 of the 8 prompts were run to get answers,** with 8 inputs each, 3 times. For the other 6, code checked the rewritten text.
- **The comparison with simply asking wasn't on equal terms.** Version 2 usually asked questions first and got answers. The plain request never asked.
- **It didn't show that rewriting improves answers.** The original prompts already got every test question right, so the test could show harm but not improvement.
- **It can miss rare problems,** such as something that goes wrong in 1 of 10 rewrites of one kind of file.
- **It covers 8 prompts and one model.** It says nothing about prompts unlike those, or about other models.
- **The test prompts are public.** We committed to not reading them while building, but nothing enforced it.

The [full method](evals/results/2.0.0-2026-12-24/METHOD.md) has the details, and the [test plan](evals/PREREG.md) has the full list of limits.

## Limits

- **The score is the model's own estimate.** Use the test inputs to judge the result.
- **It can still get things wrong.** Read the changelog, and look at the rewrite before you use it.
- **Pasted skill files:** Claude Code may fill in a file's variables before Enhance sees the text. Give the path instead.
- **Questions:** Enhance uses Claude Code's question window where there is one. We tested only the plain numbered list.
- **Length:** SKILL.md is about 3,900 tokens each time it loads (estimated). Version 1 was about 2,850.
- **It asks more, and uses more.** In our test it asked questions first in 18 of 24 rewrites, against 3 of 24 for version 1. A finished rewrite used about 80% more tokens.

## Upgrading from 1.x

To get 2.0.0, run the install command again. Nothing updates by itself. If you uploaded Enhance to claude.ai or committed it to a repo, replace that copy too.

What changed:

- **Files:** Enhance offers to save the new version, and writes only after you say yes. It won't save while something is still missing.
- **Missing information** is marked `[[GAP: ...]]`, not with a TODO comment.
- **In the middle of a larger task** ("improve this prompt, then deploy it"), it doesn't stop to ask questions. It states its assumptions, shows you the text before any file changes, and ends with "Say 'go ahead' and I'll apply it and carry on." In an unattended run, such as a scheduled task, nobody can answer, so the task carries on with the new text and may write it to your files, even if a `[[GAP: ...]]` is left in it.
- **`/enhance` alone** tells you which prompt it picked, and no longer picks a code block.
- **The score** is a whole number, labelled as an estimate, with a reason for each part.
- **New parts:** test inputs with every non-trivial prompt, and the optional verify, which uses extra usage.
- **More questions, more usage:** it asks questions first far more often than version 1, and a finished rewrite used about 80% more tokens in our test.
- **Smaller edits:** a prompt that is already strong gets a few small changes, and a one-line request stays plain text.

To go back to version 1, in a Mac or Linux shell:

```bash
curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/a32d304/SKILL.md \
  --create-dirs -o ~/.claude/skills/enhance/SKILL.md
```

On Windows, save [version 1's SKILL.md](https://raw.githubusercontent.com/MavProDev/claude-enhance/a32d304/SKILL.md) over `.claude\skills\enhance\SKILL.md` in your user folder. To upload version 1 to claude.ai, first delete its `argument-hint` line, which an upload rejects.

The full list is in the [changelog](CHANGELOG.md).

## Related tools in Claude Code

- `/doctor prompt-audit` checks the instruction files and skills in your repo and in `~/.claude/` for outdated or conflicting instructions. It needs Claude Code 2.1.283 or later.
- `/claude-api prompt-audit` and `/claude-api build-eval` are for prompts inside an app built on the Claude API.

Enhance works on one prompt or file at a time, including text you paste.

## Part of ClaudeSuite

This skill is part of [ClaudeSuite](https://claudesuite.xyz) — a curated collection of open-source Claude Code skills.

## License

MIT
