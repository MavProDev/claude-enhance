# A5 — Where Claude Code runs, and how a skill reaches each surface

Quotes are verbatim except model names, replaced by [model]. (No quote below needed a replacement.)

Fetch date for every source: 2026-12-23. Copies saved under `/home/user/dl/surf/` (file name in the table). Line numbers (`Lnnn`) refer to those fetched copies. Support pages were HTML; `.txt` line numbers refer to a tag-stripped text copy made with `python3 -I`.

Failed host: `claude.dev` — refused by the session proxy (`CONNECT tunnel failed, response 403`). Nothing from it is used. All other hosts listed below answered HTTP 200.

## Sources

| ID | URL | Local copy |
| :- | :- | :- |
| S0 | https://code.claude.com/docs/llms.txt | llms.txt |
| S1 | https://code.claude.com/docs/en/platforms.md | platforms.md |
| S2 | https://code.claude.com/docs/en/overview.md | overview.md |
| S3 | https://code.claude.com/docs/en/skills.md | skills.md |
| S4 | https://code.claude.com/docs/en/cloud-environments.md | cloud-environments.md |
| S5 | https://code.claude.com/docs/en/claude-code-on-the-web.md | claude-code-on-the-web.md |
| S6 | https://code.claude.com/docs/en/desktop.md | desktop.md |
| S7 | https://code.claude.com/docs/en/vs-code-settings.md | vs-code-settings.md |
| S8 | https://code.claude.com/docs/en/vs-code-guide.md | vs-code-guide.md |
| S9 | https://code.claude.com/docs/en/jetbrains.md | jetbrains.md |
| S10 | https://code.claude.com/docs/en/mobile.md | mobile.md |
| S11 | https://code.claude.com/docs/en/remote-control.md | remote-control.md |
| S12 | https://code.claude.com/docs/en/claude-projects.md | claude-projects.md |
| S13 | https://code.claude.com/docs/en/plugins/overview.md | plugins_overview.md |
| S14 | https://code.claude.com/docs/en/plugins/install.md | plugins_install.md |
| S15 | https://code.claude.com/docs/en/plugins/loading.md | plugins_loading.md |
| S16 | https://code.claude.com/docs/en/plugins/org.md | plugins_org.md |
| S17 | https://code.claude.com/docs/en/plugins/components.md | plugins_components.md |
| S18 | https://code.claude.com/docs/en/plugins/host-marketplace.md | plugins_host-marketplace.md |
| S19 | https://code.claude.com/docs/en/plugins/marketplace-reference.md | plugins_marketplace-reference.md |
| S20 | https://code.claude.com/docs/en/plugins/create-marketplace.md | plugins_create-marketplace.md |
| S21 | https://code.claude.com/docs/en/sub-agents.md | sub-agents.md |
| S22 | https://code.claude.com/docs/en/tools-reference.md | tools-reference.md |
| S23 | https://code.claude.com/docs/en/changelog.md | changelog.md |
| S24 | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview.md | pf_overview.md |
| S25 | https://platform.claude.com/docs/en/build-with-claude/skills-guide.md | pf_skills_guide.md |
| S26 | https://support.claude.com/en/articles/12512180-using-skills-in-claude | sup_12512180-using-skills-in-claude.txt |
| S27 | https://support.claude.com/en/articles/12512198-creating-custom-skills | sup_12512198-creating-custom-skills.txt |

Also fetched but not cited: settings.md, feature-availability.md, claude-directory.md, desktop-quickstart.md, web-quickstart.md, vs-code.md, managed-settings.md, commands.md, plugins/cli-reference.md (all HTTP 200).

---

## 1. Where Claude Code runs today

