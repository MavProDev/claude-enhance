# Enhance

Your prompt, but better. Analyzed. Restructured. Sharpened. Scored before and after so you can see exactly what changed and why.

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

The third form (no argument) enhances the most recent prompt or code block in your conversation.

## What It Does

| Stage | What Happens |
|-------|--------------|
| 1. Analyze | Scores your prompt across 6 dimensions: clarity, specificity, context, structure, completeness, Claude-fit |
| 2. Identify | Finds missing context, ambiguous instructions, structural weaknesses |
| 3. Restructure | Rewrites for maximum clarity. Reorders sections. Tightens language |
| 4. Enhance | Applies Claude-specific optimizations — prompt caching hints, tool-use patterns, output formatting |
| 5. Score | Before-and-after comparison across all 6 dimensions |

## Part of ClaudeSuite

This skill is part of [ClaudeSuite](https://claudesuite.xyz) — a curated collection of open-source Claude Code skills.

## License

MIT
