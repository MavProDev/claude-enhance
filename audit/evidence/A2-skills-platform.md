# A2 — Skills platform, Claude Code practices, sub-agents

Fetched 2026-12-23. Quotes are verbatim except model names, replaced by [model].

Reachability: code.claude.com OK, agentskills.io OK, platform.claude.com OK (all HTTP 200). No failures.

Sources and local copies (in /home/user/dl/ev/, fetched 2026-12-23):

- [CC-SKILLS] https://code.claude.com/docs/en/skills.md → `cc-skills.md`
- [SPEC] https://agentskills.io/specification.md → `spec.md`
- [SK-BEST] https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md → `skills-best.md`
- [CC-BEST] https://code.claude.com/docs/en/best-practices.md → `cc-best.md`
- [CC-SUB] https://code.claude.com/docs/en/sub-agents.md → `cc-sub.md`
- [CC-MEM] https://code.claude.com/docs/en/memory.md → `cc-memory.md`
- [SET-REF] https://code.claude.com/docs/en/settings-reference.md → `settings-ref.md`

Line numbers refer to those copies.

## Frontmatter fields and limits

1. **Spec: name.** [SPEC] L38: "`name` | Yes | Max 64 characters. Lowercase letters, numbers, and hyphens only. Must not start or end with a hyphen."
2. **Spec: description limit is 1,024.** [SPEC] L39: "`description` | Yes | Max 1024 characters. Non-empty. Describes what the skill does and when to use it."
3. **Platform: no XML, and reserved words.** [SK-BEST] L155–156 (name): "Cannot contain XML tags" / "Cannot contain reserved words: `anthropic`, `claude`". L162 (description): "Cannot contain XML tags".
4. **Claude Code listing cap is 1,536, plus angle-bracket escaping.** [CC-SKILLS] L422: "the combined `description` and `when_to_use` text is truncated at 1,536 characters in the skill listing to reduce context usage. Angle brackets in the text show as `&lt;` and `&gt;`."
5. **How angle brackets display.** [CC-SKILLS] L1098: "Claude Code displays `<` and `>` in the `description` and `when_to_use` fields as `&lt;` and `&gt;`. To show a placeholder such as `<branch>`, use square brackets or `argument-hint`:"
6. **Write descriptions in third person.** [SK-BEST] L206: "**Always write in third person**. The description is injected into the system prompt, and inconsistent point-of-view can cause discovery problems."

## argument-hint and the claude.ai upload restriction

7. **argument-hint field.** [CC-SKILLS] L424: "`argument-hint` | No | Hint shown during autocomplete to indicate expected arguments."
8. **Only spec fields work outside Claude Code.** [CC-SKILLS] L449: "claude.ai skill uploads, the Skills API, and packaging with `package_skill.py` … | `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`". L453: "If you include any field the spec doesn't allow, packaging or upload fails with a hard error instead of ignoring the field". L456 gives the error: "Unexpected key(s) in SKILL.md frontmatter: argument-hint."

## Arguments and substitutions

9. **ARGUMENTS is appended implicitly.** [CC-SKILLS] L507: "`$ARGUMENTS` | All arguments passed when invoking the skill. When no placeholder receives an argument, Claude Code appends them as `ARGUMENTS: <value>`."
10. **Argument text is not re-expanded, but `${CLAUDE_*}` substitution runs after insertion.** [CC-SKILLS] L536: "If you pass an argument value that itself contains text such as `$1` or `$ARGUMENTS`, Claude Code inserts it as literal text and doesn't expand it. … Claude Code still replaces `${CLAUDE_*}` variables such as `${CLAUDE_SKILL_DIR}` after it inserts the arguments."
11. **Backslash escape.** [CC-SKILLS] L538: "To include a literal `$` before a digit, `ARGUMENTS`, or a declared argument name, such as `$1.00` in prose, escape it with a backslash: `\$1.00`. … A backslash doesn't prevent substitution of a `${CLAUDE_*}` variable where the variable applies."
12. **The `!`-backtick injection rule.** [CC-SKILLS] L766: "The inline form is only recognized when `!` appears at the start of a line or immediately after whitespace. If `!` follows another character, as in `` KEY=!`cmd` ``, the placeholder is left as literal text and the command does not run." L764: "Command output is inserted as plain text and is not re-scanned for further `` !`<command>` `` placeholders".

## Invocation, lifecycle, listing budget, size

