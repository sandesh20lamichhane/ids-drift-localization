"""Power, attainable p-values and the dependence check for notebooks 54 and 55 (version 2, 29 Dec 2026,
written before either pre-registration is frozen; replaces power_54_55.py of 28 Dec).

Exact two-sided Wilcoxon signed-rank on one difference per unit.
54: 9 attack families nested in 3 datasets (2, 4, 3 families); 2 primary tests (Holm), 6 exploratory.
55: 16 datasets; 4 primary tests (Holm), 8 exploratory.
Unit differences = dataset effect + unit effect (normal, or t with 4 df), total sd fixed, share of
variance between datasets = icc.
New in v2: (a) false-positive rate of the family-level test when families of one dataset share a
dataset effect and the mean over datasets is 0; (b) how often the exact 95% interval of the
Hodges-Lehmann shift lies entirely below half the 31B gap (the 'small gap' rule of PREREG_54).
"""
import numpy as np, pandas as pd

def exact_null_counts(n):
    tot = n * (n + 1) // 2; c = np.zeros(tot + 1); c[0] = 1
    for r in range(1, n + 1): c[r:] = c[r:] + c[:-r].copy()
    return c
def crit(n, alpha):
    cdf = np.cumsum(exact_null_counts(n)) / 2 ** n; ok = np.flatnonzero(2 * cdf <= alpha + 1e-12)
    return int(ok[-1]) if len(ok) else -1
def wmin(x):
    r = np.argsort(np.argsort(np.abs(x))) + 1
    return min(r[x > 0].sum(), r[x < 0].sum())
def draw(rng, delta, sd, groups, icc, tails):
    g = np.repeat(np.arange(len(groups)), groups); n = len(g)
    if tails == 'normal': u, e = rng.normal(size=len(groups)), rng.normal(size=n)
    else: u, e = rng.standard_t(4, size=len(groups)) / np.sqrt(2), rng.standard_t(4, size=n) / np.sqrt(2)
    return delta + sd * (np.sqrt(icc) * u[g] + np.sqrt(1 - icc) * e)
def power(delta, sd, groups, icc, alpha, reps=20000, tails='normal', seed=0):
    rng = np.random.default_rng(seed); c = crit(sum(groups), alpha)
    if c < 0: return 0.0
    return float(np.mean([wmin(draw(rng, delta, sd, groups, icc, tails)) <= c for _ in range(reps)]))
def mde(sd, groups, icc, alpha, target=0.80, tails='normal'):
    lo, hi = 0.0, 3.0 * sd
    for _ in range(14):
        mid = (lo + hi) / 2
        if power(mid, sd, groups, icc, alpha, reps=6000, tails=tails) >= target: hi = mid
        else: lo = mid
    return hi
def hl_ci_upper(x, alpha=0.05):
    # exact CI for the Hodges-Lehmann shift from the Walsh averages (no ties in simulated data)
    n = len(x); w = np.sort([(x[i] + x[j]) / 2 for i in range(n) for j in range(i, n)])
    c = crit(n, alpha)                      # W <= c rejects; CI = [w_(c+1), w_(N-c)]
    return w[len(w) - c - 1]

G54, SD54, GAP31B = [2, 4, 3], 0.183, 0.294
rows = []
for icc in [0.0, 0.3, 0.5]:
    for tails in ['normal', 't4']:
        for alpha, pos in [(0.025, 'first Holm position'), (0.05, 'second Holm position')]:
            m = mde(SD54, G54, icc, alpha, tails=tails)
            rows.append({'nb': 54, 'what': 'power', 'icc': icc, 'tails': tails, 'alpha': alpha, 'position': pos,
                         'mde_abs': round(m, 3), 'mde_dz': round(m / SD54, 2), 'mde_share_of_31B_gap': round(m / GAP31B, 2),
                         'power_at_31B_gap': power(GAP31B, SD54, G54, icc, alpha, tails=tails),
                         'power_at_half_31B_gap': power(GAP31B / 2, SD54, G54, icc, alpha, tails=tails)})
# (a) false-positive rate under dataset dependence, mean over datasets = 0
for icc in [0.0, 0.3, 0.5, 0.7]:
    for alpha in [0.025, 0.05]:
        rows.append({'nb': 54, 'what': 'false positive rate, true mean 0', 'icc': icc, 'tails': 'normal', 'alpha': alpha,
                     'rate': power(0.0, SD54, G54, icc, alpha, reps=40000, seed=1)})
# (b) 'small gap' rule: P(upper end of exact 95% CI < half the 31B gap)
rng = np.random.default_rng(2)
for true in [0.0, 0.05, 0.10]:
    for icc in [0.0, 0.3]:
        up = [hl_ci_upper(draw(rng, true, SD54, G54, icc, 'normal')) for _ in range(20000)]
        rows.append({'nb': 54, 'what': 'P(CI upper < 0.147)', 'icc': icc, 'tails': 'normal', 'true_gap': true,
                     'rate': float(np.mean(np.array(up) < GAP31B / 2))})
# ---------------- 55: datasets ------------------------------------------------------------
for tails in ['normal', 't4']:
    for alpha, pos in [(0.05 / 4, 'worst Holm position'), (0.05, 'best Holm position')]:
        m = mde(1.0, [1] * 16, 0.0, alpha, tails=tails)
        r = {'nb': 55, 'what': 'power', 'icc': 0.0, 'tails': tails, 'alpha': round(alpha, 4), 'position': pos, 'mde_dz': round(m, 2)}
        for name, d, s in [('P1_proxy_cov_KS_minus_domSHAP', 0.179, 0.074), ('P2_proxy_dep_domSHAP_minus_KS', 0.074, 0.138)]:
            r[f'power_{name}'] = power(d, s, [1] * 16, 0.0, alpha, tails=tails); r[f'mde_abs_{name}'] = round(m * s, 3)
        rows.append(r)
out = pd.DataFrame(rows); pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(out.to_string()); out.to_csv('power_54_55_v2.csv', index=False)
fl = lambda n: 2 / 2 ** n
print('54: floor n=9', fl(9), '| Holm x2', 2 * fl(9), '| leave one family out n=8 x2', 2 * fl(8),
      '| exploratory Holm x6', 6 * fl(9), '| crit W at .025', crit(9, .025), 'at .05', crit(9, .05),
      '| dataset as unit n=3 floor', fl(3))
print('55: floor n=16', fl(16), '| Holm x4', 4 * fl(16), '| LODO n=15 x4', 4 * fl(15), '| exploratory Holm x8', 8 * fl(16))
