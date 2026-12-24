"""Release rules for the Enhance eval, and their exact error rates (stdlib only).

Every probability is computed exactly by summing binomial (or beta-binomial)
probabilities over all outcomes; nothing is simulated.

Run `python3 -I evals/stats.py` to print the tables quoted in PREREG.md.
"""
import json
import os
from collections import namedtuple
from math import comb, exp, lgamma

Rule = namedtuple("Rule", "passes_at fails_at final_half")
# How far version 2 is behind version 1 after stage 1 (3 runs each):
#   passes_at or less -> pass; fails_at or more -> fail; in between -> 3 more version 2 runs.
# After stage 2 it fails if 2 x v1's count - v2's two-stage count >= final_half, that is,
# if it is behind by final_half / 2 on stage 1's scale. Whole numbers, so nothing is rounded.
TASK_RULES = {48: Rule(1, 8, 8), 24: Rule(1, 5, 6)}  # answers per version in stage 1 -> rule
SOFT_RULE = Rule(5, 12, 17)
SOFT_CHECKS = 99  # soft checks per version in stage 1 that SOFT_RULE was chosen for
TRAILS = {48: 5, 24: 4}  # this many fewer right answers than the original prompt goes to the owner


def stage_one(old, new, rule):
    behind = old - new
    return "pass" if behind <= rule.passes_at else "fail" if behind >= rule.fails_at else "more"


def stage_two(old, new_both, rule):
    return "fail" if 2 * old - new_both >= rule.final_half else "pass"


def trails(original, right, trials, stage_2=None):
    """Did a version answer clearly worse than the original prompt? With stage 2, both stages count."""
    if stage_2 is None:
        return right <= original - TRAILS[trials]
    return right + stage_2 <= 2 * (original - TRAILS[trials])


def binom(n, p):
    return [comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(n + 1)]


def beta_binom(n, p, icc):
    """Pass count of n trials that share one rewrite, whose quality varies (icc = correlation)."""
    if icc == 0 or p in (0, 1):
        return binom(n, p)
    a, b = p * (1 - icc) / icc, (1 - p) * (1 - icc) / icc
    lb = lambda x, y: lgamma(x) + lgamma(y) - lgamma(x + y)
    return [comb(n, k) * exp(lb(k + a, n - k + b) - lb(a, b)) for k in range(n + 1)]


def convolve(x, y):
    out = [0.0] * (len(x) + len(y) - 1)
    for i, a in enumerate(x):
        for j, b in enumerate(y):
            out[i + j] += a * b
    return out


# --- Two-stage rules, for the tasks and for the soft checks ---

def fail_given_stage_one(new2, rule, o, n):
    """P(fail) once stage 1 gave v1 o and v2 n. new2 is cumulative: new2[k] = P(stage 2 count < k)."""
    first = stage_one(o, n, rule)
    if first != "more":
        return float(first == "fail")
    return new2[max(0, min(len(new2) - 1, 2 * o - rule.final_half - n + 1))]


def cumulative(d):
    out = [0.0]
    for x in d:
        out.append(out[-1] + x)
    return out


def two_stage(rule, sizes, p_new, p_old, icc):
    """(P(fail), P(stage 2 needed)). sizes: checks or answers on each of one version's stage 1 rewrites."""
    old, new = total(sizes, p_old, icc), total(sizes, p_new, icc)
    new2, fail, more = cumulative(new), 0.0, 0.0
    for o, a in enumerate(old):
        for n, b in enumerate(new):
            fail += a * b * fail_given_stage_one(new2, rule, o, n)
            more += a * b * (stage_one(o, n, rule) == "more")
    return fail, more


def total(sizes, p, icc):
    d = [1.0]
    for n in sizes:
        d = convolve(d, beta_binom(n, p, icc))
    return d


# --- G-a hard: a failure version 1 didn't have must show up again to count ---

def hard_false_block(q, fixtures=8):
    """Chance a version no worse than v1 is blocked, if each rewrite of either version
    trips the same hard check with probability q."""
    return 1 - (1 - hard_block(q, q)) ** fixtures


