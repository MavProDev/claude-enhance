"""Release rules for the Enhance eval, and their exact error rates (stdlib only).

Every probability is computed exactly by summing binomial (or beta-binomial)
probabilities over all outcomes; nothing is simulated.

Run `python3 -I evals/stats.py` to print the tables quoted in PREREG.md.
"""
import json
import os
from math import comb, exp, lgamma

GB_MARGIN = {48: 5, 24: 4}  # trials per arm -> margin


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


def clustered(rewrites, per_rewrite, p, icc=0.0):
    out = [1.0]
    for _ in range(rewrites):
        out = convolve(out, beta_binom(per_rewrite, p, icc))
    return out


# --- G-a: hard assertions and soft assertions on the held-out set ---

def ga_soft_fails(old, new, margin):
    return old - new > margin


SOFT_ICC = 0.3  # checks on one rewrite tend to pass or fail together
SOFT_RATE = 0.9  # assumed pass rate; a lower true rate gives more false alarms, not fewer catches


def soft_total(sizes, p, icc):
    d = [1.0]
    for n in sizes:
        d = convolve(d, beta_binom(n, p, icc))
    return d


def soft_fail_probability(sizes, p_new, p_old, margin, icc=SOFT_ICC):
    old, new = soft_total(sizes, p_old, icc), soft_total(sizes, p_new, icc)
    return sum(old[o] * sum(new[:max(0, o - margin)]) for o in range(len(old)))


def soft_margin(sizes, p, icc=SOFT_ICC, alpha=0.05):
    """Smallest margin whose no-change false-fail rate is at most alpha.

    sizes: the number of soft checks on each of one version's rewrites.
    """
    m = 0
    while soft_fail_probability(sizes, p, p, m, icc) > alpha:
        m += 1
    return m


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


# --- G-b: downstream passes on the held-out task fixtures, version 2 against version 1 ---

def gb_fails(new, old, trials):
    return new <= old - GB_MARGIN[trials]


def gb_fail_probability(p_new, p_old, icc=0.0, fixtures=2, runs=3, inputs=8, tries=1):
    m = GB_MARGIN[fixtures * runs * inputs]
    new = clustered(fixtures * runs, inputs, p_new, icc)
    old = clustered(fixtures * runs, inputs, p_old, icc)
    # Every try is judged against the same v1 answers, so sum over those first.
    return sum(p * sum(new[:max(0, o - m + 1)]) ** tries for o, p in enumerate(old))


def gate_false_fail(p_task=0.95, icc_task=0.1, sizes=(), p_soft=0.9, soft_m=0, q_hard=0.01):
    """Chance that any of the three rules blocks a version no worse than v1."""
    ok = (1 - gb_fail_probability(p_task, p_task, icc_task)) * (1 - soft_fail_probability(sizes, p_soft, p_soft, soft_m))
    return 1 - ok * (1 - hard_false_block(q_hard))


def trails_probability(original, p, icc=0.0):
    """Chance that a version answering right with probability p gets at least the margin
    fewer than the original prompt's recorded number of right answers (of 48)."""
    return sum(clustered(6, 8, p, icc)[:max(0, original - GB_MARGIN[48] + 1)])


def clean_pass(original, p_task=0.95, icc_task=0.1, sizes=(), p_soft=0.9, soft_m=0, q_hard=0.01):
    """Chance a version no worse than v1 passes every rule and doesn't trail the original."""
    d, m = clustered(6, 8, p_task, icc_task), GB_MARGIN[48]
    tasks = sum(p * sum(d[max(0, o - m + 1, original - m + 1):]) for o, p in enumerate(d))
    return tasks * (1 - soft_fail_probability(sizes, p_soft, p_soft, soft_m)) * (1 - hard_false_block(q_hard))


# --- Trigger rule ---