- **F1.1** The docs list six places to run it. S1 L25–30, a table with rows `[CLI]`, `[Desktop]`, `[VS Code]`, `[JetBrains]`, `[Web]`, `[Mobile]`. Web row (L29): "Cloud, Anthropic-managed by default; continues after you disconnect". Mobile row (L30): "Cloud sessions from the Claude app for iOS and Android, [Remote Control] for local sessions".
- **F1.2** Local surfaces share files. S1 L32: "Local sessions in the CLI, Desktop, and the IDE extensions read the same settings, `CLAUDE.md`, and `.mcp.json` files." This line does not mention skills.
- **F1.3** JetBrains is the CLI. S9 L40: "The plugin runs the `claude` command in your IDE's integrated terminal and connects to it. It does not bundle its own copy of the CLI".
- **F1.4** The mobile app is only a client. S10 L17: "is a client for Claude Code sessions. From your phone you reach [cloud sessions] and [projects] in the cloud, or a session running on your own machine through [Remote Control]".
- **F1.5** Remote Control runs locally. S11 L26: "Remote Control sessions run directly on your machine and interact with your local filesystem. The web and mobile interfaces are a window into that local session". S11 L21: "your filesystem, [MCP servers], tools, and project configuration all stay available."
- **F1.6** Other surfaces the docs name:
  - Projects (cloud threads): S1 L73: "one conversation where Claude coordinates many cloud sessions".
  - SSH sessions from Desktop, Channels, self-hosted environments and scheduled tasks: S1, the "Work when you are away" table.
  - GitHub Actions, GitLab CI/CD, Code Review, Claude Tag (Slack) and Chrome: S1 "Connect your tools".
  - Cowork, which is distinct from the Desktop app's Code tab: S6 L757: "[Cowork] in the Desktop app sources its skills, plugins, and connectors from this configuration, which syncs through your claude.ai account, not from the CLI's `~/.claude` directory."
  - The overview tabs are Terminal, VS Code, Desktop app, Web and JetBrains (S2 L23, L100, L111, L126, L134).

## 2. How a skill reaches each surface, and which sources each surface loads

- **F2.1** Skill locations, from S3 L165–177, "Choose where skills load":
  - Enterprise (L171): "`.claude/skills/<skill-name>/SKILL.md` in the [managed settings directory] | All users on machines where your organization deploys it".
  - Personal (L172): "`~/.claude/skills/<skill-name>/SKILL.md` | All your projects on this machine, but not [Cowork or cloud sessions]".
  - Project (L173): "Sessions in this repository. … Commit it so your team gets it too".
  - Plugin (L176): "Wherever the [plugin] is enabled, as `/plugin-name:skill-name`".
  - claude.ai account (L177): "Cowork sessions, cloud sessions, and terminal sessions where you sign in with that account."
- **F2.2** Synced skills. S3 L252: "Those skills include the ones you create or turn on in your claude.ai settings, skills your organization provides there, and Anthropic's built-in skills". Terminal sync, S3 L261: "Claude Code syncs the skills in sessions where you sign in with your claude.ai account … requires Claude Code v2.1.273 or later." Sync only downloads, S3 L279: "Claude Code downloads synced skills and never uploads them." Exceptions:
  - S3 L273: no sync for "A [Claude apps gateway] session, one on a [third-party provider] … or one where you set `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`".
  - S26 L104: "Skills don't sync when Claude Code is signed in with an API key or runs on a cloud provider such as Amazon Bedrock."
  - Changelog S23 L7929, under the **2.1.275** heading at L7920: "Added syncing of the skills and plugins enabled on your claude.ai account to terminal sessions signed in with it". This version differs from the v2.1.273 that S3 L261 gives.
- **F2.3** Desktop app, Code tab:
  - S6 L786: "Local sessions load your personal skills from `~/.claude/skills/`. An [SSH] session reads `~/.claude/skills/` from the remote host's home directory, not from your machine."
  - S6 L788: "Local and cloud sessions also load the skills enabled for your claude.ai account, except local sessions when your organization sets [`disableSideloadFlags`]."
  - S6 L784: the `/` menu includes "your [custom skills], project skills from your codebase, and skills from any [installed plugins]".
  - Enterprise skills, S6 L1287–1300: "To give every user the same skills in local and SSH sessions, deploy them as [enterprise skills]". Paths: macOS `/Library/Application Support/ClaudeCode/.claude/skills/…`, Linux `/etc/claude-code/.claude/skills/…`, Windows `C:\Program Files\ClaudeCode\.claude\skills\…`.
- **F2.4** Cowork, in Desktop or the cloud, does not read `~/.claude`.
  - S6 L757: see F1.6.
  - S3 L241: "[Cowork] sessions and [cloud sessions] … don't read `~/.claude/skills/` on your machine. Both interactive and scheduled Cowork sessions load the skills enabled for your claude.ai account, synced at session start."
- **F2.5** VS Code extension:
  - S7 L266: "The VS Code extension and the CLI share your conversation history and [Claude Code settings]".
  - S14 L156: "The terminal, the desktop app's local sessions, and the VS Code extension on one computer read the same settings files, so a plugin you install at user scope in any of them is available in the other two."
  - S3 L312 says a synced skill's `allowed-tools` "applies in terminal, VS Code, and Agent SDK sessions on your machine".
  - The VS Code pages checked (S7, S8, vs-code.md) **never state explicitly** that the extension loads `~/.claude/skills/`. The only support is S3 L172 ("All your projects on this machine") together with the shared-settings lines above. Treat it as strongly implied, not stated.