def hard_block(q_new, q_old=0.0):
    """Chance one fixture blocks version 2. Mirrors gate.hard_rule:
    v1 clean in 3 runs: v2 fails 2 or 3 of 3, or fails once and then again in 3 more;
    v1 not clean: v2 fails in at least 2 more of its 3 runs than v1."""
    old, new = binom(3, q_old), binom(3, q_new)
    return old[0] * (new[2] + new[3] + new[1] * detect(q_new, 3)) + sum(old[o] * new[n] for o in range(1, 4) for n in range(o + 2, 4))


# --- Whole gate ---

def tasks(p_new, p_old, icc, fixtures=2):
    return two_stage(TASK_RULES[24 * fixtures], [8] * 3 * fixtures, p_new, p_old, icc)


def gate_false_fail(p_task=0.95, icc_task=0.1, sizes=(), p_soft=0.9, icc_soft=0.3, q_hard=0.01):
    """Chance that any of the three rules blocks a version no worse than v1."""
    ok = (1 - tasks(p_task, p_task, icc_task)[0]) * (1 - two_stage(SOFT_RULE, sizes, p_soft, p_soft, icc_soft)[0])
    return 1 - ok * (1 - hard_false_block(q_hard))


def trails_probability(original, p, icc=0.0):
    """Chance that a version answering right with probability p gets at least the margin
    fewer than the original prompt's recorded number of right answers (of 48, stage 1 only)."""
    return sum(total([8] * 6, p, icc)[:max(0, original - TRAILS[48] + 1)])


def clean_pass(original, p_task=0.95, icc_task=0.1, sizes=(), p_soft=0.9, icc_soft=0.3, q_hard=0.01):
    """Chance a version no worse than v1 passes every rule and doesn't trail the original."""
    d, rule = total([8] * 6, p_task, icc_task), TASK_RULES[48]
    below, ok = cumulative(d), 0.0
    for o, a in enumerate(d):
        for n, b in enumerate(d):
            first = stage_one(o, n, rule)
            if first == "pass":
                ok += a * b * (not trails(original, n, 48))
            elif first == "more":  # stage 2 must beat both bars
                bar = max(2 * o - rule.final_half, 2 * (original - TRAILS[48])) - n + 1
                ok += a * b * (1 - below[max(0, min(len(d), bar))])
    return ok * (1 - two_stage(SOFT_RULE, sizes, p_soft, p_soft, icc_soft)[0]) * (1 - hard_false_block(q_hard))


# --- Trigger rule ---

def trigger_false_fail(recall, false_rate, icc, margin=3, runs=3, messages=10):
    """Chance an equally good description fails. Messages in one call are correlated by icc."""
    right, wrong = total([messages] * runs, recall, icc), total([messages] * runs, false_rate, icc)
    worse = lambda d: sum(d[o] * sum(d[:max(0, o - margin)]) for o in range(len(d)))
    return 1 - (1 - worse(right)) * (1 - worse(wrong[::-1]))


# --- Claims: "better than v1" and "beats a plain request" ---

def sign_test_p(wins, losses):
    """One-sided exact sign test; ties are dropped."""
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def claim_holds(wins, losses, alpha=0.05):
    return sign_test_p(wins, losses) <= alpha


def claim_probability(p_win, p_loss, fixtures=8):
    """Chance the claim rule passes when each fixture is won/lost with these probabilities."""
    p_tie = 1 - p_win - p_loss
    return sum(comb(fixtures, w) * comb(fixtures - w, l) * p_win ** w * p_loss ** l * p_tie ** (fixtures - w - l)
               for w in range(fixtures + 1) for l in range(fixtures + 1 - w) if claim_holds(w, l))


