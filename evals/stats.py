"""Release rules for the Enhance eval, and their exact error rates (stdlib only).

Every probability is computed exactly by summing binomial (or beta-binomial)
probabilities over all outcomes; nothing is simulated.

Run `python3 -I evals/stats.py` to print the tables quoted in PREREG.md.
"""
from math import comb, exp, lgamma

GB_MARGIN = {48: 8, 24: 6}  # trials per arm -> margin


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


# --- G-b: downstream passes on the held-out task fixtures ---

def gb_fails(new, old, original, trials):
    m = GB_MARGIN[trials]
    return new <= old - m or new <= original - m


def gb_fail_probability(p_new, p_old, p_original, icc=0.0, fixtures=2, runs=3, inputs=8, tries=1):
    trials = fixtures * runs * inputs
    m = GB_MARGIN[trials]
    new = clustered(fixtures * runs, inputs, p_new, icc)
    old = clustered(fixtures * runs, inputs, p_old, icc)
    orig = binom(trials, p_original)  # the original prompt has no rewrite step, so no clustering
    ok = lambda d, k: sum(d[:min(len(d), k + m)])  # P(arm < k + m)
    if tries == 1:
        return sum(p * (1 - ok(old, k) * ok(orig, k)) for k, p in enumerate(new))
    # Two tries reuse the same v1 and original answers, so sum over those first.
    new_low = [sum(new[:max(0, r - m + 1)]) for r in range(trials + 1)]  # P(new <= rival - m)
    return sum(po * pg * new_low[max(o, g)] ** tries for o, po in enumerate(old) for g, pg in enumerate(orig))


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
    pc = lambda x: "%5.1f%%" % (100 * x)
    print("G-b false-fail (no change), by pass rate p and within-rewrite correlation")
    for p in (0.5, 0.6, 0.7, 0.8):
        print("  p=%.1f" % p, *("icc=%.1f %s" % (i, pc(gb_fail_probability(p, p, p, i))) for i in (0, 0.1, 0.3)))
    print("G-b power: old and original at p, new lower by the drop")
    for p in (0.6, 0.7, 0.8):
        for drop in (0.10, 0.20, 0.30):
            print("  p=%.1f drop=%.0f pts" % (p, drop * 100), *("icc=%.1f %s" % (i, pc(gb_fail_probability(p - drop, p, p, i))) for i in (0, 0.1, 0.3)))
    print("G-b: chance a 20-point drop from 70% is still blocked if the one re-run is used on an unchanged version")
    print("  ", *("icc=%.1f %s" % (i, pc(gb_fail_probability(0.5, 0.7, 0.7, i, tries=2))) for i in (0, 0.1, 0.3)))
    print("G-a hard: chance a sound version is blocked, if a good rewrite trips some check this often")
    for q in (0.005, 0.01, 0.02, 0.05):
        print("  %.1f%%:" % (q * 100), pc(detect(q, 24)))
    print("G-a soft: margin m (at most 5% false-fail at correlation 0.3), for 24 rewrites of 4 checks")
    for p in (0.8, 0.9, 0.95):
        print("  p=%.2f m=%d" % (p, soft_margin([4] * 24, p)))
    print("G-b with one task fixture (24 trials, margin 6): false-fail and power for a 20-point drop")
    for p in (0.6, 0.7, 0.8):
        print("  p=%.1f" % p, pc(gb_fail_probability(p, p, p, 0, fixtures=1)), pc(gb_fail_probability(p - 0.2, p, p, 0, fixtures=1)))
    print("G-a hard: chance a defect is seen at least once")
    for r in (0.05, 0.1, 0.2, 0.3, 0.5):
        print("  %3.0f%% of runs:" % (r * 100), "one category, 3 runs", pc(detect(r, 3)), "| all 24 runs", pc(detect(r, 24)), "| dev, 2 runs", pc(detect(r, 2)))
    print("Claim rule: passing (wins-losses) results:", [(w, l) for w in range(9) for l in range(9 - w) if claim_holds(w, l)])
    print("Claim: false-claim rate when neither is better, by tie rate")
    for t in (0, 0.25, 0.5):
        print("  ties %.0f%%" % (t * 100), pc(claim_probability((1 - t) / 2, (1 - t) / 2)))
    print("Claim: power by per-fixture win/loss chance")
    for w, l in ((0.6, 0.2), (0.7, 0.1), (0.8, 0.1), (0.8, 0.05), (0.9, 0.05)):
        print("  win %.0f%% loss %.0f%%" % (w * 100, l * 100), pc(claim_probability(w, l)))


if __name__ == "__main__":
    main()
