# 04 — Response to independent reviews (five rounds)

Each round uses its own ID set:

| Round | IDs |
|---|---|
| 1 | A/P/R |
| 2 | R2-* |
| 3 | R3-* |
| 4 | B/S/M/U/E/X |
| 5 | K/C/G/R |

Superseded notes name the round that superseded the row.

## Round 1 (27 findings)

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
| P1 | Applied | Plan §1: checks split into `skill` and `readme` jobs, with expected status per PR. The README URL and stage names move into PR-B, so PR-B onward can be honestly green. *Superseded (round 4): README URL moved to PR-0 (R2-11, R3-4, X7).* |
| P2 | Applied | Plan §1: the source marker is an inline primary URL (platform.claude.com / code.claude.com). Weights table fenced by an HTML comment and exempt. Unit fixtures prove the weights pass and that `\$1` passes / `$1` fails. Primary URLs are now allowed in the SKILL body (the 30% line and the model-guide link). |
| P3 | Applied | Plan §3.1/§3.3: 8 code-gradable task fixtures × 8 inputs. Each is run as the original, a no-skill baseline, the old-skill rewrite and the new-skill rewrite. *Superseded (round 4): task fixtures are T1, T3, T4, T6, T7, T8 (§3.1); no no-skill baseline on dev, only on held-out.* |
| P4 | Applied; human tier = owner decision D2 | Plan §3: 26 fixtures, stratified held-out set of 6 (seeded), 3 runs per cell with mean ± range. The judge runs in both orders with an anchored rubric, markers stripped, and is validated before use. Sign-test thresholds computed (15/20, 18/26, 22/32). Failure rule §3.7: never tune on held-out. *Superseded (rounds 2 and 5): held-out is a sealed, separately authored set of 8 (R2-6); claim thresholds per R2-8; no judge (round 5, ruling 6).* |
| P5 | Applied | Plan §3.1: added an already-strong prompt (F07, minimal diff), long-context (F08), tool-using agent (T8), example-needing format (T7), file-path and no-arg inputs (F16, F14), G2/G3 (F15), a real two-turn ASK (F17), F04 with an ideal description over 250 chars, and length-ratio assertions. "Intent" moved to the judged tier. All committed in PR-A before any SKILL.md change. |
| P6 | Applied | 01-AUDIT P6. PR-B done-criteria. The `skill` check bans the listed superlatives. The description change is treated as trigger-affecting (§3.5). |
| P7 | Applied (option 1: keep the implicit append) | Plan §0: no explicit `$ARGUMENTS` placeholder. The skill relies on the documented `ARGUMENTS:` append ([CC-SKILLS] L701), and the H1 check forbids unescaped placeholders. |
| P8 | Applied | PR-D: optional verify step (fresh subagents run the original vs the enhanced prompt on the Test-it inputs). §3.5: description trigger eval. PR-C3: G12, structured question tool with fallback. PR-C3: file write-back only after an approved diff. PR-E: `metadata.version` plus CHANGELOG. Dropped, with reasons: multi-file split (needs a CLI change); an always-on hook layer (different product). |
| P9 | Applied | Plan §0: integration branch `next`, a single gated release PR, SHA recorded, rollback by revert. C split into C1/C2/C3, each with a per-PR dev ablation run. |
| P10 | Applied | Plan §3.6: 5× scoring, SD, after>before rate including F07, and a rule for keeping the decimal. "Non-trivial" defined in PR-D. *Superseded (round 4): decimal dropped by default; no self-score calls (M2, E12, X2).* |
| P12 | Applied | G5 now cites [JAILBREAKS] L77-95 and [PE-MG3] L240 (01-AUDIT G5, 02-RESEARCH §3). |
| R1 | Applied | G1 re-cited to [CC-BEST] L625 and [SC] L139. The [PE-BEST] lines are marked model-scoped. "If in doubt" is only cited as model-scoped. |
| R2 | Applied | 02-RESEARCH §3 untrusted input. PR-C2 G5 guidance: policy line, `tool_result`/JSON for API apps, tags as the lighter option. Fixture F09 assertion (not obeyed + policy line), plus task T4 canary. |
| R3 | Applied | 02-RESEARCH §3b ([CC-BEST] L75, L102, L117, L235, L629). Nudges re-rated in §4 and the audit's "strong" list. PR-C1 adds Claude Code guidance. F11 assertion: gains a runnable check. |
| R4 | Applied | 02-RESEARCH §3 model-scoped points plus the generic never/always rule. 01-AUDIT R4. PR-C1. |
| R5 | Applied | 02-RESEARCH §5: five comparables read as text (claude-md-improver, skill-development, severity1, ECC prompt-optimizer, samhvw8 prompt-enhancer). The differentiator was re-checked against them. Adopted: per-change diff plus approval. |
| R7 | Applied | 02-RESEARCH §2 listing budget. `skill` check soft target ≤400 chars. |
| R8 | Applied | 02-RESEARCH §2. `skill` check: no `<`/`>` in the description, no reserved words or XML in the name. PR-C2 skill-file mode sentence. |
| R10 | Applied | Plan §1: the third-person check rejects a bare imperative first word (allow-list of third-person forms). Fail fixture: the current "Transform any prompt…". |
| R12 | Applied | Plan §3: more code-graded volume (64 task inputs). The judge is validated before reliance, otherwise informational ([DEVELOP-TESTS] L135, L3655). *Superseded (round 5): no judge (ruling 6).* |

