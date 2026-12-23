# 02 — Research (primary sources)

All fetched 2026-12-23 (UTC) from this session. Downloads kept outside the repo; none executed. The npm tarball was unpacked and read as text only.

## 1. Sources

| Tag | URL | Fetched |
|---|---|---|
| CC-SKILLS | https://code.claude.com/docs/en/skills.md | 2026-12-23 |
| CC-PLUGINS | https://code.claude.com/docs/en/plugins.md | 2026-12-23 |
| AGENTSKILLS-SPEC | https://agentskills.io/specification.md | 2026-12-23 |
| SKILLS-OVERVIEW | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview.md | 2026-12-23 |
| SKILLS-BEST | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md | 2026-12-23 |
| PE-OVERVIEW | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview.md | 2026-12-23 |
| PE-BEST | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices.md | 2026-12-23 |
| PE-OPUS-5-6 / PE-FABLE-5-2 / PE-SONNET-5-6 | https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-{opus-5-6,fable-5-2,sonnet-5-6}.md | 2026-12-23 |
| REDUCE-HALLUC | https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations.md | 2026-12-23 |
| DEVELOP-TESTS | https://platform.claude.com/docs/en/test-and-evaluate/develop-tests.md | 2026-12-23 |
| LLMS-TXT | https://platform.claude.com/llms.txt | 2026-12-23 |
| SC | https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md | 2026-12-23 |
| CS-CLI | https://registry.npmjs.org/claudesuite (latest 1.4.0, published 2026-12-23T03:57Z) + tarball `package/index.js` | 2026-12-23 |
| CS-SITE | https://claudesuite.xyz | 2026-12-23 |

## 2. Claude Code skill format (facts used by the plan)

- Claude Code skills follow the Agent Skills open standard and add extensions [CC-SKILLS].
- `description`: recommended; "Put the key use case first: the combined `description` and `when_to_use` text is truncated at 1,536 characters in the skill listing" [CC-SKILLS]. Spec max is 1024 characters [AGENTSKILLS-SPEC] → **use ≤1024 to satisfy both.**
- `name`: 1–64 chars, lowercase/digits/hyphens, must match parent directory [AGENTSKILLS-SPEC]. `enhance` complies; CLI installs to `~/.claude/skills/enhance/` [CS-CLI].
- `argument-hint`: Claude Code-only. claude.ai upload / Skills API / `package_skill.py` accept only `name, description, license, compatibility, metadata, allowed-tools` and fail hard on other keys [CC-SKILLS].
- Arguments: if no `$ARGUMENTS` placeholder, Claude Code appends `ARGUMENTS: <value>` to the skill content [CC-SKILLS]. Current skill relies on this implicitly; using `$ARGUMENTS` explicitly is clearer.
- Lifecycle: invoked content enters the conversation once and persists; after compaction the first 5,000 tokens of each recent skill are re-attached [CC-SKILLS] → keep the operational core early in the file.
- Keep `SKILL.md` under 500 lines [CC-SKILLS], [SKILLS-BEST].
- Descriptions in third person [SKILLS-BEST]. Skill-creator notes Claude tends to undertrigger skills and suggests slightly "pushy" descriptions [SC].
- "Build evaluations first … There is not currently a built-in way to run these evaluations" [SKILLS-BEST].

## 3. Prompting guidance for current Claude models (domain)

