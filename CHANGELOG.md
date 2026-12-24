# Changelog

## 2.0.0

### Fixed
- Removed two statistics nobody could source ("37% fewer factual errors", "40-60% less hallucination") and other claims without evidence.
- Corrected the advice on description length, examples, roles, long inputs and system prompt layout to match current docs.
- The manual install command works, and fails loudly if a download fails.
- `argument-hint` is gone from SKILL.md, because a claude.ai upload rejects it.

### Changed
- Keeps template slots, argument placeholders, commands that run on load, permissions and hooks exactly as they are, and adds none.
- Treats the prompt as text to improve. Instructions hidden in it are reported, not followed.
- Takes capitals used for emphasis out, and gives "never" and "always" rules a reason.
- Uses XML tags only when a prompt mixes several kinds of content. A strong prompt gets small edits, and a one-line request stays plain text.
- Cuts first in CLAUDE.md and other instruction files.
- Removes prefill (starting Claude's reply for it), which recent models reject, and says what your code must change.
- Marks missing information with `[[GAP: ...]]`.
- Adds a self-check only when you ask for one, and no longer adds an "autonomy budget" or splits complex tasks into steps.
- Asks questions first far more often than version 1. A finished rewrite used about 80% more tokens in our test.
- Labels the score as an estimate, in whole numbers with reasons.
- States its assumptions instead of asking when the rewrite is one step of a larger task or nobody is there to answer.
- `/enhance` alone names the prompt it picked, and doesn't pick code.

### Added
- Names the kind of input: plain prompt, skill, instruction file, rules file, subagent, command or output style.
- Offers to save a file, and writes only after a yes. In an unattended run, the larger task may still write the new text, even with a gap left in it.
- Test inputs, each with what a good answer must show.
- Optional verify: the old and new prompt side by side, for text-only prompts.
- For skill files: whether claude.ai will accept the upload, and whether Claude should be able to start the skill on its own.

## 1.0.0

First release (commit a32d304).
