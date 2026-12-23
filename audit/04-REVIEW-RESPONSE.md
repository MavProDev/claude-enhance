# 04 — Response to independent review (27 findings)

I re-fetched every new source the review cited and checked each quoted line before applying anything (see 02-RESEARCH §1 for URLs, fetched 2026-12-23). Where the verifier narrowed a finding, I followed the verifier. I rejected no finding outright. Two are partly conditional on an owner decision; those are marked.

| ID | Verdict | Where applied |
|---|---|---|
| A1 | Applied (severity Med, per verifier) | 01-AUDIT A1. Plan §0: stays model-invocable, with a non-interactive fallback (state assumptions, continue). PR-C3 fixes the L27/L48 contradiction. Fixture F18. Owner decision D1. |
| A2 | Applied (High) | 01-AUDIT A2. PR-C2 adds a byte-for-byte preservation rule. Fixtures F05, F06, F13 plus a preservation assertion. I also found a related self-hazard, **H1**: SKILL.md text that *mentions* these tokens would itself be executed or substituted. Plan §0 rule plus a `skill` check. |
| A3 | Applied | 01-AUDIT A3. PR-C3: classify by filename and location, confirm when ambiguous, inline text stays text. Fixtures F11, F12, F13, F16. |
| A4 | Applied (my earlier "fine" was wrong) | 01-AUDIT A4, Q1 and §5 corrected. PR-B rewrites the description in third person. Third-person check tightened (R10). Trigger eval §3.5. |
| A5 | Applied | 01-AUDIT A5. PR-C3 rubric: Structure scores organization whatever the markup; anchors at 2/5/8; "XML" removed from Claude-fit. |
| A6 | Applied | 01-AUDIT A6. PR-C2 adds the hard limits when rewriting a SKILL.md. The `skill` check covers the same rules for our own file. |
| A9 | Applied | 01-AUDIT A9. PR-C3: name the picked text and confirm it, or ask. Fixture F14. |
| P1 | Applied | Plan §1: checks split into `skill` and `readme` jobs, with expected status per PR. The README URL and stage names move into PR-B, so PR-B onward can be honestly green. |
| P2 | Applied | Plan §1: the source marker is an inline primary URL (platform.claude.com / code.claude.com). Weights table fenced by an HTML comment and exempt. Unit fixtures prove the weights pass and that `\$1` passes / `$1` fails. Primary URLs are now allowed in the SKILL body (the 30% line and the model-guide link). |
| P3 | Applied | Plan §3.1/§3.3: 8 code-gradable task fixtures × 8 inputs. Each is run as the original, a no-skill baseline, the old-skill rewrite and the new-skill rewrite. |
| P4 | Applied; human tier = owner decision D2 | Plan §3: 26 fixtures, stratified held-out set of 6 (seeded), 3 runs per cell with mean ± range. The judge runs in both orders with an anchored rubric, markers stripped, and is validated before use. Sign-test thresholds computed (15/20, 18/26, 22/32). Failure rule §3.7: never tune on held-out. |
| P5 | Applied | Plan §3.1: added an already-strong prompt (F07, minimal diff), long-context (F08), tool-using agent (T8), example-needing format (T7), file-path and no-arg inputs (F16, F14), G2/G3 (F15), a real two-turn ASK (F17), F04 with an ideal description over 250 chars, and length-ratio assertions. "Intent" moved to the judged tier. All committed in PR-A before any SKILL.md change. |
| P6 | Applied | 01-AUDIT P6. PR-B done-criteria. The `skill` check bans the listed superlatives. The description change is treated as trigger-affecting (§3.5). |
| P7 | Applied (option 1: keep the implicit append) | Plan §0: no explicit `$ARGUMENTS` placeholder. The skill relies on the documented `ARGUMENTS:` append ([CC-SKILLS] L701), and the H1 check forbids unescaped placeholders. |
| P8 | Applied | PR-D: optional verify step (fresh subagents run the original vs the enhanced prompt on the Test-it inputs). §3.5: description trigger eval. PR-C3: G12, structured question tool with fallback. PR-C3: file write-back only after an approved diff. PR-E: `metadata.version` plus CHANGELOG. Dropped, with reasons: multi-file split (needs a CLI change); an always-on hook layer (different product). |
| P9 | Applied | Plan §0: integration branch `next`, a single gated release PR, SHA recorded, rollback by revert. C split into C1/C2/C3, each with a per-PR dev ablation run. |
| P10 | Applied | Plan §3.6: 5× scoring, SD, after>before rate including F07, and a rule for keeping the decimal. "Non-trivial" defined in PR-D. |
| P12 | Applied | G5 now cites [JAILBREAKS] L77-95 and [PE-SONNET-5-6] L240 (01-AUDIT G5, 02-RESEARCH §3). |
| R1 | Applied | G1 re-cited to [CC-BEST] L625 and [SC] L139. The [PE-BEST] lines are marked model-scoped (Opus 4.5/4.6). "If in doubt" is only cited as model-scoped. |
| R2 | Applied | 02-RESEARCH §3 untrusted input. PR-C2 G5 guidance: policy line, `tool_result`/JSON for API apps, tags as the lighter option. Fixture F09 assertion (not obeyed + policy line), plus task T4 canary. |
| R3 | Applied | 02-RESEARCH §3b ([CC-BEST] L75, L102, L117, L235, L629). Nudges re-rated in §4 and the audit's "strong" list. PR-C1 adds Claude Code guidance. F11 assertion: gains a runnable check. |
| R4 | Applied | 02-RESEARCH §3 model-scoped points plus the generic never/always rule. 01-AUDIT R4. PR-C1. |
| R5 | Applied | 02-RESEARCH §5: five comparables read as text (claude-md-improver, skill-development, severity1, ECC prompt-optimizer, samhvw8 prompt-enhancer). The differentiator was re-checked against them. Adopted: per-change diff plus approval. |
| R7 | Applied | 02-RESEARCH §2 listing budget. `skill` check soft target ≤400 chars. |
| R8 | Applied | 02-RESEARCH §2. `skill` check: no `<`/`>` in the description, no reserved words or XML in the name. PR-C2 skill-file mode sentence. |
| R10 | Applied | Plan §1: the third-person check rejects a bare imperative first word (allow-list of third-person forms). Fail fixture: the current "Transform any prompt…". |
| R12 | Applied | Plan §3: more code-graded volume (64 task inputs). The judge is validated before reliance, otherwise informational ([DEVELOP-TESTS] L135, L3655). |

Additions not requested by the reviewers:
- **H1** (SKILL.md self-execution/substitution hazard), with its source lines and check.
- **Cost estimate** for the full gate (D3).
