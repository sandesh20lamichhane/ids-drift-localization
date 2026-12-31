#!/usr/bin/env python3
"""Analysis 34: final statistical audit and publication tables (DMKD revision).

Runs on the saved results of notebooks 29-33; no model is refitted.

    python 34_final_statistics.py --results <dmkd results folder> --out <output folder>

The results folder holds 29_planted_v2_raw.csv, 30_real_drift_raw.csv,
31_disjoint_raw.csv, 31B_rerun/, 32/ and 33/ as written by the notebooks.

What it does
1. Ledger: every pre-registered test of notebooks 29-33 recomputed from the raw
   files, with
   - the p value of the notebooks (scipy.stats.wilcoxon, method 'auto'; checked
     against the saved test tables),
   - an exact two-sided signed-rank p (all 2^n sign patterns, mid-ranks for ties,
     zeros dropped), which is what PREREG_33 promised,
   - a 95% interval obtained by inverting that same exact test for every test,
     whatever the number of units, so interval and p always agree,
   - the smallest attainable p (2 / 2^n_nonzero) and the smallest Holm-adjusted p
     the test could attain over every order its full family allows,
   - Holm within the pre-registered family, and a verdict against the
     pre-registered direction.
2. Chance-adjusted scoring for notebook 33 (post hoc, not pre-registered):
   excess over chance, normalized excess (score - chance) / (1 - chance), and
   twin-aware precision (planted features and their drifting twins are hits;
   chance 20 / d).
3. Leave-one-out robustness: datasets for notebook 33, families and datasets for
   notebook 31B.
4. Power: smallest effect (dz) each primary test detects with 80% power.
5. Publication tables (CSV and LaTeX): planted benchmark, real-drift references,
   per-family reversal, cross-notebook consistency.
Everything beyond the re-reported pre-registered tests is labelled exploratory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata, wilcoxon, t as t_dist

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dmkd_lib as L  # noqa: E402

ALPHA = 0.05
TREES = ['rf', 'xgb']
MODELS = ['rf', 'xgb', 'mlp']


# --------------------------------------------------------------------------- #
# exact signed-rank test, interval by inversion, floor, power
# --------------------------------------------------------------------------- #
def _clean(x):
    # differences are averages of precision@10 values; rounding removes float noise
    # so that equal |differences| are recognised as ties
    return np.round(np.asarray(x, float), 10)


def _null_dist(r2):
    """Null distribution of the doubled signed-rank sum for doubled ranks r2: each
    sign is +/- with probability 1/2. Probabilities are halved at every step, so
    large n does not overflow."""
    tot = int(r2.sum())
    probs = np.zeros(tot + 1)
    probs[0] = 1.0
    for v in r2:
        probs[v:] = probs[v:] + probs[:-v].copy()
        probs *= 0.5
    return probs, tot


def exact_signed_rank(x):
    """Exact two-sided Wilcoxon signed-rank p, conditional on the observed
    |differences|: zeros dropped, mid-ranks for ties, all 2^n sign patterns
    enumerated by a dynamic program. Returns (p, n_nonzero)."""
    x = _clean(x)
    x = x[x != 0]
    n = len(x)
    if n == 0:
        return 1.0, 0
    r2 = np.round(2 * rankdata(np.abs(x))).astype(np.int64)   # doubled mid-ranks
    probs, tot = _null_dist(r2)
    t_obs = r2[x > 0].sum()
    mu = tot / 2
    k = np.arange(tot + 1)
    return float(min(1.0, probs[np.abs(k - mu) >= abs(t_obs - mu) - 1e-9].sum())), n


def exact_ci(x, alpha=ALPHA):
    """Set of shifts theta not rejected by the exact test applied to x - theta, for
    any number of units. Between two consecutive distinct Walsh averages the signs
    and ranks of x - theta do not change, so the p value is constant there; at a
    Walsh average itself some |x - theta| tie or vanish. The test is therefore
    evaluated at every distinct Walsh average and at every midpoint between them
    (and beyond both ends): a full scan, with no assumption that the set is an
    interval. With many zero differences the accepted set can be the single point
    0. Returns (lo, hi, contiguous), lo and hi being the closure of the accepted
    set."""
    x = _clean(x)
    n = len(x)
    w = np.unique(np.round((x[:, None] + x[None, :])[np.triu_indices(n)] / 2, 10))
    mids = np.concatenate([[w[0] - 1.0], (w[:-1] + w[1:]) / 2, [w[-1] + 1.0]])
    # candidates in order: mid_0, w_0, mid_1, w_1, ..., w_last, mid_last
    cand = np.empty(2 * len(w) + 1)
    cand[0::2], cand[1::2] = mids, w
    acc = np.array([exact_signed_rank(x - c)[0] >= alpha for c in cand])
    if not acc.any():
        return np.nan, np.nan, True
    idx = np.flatnonzero(acc)
    contiguous = bool(np.all(np.diff(idx) == 1))
    i0, i1 = idx[0], idx[-1]
    # an accepted midpoint stands for the whole open gap, whose closure adds the Walsh averages around it
    lo = cand[i0] if i0 % 2 == 1 else (-np.inf if i0 == 0 else w[i0 // 2 - 1])
    hi = cand[i1] if i1 % 2 == 1 else (np.inf if i1 == len(cand) - 1 else w[i1 // 2])
    return float(lo), float(hi), contiguous


def floor_p(n_nonzero):
    return 2.0 / 2 ** n_nonzero if n_nonzero > 0 else 1.0


def holm_floor_family(floors):
    """Smallest Holm-adjusted p each test of a family could attain, given every
    test's own floor (smallest attainable unadjusted p).

    Holm's adjusted p of the test ranked j is max_{i<=j} (m-i+1) p_(i), so a test
    can get a multiplier below m only if other tests rank ahead of it, and every
    test ahead adds its own (m-i+1) p_(i) to the maximum. The best case for test t
    puts the k other tests with the smallest floors ahead of it, at their floors:
        min_k  max( max_{i<=k} (m-i+1) g_(i),  (m-k) max(f_t, g_(k)) ).
    Ties are allowed, so this is a lower bound: a value >= alpha proves that the
    test could not reach significance whatever the data."""
    f = np.asarray(floors, float)
    m = len(f)
    out = np.empty(m)
    for t in range(m):
        g = np.sort(np.delete(f, t))
        best = m * f[t]
        run = 0.0
        for k in range(1, m):
            run = max(run, (m - k + 1) * g[k - 1])
            best = min(best, max(run, (m - k) * max(f[t], g[k - 1])))
        out[t] = min(1.0, best)
    return out


def _null_w(n):
    counts = np.zeros(n * (n + 1) // 2 + 1)
    counts[0] = 1
    for i in range(1, n + 1):
        counts[i:] = counts[i:] + counts[:-i].copy()
    return counts / counts.sum()


def power_exact(n, alpha, dz, reps=4000, seed=0):
    """Power of the exact two-sided signed-rank test for normal differences with
    standardized mean dz (continuous data, no ties)."""
    pr = _null_w(n)
    mu = n * (n + 1) / 4
    k = np.arange(len(pr))
    pvals = np.array([pr[np.abs(k - mu) >= abs(t - mu) - 1e-9].sum() for t in k])
    reject = pvals <= alpha
    rng = np.random.default_rng(seed)
    d = rng.normal(dz, 1.0, size=(reps, n))
    ranks = np.argsort(np.argsort(np.abs(d), axis=1), axis=1) + 1
    w = (ranks * (d > 0)).sum(axis=1)
    return reject[w].mean()


def mde_dz(n, alpha, target=0.80):
    if floor_p(n) > alpha:
        return np.inf
    for dz in np.arange(0.05, 4.001, 0.05):
        if power_exact(n, alpha, dz) >= target:
            return round(float(dz), 2)
    return np.inf


def test_row(x):
    """All statistics for one vector of unit-level differences."""
    x_raw = np.asarray(x, float)
    x = _clean(x_raw)
    n = len(x)
    p_ex, nnz = exact_signed_rank(x)
    # as computed in the notebooks: scipy's automatic method on the unrounded differences
    # (float noise can hide ties, which changes scipy's choice between exact and normal)
    p_auto = float(wilcoxon(x_raw).pvalue) if np.any(x_raw != 0) else 1.0
    hl = float(np.median((x[:, None] + x[None, :])[np.triu_indices(n)] / 2))   # Hodges-Lehmann
    lo, hi, contig = exact_ci(x)
    ci_method = 'exact inversion'
    if np.isnan(lo):
        ci_note = f'empty: every shift rejected ({n - nnz} of {n} differences are zero)'
    elif not contig:
        ci_note = 'hull of a non-contiguous accepted set (isolated points at tied Walsh averages)'
    else:
        ci_note = ''
    sd = x.std(ddof=1) if n > 1 else np.nan
    return {'n_units': n, 'n_nonzero': nnz, 'n_pos': int((x > 0).sum()), 'n_neg': int((x < 0).sum()),
            'delta': x.mean(), 'hl': hl, 'ci_lo': lo, 'ci_hi': hi, 'ci_method': ci_method,
            'ci_contiguous': contig, 'ci_note': ci_note, 'sd': sd, 'dz': x.mean() / sd if sd and sd > 0 else np.nan,
            'p_auto': p_auto, 'p_exact': p_ex, 'floor': floor_p(nnz)}


def finish_family(rows):
    """Holm within one pre-registered family (both p versions) and verdicts."""
    tb = pd.DataFrame(rows)
    m = len(tb)
    tb['holm_m'] = m
    # smallest Holm-adjusted p each test could attain: ranked first (m x floor), and
    # over every Holm order the full family allows (the one used for verdicts)
    tb['holm_floor_rank1'] = np.minimum(1.0, m * tb.floor)
    tb['holm_floor'] = holm_floor_family(tb.floor.to_numpy())
    tb['p_holm_auto'] = L.holm(tb.p_auto.to_numpy())
    tb['p_holm_exact'] = L.holm(tb.p_exact.to_numpy())
    tb['verdict'] = [verdict(r) for r in tb.itertuples()]
    # intervals are closed: a rejected 0 may sit on an endpoint, an accepted 0 lies inside or on it
    tb['ci_agrees_with_p'] = [(not (r.ci_lo < 0 < r.ci_hi)) if r.p_exact < ALPHA else bool(r.ci_lo <= 0 <= r.ci_hi)
                              for r in tb.itertuples()]
    return tb


def verdict(r):
    sig = r.p_holm_exact < ALPHA
    if r.holm_floor >= ALPHA and not sig:
        tail = ' (could not reach significance: floor)'
    else:
        tail = ''
    d = r.direction
    if d == 'pos':
        if sig and r.delta > 0:
            return 'holds'
        if sig and r.delta < 0:
            return 'fails (reversed)'
        return 'fails (n.s.)' + tail
    if d == 'not_higher':          # focal predicted not higher than ref
        return 'fails (focal higher)' if sig and r.delta > 0 else 'holds' + (' (focal lower)' if sig else '')
    if d == 'equal':
        return 'fails (difference)' if sig else 'holds (no difference)'
    # no direction predicted
    if sig:
        return 'focal higher' if r.delta > 0 else 'ref higher'
    return 'no significant difference' + tail


# --------------------------------------------------------------------------- #
# loading and difference builders
# --------------------------------------------------------------------------- #
def planted_diffs(R, unit, focal, ref, filt, metric):
    """One difference per unit; each method averaged over models within the unit
    (label-free methods carry model 'none', so KS enters once)."""
    piv = R[filt].groupby(unit + ['method'])[metric].mean().unstack('method')
    return (piv[focal] - piv[ref]).dropna()


def add_ref(res):
    res = res.copy()
    res['ref'] = np.where(res.reference.str.startswith('R_SHAP'), 'R_SHAP', 'R_W')
    return res


def oracle_rows(res, models):
    keep = {'R_W'} | {f'R_SHAP_{m}' for m in models}
    return res.model.isin(models) | ((res.model == 'none') & res.reference.isin(keep))


def gap_diffs(res, unit, metric, models):
    sub = res[oracle_rows(res, models)]
    piv = sub.groupby(unit + ['ref', 'method'])[metric].mean().unstack('method')
    g = (piv['domain_shap'] - piv['ks']).unstack('ref').dropna()
    return g['R_SHAP'] - g['R_W']


def real_tests(res, unit):
    """C1-C6 (pooled over tree models) and per-model C1-C3, as in notebooks 30/31/31B."""
    trees, allm = oracle_rows(res, TREES), oracle_rows(res, MODELS)
    pooled = [
        ('C1', 'R_SHAP: domain-SHAP vs KS (trees)', 'pos', lambda m: planted_diffs(res, unit, 'domain_shap', 'ks', (res.ref == 'R_SHAP') & trees, m)),
        ('C2', 'R_W: KS vs domain-SHAP (trees)', 'pos', lambda m: planted_diffs(res, unit, 'ks', 'domain_shap', (res.ref == 'R_W') & trees, m)),
        ('C3', 'circularity gap (trees)', 'pos', lambda m: gap_diffs(res, unit, m, TREES)),
        ('C4', 'R_W: FSL-Net vs KS', 'none', lambda m: planted_diffs(res, unit, 'fslnet', 'ks', (res.ref == 'R_W') & allm, m)),
        ('C5', 'R_W: dual vs domain-SHAP', 'not_higher', lambda m: planted_diffs(res, unit, 'dual', 'domain_shap', (res.ref == 'R_W') & allm, m)),
        ('C6', 'R_W: KS vs explanation shift', 'pos', lambda m: planted_diffs(res, unit, 'ks', 'expl_shift', (res.ref == 'R_W') & allm, m)),
    ]
    per_model = []
    for mdl in MODELS:
        om = oracle_rows(res, [mdl])
        d1 = 'none' if mdl == 'rf' else 'pos'
        d2 = 'none' if mdl == 'mlp' else 'pos'
        per_model += [
            (f'C1-{mdl}', f'R_SHAP: domain-SHAP vs KS ({mdl})', d1, lambda m, om=om: planted_diffs(res, unit, 'domain_shap', 'ks', (res.ref == 'R_SHAP') & om, m)),
            (f'C2-{mdl}', f'R_W: KS vs domain-SHAP ({mdl})', d2, lambda m, om=om: planted_diffs(res, unit, 'ks', 'domain_shap', (res.ref == 'R_W') & om, m)),
            (f'C3-{mdl}', f'circularity gap ({mdl})', 'pos', lambda m, mdl=mdl: gap_diffs(res, unit, m, [mdl])),
        ]
    return pooled, per_model


def run_family(spec, metric, meta):
    rows = []
    for tid, label, direction, fn in spec:
        x = fn(metric)
        rows.append({**meta, 'test': tid, 'label': label, 'metric': metric, 'direction': direction, **test_row(x.to_numpy())})
    return finish_family(rows)


# --------------------------------------------------------------------------- #
# ledger of pre-registered tests
# --------------------------------------------------------------------------- #
def ledger_planted_29(R):
    cell = ['dataset', 'arm', 'q', 'mag', 'seed']
    cov = R.arm.str.startswith('covariate')
    dep, con = R.arm == 'dependency', R.arm == 'concept'
    trees = R.model.isin(['none'] + TREES)
    T = [('H1', 'covariate: KS vs domain-SHAP (trees)', 'pos', 'ks', 'domain_shap', cov & trees),
         ('H2', 'dependency: domain-SHAP vs KS', 'pos', 'domain_shap', 'ks', dep),
         ('H3', 'dependency: cond-KS vs KS', 'pos', 'cond_ks', 'ks', dep),
         ('H4', 'concept: aux-SHAP vs KS', 'pos', 'aux_shap', 'ks', con),
         ('H5', 'concept: dual vs aux-SHAP', 'not_higher', 'dual', 'aux_shap', con),
         ('H6', 'covariate: FSL-Net vs KS', 'none', 'fslnet', 'ks', cov),
         ('H7', 'dependency: domain-SHAP vs FSL-Net', 'pos', 'domain_shap', 'fslnet', dep),
         ('H8', 'covariate: KS vs explanation shift', 'pos', 'ks', 'expl_shift', cov),
         ('H9', 'concept: explanation shift vs KS', 'pos', 'expl_shift', 'ks', con),
         ('H10', 'dependency: permutation vs domain-SHAP', 'equal', 'perm_domain', 'domain_shap', dep)]
    out = []
    for metric in ['precision', 'group_precision']:
        for unit_label, agg in [('cell (pre-registered)', None), ('dataset (sensitivity)', 'dataset')]:
            spec = [(tid, lab, d, (lambda m, f=f, r=r, fl=fl, agg=agg:
                                   planted_diffs(R, cell, f, r, fl, m) if agg is None
                                   else planted_diffs(R, cell, f, r, fl, m).groupby(level=agg).mean()))
                    for tid, lab, d, f, r, fl in T]
            out.append(run_family(spec, metric, {'notebook': '29', 'family': 'H1-H10', 'unit': unit_label}))
    return pd.concat(out, ignore_index=True)


def ledger_planted_32(A):
    cell = ['dataset', 'arm', 'q', 'mag', 'seed']
    cov = A.arm.str.startswith('covariate')
    dep, con = A.arm == 'dependency', A.arm == 'concept'
    trees = A.model.isin(['none'] + TREES)
    T = [('A1', 'covariate: KS vs domain-SHAP (trees)', 'pos', 'ks', 'domain_shap', cov & trees),
         ('A2', 'dependency: domain-SHAP vs KS', 'pos', 'domain_shap', 'ks', dep),
         ('A3', 'dependency: FSL-Net vs KS', 'pos', 'fslnet', 'ks', dep),
         ('A4', 'concept: aux-SHAP vs KS', 'pos', 'aux_shap', 'ks', con),
         ('A5', 'concept: aux-SHAP vs dual', 'pos', 'aux_shap', 'dual', con),
         ('A6', 'covariate: FSL-Net vs KS', 'none', 'fslnet', 'ks', cov),
         ('A7', 'dependency: FSL-Net vs domain-SHAP', 'pos', 'fslnet', 'domain_shap', dep),
         ('A8', 'covariate: KS vs explanation shift', 'pos', 'ks', 'expl_shift', cov)]
    out = []
    for metric in ['precision', 'group_precision']:
        for unit_label, agg in [('cell (pre-registered)', None),
                                ('dataset x condition (pre-registered sensitivity)', ['dataset', 'arm', 'q', 'mag']),
                                ('dataset (sensitivity)', 'dataset')]:
            spec = [(tid, lab, d, (lambda m, f=f, r=r, fl=fl, agg=agg:
                                   planted_diffs(A, cell, f, r, fl, m) if agg is None
                                   else planted_diffs(A, cell, f, r, fl, m).groupby(level=agg).mean()))
                    for tid, lab, d, f, r, fl in T]
            out.append(run_family(spec, metric, {'notebook': '32A', 'family': 'A1-A8', 'unit': unit_label}))
    return pd.concat(out, ignore_index=True)


def ledger_gas(B):
    B = add_ref(B)
    unit = ['post_batch']
    tr, al = oracle_rows(B, TREES), oracle_rows(B, MODELS)
    spec = [('B1', 'R_SHAP: domain-SHAP vs KS (trees)', 'pos', lambda m: planted_diffs(B, unit, 'domain_shap', 'ks', (B.ref == 'R_SHAP') & tr, m)),
            ('B2', 'R_W: KS vs domain-SHAP (trees)', 'pos', lambda m: planted_diffs(B, unit, 'ks', 'domain_shap', (B.ref == 'R_W') & tr, m)),
            ('B4', 'R_W: FSL-Net vs KS', 'none', lambda m: planted_diffs(B, unit, 'fslnet', 'ks', (B.ref == 'R_W') & al, m)),
            ('B5', 'R_W: dual vs domain-SHAP', 'none', lambda m: planted_diffs(B, unit, 'dual', 'domain_shap', (B.ref == 'R_W') & al, m)),
            ('B3', 'circularity gap (trees)', 'pos', lambda m: gap_diffs(B, unit, m, TREES))]
    spec += [(f'B3-{mdl}', f'circularity gap ({mdl})', 'pos', lambda m, mdl=mdl: gap_diffs(B, unit, m, [mdl])) for mdl in MODELS]
    return pd.concat([run_family(spec, metric, {'notebook': '32B', 'family': 'B1-B5 + per-model gaps', 'unit': 'post batch (pre-registered)'})
                      for metric in ['precision', 'group_precision']], ignore_index=True)


def ledger_real(res, nb):
    res = add_ref(res)
    out = []
    if nb == '30':
        units = [(['dataset', 'family', 'p', 'seed'], 'family x prevalence x seed (pre-registered)'),
                 (['dataset', 'family'], 'family (sensitivity)')]
    else:
        units = [(['dataset', 'family'], 'family (pre-registered)'),
                 (['dataset', 'family', 'p'], 'family x prevalence (sensitivity)')]
    for unit, ulab in units:
        pooled, per_model = real_tests(res, unit)
        for metric in ['precision', 'group_precision']:
            out.append(run_family(pooled, metric, {'notebook': nb, 'family': 'C1-C6', 'unit': ulab}))
            if nb != '30':     # per-model tests were pre-registered from notebook 31 on
                out.append(run_family(per_model, metric, {'notebook': nb, 'family': 'per-model C1-C3', 'unit': ulab}))
    return pd.concat(out, ignore_index=True)


CELL33 = ['dataset', 'arm', 'q', 'mag', 'seed']


def nb33_filters(R):
    cov = R.arm.str.startswith('covariate')
    return {'cov': cov, 'dep': R.arm == 'dependency', 'con': R.arm == 'concept',
            'cov_trees': cov & R.model.isin(['none'] + TREES)}


def nb33_cell_diffs(R, focal, ref, filt, metric):
    if focal == 'nl_minus_spearman':
        s = R[filt & (R.method == 'ks')].groupby(CELL33)[['nl_group_precision', 'group_precision']].mean()
        return s.nl_group_precision - s.group_precision
    return planted_diffs(R, CELL33, focal, ref, filt, metric)


def nb33_specs(R):
    F = nb33_filters(R)
    primary = [('P1', 'covariate: KS vs domain-SHAP (trees)', 'pos', 'ks', 'domain_shap', F['cov_trees']),
               ('P2', 'dependency: domain-SHAP vs KS', 'pos', 'domain_shap', 'ks', F['dep']),
               ('P3', 'covariate KS: NL-group minus Spearman-group precision', 'pos', 'nl_minus_spearman', None, F['cov'])]
    secondary = [('S1', 'dependency: FSL-Net vs KS', 'pos', 'fslnet', 'ks', F['dep']),
                 ('S2', 'concept: aux-SHAP vs KS', 'pos', 'aux_shap', 'ks', F['con']),
                 ('S3', 'concept: aux-SHAP vs dual', 'pos', 'aux_shap', 'dual', F['con']),
                 ('S4', 'covariate: KS vs explanation shift', 'pos', 'ks', 'expl_shift', F['cov']),
                 ('S5', 'dependency: FSL-Net vs domain-SHAP', 'pos', 'fslnet', 'domain_shap', F['dep'])]
    return primary, secondary


def ledger_33(R):
    primary, secondary = nb33_specs(R)
    out = []
    for fam, T in [('P1-P3 (primary)', primary), ('S1-S5 (exploratory)', secondary)]:
        for metric in ['nl_group_precision', 'precision', 'group_precision']:
            T_ = [t for t in T if not (metric != 'nl_group_precision' and t[3] == 'nl_minus_spearman')]
            for ulab, agg in [('dataset (pre-registered)', True), ('cell (assumes independent cells)', False)]:
                spec = [(tid, lab, d, (lambda m, f=f, r=r, fl=fl, agg=agg:
                                       nb33_cell_diffs(R, f, r, fl, m).groupby(level='dataset').mean() if agg
                                       else nb33_cell_diffs(R, f, r, fl, m)))
                        for tid, lab, d, f, r, fl in T_]
                out.append(run_family(spec, metric, {'notebook': '33', 'family': fam, 'unit': ulab}))
    return pd.concat(out, ignore_index=True)


# --------------------------------------------------------------------------- #
# verification against the notebooks' own test tables
# --------------------------------------------------------------------------- #
def verify(ledger, res_dir):
    checks = []

    def cmp(nb, stored, unit_l, key_map, metric_col='metric', unit_col=None, unit_val=None):
        for _, s in stored.iterrows():
            if unit_col and s[unit_col] != unit_val:
                continue
            tid = key_map(s['test'])
            m = s[metric_col] if metric_col in s else 'precision'
            hit = ledger[(ledger.notebook == nb) & (ledger.test == tid) & (ledger.metric == m) & (ledger.unit == unit_l)]
            if len(hit) != 1:
                continue
            h = hit.iloc[0]
            checks.append({'notebook': nb, 'test': tid, 'metric': m, 'unit': unit_l,
                           'abs_diff_delta': abs(h.delta - s['delta']), 'abs_diff_p': abs(h.p_auto - s['p']),
                           'abs_diff_p_holm': abs(h.p_holm_auto - s['p_holm'])})

    first = lambda t: t.split()[0]
    skipped = []

    def stored_table(name):
        f = res_dir / name
        if not f.exists():
            skipped.append(name)
            return None
        return pd.read_csv(f)

    for nb, name, unit_l, km, kw in [
            ('29', '29_planted_v2_tests_recomputed.csv', 'cell (pre-registered)', lambda t: t, {}),
            ('30', '30_real_drift_tests_recomputed.csv', 'family x prevalence x seed (pre-registered)', first, {}),
            ('31', '31_tests_recomputed.csv', 'family (pre-registered)', first, {'unit_col': 'unit', 'unit_val': 'family (primary)'}),
            ('31B', '31B_rerun/31B_tests.csv', 'family (pre-registered)', first, {'unit_col': 'unit', 'unit_val': 'family (primary)'}),
            ('32A', '32/32A_planted_tests.csv', 'cell (pre-registered)', first, {'unit_col': 'unit', 'unit_val': 'cell (primary)'}),
            ('32B', '32/32B_gas_drift_tests.csv', 'post batch (pre-registered)', first, {})]:
        st = stored_table(name)
        if st is not None:
            cmp(nb, st, unit_l, km, **kw)
    st = stored_table('33/33_tests.csv')
    for _, s in (st.iterrows() if st is not None else []):
        unit_l = 'dataset (pre-registered)' if s['analysis'].startswith('dataset') else 'cell (assumes independent cells)'
        tid = s['test'].split()[0]
        hit = ledger[(ledger.notebook == '33') & (ledger.test == tid) & (ledger.metric == s['metric']) & (ledger.unit == unit_l)]
        if len(hit) == 1:
            h = hit.iloc[0]
            checks.append({'notebook': '33', 'test': tid, 'metric': s['metric'], 'unit': unit_l,
                           'abs_diff_delta': abs(h.delta - s['delta']), 'abs_diff_p': abs(h.p_auto - s['p']),
                           'abs_diff_p_holm': abs(h.p_holm_auto - s['p_holm'])})
    for name in skipped:
        print(f'verification: {name} not found, skipped')
    return pd.DataFrame(checks, columns=['notebook', 'test', 'metric', 'unit', 'abs_diff_delta', 'abs_diff_p', 'abs_diff_p_holm'])


# --------------------------------------------------------------------------- #
# notebook 33: chance-adjusted scoring (post hoc)
# --------------------------------------------------------------------------- #
HIGH_CHANCE = 0.50     # sensitivity: drop datasets whose group-scoring chance level reaches this


def chance_adjusted(R):
    """Post hoc chance adjustment for notebook 33 (not pre-registered).

    Chance level of a random top-10, per dataset:
      strict      10 / d (analytic; d includes the 20 twins)
      twin-aware  20 / d (analytic; hits = planted features and their twins)
      Spearman / NL group: mean score of the random ranking over all 24 cells of the
      dataset (the random ranking does not depend on the drift type).
    Main version: excess (score - chance) and normalized (score - chance) / (1 - chance)
    computed per dataset, then averaged or tested over the 16 datasets.
    Supplementary: pooled, i.e. computed from the means over datasets."""
    R = R.copy()
    R['twin_aware'] = R.precision + R.twin_share
    F = nb33_filters(R)
    R['drift'] = np.select([F['cov'], F['dep'], F['con']], ['covariate', 'dependency', 'concept'], default='other')
    scorings = {'strict': 'precision', 'spearman_group': 'group_precision', 'nl_group': 'nl_group_precision',
                'twin_aware': 'twin_aware'}
    rnd = R[R.method == 'random']
    chance = pd.DataFrame({'strict': rnd.groupby('dataset').chance.mean(),
                           'twin_aware': 2 * rnd.groupby('dataset').chance.mean(),
                           'spearman_group': rnd.groupby('dataset').group_precision.mean(),
                           'nl_group': rnd.groupby('dataset').nl_group_precision.mean(),
                           'random_strict_empirical': rnd.groupby('dataset').precision.mean(),
                           'random_twin_aware_empirical': rnd.groupby('dataset').twin_aware.mean(),
                           'n_random_cells': rnd.groupby('dataset').size()})
    chance['high_chance_flag'] = (chance[['spearman_group', 'nl_group']] >= HIGH_CHANCE).any(axis=1)

    def ds_mean(filt, method, metric):
        cell = R[filt & (R.method == method)].groupby(CELL33)[metric].mean()
        return cell.groupby(level='dataset').mean()

    def adj(score, sname, kind):
        c = chance[sname].loc[score.index]
        return score - c if kind == 'excess' else (score - c) / (1 - c)

    # (a) levels per method, drift type and scoring: per dataset (main) and pooled (supplementary)
    meth = ['ks', 'cond_ks', 'fslnet', 'domain_shap', 'perm_domain', 'aux_shap', 'dual', 'shap_profile', 'expl_shift', 'random']
    lev = []
    for drift in ['covariate', 'dependency', 'concept']:
        for sname, metric in scorings.items():
            for mth in meth:
                sc = ds_mean(R.drift == drift, mth, metric)
                c = chance[sname].loc[sc.index]
                lev.append({'drift': drift, 'scoring': sname, 'method': mth, 'n_datasets': len(sc),
                            'score': sc.mean(), 'chance': c.mean(),
                            'excess_per_dataset': (sc - c).mean(),
                            'normalized_per_dataset': ((sc - c) / (1 - c)).mean(),
                            'normalized_per_dataset_without_flagged': ((sc - c) / (1 - c))[~chance.high_chance_flag.loc[sc.index]].mean(),
                            'excess_pooled': sc.mean() - c.mean(),
                            'normalized_pooled': (sc.mean() - c.mean()) / (1 - c.mean())})
    levels = pd.DataFrame(lev)

    # (b) comparisons re-tested under each scoring and adjustment (per-dataset values, exact test)
    rows = []
    comps = [('P1', 'covariate: KS vs domain-SHAP (trees)', 'ks', 'domain_shap', F['cov_trees']),
             ('P2', 'dependency: domain-SHAP vs KS', 'domain_shap', 'ks', F['dep']),
             ('S1', 'dependency: FSL-Net vs KS', 'fslnet', 'ks', F['dep']),
             ('S5', 'dependency: FSL-Net vs domain-SHAP', 'fslnet', 'domain_shap', F['dep'])]
    for tid, lab, f, r, fl in comps:
        for sname, metric in scorings.items():
            a_, b_ = ds_mean(fl, f, metric), ds_mean(fl, r, metric)
            for kind, x in [('excess (= raw difference)', a_ - b_),
                            ('normalized', adj(a_, sname, 'norm') - adj(b_, sname, 'norm'))]:
                rows.append({'test': tid, 'label': lab, 'scoring': sname, 'adjustment': kind, 'direction': 'pos',
                             **test_row(x.to_numpy())})
    # P3 and its twin analogue: gain of KS when redundant / twin features are credited
    cov = F['cov']
    ks = {s: ds_mean(cov, 'ks', m) for s, m in scorings.items()}
    p3 = [('NL-group minus Spearman-group', 'nl_group', 'spearman_group'),
          ('twin-aware minus strict', 'twin_aware', 'strict')]
    for lab, hi_s, lo_s in p3:
        for kind, x in [('raw (P3 as pre-registered)' if hi_s == 'nl_group' else 'raw', ks[hi_s] - ks[lo_s]),
                        ('excess over chance', adj(ks[hi_s], hi_s, 'excess') - adj(ks[lo_s], lo_s, 'excess')),
                        ('normalized', adj(ks[hi_s], hi_s, 'norm') - adj(ks[lo_s], lo_s, 'norm'))]:
            rows.append({'test': 'P3', 'label': 'covariate KS: ' + lab, 'scoring': lab, 'adjustment': kind,
                         'direction': 'pos', **test_row(x.to_numpy())})
        # same, flagged datasets removed
        keep = ~chance.high_chance_flag.loc[ks[hi_s].index]
        x = (adj(ks[hi_s], hi_s, 'norm') - adj(ks[lo_s], lo_s, 'norm'))[keep]
        rows.append({'test': 'P3', 'label': 'covariate KS: ' + lab, 'scoring': lab,
                     'adjustment': f'normalized, datasets with chance >= {HIGH_CHANCE} removed', 'direction': 'pos',
                     **test_row(x.to_numpy())})
    # leniency-free evidence: drifting twins vs non-drifting twins in the top 10, covariate drift
    for mth in ['ks', 'fslnet', 'random']:
        x = ds_mean(cov, mth, 'twin_share') - ds_mean(cov, mth, 'null_twin_share')
        rows.append({'test': 'T1', 'label': f'covariate {mth}: drifting-twin share minus null-twin share in top 10',
                     'scoring': 'twin shares', 'adjustment': 'none (no grouping)', 'direction': 'pos' if mth != 'random' else 'equal',
                     **test_row(x.to_numpy())})
    adj_tests = pd.DataFrame(rows)
    adj_tests['note'] = 'post hoc (not pre-registered)'

    twins = rnd.groupby('dataset')[['twins_grouped_spearman', 'twins_grouped_nl', 'max_nl_group']].mean()
    return adj_tests, chance.reset_index(), levels, twins.reset_index()


def per_model_33(R):
    """Exploratory: P1, P2 and S5 with domain-SHAP from one model class at a time
    (P1 pre-registered tree models RF + XGBoost; P2 and S5 all three)."""
    F = nb33_filters(R)
    rows = []
    for mdl in MODELS:
        keep = R.model.isin(['none', mdl])
        for tid, lab, f, r, fl in [('P1', 'covariate: KS vs domain-SHAP', 'ks', 'domain_shap', F['cov']),
                                   ('P2', 'dependency: domain-SHAP vs KS', 'domain_shap', 'ks', F['dep']),
                                   ('S5', 'dependency: FSL-Net vs domain-SHAP', 'fslnet', 'domain_shap', F['dep'])]:
            for metric in ['nl_group_precision', 'precision']:
                x = nb33_cell_diffs(R, f, r, fl & keep, metric).groupby(level='dataset').mean()
                rows.append({'test': f'{tid}-{mdl}', 'label': f'{lab} ({mdl})', 'metric': metric, 'direction': 'pos',
                             **test_row(x.to_numpy())})
    tb = pd.DataFrame(rows)
    tb['p_holm_exact_within_metric'] = tb.groupby('metric').p_exact.transform(lambda p: L.holm(p.to_numpy()))
    tb['note'] = 'exploratory (not pre-registered); Holm over the nine per metric'
    return tb


def dependency_pairs_33(R):
    """Exploratory (not pre-registered): the multivariate localizers compared with
    one another on dependency drift, dataset level, each method averaged over model
    classes. Holm over the pairs within each metric; unadjusted p also given."""
    R = R.copy()
    R['twin_aware'] = R.precision + R.twin_share
    dep = R.arm == 'dependency'
    pairs = [('fslnet', 'cond_ks'), ('fslnet', 'perm_domain'), ('fslnet', 'domain_shap'),
             ('cond_ks', 'perm_domain'), ('cond_ks', 'domain_shap'), ('perm_domain', 'domain_shap'),
             ('cond_ks', 'ks'), ('perm_domain', 'ks')]
    rows = []
    for metric in ['nl_group_precision', 'precision', 'group_precision', 'twin_aware']:
        lev = R[dep].groupby(['dataset', 'method'])[metric].mean().unstack('method')
        for f, r in pairs:
            x = planted_diffs(R, CELL33, f, r, dep, metric).groupby(level='dataset').mean()
            rows.append({'focal': f, 'ref': r, 'metric': metric, 'focal_mean': lev[f].mean(), 'ref_mean': lev[r].mean(),
                         **test_row(x.to_numpy())})
    tb = pd.DataFrame(rows)
    tb['p_holm_exact_within_metric'] = tb.groupby('metric').p_exact.transform(lambda p: L.holm(p.to_numpy()))
    tb['note'] = 'exploratory (not pre-registered); twin_aware is post hoc; Holm over the eight pairs per metric'
    return tb


# --------------------------------------------------------------------------- #
# leave-one-out robustness
# --------------------------------------------------------------------------- #
def lodo_33(R):
    primary, _ = nb33_specs(R)
    out = []
    for metric in ['nl_group_precision', 'precision', 'group_precision']:
        T = [t for t in primary if not (metric != 'nl_group_precision' and t[3] == 'nl_minus_spearman')]
        dms = {tid: nb33_cell_diffs(R, f, r, fl, metric).groupby(level='dataset').mean() for tid, _, _, f, r, fl in T}
        for drop in sorted(R.dataset.unique()):
            rows = []
            for tid, lab, d, *_ in T:
                x = dms[tid].drop(drop)
                p, nnz = exact_signed_rank(x.to_numpy())
                rows.append({'metric': metric, 'dropped': drop, 'test': tid, 'n_units': len(x), 'delta': x.mean(),
                             'p_exact': p, 'n_pos': int((x > 0).sum())})
            tb = pd.DataFrame(rows)
            tb['p_holm_exact'] = L.holm(tb.p_exact.to_numpy())
            out.append(tb)
    lo = pd.concat(out, ignore_index=True)
    summ = lo.groupby(['metric', 'test']).agg(runs=('dropped', 'size'),
                                              runs_significant=('p_holm_exact', lambda p: int((p < ALPHA).sum())),
                                              worst_p_holm=('p_holm_exact', 'max'),
                                              min_delta=('delta', 'min'), max_delta=('delta', 'max')).reset_index()
    worst = lo.loc[lo.groupby(['metric', 'test']).p_holm_exact.idxmax(), ['metric', 'test', 'dropped']]
    summ = summ.merge(worst.rename(columns={'dropped': 'worst_drop'}), on=['metric', 'test'])
    best_p = lo.groupby(['metric', 'test']).p_holm_exact.min().rename('best_p_holm').reset_index()
    summ = summ.merge(best_p, on=['metric', 'test'])
    summ.loc[np.isclose(summ.best_p_holm, summ.worst_p_holm), 'worst_drop'] = 'any (all runs equal)'
    return lo, summ


def loo_real(res, nb):
    """31B: leave one family out (Holm over C1-C6 in each run) and leave one dataset out."""
    res = add_ref(res)
    unit = ['dataset', 'family']
    pooled, _ = real_tests(res, unit)
    out = []
    for metric in ['precision', 'group_precision']:
        diffs = {tid: fn(metric) for tid, _, _, fn in pooled}
        fams = diffs['C1'].index
        for mode, keys in [('family', list(fams)), ('dataset', sorted(set(i[0] for i in fams)))]:
            for k in keys:
                rows = []
                for tid, lab, d, _ in pooled:
                    x = diffs[tid]
                    keep = [i for i in x.index if (i != k if mode == 'family' else i[0] != k)]
                    xx = x.loc[keep]
                    p, nnz = exact_signed_rank(xx.to_numpy())
                    rows.append({'notebook': nb, 'metric': metric, 'left_out': mode, 'dropped': k if mode == 'dataset' else ' / '.join(k),
                                 'test': tid, 'direction': d, 'n_units': len(xx), 'delta': xx.mean(), 'p_exact': p,
                                 'floor': floor_p(nnz), 'n_pos': int((xx > 0).sum()), 'n_neg': int((xx < 0).sum())})
                tb = pd.DataFrame(rows)
                tb['floor_holm'] = holm_floor_family(tb.floor.to_numpy())
                tb['p_holm_exact'] = L.holm(tb.p_exact.to_numpy())
                out.append(tb)
    return pd.concat(out, ignore_index=True)


# --------------------------------------------------------------------------- #
# descriptive tables
# --------------------------------------------------------------------------- #
def t_ci(v):
    v = np.asarray(v, float)
    n = len(v)
    if n < 2:
        return np.nan, np.nan
    h = t_dist.ppf(0.975, n - 1) * v.std(ddof=1) / np.sqrt(n)
    return v.mean() - h, v.mean() + h


def planted_methods_33(R):
    """Mean score per method and drift type: average over models and cells within a
    dataset, then over the 16 datasets (95% t-interval over datasets)."""
    R = R.copy()
    R['twin_aware'] = R.precision + R.twin_share
    F = nb33_filters(R)
    R['drift'] = np.select([F['cov'], F['dep'], F['con']], ['covariate', 'dependency', 'concept'], default='other')
    rows = []
    variants = [(m, None) for m in ['ks', 'cond_ks', 'fslnet', 'random']]
    for m in ['domain_shap', 'perm_domain', 'aux_shap', 'dual', 'shap_profile', 'expl_shift']:
        variants += [(m, 'trees'), (m, 'rf'), (m, 'xgb'), (m, 'mlp'), (m, 'all')]
    for drift in ['covariate', 'dependency', 'concept']:
        sub = R[R.drift == drift]
        for method, mdl in variants:
            s = sub[sub.method == method]
            if mdl == 'trees':
                s = s[s.model.isin(TREES)]
            elif mdl in MODELS:
                s = s[s.model == mdl]
            cell = s.groupby(CELL33)[['precision', 'group_precision', 'nl_group_precision', 'twin_aware']].mean()
            ds = cell.groupby(level='dataset').mean()
            row = {'drift': drift, 'method': method, 'models': mdl or 'label-free', 'n_datasets': len(ds)}
            for col, nm in [('precision', 'strict'), ('group_precision', 'spearman_group'),
                            ('nl_group_precision', 'nl_group'), ('twin_aware', 'twin_aware')]:
                lo, hi = t_ci(ds[col])
                row.update({nm: ds[col].mean(), f'{nm}_lo': lo, f'{nm}_hi': hi})
            rows.append(row)
    tab = pd.DataFrame(rows)
    ch = R[R.method == 'random'].groupby(['drift', 'dataset']).chance.mean().groupby(level='drift').mean()
    tab['chance_strict'] = tab.drift.map(ch)
    # datasets on which each method (models averaged) is best on strict precision, per drift type
    best = []
    comp = ['ks', 'cond_ks', 'fslnet', 'domain_shap', 'perm_domain', 'aux_shap', 'dual', 'shap_profile', 'expl_shift']
    for drift in ['covariate', 'dependency', 'concept']:
        sub = R[(R.drift == drift) & R.method.isin(comp)]
        dsm = sub.groupby(CELL33 + ['method']).precision.mean().unstack('method').groupby(level='dataset').mean()
        mx = dsm.max(axis=1)
        for mth in comp:
            best.append({'drift': drift, 'method': mth, 'datasets_best_or_tied': int((dsm[mth] >= mx - 1e-9).sum())})
    return tab, pd.DataFrame(best)


def planted_by_condition_33(R):
    R = R.copy()
    R['twin_aware'] = R.precision + R.twin_share
    cell = R.groupby(CELL33 + ['method'])[['precision', 'group_precision', 'nl_group_precision', 'twin_aware']].mean()
    ds = cell.groupby(level=['dataset', 'arm', 'q', 'mag', 'method']).mean()
    g = ds.groupby(level=['arm', 'q', 'mag', 'method'])
    out = g.mean().add_suffix('_mean').join(g.std().add_suffix('_sd')).join(g.size().rename('n_datasets'))
    return out.reset_index()


def real_drift_table(res, nb, families=None):
    """Family-level mean precision per method under R_W and R_SHAP; KS under R_SHAP is
    scored against the matching oracle(s)."""
    res = add_ref(res)
    if families is not None:
        res = res[res.set_index(['dataset', 'family']).index.isin(families)]
    unit = ['dataset', 'family']
    rows = []
    for metric in ['precision', 'group_precision']:
        def fam_mean(filt, method):
            s = res[filt & (res.method == method)]
            return s.groupby(unit)[metric].mean()
        entries = {
            'KS | R_W': fam_mean(res.reference == 'R_W', 'ks'),
            'FSL-Net | R_W': fam_mean(res.reference == 'R_W', 'fslnet'),
            'domain-SHAP trees | R_W': fam_mean((res.reference == 'R_W') & res.model.isin(TREES), 'domain_shap'),
            'dual | R_W': fam_mean(res.reference == 'R_W', 'dual'),
            'explanation shift | R_W': fam_mean(res.reference == 'R_W', 'expl_shift'),
            'KS | R_SHAP trees': fam_mean(res.reference.isin(['R_SHAP_rf', 'R_SHAP_xgb']), 'ks'),
            'domain-SHAP trees | R_SHAP': fam_mean((res.ref == 'R_SHAP') & res.model.isin(TREES), 'domain_shap'),
        }
        for mdl in MODELS:
            entries[f'domain-SHAP {mdl} | R_W'] = fam_mean((res.reference == 'R_W') & (res.model == mdl), 'domain_shap')
            entries[f'domain-SHAP {mdl} | R_SHAP_{mdl}'] = fam_mean(res.reference == f'R_SHAP_{mdl}', 'domain_shap')
            entries[f'KS | R_SHAP_{mdl}'] = fam_mean(res.reference == f'R_SHAP_{mdl}', 'ks')
        gap = gap_diffs(res, unit, metric, TREES)
        entries['circularity gap (trees)'] = gap
        for mdl in MODELS:
            entries[f'circularity gap ({mdl})'] = gap_diffs(res, unit, metric, [mdl])
        for k, v in entries.items():
            lo, hi = t_ci(v)
            rows.append({'notebook': nb, 'metric': metric, 'quantity': k, 'n_families': len(v), 'mean': v.mean(),
                         't_lo': lo, 't_hi': hi})
    return pd.DataFrame(rows)


def real_families_31B(res):
    res = add_ref(res)
    unit = ['dataset', 'family']
    trees = oracle_rows(res, TREES)
    out = []
    for metric in ['precision', 'group_precision']:
        piv = res[trees].groupby(unit + ['ref', 'method'])[metric].mean().unstack('method')
        d = (piv['domain_shap'] - piv['ks']).unstack('ref')
        ks = piv['ks'].unstack('ref')
        ds = piv['domain_shap'].unstack('ref')
        t = pd.DataFrame({'metric': metric, 'KS_R_W': ks['R_W'], 'domSHAP_R_W': ds['R_W'], 'KS_R_SHAP': ks['R_SHAP'],
                          'domSHAP_R_SHAP': ds['R_SHAP'], 'domSHAP_minus_KS_R_W': d['R_W'],
                          'domSHAP_minus_KS_R_SHAP': d['R_SHAP'], 'gap': d['R_SHAP'] - d['R_W']})
        t['winner_R_W'] = np.where(t.domSHAP_minus_KS_R_W > 0, 'domain-SHAP', np.where(t.domSHAP_minus_KS_R_W < 0, 'KS', 'tie'))
        t['winner_R_SHAP'] = np.where(t.domSHAP_minus_KS_R_SHAP > 0, 'domain-SHAP', np.where(t.domSHAP_minus_KS_R_SHAP < 0, 'KS', 'tie'))
        t['reversal'] = (t.winner_R_W != t.winner_R_SHAP) & (t.winner_R_W != 'tie') & (t.winner_R_SHAP != 'tie')
        out.append(t.reset_index())
    return pd.concat(out, ignore_index=True)


def consistency_planted(R29, A32, R33):
    """Matched planted comparisons on strict precision, dataset level, in each notebook."""
    def filters(R):
        cov = R.arm.str.startswith('covariate')
        return {'cov': cov, 'dep': R.arm == 'dependency', 'con': R.arm == 'concept',
                'cov_trees': cov & R.model.isin(['none'] + TREES)}
    comps = [('KS - domain-SHAP (trees), covariate', 'ks', 'domain_shap', 'cov_trees', 'H1', 'A1', 'P1'),
             ('domain-SHAP - KS, dependency', 'domain_shap', 'ks', 'dep', 'H2', 'A2', 'P2'),
             ('FSL-Net - KS, dependency', 'fslnet', 'ks', 'dep', '-', 'A3', 'S1'),
             ('FSL-Net - domain-SHAP, dependency', 'fslnet', 'domain_shap', 'dep', '-H7', 'A7', 'S5'),
             ('aux-SHAP - KS, concept', 'aux_shap', 'ks', 'con', 'H4', 'A4', 'S2'),
             ('aux-SHAP - dual, concept', 'aux_shap', 'dual', 'con', '-H5', 'A5', 'S3'),
             ('KS - explanation shift, covariate', 'ks', 'expl_shift', 'cov', 'H8', 'A8', 'S4'),
             ('FSL-Net - KS, covariate', 'fslnet', 'ks', 'cov', 'H6', 'A6', '-'),
             ('cond-KS - KS, dependency', 'cond_ks', 'ks', 'dep', 'H3', '-', '-')]
    rows, per_ds = [], []
    cell = ['dataset', 'arm', 'q', 'mag', 'seed']
    for lab, f, r, fk, t29, t32, t33 in comps:
        row = {'comparison': lab, 'test_29': t29, 'test_32A': t32, 'test_33': t33}
        for nb, R in [('29', R29), ('32A', A32), ('33', R33)]:
            x = planted_diffs(R, cell, f, r, filters(R)[fk], 'precision').groupby(level='dataset').mean()
            row[f'mean_{nb}'] = x.mean()
            row[f'datasets_positive_{nb}'] = f'{int((x > 0).sum())}/{len(x)}'
            for dname, v in x.items():
                per_ds.append({'comparison': lab, 'notebook': nb, 'dataset': dname, 'diff': v})
        rows.append(row)
    pd_ = pd.DataFrame(per_ds)
    # same dataset in two notebooks (independent planted sets): agreement of sign
    return pd.DataFrame(rows), pd_


def power_table(ledger):
    """Smallest dz (mean / sd of the unit-level differences) detectable with 80% power
    at the first Holm step (alpha / m) and at the last (alpha)."""
    sel = ledger[ledger.unit.str.contains('pre-registered') & ~ledger.unit.str.contains('sensitivity')
                 & ledger.metric.isin(['precision', 'nl_group_precision'])]
    sel = sel[~((sel.notebook == '33') & (sel.metric == 'precision'))]
    rows = []
    cache = {}
    for r in sel.itertuples():
        for a_ in (ALPHA / r.holm_m, ALPHA):
            if (r.n_units, a_) not in cache:
                cache[(r.n_units, a_)] = mde_dz(r.n_units, a_)
        mde, mde_last = cache[(r.n_units, ALPHA / r.holm_m)], cache[(r.n_units, ALPHA)]
        rows.append({'notebook': r.notebook, 'test': r.test, 'metric': r.metric, 'unit': r.unit, 'n_units': r.n_units,
                     'holm_m': r.holm_m, 'alpha_first_step': ALPHA / r.holm_m, 'floor': floor_p(r.n_units),
                     'mde_dz_80': mde, 'mde_dz_80_last_holm_step': mde_last, 'observed_dz': r.dz, 'observed_sd': r.sd,
                     'mde_raw_80': mde * r.sd if np.isfinite(mde) and np.isfinite(r.sd) else np.inf,
                     'verdict': r.verdict})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# LaTeX
# --------------------------------------------------------------------------- #
def fmt_p(p):
    if not np.isfinite(p):
        return '--'
    if p < 0.001:
        return f'{p:.1e}'.replace('e-0', 'e-')
    return f'{p:.3f}'


def fmt_ci(lo, hi):
    if np.isnan(lo) or np.isnan(hi):
        return 'empty'
    f = lambda v: '$-\\infty$' if v == -np.inf else ('$\\infty$' if v == np.inf else f'{v:+.2f}')
    return f'[{f(lo)}, {f(hi)}]'


def latex_table(df, cols, header, caption, label, align=None):
    align = align or 'l' * len(cols)
    lines = ['\\begin{table}[t]', '\\centering', '\\small', f'\\caption{{{caption}}}', f'\\label{{{label}}}',
             f'\\begin{{tabular}}{{{align}}}', '\\toprule', ' & '.join(header) + ' \\\\', '\\midrule']
    for _, r in df.iterrows():
        lines.append(' & '.join(str(r[c]) for c in cols) + ' \\\\')
    lines += ['\\bottomrule', '\\end{tabular}', '\\end{table}', '']
    return '\n'.join(lines)


PRETTY = {'ks': 'KS', 'cond_ks': 'conditional KS', 'fslnet': 'FSL-Net', 'random': 'random',
          'domain_shap': 'domain-SHAP', 'perm_domain': 'permutation domain', 'aux_shap': 'aux-SHAP', 'dual': 'dual',
          'shap_profile': 'SHAP-profile shift', 'expl_shift': 'explanation shift'}


def tex(sv):
    return (str(sv).replace('_', r'\_').replace('R\\_SHAP', r'R\textsubscript{SHAP}').replace('R\\_W', r'R\textsubscript{W}')
            .replace('>=', r'$\geq$').replace(' | ', r' $\mid$ '))


def short_verdict(v):
    return (v.replace(' (could not reach significance: floor)', ' (floor)').replace('no significant difference', 'n.s.')
            .replace('fails (n.s.)', 'fails, n.s.').replace('focal higher', 'first higher').replace('ref higher', 'second higher'))


def build_latex(ledger, levels_tab, real_tab, fams, adj, lodo_s, per_model, chance_levels, loo31b):
    out = ['% Generated by update_code/34_final_statistics.py (analysis 34); do not edit by hand.',
           '% Needs \\usepackage{booktabs}.', '']
    # Table: pre-registered tests the paper relies on
    keep = [('33', 'dataset (pre-registered)', 'nl_group_precision', 'P1-P3 (primary)'),
            ('33', 'dataset (pre-registered)', 'nl_group_precision', 'S1-S5 (exploratory)'),
            ('31B', 'family (pre-registered)', 'precision', 'C1-C6'),
            ('31B', 'family (pre-registered)', 'precision', 'per-model C1-C3'),
            ('32B', 'post batch (pre-registered)', 'precision', 'B1-B5 + per-model gaps')]
    t = pd.concat([ledger[(ledger.notebook == nb) & (ledger.unit == u) & (ledger.metric == m) & (ledger.family == f)]
                   for nb, u, m, f in keep]).copy()
    t['nb'] = t.notebook
    t['lab'] = [tex(f'{a} {b}') for a, b in zip(t.test, t.label)]
    t['sgn'] = [f'{a}/{b}' for a, b in zip(t.n_pos, t.n_units)]
    t['Delta'] = t.delta.map(lambda v: f'{v:+.3f}')
    t['CI'] = [fmt_ci(a, b) for a, b in zip(t.ci_lo, t.ci_hi)]
    t['pe'], t['ph'], t['fl'] = t.p_exact.map(fmt_p), t.p_holm_exact.map(fmt_p), t.holm_floor.map(fmt_p)
    t['v'] = t.verdict.map(short_verdict)
    out.append(latex_table(t, ['nb', 'lab', 'sgn', 'Delta', 'CI', 'pe', 'ph', 'fl', 'v'],
                           ['NB', 'Test', '$+$/$n$', '$\\Delta$', '95\\% CI', '$p$', '$p_{\\mathrm{Holm}}$', 'Floor', 'Verdict'],
                           'Pre-registered tests the paper relies on. Units: datasets (notebook 33, NL-group precision), '
                           'attack families (31B, strict precision), Gas batches (32B). $p$: exact two-sided signed-rank test '
                           '(all sign patterns, mid-ranks for ties); the interval inverts the same test for every test; Floor: '
                           'smallest Holm-adjusted $p$ the test could attain over every order its full family allows. '
                           '``(floor)\'\': significance was unreachable.',
                           'tab:ledger', 'llrrlllll'))
    # Table: planted benchmark levels (notebook 33)
    rows = []
    order = [('ks', 'label-free'), ('cond_ks', 'label-free'), ('fslnet', 'label-free'), ('random', 'label-free'),
             ('domain_shap', 'trees'), ('domain_shap', 'mlp'), ('perm_domain', 'all'), ('aux_shap', 'all'), ('dual', 'all'),
             ('shap_profile', 'all'), ('expl_shift', 'all')]
    for method, models in order:
        g = levels_tab[(levels_tab.method == method) & (levels_tab.models == models)]
        name = PRETTY[method] + {'trees': ' (RF, XGBoost)', 'mlp': ' (MLP)', 'all': '', 'label-free': ''}[models]
        r = {'Method': name}
        for drift in ['covariate', 'dependency', 'concept']:
            gg = g[g.drift == drift].iloc[0]
            r[drift] = f'{gg.strict:.2f} / {gg.twin_aware:.2f} / {gg.nl_group:.2f}'
        rows.append(r)
    ch = chance_levels[(chance_levels.method == 'random') & (chance_levels.drift == 'covariate')].set_index('scoring').chance
    rows.append({'Method': 'chance level', **{d: f"{ch['strict']:.2f} / {ch['twin_aware']:.2f} / {ch['nl_group']:.2f}"
                                              for d in ['covariate', 'dependency', 'concept']}})
    out.append(latex_table(pd.DataFrame(rows), ['Method', 'covariate', 'dependency', 'concept'],
                           ['Method', 'Covariate', 'Dependency', 'Concept'],
                           'Planted benchmark (notebook 33, 16 datasets, 384 cells): mean precision@10 as strict / twin-aware / '
                           'NL-group. Each entry averages cells and model classes within a dataset, then the 16 datasets. '
                           'Chance: $10/d$, $20/d$ and the random ranking\'s NL-group score, averaged over datasets.',
                           'tab:planted', 'llll'))
    # Table: robustness of the primary tests (notebook 33)
    rb = []
    for tid in ['P1', 'P2', 'P3']:
        r = {'Test': tid}
        for metric, nm in [('nl_group_precision', 'NL'), ('precision', 'strict'), ('group_precision', 'Spearman')]:
            hit = ledger[(ledger.notebook == '33') & (ledger.unit == 'dataset (pre-registered)') & (ledger.metric == metric)
                         & (ledger.test == tid)]
            r[nm] = '--' if hit.empty else f'{hit.delta.iloc[0]:+.3f} ({fmt_p(hit.p_holm_exact.iloc[0])})'
        ls = lodo_s[(lodo_s.metric == 'nl_group_precision') & (lodo_s.test == tid)].iloc[0]
        r['LODO'] = (f"{ls.runs_significant}/{ls.runs} (every run {fmt_p(ls.worst_p_holm)})" if ls.worst_drop.startswith('any')
                     else f"{ls.runs_significant}/{ls.runs} (worst {fmt_p(ls.worst_p_holm)}, without {tex(ls.worst_drop)})")
        if tid in ('P1', 'P2'):
            pm = per_model[(per_model.metric == 'nl_group_precision') & per_model.test.str.startswith(tid + '-')]
            r['models'] = ', '.join(f"{t_.split('-')[1].upper().replace('XGB', 'XGB')} {d:+.2f}" for t_, d in zip(pm.test, pm.delta))
        else:
            r['models'] = '--'
        rb.append(r)
    out.append(latex_table(pd.DataFrame(rb), ['Test', 'NL', 'strict', 'Spearman', 'LODO', 'models'],
                           ['Test', 'NL-group', 'Strict', 'Spearman-group', 'Leave one dataset out', 'Per model (NL)'],
                           'Robustness of the primary tests of notebook 33: $\\Delta$ (Holm $p$, exact) under each scoring, '
                           'runs that stay significant when one dataset is left out (Holm over the three tests in each run), '
                           'and domain-SHAP from each model class (exploratory).', 'tab:robust', 'llllll'))
    # Table: real drift, references
    q = ['KS | R_W', 'domain-SHAP trees | R_W', 'FSL-Net | R_W', 'KS | R_SHAP trees', 'domain-SHAP trees | R_SHAP',
         'circularity gap (trees)', 'circularity gap (rf)', 'circularity gap (xgb)', 'circularity gap (mlp)']
    rt = real_tab[(real_tab.metric == 'precision') & real_tab.quantity.isin(q)]
    pr = rt.pivot_table(index='quantity', columns='notebook', values='mean').reindex(q)[['31B', '31', '30', '31 (all 10)', '30 (all 10)']]
    pr = pr.reset_index()
    pr['quantity'] = pr.quantity.map(tex)
    for c in pr.columns[1:]:
        pr[c] = pr[c].map(lambda v: f'{v:.3f}')
    out.append(latex_table(pr, list(pr.columns), ['Quantity', '31B', '31', '30', '31 (10 fam.)', '30 (10 fam.)'],
                           'Real family-arrival drift: family-level mean precision@10 under the Wasserstein reference '
                           '(R\\textsubscript{W}) and the domain-SHAP oracle reference (R\\textsubscript{SHAP}, tree models). '
                           '31B (row-independent roles) is primary; 30 and 31 are shown on the same nine families and on all ten.',
                           'tab:realdrift', 'lrrrrr'))
    # Table: per family
    f = fams[fams.metric == 'precision'].copy()
    for c in ['KS_R_W', 'domSHAP_R_W', 'KS_R_SHAP', 'domSHAP_R_SHAP', 'gap']:
        f[c] = f[c].map(lambda v: f'{v:.2f}')
    f['rev'] = np.where(f.reversal, 'yes', 'no')
    f['ds'] = f.dataset.map({'unsw_nb15': 'UNSW-NB15', 'cicids2017': 'CICIDS2017', 'cse_cic_ids2018': 'CSE-CIC-IDS2018'})
    out.append(latex_table(f, ['ds', 'family', 'KS_R_W', 'domSHAP_R_W', 'KS_R_SHAP', 'domSHAP_R_SHAP', 'gap', 'rev'],
                           ['Dataset', 'Family', 'KS', 'dSHAP', 'KS', 'dSHAP', 'Gap', 'Reversal'],
                           'Notebook 31B per family (tree models). Columns 3-4: scored against R\\textsubscript{W}; 5-6: against '
                           'R\\textsubscript{SHAP}. The winner reverses in 7 of 9 families.', 'tab:families', 'llrrrrrl'))
    # Table: 31B leave-one-out
    l = loo31b[loo31b.metric == 'precision']
    rr = []
    for tid in ['C1', 'C2', 'C3', 'C4', 'C5', 'C6']:
        fam_ = l[(l.left_out == 'family') & (l.test == tid)]
        ds_ = l[(l.left_out == 'dataset') & (l.test == tid)]
        rr.append({'Test': tid, 'fam': f"{int((fam_.p_holm_exact < ALPHA).sum())}/{len(fam_)}",
                   'famd': f"{fam_.delta.min():+.2f} to {fam_.delta.max():+.2f}",
                   'dsd': ', '.join(f"{d:+.2f}" for d in ds_.sort_values('dropped').delta),
                   'dspos': f"{int((ds_.delta > 0).sum())}/{len(ds_)}"})
    out.append(latex_table(pd.DataFrame(rr), ['Test', 'fam', 'famd', 'dspos', 'dsd'],
                           ['Test', 'Significant, one family out', '$\\Delta$ range', 'Same sign, one dataset out',
                            '$\\Delta$ without CICIDS / CSE / UNSW'],
                           'Notebook 31B leave-one-out (strict precision, Holm over C1-C6 in each run). With eight families '
                           'the Holm floor is 0.047; whether a test reaches it depends on the ranks and on the other tests of the '
                           'family, not only on the number of families in the predicted direction. With one dataset out (five to seven families) significance is unreachable and only the sign is informative.',
                           'tab:loo31b', 'lllll'))
    # Table: chance adjustment of the redundancy credit (P3)
    a = adj[adj.test.isin(['P3', 'T1'])].copy()
    a['Comparison'] = [tex(x) if t_ == 'P3' else tex(l.replace('covariate ', '').split(':')[0] + ': drifting minus null twins')
                       for t_, x, l in zip(a.test, a.scoring, a.label)]
    a['Adj'] = a.adjustment.map(lambda v: tex(v.replace('datasets with chance', 'group chance')))
    a['Delta'] = a.delta.map(lambda v: f'{v:+.3f}')
    a['CI'] = [fmt_ci(x, y) for x, y in zip(a.ci_lo, a.ci_hi)]
    a['pe'] = a.p_exact.map(fmt_p)
    a['sgn'] = [f'{x}/{y}' for x, y in zip(a.n_pos, a.n_units)]
    out.append(latex_table(a, ['Comparison', 'Adj', 'sgn', 'Delta', 'CI', 'pe'],
                           ['Comparison', 'Scale', '$+$/$n$', '$\\Delta$', '95\\% CI', '$p$'],
                           'Covariate drift, notebook 33: gain in KS precision when redundant or twin features are credited, '
                           'raw and chance-adjusted per dataset (post hoc, not pre-registered), and the share of drifting minus '
                           'non-drifting twins in the top 10, which needs no grouping.', 'tab:chance', 'llrrll'))
    return '\n'.join(out)


# --------------------------------------------------------------------------- #
def run(res_dir, out):
    """Run the whole audit on the results folder res_dir and write every output to out.
    Returns the main tables, for display in the notebook."""
    import scipy
    res_dir, out = Path(res_dir), Path(out)
    out.mkdir(parents=True, exist_ok=True)

    inputs = {'29': '29_planted_v2_raw.csv', '30': '30_real_drift_raw.csv', '31': '31_disjoint_raw.csv',
              '31B': '31B_rerun/31B_raw.csv', '32A': '32/32A_planted_raw.csv', '32B': '32/32B_gas_drift_raw.csv',
              '33': '33/33_raw.csv'}
    R29, R30, R31, R31B, A32, B32, R33 = (pd.read_csv(res_dir / inputs[k]) for k in ['29', '30', '31', '31B', '32A', '32B', '33'])

    # 1. ledger + verification
    ledger = pd.concat([ledger_planted_29(R29), ledger_real(R30, '30'), ledger_real(R31, '31'), ledger_real(R31B, '31B'),
                        ledger_planted_32(A32), ledger_gas(B32), ledger_33(R33)], ignore_index=True)
    ledger.to_csv(out / '34_ledger.csv', index=False)
    ver = verify(ledger, res_dir)
    ver.to_csv(out / '34_verification.csv', index=False)

    # 2. chance adjustment (post hoc)
    adj, chance_ds, levels, twins = chance_adjusted(R33)
    adj.to_csv(out / '34_chance_adjusted_tests.csv', index=False)
    chance_ds.to_csv(out / '34_chance_by_dataset.csv', index=False)
    levels.to_csv(out / '34_chance_adjusted_levels.csv', index=False)
    twins.to_csv(out / '34_twins_grouped_by_dataset.csv', index=False)

    pm33 = per_model_33(R33)
    pm33.to_csv(out / '34_per_model_33.csv', index=False)
    dep33 = dependency_pairs_33(R33)
    dep33.to_csv(out / '34_dependency_pairs_33.csv', index=False)

    # 3. leave-one-out
    lo33, lo33s = lodo_33(R33)
    lo33.to_csv(out / '34_lodo_33.csv', index=False)
    lo33s.to_csv(out / '34_lodo_33_summary.csv', index=False)
    loo31b = loo_real(R31B, '31B')
    loo31b.to_csv(out / '34_leave_one_out_31B.csv', index=False)

    # 4. power
    pw = power_table(ledger)
    pw.to_csv(out / '34_power.csv', index=False)

    # 5. descriptive publication tables
    levels_tab, best = planted_methods_33(R33)
    levels_tab.to_csv(out / '34_planted_methods_33.csv', index=False)
    best.to_csv(out / '34_planted_best_counts_33.csv', index=False)
    planted_by_condition_33(R33).to_csv(out / '34_planted_by_condition_33.csv', index=False)
    fam9 = set(map(tuple, R31B[['dataset', 'family']].drop_duplicates().to_numpy()))
    real_tab = pd.concat([real_drift_table(R31B, '31B'), real_drift_table(R31, '31', fam9), real_drift_table(R30, '30', fam9),
                          real_drift_table(R31, '31 (all 10)'), real_drift_table(R30, '30 (all 10)')], ignore_index=True)
    real_tab.to_csv(out / '34_real_drift_levels.csv', index=False)
    fams = real_families_31B(R31B)
    fams.to_csv(out / '34_real_drift_families_31B.csv', index=False)
    cons, cons_ds = consistency_planted(R29, A32, R33)
    cons.to_csv(out / '34_consistency_planted.csv', index=False)
    cons_ds.to_csv(out / '34_consistency_planted_by_dataset.csv', index=False)

    (out / '34_tables.tex').write_text(build_latex(ledger, levels_tab, real_tab, fams, adj, lo33s, pm33, levels, loo31b))
    json.dump({'inputs': {k: {'file': v, 'sha256': hashlib.sha256((res_dir / v).read_bytes()).hexdigest()}
                          for k, v in inputs.items()},
               'ledger_rows': len(ledger), 'verification_max_abs_diff_p': float(ver.abs_diff_p.max()),
               'verification_max_abs_diff_delta': float(ver.abs_diff_delta.max()),
               'verification_rows': len(ver),
               'versions': {'python': sys.version.split()[0], 'numpy': np.__version__, 'pandas': pd.__version__,
                            'scipy': scipy.__version__}}, open(out / '34_run_meta.json', 'w'), indent=2)
    print('ledger rows', len(ledger), '| verification rows', len(ver),
          '| max |dp|', ver.abs_diff_p.max(), '| max |d delta|', ver.abs_diff_delta.max())
    return {'ledger': ledger, 'verification': ver, 'chance': adj, 'chance_levels': levels, 'per_model_33': pm33,
            'dependency_pairs_33': dep33, 'lodo_33': lo33s, 'loo_31B': loo31b, 'power': pw, 'planted_levels': levels_tab, 'real_levels': real_tab,
            'families_31B': fams}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()
    run(a.results, a.out)


if __name__ == '__main__':
    main()
