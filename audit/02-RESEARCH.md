# 02 — Research (primary sources)

Quotes are verbatim except model names, which are replaced by `[model]` or `[model family]` under the owner's rule; per-model guide URLs are cited through [PE-BEST]'s Model-specific guidance table.

## §0 Headline findings that change the plan
1. **First-party overlap.** `/doctor prompt-audit` and `/claude-api prompt-audit`/`build-eval` cover repo-wide instruction audits and Claude API app prompts.
   - Enhance's honest niche: any pasted prompt or single file, syntax-preserving, with tests.
   - Positioning: interoperate (§F).
2. **Two SKILL.md statistics have no primary source**, and the 250-character description limit is wrong. Current limits: 1,024 in the spec, 1,536 in the Claude Code listing.
3. **Current guidance contradicts parts of the arsenal:**
   - examples are a reliable steer (3–5);
   - XML helps when content is mixed, not always;
   - emphatic CAPS over-applies;
   - prefill is unsupported on recent model generations;
   - "think harder" is ordinary text, not a control.
4. **Claude Code executes `!`-backtick lines and substitutes `$`/`${CLAUDE_*}` tokens in a skill body.** Enhance must preserve them in users' files and never contain live ones itself.
5. **Comparable tools that measure anything do it with runs against a metric** (skill-creator evals, promptfoo assertions, DSPy optimizers). A self-score alone is not evidence.

## §F Owner decisions raised: positioning (R0)

| Option | Recommendation |
|---|---|
| **(a)** Build on the first-party features | no. They don't take arbitrary pasted prompts or preserve syntax by design. |
| **(b) Interoperate** | **recommended, and adopted in plan rev 6 (S1)**. Enhance routes repo-wide audits to `/doctor prompt-audit` and API-app work to `/claude-api`. It keeps its niche: single prompt or file, syntax-preserving, with tests. |
| **(c)** Compete | no evidence it would win on the first-party tools' own ground |
| **(d)** Retire or merge | no. No first-party tool covers pasted prompts with test inputs. |

Under "Ill take your recommendations for all" (2026-12-23), this is (b).

## Where the rest of the standard shape lives

| Section | Location |
|---|---|
| §1 Gap matrix | §4 below (claim → status → source) and `03-PLAN.md` §3.7 (fix → evidence) |
| §2 Status of every B-claim | `CLAIMS-AND-LIMITS.md` §B |
| §E Could not verify | §7 below and `CLAIMS-AND-LIMITS.md` §E |
| Verbatim quotes | `audit/evidence/A1…A4`. Spot-checked ✔︎ against the fetched copies on 2026-12-23: the 30% long-context note (A1), nesting depth (A2), and the `includeGitInstructions` setting (A2). |

**Verdict: MODERNIZE** (03-PLAN §A).

---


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
| PE-MG1 / PE-MG2 / PE-MG3 | three per-model guides, linked from [PE-BEST]'s Model-specific guidance table (URLs omitted: they contain model names) | 2026-12-23 |
| REDUCE-HALLUC | https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations.md | 2026-12-23 |
| DEVELOP-TESTS | https://platform.claude.com/docs/en/test-and-evaluate/develop-tests.md | 2026-12-23 |
| LLMS-TXT | https://platform.claude.com/llms.txt | 2026-12-23 |
| SC | https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md | 2026-12-23 |
| CS-CLI | https://registry.npmjs.org/claudesuite (latest 1.4.0, published 2026-12-23T03:57Z) + tarball `package/index.js` | 2026-12-23 |
| CS-SITE | https://claudesuite.xyz | 2026-12-23 |
| CC-BEST | https://code.claude.com/docs/en/best-practices.md | 2026-12-23 (added after review) |
| CC-SUBAGENTS | https://code.claude.com/docs/en/sub-agents.md | 2026-12-23 (round 4: L19, L313, L448-456, L663, L1100) |
| JAILBREAKS | https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks.md | 2026-12-23 (added after review) |
| CMP-CLAUDEMD | https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/claude-md-management/skills/claude-md-improver/SKILL.md | 2026-12-23 |
| CMP-SKILLDEV | https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/plugin-dev/skills/skill-development/SKILL.md | 2026-12-23 |
| CMP-SEVERITY1 | https://raw.githubusercontent.com/severity1/claude-code-prompt-improver/main/README.md | 2026-12-23 |
| CMP-ECC | https://raw.githubusercontent.com/affaan-m/everything-claude-code/main/skills/prompt-optimizer/SKILL.md | 2026-12-23 |
| CMP-SAMHVW8 | https://raw.githubusercontent.com/samhvw8/dot-claude/main/skills/prompt-enhancer/SKILL.md | 2026-12-23 |