Additions not requested by the reviewers:
- **H1** (SKILL.md self-execution/substitution hazard), with its source lines and check.
- **Cost estimate** for the full gate (D3).

## Round 2 (12 items, numbered in the order the review listed them)

| ID | Review item | Verdict | Where applied (03-PLAN) |
|---|---|---|---|
| R2-1 | A1/A9: F18 untestable; fallback clashes with "confirm"/write-back | Applied | §0 **No-answer rule**: one rule for questions, ambiguous input, no-arg pick, verify and write-back. Under it: never write, never verify, state assumptions, name the pick, deliver. F18 gets distinct framing and no turn 2 (§3.3). PR-C3 done #3 now asserts F18 vs F17. |
| R2-2 | P4(e): gap markers and fence lengths reveal the version | Applied | §3.4(iii): only the prompt is kept and the outer fence removed; all gap markers become `[[GAP: X]]`; inner fences become three backticks. The human tier uses the same normalization. |
| R2-3 | P4(b)/P9: 1 run per PR vs 2/3–3/3 criteria | Applied | §2 intro: 3 runs per cell for fixtures named in the PR's criteria, 1-run screen elsewhere, and a screen failure is re-run to 3 before it counts. Cost in §3.8 updated. |
| R2-4 | P2: expected-red list incomplete; no PR adds the weights fence | Applied | §1 expected status lists SKILL.md:101, :107, :119, :195 and weight rows :58-63. PR-B adds the `<!-- weights -->` fence and the inline URL on the 30% line. |
| R2-5 | ASK stage missing from the harness; old/new run under different conditions | Applied | §3.3 ASK protocol: the same two-turn mechanism and the same `answers.md` for old, new and baseline. No deliverable after turn 2 = hard failure. F17 asserts on turn-1 questions; F18 is the only differently framed fixture. |
| R2-6 | Held-out draw collides with fixtures named in PR criteria; "stratified" undefined | Applied (different fix) | §3.2: the held-out set is **not drawn** from dev. A separate subagent authors 8 new fixtures in PR-A, one per named category (stratified = exactly one per category). They're sealed with a SHA-256 manifest, and I don't open them. This removes the collision and keeps me blind to the contents. |
| R2-7 | Failure rule reads held-out results | Applied | §3.7 failure rule: the held-out runner returns only a gate-level summary and category label. Diagnosis happens on dev, writing a new dev fixture from the category spec if needed. One held-out re-run at most. |
| R2-8 | Pooled dev inputs plus nested inputs break the sign test's independence | Applied | §3.7: the claim uses held-out fixtures only, each aggregated over inputs and runs to one paired outcome. Effective n = 8; the required wins are listed (7/8, 6/6, 5/5). G-b also held-out only; dev is descriptive. Limits in §3.9. |
| R2-9 | Verify step could run agentic prompts | Applied | PR-D: verify only for text-in/text-out prompts, refused for skill/agent/command/CLAUDE.md files and any prompt naming tools, files, commands, URLs or actions. Needs an explicit yes; never under the no-answer rule; subagents are told to reply with text only. Tests: tool-call count 0 shown; refusal 3/3 on F11, F05, T8. The residual risk (instruction, not enforcement) is stated in README, SKILL.md and §3.9. |
| R2-10 | Judge validation checks only order consistency | **Rejected: already present** | Rev 2 §3.4(iii) already required "on task fixtures the judge's pick agrees with the downstream winner in ≥ 70% of non-tied cases". Rev 3 makes it explicit that both conditions are required and that the winner is code-graded; otherwise the judge is informational. *Superseded (round 5): no judge at all (ruling 6).* |
| R2-11 | README 404 stays until the gate passes | Applied | §2 **PR-0**: one-line README URL fix as a draft PR straight to `master`, opened right after approval. Owner decision D5. |
| R2-12 | Who "the orchestrator" is | Applied | Plan header and failure rule: the orchestrating session that started this one. |