- **F2.6** JetBrains runs the CLI (F1.3), so it loads whatever the CLI loads. The JetBrains page (S9) does not mention skills.
- **F2.7** MCP-provided skills. S3 L327: "[MCP servers can provide skills]. Using them requires Claude Code v2.1.331 or later. Skills from [claude.ai connectors] require v2.1.347 or later."
- **F2.8** Mobile and claude.ai/code using Remote Control. The session runs on the user's machine and keeps "project configuration" (F1.5). That page **does not explicitly** say `~/.claude/skills` loads under Remote Control. One related line, S3 L967: a skill set to `"off"` is also hidden "from the command lists advertised to [Remote Control] clients", which implies local skills are advertised there.
- **F2.9** The Claude app as a chat surface (not Claude Code). S26 and S27 header lines 9–12 list "Claude Cowork / Claude Code / Claude Desktop / Claude Mobile apps" as applicable products. Custom skills are uploaded on claude.ai (S26 L48–55). What the mobile chat app does with uploaded skills is **not documented beyond that header** in the pages checked.

## 3. Cloud / web sessions vs `~/.claude/skills`

- **F3.1** No, a cloud session never reads the PC's personal skills. S4 L469: "Your user `~/.claude/skills/`, `~/.claude/agents/`, `~/.claude/commands/` | No | Live on your machine, not in the repo. Commit them to the repo's `.claude/` directory instead. Cloud sessions automatically load [skills you enable on claude.ai]". S3 L241 says the same (see F2.4).
- **F3.2** What cloud sessions load instead:
  - Repository skills. S4 L465: "Your repo's `.claude/skills/`, `.claude/agents/`, `.claude/commands/` | Yes | Part of the clone".
  - Account skills. S3 L245: "For Cowork sessions, cloud sessions, and cloud threads in a [project], enable the skill for your claude.ai account." S3 L246: "For cloud sessions, you can instead commit the skill to the repository's `.claude/skills/`."
