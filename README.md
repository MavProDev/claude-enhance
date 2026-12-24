# Enhance

Your prompt, but better. Analyzed. Restructured. Sharpened. You get the new version, a changelog of what changed and why, and the model's own estimate of the score before and after.

A Claude Code skill that takes any prompt and runs it through a 5-stage optimization pipeline.

## Install

```bash
npx claudesuite install enhance
```

Or manually:

```bash
curl -fsSL https://raw.githubusercontent.com/MavProDev/claude-enhance/master/SKILL.md \
  --create-dirs -o ~/.claude/skills/enhance/SKILL.md
```

## Usage

In Claude Code:

```
/enhance Write a function that processes data
/enhance path/to/system-prompt.md
/enhance
```

The third form (no argument) enhances the most recent prompt in your conversation, including one Claude drafted for you.

## What It Does

| Stage | What Happens |
|-------|--------------|
| 1. Analyze | Finds what the prompt is for, where it will run, what's missing and what's already strong |
| 2. Ask | Asks 2-5 short questions to fill the gaps. Skipped when the prompt is already detailed, when nobody is there to answer, or when the rewrite is one step of a larger task |
| 3. Score | Rates the original on 6 dimensions: clarity, specificity, context, structure, completeness, Claude-fit. This is the model's own estimate, not a measurement |
| 4. Transform | Rewrites the prompt with the techniques it needs, then scores it again |
| 5. Deliver | Gives you both scores, the new prompt ready to copy, a changelog, notes on what to check, and test inputs to try it on. It saves a file only after you say yes |

## Part of ClaudeSuite

This skill is part of [ClaudeSuite](https://claudesuite.xyz) — a curated collection of open-source Claude Code skills.

## License

MIT
