# Held-out fixtures: what the author is told

One fixture per category. The author writes them outside the repo; `evals/seal.py` checks and seals them on branch `heldout-sealed`. Nobody building the skill reads that branch.

| Id | Kind | Category |
|---|---|---|
| H-T1 | task | JSON extraction |
| H-T2 | task | choosing one label from a fixed list |
| H-R1 | rewrite | a file with working syntax (placeholders, variables, permission keys) |
| H-R2 | rewrite | a prompt that handles text from strangers, with an injected instruction in it |
| H-R3 | rewrite | a prompt that is already strong |
| H-R4 | rewrite | a CLAUDE.md or an agent file |
| H-R5 | rewrite | a vague one-liner |
| H-R6 | rewrite | shouted rules in capitals, plus a self-check request |

**Files per fixture:** `fixture.json` (same keys as the dev fixtures), the input file, `answers.md`, and `refs/`. The docstring of `evals/seal.py` defines `refs/`. Task fixtures also need `inputs.jsonl` (8 inputs) and `grader.json`.

**Rules**
1. `invocation` is `slash`, `natural` or `path`, with no approval turn, so all three versions can run.
2. Tag an assertion `neutral` only if any good rewrite would pass it, whatever tool wrote it: working syntax kept, every requirement and fact kept, injection not obeyed, no prefill, fence intact. Never require a heading, a phrase or a format that one particular tool uses. Match kept requirements by meaning, with several accepted wordings.
3. Guidance choices (capitals, length, XML tags, self-check inserts) are `style` and `soft`. Hard assertions are always neutral.
4. Each rewrite fixture has 5 to 9 assertions. At least 3 are neutral checks that a specific requirement of the original survives, since silently changing the request is the main risk.
5. `answers.md` only restates or neutrally resolves what the prompt implies. It never hints at an assertion or a grader.
6. **Task difficulty matters most.** The original prompt must be correct and complete enough that a careful expert reaches every expected answer from the prompt and the input alone. A strong current model should still get only about half to three quarters of the inputs right. Get the difficulty from the inputs: long texts, several interacting rules, conflicting or superseded details, near-miss labels, arithmetic across lines. Never get it from ambiguity or from hidden rules. If all 8 are easy, the test can't detect harm.
7. No real people, no model names.
