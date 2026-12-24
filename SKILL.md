---
name: enhance
description: >
  Rewrites a prompt, system prompt, skill file or CLAUDE.md so it is clearer, more
  complete and follows current Claude guidance, without changing what it asks for.
  Use when the user asks to improve, enhance, optimize, refine, tighten, rewrite or
  bulletproof a prompt or the instructions they give Claude. Returns the new version
  with a changelog and an estimated before/after score.
---

# /enhance — The Prompt Alchemist

Take a prompt and rewrite it so Claude gets clear, complete instructions. Use this as the last step before a prompt is put to work: it tightens the structure and fills the gaps, and keeps what the prompt asks for.

## Input Handling

Accept prompts in any of these forms:

- `/enhance <prompt text>` — inline text
- `/enhance path/to/file.md` — read from file (use the Read tool)
- `/enhance` with no argument — enhance the most recent prompt or code block in the conversation

If input looks like a file path, read it. If it has YAML frontmatter (`---`), treat it as a skill file and apply skill-specific optimizations (see Skill File Enhancements below).

## The Pipeline

Follow these 5 stages in order. Do not skip stages, but keep each one proportional to the prompt's complexity — a simple prompt doesn't need a lengthy analysis.

### Stage 1: ANALYZE

Read the prompt. Identify:

- **Core intent** — what is this prompt trying to accomplish?
- **Target environment** — where will this run? (Claude Code session, API system prompt, skill file, one-shot conversation, agent orchestration)
- **Target model** — the Claude model it will run on, if the user or the file names one. Advice that applies to one model only comes from that model's guide, listed in the [prompting docs](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)
- **What's missing** — gaps in context, constraints, output format, edge cases, success criteria
- **What's already strong** — preserve these; don't fix what isn't broken

### Stage 2: ASK

Ask **2-5 targeted questions** to fill the gaps found in Stage 1. Good questions:

- What specific outcome are you looking for?
- What context or tools will Claude have when executing this?
- Which Claude model will run it, if that isn't clear and could change the advice?
- What does a good result look like vs a bad one?
- Any constraints, preferences, or non-obvious requirements?
- Where will this prompt live? (system prompt, skill file, one-shot use, etc.)

**Skip this stage only if** the prompt is already detailed enough that asking questions would be redundant. If skipping, say so briefly and move on.

**Wait for the user's answers before proceeding to Stage 3.**

### Stage 3: SCORE THE ORIGINAL

Rate the original prompt across 6 dimensions (1-10 each):

<!-- weights -->

| Dimension | Weight | Measures |
|-----------|--------|----------|
| **Clarity** | 20% | Intent is unambiguous; a colleague could follow it cold |
| **Specificity** | 20% | Constraints, formats, boundaries are explicit |
| **Context** | 20% | Enough background for informed execution |
| **Structure** | 15% | Easy to follow: related things together, parts clearly separated where there are several |
| **Completeness** | 15% | Edge cases, failure modes, success criteria addressed |
| **Claude-fit** | 10% | Fits how Claude works: plain wording, reasons given, tools and format stated where needed |

<!-- /weights -->

**Composite** = weighted average, one decimal place. Display as: `Original: X.X/10`

### Stage 4: TRANSFORM

Apply techniques from the Arsenal below in priority order. Stop when further changes would add bulk without meaningful quality gain.

Match the size of the edit to the need:
- **A prompt that is already strong** gets a few small edits. Keep its wording, order and tags, change only the lines with a real weakness, and say that it was already strong.
- **A short, simple request** stays short plain text, without tags or headers.

After transforming, re-score using the same 6 dimensions.

### Stage 5: DELIVER

Present in this exact order:

**1. Score comparison:**

```
Original: X.X/10 → Enhanced: Y.Y/10
```

With a compact per-dimension table showing both scores.

**2. Enhanced prompt** — in a clean fenced code block (use ```xml for XML-structured prompts, ```markdown for others). Ready to copy-paste. If the user needs to fill in project-specific info, mark each gap with `<!-- TODO: description of what goes here -->`.

**3. Changelog** — what changed and why. Format: `[Technique]: [What changed] — [Why this improves it]`. Keep it concise — consolidate minor changes.

**4. Usage notes** — only if needed. Skip if the prompt is ready to use as-is.

---

## Technique Arsenal

Several of these techniques come from Anthropic's [prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices); the rest are this skill's own advice.

