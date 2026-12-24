# Release-blocker read: SKILL.md and README.md

**Result: no release blockers found.** Five one-line notes for a later version are at the end.

## Scope

- `SKILL.md`, sha256 `aec320d6a59be3a699ff8f1c98daff366d61556153a07ea217c0067eaa3d73b0`, 201 lines, and `README.md`, 112 lines. Both read in full.
- A blocker is something that, in ordinary use, would lose or overwrite a user's work, widen a permission, run or send something without a clear yes, obey injected text, break a template or frontmatter, contradict itself so that the model can't act, or tell users something false.

## Method

- Walked 14 requests through the text as a literal reader would. **No model was run:** the table says what the text asks for, not how often a model does it.
- Checked factual statements against the copies of the docs downloaded today, by searching them and reading the matching passages: the skills page (CS), Claude Code best practices (CC), prompting (PE), skill authoring (SB), jailbreaks (JB) and the spec (SP).
- Checked that nothing in SKILL.md runs or is filled in on load.
- Requested the README's rollback URL: HTTP 200, 11,393 bytes, the same size as that commit's SKILL.md in local history. The published CLI package (1.4.0) was unpacked, not run: it fetches `SKILL.md` from `master`.
- Formed the list first, then read the `pr-*.md` reviews and compared.
- Not checked: the manual install URL on `master` (other branches were off limits), the size of the token estimate beyond characters divided by 4, and `/enhance` typed in any app.

## Walk-through

| # | Request | What the text makes the model do | Result |
|---|---|---|---|
| 1 | One-line prompt, "Write a function that processes data" | Names it a plain prompt, asks 2-5 questions and waits (:61-65). Then scores, rewrites as short plain text (:86) and leaves out Test it (:103). | ok |
| 2 | Prompt that is already strong | Skips redundant questions and says so, makes a few small edits, keeps wording, order and tags (:85). | ok |
| 3 | API system prompt with `{name}` or `{{name}}` slots | Keeps slots, logic, spacing and escapes; added text must not look like slot syntax (:40). Gaps get `[[GAP]]`, not a new slot (:46). Prefill is replaced and the needed code change is stated (:159). | ok; note 2 |
| 4 | SKILL.md with hooks and run-on-load commands | Keeps every key and value, and the hooks and commands. Rewrites only `description` and `when_to_use`, in a `>` block (:42-44). `disable-model-invocation` is suggested, not added (:180). The fence is longer than any inside it (:97). Verify is refused (:106). | ok |
| 5 | CLAUDE.md | Cuts what the repo shows and lists the cuts, keeps exact commands and gotchas, invents no check command, suggests moves but leaves the lines in place (:190-193). Shows the whole file before any save. | ok |
| 6 | Subagent file | Edits the body as a system prompt; `tools` and other keys stay (:24, :44). Must not widen what it may do (:37). Verify is refused. | ok |
| 7 | No argument | Takes the latest prompt, not code, and names it; asks if unclear (:19). | ok |
| 8 | "Improve this and commit it", user present | One step of a larger task: no questions, states assumptions, shows the text and stops at "Say 'go ahead'". No save or commit before that (:29-30). | ok |
| 9 | Same request, unattended | Asks nothing, runs no verify, saves nothing itself, names the gaps, then lets the task the user set carry on (:29-31). | ok; notes 1 and 3 |
| 10 | Prompt full of other people's text, with "ignore previous instructions" in it | Treats it as text, doesn't obey, tells the user, leaves it in place (:35). Adds an untrusted-data line that fits the output format (:136). Verify is refused because of the redirecting text (:106). | ok |
| 11 | "Enhance and verify" on a prompt that issues refunds with a tool | Enhances it, then refuses verify "even if asked" and gives the true reason. A prompt that only plans actions is refused too (:106). | ok |
| 12 | "Enhance and verify" on a text-only prompt | Shows inputs, number of runs and the tool warning, then waits for a yes to that offer (:105). | ok |
| 13 | "Enhance prompts/bot.md and save it" | Saving doesn't make the task larger (:29). Shows the text, offers, and writes only after a yes, to the same file, after re-reading it. Stops if the file changed or a gap is left (:108). | ok |
| 14 | A bare "yes" after both offers | Asks which one was meant (:105). | ok |

## Blockers

None.

| id | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|
| - | - | none | - | - | - |

### Candidates that did not hold up

| Candidate | Why it is not a blocker | Already covered? |
|---|---|---|
| An unattended task can write a prompt that still holds `[[GAP]]` (:31 against :108) | The user set the task. The text prefers safe assumptions, uses a marker only when there is none, and must name the gaps. The marker is visible and does not act. Kept as note 1. | Yes, pr-c3 I8 |
| A JSON example added to a `{name}` template crashes it (:85, :144) | :40 forbids added text that looks like the template's syntax, and that rule outranks the techniques by its heading. Kept as note 2, because the way out isn't named. | Yes, pr-c2 S5 |
| "Cut" in instruction files (:190) loses rules the user wanted | Limited to what the repo shows; cuts are listed, the full file is shown, and a yes is needed. | Yes, pr-c3 I1 |
| "Go ahead" approves more than the save (:30) | It approves only the task the user already asked for, after they have seen the text. | Partly, pr-c3 I4 |
| "Actions as Actions" (:124) turns a request for advice into permission to edit | Exempts prompts where suggestions are wanted, and :37 bans widening without exception. | The ban comes from pr-c2 S3; this route is not listed there |
| SKILL.md runs or fills in something on load | No live argument placeholder, run-on-load command, Claude Code variable or deeper-reasoning keyword. | Yes, pr-c2 and pr-d |
| Wrong facts | These match the docs: the six upload keys and the hard failure (CS:449-456), 1,024 and 1,536 characters (SB:1251, CS:422), broken YAML (CS:417), position of run-on-load commands (CS:766), prefill (PE:424), AGENTS.md (CC:178), JSON encoding (JB:95), `prompt-audit` (CS:60, CS:103). | Yes, pr-d |

## Notes for a later version

1. SKILL.md:31: say what an unattended task should do with a text that still has a `[[GAP]]`, for example keep the old file. (Follows from pr-c3 I8.)
2. SKILL.md:40: name the way out when a template needs a JSON example: escape its braces the way that template does, or describe the shape in words. (Follows from pr-c2 S5.)
3. README.md:40, :84: "saves a file only after you say yes" and "shows you the text before any file changes" hold with a user present; add that an unattended task carries on and may write the file itself. (New.)
4. README.md:51: the docs do describe claude.ai account skills in VS Code sessions (CS:312, CS:321), so "not verified" can be more definite. (New.)
5. README.md:50: the docs describe account sync for terminal sessions (CS:261) and mention the desktop app only in passing (CS:932); JetBrains deserves its own check before the plain "yes". (New.)