13. **disable-model-invocation.** [CC-SKILLS] L426: "Set to `true` to prevent Claude from automatically loading this skill. Use for workflows you want to trigger manually with `/name`. Also prevents the skill from being preloaded into subagents".
14. **Skill content lifecycle.** [CC-SKILLS] L631: "the rendered `SKILL.md` content enters the conversation as a single message and stays there across later turns. … Claude Code does not re-read the skill file on later turns, so write guidance that should apply throughout a task as standing instructions rather than one-time steps."
15. **Compaction keeps only the start of a skill.** [CC-SKILLS] L635: "Claude Code re-attaches the most recent invocation of each skill after the summary, keeping the first 5,000 tokens of each. Re-attached skills share a combined budget of 25,000 tokens."
16. **Listing budget.** [CC-SKILLS] L1088: "if you have many skills, Claude Code drops some descriptions to fit the listing's character budget, which removes the keywords Claude needs to match your request. The budget scales at 1% of the model's context window."
17. **Keep the body concise.** [CC-SKILLS] L398: "Once a skill loads, its content stays in context across turns, so every line is a recurring token cost. State what to do rather than narrating how or why".
18. **500-line guidance.** [CC-SKILLS] L577: "Keep `SKILL.md` under 500 lines. Move detailed reference material to separate files." The same guidance appears in [SPEC] L259 and [SK-BEST] L257.
19. **Finding: tension with A1.** [SK-BEST] L905 describes a model reviewer that "might recommend reorganizing to make rules more prominent, using stronger language such as “MUST filter” instead of “always filter,”". This sits beside [CC-BEST] L625 (fact 20), which advises against piling on emphasis.

## Claude Code best practices

20. **ALL CAPS and IMPORTANT.** [CC-BEST] L625: "Add IMPORTANT or ALL CAPS to instructions Claude keeps missing | Older models sometimes needed the emphasis. Current ones follow a plainly worded line, and piling on emphasis mostly makes Claude over-apply the rule. If it's a rule that can't bend, turn it into a hook or a deny rule."
21. **"Think harder" is ordinary text.** [CC-BEST] L628: "`think hard`, `think harder`, `be thorough` in the prompt | Effort is the control for that. Those phrases are ordinary prompt text that nudges Claude within its effort setting rather than keywords that raise it. `ultrathink` still works".
22. **Give Claude a check to run.** [CC-BEST] L257: "In the prompt: `run the auth tests after, and keep going until they pass`. Claude decides for itself when it's satisfied."
23. **Hooks for rules that can't bend.** [CC-BEST] L75: "If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, that's a sign the line belongs in a hook." L182: "If Claude keeps ignoring a line that *is* in `CLAUDE.md`, adding IMPORTANT probably won't fix it."
24. **CLAUDE.md under 200 lines.** [CC-MEM] L98: "**Size**: target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence." [CC-BEST] L172: "recommends staying under 200."
25. **CLAUDE.local.md and AGENTS.md.** [CC-BEST] L176: "Your personal preferences go in `CLAUDE.local.md` instead of `CLAUDE.md`, and you add that file to `.gitignore`". L178: "If your repo already has an `AGENTS.md`, Claude reads it until you add a `CLAUDE.md` or `CLAUDE.local.md`."
26. **.claude/rules with paths.** [CC-BEST] L186: "If a rule only matters in one part of the codebase, put it in `.claude/rules/` with a `paths:` filter so it only loads when Claude is actually working there."

## Sub-agents

27. **Nesting depth is three layers, and Agent is withheld at the limit.** [CC-SUB] L1100: "By default, a subagent can spawn subagents of its own, up to three layers below the main conversation. At the depth limit, Claude Code withholds the `Agent` tool from every subagent except a fork".
28. **AskUserQuestion is removed from subagents.** [CC-SUB] L449 says one filter "removes a short list of tools from every subagent". L454 lists the item: "`AskUserQuestion`".
29. **omitClaudeMd.** [CC-SUB] L313: "Set to `true` to start this subagent without the user, project, and local CLAUDE.md files in its initial context; managed policy files still load".
30. **tools and disallowedTools.** [CC-SUB] L480: "If both are set, `disallowedTools` is applied first, then `tools` is resolved against the remaining pool. A tool listed in both is removed."
31. **Subagents discover skills through the Skill tool.** [CC-SUB] L663: "without it, the subagent can still discover and invoke project, user, and plugin skills through the Skill tool during execution."
32. **Subagent usage counts toward the same limits.** [CC-SUB] L19: "It also sends its own requests, which count toward the same usage limits as your main conversation."
33. **A setting can turn off the git status snapshot (found).** [SET-REF] L3702 heading "`includeGitInstructions`". L3704: "Claude Code gives Claude two git-related pieces of context: its built-in instructions for how to write commits and pull requests, in the Bash tool's description, and a git status snapshot of your repository." L3706: "Set this key to `false` to leave both out". L3711: "Cloud sessions never include the snapshot". [CC-SUB] L1149, for subagents: "Absent outside a Git repository or whenever the snapshot is turned off; see `includeGitInstructions`."