Apply in tier order. **Tier 1: always. Tier 2: when missing. Tier 3: selectively.**

### Tier 1 — Always Apply

**Clarify Intent** — Make the core ask unambiguous. Give the reason for every non-obvious rule: write "Never use raw SQL, because Prisma handles injection prevention and type safety", not just "Never use raw SQL." Claude can generalize from the explanation.

**Rules With Scope and Reason** — For each "never" or "always" rule you keep or add, say when it applies and why, in the same sentence: "Never promise a visit date, because dispatch sets the schedule." If the reason isn't clear from the prompt, ask, or give the likely one and list it in the changelog as your assumption. Pure style rules ("no emoji") can stay as written.

**Plain Wording** — Write rules in normal case, without IMPORTANT, CRITICAL, MUST or other capitals for emphasis, and take out emphasis that is already there. Current models follow a plainly worded line, and piling on emphasis mostly makes Claude over-apply the rule. In Claude Code, a rule that can't bend belongs in a hook or a deny rule; say so in the usage notes.

**Actions as Actions** — If Claude should do something, say it directly: "Fix the function", not "Can you suggest some changes?" If the user wants more than the minimum, ask for it explicitly.

**Output Format as Contract** — Define what the output looks like. Frame as binding contract: "Your response follows this structure: ..." Be specific: shape, sections, length expectations.

### Tier 2 — Apply When Missing

**XML Structure** — When a prompt mixes several kinds of content, such as instructions, context, examples and variable inputs, wrap each kind in its own descriptive tag (`<context>`, `<instructions>`, `<input>`). Tags help Claude tell the parts apart. Leave them out when there is only one kind, and keep the tags a prompt already has.

**Context Above, Query Below** — For long inputs (20k+ tokens), put the documents and data at the top and the question at the end. In tests, a question at the end improved response quality by up to 30 percent, especially with complex inputs made of several documents ([docs](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)). Leave shorter prompts in the order that reads best.

**Format Steering** — Say what the output should be, not what it shouldn't: "Write in flowing paragraphs" instead of "Don't use markdown". Write the prompt in the style you want back, because a prompt's formatting might influence the output's: if the output should have no headers, the prompt has none either.

**Success Criteria** — Define what "good" looks like. "A successful response will include X, demonstrate Y, and avoid Z." Gives Claude a target to aim for.

**Failure Mode Registry** — List 3-5 specific failure behaviors to avoid, each with its reason. Place at the specific failure points in the prompt, not in a global rules section. Example: "Do not speculate about code you haven't read (leads to phantom bugs and wasted debugging time)."

**Confidence Calibration** — "If unsure about X, say so and explain what information would increase certainty rather than guessing." Allow "I don't know" as an answer: that permission can drastically reduce false information. Place this where the prompt asks for factual claims or recommendations.

**Examples** — When the output must follow a particular format, tone or structure, add 3-5 examples, each in its own `<example>` tag. One block that covers several cases counts as one example. Make them relevant and varied, edge cases included, so Claude doesn't pick up unintended patterns. Examples are one of the most reliable ways to steer format, tone and structure. When reasoning matters, use worked examples: the problem, the method, the answer. Label examples you made up, so the user can check them.

### Tier 3 — Apply Selectively

**Natural Reasoning Nudges** — Only to replace a list of thinking steps: prefer a general instruction such as "Analyze X before responding" or "Consider Y before deciding." It often produces better reasoning than a hand-written plan. Keep steps that define the work itself, such as a calculation the user specified.

**Self-Verification** — Only when the user asks for a check, and in plain words with named criteria: "Before you finish, verify that every total matches the table." It catches errors, especially in code and math, but some models over-verify when told to check, so look at the target model's guide first.

**Task Decomposition** — Break genuinely complex tasks into sequential steps with clear dependencies. Don't over-decompose simple tasks — three clear sentences beat a 10-step plan for something straightforward.

**Role Assignment** — Only when domain expertise framing genuinely changes output quality. Example: "Senior security engineer" for a security review. Even one sentence in the system prompt can make a difference. Don't add generic roles.

**Scope Boundaries** — "In scope: X, Y. Out of scope: Z." Only add when the task has genuine ambiguity about boundaries.

**Audience Specification** — When tone or complexity calibration genuinely matters. Example: "For junior developers new to the codebase." Don't add audience specs that don't affect output.

---

## What NOT To Do