## Round 3

| ID | Review item | Verdict | Where applied (03-PLAN) |
|---|---|---|---|
| R3-1 | Judge agreement ≥70% has no minimum count | Applied | §3.4(iii): ≥15 non-tied cases are required, otherwise the judge is informational. By chance alone, a coin-flip judge passes 19% of the time at n=5 and 6% at n=15 (computed). |
| R3-2 | Hash doesn't prove "unread"; held-out exposed in tree/PR; no grader sanity check | Applied | §3.2 Storage: an orphan branch `heldout-sealed` that I never check out; only the manifest is committed. The note says plainly that the hash proves the files are unchanged, not unread. Blind sanity run (discrimination vs a degraded control, reference good/bad outputs, constant-assertion report), counts only, before the gate. |
| R3-3 | F18 announces that no user can reply | Applied | §3.3: an ordinary model-invoked transcript; the runner just never replies. The skill's rule is keyed on Claude having invoked it mid-task. |
| R3-4 | Job statuses "on master" (no CI); PR-B repeats PR-0's README edit | Applied | §1: "on master" = script run locally and pasted into PR-A; PR-0 has no CI. PR-B no longer edits the URL; `next` merges `master` after PR-0. |
| R3-5 | Budget doesn't reconcile; batching breaks independence; PR-A/re-run unbudgeted; low power | Applied | §3.8 rewritten with counting rules and three options, every call counted: (a) ≈2,600 / 2,940 with a re-run, (b) ≈730 / 965, (c) ≈1,350 / 1,680, with the evidence and the claim each supports. Recommended: (c). Power stated: 7/8 at a true 0.8 win rate passes ≈50%. The held-out expansion lever is costed (D6). My (a) total is higher than the reviewer's 1,500–1,800 because I count every downstream input as its own call. *Superseded (round 5): budget recounted in plan §4, ≈1,741 with contingency (ruling 6).* |

## Round 4 (final audit of rev 4: 52 findings + X18)

Each finding was checked against the files and the live docs. sub-agents.md was fetched 2026-12-23: L313 omitClaudeMd, L454 AskUserQuestion filtered, L663 Skill tool, L1100 nesting depth. I reproduced U9's curl behaviour and recomputed E1 and E5 exactly. Rev 5 rewrites 03-PLAN around option (c). Overlapping findings are fixed once and cite every ID.