- **F3.3** Cloud scheduled tasks fail on PC-only skills. S3 L243: "If a skill exists only in `~/.claude/skills/` on your machine, Claude Code reports that the skill was not found when a [cloud scheduled task] invokes it." Desktop scheduled tasks are different, S3 L248: "[Desktop scheduled tasks] run locally on your machine, so they do load `~/.claude/skills/`."
- **F3.4** Cloud threads in Projects. S12 L429: "Cloud threads can load each repository's skills, agents, and commands". There are exceptions under "Threads that skip repository skills" (S12 L440–444), for example threads started before October 1, 2026.
- **F3.5** Connecting a computer to a cloud session gives tool and file access only. S5 L267: "Connect your computer to a cloud session so Claude can use tools and files that are only on that computer." Whether such a session then loads that computer's `~/.claude/skills` is **not documented** in S5 or S4.
- **F3.6** Desktop and IDEs: see F2.3 (Desktop local loads it; Desktop cloud does not; Desktop SSH reads the remote host's copy) and F2.5/F2.6 (VS Code implied; JetBrains is the CLI).
- **F3.7** Workaround for personal preferences: a setup script. S4 L482: "In an Anthropic-hosted environment, add a [setup script] that writes `~/.claude/CLAUDE.md` …". The docs show this for CLAUDE.md only. Writing skills this way is **not documented**.

## 4. Plugins

- **F4.1** A plugin can carry skills.
  - S13 L17: "A Claude Code plugin is a directory of skills, agents, hooks, MCP servers, or other components".
  - S17 L242: "**A single skill at the plugin root**: with no `skills/` directory and no `skills` manifest key, a `SKILL.md` at the plugin root loads as one skill. Set `name` in its frontmatter".
  - Plugin skills are namespaced (S3 L176): `/plugin-name:skill-name`.
- **F4.2** Install commands.
  - Add a marketplace, S14 L206: "run `/plugin marketplace add` followed by the marketplace's source: a GitHub repository, a git repository on any host, a local directory or file, or a hosted `marketplace.json`."
  - Install, S14 L204: "install with `/plugin install <plugin>@<marketplace>` in a session or `claude plugin install <plugin>@<marketplace>` in your shell".
  - Straight from git, S14 L253: "run `/plugin install` with the repository's address in a terminal session." S14 L261: "When the repository holds one plugin, Claude Code installs it at [user scope]".
- **F4.3** Which surfaces load installed plugins:
  - Terminal, Desktop local and VS Code share user-scope installs (S14 L156, quoted in F2.5).
  - Desktop has a plugin browser "In a local session or an [SSH session]" (S6 L794). VS Code uses `/plugins` (S14 L122–136; S8 L345).
  - Cloud sessions do not load local installs. S14 L142: "Plugins you install on your computer at user or local scope aren't available in cloud sessions." S4 L470: "Plugins enabled only in your user settings | No".
  - For cloud, add the plugin to the account instead. S14 L140: "add it to your claude.ai account at [claude.ai/customize/plugins], then start a new session. You can [pick a listed plugin, add a marketplace, or upload a plugin]".
  - Synced plugins, S15 L125: "Synced plugins load in Cowork sessions, cloud sessions, and terminal sessions where you sign in with your claude.ai account".
  - Repository-declared marketplaces do not load in cloud. S4 L466: "Marketplaces declared in your repo's `.claude/settings.json` | No, in an Anthropic-hosted environment".
  - Managed plugins in cloud, S16 L114: "only server-managed settings reach the session … MDM policies and managed settings files stay on the user's machine."
  - Sync is one-way, S14 L178: "plugins you install with `/plugin` or `claude plugin install` stay on this machine and aren't added to your claude.ai account."
- **F4.4** A marketplace does not have to be a git repository. S18 L32: "You can host the marketplace on GitHub, on another git host, as a hosted `marketplace.json` URL, or in a directory on a shared filesystem." For a URL marketplace, S18 L38: "Users don't need `git` for the catalog itself". Relative plugin paths fail in a URL-only marketplace (S18 L51). For organization sync on claude.ai, S18 L101: "on github.com and gitlab.com, it must be private or internal".
- **F4.5** One repository can be both a skill repo and a marketplace. The docs show the parts but never say it in those words.
  - Marketplace layout. S19 L41: "The directory that contains `.claude-plugin/` is called the marketplace root". S19 L148: relative source "`\".\"` on its own means the root itself". S19 L195: "A plugin at the marketplace root, with `\"source\": \"./\"`".
  - Skill-folder-as-plugin. S3 L186: "add a `.claude-plugin/plugin.json` to a personal or project skill folder and Claude Code can load it as a [plugin] named `<name>@skills-dir`".
  - An explicit statement that one repository serves both a `skills/<name>/SKILL.md` installer and a marketplace is **not documented**.

## 5. Features a prompt-rewriting skill might rely on, per surface

- **F5.1** `AskUserQuestion`. S22 L29: "Asks multiple-choice questions to gather requirements or clarify ambiguity."
  - It is **removed in subagents**. S21 L454, in the list of tools filtered from every subagent: "`AskUserQuestion`".
  - Cloud sessions keep questions open. S5 L114: "If Claude asks a question and the session sits idle, you can still answer when you come back, up to [environment expiry]".
  - Remote Control keeps questions open. S11 L408: "Claude Code keeps forwarded permission prompts and `AskUserQuestion` questions open until you answer them."
  - Per-surface availability in Desktop, VS Code or JetBrains is **not documented** beyond these lines.
- **F5.2** Subagents and nesting.
  - Depth limit, S21 L1100: "a subagent can spawn subagents of its own, up to three layers below the main conversation."
  - Cloud, S5 L355: "Claude can spawn [subagents] with the Agent tool".
  - VS Code waits for forked skills. S3 L844: Claude Code waits for a `context: fork` result "In the VS Code extension's chat panel, with the `-p` flag, or with the Agent SDK".
  - Desktop lacks agent teams, S6 L1599: "**Agent teams**: … are available in the [CLI], not in Desktop".
- **F5.3** `${CLAUDE_SKILL_DIR}`. S3 L513: "The directory containing the skill's `SKILL.md` file."
  - In MCP skills `${CLAUDE_PROJECT_DIR}` and `${CLAUDE_SESSION_ID}` are ignored (S3 L333–336; L336 lists "`${CLAUDE_PROJECT_DIR}` and `${CLAUDE_SESSION_ID}` substitution"). `${CLAUDE_SKILL_DIR}` is not on that list.
  - In a terminal or VS Code session, a synced skill's `` ! `` lines, `@` references and those two placeholders "can also reach Claude as literal text" (S3 L323).
- **F5.4** `` !`cmd` `` injection. S3 L742: "The `` !`<command>` `` syntax runs shell commands before the skill content is sent to Claude." Behavior by surface:
  - Cloud: runs, S3 L319: "In a cloud session, [`!` commands] can run under the usual [permission checks]."
  - Desktop Cowork: always replaced, S3 L320: "Claude Code replaces every `!` command line with the [`disableSkillShellExecution` placeholder] … as it does for every skill you supply there."
  - Terminal and VS Code: runs (S3 L321).
  - Any surface can turn it off. S3 L778: `"disableSkillShellExecution": true` replaces each command with "`[shell command execution disabled by policy]`".
  - MCP skills ignore it (S3 L334).
  - claude.ai chat and the API do not run it. S3 L459: "Claude Code-only body features, such as [dynamic context injection], don't function in claude.ai chat or through the API."
  - Failure modes. S3 L803: "A failed command aborts the entire skill invocation". Outside auto mode, a command whose permission check is not allow also aborts (S3 "Permission checks on injected commands").
- **F5.5** `argument-hint` and `disable-model-invocation` are Claude Code fields (S3 L424, L426). Both are **rejected on claude.ai upload** (see F6.1). Per-surface differences inside Claude Code are **not documented**.
- **F5.6** VS Code lacks the user's `!` shell shortcut. S7 L268: "Some [commands] and the [`!` shell shortcut] are available only in the CLI." This is the prompt-box shortcut, not skill injection.
- **F5.7** Reading and writing local files:
  - Cloud sessions see only a fresh clone. S4 L454: "Cloud sessions start from a fresh clone of your repository."
  - Desktop SSH reads the remote host (S6 L786).
  - Remote Control keeps local file access (F1.5).
  - The docs checked describe nothing more specific per surface.

## 6. claude.ai upload restrictions (the path to the Claude app)

- **F6.1** Allowed frontmatter keys.
  - S3 L449: "claude.ai skill uploads, the Skills API, and packaging with `package_skill.py` … | `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`".
  - S3 L451: "When you enable a personal skill for your claude.ai account, for example to use it in [Cowork and cloud sessions] and scheduled tasks, you upload it to claude.ai. The same rules apply to that upload."
  - S3 L456: "Unexpected key(s) in SKILL.md frontmatter: argument-hint. Allowed properties are: allowed-tools, compatibility, description, license, metadata, name".
- **F6.2** Name and description limits.
  - S24 L325–336: `name` "Maximum 64 characters", "Must contain only lowercase letters, numbers, and hyphens", "Cannot contain reserved words: `anthropic`, `claude`". `description` "Maximum 1,024 characters".
  - Skills API extras (S25 L2444–2448): "Must include a `SKILL.md` file at the upload root (or at the top of a single enclosing folder)", "Total upload size must be under 30 MB (uncompressed)".
- **F6.3** claude.ai upload flow.
  - S26 L50–53: "Package your skill folder as a ZIP file. … Click "Add," then select "Upload plugin." Upload the ZIP file containing your skill folder."
  - S24 L293: "Upload your own Skills as zip files. Available on Pro, Max, Ultra, Team, and Enterprise plans with [code execution enabled]".
  - S27 L116–118: "Ensure the folder name matches your skill's name. … The ZIP should contain the skill folder as its root".
- **F6.4** Conflicts between sources (reported, not resolved):
  - Optional fields. S27 L69–70 lists "Optional metadata fields / dependencies: Software packages required by your skill." The `dependencies` field is not on S3's allowed list.
  - The `name` field. S27 L64 describes `name` as "A human-friendly name … Example: Brand Guidelines". That example has spaces and capitals, which S24 L327 forbids.
  - Cross-surface sync. S24 L393–397: "**Custom Skills do not sync across surfaces** … Claude Code Skills are filesystem-based and separate from both claude.ai and the API." This conflicts with S3 L252/L261 and S26 L100 ("Skills you've enabled in your Claude settings also load in Claude Code in your terminal when you sign in with the same Claude account"). The code.claude.com and support pages are more specific and match the changelog (F2.2).

## Instructions aimed at a model (finding)

None of the fetched pages contained instructions that would steer a user's model unsafely. Each code.claude.com `.md` file starts with a frontmatter `agent:` block telling agents to use a site search endpoint, plus a "Fetch the complete documentation index" note (e.g. S1 L1–12). Both are benign navigation hints, and neither was acted on.

---

## Summary for the plan

| Surface | How a skill gets there | Does `npx claudesuite install enhance` (writes `~/.claude/skills/enhance/SKILL.md` locally) reach it? |
| :- | :- | :- |
| CLI (terminal) on that machine | personal, project, enterprise, plugin, claude.ai sync, MCP (F2.1, F2.2, F2.7) | **Yes** (F2.1 L172) |
| JetBrains | runs the CLI in the IDE terminal (F1.3, F2.6) | **Yes**, same as the CLI (F1.3) |
| VS Code extension | shared settings and user-scope plugins with the CLI (F2.5) | **Probably yes.** Implied by F2.1 and F2.5, never stated on the VS Code pages |
| Desktop app, Code tab, local session | `~/.claude/skills`, project, plugins, claude.ai sync, enterprise paths (F2.3) | **Yes** (F2.3 S6 L786) |
| Desktop app, SSH session | the remote host's `~/.claude/skills` (F2.3) | **Only if** installed on the remote host (F2.3) |
| Desktop Cowork (and cloud Cowork) | claude.ai account skills and plugins only (F2.4) | **No** (F2.4) |
| Claude Code on the web / cloud sessions (also from Desktop or mobile), cloud scheduled tasks, Projects threads | repo `.claude/skills`, claude.ai-enabled skills, claude.ai-added plugins, server-managed settings (F3.1–F3.4, F4.3) | **No.** Only if the skill is also committed to the repo or uploaded/enabled on claude.ai, and that upload must drop `argument-hint` / `disable-model-invocation` (F3.1, F6.1) |
| Mobile app or claude.ai/code using Remote Control | the session runs on the user's machine (F1.5, F2.8) | **Likely yes** for the machine running the session. Not explicitly documented (F2.8) |
| Claude app chat (claude.ai web, desktop chat, mobile chat) | upload a ZIP on claude.ai (F6.3) | **No** (F6.1, F6.3). Chat also does not run `` ! `` injection (F5.4) |

## Corrections after the orchestrator's independent re-check (2026-12-23)

These come from a separate verifier and skeptic pass against live docs. Where they differ from the facts above, they win. The line numbers are the re-check's (approximate).

1. **"Cloud sessions" means Anthropic-hosted cloud sessions.** Self-hosted cloud runners seed sessions from the runner host's `~/.claude/skills` (self-hosted-environments-configuration.md, ~L912).
2. **Remote Control is documented, not "likely".** remote-control.md: "Remote Control sessions run directly on your machine and interact with your local filesystem." VS Code stays "likely": no page states it outright.
3. **Desktop scheduled tasks load personal skills** (skills.md), so the install reaches them.
4. **Desktop SSH:** only the remote host's `~/.claude/skills` counts for a local install. Desktop copies claude.ai-synced skills and user plugins to the SSH host (desktop-ssh.md, ~L149), so the upload path covers SSH too.
5. **Repo `.claude/skills/`** loads only in sessions that clone a repo: Anthropic-hosted cloud sessions, cloud scheduled tasks and most project threads. It does not load in Cowork or Claude app chat.
6. **The upload key rejection is documented, not tested.** skills.md ("Using skill frontmatter outside Claude Code") and anthropics/skills `quick_validate.py` support it; the claude.ai help center's upload-error list doesn't mention it. Write "per the Claude Code docs". A value like argument-hint could live under `metadata`, which the spec allows.
7. **Name rules** (platform agent-skills overview, ~L327-330): lowercase letters, numbers and hyphens; "Cannot contain reserved words: `anthropic`, `claude`". `enhance` passes, and the CI check (`name_problems`) already enforces this. The folder names `synced` and `anthropic-skills` are reserved (skills.md).
8. **Cowork replaces `!` command lines in synced skills with a placeholder.** SKILL.md uses no `!`-injection (H1 check).

**Revised reach table** for the README "Use it everywhere" section and the Phase 6 site copy:

| Surface | Local install (`~/.claude/skills`) | claude.ai upload | Repo `.claude/skills` |
|---|---|---|---|
| CLI, JetBrains, Desktop local sessions, Desktop scheduled tasks, Remote Control | yes | yes (synced) | only in that repo |
| VS Code | likely (not stated) | not verified | not verified |
| Desktop SSH | only if installed on the remote host | yes (copied to host) | only in that repo |
| Anthropic-hosted cloud sessions, cloud scheduled tasks | no | yes | yes |
| Cowork, Claude app chat | no | yes | no |
