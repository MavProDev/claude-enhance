# A3 — First-party overlap (R0) and comparable tools

Fetched 2026-12-23. Quotes are verbatim except model names, replaced by [model].

Reachability:

- **Worked:** code.claude.com, platform.claude.com (including llms.txt), raw.githubusercontent.com.
- **Failed:** www.promptfoo.dev and dspy.ai. Both returned proxy CONNECT 403 ("this session's network settings don't allow this host"). Instead, the same docs were read from each project's own GitHub repo: `promptfoo/promptfoo` at `site/docs/`, which is the source of promptfoo.dev, and `stanfordnlp/dspy` at `docs/docs/`, which is the source of dspy.ai. Both are first-party, but they are not the rendered site.

Sources and local copies (in /home/user/dl/ev/, fetched 2026-12-23):

- [CC-SKILLS] https://code.claude.com/docs/en/skills.md → `cc-skills.md`
- [CC-MEM] https://code.claude.com/docs/en/memory.md → `cc-memory.md`
- [SC] https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md → `skill-creator.md`
- [CMI] https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/claude-md-management/skills/claude-md-improver/SKILL.md → `cmi.md`
- [META] https://raw.githubusercontent.com/anthropics/claude-cookbooks/main/misc/metaprompt.ipynb → `metaprompt.ipynb.txt`. Read as raw JSON text and not executed. Line numbers are lines of the raw JSON.
- [LLMS] https://platform.claude.com/llms.txt → `llms.txt`
- [PF-INTRO] https://raw.githubusercontent.com/promptfoo/promptfoo/main/site/docs/intro.md → `pf-intro.md`
- [PF-ASSERT] https://raw.githubusercontent.com/promptfoo/promptfoo/main/site/docs/configuration/expected-outputs/index.md → `pf-assert.md`
- [DSPY-OPT] https://raw.githubusercontent.com/stanfordnlp/dspy/main/docs/docs/learn/optimization/optimizers.md → `dspy-opt.md`
- [DSPY-OV] https://raw.githubusercontent.com/stanfordnlp/dspy/main/docs/docs/learn/optimization/overview.md → `dspy-ov.md`

## R0 — First-party Claude Code features that overlap Enhance

1. **`/doctor prompt-audit` exists.** [CC-SKILLS] L60: "To audit your instructions rather than your setup, run `/doctor prompt-audit` at the Claude Code prompt. Claude checks your `CLAUDE.md` files, skills, and other configuration for outdated or conflicting instructions instead of running the checkup."
2. **What the prompt audit checks, and how changes are approved.** [CC-MEM] L104: "Claude looks for problems such as instructions written for older models, references to files or commands that don't exist, and files that contradict each other. You get a report of findings with proposed edits, and nothing in your files changes until you ask Claude to apply them."
3. **What the audit covers by default.** [CC-MEM] L106: "By default, the audit covers your CLAUDE.md, CLAUDE.local.md, and AGENTS.md files, plus the rules, skills, commands, subagents, and output styles under `.claude/` and `~/.claude/`."
4. **The audit runs through `/claude-api`.** [CC-MEM] L108: "The audit runs through the bundled `/claude-api` skill."
5. **`/claude-api prompt-audit` subcommand.** [CC-SKILLS] L103: "`prompt-audit` | Flag instructions written for older models in your prompts, skills, and tool descriptions and propose fixes as a diff | v2.1.221 or later"
6. **`/claude-api build-eval` and `hillclimb` subcommands.** [CC-SKILLS] L107: "`build-eval` | Build an eval set for your Claude-powered app | v2.1.259 or later". L108: "`hillclimb` | Iteratively improve your app against an existing eval | v2.1.259 or later".
   - **What these measure that Enhance doesn't:** `build-eval` and `hillclimb` measure a prompt against an eval set. `prompt-audit` checks prompts against currency, meaning instructions written for older models, missing references and contradictions. Enhance does neither.

## Anthropic skill-creator

