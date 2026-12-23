# 01 — Audit of Enhance (`master` @ a32d304)

Audit date: 2026-12-23. Every file in the repository was read in full: `SKILL.md` (206 lines), `README.md` (48 lines), `LICENSE` (MIT). There is no other file — no tests, evals, examples, changelog or version metadata.

Sources referenced below are listed with URLs and fetch dates in `02-RESEARCH.md` (tags like [CC-SKILLS], [PE-BEST]).

## 1. What the skill claims vs. what it does

| Claim | Where | Reality |
|---|---|---|
| "Transform any prompt into a maximally effective, Claude-optimized version" | SKILL.md:4, :13 | The skill is pure instructions; "maximally effective" is unmeasured. No evaluation exists in the repo. |
| "Scored before/after" | SKILL.md:6, README.md:3, claudesuite.xyz card | The score is the same model grading its own rewrite on a rubric it invented (SKILL.md:54-65). It is an opinion, not a measurement; nothing tells the user that. Self-grading after self-rewriting is structurally biased toward "after > before". |
| "5-stage optimization pipeline": Analyze (scores) → Identify → Restructure → Enhance (prompt caching hints, tool-use patterns) → Score | README.md:34-40 | SKILL.md's pipeline is Analyze → **Ask** → Score → Transform → Deliver (SKILL.md:29-89). README omits the question stage (the most visible behavior) and promises "prompt caching hints" that appear nowhere in SKILL.md. |
| Manual install via `raw.githubusercontent.com/.../main/SKILL.md` | README.md:16 | **Broken.** Branch is `master`; `main` URL returns HTTP 404 (checked 2026-12-23). |
| `npx claudesuite install enhance` | README.md:10 | Works: claudesuite@1.4.0 `index.js:14-15` downloads `master/SKILL.md` only (tarball read, not run). |
| Techniques are "empirically validated" / "research-backed" | SKILL.md:99, :139 | Several attached statistics have no traceable source (see §2). |

## 2. Defects — factual (false, unsourced or outdated)

| # | Sev | Location | Defect | Evidence |
|---|---|---|---|---|
| F1 | High | SKILL.md:101 | "XML … reduces factual errors by 37% vs unstructured prompts" — no source; not in Anthropic's prompting docs. | [PE-BEST] XML section gives no figure; grep of all fetched Anthropic pages for percentages finds none. |
| F2 | High | SKILL.md:119 | "Reduces hallucination by 40-60%" — no source. | [REDUCE-HALLUC] says only "can drastically reduce false information", no number. |
| F3 | Med | SKILL.md:107 | "Up to 30% improvement" stated as general rule. The real figure applies to queries placed after long documents (20k+ tokens), "especially with complex, multidocument inputs". | [PE-BEST] Long context prompting. |
| F4 | High | SKILL.md:161 | "Stay under 250 characters — longer descriptions get truncated." False today. | [CC-SKILLS]: combined `description` + `when_to_use` truncated at **1,536** chars; [AGENTSKILLS-SPEC]: description max **1024** chars. |
| F5 | Med | SKILL.md:127, :147 | Examples are Tier 3, "2-3", "when in doubt, omit", "can degrade performance" for reasoning tasks. Contradicts current docs. | [PE-BEST]: examples are "one of the most reliable ways to steer … format, tone, and structure"; "Include 3–5 examples"; "Show worked examples" to shape reasoning. |
| F6 | Med | SKILL.md:129 | "explicit task descriptions often outperform role assignments" — unsourced; docs say the opposite direction. | [PE-BEST]: "Even a single sentence makes a difference." |
| F7 | Med | SKILL.md:180-190 | "Layered Instruction Architecture … higher overrides lower" with Context at priority 6 and placed low. Invented hierarchy; conflicts with "long-form data at the top". | No source; [PE-BEST] Long context prompting. |
| F8 | Low | SKILL.md:105 | "Compliance improves vs request framing" (contract framing) — unsourced. | Not in [PE-BEST]. |
| F9 | Low | SKILL.md:148 | "positioned rules outperform global ones" presented as research — unsourced. | Not in [PE-BEST]. |
| F10 | Low | SKILL.md:117 | "gives Claude explicit permission to override its default agreeableness" — unsourced mechanism claim. | — |
| F11 | Low | SKILL.md:195 | "When confidence is below 80%, say so" — numeric self-confidence thresholds are not Anthropic guidance; docs phrase it as permission to say "I don't know". | [REDUCE-HALLUC]. |
| F12 | Low | SKILL.md:158 | "description is the ONLY thing Claude reads at startup" — name **and** description are preloaded. | [SKILLS-BEST] "only the metadata (name and description)". |
| F13 | Info | SKILL.md:172 | "Gotchas is the most valuable section" — attributed in secondary sources to Anthropic's blog; primary page could not be fetched from this environment. Keep only if verified, or soften. | See 02-RESEARCH §6. |

## 3. Defects — gaps against current Claude guidance

