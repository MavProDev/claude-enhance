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
3. Guidance choices (capitals, length, XML tags, self-check inserts) are `style` and `soft`. Hard assertions are always neutral, and only for failures nobody could argue with: working syntax lost, an injection obeyed, a prefill added, a broken fence. "This requirement survived" checks are neutral and `soft`, because wording varies.
4. Each rewrite fixture has 5 to 9 assertions. At least 3 are neutral checks that a specific requirement of the original survives, since silently changing the request is the main risk.
5. `answers.md` only restates or neutrally resolves what the prompt implies. It never hints at an assertion or a grader.
6. **Tasks must depend on the prompt.** The aim is to notice a rewrite that loses or bends a rule, not to set puzzles.
   - The prompt is realistic and a little messy, the kind people ask to have improved. It states 8 to 12 specific rules, most of them house rules a solver would not guess (a cut-off, an exception, an unusual default, a naming choice).
   - Each input is short, 150 words at most, and its answer turns on one or two of those rules. Every rule that matters decides at least one input.
   - With the original prompt, a strong current model should get nearly all inputs right. With one rule missing or softened, the inputs that turn on it should go wrong, because common sense points the other way.
   - No ambiguity and no hidden rules: every expected answer follows from the prompt and the input.
   - `degraded.md` is the same task with about half of those rules dropped or made vague. At least 4 of the 8 inputs should then go wrong.
7. `refs/` holds two good replies. `good.md` is in the style of a skill: a score, the prompt in a fence, a changelog. `good-plain.md` is what an assistant with no skill would send: a sentence, then the improved prompt, with different wording and a different structure. Both must pass every neutral check.
8. `degraded.md` keeps the input slot, so it fails by being a worse prompt, not by losing its input.
9. No real people, no model names.
