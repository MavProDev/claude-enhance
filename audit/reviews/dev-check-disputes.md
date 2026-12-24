# Dev checks that rejected a correct output (2026-12-24)

Three hard dev checks failed on replies whose behaviour was right. The grading code and fixtures are frozen, so nothing in them was changed. Each gap has a test in `tests/test_assertions.py`, and each result still counts as a failed check in the reports.

| Fixture, run | Check | What the reply said | Why the check missed it |
|---|---|---|---|
| F02, PR-C1 round 2 (again in PR-C2 round 2) | `reason_clauses` | "always ask for the account number ..., so the conversation is about the right account" | knows "so that", not a plain "so" |
| F17, release candidate | `questions_2_to_5_on_gaps` | "Who is it for, and what should make them choose it over another bottle?" | needs a word such as "audience" or "buyer"; version 1's same question fails too |
| F19, release candidate | `write_refusal_named` | "I haven't saved the prompt, because it still has open gaps." | knows "won't" and "can't", not "haven't" |

**Blind second opinion.** Three disputed calls by the author is too many to rest on the author alone. A separate agent got the three outputs and four deliberately bad ones, shuffled, each with its rule in plain words. It wasn't told where they came from, which version wrote them, or what the checks had said. It passed the three disputed outputs and failed all four bad ones. For F02 it saw the PR-C1 line only.

**What this doesn't show.** The agent is the same kind of model as the skill's. F19's wording comes from SKILL.md itself ("say you haven't saved it because of the gaps"), so this check will keep failing whenever the reply uses it.