| ID | Verdict | Where (03-PLAN rev 5) |
|---|---|---|
| B1 | Applied | G6, G7, G8 and M1 in PR-C1 with done #2, #4, #6; G10 in PR-C2 done #5. The omission since rev 2 is recorded here: it was dropped when I restructured PR 3 into C1–C3 in 6507e5b, without a row. |
| B2 | Applied | §3.1: explicit (c) list of 22 rewrite + 6 task fixtures, adding F04, F08, F12, F16, F16b, F17b, F19, F20, T6, T7. §4 restated from it. |
| E1 | Applied | §3.6 G-b: pooled non-inferiority, ≥8 of 48 below old or original. Exact no-change false-fail 12%/9%/5%/1% at p=.5/.7/.8/.9; detects a 20-point drop 67–71%. Original runs 3×8. |
| X1 | Applied (orchestrator's option a) | §0: I merge PR-A…E into `next` after done-criteria plus green CI and report each merge. Every PR's base is `next`, opened after the previous one merged. I do the master→next merge. The owner merges PR-F. |
| S1 | Applied | 02-RESEARCH §5 first-party tools and differentiator rewritten; PR-C1 routing lines; §5 limit. |
| S2 | Applied | Post-gate commit: RESULTS.md, a README "Measured" block replacing :3, a check that the first claim links RESULTS; site and CLI wording go in the hand-off. |
| S3 | Applied | PR-C1 cut-first instruction-file mode with F11 line-count assertion; PR-C3 classifier adds rules, CLAUDE.local.md and AGENTS.md; F20 rules fixture. |
| M1 | Applied | PR-C1 (PE-BEST L39, L462); tier "implemented, not measured". |
| M2 | Applied | PR-D: whole numbers by default, no self-score calls; F07/F01 after>before read from regular runs. |
| M3 | Applied | PR-A: PREREG records D2 as dropped unless opted in before PR-A merges. |
| U1 | Applied | §0 interactive definition (latest user message asks to improve), plus F17b. |
| U2 | Applied | §0: the rule binds Enhance's own write and verify only, and it never blocks the outer task. F18 assertion rewritten. |
| U3 | Applied | PR-C3 write-back rules, with F16, F16b and F19 assertions (bytes, 0 writes, gap refusal, classified path). |
| U4 | Applied | Gap marker `[[GAP: …]]`; F06 `{{}}` set-equality; judge normalizes only skill-added markers. |
| U5 | Applied | PR-C2 never add, widen or remove permission and functional keys; key-set equality on F05, F12, F13, F20, H-R1 (hard). |
| U6 | Applied | §0: ask for a path for inline skill, command and agent files, or warn; README limit; owner action O2 for the append-path question. |
| U7 | Applied | PR-D: refusal rules on test inputs too, canary probes, inputs and run count shown before yes, label, done #4. Explore/Plan not used: they keep Bash and MCP (skeptic note), so the leaf agent types in §3.3 are used for evals and the instruction plus stated residual risk applies in user sessions. |
| U8 | Applied, with the skeptic's correction | §0 and PR-E upgrade section. The pin works by commit SHA without a tag (I fetched it with `curl -fsSL`, exit 0). The tag is optional owner action O1. |
| U9 | Applied | PR-0 uses `-fsSL`; the readme check enforces `-f`; PR-E adds a re-run note. |
| U10 | Applied | Same fix as B2. |
| U11 | Applied | Banned-word check exempts description trigger verbs; trigger eval has one query per old verb. |
| E2 | Applied; one part replaced | §3.3 leaf agents with omitClaudeMd and Skill/Agent/etc. disallowed; the runner keeps Agent; 0-Skill assertion. **Not applied as written:** "start in an empty directory outside any git repo". Subagent working directories can't be set per call, so I use per-run scratch dirs with before/after hashes, `git status` checks, and Read-only leaves instead. |
| E3 | Applied | §3.3 answers.md neutrality rule with grader cross-check; turn-2 rate reported; claim wording. The sensitivity arm wasn't chosen (budget). |
| E4 | Applied | §3.4 single extractor and inserter for all variants; slot-less insertion recorded as failure. |
| E5 | Applied | §3.6 G-a hard classes at zero tolerance; soft pooled with margin m fixed from the real count at ≤5% false-fail. |
| E6 | Applied | Same fix as B2. |
| E7 | Applied | §3.7 fix→evidence table with tiers; new code assertions for G3 and the A3 label. |
| E8 | Applied | §3.6 new vs baseline W/T/L rule, per-fixture margin, ties as ties, no significance wording. Judge for baseline not budgeted. |
| E9 | Applied | §3.2 discrimination on each task fixture plus headroom ≤20/24; failing fixtures excluded and reported. |
| E10 | Applied | §3.2 heldout commit SHA plus manifest; repair = new commit plus manifest with old and new hashes; authors return only hashes; scratch deleted. |
| E11 | Applied | §3.4 neutral and style tags; only neutral assertions count for claims; §5 limit. |
| E12 | Applied (by removal) | Self-score measurement dropped (M2), so there is no sequencing issue left. |
| E13 | Applied | §4 re-run path ≈528: new-only held-out 124 + fix-PR screen + final dev run. |
| E14 | Applied | §4 +5% contingency. |
| E15 | Applied | §3.5 frozen decoys and queries; description frozen after PR-B, else re-run from contingency. |
| E16 | Applied | §3.6 claims from the first held-out run only. *Superseded (round 5): D2 dropped (ruling 4); no human rating procedure.* |
| X2 | Applied (by removal) | Same as E12. |
| X3 | Applied | Same fix as B2. |
| X4 | Applied as narrowed by the skeptic | Refusal fixtures' turn 1 asks for verify; G12 marked "not measured" (§3.7, §5). |
| X5 | Applied | §3.3 paths-only delegation, results to disk, one-line replies, run ledger. |
| X6 | Applied | §3.3 per-run scratch dirs, before/after hashes, `git status --porcelain` after each batch, leaf-write type only for write fixtures. |
| X7 | Applied | §1 expected-status table includes the URL rule; PR-B depends on the PR-0 merge or carries the identical line. |
| X8 | Applied | §0 SKILL.md hash recorded and checked; only README, CHANGELOG and RESULTS change after the gate; merge commit for PR-F. |
| X9 | Applied | Rev 5 is written as (c) throughout; "old-skill reference run" renamed. |
| X10 | Applied | §1 word-boundary patterns; :165 in PR-B scope. |
| X11 | Applied | §3.2 plumbing commands and fetch refspec; public-branch limit. |
| X12 | Applied | PR-B claims.csv check and numeric "not worse"; keyword graders for F17/F17b, F09 and F11. |
| X13 | Applied | §3.2 constant-assertion check is a gate-time report; repair re-commits the manifest. |
| X14 | Applied | §0 marking rule ("Model-specific: see the guide") and the check pattern for family+version names. |
| X15 | Applied | §0 PR #1 retargeted to `next`. |
| X16 | Applied | §4 judge at 3 runs is explicit; re-run per E13. |
| X17 | Applied | Header updated; superseded notes on P1, P4, P10, R2-10. |
| X18 | Applied (leftover) | §3.2 nesting, verified at sub-agents.md L1100; smoke test in PR-A. |

Rejected outright: none. Narrowed: E2 (working directory) and U7 (Explore/Plan) as noted above.

## Round 5 (orchestrator re-check of rev 5 + owner rulings, 2026-12-23)

Relayed in message event `d08a3e6d-c16b-4f11-93a3-59ab6ba2f3bc`. Each ID is handled by a ruling or a grouped item from that message. "Where" points to 03-PLAN rev 6.

| ID | Group | Where (03-PLAN rev 6) |
|---|---|---|
| K1 | ruling 1 | §0 Branches and merges: PR-A merges red after orchestrator review; `next` red between A and B |
| K2 | ruling 2 | §0: PR #1 retargeted and merged into `next` before PR-A (squash proposed, enhance-D8) |
| K3 | S1 | §3.6 G-b exact joint table |
| K4 | S2 | §3.6 clustering: resampled margin from PR-A data, or keep 8 and state the limit |
| K5 | S3 | §3.6 failure rule: re-run reuses old/original samples; weak evidence stated |
| K6 | S1, S4 | §3.6 power qualified "uniform drop across both"; one-fixture rule |
| K7 | H1 | PR-A smoke (a): runner→leaf→SendMessage resume |
| K8 | H2 | §3.3 leaf allowlists, scratch dirs |
| K9 | H2 | §3.3 isolation, invalidation rules |
| K10 | H5 | §3.3 approval turn via `approve.md` |
| K11 | D-a | PR-C1 done 4 exemption via F02 metadata |
| K12 | D-b | PR-C1 done 2 tag-set subset; G10 keyword grader in PR-C2 done 5 |
| K13 | ruling 6 | §4 verify ≈30 in PR-D |
| C1 | H4 | §3.4 extractor anchored to the labelled block; "no prompt" definition; Test-it placement |
| C2 | D-c | PR-C2 functional-key list; `when_to_use` suggestion-only; done 6 |
| C3 | H5 | §3.3 approval turn |
| C4 | ruling 1 | §0 merge rule |
| C5 | H2 | §3.3 pinned skill copy in scratch, not repo |
| C6 | H6 | §3.3 `leaf-verify`; PR-A smoke (b) |
| C7 | H8 | PR-A smoke (c): config check + one baseline transcript |
| C8 | ruling 4 | D2 removed from §8; round-4 E16 row corrected below |
| C9 | S4 | §3.6 one-fixture rule (24 trials, margin 6) and the both-excluded rule |
| C10 | S5 | §3.6 G-a inequality "old − new > m"; m = 6 gives 3.5% |
| C11 | D-d | §3.7 G2 and A5 "implemented, not measured" |
| C12 | housekeeping | header round IDs; section references; S-a…S-c names |
| G1 | ruling 6 | §4 runner batch 7 and runners line; E15 conditional +63; contingency for repairs and screen re-runs only |
| G2 | ruling 6 | §4 real turn structure |
| G3 | ruling 6, H6 | §4 verify count; `leaf-verify` |
| G5 | H8 | PR-A smoke (c) |
| G6 | ruling 6 | §4 signed per-part table |
| G7 | ruling 6 | §4 downstream screens only in C2, C3, D |
| G8 | ruling 6 | §4 approval turns for F16, F16b, F19 |
| G9 | ruling 6 | judge dropped everywhere (§3.4, §4, §5) |
| R1 | ruling 3 | §0 drafts until criteria + CI met |
| R2 | ruling 1 | §0 |
| R3 | H1 | PR-A smoke (a) |
| R4 | H2 | §3.3 |
| R5 | H3 | §3.3 outputs: held-out rows never in repo; porcelain scoped |
| R6 | H6 | §3.3 verify fixtures |
| R7 | H5 | §3.3 `answers.md` never approves |
| R8 | H7 | §3.3 invocation presentation; §5 limit |
| R9 | ruling 6 | §3.6 per-PR dev-screen margins |
| R10 | CI | §1 CI triggers (PRs into master and next, push to next); README-claim rule activates when METHOD.md exists |
| R11 | ruling 7 | §0 model-name scope; whole-repo `models` job; audit/ scrubbed (per-model guide tags PE-MG1…3) |
| R12 | ruling 6 | §4 sanity original reused at the gate |
| R13 | S1, S5 | §3.6 tables and G-a example |
| R14 | ruling 5 | PR-C3 U6 behaviour, "implemented, not measured"; §5 limit |
| R15 | ruling 6, housekeeping | §3.6 screen margins defined on their own terms; §3.3/§5 references fixed |
| R16 | housekeeping | held-out repairs with `commit-tree -p` (fast-forward); O1, O2, D2 removed from §8; depth conditional kept |

Rejected: none.
