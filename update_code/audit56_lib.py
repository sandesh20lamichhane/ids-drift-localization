"""Notebook 56 (Paper 1 final audit): independent statistics and ranking engine.

Written for the audit, separately from dmkd_lib.py, dmkd_lib_ext.py and 34_final_statistics.py (none of them is
imported here). Everything that decides a sign, a tie or a threshold works on exact rational numbers
(fractions.Fraction); floats are used only to report.

  * exact two-sided Wilcoxon signed-rank test: zeros dropped, mid-ranks for tied |differences|, the null
    distribution of the signed-rank sum counted exactly with arbitrary-precision integers at every sample size
    (the reported p is always an exact fraction). Only the interval search uses a normalised floating-point
    recursion above MAX_EXACT_N nonzero units, for speed; every decision it makes next to a change between accepted
    and rejected shifts, and every decision within FLOAT_MARGIN of alpha, is recomputed with exact integer counts,
    and the whole search is repeated exactly if any of them differs (safeguard 3 of Sandesh's review of 29 Dec 2026)
  * Hodges-Lehmann estimate (median of the Walsh averages) and the confidence set of the shift by exact inversion of
    the same test (every distinct Walsh average and every gap between two of them is tested)
  * Holm step-down adjustment; smallest attainable unadjusted p (2 / 2^nonzero) and the smallest Holm-adjusted p a
    test could reach given every test's own floor, by enumeration of the tests that can be ranked ahead of it
  * stable rankings (equal scores keep the original column order), top-k sets, hit counts
"""
from __future__ import annotations

import itertools
import math
from fractions import Fraction

import numpy as np

ALPHA = Fraction(1, 20)
MAX_EXACT_N = 60          # nonzero units up to which the interval search itself uses exact counts
FLOAT_MARGIN = 1e-6       # float p values closer than this to alpha are always recomputed exactly
ROUND_DECIMALS = 10       # floats that are not exact rationals are rounded to this many decimals, as in notebooks 34-55


# --------------------------------------------------------------------------- #
# exact numbers
# --------------------------------------------------------------------------- #
def frac_hits(hits, k):
    """hits / k as an exact fraction (hits must be a whole number)."""
    h = int(hits)
    if h != hits:
        raise ValueError(f'hit count {hits!r} is not a whole number')
    return Fraction(h, int(k))


def frac_from_float(v, max_den=10 ** 5, tol=1e-12):
    """The rational number with denominator <= max_den that a stored float represents; raises if none lies within
    tol (then the value is not a short fraction and must be handled with frac_rounded)."""
    f = Fraction(float(v)).limit_denominator(max_den)
    if abs(float(f) - float(v)) > tol:
        raise ValueError(f'{v!r} is not a fraction with denominator <= {max_den}')
    return f


def frac_rounded(v, decimals=ROUND_DECIMALS):
    """A float rounded to `decimals` decimals, as an exact decimal fraction (the notebooks' convention for values
    such as average precision or chance-adjusted precision that are not short fractions)."""
    return Fraction(repr(round(float(v), decimals)))     # the shortest decimal string of the rounded float


def as_fracs(x):
    out = []
    for v in x:
        if isinstance(v, Fraction):
            out.append(v)
        elif isinstance(v, (int, np.integer)):
            out.append(Fraction(int(v)))
        else:
            if not math.isfinite(float(v)):
                raise ValueError(f'non-finite unit difference {v!r}')
            out.append(frac_rounded(v))
    return out


def fmean(x):
    x = list(x)
    return sum(x, Fraction(0)) / len(x) if x else None