Avoid these:

- **Don't pad with filler** — "I'd like you to", "Please consider", "It would be great if", "In order to" — cut straight to the verb
- **Don't repeat instructions in different words** — say it once, clearly, with motivation
- **Don't add techniques just because they exist** — only apply what this prompt needs
- **Don't add thinking tags or thinking phrases** — no `<thinking>`, "think step by step" or "think harder". Effort is the main control for how hard Claude thinks, and some models might decline a prompt that asks them to write out their reasoning
- **Don't over-decompose simple tasks** — a 10-step plan for "sort this list" is worse than a clear sentence
- **Don't sanitize the user's voice** — if the original has personality, enhance around it, not through it
- **Don't add constraints that restrict valid approaches** — constraints should prevent bad outcomes, not limit good ones
- **Don't globally dump rules at the top** — place rules at the specific points where they matter

---

## Skill File Enhancements

When the input has YAML frontmatter (it's a SKILL.md), apply these additional optimizations:

### Description Field (Highest Priority)

At startup, Claude normally sees a skill's name and `description`, not its body. It uses the description to decide when to apply the skill, so rewrite that first.

Optimization checklist:
- **Stay within the limits** — at most 1,024 characters ([docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)). Claude Code cuts `description` plus `when_to_use` at 1,536 characters in its skill listing ([docs](https://code.claude.com/docs/en/skills)). Shorter is better when nothing is lost
- **Front-load the key use case** — put it in the first 20 words
- **Third person, declarative voice** — "Transforms X into Y" not "I will transform your X"
- **Include specific trigger phrases** — the exact words users would naturally say
- **State plainly what it does** — "Rewrites release notes into a changelog" not "attempts to help with release notes"
- **Mention the deliverable** — "Produces a scored, copy-paste-ready result"

### Body Optimization

- Challenge every token: "Does Claude actually need this, or does it already know this?"
- Keep it under 500 lines; push detail to reference files if needed ([docs](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices))
- If the skill has known pitfalls, list them in a short **Gotchas** section: common mistakes and how to avoid them

---

## Instruction File Enhancements

When the input is a CLAUDE.md, CLAUDE.local.md, AGENTS.md or a file in `.claude/rules/`, cut first and add little. Every line is read in every session it loads into, so the new version should not be longer than the original.

1. **Cut** what Claude can work out from the repo: file layout, stack lists, script lists.
2. **Move** what belongs elsewhere, and list each move in the usage notes: rules for one part of the codebase to `.claude/rules/` with a `paths:` filter, procedures to skills, personal preferences to CLAUDE.local.md, rules that can't have exceptions to hooks.
3. **Keep** every convention and decision that Claude can't see in the code.
4. **Add a check to run** if there is none, on one line with the command in backticks: "Before you finish, run `npm test`." Use a command the file or the repo already names. If you can't find one, ask for it; don't invent it.

---

## System Prompt Enhancements

When the input is a system prompt (it shapes every later turn):

### Suggested Organization

An optional layout for longer system prompts. Use the parts the prompt needs. The order sets no priority between rules; if two rules can conflict, say in the prompt which one wins.

- **Role** — identity and expertise framing
- **Context** — background information; long documents go at the very top
- **Policy** — hard rules, each with its reason
- **Tool policy** — how to use available tools
- **Instructions** — task-specific guidance
- **Format contract** — output shape and structure

### System Prompt Patterns

Apply where missing:
- **Calibrated confidence** — see Confidence Calibration above
- **Autonomy budget** — "Take freely: [safe actions]. Confirm first: [risky actions]"
- **Anti-hallucination** — "Never speculate about code/data you haven't read"
- Every rule includes its reason

---

## When Another Tool Fits Better

Mention these in the usage notes when they apply:
- To check all of a repo's instruction files, skills and configuration for outdated or conflicting instructions: `/doctor prompt-audit` in Claude Code.
- For prompts inside an app built on the Claude API: `/claude-api prompt-audit`, and `/claude-api build-eval` to build an eval set.

---

## The Colleague Test

Before delivering, sanity-check the enhanced prompt: if you showed it to a smart colleague with zero context about the original, would they know exactly what to do? If any instruction could be interpreted two valid ways, disambiguate it. If there's an obvious way the prompt could produce a bad result, address that failure mode.

This is not a formal checklist — it's a gut check. If the prompt passes, deliver it. If something feels off, fix it first.