From [PE-BEST] unless noted:
- Be clear and direct; colleague test ("Show your prompt to a colleague with minimal context").
- Explain why (context/motivation); "Claude can generalize from the explanation."
- Examples: "one of the most reliable ways to steer Claude's output format, tone, and structure"; relevant, diverse, wrapped in `<example>` tags; "Include 3–5 examples for best results."
- XML tags help "especially when your prompt mixes instructions, context, examples, and variable inputs"; consistent, descriptive tag names; nest where natural.
- Role in system prompt: "Even a single sentence makes a difference."
- Long context (20k+ tokens): long data at top, query at end — "up to 30 percent in tests, especially with complex, multidocument inputs"; ground in quotes.
- Formatting: tell Claude what to do instead of what not to do; XML format indicators; match prompt style to desired output; detailed prompts for specific formatting — with model caveats (strict anti-Markdown rules can over-suppress on some models).
- Prefill on the last assistant turn is unsupported from Claude 4.6 models onward (400 error); migrate to direct instructions, structured outputs, tools.
- Tool/skill triggering: soften aggressive language ("CRITICAL: You MUST…" → "Use this tool when…"); "If in doubt, use [tool]" causes overtriggering.
- Reasoning: thinking is on by default for Claude 5 models when omitted; "Prefer general instructions over prescriptive steps"; worked examples shape thinking; self-check instructions help but "On Claude Opus 5, remove such instructions" (over-verification). Models with safety classifiers may decline prompts that ask them to write reasoning in tags (e.g. `<thinking>`).
- "Techniques that name a model [were] measured on that model … test against your own evaluations."
- Per-model guides exist for Fable 5/5.1/5.2, Opus 4.8/5/5.5/5.6, Sonnet 5/5.5/5.6, Haiku 5.5 [PE-BEST table]. Model-specific measured snippets in [PE-OPUS-5-6], [PE-FABLE-5-2], [PE-SONNET-5-6] each report trade-offs (e.g. more tokens) — evidence that "add more instructions" is not free.
- Hallucination: allow "I don't know"; direct quotes for >20k-token docs; verify with citations; best-of-N [REDUCE-HALLUC]. No percentage given.
- PE presupposes success criteria and a way to test empirically [PE-OVERVIEW], [DEVELOP-TESTS].

## 4. Claims in the current skill checked against sources

| Skill claim | Status |
|---|---|
| XML −37% factual errors | **Not found** in any fetched Anthropic source. Remove. |
| Confidence calibration −40–60% hallucination | **Not found**; [REDUCE-HALLUC] says "drastically", no number. Remove number. |
| Context above / query below "up to 30%" | **True but scoped** to long (20k+) multi-document inputs. Rescope. |
| Description <250 chars or truncated | **False** today (1,536 cap; 1024 spec max). Fix. |
| Examples: 2–3, Tier 3, often omit | **Contradicted** (3–5, highly reliable). Fix. |
| Role assignment often underperforms task description | **Unsupported/contradicted**. Fix. |
| Layered priority hierarchy | **No source**. Remove or reframe as optional organization. |
| Natural nudges > prescriptive steps | **Supported**. Keep, cite. |
| Positive framing | **Supported** for format steering. Keep, scope. |
| Add WHY | **Supported**. Keep. |
| Colleague test | **Supported**. Keep. |
| Skill body <500 lines | **Supported**. Keep. |
| Gotchas = most valuable section | **Unverified here**: attributed to "Lessons from building Claude Code: How we use skills" (claude.com/blog) by search results; the page redirects to claude.dev, which this environment's network blocks, so the wording was not read first-hand. Soften to guidance, not a quoted fact. |

## 5. Comparable tools

- **Anthropic `skill-creator`** [SC]: interview → draft → run with-skill vs baseline test prompts → grade assertions → iterate; blind comparison option; description-trigger optimization. Strongest comparable for the skill-file mode. Lesson: real test runs beat self-scoring; explain why instead of ALL-CAPS MUSTs.
- **Anthropic metaprompt / prompt generator notebook** (linked from [PE-OVERVIEW]: claude-cookbooks `misc/metaprompt.ipynb`) — generates first drafts, not improvement of an existing prompt. Not fetched/inspected further.
- **Console prompt improver**: not present in the current docs index [LLMS-TXT grep for "improver" returned nothing]. Could not verify it still exists; not relied on.

Differentiator Enhance can honestly own: fast, in-session, conversational improvement of an existing prompt with an explicit changelog — plus (new) generated test inputs the user can run to check the improvement, instead of an unverifiable self-score.

## 6. Distribution facts

- claudesuite@1.4.0 `index.js` lines 14–15: `enhance: [{ name: "SKILL.md", url: ".../MavProDev/claude-enhance/master/SKILL.md" }]`. Only that file is installed.
- `https://raw.githubusercontent.com/MavProDev/claude-enhance/main/SKILL.md` → 404; `/master/SKILL.md` → 200 (2026-12-23).
- Site card text: "Your prompt, but better. Analyzed. Restructured. Sharpened. Scored before and after so you can see exactly what changed and why." [CS-SITE]. CLI README row: "Prompt optimization — scored before and after".

## 7. Could not verify

- Blog "Gotchas" wording and date (network block on claude.dev).
- Whether any Anthropic source quantifies XML or confidence-calibration gains (none found in fetched pages; absence across the whole docs site not proven).
- Behaviour of the live `/enhance` in a real Claude Code TUI (no interactive Claude Code here; nested `claude -p` forbidden). Evaluation must use a different harness — see 03-PLAN.
