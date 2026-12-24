---
name: enhance
description: >
  Transform any prompt into a maximally effective, Claude-optimized version.
  Use when user wants to improve, enhance, optimize, refine, or bulletproof
  a prompt, system prompt, or skill file. Scored before/after with
  copy-paste-ready result.
argument-hint: "[prompt text or file path]"
---

# /enhance — The Prompt Alchemist

Take any prompt and transform it into a maximally effective, Claude-optimized version. This skill is the final step before a prompt gets deployed — it bulletproofs structure, fills gaps, and ensures Claude gets the clearest possible instructions.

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
- **What's missing** — gaps in context, constraints, output format, edge cases, success criteria
- **What's already strong** — preserve these; don't fix what isn't broken

### Stage 2: ASK

Ask **2-5 targeted questions** to fill the gaps found in Stage 1. Good questions:

- What specific outcome are you looking for?
- What context or tools will Claude have when executing this?
- What does a good result look like vs a bad one?
- Any constraints, preferences, or non-obvious requirements?
- Where will this prompt live? (system prompt, skill file, one-shot use, etc.)

**Skip this stage ONLY if** the prompt is already detailed enough that asking questions would be redundant. If skipping, say so briefly and move on.

**Wait for the user's answers before proceeding to Stage 3.**

### Stage 3: SCORE THE ORIGINAL

Rate the original prompt across 6 dimensions (1-10 each):

| Dimension | Weight | Measures |
|-----------|--------|----------|
| **Clarity** | 20% | Intent is unambiguous; a colleague could follow it cold |
| **Specificity** | 20% | Constraints, formats, boundaries are explicit |
| **Context** | 20% | Enough background for informed execution |
| **Structure** | 15% | Uses XML tags, sections, semantic grouping |
| **Completeness** | 15% | Edge cases, failure modes, success criteria addressed |
| **Claude-fit** | 10% | Leverages Claude-specific strengths (XML, reasoning, tools) |

**Composite** = weighted average, one decimal place. Display as: `Original: X.X/10`

### Stage 4: TRANSFORM

Apply techniques from the Arsenal below in priority order. Stop when further changes would add bulk without meaningful quality gain.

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

Apply in tier order. **Tier 1: always. Tier 2: when missing. Tier 3: selectively.**

### Tier 1 — Always Apply

These are empirically validated, highest-impact techniques.

**XML Structure** — Wrap semantically distinct content in descriptive tags (`<context>`, `<task>`, `<constraints>`, `<output_format>`, `<examples>`, `<self_check>`). Single highest-impact formatting technique for Claude — reduces factual errors by 37% vs unstructured prompts.

**Clarify Intent** — Make the core ask unambiguous. Add WHY for every non-obvious rule. "Never use raw SQL (Prisma handles injection prevention and type safety)" outperforms "Never use raw SQL." Claude generalizes from intent, so motivation behind rules matters more than the rules themselves.

**Output Format as Contract** — Define what the output looks like. Frame as binding contract: "Your response follows this structure: ..." Compliance improves vs request framing ("Please format as..."). Be specific: shape, sections, length expectations.

**Context Above, Query Below** — Move all background, reference material, and setup ABOVE the task/question. Up to 30% improvement in response quality. Structure: context first, then constraints, then the actual task, then output format.

**Natural Reasoning Nudges** — Add "Analyze X before responding" or "Consider Y before deciding." For Claude, this outperforms mechanical "Step 1: Think about..." decomposition. Nudge thinking, don't micromanage it.

**Positive Framing** — Rewrite negative instructions into positive equivalents. "Include error context in all responses" beats "Don't give responses without error context." Positive framing tells Claude what to DO, not just what to avoid.

### Tier 2 — Apply When Missing

**Success Criteria** — Define what "good" looks like. "A successful response will include X, demonstrate Y, and avoid Z." Gives Claude a target to aim for.

**Failure Mode Registry** — List 3-5 specific failure behaviors to avoid, WITH why. Place at the specific failure points in the prompt, not in a global rules section. Example: "Do not speculate about code you haven't read (leads to phantom bugs and wasted debugging time)." This gives Claude explicit permission to override its default agreeableness.

**Confidence Calibration** — "If unsure about X, say so and explain what information would increase certainty rather than guessing." Reduces hallucination by 40-60%. Place this where the prompt asks for factual claims or recommendations.