# --------------------------------------------------------------------------- #
# signed-rank test
# --------------------------------------------------------------------------- #
def doubled_midranks(absvals):
    """Twice the mid-rank of each value (an integer), ranks 1..n in increasing order of the value."""
    order = sorted(range(len(absvals)), key=lambda i: absvals[i])
    r2 = [0] * len(absvals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and absvals[order[j + 1]] == absvals[order[i]]:
            j += 1
        for t in range(i, j + 1):
            r2[order[t]] = (i + 1) + (j + 1)        # 2 x mean of ranks i+1 .. j+1
        i = j + 1
    return r2


def null_counts_poly(r2):
    """The same exact counts as null_counts, fast at any n: the generating function prod(1 + x^r) is built as one
    arbitrary-precision integer (Kronecker substitution, one coefficient per block of whole bytes wide enough for 2^n),
    so each factor is a shift and an addition; the coefficients are then read back from the bytes."""
    n = len(r2)
    tot = int(sum(r2))
    nbytes = n // 8 + 1                            # every count is at most 2^n < 256^nbytes
    B = 8 * nbytes
    P = 1
    for v in r2:
        P += P << (B * int(v))
    raw = P.to_bytes((tot + 1) * nbytes, 'little')
    return [int.from_bytes(raw[i * nbytes:(i + 1) * nbytes], 'little') for i in range(tot + 1)]


def exact_p_from_counts(r2, t2):
    """Exact two-sided p (a Fraction) for doubled ranks r2 and doubled positive-rank sum t2, at any n."""
    n, tot = len(r2), int(sum(r2))
    dev2 = abs(2 * t2 - tot)
    c = null_counts_poly(r2)
    extreme = sum(c[s] for s in range(tot + 1) if abs(2 * s - tot) >= dev2)
    return min(Fraction(1), Fraction(extreme, 2 ** n))


def null_counts(r2):
    """Number of sign patterns (out of 2^n) giving each doubled signed-rank sum 0..sum(r2): exact integers
    (direct recursion; kept as an independent check of null_counts_poly)."""
    tot = sum(r2)
    c = [0] * (tot + 1)
    c[0] = 1
    top = 0
    for v in r2:
        top += v
        for s in range(top, v - 1, -1):
            c[s] += c[s - v]
    return c


def null_probs_float(r2):
    tot = int(sum(r2))
    p = np.zeros(tot + 1)
    p[0] = 1.0
    for v in r2:
        nxt = p.copy()
        nxt[v:] += p[:tot + 1 - v]
        p = nxt / 2.0
    return p


def signed_rank(d, exact=True):
    """Exact two-sided signed-rank test of the differences d (exact fractions). Returns a dict with the p value
    (a Fraction when exact), the number of nonzero units, the doubled statistic and its null mean.
    exact=True (default): exact integer counts at every n. exact=False: exact up to MAX_EXACT_N nonzero units and the
    floating-point recursion above (used only inside the interval search, whose decisions are then re-checked)."""
    nz = [v for v in d if v != 0]
    n = len(nz)
    if n == 0:
        return {'p': Fraction(1), 'n_nonzero': 0, 't2': 0, 'mu2': Fraction(0), 'exact': True}
    r2 = doubled_midranks([abs(v) for v in nz])
    t2 = sum(r for r, v in zip(r2, nz) if v > 0)
    tot = sum(r2)
    dev2 = abs(2 * t2 - tot)                      # |T - mu| on the doubled scale, times 2 (integer)
    if n > MAX_EXACT_N and exact:
        return {'p': exact_p_from_counts(r2, t2), 'n_nonzero': n, 't2': t2, 'mu2': Fraction(tot, 2), 'exact': True}
    if n <= MAX_EXACT_N:
        c = null_counts(r2)
        extreme = sum(c[s] for s in range(tot + 1) if abs(2 * s - tot) >= dev2)
        p = min(Fraction(1), Fraction(extreme, 2 ** n))
        return {'p': p, 'n_nonzero': n, 't2': t2, 'mu2': Fraction(tot, 2), 'exact': True}
    pr = null_probs_float(r2)
    s = np.arange(tot + 1)
    p = float(min(1.0, pr[np.abs(2 * s - tot) >= dev2].sum()))
    return {'p': p, 'n_nonzero': n, 't2': t2, 'mu2': Fraction(tot, 2), 'exact': False}


def walsh(d):
    n = len(d)
    return [(d[i] + d[j]) / 2 for i in range(n) for j in range(i, n)]


def median(vals):
    v = sorted(vals)
    n = len(v)
    if n == 0:
        return None
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


CI_CHECK = {'float_decisions': 0, 'rechecked_exactly': 0, 'full_exact_reruns': 0}
FORCE_EXACT_SEARCH = False    # tests only: run the whole interval search with exact integer counts


def confidence_set(d, alpha=ALPHA, shape=False):
    """Shifts theta not rejected (p >= alpha) by the exact test applied to d - theta. The p value is constant between
    consecutive distinct Walsh averages, so the test is run at every distinct Walsh average and at one point inside
    every gap (and beyond both ends). Returns (lo, hi, contiguous) with lo, hi the closure of the accepted set
    (-inf/+inf if unbounded, None if empty). With shape=True a fourth value describes the accepted set: its pieces
    in order, 'point' (an isolated Walsh average) or 'interval', joined by '+', or 'empty'."""
    w = sorted(set(walsh(d)))
    cand = [w[0] - 1]
    for a, b in zip(w, w[1:] + [None]):
        cand.append(a)
        cand.append((a + b) / 2 if b is not None else a + 1)
    ps = [signed_rank([v - c for v in d], exact=FORCE_EXACT_SEARCH)['p'] for c in cand]
    acc = [_p_ge(p, alpha) for p in ps]
    # exact re-check (any n) of every decision made in floating point next to a switch between accepted and rejected
    # shifts, and of every float decision within FLOAT_MARGIN of alpha; any disagreement -> the whole search exactly
    fl = [i for i, p in enumerate(ps) if not isinstance(p, Fraction)]
    CI_CHECK['float_decisions'] += len(fl)
    if fl:
        flset = set(fl)
        near = {i for i in fl if abs(ps[i] - float(alpha)) <= FLOAT_MARGIN}
        switch = {j for i in range(len(acc) - 1) if acc[i] != acc[i + 1] for j in (i, i + 1) if j in flset}
        bad = 0
        for i in sorted(near | switch):
            CI_CHECK['rechecked_exactly'] += 1
            bad += _p_ge(signed_rank([v - cand[i] for v in d])['p'], alpha) != acc[i]
        if bad:
            CI_CHECK['full_exact_reruns'] += 1
            acc = [_p_ge(signed_rank([v - c for v in d])['p'], alpha) for c in cand]
    idx = [i for i, a in enumerate(acc) if a]
    if not idx:
        return (None, None, True, 'empty') if shape else (None, None, True)
    contiguous = all(b - a == 1 for a, b in zip(idx, idx[1:]))
    i0, i1 = idx[0], idx[-1]
    # cand[0] = below every Walsh average, cand[2k+1] = w[k], cand[2k+2] = gap after w[k]
    lo = -math.inf if i0 == 0 else (cand[i0] if i0 % 2 == 1 else w[(i0 - 2) // 2])
    hi = math.inf if i1 == len(cand) - 1 else (cand[i1] if i1 % 2 == 1 else w[i1 // 2])
    if not shape:
        return lo, hi, contiguous
    runs, cur = [], [idx[0]]
    for a, b in zip(idx, idx[1:]):
        if b - a == 1:
            cur.append(b)
        else:
            runs.append(cur)
            cur = [b]
    runs.append(cur)
    return lo, hi, contiguous, '+'.join('point' if len(r) == 1 and r[0] % 2 == 1 else 'interval' for r in runs)


def _p_ge(p, alpha):
    return p >= alpha if isinstance(p, Fraction) else p >= float(alpha) - 1e-15


def floor_p(n_nonzero):
    return Fraction(2, 2 ** n_nonzero) if n_nonzero > 0 else Fraction(1)


def unit_test(x, alpha=ALPHA, with_ci=True):
    """All statistics for one vector of unit-level differences."""
    d = as_fracs(x)
    n = len(d)
    sr = signed_rank(d)
    pos, neg = sum(v > 0 for v in d), sum(v < 0 for v in d)
    assert pos + neg == sr['n_nonzero'] and pos + neg + sum(v == 0 for v in d) == n
    out = {'n_units': n, 'n_nonzero': sr['n_nonzero'], 'n_pos': pos, 'n_neg': neg, 'n_tie': n - pos - neg,
           'mean': fmean(d), 'hl': median(walsh(d)) if n else None, 'p': sr['p'], 'p_exact_fraction': sr['exact'],
           'floor': floor_p(sr['n_nonzero'])}
    if n > 1:
        m = float(out['mean'])
        sd = math.sqrt(sum((float(v) - m) ** 2 for v in d) / (n - 1))
        out['dz'] = m / sd if sd > 0 else math.nan
    else:
        out['dz'] = math.nan
    if with_ci and n:
        out['ci_lo'], out['ci_hi'], out['ci_contiguous'], out['ci_shape'] = confidence_set(d, alpha, shape=True)
    return out


# --------------------------------------------------------------------------- #
# multiplicity
# --------------------------------------------------------------------------- #
def holm(ps):
    """Holm step-down adjusted p values (exact if the inputs are fractions). The adjusted values do not depend on
    how equal p values are ordered."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    out = [None] * m
    run = 0
    for rank, i in enumerate(order):
        v = min(1, (m - rank) * ps[i])
        run = max(run, v)
        out[i] = run
    return out


def holm_floor(floors):
    """Smallest Holm-adjusted p each test of a family can reach when every test's unadjusted p is at least its own
    floor. For test t, any set A of other tests can be ranked ahead of t (each at its floor; t's p must then be at
    least the largest of them); the adjusted p of t is the running maximum of (m - i + 1) p_(i) over A and t. The
    minimum over all A is found by enumerating A for families of up to 14 tests, and otherwise over the sets of the k
    smallest other floors (enough, because replacing a member of A by a test with a smaller floor never raises any
    term)."""
    m = len(floors)
    out = []
    for t in range(m):
        others = [floors[i] for i in range(m) if i != t]
        if m - 1 <= 13:
            subsets = (c for k in range(m) for c in itertools.combinations(sorted(others), k))
        else:
            so = sorted(others)
            subsets = (tuple(so[:k]) for k in range(m))
        best = None
        for A in subsets:
            pt = max([floors[t]] + list(A))
            seq = sorted(A) + [pt]
            val = max((m - i) * v for i, v in enumerate(seq))
            val = min(1, val)
            best = val if best is None else min(best, val)
        out.append(best)
    return out


# --------------------------------------------------------------------------- #
# rankings
# --------------------------------------------------------------------------- #
def stable_order(scores):
    """Feature indices by decreasing score; equal scores keep the original column order."""
    s = [float(v) for v in np.asarray(scores).ravel()]
    if any(math.isnan(v) for v in s):
        raise ValueError('a score vector contains NaN')
    return sorted(range(len(s)), key=lambda j: (-s[j], j))


def top_k(scores, k=10):
    return stable_order(scores)[:k]


def hits(top, truth):
    t = set(int(v) for v in truth)
    return sum(int(j) in t for j in top)


def group_hits(top, truth_top, groups):
    """Features in `top` whose redundancy group contains a feature of `truth_top`."""
    g = np.asarray(groups)
    tg = set(g[list(truth_top)].tolist())
    return int(sum(g[j] in tg for j in top))


def to_float(v):
    if v is None:
        return math.nan
    return float(v)