def trigger_false_fail(recall, false_rate, icc, margin=3, runs=3, messages=10):
    """Chance an equally good description fails. Messages in one call are correlated by icc."""
    right, wrong = clustered(runs, messages, recall, icc), clustered(runs, messages, false_rate, icc)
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
    with open(os.path.join(here, "heldout", "SOFT_MARGIN.json"), encoding="utf-8") as f:
        soft = json.load(f)
    sizes, m = soft["soft_checks_per_fixture"] * 3, soft["m"]
    pc = lambda x: "%5.1f%%" % (100 * x)
    row = lambda f, iccs=(0, 0.1, 0.3, 0.5): "  ".join("icc %.1f %s" % (i, pc(f(i))) for i in iccs)
    print("Task rule (48 answers, margin %d): false fail" % GB_MARGIN[48])
    for p in (0.98, 0.95, 0.9):
        print("  both at %.2f: " % p, row(lambda i: gb_fail_probability(p, p, i)))
    print("Task rule: catches a drop from 0.95")
    for d in (0.10, 0.15, 0.20):
        print("  %2.0f points:   " % (100 * d), row(lambda i: gb_fail_probability(0.95 - d, 0.95, i)))
    print("  20 points, if an unchanged v2 gets a second try:", row(lambda i: gb_fail_probability(0.75, 0.95, i, tries=2)))
    print("Task rule with one task (24 answers, margin %d)" % GB_MARGIN[24])
    print("  false fail:  ", row(lambda i: gb_fail_probability(0.95, 0.95, i, fixtures=1)))
    print("  20 points:   ", row(lambda i: gb_fail_probability(0.75, 0.95, i, fixtures=1)))
    print("Soft rule (%d checks, margin %d), v1 at 0.90" % (sum(sizes), m))
    print("  false fail:  ", row(lambda i: soft_fail_probability(sizes, 0.9, 0.9, m, i)), "| both at 0.70:", row(lambda i: soft_fail_probability(sizes, 0.7, 0.7, m, i), (0, 0.3)))
    for d in (0.10, 0.15, 0.20):
        print("  %2.0f points:   " % (100 * d), row(lambda i: soft_fail_probability(sizes, 0.9 - d, 0.9, m, i)))
    print("Hard rule: false fail if a rewrite of either version slips this often")
    for q in (0.005, 0.01, 0.02, 0.05):
        print("  %.1f%%: %s   (without the repeat: %s)" % (100 * q, pc(hard_false_block(q)), pc(1 - (1 - (1 - q) ** 3 * detect(q, 3)) ** 8)))
    print("Hard rule: catches a defect v1 doesn't have (last figure: chance of seeing it at least once in 3 runs)")
    for q in (0.1, 0.2, 0.3, 0.5, 0.8):
        print("  in %2.0f%% of rewrites: one fixture %s, any of the 8 %s, seen %s" % (100 * q, pc(hard_block(q)), pc(1 - (1 - hard_block(q)) ** 8), pc(detect(q, 3))))
    print("Whole gate: false fail, central case", pc(gate_false_fail(sizes=sizes, soft_m=m)))
    print("  tasks more correlated (0.3)", pc(gate_false_fail(icc_task=0.3, sizes=sizes, soft_m=m)), "| slips at 2%", pc(gate_false_fail(q_hard=0.02, sizes=sizes, soft_m=m)),
          "| tasks at 0.90", pc(gate_false_fail(p_task=0.9, sizes=sizes, soft_m=m)))
    print("Owner decides although nothing changed: a version at p trails the original's recorded score")
    for o in (48, 47, 46):
        for p in (0.97, 0.95, 0.92):
            print("  original %d, p %.2f: " % (o, p), row(lambda i: trails_probability(o, p, i), (0, 0.1, 0.3)))
    print("A sound v2 passes with nothing for the owner to decide, central case:",
          ", ".join("original %d: %s" % (o, pc(clean_pass(o, sizes=sizes, soft_m=m)).strip()) for o in (48, 47, 46)))
    print("Trigger rule: false fail at 90%/10%", row(lambda i: trigger_false_fail(0.9, 0.1, i), (0, 0.3)))
    print("Claim rule: passing (wins-losses) results:", [(w, l) for w in range(9) for l in range(9 - w) if claim_holds(w, l)])
    for t in (0, 0.5):
        print("  false claim with %.0f%% ties" % (t * 100), pc(claim_probability((1 - t) / 2, (1 - t) / 2)))
    for w, l in ((0.7, 0.1), (0.8, 0.1), (0.9, 0.05)):
        print("  power, win %.0f%% loss %.0f%%" % (w * 100, l * 100), pc(claim_probability(w, l)))


if __name__ == "__main__":
    main()