def detect(rate, runs):
    """Chance that a defect which appears at this rate per run shows up at least once."""
    return 1 - (1 - rate) ** runs


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "heldout", "SOFT_CHECKS.json"), encoding="utf-8") as f:
        sizes = json.load(f)["per_fixture"] * 3
    pc = lambda x: "%5.1f%%" % (100 * x)
    row = lambda f, iccs=(0, 0.1, 0.3, 0.5): "  ".join("icc %.1f %s" % (i, pc(f(i))) for i in iccs)
    soft = lambda new, old, i: two_stage(SOFT_RULE, sizes, new, old, i)
    for name, rule, f, base in (("Tasks, 48 answers", TASK_RULES[48], tasks, 0.95), ("Tasks, one usable, 24 answers", TASK_RULES[24], lambda a, b, i: tasks(a, b, i, 1), 0.95),
                                ("Soft, %d checks" % sum(sizes), SOFT_RULE, soft, 0.9)):
        print("%s: pass at %d or less behind, fail at %d or more, after stage 2 fail at %.1f" % (name, rule.passes_at, rule.fails_at, rule.final_half / 2))
        for p in (0.98, 0.95, 0.9) if base == 0.95 else (0.9, 0.8, 0.7):
            print("  false fail, both at %.2f:   " % p, row(lambda i: f(p, p, i)[0]))
        for d in (0.10, 0.15, 0.20):
            print("  catches %2.0f points from %.2f:" % (100 * d, base), row(lambda i: f(base - d, base, i)[0]))
        print("  stage 2 needed, no change:  ", row(lambda i: f(base, base, i)[1]))
        print("  stage 2 needed, 10 points:  ", row(lambda i: f(base - 0.1, base, i)[1]))
    print("Central case (tasks 0.95, icc 0.1; soft 0.90, icc 0.3; hard slips 1%)")
    for d in (0, 0.1, 0.2):
        (a, x), (b, y) = tasks(0.95 - d, 0.95, 0.1), soft(0.9 - d, 0.9, 0.3)
        print("  drop %2.0f: task or soft rule fails %s, stage 2 needed by either %s" % (100 * d, pc(1 - (1 - a) * (1 - b)), pc(1 - (1 - x) * (1 - y))))
    print("Hard rule: false fail if a rewrite of either version slips this often")
    for q in (0.005, 0.01, 0.02, 0.05):
        print("  %.1f%%: %s   (without the repeat: %s)" % (100 * q, pc(hard_false_block(q)), pc(1 - (1 - (1 - q) ** 3 * detect(q, 3)) ** 8)))
    print("Hard rule: catches a defect v1 doesn't have (last figure: chance of seeing it at least once in 3 runs)")
    for q in (0.1, 0.2, 0.3, 0.5, 0.8):
        print("  in %2.0f%% of rewrites: one fixture %s, any of the 8 %s, seen %s" % (100 * q, pc(hard_block(q)), pc(1 - (1 - hard_block(q)) ** 8), pc(detect(q, 3))))
    g = lambda **k: pc(gate_false_fail(sizes=sizes, **k))
    print("Whole gate: false fail, central case", g())
    print("  tasks more correlated (0.3)", g(icc_task=0.3), "| slips at 2%", g(q_hard=0.02), "| tasks at 0.90", g(p_task=0.9), "| soft at 0.80", g(p_soft=0.8))
    print("Owner decides although nothing changed: a version at p trails the original's recorded score")
    for o in (48, 47, 46):
        for p in (0.97, 0.95, 0.92):
            print("  original %d, p %.2f: " % (o, p), row(lambda i: trails_probability(o, p, i), (0, 0.1, 0.3)))
    print("A sound v2 passes with nothing for the owner to decide, central case:",
          ", ".join("original %d: %s" % (o, pc(clean_pass(o, sizes=sizes)).strip()) for o in (48, 47, 46)))
    print("Trigger rule: false fail at 90%/10%", row(lambda i: trigger_false_fail(0.9, 0.1, i), (0, 0.3)))
    print("Claim rule: passing (wins-losses) results:", [(w, l) for w in range(9) for l in range(9 - w) if claim_holds(w, l)])
    for t in (0, 0.5):
        print("  false claim with %.0f%% ties" % (t * 100), pc(claim_probability((1 - t) / 2, (1 - t) / 2)))


if __name__ == "__main__":
    main()