| # | Sev | Gap | Why it matters | Evidence |
|---|---|---|---|---|
| G1 | High | No awareness of **aggressive language** (CRITICAL / MUST / ALWAYS caps). Current models overtrigger on it; an enhancer should soften it, not add it. The skill's own text uses "Do NOT", "ONLY", "exact order". | Enhancer may make prompts worse on current models. | [PE-BEST] Tool usage: "soften any aggressive language"; [SC] "heavy-handed musty MUSTs … yellow flag". |
| G2 | High | No **target-model** question. Docs now publish per-model guides and say techniques naming a model were measured on that model. | e.g. self-check instructions help generally but cause over-verification on Opus 5. | [PE-BEST] Model-specific guidance; "Ask Claude to self-check … On Claude Opus 5, remove such instructions." |
| G3 | High | Tier 2 adds `<self_check>` and Tier 1 nudges reasoning universally; no warning that asking a model to write reasoning in tags can be declined by models with safety classifiers, nor that thinking is on by default on Claude 5. | Enhanced prompts can trigger refusals or waste tokens. | [PE-BEST] Prompt for better reasoning. |
| G4 | Med | No warning against **prefill** (removed from 4.6+ models — 400 error). An enhancer for API system prompts should never add one, and should migrate existing ones. | Broken API calls. | [PE-BEST] Migrating away from prefilled responses. |
| G5 | Med | No **untrusted-input** handling: the prompt being enhanced is data; if it contains "ignore previous instructions" the skill gives no guidance. Also no advice to fence variable/user input in tags in the enhanced prompt. | Prompt-injection robustness, both for the skill and its outputs. | [PE-BEST] XML: separate "variable inputs"; general security practice. |
| G6 | Med | "Positive framing" is Tier 1 "always", but the system-prompt section then adds "Never speculate…" (SKILL.md:197) and "What NOT To Do" is all negatives. Internally inconsistent; docs frame positive framing mainly for formatting. | Contradictory guidance. | [PE-BEST] Control the format of responses. |
| G7 | Med | XML structure is "Tier 1: always" — contradicts SKILL.md:143 "Don't add techniques just because they exist"; docs say XML helps "especially when your prompt mixes instructions, context, examples, and variable inputs". | Bloats short prompts. | [PE-BEST]. |
| G8 | Med | No **"match prompt style to output"** advice (Markdown-heavy prompts produce Markdown-heavy output). | Common, documented lever. | [PE-BEST] Control the format. |
| G9 | Med | Self-scoring presented as fact; no option to produce **test cases / success criteria** the user can actually run. Anthropic's own PE overview starts from success criteria + empirical tests. | Honesty of the core claim. | [PE-OVERVIEW]; [SKILLS-BEST] "Build evaluations first". |
| G10 | Low | Skill-file mode doesn't mention `when_to_use`, `disable-model-invocation`, the 1,536 cap, or that Claude Code-only frontmatter (e.g. `argument-hint`) makes claude.ai upload / `package_skill.py` fail. | Enhancing a SKILL.md for the wrong surface breaks it. | [CC-SKILLS] frontmatter reference. |
| G11 | Low | Delivery format: a prompt containing ``` fences breaks the outer ```xml fence; no instruction to use a longer fence. `<!-- TODO -->` differs from Anthropic's `{{VARIABLE}}` placeholder convention. | Copy-paste-ready claim fails on prompts with code. | [PE-BEST] examples use `{{VAR}}`. |
| G12 | Low | Claude Code body persists for the session and isn't re-read; Stage 2 says "wait for answers" — fine — but no mention of using structured question UI where available. | Minor UX. | [CC-SKILLS] Skill content lifecycle. |

## 4. Quality / compatibility notes

- Q1. Frontmatter: `name: enhance` valid per [AGENTSKILLS-SPEC]; description 238 chars (folded YAML, measured) (fine under both caps). `argument-hint` is a Claude Code extension: fine for ClaudeSuite (installs to `~/.claude/skills`), but a claude.ai upload of this file fails with "Unexpected key(s)…argument-hint" per [CC-SKILLS]. README doesn't say the skill is Claude Code-only.
- Q2. Length 206 lines — well under the 500-line guidance; room to add without splitting files.
- Q3. Single-file constraint: claudesuite@1.4.0 fetches only `SKILL.md` for `enhance`. Adding `references/` would require a CLI change → keep single file.
- Q4. No tests or evals of any kind; nothing in the repo demonstrates the "scored" claim.
- Q5. README "What It Does" table must be rewritten to match SKILL.md.
- Q6. LICENSE: MIT, "2026 ReelDad" — fine, pseudonymous.

## 5. What is already strong (preserve)

- Proportionality language (SKILL.md:27, :69, :123, :143-147) and "Don't sanitize the user's voice" (:145).
- "Add WHY to every rule" (:103) — matches [PE-BEST] "Add context to improve performance".
- Natural reasoning nudges over prescriptive steps (:109) — matches [PE-BEST] "Prefer general instructions over prescriptive steps".
- Colleague test (:204) — matches [PE-BEST] "Key test".
- Third-person, trigger-phrase-rich descriptions (:163-164) — matches [SKILLS-BEST].
- Clear deliverable order (score → prompt → changelog → notes).