7. **It has an eval mode.** [SC] L3 (description): "measure skill performance. Use when users want to … run evals to test a skill, benchmark skill performance with variance analysis, or optimize a skill's description".
8. **Each run is compared with a baseline.** [SC] L171: "For each test case, spawn two subagents in the same turn — one with the skill, one without."
9. **The benchmark reports pass rate, time and tokens.** [SC] L231: "This produces `benchmark.json` and `benchmark.md` with pass_rate, time, and tokens for each configuration, with mean ± stddev and the delta."
10. **Description optimization uses a held-out test split.** [SC] L394: "It splits the eval set into 60% train and 40% held-out test, evaluates the current description (running each query 3 times to get a reliable trigger rate) … returns JSON with `best_description` — selected by test score rather than train score to avoid overfitting."
11. **Blind comparison.** [SC] L327: "give two outputs to an independent agent without telling it which is which, and let it judge quality."
12. **Explain why instead of using MUSTs.** [SC] L139: "Try to explain to the model why things are important in lieu of heavy-handed musty MUSTs."
13. **Finding: "pushy" descriptions.** [SC] L67: "currently Claude has a tendency to "undertrigger" skills -- to not use them when they'd be useful. To combat this, please make the skill descriptions a little bit "pushy"." This conflicts with A1 fact 18 ([PE-BEST] L547), which warns that over-prompting on newer models causes overtriggering.
   - **What skill-creator measures that Enhance doesn't:** with-skill vs baseline pass rate, trigger rate on should-trigger and should-not-trigger queries, and variance across runs.

## claude-md-improver (claude-plugins-official)

14. **It writes only after approval.** [CMI] L11: "**This skill can write to CLAUDE.md files.** After presenting a quality report and getting user approval, it updates CLAUDE.md files with targeted improvements."
15. **It scores files.** [CMI] L68: "Average score: X/100". L74: "**Score: XX/100 (Grade: X)**". [CMI] L37 says files are evaluated against rubrics in `references/quality-criteria.md`, which was not fetched.
16. **It reports first, then shows diffs and asks.** [CMI] L59: "**ALWAYS output the quality report BEFORE making any updates.**" L97: "After outputting the quality report, ask user for confirmation before updating." L114: "**Show diffs** - For each change, show:".
   - **What it measures that Enhance doesn't:** a per-file rubric score (0–100 plus a grade) before any edits.

## The metaprompt (claude-cookbooks)

17. **It addresses the "blank page problem".** [META] L10: "This is a prompt engineering tool designed to solve the \"blank page problem\" and give you a starting point for iteration."
18. **It is a multi-shot prompt.** [META] L90: "The Metaprompt is a long multi-shot prompt filled with half a dozen examples of good prompts for solving various tasks."
19. **It test-drives the generated prompt.** [META] L805: "The filled-in prompt is then sent to the faster `TEST_MODEL_NAME` model set at the top of the notebook, and you'll see Claude's output on your prompt." (L61 and L63 of the notebook hard-code model IDs. They are not reproduced here.)
   - **What it measures that Enhance doesn't:** nothing quantitative. It runs the prompt once on sample variable values for a human to inspect.

## Prompt improver on platform.claude.com

20. **Not found.** A case-insensitive search of [LLMS] (1,430 lines) for "improve" returns 0 matches, and "improver" also returns 0. The former page URL `https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompt-improver.md` returned HTTP 200 only after redirecting to `claude-prompting-best-practices.md`. No standalone prompt-improver page exists.

## promptfoo (official docs source)

21. **It produces a matrix of outputs.** [PF-INTRO] L26: "promptfoo produces matrix views that let you quickly evaluate outputs across many prompts."
22. **Its purpose is repeatable comparison.** [PF-INTRO] L52: "Use repeatable tests to compare prompts and models, then add cases as you find failures."
23. **It uses assertions.** [PF-ASSERT] L20: "Assertions are used to compare the LLM output against expected values or conditions." Model-graded types are listed at L58: "Some assertions (similarity, llm-rubric, model-graded-\*) require an LLM provider".
   - **What it measures that Enhance doesn't:** pass/fail and scores on assertions, across a prompts × test-cases matrix.

## DSPy (official docs source)

24. **Optimizers maximize a metric.** [DSPY-OPT] L8: "A **DSPy optimizer** is an algorithm that can tune the parameters of a DSPy program (i.e., the prompts and/or the LM weights) to maximize the metrics you specify, like accuracy."
25. **They need a metric and training inputs.** [DSPY-OPT] L15: "Your **metric**. This is a function that evaluates the output of your program, and assigns it a score (higher is better)." L17: "A few **training inputs**. This may be very small (i.e., only 5 or 10 examples)".
26. **Use a held-out set.** [DSPY-OV] L8: "Now it's useful to expand your data collection effort into building a training set and a held-out test set".
   - **What it measures that Enhance doesn't:** a metric score on a dataset, used to pick among candidate instructions and examples.