**Self-Verification** — Add a `<self_check>` section near the end: "Before finalizing, verify: [specific criteria relevant to this task]." Acts as a quality gate.

**Task Decomposition** — Break genuinely complex tasks into sequential steps with clear dependencies. Do NOT over-decompose simple tasks — three clear sentences beat a 10-step plan for something straightforward.

### Tier 3 — Apply Selectively

**Examples** — Only for format-sensitive tasks where Claude might misinterpret the desired output shape. Use 2-3 diverse examples that show edge cases, not just the happy path. For tasks Claude already handles well, examples can actually degrade performance — when in doubt, omit.

**Role Assignment** — Only when domain expertise framing genuinely changes output quality. "Senior security engineer" for a code review changes what gets flagged. Don't add generic roles — explicit task descriptions often outperform role assignments.

**Scope Boundaries** — "In scope: X, Y. Out of scope: Z." Prevents scope creep on open-ended tasks. Only add when the task has genuine ambiguity about boundaries.

**Audience Specification** — When tone or complexity calibration genuinely matters. "For junior developers new to the codebase" changes how Claude explains things. Don't add audience specs that don't affect output.

---

## What NOT To Do

These are research-backed anti-patterns. Applying them makes prompts worse.

- **Don't pad with filler** — "I'd like you to", "Please consider", "It would be great if", "In order to" — cut straight to the verb
- **Don't repeat instructions in different words** — say it once, clearly, with motivation
- **Don't add techniques just because they exist** — only apply what THIS prompt needs
- **Don't over-decompose simple tasks** — a 10-step plan for "sort this list" is worse than a clear sentence
- **Don't sanitize the user's voice** — if the original has personality, enhance around it, not through it
- **Don't add constraints that restrict valid approaches** — constraints should prevent bad outcomes, not limit good ones
- **Don't add examples to advanced reasoning tasks Claude handles natively** — can actually degrade performance
- **Don't globally dump rules at the top** — place rules at the specific points where they matter; positioned rules outperform global ones

---

## Skill File Enhancements

When the input has YAML frontmatter (it's a SKILL.md), apply these additional optimizations:

### Description Field (Highest Priority)

The `description` is the ONLY thing Claude reads at startup to decide whether to activate a skill. This single field determines whether the skill gets used or ignored.

Optimization checklist:
- **Stay under 250 characters** — longer descriptions get truncated
- **Front-load the key use case** — first 20 words matter most
- **Third person, declarative voice** — "Transforms X into Y" not "I will transform your X"
- **Include specific trigger phrases** — the exact words users would naturally say
- **Sound confidently useful** — "Applies proven techniques" not "attempts to apply some techniques"
- **Mention the deliverable** — "Produces a scored, copy-paste-ready result"

### Body Optimization

- Challenge every token: "Does Claude actually need this, or does it already know this?"
- Keep under 500 lines; push detail to reference files if needed
- The most valuable section in any skill is the **Gotchas** — common mistakes and how to avoid them

---

## System Prompt Enhancements

When the input is a system prompt (shapes every subsequent interaction — highest leverage prompt type):

### Layered Instruction Architecture

Restructure to this priority hierarchy (higher overrides lower on conflict):

1. **Role** — identity and expertise framing
2. **Policy** — hard rules that override everything below
3. **Tool Policy** — how to use available tools
4. **Format Contract** — output shape and structure
5. **Instructions** — task-specific guidance
6. **Context** — background information
7. **Request** — the actual user query (lowest priority)

### System Prompt Patterns

Apply where missing:
- **Calibrated confidence** — "When confidence is below 80%, say so and explain what would increase certainty"
- **Autonomy budget** — "Take freely: [safe actions]. Confirm first: [risky actions]"
- **Anti-hallucination** — "Never speculate about code/data you haven't read"
- Every rule must include WHY

---

## The Colleague Test

Before delivering, sanity-check the enhanced prompt: if you showed it to a smart colleague with zero context about the original, would they know exactly what to do? If any instruction could be interpreted two valid ways, disambiguate it. If there's an obvious way the prompt could produce a bad result, address that failure mode.

This is not a formal checklist — it's a gut check. If the prompt passes, deliver it. If something feels off, fix it first.