## 2. Claude Code skill format (facts used by the plan)

- Claude Code skills follow the Agent Skills open standard and add extensions [CC-SKILLS].
- `description`: recommended; "Put the key use case first: the combined `description` and `when_to_use` text is truncated at 1,536 characters in the skill listing" [CC-SKILLS]. Spec max is 1024 characters [AGENTSKILLS-SPEC] → **use ≤1024 to satisfy both.**
- `name`: 1–64 chars, lowercase/digits/hyphens, must match parent directory [AGENTSKILLS-SPEC]. `enhance` complies; CLI installs to `~/.claude/skills/enhance/` [CS-CLI].
- `argument-hint`: Claude Code-only. claude.ai upload / Skills API / `package_skill.py` accept only `name, description, license, compatibility, metadata, allowed-tools` and fail hard on other keys [CC-SKILLS].
- Arguments: if no `$ARGUMENTS` placeholder, Claude Code appends `ARGUMENTS: <value>` to the skill content [CC-SKILLS]. Current skill relies on this implicitly; using `$ARGUMENTS` explicitly is clearer.
- Lifecycle: invoked content enters the conversation once and persists; after compaction the first 5,000 tokens of each recent skill are re-attached [CC-SKILLS] → keep the operational core early in the file.
- Keep `SKILL.md` under 500 lines [CC-SKILLS], [SKILLS-BEST].
- Descriptions in third person [SKILLS-BEST] L206; [CMP-SKILLDEV] L44 ("This skill should be used when…").
- Frontmatter hard limits [SKILLS-BEST] L150-162: `name` ≤64, lowercase/digits/hyphens, **no XML tags, no reserved words `anthropic`/`claude`**; `description` non-empty, ≤1,024, **no XML tags**. Claude Code shows `<`/`>` in `description`/`when_to_use` as `&lt;`/`&gt;` [CC-SKILLS] L1096.
- Listing budget: the skill listing's character budget "scales at 1% of the model's context window"; on overflow Claude Code drops descriptions "starting with the skills you invoke least" [CC-SKILLS] L1088 → 1,024 is a ceiling, not a target; keep the description short and front-loaded.
- Body substitutions [CC-SKILLS] L501-540: `$ARGUMENTS`, `$ARGUMENTS[N]`, `$N`, named `$name`, `${CLAUDE_SKILL_DIR}`/`${CLAUDE_PROJECT_DIR}`/`${CLAUDE_SESSION_ID}`. Escape `$`-placeholders with one backslash; "A backslash doesn't prevent substitution of a `${CLAUDE_*}` variable" (L538). An argument value containing `$1` is inserted literally (L536).
- Shell injection [CC-SKILLS] L740-770: `!` + backtick command at line start or after whitespace, and ```` ```! ```` fences, **run when the skill loads**; "If `!` follows another character … the command does not run" (L766).
- Invocation control [CC-SKILLS] L583, L611: `disable-model-invocation: true` = only the user can start it, and its description leaves the listing. Skill-creator notes Claude tends to undertrigger skills and suggests slightly "pushy" descriptions [SC].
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
- Prefill: "Starting with [model] models and [model], prefilled responses (providing a partial assistant message for Claude to continue from) on the last assistant turn are no longer supported. Requests with prefilled assistant messages to these models return a 400 error." ([PE-BEST] L424). Migrate to direct instructions, structured outputs, tools.
- Tool/skill triggering (**model-scoped**: [PE-BEST] L508 reads "[model] and [model] are also more responsive to the system prompt than previous models"; L35 says such techniques count as measured on that model): soften "CRITICAL: You MUST…"; "If in doubt, use [tool]" overtriggers. The **general** source for de-emphasis is [CC-BEST] L625: "Add IMPORTANT or ALL CAPS … Current ones follow a plainly worded line, and piling on emphasis mostly makes Claude over-apply the rule. If it's a rule that can't bend, turn it into a hook or a deny rule."
- Reasoning: when the parameter is omitted, "[model family] and later models and [model]: Thinking is on, so a response can start with `thinking` blocks" ([PE-BEST] L567); "Prefer general instructions over prescriptive steps"; worked examples shape thinking; self-check instructions help but "On [model], remove such instructions" (model-scoped) (over-verification). Models with safety classifiers may decline prompts that ask them to write reasoning in tags (e.g. `<thinking>`).
- "Techniques that name a model [were] measured on that model … test against your own evaluations."
- Per-model guides exist for each current model family [PE-BEST table]. Model-specific measured snippets in [PE-MG1], [PE-MG2], [PE-MG3] each report trade-offs (e.g. more tokens) — evidence that "add more instructions" is not free.
- Model guides, scoped points [PE-MG2] L161, L174-175; [PE-MG3] L254: "never" is treated as absolute — write the scope and reason ("ask for approval before deleting files" vs "never delete files"); strict style rules can make prose choppy; formatting rules written for older models "can do more than you intend". Generic rule drawn from these: when adding or keeping never/always rules, state scope and reason; flag strict style/format rules for testing on the target model.
- Untrusted input [JAILBREAKS] L77-95: put third-party content in `tool_result` blocks; say what it is and where it came from; state an untrusted-content policy in the system prompt; JSON-encode untrusted strings so an attacker can't close a tag. [PE-MG3] L240: "If users can type freely, wrap their text in JSON". XML tags alone are the lighter option.
- Hallucination: allow "I don't know"; direct quotes for >20k-token docs; verify with citations; best-of-N [REDUCE-HALLUC]. No percentage given.
- PE presupposes success criteria and a way to test empirically [PE-OVERVIEW], [DEVELOP-TESTS]. [DEVELOP-TESTS] L135 "Prioritize volume over quality"; L3646-3659: prefer code-based grading; LLM grading "Test to ensure reliability first, then scale"; "Have detailed, clear rubrics".

## 3b. Claude Code prompts specifically [CC-BEST]

- Give what Claude can't see: "name the file, describe the symptom, and say what 'fixed' looks like up front" (L102).
- "Give Claude a check to run" (L235): a command it can run to verify its work; Stop hook to enforce (L259, L280).
- Rules that can't have exceptions belong in hooks/deny rules, not emphasis (L75, L182, L304).
- "`think step by step` or `be thorough` are ordinary prompt text rather than keywords … effort level" is the control (L117, L629).
- "What you can stop doing" table (L617-631): ALL CAPS emphasis, "think harder", "keep going / don't be lazy", describing file layout in CLAUDE.md.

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
| Natural nudges > prescriptive steps | **Supported only vs hand-written step lists** [PE-BEST]; not as a default insert: [CC-BEST] L117/L629. Move out of Tier 1. |
| Positive framing | **Supported** for format steering. Keep, scope. |
| Add WHY | **Supported**. Keep. |
| Colleague test | **Supported**. Keep. |
| Skill body <500 lines | **Supported**. Keep. |
| Gotchas = most valuable section | **Unverified here**: attributed to "Lessons from building Claude Code: How we use skills" (claude.com/blog) by search results; the page redirects to claude.dev, which this environment's network blocks, so the wording was not read first-hand. Soften to guidance, not a quoted fact. |

## 5. Comparable tools (all read as text, none run)

- **Anthropic `skill-creator`** [SC]: interview → draft → run with-skill vs baseline test prompts → grade assertions → iterate; blind comparison option; description-trigger optimization. Strongest comparable for the skill-file mode. Lesson: real test runs beat self-scoring; explain why instead of ALL-CAPS MUSTs.
- **Anthropic metaprompt / prompt generator notebook** (linked from [PE-OVERVIEW]: claude-cookbooks `misc/metaprompt.ipynb`) — generates first drafts, not improvement of an existing prompt. Not fetched/inspected further.
- **claude-md-improver** [CMP-CLAUDEMD]: scores CLAUDE.md files (/100 with criteria table), shows a per-change diff, writes only "After … getting user approval" (L11, L114-138). Adopt: per-change diffs and approval before writing to a file.
- **skill-development** [CMP-SKILLDEV]: third-person descriptions with trigger phrases (L44, L162); imperative body style (L160); progressive disclosure.
- **severity1/claude-code-prompt-improver** [CMP-SEVERITY1]: a UserPromptSubmit hook + skill; asks 1–6 grounded questions via AskUserQuestion only when the prompt is vague; proceeds immediately on clear prompts. Different layer (improves every prompt in flight), not a rewrite-and-deliver tool. Its "31% token reduction" claim is the author's; not verified.
- **affaan-m prompt-optimizer** [CMP-ECC]: intent + scope detection, maps to its own ecosystem's commands, outputs full and quick versions with rationale. No tests or evaluation of rewrites.
- **samhvw8 prompt-enhancer** [CMP-SAMHVW8]: structure + token-compression tips; carries many unsourced percentage claims (e.g. "30-60% token savings"), the same failure mode as Enhance F1/F2.
- **First-party Claude Code tools (added round 4, S1)**, from [CC-SKILLS] fetched 2026-12-23:
  - L60: `/doctor prompt-audit` checks CLAUDE.md files, skills and other configuration "for outdated or conflicting instructions" (v2.1.283+).
  - L103: `/claude-api prompt-audit` flags "instructions written for older models in your prompts, skills, and tool descriptions and propose[s] fixes as a diff" (v2.1.221+).
  - L107-108: `build-eval`, `hillclimb` for Claude API apps.

  These cover repo-wide instruction audits and API-app prompt work.
- **Console prompt improver**: not present in the current docs index [LLMS-TXT grep for "improver" returned nothing]. Could not verify it still exists; not relied on.

Differentiator, rewritten after S1 against the first-party tools too: Enhance works on any pasted prompt or single file, not only repo configuration or API apps. It preserves functional syntax byte for byte, and it delivers test inputs plus an optional original-vs-enhanced run. Repo-wide audits route to `/doctor prompt-audit`; API-app prompt and eval work routes to `/claude-api prompt-audit` / `build-eval`. The first-party tools can't be measured baselines here without nested `claude -p` (03-PLAN §5).

## 6. Distribution facts

- claudesuite@1.4.0 `index.js` lines 14–15: `enhance: [{ name: "SKILL.md", url: ".../MavProDev/claude-enhance/master/SKILL.md" }]`. Only that file is installed.
- `https://raw.githubusercontent.com/MavProDev/claude-enhance/main/SKILL.md` → 404; `/master/SKILL.md` → 200 (2026-12-23).
- Site card text: "Your prompt, but better. Analyzed. Restructured. Sharpened. Scored before and after so you can see exactly what changed and why." [CS-SITE]. CLI README row: "Prompt optimization — scored before and after".

## 7. Could not verify

- Blog "Gotchas" wording and date (network block on claude.dev). Plan: soften SKILL.md:172 to guidance without attributing a quote.
- Whether any Anthropic source quantifies XML or confidence-calibration gains (none found in fetched pages; absence across the whole docs site not proven).
- Behaviour of the live `/enhance` in a real Claude Code TUI (no interactive Claude Code here; nested `claude -p` forbidden). Evaluation must use a different harness — see 03-PLAN.
