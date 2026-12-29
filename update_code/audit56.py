"""Notebook 56: final statistical and reproducibility audit of Paper 1 (notebooks 29-34 and 51-55).

Read-only: every original output is opened for reading; 56 writes only to its own folder (results/56). The statistics
come from audit56_lib.py, written for this audit (no import of dmkd_lib, dmkd_lib_ext or 34_final_statistics.py).
Unit differences are rebuilt here from the raw result files with exact rational arithmetic, so signs, ties and
thresholds are exact. Implementation plan: reports/advisor_notes/PLAN_56_implementation.md.

Outputs go to results/56/<run-id>/; a run folder is resumed only if the audit code and every input file are unchanged.
Every check carries a decision (PASS, REPORT, CORRECT, UNAVAILABLE, BLOCK) as in PLAN_56 section 4.
Sections:
  A  data integrity and completeness (all notebooks), file manifest, leakage between roles
  B  two calculation paths for 54 and 55 (saved tables vs saved per-feature score vectors)
  C  statistical ledger: every test and leave-one-out rerun recomputed and compared with the original value
  D  real drift and reference switching (31B, gas, 51, 54)
  E  notebook 55: planted-truth integrity (structural, and value-level where the pools can be rebuilt)
  F  robustness and controls
  G  FSL-Net pre-training (documentation table + conclusions without FSL-Net)
  H  claims register checks (manuscript numbers against the recomputed evidence)
  I  package: CSV outputs, deviations and RESULTS_56.md
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit56_lib as A  # noqa: E402

DEN = 2520            # lcm(1..10): every precision@K with K <= 10 is a whole multiple of 1/2520
TOL = 1e-9
ALPHA = F(1, 20)
TREES, MODELS = ['rf', 'xgb'], ['rf', 'xgb', 'mlp']

# files of each notebook, relative to the results root (Drive: PhD_IDS_research/paper1_drift_localization/results)
FILES = {
    '29': {'raw': '29_planted_v2_raw.csv', 'tests': '29_planted_v2_tests_recomputed.csv'},
    '30': {'raw': '30_real_drift_raw.csv', 'tests': '30_real_drift_tests_recomputed.csv'},
    '31': {'raw': '31_disjoint_raw.csv', 'tests': '31_tests_recomputed.csv'},
    '31B': {'raw': '31B_rerun/31B_raw.csv', 'tests': '31B_rerun/31B_tests.csv', 'row_ids': '31B_rerun/31B_row_ids'},
    '32A': {'raw': '32/32A_planted_raw.csv', 'tests': '32/32A_planted_tests.csv'},
    '32B': {'raw': '32/32B_gas_drift_raw.csv', 'tests': '32/32B_gas_drift_tests.csv'},
    '33': {'raw': '33/33_raw.csv', 'tests': '33/33_tests.csv'},
    '34': {'ledger': '34/34_ledger.csv'},
    '51': {'raw': '51/51_raw.csv', 'tests': '51/51_tests.csv', 'lodo': '51/51_leave_one_dataset_out.csv',
           'direction': '51/51_direction_by_dataset.csv', 'rw_stability': '51/51_rw_stability.csv'},
    '52': {'raw': '52/52_raw.csv', 'tests': '52/52_tests.csv', 'lodo': '52/52_leave_one_dataset_out.csv',
           'direction': '52/52_direction_by_dataset.csv', 'agreement': '52/52_agreement.csv'},
    '53': {'raw': '53/53_raw.csv', 'tests': '53/53_tests.csv', 'lodo': '53/53_leave_one_dataset_out.csv',
           'direction': '53/53_direction_by_dataset.csv'},
    '54': {'dir': '54'},
    '55': {'dir': '55'},
}
EXPECTED_ROWS = {'29': 4620, '30': 5200, '31': 5200, '31B': 4680, '32A': 2970, '32B': 2080, '33': 8448,
                 '51': 9120, '52': 3584, '53': 3072, '54': 5400, '55': 5376}
EXPECTED_TESTS = {'34': 292, '51': 72, '52': 68, '53': 84, '54': 24, '55': 26}
EXPECTED_LOO = {'51': 45, '52': 64, '53': 80, '54': 72, '55': 64}
KEYS = {'29': ['dataset', 'arm', 'q', 'mag', 'seed', 'model', 'method'],
        '30': ['dataset', 'family', 'p', 'seed', 'model', 'method', 'reference'],
        '31': ['dataset', 'family', 'p', 'seed', 'model', 'method', 'reference'],
        '31B': ['dataset', 'family', 'p', 'seed', 'model', 'method', 'reference'],
        '32A': ['dataset', 'arm', 'q', 'mag', 'seed', 'model', 'method'],
        '32B': ['dataset', 'post_batch', 'seed', 'model', 'method', 'reference'],
        '33': ['dataset', 'arm', 'q', 'mag', 'seed', 'model', 'method'],
        '51': ['dataset', 'event', 'p', 'seed', 'model', 'method', 'reference'],
        '52': ['dataset', 'arm', 'q', 'mag', 'seed', 'model', 'method'],
        '53': ['dataset', 'arm', 'q', 'mag', 'model', 'method'],
        '54': ['dataset', 'family', 'p', 'seed', 'model', 'method', 'reference']}
CELL_OF = {'29': ['dataset', 'arm', 'q', 'mag', 'seed'], '32A': ['dataset', 'arm', 'q', 'mag', 'seed'],
           '33': ['dataset', 'arm', 'q', 'mag', 'seed'], '52': ['dataset', 'arm', 'q', 'mag', 'seed'],
           '53': ['dataset', 'arm', 'q', 'mag'], '30': ['dataset', 'family', 'p', 'seed'],
           '31': ['dataset', 'family', 'p', 'seed'], '31B': ['dataset', 'family', 'p', 'seed'],
           '32B': ['dataset', 'post_batch', 'seed'], '51': ['dataset', 'event', 'p', 'seed'],
           '54': ['dataset', 'family', 'p', 'seed']}
DATASETS16 = ['unsw_nb15', 'cicids2017', 'cse_cic_ids2018', 'higgs', 'miniboone', 'gas_drift', 'bank32nh', 'puma32H',
              'ailerons', 'satimage', 'gesture_phase', 'numerai', 'eye_movements', 'superconduct', 'jannis', 'creditcard']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ffloat(v):
    return A.to_float(v)


# --------------------------------------------------------------------------- #
# the audit object: collects checks, ledger rows and other outputs
# --------------------------------------------------------------------------- #
class Audit:
    def __init__(self, res, out, synthetic55=False, verbose=True):
        self.res, self.out = Path(res), Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.synthetic55 = synthetic55
        self.verbose = verbose
        self.checks, self.ledger, self.scorediff, self.sens, self.controls = [], [], [], [], []
        self.manifest, self.deviations, self.notes = [], [], []
        self.aff_pending = []          # 55 rows whose affected-set membership needs original-precision correlations
        self.ci_shape = []             # accepted-set shape per test (page 14 of the manuscript)
        self.cache = {}

    # ---- bookkeeping ----
    def log(self, *a):
        if self.verbose:
            print(*a, flush=True)

    def check(self, section, item, ok, expected='', observed='', category='', detail=''):
        ok = bool(ok)
        if not ok and getattr(self, 'pending55', False) and (item.split(':')[0].strip().startswith('55')
                                                             or item.startswith('expected count: 55')):
            category = 'pending export'      # 55 not yet fully exported: never read as an error or a failed prediction
        self.checks.append({'section': section, 'item': item, 'status': 'pass' if ok else 'FAIL',
                            'expected': str(expected)[:300], 'observed': str(observed)[:300],
                            'category': '' if ok else (category or 'error'), 'detail': str(detail)[:500]})
        if not ok:
            self.log(f'  FAIL [{section}] {item}: expected {expected}, observed {observed} {detail}')
        return ok

    def path(self, nb, key):
        rel = FILES[nb].get(key)
        return None if rel is None else self.res / rel

    def csv(self, nb, key):
        k = (nb, key)
        if k not in self.cache:
            p = self.path(nb, key)
            self.cache[k] = pd.read_csv(p) if p is not None and p.exists() else None
        return self.cache[k]

    def nbdir(self, nb):
        return self.res / FILES[nb]['dir']


# --------------------------------------------------------------------------- #
# exact helpers on result tables
# --------------------------------------------------------------------------- #
def exact_num(au, df, col, section, label, den=DEN):
    """Integer numerators of df[col] * den; checks that every value is finite, in [0, 1] and an exact multiple of
    1/den (a precision@K value)."""
    v = df[col].to_numpy(float)
    fin = np.isfinite(v)
    num = np.rint(np.where(fin, v, 0) * den)
    exact = fin & (np.abs(v * den - num) <= 1e-6 * den) & (v >= 0) & (v <= 1)
    au.check(section, f'{label}: {col} finite, in [0, 1], a multiple of 1/K', exact.all(), len(v), int(exact.sum()),
             'invalid precision values', '' if exact.all() else str(df[~exact].head(3).to_dict('records')))
    return num.astype(np.int64)


def group_mean(df, keys, numcol, den=DEN):
    """{key tuple: exact mean of numcol/den}; pandas sorts the keys."""
    g = df.groupby(keys, sort=True)[numcol].agg(['sum', 'count'])
    out = {}
    for k, s, c in zip(g.index, g['sum'].to_numpy(), g['count'].to_numpy()):
        out[k if isinstance(k, tuple) else (k,)] = F(int(s), int(c) * den)
    return out


def method_pivot(df, unit, numcol):
    """{unit tuple: {method: exact mean over the unit's rows}}"""
    m = group_mean(df, list(unit) + ['method'], numcol)
    out = {}
    for k, v in m.items():
        out.setdefault(k[:-1], {})[k[-1]] = v
    return out


def diff_units(df, unit, focal, base, numcol):
    piv = method_pivot(df, unit, numcol)
    return {u: d[focal] - d[base] for u, d in sorted(piv.items()) if focal in d and base in d}


def gap_units(df, unit, focal, base, ref_hi, numcol, refcol='ref', ref_lo='R_W'):
    m = group_mean(df, list(unit) + [refcol, 'method'], numcol)
    g = {}
    for k, v in m.items():
        g.setdefault(k[:-2], {}).setdefault(k[-2], {})[k[-1]] = v
    out = {}
    for u, byref in sorted(g.items()):
        if all(r in byref and focal in byref[r] and base in byref[r] for r in (ref_hi, ref_lo)):
            out[u] = (byref[ref_hi][focal] - byref[ref_hi][base]) - (byref[ref_lo][focal] - byref[ref_lo][base])
    return out


def agg_units(cell_diffs, level=0):
    """Mean of cell-level differences within the first `level + 1` key fields (dataset = level 0)."""
    acc = {}
    for k, v in cell_diffs.items():
        acc.setdefault(k[:level + 1], []).append(v)
    return {k: sum(v, F(0)) / len(v) for k, v in sorted(acc.items())}


def vec(d):
    return [d[k] for k in sorted(d)]


# --------------------------------------------------------------------------- #
# comparing a recomputed test with its original row
# --------------------------------------------------------------------------- #
def close(a, b, tol=TOL):
    a, b = ffloat(a), ffloat(b)
    if math.isnan(a) and math.isnan(b):
        return True
    if math.isinf(a) or math.isinf(b):
        return a == b
    return abs(a - b) <= tol * max(1.0, abs(b))


PRIMARY_SCORING = {'29': 'precision', '30': 'precision', '31': 'precision', '31B': 'precision', '32A': 'precision',
                   '32B': 'precision', '33': 'nl_group_precision', '51': 'precision', '52': 'nl_group_precision',
                   '53': 'nl_group_precision', '54': 'strict', '55': 'strict'}
SUPERSEDED = {'30': 'superseded by 31 and 31B (reference and evaluation rows could overlap)',
              '31': 'superseded by 31B (oracle training and holdout parts could share original rows)'}


def role_of(source, family, test, metric, unit, loo=''):
    """PLAN_56 F: historical / superseded / primary / exploratory / sensitivity / negative-control / post hoc.
    Returns three labels: standing (historical, superseded or new), role (primary, exploratory, sensitivity,
    descriptive or leave-one-out) and scoring (primary or secondary scoring rule of that pre-registration).
    No row of these test files is post hoc or a negative control: post hoc analyses (51 stability filter, 52 IDS
    note, 31B Attempted counts) and the 55 concept control are kept in 56_sensitivity.csv and 56_controls.csv."""
    nb = source.split('(')[-1].rstrip(')') if source.startswith('34 ledger') else source.split()[0]
    fl, u, m = str(family).lower(), str(unit).lower(), str(metric).lower()
    standing = SUPERSEDED.get(nb, 'historical (29-34)') if source.startswith('34 ledger') else 'new (51-55)'
    if loo:
        role = 'leave-one-out rerun'
    elif 'assumes independen' in u or 'assumes independen' in m or u.startswith('cell (secondary'):
        role = 'descriptive (assumes independent cells)'
    elif 'sensitivity' in u or 'secondary' in u or 'robustness' in fl:
        role = 'sensitivity'
    elif 'explor' in fl or fl.startswith('s1-s5') or nb == '54' and str(test).startswith('E'):
        role = 'exploratory'
    else:
        role = 'primary (pre-registered)' if nb != '54' else 'pre-registered primary follow-up test'
    prim = PRIMARY_SCORING.get(nb)
    if prim == 'strict':
        primary = ('strict' in m and 'group' not in m and 'chance' not in m and 'recall' not in m)
    else:
        primary = m.split(',')[0].strip() == prim
    scoring = 'primary scoring' if primary else 'secondary scoring'
    return {'standing': standing, 'role': role, 'scoring': scoring}


def compare_row(au, source, family, test, metric, unit, mine, orig, colmap=None, direction='pos', loo=''):
    """One ledger row: original and recomputed values side by side; status and category of any difference."""
    cm = {'mean': 'delta', 'p': 'p', 'p_holm': 'p_holm', 'hl': 'hl', 'ci_lo': 'ci_lo', 'ci_hi': 'ci_hi',
          'floor': 'floor', 'n_units': 'n_units', 'n_nonzero': 'n_nonzero', 'n_pos': 'n_pos', 'n_neg': 'n_neg'}
    cm.update(colmap or {})
    row = {'source': source, 'family': family, 'test': test, 'metric': metric, 'unit': unit, 'leave_out': loo,
           'direction': direction}
    probs = []
    for k, oc in cm.items():
        nv = mine.get(k)
        ov = orig.get(oc, np.nan) if orig is not None else np.nan
        row[f'new_{k}'] = ffloat(nv) if not isinstance(nv, (int, np.integer)) else int(nv)
        row[f'orig_{k}'] = ov
        if orig is None or oc not in orig or (isinstance(ov, float) and math.isnan(ov) and nv is None):
            continue
        if k in ('n_units', 'n_nonzero', 'n_pos', 'n_neg'):
            if int(ov) != int(nv):
                probs.append(k)
        elif not close(nv, ov):
            probs.append(k)
    row['new_n_tie'] = mine.get('n_tie')
    row['new_p_exact_fraction'] = mine.get('p_exact_fraction')
    row['new_p_fraction'] = str(mine['p']) if isinstance(mine.get('p'), F) else ''
    row['new_ci_contiguous'] = mine.get('ci_contiguous')
    row['new_ci_shape'] = mine.get('ci_shape', '')
    oc = orig.get('ci_contiguous', np.nan) if orig is not None else np.nan
    row['orig_ci_contiguous'] = oc
    row['ci_shape_note'] = ''
    if not (isinstance(oc, float) and math.isnan(oc)) and mine.get('ci_contiguous') is not None \
            and str(oc).lower() in ('true', 'false') and (str(oc).lower() == 'true') != bool(mine['ci_contiguous']):
        # the original analysis (34) rounded unit differences to 1e-10 before inverting the test; check that this
        # rounding alone reproduces the original shape of the accepted set
        xr = [F(repr(round(float(v), 10))) for v in mine.get('_x', [])]
        r = A.confidence_set(xr, shape=True) if xr else None
        row['ci_shape_note'] = ('original shape reproduced with differences rounded to 1e-10 as in 34 '
                                f'({r[3]}); exact arithmetic gives {mine.get("ci_shape")}'
                                if r is not None and r[2] == (str(oc).lower() == 'true') else
                                'original shape NOT reproduced by rounding to 1e-10')
    row['new_holm_floor'] = ffloat(mine.get('holm_floor'))
    row['new_holm_floor_first_step'] = ffloat(mine.get('holm_floor_first_step'))
    row.update(role_of(source, family, test, metric, unit, loo))
    row['new_verdict'] = verdict(mine, direction)
    if orig is not None:
        o = {'p_holm': orig.get(cm['p_holm'], np.nan), 'mean': orig.get(cm['mean'], np.nan),
             'hl': orig.get(cm['hl'], np.nan)}
        row['orig_verdict'] = verdict(o, direction)
    else:
        row['orig_verdict'] = ''
    if orig is None:
        status, cat = 'no original row', 'unavailable evidence'
    elif not probs:
        status, cat = 'match', ''
    else:
        counts_only = set(probs) <= {'n_pos', 'n_neg', 'n_nonzero'}
        status = 'differs: ' + ','.join(probs)
        if row['orig_verdict'] != row['new_verdict']:
            cat = 'changed conclusion'
        elif counts_only:
            cat = 'direction count'
        elif all(abs(ffloat(mine.get(k)) - ffloat(orig.get(cm[k]))) <= 1e-6 for k in probs if k not in
                 ('n_units', 'n_nonzero', 'n_pos', 'n_neg')) and not (set(probs) & {'n_units', 'n_nonzero', 'n_pos', 'n_neg'}):
            cat = 'rounding'
        else:
            cat = 'numerical difference'
    row['status'], row['category'] = status, cat
    au.ledger.append(row)
    return row


def verdict(r, direction='pos'):
    p, m = ffloat(r.get('p_holm')), r.get('hl') if r.get('hl') is not None else r.get('mean')
    m = ffloat(m)
    if math.isnan(p):
        return 'unavailable'
    sig = p < 0.05
    if direction in ('pos', 'directional'):
        return 'holds' if sig and m > 0 else ('reversed' if sig and m < 0 else 'not significant')
    if direction == 'not_higher':
        return 'fails (focal higher)' if sig and m > 0 else 'holds'
    if direction == 'equal':
        return 'fails (difference)' if sig else 'holds (no difference)'
    return ('focal higher' if m > 0 else 'reference higher') if sig else 'no significant difference'


def run_family(tests, alpha=ALPHA):
    """tests: list of (name, vector). Returns {name: stats} with Holm within the list and the family-aware floor."""
    out = {}
    for name, x in tests:
        out[name] = A.unit_test(x, alpha) if len(x) else {'n_units': 0, 'n_nonzero': 0, 'n_pos': 0, 'n_neg': 0,
                                                            'n_tie': 0, 'mean': None, 'hl': None, 'p': F(1),
                                                            'floor': F(1), 'ci_lo': None, 'ci_hi': None}
        out[name]['_x'] = x                  # kept for the contiguity cross-check in compare_row
    names = [n for n, _ in tests]
    adj = A.holm([out[n]['p'] for n in names])
    hf = A.holm_floor([out[n]['floor'] for n in names])
    m = len(names)
    for n, a, h in zip(names, adj, hf):
        out[n]['p_holm'] = a
        out[n]['holm_floor'] = h
        out[n]['holm_floor_first_step'] = min(F(1), m * out[n]['floor'])
    return out


# =========================================================================== #
# C. statistical ledger
# =========================================================================== #
def _orig(df, **eq):
    if df is None:
        return None
    m = np.ones(len(df), bool)
    for k, v in eq.items():
        m &= (df[k] == v).to_numpy()
    if m.sum() != 1:
        return None
    return df[m].iloc[0].to_dict()


def _first(s):
    return s.split(' ')[0]


def add_metric_nums(au, R, nb, metrics):
    for m in metrics:
        R['n_' + m] = exact_num(au, R, m, 'C', f'{nb} raw')
    return R


def ledger_34(au):
    """The 292 rows of analysis 34's ledger (notebooks 29, 30, 31, 31B, 32A, 32B, 33), rebuilt from the raw files."""
    L34 = au.csv('34', 'ledger')
    if not au.check('C', '34 ledger present', L34 is not None, 'file', 'missing', 'unavailable evidence'):
        return
    au.check('C', '34 ledger rows', len(L34) == EXPECTED_TESTS['34'], EXPECTED_TESTS['34'], len(L34), 'unexpected rows')
    n_before = len(au.ledger)

    def emit(nb, fam, ulab, metric, spec):
        res = run_family([(tid, vec(fn())) for tid, _, _, fn in spec])
        for tid, label, direction, _ in spec:
            o = _orig(L34, notebook=nb, family=fam, unit=ulab, metric=metric, test=tid)
            compare_row(au, f'34 ledger ({nb})', fam, tid, metric, ulab, res[tid], o,
                        {'p': 'p_exact', 'p_holm': 'p_holm_exact'}, direction)

    # planted benchmarks 29 and 32A
    for nb, T, units in [
        ('29', [('H1', 'pos', 'ks', 'domain_shap', 'cov_trees'), ('H2', 'pos', 'domain_shap', 'ks', 'dep'),
                ('H3', 'pos', 'cond_ks', 'ks', 'dep'), ('H4', 'pos', 'aux_shap', 'ks', 'con'),
                ('H5', 'not_higher', 'dual', 'aux_shap', 'con'), ('H6', 'none', 'fslnet', 'ks', 'cov'),
                ('H7', 'pos', 'domain_shap', 'fslnet', 'dep'), ('H8', 'pos', 'ks', 'expl_shift', 'cov'),
                ('H9', 'pos', 'expl_shift', 'ks', 'con'), ('H10', 'equal', 'perm_domain', 'domain_shap', 'dep')],
         [('cell (pre-registered)', None), ('dataset (sensitivity)', 0)]),
        ('32A', [('A1', 'pos', 'ks', 'domain_shap', 'cov_trees'), ('A2', 'pos', 'domain_shap', 'ks', 'dep'),
                 ('A3', 'pos', 'fslnet', 'ks', 'dep'), ('A4', 'pos', 'aux_shap', 'ks', 'con'),
                 ('A5', 'pos', 'aux_shap', 'dual', 'con'), ('A6', 'none', 'fslnet', 'ks', 'cov'),
                 ('A7', 'pos', 'fslnet', 'domain_shap', 'dep'), ('A8', 'pos', 'ks', 'expl_shift', 'cov')],
         [('cell (pre-registered)', None), ('dataset x condition (pre-registered sensitivity)', 3),
          ('dataset (sensitivity)', 0)])]:
        R = au.csv(nb, 'raw')
        if not au.check('C', f'{nb} raw present', R is not None, 'file', 'missing', 'unavailable evidence'):
            continue
        R = add_metric_nums(au, R.copy(), nb, ['precision', 'group_precision'])
        cov = R.arm.str.startswith('covariate')
        filt = {'cov': cov, 'dep': R.arm == 'dependency', 'con': R.arm == 'concept',
                'cov_trees': cov & R.model.isin(['none'] + TREES)}
        cell = CELL_OF[nb]
        fam = 'H1-H10' if nb == '29' else 'A1-A8'
        for metric in ['precision', 'group_precision']:
            for ulab, lev in units:
                spec = []
                for tid, d, f, r, fl in T:
                    def fn(f=f, r=r, fl=fl, lev=lev):
                        c = diff_units(R[filt[fl]], cell, f, r, 'n_' + metric)
                        return c if lev is None else agg_units(c, lev)
                    spec.append((tid, '', d, fn))
                emit(nb, fam, ulab, metric, spec)

    # real drift 30, 31, 31B and gas 32B
    def prep_real(nb):
        R = au.csv(nb, 'raw')
        if R is None:
            return None
        R = add_metric_nums(au, R.copy(), nb, ['precision', 'group_precision'])
        R['ref'] = np.where(R.reference.str.startswith('R_SHAP'), 'R_SHAP', 'R_W')
        return R

    def orows(R, models):
        keep = {'R_W'} | {f'R_SHAP_{m}' for m in models}
        return R.model.isin(models) | ((R.model == 'none') & R.reference.isin(keep))

    for nb in ['30', '31', '31B']:
        R = prep_real(nb)
        if not au.check('C', f'{nb} raw present', R is not None, 'file', 'missing', 'unavailable evidence'):
            continue
        units = ([(['dataset', 'family', 'p', 'seed'], 'family x prevalence x seed (pre-registered)'),
                  (['dataset', 'family'], 'family (sensitivity)')] if nb == '30' else
                 [(['dataset', 'family'], 'family (pre-registered)'),
                  (['dataset', 'family', 'p'], 'family x prevalence (sensitivity)')])
        tr, al = orows(R, TREES), orows(R, MODELS)
        for unit, ulab in units:
            for metric in ['precision', 'group_precision']:
                n = 'n_' + metric
                pooled = [
                    ('C1', '', 'pos', lambda: diff_units(R[(R.ref == 'R_SHAP') & tr], unit, 'domain_shap', 'ks', n)),
                    ('C2', '', 'pos', lambda: diff_units(R[(R.ref == 'R_W') & tr], unit, 'ks', 'domain_shap', n)),
                    ('C3', '', 'pos', lambda: gap_units(R[tr], unit, 'domain_shap', 'ks', 'R_SHAP', n)),
                    ('C4', '', 'none', lambda: diff_units(R[(R.ref == 'R_W') & al], unit, 'fslnet', 'ks', n)),
                    ('C5', '', 'not_higher', lambda: diff_units(R[(R.ref == 'R_W') & al], unit, 'dual', 'domain_shap', n)),
                    ('C6', '', 'pos', lambda: diff_units(R[(R.ref == 'R_W') & al], unit, 'ks', 'expl_shift', n))]
                emit(nb, 'C1-C6', ulab, metric, pooled)
                if nb != '30':
                    pm = []
                    for mdl in MODELS:
                        om = orows(R, [mdl])
                        pm += [(f'C1-{mdl}', '', 'none' if mdl == 'rf' else 'pos',
                                lambda om=om: diff_units(R[(R.ref == 'R_SHAP') & om], unit, 'domain_shap', 'ks', n)),
                               (f'C2-{mdl}', '', 'none' if mdl == 'mlp' else 'pos',
                                lambda om=om: diff_units(R[(R.ref == 'R_W') & om], unit, 'ks', 'domain_shap', n)),
                               (f'C3-{mdl}', '', 'pos', lambda om=om: gap_units(R[om], unit, 'domain_shap', 'ks', 'R_SHAP', n))]
                    emit(nb, 'per-model C1-C3', ulab, metric, pm)
    B = prep_real('32B')
    if au.check('C', '32B raw present', B is not None, 'file', 'missing', 'unavailable evidence'):
        tr, al = orows(B, TREES), orows(B, MODELS)
        unit = ['post_batch']
        for metric in ['precision', 'group_precision']:
            n = 'n_' + metric
            spec = [('B1', '', 'pos', lambda: diff_units(B[(B.ref == 'R_SHAP') & tr], unit, 'domain_shap', 'ks', n)),
                    ('B2', '', 'pos', lambda: diff_units(B[(B.ref == 'R_W') & tr], unit, 'ks', 'domain_shap', n)),
                    ('B4', '', 'none', lambda: diff_units(B[(B.ref == 'R_W') & al], unit, 'fslnet', 'ks', n)),
                    ('B5', '', 'none', lambda: diff_units(B[(B.ref == 'R_W') & al], unit, 'dual', 'domain_shap', n)),
                    ('B3', '', 'pos', lambda: gap_units(B[tr], unit, 'domain_shap', 'ks', 'R_SHAP', n))]
            spec += [(f'B3-{m}', '', 'pos', lambda m=m: gap_units(B[orows(B, [m])], unit, 'domain_shap', 'ks', 'R_SHAP', n))
                     for m in MODELS]
            emit('32B', 'B1-B5 + per-model gaps', 'post batch (pre-registered)', metric, spec)

    # notebook 33
    R = au.csv('33', 'raw')
    if au.check('C', '33 raw present', R is not None, 'file', 'missing', 'unavailable evidence'):
        R = add_metric_nums(au, R.copy(), '33', ['precision', 'group_precision', 'nl_group_precision'])
        cov = R.arm.str.startswith('covariate')
        flt = {'cov': cov, 'dep': R.arm == 'dependency', 'con': R.arm == 'concept',
               'cov_trees': cov & R.model.isin(['none'] + TREES)}
        cell = CELL_OF['33']

        def nlms():
            s = R[cov & (R.method == 'ks')]
            a = group_mean(s, cell, 'n_nl_group_precision')
            b = group_mean(s, cell, 'n_group_precision')
            return {k: a[k] - b[k] for k in sorted(a)}
        primary = [('P1', 'pos', 'ks', 'domain_shap', 'cov_trees'), ('P2', 'pos', 'domain_shap', 'ks', 'dep'),
                   ('P3', 'pos', 'nl_minus_spearman', None, 'cov')]
        secondary = [('S1', 'pos', 'fslnet', 'ks', 'dep'), ('S2', 'pos', 'aux_shap', 'ks', 'con'),
                     ('S3', 'pos', 'aux_shap', 'dual', 'con'), ('S4', 'pos', 'ks', 'expl_shift', 'cov'),
                     ('S5', 'pos', 'fslnet', 'domain_shap', 'dep')]
        for fam, T in [('P1-P3 (primary)', primary), ('S1-S5 (exploratory)', secondary)]:
            for metric in ['nl_group_precision', 'precision', 'group_precision']:
                T_ = [t for t in T if not (metric != 'nl_group_precision' and t[2] == 'nl_minus_spearman')]
                for ulab, agg in [('dataset (pre-registered)', True), ('cell (assumes independent cells)', False)]:
                    spec = []
                    for tid, d, f, r, fl in T_:
                        def fn(f=f, r=r, fl=fl, agg=agg, metric=metric):
                            c = nlms() if f == 'nl_minus_spearman' else diff_units(R[flt[fl]], cell, f, r, 'n_' + metric)
                            return agg_units(c, 0) if agg else c
                        spec.append((tid, '', d, fn))
                    emit('33', fam, ulab, metric, spec)
    n_new = len(au.ledger) - n_before
    au.check('C', '34 ledger: every row recomputed', n_new == len(L34), len(L34), n_new, 'unexpected rows')


def ci_shape_report(au):
    """Interval statements of the draft paper (its page 14), regenerated from the corrected (exact) ledger: the number
    of non-contiguous accepted sets among the 292 tests of 34 (34 flagged 9), empty sets (2 expected, cell level in
    29), whether every interval excludes zero exactly when p < 0.05, and for the 76 dataset-level tests of 52/53 the
    number of non-contiguous sets (0 expected) and of tests with p < 0.05 and an interval end exactly at zero (A3, T4
    and U3 under strict precision expected)."""
    L = pd.DataFrame(au.ledger)
    if L.empty or 'new_ci_shape' not in L:
        return
    L = L[L.source.str.startswith('34 ledger') | L.source.isin(['52', '53'])].copy()

    def pexact(r):
        return F(r.new_p_fraction) if isinstance(r.new_p_fraction, str) and r.new_p_fraction else F(repr(float(r.new_p)))
    L['p_below_alpha'] = [pexact(r) < A.ALPHA for r in L.itertuples()]
    lo, hi = L.new_ci_lo.astype(float), L.new_ci_hi.astype(float)
    L['empty_set'] = lo.isna() & hi.isna()
    L['zero_excluded'] = L.empty_set | (lo > 0) | (hi < 0)
    L['zero_endpoint'] = (lo == 0) | (hi == 0)
    L['zero_rule_ok'] = L.zero_excluded == L.p_below_alpha
    L['noncontiguous_new'] = L.new_ci_contiguous.map(lambda v: v is False or str(v) == 'False')
    L['noncontiguous_orig'] = L.orig_ci_contiguous.map(lambda v: str(v) == 'False')
    cols = ['source', 'family', 'test', 'metric', 'unit', 'new_p', 'new_ci_lo', 'new_ci_hi', 'orig_ci_lo', 'orig_ci_hi',
            'orig_ci_contiguous', 'new_ci_contiguous', 'new_ci_shape', 'ci_shape_note', 'empty_set', 'p_below_alpha',
            'zero_excluded', 'zero_endpoint', 'zero_rule_ok']
    au.ci_shape = L[cols + ['noncontiguous_new', 'noncontiguous_orig']].to_dict('records')

    def name(r):
        return f"{r.source.replace('34 ledger ', '')} {r.test} {r.metric} [{r.unit}]"
    T = L[L.source.str.startswith('34 ledger')]
    nn, no = int(T.noncontiguous_new.sum()), int(T.noncontiguous_orig.sum())
    changed = T[T.noncontiguous_new != T.noncontiguous_orig]
    au.check('C', '[page 14] 34 ledger: non-contiguous accepted sets among the 292 tests, regenerated from the corrected ledger '
             '(34 flagged 9)', nn == no, no, nn, 'manuscript',
             'shapes: ' + '; '.join(f'{name(r)} {r.new_ci_shape}' for r in T[T.noncontiguous_new].itertuples()) +
             ('. Changed: ' + '; '.join(name(r) for r in changed.itertuples()) if len(changed) else ''))
    au.check('C', '[page 14] 34 ledger: every change of contiguity is reproduced by 34\'s rounding of differences to 1e-10',
             changed.ci_shape_note.str.startswith('original shape reproduced').all(), 'all',
             f'{int(changed.ci_shape_note.str.startswith("original shape reproduced").sum())} of {len(changed)}',
             'numerical difference', '; '.join(f'{name(r)}: {r.ci_shape_note}' for r in changed.itertuples()) or 'no change')
    au.check('C', '[page 14] 34 ledger: empty accepted sets (two cell-level tests of 29 expected)', int(T.empty_set.sum()) == 2,
             2, int(T.empty_set.sum()), 'manuscript', '; '.join(name(r) for r in T[T.empty_set].itertuples()))
    bad = T[~T.zero_rule_ok]
    au.check('C', '[page 14] 34 ledger: the interval (hull) excludes zero exactly when p < 0.05, all 292 tests',
             bad.empty, 0, len(bad), 'manuscript', 'p < 0.05 but an interval end is exactly zero (zero rejected, shifts next '
             'to it accepted): ' + '; '.join(f'{name(r)} p={r.new_p:.6f} [{r.new_ci_lo:g}, {r.new_ci_hi:g}]'
                                             for r in bad.itertuples()))
    au.check('C', '[page 14] 34 ledger: rows with an interval end exactly at zero', True, 'reported', int(T.zero_endpoint.sum()), 'manuscript',
             '; '.join(f'{name(r)} p<.05={r.p_below_alpha}' for r in T[T.zero_endpoint].itertuples()))
    D = L[L.source.isin(['52', '53']) & (L.unit == 'dataset')]
    au.check('C', '[page 14] 52/53: dataset-level tests counted on page 14', len(D) == 76, 76, len(D), 'unexpected rows')
    au.check('C', '[page 14] 52/53 dataset level: no non-contiguous accepted set', int(D.noncontiguous_new.sum()) == 0,
             0, int(D.noncontiguous_new.sum()), 'manuscript', '; '.join(name(r) for r in D[D.noncontiguous_new].itertuples()))
    z = D[D.zero_endpoint & D.p_below_alpha]
    got = sorted(f'{r.test} {r.metric}' for r in z.itertuples())
    au.check('C', '[page 14] 52/53 dataset level: p < 0.05 with an interval end exactly at zero only in A3, T4 and U3 under strict '
             'precision', got == ['A3 precision', 'T4 precision', 'U3 precision'],
             'A3, T4, U3 (precision)', ', '.join(got) or 'none', 'manuscript')
    bad = D[~D.zero_rule_ok & ~(D.zero_endpoint & D.p_below_alpha)]
    au.check('C', '[page 14] 52/53 dataset level: otherwise the interval excludes zero exactly when p < 0.05', bad.empty, 0, len(bad), 'manuscript', '; '.join(name(r) for r in bad.itertuples()))


def ledger_51(au):
    R = au.csv('51', 'raw')
    T = au.csv('51', 'tests')
    if not au.check('C', '51 files present', R is not None and T is not None, 'files', 'missing', 'unavailable evidence'):
        return
    R = add_metric_nums(au, R.copy(), '51', ['precision', 'group_precision'])
    R['ref'] = np.where(R.reference.str.startswith('R_SHAP'), 'R_SHAP', R.reference)

    def orows(models, refs=('R_W', 'R_COND')):
        keep = set(refs) | {f'R_SHAP_{m}' for m in models}
        return R.model.isin(models) | ((R.model == 'none') & R.reference.isin(keep))
    TR = orows(TREES)
    PRIMARY = [('N1', 'gap', 'domain_shap', 'ks', 'R_SHAP', TR, 'pos'), ('N2', 'diff', 'domain_shap', 'ks', 'R_SHAP', TR, 'pos'),
               ('N3', 'diff', 'ks', 'domain_shap', 'R_W', TR, 'pos')]
    EXPL = ([(f'X{i + 1}', 'gap', 'domain_shap', 'ks', 'R_SHAP', orows([m]), 'pos') for i, m in enumerate(MODELS)] +
            [('X4', 'diff', 'fslnet', 'ks', 'R_W', orows(MODELS), 'none'),
             ('X5', 'diff', 'ks', 'expl_shift', 'R_W', orows(MODELS), 'pos'),
             ('X6', 'diff', 'domain_shap', 'dual', 'R_W', orows(MODELS), 'pos'),
             ('X7', 'gap', 'cond_ks', 'ks', 'R_COND', orows(MODELS), 'pos'),
             ('X8', 'gap', 'ig', 'ks', 'R_SHAP', orows(['mlp']), 'pos'),
             ('X9', 'gap', 'cond_shap', 'ks', 'R_SHAP', orows(['xgb']), 'pos')])
    UNITS = {'dataset (primary)': ['dataset'], 'event (secondary)': ['dataset', 'event'],
             'event x prevalence (secondary)': ['dataset', 'event', 'p']}
    T = T.assign(tid=T.test.map(_first))

    def units_for(spec, unit, metric):
        tid, kind, f, b, r, fl, _ = spec
        sub = R[fl]
        n = 'n_' + metric
        return gap_units(sub, unit, f, b, r, n) if kind == 'gap' else diff_units(sub[sub.ref == r], unit, f, b, n)
    keep = {}
    for fam, TT in [('primary', PRIMARY), ('exploratory', EXPL)]:
        for metric in ['precision', 'group_precision']:
            for ulab, unit in UNITS.items():
                xs = {s[0]: units_for(s, unit, metric) for s in TT}
                res = run_family([(k, vec(v)) for k, v in xs.items()])
                for s in TT:
                    o = _orig(T, tid=s[0], family=fam, metric=metric, unit=ulab)
                    compare_row(au, '51', fam, s[0], metric, ulab, res[s[0]], o, direction=s[6])
                if fam == 'primary' and metric == 'precision' and ulab.startswith('dataset'):
                    keep = xs
    LO = au.csv('51', 'lodo')
    if LO is not None:
        LO = LO.assign(tid=LO.test.map(_first))
    for drop in sorted(k[0] for k in keep['N1']):
        res = run_family([(k, [v for u, v in sorted(keep[k].items()) if u[0] != drop]) for k in ['N1', 'N2', 'N3']])
        for k in ['N1', 'N2', 'N3']:
            compare_row(au, '51 LODO', 'primary', k, 'precision', 'dataset (primary)', res[k],
                        _orig(LO, tid=k, dropped=drop), direction='pos', loo=drop)
    au.cache['51_units'] = keep
    return keep


def _cellvals(R, cell, method, models, arms, numcol, extra=None):
    sub = R[R.arm.isin(arms) & (R.method == method) & R.model.isin(models)]
    if extra is not None:
        sub = sub[extra(sub)]
    m = group_mean(sub, cell, numcol)
    cnt = sub.groupby(cell).size()
    bad = [k for k, c in cnt.items() if c != len(models)]
    if bad:
        raise AssertionError(f'cells without exactly one row per model: {bad[:3]}')
    return m


def ledger_52(au):
    R, T = au.csv('52', 'raw'), au.csv('52', 'tests')
    if not au.check('C', '52 files present', R is not None and T is not None, 'files', 'missing', 'unavailable evidence'):
        return
    R = add_metric_nums(au, R.copy(), '52', ['precision', 'group_precision', 'nl_group_precision'])
    R['n_spread'] = R.n_nl_group_precision - R.n_precision
    cell = CELL_OF['52']
    COV, DEP, N, B = ('covariate_add', 'covariate_quantile'), ('dependency',), ['none'], ['xgb', 'mlp']
    PRIMARY = {'A1': ('ks', N, 'ig', ['mlp'], COV), 'A2': ('ks', N, 'cond_shap', B, COV),
               'A3': ('ig', ['mlp'], 'ks', N, DEP), 'A4': ('cond_shap', B, 'ks', N, DEP)}
    EXPL = {'B1': ('ks', N, 'cond_perm', B, COV), 'B2': ('cond_perm', B, 'ks', N, DEP),
            'B3': ('ig', ['mlp'], 'domain_shap', ['mlp'], COV), 'B4': ('ig', ['mlp'], 'domain_shap', ['mlp'], DEP),
            'B5': ('cond_shap', B, 'domain_shap', B, COV), 'B6': ('cond_shap', B, 'domain_shap', B, DEP),
            'B7': ('tree_shap_interventional', ['xgb'], 'domain_shap', ['xgb'], COV),
            'B8': ('spread', B, None, None, COV)}

    def diffs(spec, metric):
        fm, fmod, rm, rmod, arms = spec
        if fm == 'spread':
            a = _cellvals(R, cell, 'cond_shap', fmod, arms, 'n_spread')
            b = _cellvals(R, cell, 'domain_shap', fmod, arms, 'n_spread')
        else:
            a = _cellvals(R, cell, fm, fmod, arms, 'n_' + metric)
            b = _cellvals(R, cell, rm, rmod, arms, 'n_' + metric)
        return {k: a[k] - b[k] for k in sorted(a) if k in b}
    _planted_family(au, '52', T, PRIMARY, EXPL, diffs, lambda k, sp, m: not (sp[0] == 'spread' and m != 'nl_group_precision'),
                    ['nl_group_precision', 'precision', 'group_precision'], n_lodo=4)


def ledger_53(au):
    R, T = au.csv('53', 'raw'), au.csv('53', 'tests')
    if not au.check('C', '53 files present', R is not None and T is not None, 'files', 'missing', 'unavailable evidence'):
        return
    R = add_metric_nums(au, R.copy(), '53', ['precision', 'group_precision', 'nl_group_precision'])
    cell = CELL_OF['53']
    COV, DEP, N = ('covariate_add', 'covariate_quantile'), ('dependency',), ['none']
    NEURAL = ['mlp', 'resnet', 'ftt']
    WEAK = {('covariate_add', F(1, 10)), ('covariate_quantile', F(1, 20))}
    STRONG = {('covariate_add', F(1)), ('covariate_quantile', F(3, 10))}
    R['tier'] = [('weak' if (a, A.frac_from_float(m)) in WEAK else 'strong' if (a, A.frac_from_float(m)) in STRONG else '')
                 for a, m in zip(R.arm, R.mag)]

    def pair(fm, fmod, rm, rmod, arms, tier, metric):
        ex = None if tier is None else (lambda s, tier=tier: s.tier.isin([tier] if tier != 'both' else ['weak', 'strong']))
        a = _cellvals(R, cell, fm, fmod, arms, 'n_' + metric, ex)
        b = _cellvals(R, cell, rm, rmod, arms, 'n_' + metric, ex)
        return {k: a[k] - b[k] for k in sorted(a) if k in b}

    def diffs(spec, metric):
        if spec[0] == 'pair':
            return pair(*spec[1:], metric)
        d = pair('ks', N, 'domain_shap', spec[1], COV, 'both', metric)
        tier = R.drop_duplicates(cell).set_index(cell).tier.to_dict()
        acc = {}
        for k, v in d.items():
            acc.setdefault((k[0], tier[k]), []).append(v)
        mean = {k: sum(v, F(0)) / len(v) for k, v in acc.items()}
        return {(ds,): mean[(ds, 'strong')] - mean[(ds, 'weak')] for ds in sorted({k[0] for k in mean})}
    PRIMARY = {'T1': ('pair', 'ks', N, 'domain_shap', ['mlp'], COV, None),
               'T2': ('pair', 'ks', N, 'domain_shap', ['resnet'], COV, None),
               'T3': ('pair', 'ks', N, 'domain_shap', ['ftt'], COV, None),
               'T4': ('pair', 'ks', N, 'domain_shap', TREES, COV, 'weak'),
               'T5': ('pair', 'ks', N, 'domain_shap', TREES, COV, 'strong')}
    EXPL = {**{f'U{i + 1}': ('pair', 'domain_shap', [m], 'ks', N, DEP, None) for i, m in enumerate(NEURAL)},
            **{f'U{i + 4}': ('pair', 'ks', N, 'ig', [m], COV, None) for i, m in enumerate(NEURAL)},
            'U7': ('pair', 'domain_shap', TREES, 'ks', N, DEP, None), 'U8': ('tier', TREES),
            'U9': ('pair', 'ks', N, 'domain_shap', NEURAL, COV, 'weak')}
    _planted_family(au, '53', T, PRIMARY, EXPL, diffs, lambda k, sp, m: True,
                    ['nl_group_precision', 'precision', 'group_precision'], n_lodo=5, tier_keys={'U8'})


KNOWN_DIRECTION_ERRORS = {('52', k) for k in ['B3', 'B4', 'B5', 'B8']} | \
    {('53', k) for k in ['T2', 'U1', 'U2', 'U3', 'U7', 'U9']}   # found 29 Dec 2026; results/56_pending/56_corrections_log.md


def _planted_family(au, nb, T, PRIMARY, EXPL, diffs, include, metrics, n_lodo, tier_keys=()):
    T = T.assign(tid=T.test.map(_first), an=np.where(T.analysis.str.startswith('dataset'), 'dataset', 'cell'))
    lodo_units, nl_units = {}, {}
    for fam, TT in [('primary', PRIMARY), ('exploratory', EXPL)]:
        for metric in metrics:
            names = [k for k, sp in TT.items() if include(k, sp, metric)]
            d = {k: diffs(TT[k], metric) for k in names}
            for an in ['dataset', 'cell']:
                xs = {k: (d[k] if (an == 'cell' or k in tier_keys) else agg_units(d[k], 0)) for k in names}
                res = run_family([(k, vec(xs[k])) for k in names])
                for k in names:
                    o = _orig(T, tid=k, family=fam, metric=metric, an=an)
                    compare_row(au, nb, fam, k, metric, an, res[k], o, direction='pos')
                if metric == 'nl_group_precision' and an == 'dataset':
                    nl_units.update(xs)
                    if fam == 'primary':
                        lodo_units = xs
    LO = au.csv(nb, 'lodo')
    if LO is not None:
        LO = LO.assign(tid=LO.test.map(_first))
    names = list(PRIMARY)
    for drop in sorted({u[0] for u in lodo_units[names[0]]}):
        res = run_family([(k, [v for u, v in sorted(lodo_units[k].items()) if u[0] != drop]) for k in names])
        for k in names:
            compare_row(au, f'{nb} LODO', 'primary', k, 'nl_group_precision', 'dataset', res[k],
                        _orig(LO, tid=k, dropped=drop), direction='pos', loo=drop)
    au.cache[f'{nb}_units'] = nl_units
    # direction counts: the notebooks' direction files against exact signs (NL-group, dataset level)
    D = au.csv(nb, 'direction')
    if D is not None:
        D = D.assign(tid=D.test.map(_first))
        for k in D.tid:
            if k not in nl_units:
                continue
            r = _orig(D, tid=k)
            x = vec(nl_units[k])
            pos, neg = sum(v > 0 for v in x), sum(v < 0 for v in x)
            known = (nb, k) in KNOWN_DIRECTION_ERRORS
            got = (int(r['datasets_predicted_direction']), int(r['datasets_opposite']))
            if known:                        # a correction (CORRECT), kept apart from verdicts, which use exact counts
                au.check('C', f'{nb} {k}: direction file counts equal exact signs (NL-group, dataset level); tie error '
                         f'logged on 29 Dec (tie counted as a direction); exact counts {pos}/{len(x) - pos - neg}/{neg} '
                         f'(+/tie/-)', got == (pos, neg), (pos, neg), got, 'direction count')
            else:
                au.check('C', f'{nb} {k}: direction file counts equal exact signs (NL-group, dataset level)',
                         got == (pos, neg), (pos, neg), got, 'direction count')


# =========================================================================== #
# notebook 54: path 1 (saved tables) and path 2 (saved score vectors), tests, reversals, stability
# =========================================================================== #
REFS54 = ['R_W', 'R_SHAP_rf', 'R_SHAP_xgb', 'R_SHAP_mlp', 'R_PI_rf', 'R_PI_xgb']
OTHER = {'rf': 'xgb', 'xgb': 'rf'}
LABEL54 = {'A1': 'A1 cross-model gap', 'A2': 'A2 permutation-importance gap', 'E1': 'E1 same minus cross',
           'E2': 'E2 cross, RF localizer vs R_SHAP_xgb', 'E3': 'E3 cross, XGB localizer vs R_SHAP_rf',
           'E4': 'E4 MLP localizer vs tree SHAP references', 'E5': 'E5 same-architecture PI gap',
           'E6': 'E6 cross minus PI'}


def tag54(ds, fam, p):
    return f"{ds}_{fam.replace(' ', '_')}_p{float(p)}"


def rebuild_54_from_scores(au):
    """Path 2: hits, group hits and stability overlaps from the saved per-feature score vectors."""
    d = au.nbdir('54')
    raw = pd.read_csv(d / '54_raw.csv')
    settings = raw[['dataset', 'family', 'p']].drop_duplicates().itertuples(index=False)
    H, S = [], []
    for ds, fam, p in settings:
        t = tag54(ds, fam, p)
        fr, fl = d / 'scores' / f'{t}_references.npz', d / 'scores' / f'{t}_localizers.npz'
        if not au.check('B', f'54 {t}: score files present', fr.exists() and fl.exists(), 'two npz files',
                        [fr.exists(), fl.exists()], 'unavailable evidence'):
            continue
        zr, zl = np.load(fr, allow_pickle=False), np.load(fl, allow_pickle=False)
        au.check('B', f'54 {t}: feature names equal in both files', np.array_equal(zr['feature_names'], zl['feature_names']),
                 True, False, 'ranking error')
        groups = zl['groups']
        top = {}
        for r in REFS54:
            top[r] = A.top_k(zr[r], 10)
            au.check('B', f'54 {t}: top 10 of {r} (stable order) equals the saved top10|{r}',
                     list(map(int, zr[f'top10|{r}'])) == top[r], list(map(int, zr[f'top10|{r}'])), top[r], 'ranking error')
        for k in zl.files:
            if k in ('feature_names', 'groups'):
                continue
            sd, m, meth = k.split('|')
            tl = A.top_k(zl[k], 10)
            for r in REFS54:
                H.append({'dataset': ds, 'family': fam, 'p': float(p), 'seed': int(sd[4:]), 'model': m, 'method': meth,
                          'reference': r, 'hits': A.hits(tl, top[r]), 'group_hits': A.group_hits(tl, top[r], groups)})
        for r in REFS54:
            S.append({'dataset': ds, 'family': fam, 'p': float(p), 'reference': r, 'measure': 'split_half', 'other': r,
                      'overlap_hits': A.hits(A.top_k(zr[f'half1|{r}'], 10), A.top_k(zr[f'half2|{r}'], 10))})
            if r != 'R_W':
                S.append({'dataset': ds, 'family': fam, 'p': float(p), 'reference': r, 'measure': 'oracle_seed43', 'other': r,
                          'overlap_hits': A.hits(A.top_k(zr[f'seed43|{r}'], 10), top[r])})
            for r2 in REFS54:
                if r2 != r:
                    S.append({'dataset': ds, 'family': fam, 'p': float(p), 'reference': r, 'measure': 'agreement',
                              'other': r2, 'overlap_hits': A.hits(top[r], top[r2])})
    return pd.DataFrame(H), pd.DataFrame(S)


def compare_54_paths(au, raw, H2, S2):
    key = ['dataset', 'family', 'p', 'seed', 'model', 'method', 'reference']
    r1 = raw.assign(p=raw.p.astype(float).round(2))
    H2 = H2.assign(p=H2.p.round(2))
    m = r1.merge(H2, on=key, how='outer', suffixes=('_saved', '_scores'), indicator=True)
    au.check('B', '54: every saved row has a rebuilt row and vice versa', (m._merge == 'both').all(), len(r1),
             m._merge.value_counts().to_dict(), 'ranking error')
    both = m[m._merge == 'both']
    for c in ['hits', 'group_hits']:
        bad = both[both[f'{c}_saved'] != both[f'{c}_scores']]
        au.check('B', f'54: {c} from score vectors equal the saved {c} (all {len(both)} rows)', bad.empty, 0, len(bad),
                 'ranking error', bad.head(3).to_dict('records'))
        for _, b in bad.iterrows():
            au.scorediff.append({'notebook': '54', 'what': c, **{k: b[k] for k in key}, 'saved': b[f'{c}_saved'],
                                 'from_scores': b[f'{c}_scores']})
    st = pd.read_csv(au.nbdir('54') / '54_stability.csv')
    st = st.assign(p=st.p.astype(float).round(2))
    S2 = S2.assign(p=S2.p.round(2))
    ms = st.merge(S2, on=['dataset', 'family', 'p', 'reference', 'measure', 'other'], how='outer', indicator=True)
    au.check('B', '54: every saved stability row has a rebuilt row and vice versa', (ms._merge == 'both').all(), len(st),
             ms._merge.value_counts().to_dict(), 'ranking error')
    bs = ms[ms._merge == 'both']
    bad = bs[np.abs(bs.overlap - bs.overlap_hits / 10) > 1e-12]
    au.check('B', f'54: stability and agreement overlaps from score vectors equal the saved values ({len(bs)} rows)',
             bad.empty, 0, len(bad), 'reference instability', bad.head(3).to_dict('records'))
    return m


def family_deltas_54(H, col, unit):
    """{(unit..., model, reference): exact mean over the unit's rows of (domain-SHAP_m - KS) hits / 10}"""
    base = ['dataset', 'family', 'p', 'seed', 'reference']
    ks = H[(H.model == 'none') & (H.method == 'ks')][base + [col]]
    sh = H[H.method == 'domain_shap'][base + ['model', col]]
    mm = sh.merge(ks, on=base, suffixes=('', '_ks'), validate='many_to_one')
    mm['dd'] = (mm[col] - mm[col + '_ks']).astype(np.int64)
    g = mm.groupby(list(unit) + ['model', 'reference']).dd.agg(['sum', 'count'])
    return {k: F(int(s), int(c) * 10) for k, s, c in zip(g.index, g['sum'], g['count'])}


def quantities_54(D, units):
    out = {k: {} for k in ['Gamma_same', 'A1', 'A2', 'E1', 'E2', 'E3', 'E4', 'E5', 'E6']}
    for u in units:
        g = lambda m, r: D[u + (m, r)]
        same = (sum(g(m, f'R_SHAP_{m}') - g(m, 'R_W') for m in TREES)) / 2
        cross = (sum(g(m, f'R_SHAP_{OTHER[m]}') - g(m, 'R_W') for m in TREES)) / 2
        pi = (sum(g(m, f'R_PI_{OTHER[m]}') - g(m, 'R_W') for m in TREES)) / 2
        out['Gamma_same'][u], out['A1'][u], out['A2'][u], out['E1'][u] = same, cross, pi, same - cross
        out['E2'][u] = g('rf', 'R_SHAP_xgb') - g('rf', 'R_W')
        out['E3'][u] = g('xgb', 'R_SHAP_rf') - g('xgb', 'R_W')
        out['E4'][u] = (g('mlp', 'R_SHAP_rf') + g('mlp', 'R_SHAP_xgb')) / 2 - g('mlp', 'R_W')
        out['E5'][u] = (sum(g(m, f'R_PI_{m}') - g(m, 'R_W') for m in TREES)) / 2
        out['E6'][u] = cross - pi
    return out


def tests_54(Q, drop=None):
    keep = lambda d: [v for u, v in sorted(d.items()) if u != drop]
    res = run_family([(k, keep(Q[k])) for k in ['A1', 'A2']])
    res.update(run_family([(k, keep(Q[k])) for k in ['E1', 'E2', 'E3', 'E4', 'E5', 'E6']]))
    return res


def ledger_54(au, H, path):
    """Tests of notebook 54 from a hits table (path 1: 54_raw.csv; path 2: rebuilt from score vectors)."""
    d = au.nbdir('54')
    T = pd.read_csv(d / '54_tests.csv')
    LO = pd.read_csv(d / '54_lofo.csv')
    H = H.assign(p=H.p.astype(float).round(2))
    out = {}
    for col, metric, unit in [('hits', 'strict', ('dataset', 'family')), ('group_hits', 'group', ('dataset', 'family')),
                              ('hits', 'strict, family x prevalence units (assumes independence)', ('dataset', 'family', 'p'))]:
        D = family_deltas_54(H, col, unit)
        units = sorted({k[:-2] for k in D})
        Q = quantities_54(D, units)
        res = tests_54(Q)
        for k in res:
            o = _orig(T, key=k, metric=metric)
            compare_row(au, f'54 ({path})', 'primary' if k.startswith('A') else 'exploratory', k, metric,
                        '+'.join(unit), res[k], o, direction='pos')
        out[metric] = Q
    if path == 'path 1':
        au.cache['54_Q'], au.cache['54_H1'] = out['strict'], H
    Q = out['strict']
    for u in sorted(Q['A1']):
        res = tests_54(Q, drop=u)
        for k in res:
            compare_row(au, f'54 LOFO ({path})', 'primary' if k.startswith('A') else 'exploratory', k, 'strict',
                        'dataset+family', res[k], _orig(LO, key=k, left_out=' / '.join(u)), direction='pos',
                        loo=' / '.join(u))
    return out


def reversals_54(au, H, path):
    H = H.assign(p=H.p.astype(float).round(2))
    base = ['dataset', 'family', 'p', 'seed', 'reference']
    out = []
    for hcol, label in (('hits', 'strict'), ('group_hits', 'group')):
        ks = H[(H.model == 'none') & (H.method == 'ks')][base + [hcol]]
        sh = H[(H.method == 'domain_shap') & H.model.isin(TREES)][base + ['model', hcol]]
        mm = sh.merge(ks, on=base, suffixes=('', '_ks'))
        mm['dd'] = (mm[hcol] - mm[hcol + '_ks']).astype(np.int64)
        M = mm.groupby(['dataset', 'family', 'model', 'reference']).dd.sum().to_dict()
        units = sorted({k[:2] for k in M})
        for cname, rof in (('same model (R_SHAP_m)', lambda m: f'R_SHAP_{m}'),
                           ("cross model (R_SHAP_m')", lambda m: f'R_SHAP_{OTHER[m]}'),
                           ("PI, other model (R_PI_m')", lambda m: f'R_PI_{OTHER[m]}'),
                           ('PI, same model (R_PI_m)', lambda m: f'R_PI_{m}')):
            for u in units:
                a = sum(M[u + (m, 'R_W')] for m in TREES)
                b = sum(M[u + (m, rof(m))] for m in TREES)
                out.append({'scoring': label, 'contrast': cname, 'dataset': u[0], 'family': u[1],
                            'margin_R_W_hits': a, 'margin_new_hits': b, 'reversal': a * b < 0, 'tie': a == 0 or b == 0})
    R = pd.DataFrame(out)
    if path == 'path 1':
        au.cache['54_reversals'] = R
    W = pd.read_csv(au.nbdir('54') / '54_winner_reversals.csv')
    m = W.merge(R, on=['scoring', 'contrast', 'dataset', 'family'], how='outer', suffixes=('_saved', ''), indicator=True)
    ok = (m._merge == 'both').all() and (m.reversal_saved == m.reversal).all() and (m.tie_saved == m.tie).all()
    au.check('D', f'54 ({path}): winner reversals and ties from exact hit sums equal 54_winner_reversals.csv', ok,
             len(W), int(((m.reversal_saved != m.reversal) | (m.tie_saved != m.tie)).sum()), 'direction count')
    n = 2 * 5 * 2 * 10
    mr = m[m._merge == 'both']
    au.check('D', f'54 ({path}): saved margins equal exact hit sums / {n}',
             np.allclose(mr.margin_R_W, mr.margin_R_W_hits / n, atol=1e-12) and
             np.allclose(mr.margin_new, mr.margin_new_hits / n, atol=1e-12), 'equal', 'differ', 'rounding')
    return R


# =========================================================================== #
# notebook 55: measures from score vectors (path 2), tests from hit tables (both paths), planted-truth integrity
# =========================================================================== #
REFS55 = ['R_W', 'R_COND', 'R_SHAP_rf', 'R_SHAP_xgb', 'R_PI_rf', 'R_PI_xgb']
LOCS55 = ['ks', 'cond_ks', 'random', 'fslnet', 'domain_shap_rf', 'perm_domain_rf', 'domain_shap_xgb', 'perm_domain_xgb']
CONDS55 = ([('covariate_add', 0.10, 1.0), ('covariate_add', 0.50, 1.0), ('covariate_quantile', 0.10, 0.30),
            ('covariate_quantile', 0.50, 0.30)] + [('dependency', q, 0.0) for q in [0.10, 0.25, 0.50, 0.75]] +
           [('concept', f, 0.0) for f in [0.0, 0.05, 0.10, 0.20]])
PARTS55 = ['ref_pre', 'ref_post', 'ho_pre', 'ho_post', 'ev_pre', 'ev_post']
POST55 = ('ref_post', 'ho_post', 'ev_post')
LOC_SEED55, PLANT_BASE55, HALF_SEED55 = {0: 42, 1: 1}, 5_500_000, 55
W_MAX, HO_MAX, REF_MAX = 2000, 500, 4000
CK = ['dataset', 'ci', 'rep']


def sizes55(N):
    W = min(W_MAX, N // 6)
    n_ho = min(HO_MAX, N // 12)
    return W, n_ho, min(REF_MAX, (N - 2 * W - 2 * n_ho) // 2)


def drift_of(arm):
    return 'covariate' if arm.startswith('covariate') else arm


AFFECT55 = (0.5, 0.3)      # PREREG_55: affected set = S and every feature with |Spearman| >= 0.5 (0.3 as sensitivity)


def affected_set(rho32, S, thr, rho64=None):
    """Affected-set membership (safeguard 2 of Sandesh's review, 29 Dec 2026). 55 decided membership on the original
    float64 |Spearman| correlations and saved a float32 copy. Rounding to float32 is monotone, so a stored value above
    float32(thr) proves membership and one below it proves non-membership; only a stored value EQUAL to float32(thr)
    is ambiguous. Returns (members, undetermined features). With rho64 (recomputed at original precision from the
    reserve rows) nothing is undetermined. The thresholds are never changed."""
    S = [int(v) for v in S]
    if rho64 is not None:
        r = np.asarray(rho64, float)[S]
        return set(S) | set(np.flatnonzero((r >= thr).any(0)).tolist()), set()
    r = np.asarray(rho32, np.float32)[S]
    t = np.float32(thr)
    sure = (r > t).any(0)
    amb = (r == t).any(0) & ~sure
    return set(S) | set(np.flatnonzero(sure).tolist()), set(np.flatnonzero(amb).tolist()) - set(S)


def measures_from_scores_55(z, pool, rho64=None):
    """Every saved measure of one cell, recomputed from the score vectors with 56's own ranking code.
    aff05_hits / aff03_hits are None when the stored float32 correlations cannot decide membership (see affected_set)."""
    S = [int(v) for v in z['S']]
    d = len(z['feature_names'])
    plant = np.zeros(d, bool)
    plant[np.asarray(pool['plantable'], int)] = True
    g = np.asarray(z['groups_nl'])
    A05, U05 = affected_set(pool['spearman_reserve'], S, AFFECT55[0], rho64)
    A03, U03 = affected_set(pool['spearman_reserve'], S, AFFECT55[1], rho64)
    Sg = set(g[S].tolist())
    raw, vs, stab, agr = {}, {}, {}, {}
    top = {}
    for kind, names, pre in (('reference', REFS55, 'ref__'), ('localizer', LOCS55, 'loc__')):
        for nm in names:
            order = A.stable_order(z[pre + nm])
            t10 = order[:10]
            top[nm] = t10
            ranks = [i + 1 for i, j in enumerate(order) if j in set(S)]
            raw[nm] = {'kind': kind, 'hits10': A.hits(t10, S), 'hits20': A.hits(order[:20], S),
                       'ap': sum(F(i + 1, r) for i, r in enumerate(ranks)) / len(ranks),
                       'nl_hits': sum(g[j] in Sg for j in t10), 'j_plantable': int(plant[t10].sum()),
                       'aff05_hits': None if set(t10) & U05 else sum(j in A05 for j in t10),
                       'aff03_hits': None if set(t10) & U03 else sum(j in A03 for j in t10)}
    for l in LOCS55:
        for r in REFS55:
            vs[(l, r)] = (A.hits(top[l], top[r]), A.group_hits(top[l], top[r], g))
    for r in REFS55:
        stab[r] = A.hits(A.top_k(z[f'halfA__{r}'], 10), A.top_k(z[f'halfB__{r}'], 10))
    for i, a in enumerate(REFS55):
        for b in REFS55[i + 1:]:
            agr[(a, b)] = A.hits(top[a], top[b])
    return raw, vs, stab, agr


class Hits55:
    """Integer measures of every cell, from either path, in one structure."""

    def __init__(self, cells, raw, vs, P):
        self.cells = cells            # {(ds, ci, rep): (arm, q)}
        self.raw = raw                # {(ds, ci, rep): {name: {...}}}
        self.vs = vs                  # {(ds, ci, rep): {(loc, ref): (hits, group_hits)}}
        self.P = P                    # {ds: plantable count}

    @classmethod
    def from_csv(cls, d):
        RAW = pd.read_csv(d / '55_raw.csv')
        VS = pd.read_csv(d / '55_vs_reference.csv')
        CEL = pd.read_csv(d / '55_cells.csv')
        POOLS = pd.read_csv(d / '55_pool_log.csv').set_index('dataset')
        cells = {(r.dataset, int(r.ci), int(r.rep)): (r.arm, float(r.q)) for r in CEL.itertuples()}
        raw, vs = {}, {}
        for r in RAW.itertuples():
            raw.setdefault((r.dataset, int(r.ci), int(r.rep)), {})[r.name] = {
                'kind': r.kind, 'hits10': int(r.hits10), 'hits20': int(r.hits20), 'nl_hits': int(r.nl_hits),
                'j_plantable': int(r.j_plantable), 'aff05_hits': int(r.aff05_hits), 'aff03_hits': int(r.aff03_hits),
                'ap': float(r.ap)}
        for r in VS.itertuples():
            vs.setdefault((r.dataset, int(r.ci), int(r.rep)), {})[(r.localizer, r.reference)] = (int(r.hits), int(r.group_hits))
        return cls(cells, raw, vs, POOLS.plantable.astype(int).to_dict())

    def cells_of(self, drift):
        return sorted(k for k, (arm, q) in self.cells.items() if drift_of(arm) == drift)

    def value(self, cell, name, metric):
        if name in ('R_SHAP', 'R_PI'):
            a, b = self.value(cell, f'{name}_rf', metric), self.value(cell, f'{name}_xgb', metric)
            return None if a is None or b is None else (a + b) / 2
        r = self.raw[cell][name]
        if metric == 'prec':
            return F(r['hits10'], 10)
        if metric == 'nl':
            return F(r['nl_hits'], 10)
        if metric == 'rec20':
            return F(r['hits20'], 10)
        if metric == 'chance_adj':
            c = F(r['j_plantable'], self.P[cell[0]])
            return None if c >= 1 else (F(r['hits10'], 10) - c) / (1 - c)
        raise ValueError(metric)

    def recovery(self, drift, a, b, metric='prec'):
        cell = {}
        for c in self.cells_of(drift):
            va, vb = self.value(c, a, metric), self.value(c, b, metric)
            if va is not None and vb is not None:
                cell[c] = va - vb
        return agg_units(cell, 0), cell

    def verdicts(self, drift, pairs, group=False, by_cell=False):
        """Per dataset: counts of truth winners, correct, wrong, reference ties and wrong-by-direction verdicts."""
        out = {}
        for c in self.cells_of(drift):
            for loc, ref in pairs:
                key = 'nl_hits' if group else 'hits10'
                dS = self.raw[c][loc][key] - self.raw[c]['ks'][key]
                gi = 1 if group else 0
                dR = self.vs[c][(loc, ref)][gi] - self.vs[c][('ks', ref)][gi]
                k = out.setdefault(c if by_cell else c[0], {x: 0 for x in ['n_all', 'truth', 'correct', 'wrong', 'ref_tie',
                                                         'wrong_fav_loc', 'wrong_fav_ks', 'loc_truth_win', 'ks_truth_win']})
                k['loc_truth_win'] += dS > 0
                k['ks_truth_win'] += dS < 0
                k['n_all'] += 1
                if dS != 0:
                    k['truth'] += 1
                    k['correct'] += (dR != 0) and ((dR > 0) == (dS > 0))
                    k['wrong'] += (dR != 0) and ((dR > 0) != (dS > 0))
                    k['ref_tie'] += dR == 0
                k['wrong_fav_loc'] += (dS < 0) and (dR > 0)
                k['wrong_fav_ks'] += (dS > 0) and (dR < 0)
        return out

    def rate(self, V, what, ties_as_wrong=False):
        return {(ds,): F(v[what] + (v['ref_tie'] if ties_as_wrong else 0), v['truth'])
                for ds, v in sorted(V.items()) if v['truth'] > 0}

    def wrong_contrast(self, au, drift, pa, pb, what='wrong', group=False, ties=False):
        va, vb = self.verdicts(drift, pa, group), self.verdicts(drift, pb, group)
        au.check('E', f'55 {drift}: eligible truth cases equal under both references ({what})',
                 all(va[d]['truth'] == vb[d]['truth'] for d in va), 'equal', 'differ', 'ranking error')
        ra, rb = self.rate(va, what, ties), self.rate(vb, what, ties)
        return {k: ra[k] - rb[k] for k in sorted(ra) if k in rb}


OWN55 = [(f'domain_shap_{m}', f'R_SHAP_{m}') for m in TREES]
WREF55 = [(f'domain_shap_{m}', 'R_W') for m in TREES]
PICROSS55 = [(f'domain_shap_{m}', f'R_PI_{OTHER[m]}') for m in TREES]


def defs55(au, h, group=False, ties=False):
    m = 'nl' if group else 'prec'
    return {
        'P1': (lambda: h.recovery('covariate', 'R_W', 'R_SHAP', m)[0], True),
        'P2': (lambda: h.recovery('dependency', 'R_SHAP', 'R_W', m)[0], True),
        'P3': (lambda: h.wrong_contrast(au, 'covariate', OWN55, WREF55, group=group, ties=ties), True),
        'P4': (lambda: h.wrong_contrast(au, 'dependency', WREF55, OWN55, group=group, ties=ties), True),
        'X1': (lambda: h.recovery('dependency', 'R_PI', 'R_W', m)[0], True),
        'X2': (lambda: h.recovery('dependency', 'R_COND', 'R_W', m)[0], True),
        'X3': (lambda: h.recovery('covariate', 'R_W', 'R_PI', m)[0], True),
        'X4': (lambda: h.recovery('dependency', 'R_PI', 'R_SHAP', m)[0], False),
        'X5': (lambda: h.wrong_contrast(au, 'dependency', WREF55, PICROSS55, group=group), True),
        'X6': (lambda: h.wrong_contrast(au, 'covariate', PICROSS55, WREF55, group=group), False),
        'X7': (lambda: h.wrong_contrast(au, 'covariate', OWN55, WREF55, 'wrong_fav_loc', group=group), True),
        'X8': (lambda: h.wrong_contrast(au, 'dependency', WREF55, OWN55, 'wrong_fav_ks', group=group), True)}


def run55(au, h, keys, group=False, ties=False, drop=None, metric=None):
    dd = defs55(au, h, group, ties)
    xs = {}
    for k in keys:
        if metric is not None:
            drift, a, b = {'P1': ('covariate', 'R_W', 'R_SHAP'), 'P2': ('dependency', 'R_SHAP', 'R_W')}[k]
            x = h.recovery(drift, a, b, metric)[0]
        else:
            x = dd[k][0]()
        if drop is not None:
            x = {u: v for u, v in x.items() if u[0] != drop}
        xs[k] = x
    # every planned Holm slot is kept; an unavailable test enters with p = 1
    res = run_family([(k, vec(xs[k])) for k in keys])
    for k in keys:
        r = res[k]
        r['directional'] = dd[k][1]
        r['holds'] = r['directional'] and r['p_holm'] < ALPHA and r['n_units'] > 0 and r['hl'] > 0
    return res, xs


VARIANTS55 = [('primary, strict precision@10', ['P1', 'P2', 'P3', 'P4'], {}),
              ('exploratory, strict precision@10', ['X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7', 'X8'], {}),
              ('robustness: NL-group precision (both verdicts regrouped for P3/P4)', ['P1', 'P2', 'P3', 'P4'], {'group': True}),
              ('robustness: reference ties counted as wrong', ['P3', 'P4'], {'ties': True}),
              ('robustness: chance-adjusted precision (ranking-specific chance)', ['P1', 'P2'], {'metric': 'chance_adj'}),
              ('robustness: recall@20', ['P1', 'P2'], {'metric': 'rec20'})]


def ledger_55(au, h, path):
    d = au.nbdir('55')
    T = pd.read_csv(d / '55_tests.csv')
    LO = pd.read_csv(d / '55_leave_one_dataset_out.csv')
    allx = {}
    for variant, keys, kw in VARIANTS55:
        res, xs = run55(au, h, keys, **kw)
        for k in keys:
            o = _orig(T, key=k, variant=variant)
            direction = 'pos' if res[k]['directional'] else 'none'
            row = compare_row(au, f'55 ({path})', variant.split(',')[0].split(':')[0], k, variant, 'dataset', res[k], o,
                              direction=direction)
            if o is not None:
                au.check('C', f'55 ({path}) {k} [{variant}]: holds flag equals the notebook',
                         bool(o.get('holds')) == bool(res[k]['holds']), o.get('holds'), res[k]['holds'],
                         'changed conclusion')
        if variant.startswith(('primary', 'exploratory')):
            allx.update(xs)
    for ds in DATASETS16:
        res, _ = run55(au, h, ['P1', 'P2', 'P3', 'P4'], drop=ds)
        for k in res:
            compare_row(au, f'55 LODO ({path})', 'primary', k, 'strict', 'dataset', res[k],
                        _orig(LO, key=k, left_out=ds), direction='pos', loo=ds)
    # per-dataset values behind every primary and exploratory test
    DV = pd.read_csv(d / '55_dataset_values.csv', index_col=0)
    for k, x in allx.items():
        saved = DV[k].dropna()
        mine = {u[0]: v for u, v in x.items()}
        ok = set(saved.index) == set(mine) and all(abs(float(mine[i]) - saved[i]) <= 1e-12 for i in saved.index)
        au.check('C', f'55 ({path}) {k}: per-dataset values equal 55_dataset_values.csv', ok, len(saved), len(mine),
                 'numerical difference')
    # cell-level tests (assume independent cells; descriptive)
    CT = pd.read_csv(d / '55_cell_level_tests.csv')
    for k, (drift, a, b) in {'P1': ('covariate', 'R_W', 'R_SHAP'), 'P2': ('dependency', 'R_SHAP', 'R_W')}.items():
        _, cell = h.recovery(drift, a, b)
        _cell_test(au, path, k, vec(cell), _orig(CT, key=k))
    for k, (drift, pa, pb) in {'P3': ('covariate', OWN55, WREF55), 'P4': ('dependency', WREF55, OWN55)}.items():
        x = []
        for c in h.cells_of(drift):
            wa = sum(1 for loc, ref in pa if _verdict1(h, c, loc, ref) == 'wrong')
            ta = sum(1 for loc, ref in pa if _verdict1(h, c, loc, ref) != 'no truth')
            wb = sum(1 for loc, ref in pb if _verdict1(h, c, loc, ref) == 'wrong')
            if ta > 0:
                x.append(F(wa - wb, ta))
        _cell_test(au, path, k, x, _orig(CT, key=k))
    return allx


def _verdict1(h, c, loc, ref):
    dS = h.raw[c][loc]['hits10'] - h.raw[c]['ks']['hits10']
    dR = h.vs[c][(loc, ref)][0] - h.vs[c][('ks', ref)][0]
    if dS == 0:
        return 'no truth'
    if dR == 0:
        return 'tie'
    return 'correct' if (dR > 0) == (dS > 0) else 'wrong'


def _cell_test(au, path, k, x, o):
    sr = A.signed_rank(A.as_fracs(x))
    mine = {'cells': len(x), 'nonzero': sr['n_nonzero'], 'mean': A.fmean(A.as_fracs(x)), 'p': sr['p']}
    ok = o is not None and int(o['cells']) == mine['cells'] and int(o['nonzero']) == mine['nonzero'] and \
        close(mine['mean'], o['mean']) and close(mine['p'], o['p'])
    au.check('C', f'55 ({path}) {k}: cell-level test (independent cells, descriptive) equals the notebook', ok,
             {kk: ffloat(v) for kk, v in mine.items()}, o, 'numerical difference')
    au.ledger.append({'source': f'55 cell level ({path})', 'family': 'descriptive', 'test': k, 'metric': 'strict',
                      'unit': 'cell', 'new_n_units': mine['cells'], 'new_n_nonzero': mine['nonzero'],
                      'new_mean': ffloat(mine['mean']), 'new_p': ffloat(mine['p']),
                      'orig_n_units': None if o is None else o['cells'], 'orig_mean': None if o is None else o['mean'],
                      'orig_p': None if o is None else o['p'], 'status': 'match' if ok else 'differs',
                      'category': '' if ok else 'numerical difference'})


def negative_control_55(au, h, path):
    """Concept drift: per dataset mean of (strict precision - ranking-specific chance); HL interval rule of
    PREREG_55 section 4 (inside +/-0.10 passes, entirely outside fails, otherwise inconclusive)."""
    NC = pd.read_csv(au.nbdir('55') / '55_negative_control.csv')
    out = []
    cells = h.cells_of('concept')
    for nm in REFS55 + LOCS55:
        per = {}
        for c in cells:
            r = h.raw[c][nm]
            per.setdefault((c[0],), []).append(F(r['hits10'], 10) - F(r['j_plantable'], h.P[c[0]]))
        x = [sum(v, F(0)) / len(v) for _, v in sorted(per.items())]
        u = A.unit_test(x)
        b = F(1, 10)
        inside = u['ci_lo'] >= -b and u['ci_hi'] <= b
        outside = u['ci_hi'] < -b or u['ci_lo'] > b
        result = 'passes' if inside else ('fails' if outside else 'inconclusive (flagged)')
        o = _orig(NC, ranking=nm)
        ok = o is not None and o['result'] == result and close(u['hl'], o['hl']) and close(u['ci_lo'], o['ci_lo']) \
            and close(u['ci_hi'], o['ci_hi']) and close(u['mean'], o['mean_excess'])
        au.check('E', f'55 ({path}) negative control {nm}: HL, interval and result equal the notebook', ok,
                 result, None if o is None else o['result'], 'changed conclusion')
        out.append({'notebook': '55', 'control': 'concept-drift negative control', 'ranking': nm,
                    'kind': 'reference (tested)' if nm in REFS55 else 'localizer (descriptive)', 'path': path,
                    'mean_excess': ffloat(u['mean']), 'hl': ffloat(u['hl']), 'ci_lo': ffloat(u['ci_lo']),
                    'ci_hi': ffloat(u['ci_hi']), 'n_datasets': u['n_units'], 'result': result,
                    'notebook_result': None if o is None else o['result']})
    au.controls += out
    au.cache[f'55_flagged {path}'] = {o['ranking'] for o in out if o['kind'].startswith('reference') and o['result'] != 'passes'}
    return out


def path2_55(au):
    """Path 2: every measure of every cell from the saved score vectors; compared with the saved tables."""
    d = au.nbdir('55')
    RAW = pd.read_csv(d / '55_raw.csv')
    VS = pd.read_csv(d / '55_vs_reference.csv')
    STB = pd.read_csv(d / '55_stability.csv')
    AGR = pd.read_csv(d / '55_agreement.csv')
    files = sorted((d / 'scores').glob('*_c*_r*.npz'))
    au.check('B', '55: one score file per cell', len(files) == 384, 384, len(files), 'unavailable evidence')
    pools = {}
    cells, raw, vs = {}, {}, {}
    rows_raw, rows_vs, rows_st, rows_ag = [], [], [], []
    for f in files:
        ds, rest = f.stem.rsplit('_c', 1)
        ci, rep = int(rest[:2]), int(rest[-1])
        if ds not in pools:
            pools[ds] = dict(np.load(d / 'pools' / f'{ds}.npz', allow_pickle=False))
        z = np.load(f, allow_pickle=False)
        arm, q, _ = CONDS55[ci]
        cells[(ds, ci, rep)] = (arm, q)
        r_, v_, s_, a_ = measures_from_scores_55(z, pools[ds])
        raw[(ds, ci, rep)] = r_
        vs[(ds, ci, rep)] = v_
        for nm, m in r_.items():
            rows_raw.append({'dataset': ds, 'ci': ci, 'rep': rep, 'name': nm, **m})
        for (l, r), (hh, gh) in v_.items():
            rows_vs.append({'dataset': ds, 'ci': ci, 'rep': rep, 'localizer': l, 'reference': r, 'hits': hh, 'group_hits': gh})
        for r, o in s_.items():
            rows_st.append({'dataset': ds, 'ci': ci, 'rep': rep, 'reference': r, 'overlap_hits': o})
        for (a, b), o in a_.items():
            rows_ag.append({'dataset': ds, 'ci': ci, 'rep': rep, 'ref_a': a, 'ref_b': b, 'overlap_hits': o})
    P = {ds: len(p['plantable']) for ds, p in pools.items()}
    h2 = Hits55(cells, raw, vs, P)
    # compare with the saved tables
    for name, saved, mine, key, cols in [
            ('55_raw.csv', RAW, pd.DataFrame(rows_raw), CK + ['name'],
             ['hits10', 'hits20', 'nl_hits', 'j_plantable', 'aff05_hits', 'aff03_hits']),
            ('55_vs_reference.csv', VS, pd.DataFrame(rows_vs), CK + ['localizer', 'reference'], ['hits', 'group_hits']),
            ('55_stability.csv', STB, pd.DataFrame(rows_st), CK + ['reference'], ['overlap_hits']),
            ('55_agreement.csv', AGR, pd.DataFrame(rows_ag), CK + ['ref_a', 'ref_b'], ['overlap_hits'])]:
        m = saved.merge(mine, on=key, how='outer', suffixes=('_saved', '_scores'), indicator=True)
        au.check('B', f'55: {name}: every saved row has a rebuilt row and vice versa', (m._merge == 'both').all(),
                 len(saved), m._merge.value_counts().to_dict(), 'ranking error')
        b = m[m._merge == 'both']
        for c in cols:
            if c in ('aff05_hits', 'aff03_hits'):
                und = b[b[f'{c}_scores'].isna()]
                for _, x in und.iterrows():
                    au.aff_pending.append({**{k: x[k] for k in key}, 'measure': c, 'saved': int(x[f'{c}_saved'])})
                au.check('B', f'55: {c}: membership decidable from the stored float32 correlations '
                         f'({len(und)} rows need the original-precision correlations)', und.empty, 0, len(und),
                         'unavailable evidence', 'resolved by the value-level replay when the reserve rows are rebuilt')
                b2 = b[b[f'{c}_scores'].notna()]
                bad = b2[b2[f'{c}_saved'] != b2[f'{c}_scores'].astype(int)]
                au.check('B', f'55: {name} {c} from score vectors equal the saved values ({len(b2)} decidable rows)',
                         bad.empty, 0, len(bad), 'ranking error', bad.head(3).to_dict('records'))
                continue
            bad = b[b[f'{c}_saved'] != b[f'{c}_scores']]
            au.check('B', f'55: {name} {c} from score vectors equal the saved values ({len(b)} rows)', bad.empty, 0,
                     len(bad), 'ranking error', bad.head(3).to_dict('records'))
            for _, x in bad.head(200).iterrows():
                au.scorediff.append({'notebook': '55', 'what': f'{name}:{c}', **{k: x[k] for k in key},
                                     'saved': x[f'{c}_saved'], 'from_scores': x[f'{c}_scores']})
        if name == '55_raw.csv':
            ap_bad = b[np.abs(b.ap_saved - b.ap_scores.map(float)) > 1e-12]
            au.check('B', '55: average precision from score vectors equals the saved value', ap_bad.empty, 0,
                     len(ap_bad), 'numerical difference')
    pl = pd.read_csv(d / '55_pool_log.csv').set_index('dataset').plantable.astype(int).to_dict()
    au.check('B', '55: plantable counts in the pool files equal the pool log', P == {k: pl[k] for k in P}, pl, P,
             'unavailable evidence')
    au.cache['55_pools'] = pools
    au.cache['55_stability path 2'] = pd.DataFrame(rows_st)
    return h2


def structure_55(au):
    """56E structural checks: every random assignment replayed from the plant seed, the saved row indices and the
    pool files (no feature values needed)."""
    d = au.nbdir('55')
    CEL = pd.read_csv(d / '55_cells.csv')
    MAN = pd.read_csv(d / '55_manipulation_log.csv')
    PL = pd.read_csv(d / '55_pool_log.csv').set_index('dataset')
    pools = au.cache.get('55_pools') or {}
    ok_counts = {}

    def tally(item, ok):
        a = ok_counts.setdefault(item, [0, 0])
        a[0] += 1
        a[1] += bool(ok)
    au.check('E', '55: 384 cells, no repeats', len(CEL) == 384 and not CEL.duplicated(CK).any(), 384, len(CEL),
             'unexpected rows')
    for di, ds in enumerate(DATASETS16):
        if ds not in pools:
            fp = d / 'pools' / f'{ds}.npz'
            if not au.check('E', f'55 {ds}: pool file present', fp.exists(), True, False, 'unavailable evidence'):
                continue
            pools[ds] = dict(np.load(fp, allow_pickle=False))
        pool = pools[ds]
        plantable = np.asarray(pool['plantable'])
        N = int(PL.loc[ds, 'main_rows'])
        au.check('E', f'55 {ds}: main pool positions match the logged main rows', len(pool['main_pool_positions']) == N, N,
                 len(pool['main_pool_positions']), 'unexpected rows')
        au.check('E', f'55 {ds}: reserve and main pool positions are disjoint',
                 len(np.intersect1d(pool['reserve_pool_positions'], pool['main_pool_positions'])) == 0, 0,
                 len(np.intersect1d(pool['reserve_pool_positions'], pool['main_pool_positions'])), 'leakage')
        W, n_ho, n_ref = sizes55(N)
        au.check('E', f'55 {ds}: part sizes from the pool log equal sizes(N)',
                 (int(PL.loc[ds, 'W']), int(PL.loc[ds, 'n_ho']), int(PL.loc[ds, 'n_ref'])) == (W, n_ho, n_ref),
                 (W, n_ho, n_ref), (PL.loc[ds, 'W'], PL.loc[ds, 'n_ho'], PL.loc[ds, 'n_ref']), 'unexpected rows')
        for ci, (arm, q, mag) in enumerate(CONDS55):
            for rep in (0, 1):
                f = d / 'scores' / f'{ds}_c{ci:02d}_r{rep}.npz'
                if not f.exists():
                    tally('score file present', False)
                    continue
                z = np.load(f, allow_pickle=False)
                ps = PLANT_BASE55 + 100_000 * di + 1_000 * ci + rep
                tally('plant seed = 5,500,000 + 100,000 x dataset + 1,000 x condition + replicate', int(z['plant_seed']) == ps)
                tally('localizer seed = 42 (replicate 0) or 1 (replicate 1)', int(z['seed']) == LOC_SEED55[rep])
                kS, kR, kref, kho, kev = np.random.SeedSequence(ps).spawn(5)
                S = np.asarray(z['S'])
                tally('exactly 10 distinct planted features', len(S) == 10 and len(set(S.tolist())) == 10)
                tally('planted features are plantable', set(S.tolist()) <= set(plantable.tolist()))
                tally('S replayed from the plant seed', np.array_equal(np.random.default_rng(kS).choice(plantable, size=10, replace=False), S))
                c = CEL[(CEL.dataset == ds) & (CEL.ci == ci) & (CEL.rep == rep)]
                tally('S in 55_cells.csv equals the score file', len(c) == 1 and [int(v) for v in str(c.S.iloc[0]).split()] == S.tolist())
                tally('cells: plant seed, sizes logged', len(c) == 1 and int(c.plant_seed.iloc[0]) == ps and
                      (int(c.W.iloc[0]), int(c.n_ho.iloc[0]), int(c.n_ref.iloc[0])) == (W, n_ho, n_ref))
                perm = np.random.default_rng(kR).permutation(N)
                bounds = np.cumsum([0, n_ref, n_ref, n_ho, n_ho, W, W])
                rows_ok = all(np.array_equal(z[f'rows__{p}'], np.sort(perm[bounds[i]:bounds[i + 1]])) for i, p in enumerate(PARTS55))
                tally('part rows replayed from the plant seed', rows_ok)
                allr = np.concatenate([z[f'rows__{p}'] for p in PARTS55])
                tally('the six parts are disjoint (no row in two roles)', len(np.unique(allr)) == len(allr))
                tally('part rows mapped through main_pool_positions never reach a reserve row',
                      len(np.intersect1d(np.asarray(pool['main_pool_positions'])[allr], pool['reserve_pool_positions'])) == 0)
                dd = len(z['feature_names'])
                tally('KS localizer scores equal the saved evaluation-part KS vector',
                      np.array_equal(np.asarray(z['loc__ks'], float), np.asarray(z['ks_pre_post__ev_post'], float)))
                tally('random localizer scores replayed from the localizer seed',
                      np.array_equal(np.asarray(z['loc__random'], float), np.random.default_rng(LOC_SEED55[rep]).random(dd)))
                for i, p in enumerate(PARTS55[:4]):
                    n = len(z[f'rows__{p}'])
                    hp = np.random.default_rng(HALF_SEED55).permutation(n)
                    nA = (n + 1) // 2
                    tally('half-sample positions replayed (seed 55)', np.array_equal(z[f'halfposA__{p}'], np.sort(hp[:nA])) and
                          np.array_equal(z[f'halfposB__{p}'], np.sort(hp[nA:])))
                for p, kk in (('ref_post', kref), ('ho_post', kho), ('ev_post', kev)):
                    n = len(z[f'rows__{p}'])
                    rng = np.random.default_rng(kk)
                    hits, order = np.asarray(z[f'hits__{p}']), np.asarray(z[f'cycle_order__{p}'])
                    src = np.asarray(z[f'donor_src__{p}'])
                    if arm == 'concept':
                        tally('concept cells: no row changed (no hits, no donors)', len(hits) == 0 and len(order) == 0)
                    else:
                        h = np.flatnonzero(rng.random(n) < q)
                        tally('hit rows replayed from the plant seed', np.array_equal(h, hits))
                        if arm == 'dependency':
                            if len(h) >= 2:
                                o = rng.permutation(h)
                                tally('dependency: cycle order replayed', np.array_equal(o, order))
                                tally('dependency: donor = next row in the cycle', np.array_equal(src, np.roll(order, -1)))
                                tally('dependency: no row is its own donor; donors are the hit rows',
                                      bool(np.all(order != src)) and np.array_equal(np.sort(src), np.sort(h)))
                            else:
                                tally('dependency: fewer than 2 hits leave the part unchanged', len(order) == 0)
                        else:
                            tally('covariate cells: no donor map', len(order) == 0)
                    mrow = MAN[(MAN.dataset == ds) & (MAN.ci == ci) & (MAN.rep == rep) & (MAN.part == p) & (MAN['sample'] == 'full')]
                    tally('manipulation log: hit count equals the saved hit rows', len(mrow) == 1 and int(mrow.n_hits.iloc[0]) == len(hits))
                    ksv = np.asarray(z[f'ks_pre_post__{p}'], float)
                    tally('saved pre/post KS vector is finite and has one value per feature',
                          len(ksv) == len(z['feature_names']) and np.isfinite(ksv).all())
                    if arm == 'dependency' and p in ('ref_post', 'ho_post'):
                        for h_ in 'AB':
                            pos = np.asarray(z[f'halfpos{h_}__{p}'])
                            nh = int(np.isin(order, pos).sum())
                            mh = MAN[(MAN.dataset == ds) & (MAN.ci == ci) & (MAN.rep == rep) & (MAN.part == p) &
                                     (MAN['sample'] == f'half_{h_}')]
                            tally('dependency halves: hit count in the log equals the cycle rows inside the half',
                                  len(mh) == 1 and int(mh.n_hits.iloc[0]) == nh)
                tally('feature order is the pool order', np.array_equal(z['feature_names'], pool['feature_names']) and
                      np.array_equal(z['column_order'], np.arange(len(z['feature_names']))))
                tally('NL groups equal the pool file', np.array_equal(z['groups_nl'], pool['groups_nl']))
    for item, (n, k) in ok_counts.items():
        au.check('E', f'55 structure: {item}', n == k, n, k, 'leakage' if 'disjoint' in item else 'ranking error',
                 f'{n - k} of {n} failed')
    au.cache['55_pools'] = pools
    return ok_counts


# ---- value-level replay (needs the data): pools rebuilt with 55's own pool code, interventions replayed by 56 ----
def pool_loader_from_notebook(nb55_path, shared_root, code_dir, scratch, design_overrides=''):
    """Returns load(ds) -> (R_res, M_main, plantable, g_nl, fingerprint) built by 55's own design and pool cells
    (executed in a private namespace; their only file output, the design-capacity table, goes to `scratch`, never to
    55's results folder)."""
    nb = json.load(open(nb55_path))
    cells = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    env = next(c for c in cells if c.startswith('# ---- 3. Environment record'))
    design = next(c for c in cells if c.startswith('# ---- 4. Fixed design'))
    funcs = next(c for c in cells if c.startswith('# ---- 5. '))
    i0, i1 = env.index('_redundancy_groups_orig = L.redundancy_groups'), env.index('L.redundancy_groups = _redundancy_groups_safe')
    safe = env[i0:i1] + 'L.redundancy_groups = _redundancy_groups_safe\n'
    sys.path.insert(0, str(shared_root))
    sys.path.insert(0, str(code_dir))
    import importlib
    import dmkd_lib as L
    import dmkd_lib_ext as E
    import src.data.loaders as loaders
    from scipy.stats import spearmanr, wasserstein_distance, ks_2samp
    from scipy.cluster.hierarchy import linkage, fcluster
    from scipy.spatial.distance import squareform
    importlib.reload(L)
    shared_root = Path(shared_root)
    loaders.THESIS_ROOT, loaders.PROCESSED = shared_root, shared_root / 'data' / 'processed'
    ns = {'np': np, 'pd': pd, 'math': math, 'json': json, 'hashlib': hashlib, 'L': L, 'E': E,
          'load_dataset': loaders.load_dataset, 'CSE2018_DAY_ORDER': loaders.CSE2018_DAY_ORDER,
          'spearmanr': spearmanr, 'wasserstein_distance': wasserstein_distance, 'ks_2samp': ks_2samp,
          'linkage': linkage, 'fcluster': fcluster, 'squareform': squareform, 'Path': Path,
          'ROOT': shared_root, 'DATA': shared_root / 'data' / 'nonsecurity', 'PROCESSED': shared_root / 'data' / 'processed',
          'OUT': Path(scratch)}
    Path(scratch).mkdir(parents=True, exist_ok=True)
    exec(safe, ns)
    if design_overrides:
        design = design.replace('# design capacity check', design_overrides + '\n# design capacity check')
    exec(design, ns)
    exec(funcs, ns)

    def load(ds):
        R_res, M_main, plantable, names, res_pos, main_pos, plog, excluded = ns['load_pool'](ds)
        g_sp, g_nl = ns['nonlinear_groups'](R_res, ns['nmi_matrix'](R_res))
        fp = ns['fingerprint'](R_res, M_main, plantable, g_nl)
        return {'R_res': R_res, 'M_main': M_main, 'plantable': plantable, 'g_nl': g_nl, 'fingerprint': fp,
                'names': names, 'res_pos': res_pos, 'main_pos': main_pos, 'log': plog, 'excluded': excluded,
                'modal_max': ns['MODAL_MAX']}
    return load


from scipy.stats import ks_2samp, spearmanr, wasserstein_distance  # noqa: E402  (bit-for-bit comparison with the saved statistics)


def ks_stat(a, b):
    """Two-sample Kolmogorov-Smirnov statistic sup |F_a - F_b| (56's own implementation)."""
    a, b = np.sort(a), np.sort(b)
    v = np.concatenate([a, b])
    fa = np.searchsorted(a, v, side='right') / len(a)
    fb = np.searchsorted(b, v, side='right') / len(b)
    return float(np.max(np.abs(fa - fb)))


def unique_rows(X):
    X = np.ascontiguousarray(X) + 0.0
    return len(np.unique(X.view(np.dtype((np.void, X.shape[1] * X.dtype.itemsize))).ravel()))


def replay_values_55(au, load, datasets=None):
    """Re-applies every intervention from the saved S, hit rows, cycle orders and the reserve quantile map, and
    checks: pool fingerprints, parts without shared feature vectors, unchanged marginals of S under dependency drift,
    concept parts unchanged, every saved pre/post KS value of every feature, and the logged collision counts."""
    d = au.nbdir('55')
    PL = pd.read_csv(d / '55_pool_log.csv').set_index('dataset')
    CEL = pd.read_csv(d / '55_cells.csv')
    MAN = pd.read_csv(d / '55_manipulation_log.csv')
    tallies = {}

    def tally(item, ok):
        a = tallies.setdefault(item, [0, 0])
        a[0] += 1
        a[1] += bool(ok)
    maxdiff = 0.0
    for di, ds in enumerate(DATASETS16):
        if datasets is not None and ds not in datasets:
            continue
        P = load(ds)
        if not au.check('E', f'55 {ds}: rebuilt pool fingerprint equals the pool log', P['fingerprint'] == PL.loc[ds, 'fingerprint'],
                        PL.loc[ds, 'fingerprint'], P['fingerprint'], 'unavailable evidence'):
            continue
        M_main, R_res = P['M_main'], P['R_res']
        sorted_res = [np.sort(R_res[:, j]) for j in range(R_res.shape[1])]
        pf = au.cache.get('55_pools', {}).get(ds) or dict(np.load(d / 'pools' / f'{ds}.npz', allow_pickle=False))
        au.check('E', f'55 {ds}: rebuilt reserve and main pool positions equal the pool file',
                 np.array_equal(P['res_pos'], pf['reserve_pool_positions']) and np.array_equal(P['main_pos'], pf['main_pool_positions']),
                 'equal', 'differ', 'changed input files')
        lg = P['log']
        diffs = {k: (v, PL.loc[ds, k]) for k, v in lg.items() if k in PL.columns and k != 'dataset' and int(v) != int(PL.loc[ds, k])}
        au.check('E', f'55 {ds}: rebuilt pool log (rows, duplicates, reserve, exclusions, flagged columns, plantable) equals 55_pool_log',
                 not diffs, 'equal', diffs, 'changed input files')
        exf = d / '55_reserve_constant_columns.csv'
        EX = pd.read_csv(exf) if exf.exists() and exf.stat().st_size > 0 else pd.DataFrame(columns=['dataset'])
        EX = EX[EX.dataset == ds]
        mine_ex = sorted((e['column'], int(e['modal_count']), int(e['pool_rows']), bool(e['flag_share_at_most_90pct'])) for e in P['excluded'])
        saved_ex = sorted((str(r.column), int(r.modal_count), int(r.pool_rows), bool(r.flag_share_at_most_90pct)) for r in EX.itertuples())
        au.check('E', f'55 {ds}: excluded reserve-constant columns, their modal counts and 90% flags equal the saved table',
                 mine_ex == saved_ex, saved_ex[:3], mine_ex[:3], 'changed input files')
        rho64 = np.abs(np.nan_to_num(spearmanr(R_res).correlation))       # 55's own definition, original precision
        au.check('E', f'55 {ds}: stored float32 |Spearman| matrix equals the recomputed original-precision matrix cast to float32',
                 np.array_equal(rho64.astype(np.float32), np.asarray(pf['spearman_reserve'])), 'equal', 'differ',
                 'changed input files')
        pend = [r for r in au.aff_pending if r['dataset'] == ds]
        if pend:
            okn = 0
            for r in pend:
                z = np.load(d / 'scores' / f"{ds}_c{int(r['ci']):02d}_r{int(r['rep'])}.npz", allow_pickle=False)
                raw_, _, _, _ = measures_from_scores_55(z, pf, rho64=rho64)
                r['resolved'] = raw_[r['name']][r['measure']] == r['saved']
                okn += r['resolved']
            au.check('E', f'55 {ds}: affected-set rows undecidable from float32 recomputed at original precision equal '
                     f'the saved values ({len(pend)} rows)', okn == len(pend), len(pend), okn, 'ranking error')
        Xall = np.vstack([R_res, M_main])
        mc = np.array([np.unique(Xall[:, j], return_counts=True)[1].max() for j in range(Xall.shape[1])])
        mm = F(P['modal_max']).limit_denominator(1000)
        exact_plant = np.flatnonzero(mm.denominator * mc <= mm.numerator * len(Xall))
        at_bound = int((mm.denominator * mc == mm.numerator * len(Xall)).sum())
        au.check('E', f'55 {ds}: plantable = modal share <= 90% (boundary inclusive, exact integers; {at_bound} columns exactly at 90%)',
                 np.array_equal(exact_plant, np.asarray(P['plantable'])), len(exact_plant), len(P['plantable']), 'ranking error')
        for ci, (arm, q, mag) in enumerate(CONDS55):
            for rep in (0, 1):
                z = np.load(d / 'scores' / f'{ds}_c{ci:02d}_r{rep}.npz', allow_pickle=False)
                S = np.asarray(z['S'])
                X0 = {p: M_main[np.asarray(z[f'rows__{p}'])] for p in PARTS55}
                tally('no two parts share a feature vector', unique_rows(np.vstack([X0[p] for p in PARTS55])) ==
                      sum(len(X0[p]) for p in PARTS55))
                X = dict(X0)
                for p in POST55:
                    Xp = X0[p].copy()
                    hits = np.asarray(z[f'hits__{p}'])
                    if arm == 'covariate_add':
                        Xp[np.ix_(hits, S)] += mag
                    elif arm == 'covariate_quantile':
                        for j in S:
                            sp = sorted_res[j]
                            n = len(sp)
                            u = np.searchsorted(sp, Xp[hits, j], side='right') / n
                            Xp[hits, j] = sp[np.minimum(((u + mag) * n).astype(int), n - 1)]
                    elif arm == 'dependency':
                        order, src = np.asarray(z[f'cycle_order__{p}']), np.asarray(z[f'donor_src__{p}'])
                        if len(order):
                            Xp[np.ix_(order, S)] = X0[p][np.ix_(src, S)]
                        tally('dependency drift: every marginal of S unchanged',
                              all(np.array_equal(np.sort(Xp[:, j]), np.sort(X0[p][:, j])) for j in S))
                    else:
                        tally('concept drift: post parts equal their unmanipulated rows', len(hits) == 0)
                    nonS = np.setdiff1d(np.arange(Xp.shape[1]), S)
                    tally('features outside S unchanged', np.array_equal(Xp[:, nonS], X0[p][:, nonS]))
                    X[p] = Xp
                    pre = p.replace('post', 'pre')
                    ksv = np.array([ks_stat(X[pre][:, j], Xp[:, j]) for j in range(Xp.shape[1])])
                    saved = np.asarray(z[f'ks_pre_post__{p}'])
                    # 56's own KS statistic (float64) within the precision of the saved values (scipy returns float32
                    # statistics for float32 data), and scipy's own statistic on the replayed parts equal bit for bit
                    tol = 1e-6 if saved.dtype == np.float32 else 1e-12
                    diff = float(np.max(np.abs(ksv - saved.astype(float))))
                    maxdiff = max(maxdiff, diff)
                    tally('every saved pre/post KS value reproduced by 56\'s KS on the replayed parts (within the saved precision)', diff <= tol)
                    sc = np.array([ks_2samp(X[pre][:, j], Xp[:, j]).statistic for j in range(Xp.shape[1])], dtype=saved.dtype)
                    tally('every saved pre/post KS value equal bit for bit to scipy\'s KS on the replayed parts', np.array_equal(sc, saved))
                    m = MAN[(MAN.dataset == ds) & (MAN.ci == ci) & (MAN.rep == rep) & (MAN.part == p) & (MAN['sample'] == 'full')]
                    nch = int((Xp[:, S] != X0[p][:, S]).any(1).sum())
                    tally('manipulation log: changed-row count reproduced', len(m) == 1 and int(m.n_changed.iloc[0]) == nch)
                # R_W on the full reference parts and on both half samples (56's own half rebuild: covariate and concept
                # rows restricted to the half; dependency cycle re-applied inside the half, so no donor crosses halves)
                rw = np.array([wasserstein_distance(X['ref_pre'][:, j], X['ref_post'][:, j]) for j in range(X['ref_pre'].shape[1])])
                tally('R_W scores on the full reference parts recomputed exactly', np.allclose(rw, z['ref__R_W'], rtol=0, atol=1e-12))
                order_r = np.asarray(z['cycle_order__ref_post'])
                for h_ in 'AB':
                    posp = np.asarray(z[f'halfpos{h_}__ref_pre'])
                    posq = np.asarray(z[f'halfpos{h_}__ref_post'])
                    hpre = X0['ref_pre'][posp]
                    if arm == 'dependency':
                        X0h = X0['ref_post'][posq]
                        hpost = X0h.copy()
                        oh = np.searchsorted(posq, order_r[np.isin(order_r, posq)])
                        if len(oh) >= 2:
                            hpost[np.ix_(oh, S)] = X0h[np.ix_(np.roll(oh, -1), S)]
                    else:
                        hpost = X['ref_post'][posq]
                    rwh = np.array([wasserstein_distance(hpre[:, j], hpost[:, j]) for j in range(hpre.shape[1])])
                    tally('R_W half-sample scores recomputed exactly (donors never cross halves)',
                          np.allclose(rwh, z[f'half{h_}__R_W'], rtol=0, atol=1e-12))
                stacked = np.vstack([X[p] for p in PARTS55])
                c = CEL[(CEL.dataset == ds) & (CEL.ci == ci) & (CEL.rep == rep)]
                tally('new vector collisions after manipulation reproduced', len(c) == 1 and
                      int(c.new_collisions.iloc[0]) == len(stacked) - unique_rows(stacked))
        del M_main, R_res
    for item, (n, k) in tallies.items():
        au.check('E', f'55 values: {item}', n == k, n, k, 'leakage' if 'share' in item else 'numerical difference',
                 f'{n - k} of {n} failed')
    au.notes.append(f'55 value-level replay: largest |KS difference| {maxdiff:.3g} over all features, parts and cells')
    return tallies


# =========================================================================== #
# A. data integrity
# =========================================================================== #
def manifest(au, scope=('29', '30', '31', '31B', '32A', '32B', '33', '34', '51', '52', '53', '54', '55')):
    seen = set()
    for nb in scope:
        paths = []
        for k, rel in FILES[nb].items():
            p = au.res / rel
            if p.is_dir():
                paths += [q for q in p.rglob('*') if q.is_file()]
            elif p.exists():
                paths.append(p)
        for p in sorted(paths):
            if p in seen:
                continue
            seen.add(p)
            rows = None
            if p.suffix == '.csv':
                try:
                    rows = len(pd.read_csv(p))           # parsed records, not newline characters
                except Exception:
                    rows = None
            au.manifest.append({'notebook': nb, 'file': str(p.relative_to(au.res)), 'bytes': p.stat().st_size,
                                'rows': rows, 'sha256': sha256(p)})


def compare_with_copies(au, other_root, label='repository copy'):
    """Changed input files: every manifest file that also exists under `other_root` (same relative path) must have the
    same SHA-256 (for example the committed result files of 29-34, 52 and 53 against the Drive copies)."""
    other_root = Path(other_root)
    n = same = 0
    diff = []
    for m in au.manifest:
        q = other_root / m['file']
        if q.exists() and q.is_file():
            n += 1
            if sha256(q) == m['sha256']:
                same += 1
            else:
                diff.append(m['file'])
    au.check('A', f'input files identical to the {label} ({n} files compared)', n > 0 and same == n, n, same,
             'changed input files', '; '.join(diff[:10]))
    return diff


def integrity_tables(au):
    for nb in ['29', '30', '31', '31B', '32A', '32B', '33', '51', '52', '53', '54']:
        R = au.csv(nb, 'raw') if nb != '54' else pd.read_csv(au.nbdir('54') / '54_raw.csv')
        if not au.check('A', f'{nb}: raw file present', R is not None, 'file', 'missing', 'unavailable evidence'):
            continue
        au.check('A', f'{nb}: raw rows', len(R) == EXPECTED_ROWS[nb], EXPECTED_ROWS[nb], len(R), 'missing or unexpected rows')
        dup = int(R.duplicated(KEYS[nb]).sum())
        au.check('A', f'{nb}: no duplicate keys ({", ".join(KEYS[nb])})', dup == 0, 0, dup, 'duplicates')
        cell = CELL_OF[nb]
        combo = [c for c in KEYS[nb] if c not in cell]
        sets = R.groupby(cell)[combo].apply(lambda g: frozenset(map(tuple, g.to_numpy().tolist())))
        n_distinct = sets.map(len)
        au.check('A', f'{nb}: every cell has the same set of {"/".join(combo)} rows', sets.nunique() == 1,
                 'one set', f'{sets.nunique()} different sets (sizes {sorted(n_distinct.unique())[:5]})',
                 'missing combinations')
        for col in ['precision', 'group_precision', 'nl_group_precision']:
            if col in R:
                exact_num(au, R, col, 'A', f'{nb} raw')
        if 'plant_seed' in R:
            per = R.groupby(cell).plant_seed.nunique()
            au.check('A', f'{nb}: one plant seed per cell, distinct across cells',
                     (per == 1).all() and R.groupby(cell).plant_seed.first().is_unique, True, False, 'incorrect seeds')
    # plant-seed formulas (pre-registered)
    R = au.csv('52', 'raw')
    if R is not None:
        conds = [('covariate_add', 0.10, 1.0), ('covariate_add', 0.50, 1.0), ('covariate_quantile', 0.10, 0.30),
                 ('covariate_quantile', 0.50, 0.30)] + [('dependency', q, 0.0) for q in [0.10, 0.25, 0.50, 0.75]]
        ci = {c: i for i, c in enumerate(conds)}
        exp = [300000 * (DATASETS16.index(r.dataset) + 1) + 1000 * ci[(r.arm, round(r.q, 2), round(r.mag, 2))] + r.seed
               for r in R.itertuples()]
        au.check('A', '52: plant seed = 300000 (dataset + 1) + 1000 condition + seed', (R.plant_seed.to_numpy() == exp).all(),
                 'all rows', int((R.plant_seed.to_numpy() != exp).sum()), 'incorrect seeds')
    R = au.csv('53', 'raw')
    if R is not None:
        conds = ([('covariate_add', q, m) for m in [0.10, 0.25, 0.50, 1.00] for q in [0.10, 0.50]] +
                 [('covariate_quantile', q, t) for t in [0.05, 0.30] for q in [0.10, 0.50]] +
                 [('dependency', q, 0.0) for q in [0.10, 0.25, 0.50, 0.75]])
        ci = {c: i for i, c in enumerate(conds)}
        exp = [500000 * (DATASETS16.index(r.dataset) + 1) + 1000 * ci[(r.arm, round(r.q, 2), round(r.mag, 2))] + 42
               for r in R.itertuples()]
        au.check('A', '53: plant seed = 500000 (dataset + 1) + 1000 condition + 42', (R.plant_seed.to_numpy() == exp).all(),
                 'all rows', int((R.plant_seed.to_numpy() != exp).sum()), 'incorrect seeds')
        au.check('A', '53: seed 42 throughout', (R.seed == 42).all(), 42, sorted(R.seed.unique()), 'incorrect seeds')
    integrity_54(au)
    integrity_55(au)


def integrity_54(au):
    d = au.nbdir('54')
    R = pd.read_csv(d / '54_raw.csv')
    au.check('A', '54: seeds 42, 1, 7, 13, 99', set(R.seed) == {42, 1, 7, 13, 99}, [42, 1, 7, 13, 99], sorted(R.seed.unique()),
             'incorrect seeds')
    au.check('A', '54: 18 settings (9 families x 2 prevalences)', len(R[['dataset', 'family', 'p']].drop_duplicates()) == 18,
             18, len(R[['dataset', 'family', 'p']].drop_duplicates()), 'missing combinations')
    au.check('A', '54: references', set(R.reference) == set(REFS54), REFS54, sorted(R.reference.unique()), 'unexpected rows')
    au.check('A', '54: precision = hits / 10 and group precision = group hits / 10 (every row)',
             np.allclose(R.precision, R.hits / 10, atol=1e-12) and np.allclose(R.group_precision, R.group_hits / 10, atol=1e-12),
             True, False, 'invalid precision values')
    done = list((d / 'done').glob('*.json')) if (d / 'done').exists() else []
    au.check('A', '54: 18 block markers', len(done) == 18, 18, len(done),
             'incomplete checkpoints' if (d / 'done').exists() else 'unavailable evidence')
    rep = json.load(open(d / '54_reproduction_report.json')) if (d / '54_reproduction_report.json').exists() else {}
    au.check('A', '54: reproduction gate passed (section 2.5)', rep.get('gate_passed') is True, True, rep.get('gate_passed'),
             'changed conclusion')
    t2 = rep.get('tier2', {}).get('coverage', {})
    au.check('A', '54: Tier 2 compared all 900 records and 1,800 values, none mismatched',
             t2.get('records_31B') == 900 and t2.get('records_54') == 900 and t2.get('strict_values_compared') == 900 and
             t2.get('group_values_compared') == 900 and t2.get('strict_mismatched') == 0 and t2.get('group_mismatched') == 0,
             'complete', t2, 'changed conclusion')
    t1 = pd.read_csv(d / '54_tier1_checks.csv') if (d / '54_tier1_checks.csv').exists() else None
    if t1 is not None:
        okcol = [c for c in t1.columns if c in ('ok', 'passed', 'pass')]
        allok = bool(t1[okcol[0]].all()) if okcol else None
        au.check('A', '54: Tier 1 deterministic checks all passed', allok is True and len(t1) == 288, 288,
                 (len(t1), allok), 'changed conclusion')
    meta = json.load(open(d / '54_run_meta.json')) if (d / '54_run_meta.json').exists() else {}
    txt = json.dumps(meta)
    for h, what in (('f7153717512b012fbc9c3b6e0510debbbef50b11', 'joint pre-registration freeze'),
                    ('ed6ed8d68031582c8d5dc3a127447649dcafdd7e', '54 addendum'),
                    ('fa406952c7ae4a92e1ea9f30b8d7f2dac592ee4e', 'implementation commit')):
        au.check('A', f'54: run metadata records the {what} ({h[:7]})', h in txt or h in json.dumps(rep), h, 'absent',
                 'changed input files')


def integrity_55(au):
    d = au.nbdir('55')
    exp = {'55_raw.csv': 5376, '55_vs_reference.csv': 18432, '55_stability.csv': 2304, '55_agreement.csv': 5760,
           '55_cells.csv': 384, '55_pool_log.csv': 16, '55_manipulation_log.csv': 384 * 3 + 16 * 4 * 2 * 4}
    for f, n in exp.items():
        p = d / f
        got = len(pd.read_csv(p)) if p.exists() else None
        au.check('A', f'55: {f} rows', got == n, n, got, 'missing or unexpected rows')
    R = pd.read_csv(d / '55_raw.csv')
    au.check('A', '55: no duplicate (cell, ranking) rows', not R.duplicated(CK + ['name']).any(), 0,
             int(R.duplicated(CK + ['name']).sum()), 'duplicates')
    au.check('A', '55: every cell has the 6 references and 8 localizers',
             (R.groupby(CK).name.apply(frozenset) == frozenset(REFS55 + LOCS55)).all(), 14, 'differs', 'missing combinations')
    for c in ['hits10', 'nl_hits', 'j_plantable', 'aff05_hits', 'aff03_hits']:
        au.check('A', f'55: {c} whole numbers in 0..10', R[c].between(0, 10).all() and (R[c] == R[c].round()).all(), True,
                 False, 'invalid precision values')
    for sub, n in (('done', 384), ('scores', 384), ('pools', 16)):
        k = len(list((d / sub).glob('*'))) if (d / sub).exists() else 0
        au.check('A', f'55: {sub}/ holds {n} files', k == n, n, k, 'incomplete checkpoints')
    fails = list(d.glob('55_integrity_failure_*.json'))
    if fails:
        au.notes.append(f'55: {len(fails)} integrity-failure record(s) present from earlier sessions: '
                        + ', '.join(p.name for p in fails) + ' (a cell that failed is rerun from scratch; checked by the '
                        'completeness checks above)')
    meta = json.load(open(d / '55_run_meta.json')) if (d / '55_run_meta.json').exists() else {}
    au.check('A', '55: run metadata names the joint freeze f715371',
             meta.get('prereg_git_hash') == 'f7153717512b012fbc9c3b6e0510debbbef50b11', 'f715371',
             meta.get('prereg_git_hash'), 'changed input files')
    if not au.synthetic55:
        au.check('A', '55: run metadata names the implementation commit fa40695',
                 meta.get('implementation_commit') == 'fa406952c7ae4a92e1ea9f30b8d7f2dac592ee4e', 'fa40695',
                 meta.get('implementation_commit'), 'changed input files')


def leakage_31B_54(au):
    """Disjoint roles from 31B's saved row indices and 54's reconstructed ones."""
    rid = au.res / FILES['31B']['row_ids']
    if not au.check('A', '31B row-index folder present', rid.exists(), 'folder', 'missing', 'unavailable evidence'):
        return
    n_ok = n_all = 0
    probs = []
    for f in sorted(rid.glob('*_roles.npz')):
        tag = f.name[:-len('_roles.npz')]
        z = np.load(f)
        roles = {k: np.asarray(z[k]) for k in z.files}
        allr = np.concatenate(list(roles.values()))
        n_all += 1
        ok = len(allr) == len(np.unique(allr))
        for wf in sorted(rid.glob(f'{tag}_p*_windows.npz')):
            w = np.load(wf)
            orc = set(roles['b_or_pre']) | set(roles['b_or_post']) | set(roles['h_or_tr'])
            hoc = set(roles['b_ho_pre']) | set(roles['b_ho_post']) | set(roles['h_or_ho'])
            ok &= set(w['oracle_train'].tolist()) <= orc and set(w['oracle_holdout'].tolist()) <= hoc
            for k in w.files:
                if k.endswith('_pre') and k.startswith('seed'):
                    ok &= set(w[k].tolist()) <= set(roles['b_ev_pre'])
                if k.endswith('_post') and k.startswith('seed'):
                    ok &= set(w[k].tolist()) <= set(roles['b_ev_post']) | set(roles['h_ev'])
            p54 = au.nbdir('54') / 'row_ids' / f'{wf.stem.replace("_windows", "")}_reconstructed.npz'
            if p54.exists():
                r = np.load(p54)
                ok &= set(r['rw_pre'].tolist()) <= set(roles['b_rw_pre'])
                ok &= set(r['rw_post'].tolist()) <= set(roles['b_rw_post']) | set(roles['h_rw'])
                ok &= np.array_equal(r['holdout_rows'], w['oracle_holdout'])
                ok &= all(int(r[f'shap_rows_{m}'].max()) < len(r['holdout_rows']) for m in MODELS)
            elif (au.nbdir('54') / 'row_ids').exists():
                ok = False
                probs.append(f'{p54.name} missing')
        n_ok += bool(ok)
        if not ok:
            probs.append(tag)
    au.check('A', '31B/54: the 12 roles are disjoint; oracle, holdout, window and R_W rows lie in their own roles',
             n_ok == n_all and n_all > 0, n_all, n_ok, 'leakage', '; '.join(probs[:5]))


# =========================================================================== #
# D. real drift and reference switching
# =========================================================================== #
# values quoted in Sandesh's 56 plan (29 Dec 2026) and in the manuscript; checked at the stated rounding
QUOTED = {'31B gap (strict, family level)': (0.294, 3), '51 gap (strict, dataset level)': (0.356, 3),
          '54 cross-model SHAP gap A1 (strict)': (0.076, 3), '54 permutation gap A2 (strict)': (0.163, 3),
          '54 split-half overlap R_PI_rf': (0.189, 3), '54 split-half overlap R_PI_xgb': (0.289, 3),
          # Sandesh's reading of 54 (29 Dec 2026, 14:28 UTC): A1/A2 primary follow-up tests, E1-E6 exploratory
          '54 A1 Holm p (strict)': (0.629, 3), '54 A2 Holm p (strict)': (0.0078, 4), '54 A2 Holm p (group)': (0.0625, 4),
          '54 E1 same minus cross (strict)': (0.218, 3), '54 E1 Holm p (strict)': (0.0234, 4),
          '54 E6 cross minus PI (strict)': (-0.088, 3), '54 E6 Holm p (strict)': (0.363, 3)}
QUOTED_COUNTS = {'31B reversals strict': 7, '31B reversals group': 3, '51 reversals strict': 12, '51 reversals group': 9,
                 '54 PI (other model) reversals strict': 4, '54 A2 settings passing the joint stability threshold': 0}


def _ledger_value(au, source, test, metric, unit, field='new_mean'):
    L = [r for r in au.ledger if r['source'] == source and r['test'] == test and r['metric'] == metric
         and r['unit'] == unit and not r.get('leave_out')]
    return L[0][field] if len(L) == 1 else None


def margins_real(R, unit, refs_hi):
    """Per unit: exact mean (domain-SHAP - KS) under R_W and under the model's own R_SHAP, trees pooled."""
    R = R.copy()
    for col in ['precision', 'group_precision']:
        R['n_' + col] = np.rint(R[col] * DEN).astype(np.int64)
    out = {}
    for col in ['precision', 'group_precision']:
        n = 'n_' + col
        res = {}
        for refname, sel in (('R_W', lambda m: 'R_W'), ('R_SHAP', refs_hi)):
            parts = []
            for m in TREES:
                sh = R[(R.model == m) & (R.method == 'domain_shap') & (R.reference == sel(m))]
                ks = R[(R.model == 'none') & (R.method == 'ks') & (R.reference == sel(m))]
                parts.append((sh, ks))
            sh = pd.concat([p[0] for p in parts])
            ks = pd.concat([p[1] for p in parts])
            a, b = group_mean(sh, unit, n), group_mean(ks, unit, n)
            res[refname] = {u: a[u] - b[u] for u in a if u in b}
        out[col] = res
    return out


def real_drift(au):
    rows = []
    # 31B: gap and reversals (family = unit)
    v = _ledger_value(au, '34 ledger (31B)', 'C3', 'precision', 'family (pre-registered)')
    rows.append(_quoted(au, '31B gap (strict, family level)', v))
    R = au.csv('31B', 'raw')
    if R is not None:
        mg = margins_real(R, ['dataset', 'family'], lambda m: f'R_SHAP_{m}')
        for col, lab in (('precision', 'strict'), ('group_precision', 'group')):
            w, s = mg[col]['R_W'], mg[col]['R_SHAP']
            directional = sum(1 for u in w if w[u] < 0 and s[u] > 0)
            opposite = sum(1 for u in w if w[u] * s[u] < 0)
            rows.append(_count(au, f'31B reversals {lab}', directional, opposite, len(w)))
    # gas sensor (32B): non-replication kept
    for metric in ['precision', 'group_precision']:
        p = _ledger_value(au, '34 ledger (32B)', 'B3', metric, 'post batch (pre-registered)', 'new_p_holm')
        m = _ledger_value(au, '34 ledger (32B)', 'B3', metric, 'post batch (pre-registered)')
        rows.append({'item': f'gas sensor gap B3 ({metric})', 'recomputed': m, 'holm_p': p,
                     'reading': 'not significant: non-replication stays reported' if p is not None and p >= 0.05 else 'significant',
                     'status': 'recomputed'})
    # 51: gap and reversals (dataset = unit); the three thin R_W margins are flagged
    v = _ledger_value(au, '51', 'N1', 'precision', 'dataset (primary)')
    rows.append(_quoted(au, '51 gap (strict, dataset level)', v))
    R = au.csv('51', 'raw')
    if R is not None:
        R = R[R.model.isin(['none'] + TREES)]
        mg = margins_real(R, ['dataset'], lambda m: f'R_SHAP_{m}')
        for col, lab in (('precision', 'strict'), ('group_precision', 'group')):
            w, s = mg[col]['R_W'], mg[col]['R_SHAP']
            directional = sum(1 for u in w if w[u] < 0 and s[u] > 0)
            opposite = sum(1 for u in w if w[u] * s[u] < 0)
            r = _count(au, f'51 reversals {lab}', directional, opposite, len(w))
            thin = sorted((u[0], round(float(-w[u]), 4)) for u in w if w[u] < 0 and s[u] > 0 and -w[u] <= F(11, 1000))
            r['note'] = f'reversals resting on a KS lead under R_W of at most 0.011: {thin}'
            rows.append(r)
    # 54
    for k, lab in (('A1', '54 cross-model SHAP gap A1 (strict)'), ('A2', '54 permutation gap A2 (strict)')):
        rows.append(_quoted(au, lab, _ledger_value(au, '54 (path 1)', k, 'strict', 'dataset+family')))
    for k, metric, field, lab in (('A1', 'strict', 'new_p_holm', '54 A1 Holm p (strict)'),
                                  ('A2', 'strict', 'new_p_holm', '54 A2 Holm p (strict)'),
                                  ('A2', 'group', 'new_p_holm', '54 A2 Holm p (group)'),
                                  ('E1', 'strict', 'new_mean', '54 E1 same minus cross (strict)'),
                                  ('E1', 'strict', 'new_p_holm', '54 E1 Holm p (strict)'),
                                  ('E6', 'strict', 'new_mean', '54 E6 cross minus PI (strict)'),
                                  ('E6', 'strict', 'new_p_holm', '54 E6 Holm p (strict)')):
        rows.append(_quoted(au, lab, _ledger_value(au, '54 (path 1)', k, metric, 'dataset+family', field)))
    st = pd.read_csv(au.nbdir('54') / '54_stability.csv')
    for r_ in ('R_PI_rf', 'R_PI_xgb'):
        x = st[(st.measure == 'split_half') & (st.reference == r_)].overlap
        rows.append(_quoted(au, f'54 split-half overlap {r_}', float(x.mean()) if len(x) else None))
    if '54_reversals' in au.cache:
        R54 = au.cache['54_reversals']
        k = R54[(R54.scoring == 'strict') & (R54.contrast == "PI, other model (R_PI_m')")]
        rows.append(_count(au, '54 PI (other model) reversals strict', int(k.reversal.sum()), int(k.reversal.sum()), len(k)))
        for (sc, ct), g in R54.groupby(['scoring', 'contrast']):
            rows.append({'item': f'54 reversals {sc}, {ct}', 'recomputed': int(g.reversal.sum()), 'ties': int(g.tie.sum()),
                         'families': len(g), 'status': 'recomputed'})
    rows += dependence_54(au)
    sf = stability_filter_54(au)
    rows += sf
    a2 = [r for r in sf if r['item'] == '54 stability-filtered A2']
    if a2:
        rows.append(_count(au, '54 A2 settings passing the joint stability threshold', a2[0]['settings_kept'],
                           a2[0]['settings_kept'], 18))
    rows += levels_54(au)
    au.realdrift = rows
    return rows


def _quoted(au, item, value):
    q, dec = QUOTED[item]
    ok = value is not None and round(float(value), dec) == q
    au.check('D', f'{item}: recomputed value rounds to the quoted {q}', ok, q, None if value is None else round(float(value), 6),
             'changed conclusion' if value is not None else 'unavailable evidence')
    return {'item': item, 'quoted': q, 'recomputed': None if value is None else float(value), 'status': 'pass' if ok else 'FAIL'}


def _count(au, item, directional, opposite, n):
    q = QUOTED_COUNTS[item]
    ok = directional == q
    au.check('D', f'{item}: {q} of {n} (exact signs)', ok, q, directional, 'direction count',
             f'strictly opposite signs in either direction: {opposite}')
    return {'item': item, 'quoted': q, 'recomputed': directional, 'opposite_signs_any_direction': opposite, 'units': n,
            'status': 'pass' if ok else 'FAIL'}


def dependence_54(au):
    """PREREG_54 section 4.3: dataset-weighted means, signs per dataset, leave one dataset out (A1, A2, E6)."""
    Q = au.cache.get('54_Q')
    if Q is None:
        return []
    D = pd.read_csv(au.nbdir('54') / '54_dependence.csv')
    out = []
    for k, lab in (('A1', LABEL54['A1']), ('A2', LABEL54['A2']), ('E6', LABEL54['E6'])):
        x = Q[k]
        dsets = sorted({u[0] for u in x})
        dm = {ds: A.fmean([v for u, v in x.items() if u[0] == ds]) for ds in dsets}
        row = {'item': f'54 dependence {k}', 'family_mean': float(A.fmean(x.values())),
               'dataset_weighted': float(A.fmean(dm.values()))}
        for ds in dsets:
            vals = [v for u, v in x.items() if u[0] == ds]
            row[f'{ds}_mean'] = float(dm[ds])
            row[f'{ds}_signs(+/0/-)'] = f"{sum(v > 0 for v in vals)}/{sum(v == 0 for v in vals)}/{sum(v < 0 for v in vals)}"
            rest = [v for u, v in x.items() if u[0] != ds]
            row[f'without_{ds}'] = f"{float(A.fmean(rest)):+.3f} ({sum(v > 0 for v in rest)}/{len(rest)} pos)"
        row['same_sign_all_datasets'] = len({(v > 0) - (v < 0) for v in dm.values()}) == 1 and list(dm.values())[0] != 0
        o = _orig(D, quantity=lab)
        ok = o is not None and close(row['family_mean'], o['family_mean']) and close(row['dataset_weighted'], o['dataset_weighted']) \
            and all(str(o[c]) == str(row[c]) for c in row if 'signs' in c or c.startswith('without_')) \
            and bool(o['same_sign_all_datasets']) == bool(row['same_sign_all_datasets'])
        au.check('D', f'54 dependence reporting {k}: recomputed equals 54_dependence.csv', ok, 'equal', 'differs',
                 'numerical difference')
        row['status'] = 'pass' if ok else 'FAIL'
        out.append(row)
    return out


def stability_filter_54(au):
    """Reference-stability sensitivity: settings whose split-half overlap is >= 0.80 for R_W and every reference in the
    contrast (descriptive; the full sample stays primary)."""
    H = au.cache.get('54_H1')
    if H is None:
        return []
    st = pd.read_csv(au.nbdir('54') / '54_stability.csv')
    st = st.assign(p=st.p.astype(float).round(2))
    sh = st[st.measure == 'split_half'].pivot_table(index=['dataset', 'family', 'p'], columns='reference', values='overlap')
    D18 = family_deltas_54(H.assign(p=H.p.astype(float).round(2)), 'hits', ('dataset', 'family', 'p'))
    Q18 = quantities_54(D18, sorted({k[:-2] for k in D18}))
    FL = pd.read_csv(au.nbdir('54') / '54_stability_filtered.csv')
    out = []
    for k, rr in {'A1': ['R_SHAP_rf', 'R_SHAP_xgb'], 'A2': ['R_PI_rf', 'R_PI_xgb'],
                  'E6': ['R_SHAP_rf', 'R_SHAP_xgb', 'R_PI_rf', 'R_PI_xgb']}.items():
        keep = (sh[['R_W'] + rr] >= 0.80 - 1e-12).all(axis=1)
        kept = {u: v for u, v in Q18[k].items() if keep.get(u, False)}
        fam = {}
        for u, v in kept.items():
            fam.setdefault(u[:2], []).append(v)
        x = [sum(v, F(0)) / len(v) for _, v in sorted(fam.items())]
        t = A.unit_test(x) if x else {}
        o = _orig(FL, quantity=LABEL54[k])
        ok = o is not None and int(o['settings_kept']) == int(keep.sum()) and int(o['families_nonempty']) == len(x) and \
            (not x or (close(t['mean'], o['mean']) and close(t['p'], o['p_descriptive'])))
        au.check('D', f'54 stability-filtered {k}: settings kept, families and estimate equal 54_stability_filtered.csv', ok,
                 None if o is None else (o['settings_kept'], o['families_nonempty']), (int(keep.sum()), len(x)),
                 'reference instability')
        out.append({'item': f'54 stability-filtered {k}', 'settings_kept': int(keep.sum()), 'families': len(x),
                    'recomputed': ffloat(t.get('mean')), 'p_descriptive': ffloat(t.get('p')), 'status': 'pass' if ok else 'FAIL'})
    return out


def levels_54(au):
    """Absolute precision next to the relative gaps: KS's precision under every reference (family means)."""
    H = au.cache.get('54_H1')
    if H is None:
        return []
    k = H[(H.model == 'none') & (H.method == 'ks')]
    out = []
    for r in REFS54:
        g = k[k.reference == r].groupby(['dataset', 'family']).hits.mean() / 10
        out.append({'item': f'54 KS precision under {r} (mean over families)', 'recomputed': float(g.mean()),
                    'status': 'descriptive'})
    return out


# =========================================================================== #
# F. robustness and controls; G. FSL-Net; H. claims; I. package
# =========================================================================== #
def sensitivity(au):
    """One row per (source, test): every scoring/unit variant, and the leave-one-out range, from the ledger."""
    L = pd.DataFrame(au.ledger)
    if L.empty:
        return
    main = L[L.leave_out.fillna('') == '']
    for (src, test), g in main.groupby(['source', 'test']):
        for r in g.itertuples():
            au.sens.append({'source': src, 'test': test, 'variant': f'{r.metric} | {r.unit}', 'mean': r.new_mean,
                            'hl': getattr(r, 'new_hl', np.nan), 'p_holm': getattr(r, 'new_p_holm', np.nan),
                            'verdict': getattr(r, 'new_verdict', '')})
    loo = L[L.leave_out.fillna('') != '']
    for (src, test, metric), g in loo.groupby(['source', 'test', 'metric']):
        au.sens.append({'source': src, 'test': test, 'variant': f'leave one out ({len(g)} reruns), {metric}',
                        'mean': f'{g.new_mean.min():+.4f} .. {g.new_mean.max():+.4f}',
                        'p_holm': f'max {g.new_p_holm.max():.4g}', 'verdict': f"holds in {int((g.new_verdict == 'holds').sum())} of {len(g)}"})


def random_baselines(au):
    """Controls: the random ranking's precision against its chance level, wherever a random localizer was scored."""
    for nb in ['29', '32A', '33', '52', '53']:
        R = au.csv(nb, 'raw')
        if R is None or 'random' not in set(R.method):
            continue
        r = R[R.method == 'random']
        au.controls.append({'notebook': nb, 'control': 'random ranking vs chance level (strict precision)',
                            'ranking': 'random', 'mean_precision': float(r.precision.mean()),
                            'mean_chance': float(r.chance.mean()) if 'chance' in r else np.nan, 'n_rows': len(r),
                            'result': 'descriptive'})


FSLNET_DOC = 'audit56_fslnet_training.csv'     # documentation table, written from FSL-Net's paper and code (56G)


def fslnet_section(au):
    p = Path(getattr(au, 'fslnet_doc', None) or Path(__file__).resolve().parent / FSLNET_DOC)
    doc = pd.read_csv(p) if p.exists() else None
    au.check('G', 'FSL-Net training-data documentation table present', doc is not None, FSLNET_DOC, 'missing',
             'unavailable evidence')
    # computed part: every dependency-drift conclusion that involves FSL-Net, next to the alternatives without it
    L = pd.DataFrame(au.ledger)
    rows = []
    if not L.empty:
        main = L[L.leave_out.fillna('') == '']
        lab = {'29': {'H6': 'FSL-Net vs KS (covariate)', 'H7': 'domain-SHAP vs FSL-Net (dependency)', 'H3': 'cond-KS vs KS (dependency)'},
               '32A': {'A3': 'FSL-Net vs KS (dependency)', 'A6': 'FSL-Net vs KS (covariate)', 'A7': 'FSL-Net vs domain-SHAP (dependency)'},
               '33': {'S1': 'FSL-Net vs KS (dependency)', 'S5': 'FSL-Net vs domain-SHAP (dependency)'},
               '52': {'B2': 'conditional permutation importance vs KS (dependency)', 'A3': 'IG vs KS (dependency)', 'A4': 'conditional SHAP vs KS (dependency)'},
               '51': {'X4': 'FSL-Net vs KS under R_W', 'X7': 'conditional gap (cond-KS)'}}
        for nb, tests in lab.items():
            for t, what in tests.items():
                src = f'34 ledger ({nb})' if nb in ('29', '32A', '33') else nb
                g = main[(main.source == src) & (main.test == t)]
                for r in g.itertuples():
                    rows.append({'source': src, 'test': t, 'what': what, 'involves_fslnet': 'FSL-Net' in what,
                                 'metric': r.metric, 'unit': r.unit, 'mean': r.new_mean, 'p_holm': r.new_p_holm,
                                 'verdict': r.new_verdict})
    au.fslnet = {'doc': doc, 'conclusions': pd.DataFrame(rows)}


def claims(au, register):
    """56H: every row of the claims register (claim, location, printed value, evidence) checked against the
    recomputed evidence. Evidence kinds: ledger (source/test/metric/unit/field), realdrift (item/field), manual."""
    if register is None or not Path(register).exists():
        au.check('H', 'claims register present', False, 'register file', 'missing', 'unavailable evidence',
                 'the register is written after 51, 54 and 55 are in the manuscript')
        return
    C = pd.read_csv(register)
    L = pd.DataFrame(au.ledger)
    RD = pd.DataFrame(getattr(au, 'realdrift', []))
    out = []
    for r in C.itertuples():
        val = None
        if r.evidence_kind == 'ledger':
            g = L[(L.source == r.source) & (L.test == r.test) & (L.metric == r.metric) & (L.unit == r.unit) &
                  (L.leave_out.fillna('') == '')]
            val = g.iloc[0][r.field] if len(g) == 1 else None
        elif r.evidence_kind == 'realdrift' and not RD.empty:
            g = RD[RD['item'] == r.source]
            val = g.iloc[0][r.field] if len(g) == 1 else None
        decision = 'manual check'
        if val is not None and not (isinstance(val, float) and math.isnan(val)):
            try:
                printed = float(str(r.printed).replace('+', '').replace('−', '-'))
                dec = int(r.decimals)
                decision = 'supported' if round(float(val), dec) == round(printed, dec) else 'printed value differs'
            except ValueError:
                decision = 'supported' if str(val) == str(r.printed) else 'printed value differs'
        elif r.evidence_kind != 'manual':
            decision = 'evidence not found'
        out.append({**r._asdict(), 'recomputed': val, 'decision': decision})
        if decision in ('printed value differs', 'evidence not found'):
            au.check('H', f'claim {r.claim_id} ({r.location})', False, r.printed, val, 'manuscript', decision)
    au.claims = pd.DataFrame(out)


ACTIONS = {'changed conclusion': 'pause and reconcile before any manuscript change',
           'leakage': 'investigate; a rerun may be needed (decided by Sandesh)',
           'ranking error': 'locate the cause; recompute the affected rows; report',
           'numerical difference': 'locate the cause; correct the reported value; report',
           'rounding': 'correct the printed value if it changes at the printed precision',
           'direction count': 'use exact counts in every table and text',
           'reference instability': 'report the stability-filtered estimate next to the full sample',
           'unavailable evidence': 'obtain the file or state the limitation',
           'invalid precision values': 'locate the cause; recompute', 'incorrect seeds': 'investigate before use',
           'missing or unexpected rows': 'investigate before use', 'duplicates': 'investigate before use',
           'missing combinations': 'investigate before use', 'incomplete checkpoints': 'investigate before use',
           'changed input files': 'compare with the committed copies; investigate', 'manuscript': 'correct the manuscript',
           'unexpected rows': 'investigate before use', 'error': 'investigate',
           'pending export': ('PENDING: 55 has not finished exporting or Drive has not finished synchronising; no 55 result '
                              'is certified or interpreted; run 56 again once the export is complete')}


# Changes to the audit code after commit f1651e6 (committed before 55's results were read), made in response to
# Sandesh's review of 29 Dec 2026 (15:07 UTC) and still before 55's results were read. Written to 56_deviations.md.
CODE_CHANGES_AFTER_F1651E6 = [
    'Safeguard 1: 55 counts as complete only when, besides the 384 markers with the expected keys and a score archive '
    'for each, every final export and 55_run_meta.json are present and belong to the same finished run (metadata '
    'after the last marker, primary rows of 55_tests.csv equal to the metadata, file times in order); otherwise every '
    '55 section is skipped and the decision is UNAVAILABLE (pending export), never a failed prediction. The Colab cell '
    'also requires the files under results/55 to be unchanged over one minute.',
    'Safeguard 2: membership of the |Spearman| >= 0.5 / 0.3 affected sets is decided from the stored float32 copy only '
    'where float32 rounding cannot change it (a stored value equal to float32(threshold) is undecided); undecided rows '
    'are recomputed at float64 from the reserve rows in the value replay, or marked UNAVAILABLE for those rows only. '
    'Thresholds unchanged.',
    'Safeguard 3: every reported p value is exact at any number of nonzero units (integer counts by Kronecker '
    'substitution; before: float recursion above 60). The interval search may use the float recursion above 60, but '
    'every float decision next to a switch between accepted and rejected shifts, or within 1e-6 of alpha, is rechecked '
    'with integer counts, and any disagreement reruns the whole search exactly.',
    'Interval shapes: the shape of every accepted set is recorded (56_ci_shape.csv), and the number of non-contiguous '
    'sets, empty sets and the zero rule are regenerated from the corrected ledger (page 14 of the draft).',
    'Every ledger row that differs from its original now gets its own decision (before: listed, not decided); the ten '
    'known direction-file tie errors of 52/53 are decided CORRECT (before: PASS as "differs as logged").',
    'Counts print as integers in RESULTS_56.md.']


def ledger_difference_checks(au):
    """One check per ledger row that differs from its original, so that each difference gets a decision (PLAN_56
    section 4). Derived at packaging time from the ledger; not stored with the other checks."""
    out = []
    for r in au.ledger:
        if r['status'] == 'match':
            continue
        src = r['source']
        lab = src[src.index('(') + 1:src.index(')')] if src.startswith('34 ledger (') else src
        lo = f" | without {r['leave_out']}" if r.get('leave_out') else ''
        out.append({'section': 'C', 'item': f"ledger row {lab} {r['test']} [{r['metric']} | {r['unit']}{lo}] equals the "
                    f"original ({src})", 'status': 'FAIL', 'expected': 'original values',
                    'observed': r['status'], 'detail': f"verdict {r.get('orig_verdict')} -> {r.get('new_verdict')}",
                    'category': r['category'] or 'numerical difference'})
    return out


def _cell(v):
    """Counts print as integers (292, not 292.0)."""
    if isinstance(v, (float, np.floating)) and not math.isnan(v) and float(v).is_integer():
        return str(int(v))
    return str(v)


def package(au, meta):
    out = au.out
    pd.DataFrame(au.manifest).to_csv(out / '56_manifest.csv', index=False)
    C = pd.DataFrame(au.checks + ledger_difference_checks(au))
    C['decision'] = C.apply(status_of, axis=1)
    C['action'] = [('' if d == 'PASS' else KNOWN_CORRECTIONS.get(next((k for k in KNOWN_CORRECTIONS if k in i), ''), '')
                    or ACTIONS.get(c, '')) for d, i, c in zip(C.decision, C['item'], C.category)]
    C.to_csv(out / '56_checks.csv', index=False)
    pd.DataFrame(au.scorediff, columns=['notebook', 'what', 'saved', 'from_scores']).to_csv(out / '56_score_differences.csv', index=False) \
        if not au.scorediff else pd.DataFrame(au.scorediff).to_csv(out / '56_score_differences.csv', index=False)
    L = pd.DataFrame(au.ledger)
    L.to_csv(out / '56_ledger.csv', index=False)
    pd.DataFrame(au.sens).to_csv(out / '56_sensitivity.csv', index=False)
    if au.ci_shape:
        pd.DataFrame(au.ci_shape).to_csv(out / '56_ci_shape.csv', index=False)
    pd.DataFrame(au.controls).to_csv(out / '56_controls.csv', index=False)
    if getattr(au, 'realdrift', None):
        pd.DataFrame(au.realdrift).to_csv(out / '56_real_drift.csv', index=False)
    if getattr(au, 'fslnet', None):
        if au.fslnet['doc'] is not None:
            au.fslnet['doc'].to_csv(out / '56_fslnet_training.csv', index=False)
        au.fslnet['conclusions'].to_csv(out / '56_fslnet_conclusions.csv', index=False)
    if getattr(au, 'claims', None) is not None:
        au.claims.to_csv(out / '56_claims.csv', index=False)
    # deviations and findings
    dev = ['# Notebook 56: deviations and findings', '', f"Run: {meta.get('utc')}; code commit {meta.get('code_commit')}", '']
    dev += ['## Deviations from the implementation plan', ''] + ([f'- {d}' for d in au.deviations] or ['- none']) + ['']
    dev += ['## Code changes after commit f1651e6 (before 55\'s results were read)', ''] + \
        [f'- {c}' for c in CODE_CHANGES_AFTER_F1651E6] + ['']
    dev += ['## Notes', ''] + ([f'- {n}' for n in au.notes] or ['- none']) + ['']
    bad = C[C.status != 'pass']
    dev += ['## Failed checks, by category and action', '']
    for cat, g in bad.groupby('category'):
        dev.append(f'### {cat} ({len(g)}): {ACTIONS.get(cat, "")}')
        dev += [f'- [{r.section}] {r.item}: expected {r.expected}, observed {r.observed} {r.detail}' for r in g.itertuples()]
        dev.append('')
    if not L.empty:
        diff = L[L.status != 'match']
        dev += ['## Ledger rows that differ from the original', '']
        dev += [f'- {r.source} {r.test} [{r.metric} | {r.unit}{" | without " + str(r.leave_out) if r.leave_out else ""}]: '
                f'{r.status} ({r.category})' for r in diff.itertuples()] or ['- none']
    (out / '56_deviations.md').write_text('\n'.join(dev) + '\n')
    # summary
    s = ['# RESULTS_56: final statistical and reproducibility audit (Paper 1)', '',
         f"Generated {meta.get('utc')} from results root `{au.res}`; 56 code commit {meta.get('code_commit')}.", '',
         '## Checks', '', f'{(C.status == "pass").sum()} of {len(C)} checks passed.', '',
         '| decision | checks |', '|---|---|'] + [f'| {k} | {int((C.decision == k).sum())} |' for k in
                                                ('PASS', 'REPORT', 'CORRECT', 'UNAVAILABLE', 'BLOCK')] + ['']
    pend = C[C.category == 'pending export']
    if len(pend):
        s += ['**Notebook 55: PENDING.** Its final exports are incomplete or not yet synchronised, so no 55 result is '
              'certified or interpreted; rerun after 55 has written every export and its run metadata:', '']
        s += [f'- {r.item}: expected {r.expected}, observed {r.observed}' for r in pend.itertuples()] + ['']
    blk = C[C.decision == 'BLOCK']
    s += ['## Blocking findings (affected conclusions withheld until resolved)', '']
    s += [f'- [{r.section}] {r.item}: expected {r.expected}, observed {r.observed}' for r in blk.itertuples()] or ['- none']
    s += ['', '## Unavailable evidence (not certified)', '']
    s += [f'- [{r.section}] {r.item}' for r in C[C.decision == 'UNAVAILABLE'].itertuples()] or ['- none']
    s.append('')
    if getattr(au, 'counts', None) is not None:
        s += ['## Expected-count reconciliation (56_expected_counts.csv)', '', '| ' + ' | '.join(au.counts.columns) + ' |',
              '|' + '---|' * len(au.counts.columns)] + ['| ' + ' | '.join(_cell(v) for v in r) + ' |'
                                                       for r in au.counts.itertuples(index=False)] + ['']
    if len(bad):
        s += ['| category | failed | action |', '|---|---|---|']
        s += [f'| {cat} | {len(g)} | {ACTIONS.get(cat, "")} |' for cat, g in bad.groupby('category')]
        s.append('')
    if not L.empty:
        s += ['## Statistical ledger', '', '| source | rows | equal to the original | differ |', '|---|---|---|---|']
        for src, g in L.groupby('source', sort=False):
            s.append(f'| {src} | {len(g)} | {(g.status == "match").sum()} | {(g.status != "match").sum()} |')
        s.append('')
        tot = L[~L.source.str.contains('LODO|LOFO|cell level|path 2')]
        s += [f'Test rows (path 1, excluding leave-one-out reruns and cell-level descriptives): {len(tot)}; '
              f'leave-one-out reruns: {L[L.source.str.contains("LODO|LOFO") & ~L.source.str.contains("path 2")].shape[0]}.', '']
    s += ['## Corrections (CORRECT), kept apart from verdict changes', '']
    cor = C[C.decision == 'CORRECT']
    for cat, g in cor.groupby('category'):
        s += [f'### {cat} ({len(g)})', ''] + [f'- [{r.section}] {r.item}: expected {r.expected}, observed {r.observed}'
                                             for r in g.itertuples()] + ['']
    if cor.empty:
        s += ['- none', '']
    if not L.empty:
        ov, nv = L.orig_verdict.fillna('').astype(str), L.new_verdict.fillna('').astype(str)
        vc = L[(ov != '') & (ov != nv)]
        s += ['## Verdict changes (recomputed verdict differs from the original)', '']
        s += [f'- {r.source} {r.test} [{r.metric} | {r.unit}]: {r.orig_verdict} -> {r.new_verdict}' for r in vc.itertuples()] \
            or ['- none']
        s.append('')
    pg = C[C['item'].str.startswith('[page 14]')]
    if len(pg):
        s += ['## Confidence-set shapes and the zero rule (manuscript page 14), from the corrected ledger', '',
              '| decision | check | expected | observed | detail |', '|---|---|---|---|---|']
        s += [f'| {r.decision} | {r.item[10:]} | {r.expected} | {r.observed} | {r.detail} |' for r in pg.itertuples()]
        s += ['', 'Per-test shapes: 56_ci_shape.csv.', '']
    if getattr(au, 'realdrift', None):
        s += ['## Real drift (56D)', '']
        for r in au.realdrift:
            if 'quoted' in r:
                s.append(f"- {r['item']}: quoted {r['quoted']}, recomputed {r['recomputed']} ({r['status']})")
        s.append('')
    s += ['## Expected counts', '']
    for k, n in EXPECTED_TESTS.items():
        src = {'34': '34 ledger'}.get(k, k)
        got = int(L.source.str.startswith(src).sum() - L.source.str.contains('LODO|LOFO|path 2|cell level').where(
            L.source.str.startswith(src), False).sum()) if not L.empty else 0
        if k == '55':
            got = int(((L.source == '55 (path 1)') | (L.source == '55 cell level (path 1)')).sum())
        if k == '54':
            got = int((L.source == '54 (path 1)').sum())
        s.append(f'- {k}: expected {n} test rows, recomputed {got}; leave-one-out expected {EXPECTED_LOO.get(k, "-")}')
    (out / 'RESULTS_56.md').write_text('\n'.join(s) + '\n')
    json.dump(meta, open(out / '56_run_meta.json', 'w'), indent=2, default=str)


# =========================================================================== #
# driver
# =========================================================================== #
RECORDED_COMMITS = {'2bec45d': 'pre-registration of notebooks 50-53', 'f715371': 'joint freeze of PREREG_54 and PREREG_55',
                    'ed6ed8d': 'PREREG_54 addendum (reproduction rule)', 'fa40695': 'notebooks 54 and 55 implementation',
                    'ed16a66': 'hash fill in notebooks 54 and 55'}
STATUS_OF = {'rounding': 'CORRECT', 'direction count': 'CORRECT', 'manuscript': 'CORRECT',
             'reference instability': 'REPORT', 'unavailable evidence': 'UNAVAILABLE', 'pending export': 'UNAVAILABLE'}
# isolated, documented issues whose cause is known (PLAN_56 section 4: CORRECT = labeling, tie-count or rounding issue)
KNOWN_CORRECTIONS = {
    '33 P2': 'analysis 34 rounded unit values to 1e-10 before the interval inversion, which broke an exact tie at '
             '|1/120|; the exact upper end is 3/32 = 0.09375 (34 printed 0.0958); test, p value and verdict unchanged'}


def status_of(row):
    """PLAN_56 decision rules: PASS / REPORT / CORRECT / UNAVAILABLE / BLOCK."""
    if row['status'] == 'pass':
        return 'PASS'
    if any(k in row['item'] for k in KNOWN_CORRECTIONS) and row['category'] in ('numerical difference', 'rounding'):
        return 'CORRECT'
    return STATUS_OF.get(row['category'], 'BLOCK')


def code_hash():
    h = hashlib.sha256()
    for f in ('audit56.py', 'audit56_lib.py'):
        h.update(open(Path(__file__).with_name(f), 'rb').read())
    return h.hexdigest()


def resume_state(run_dir, chash, mhash):
    """The saved state of a run folder, or None for a new folder. Refuses (BLOCK) when the code or any input file
    changed since the folder was started (PLAN_56 section 1: resume only with the same manifest and code)."""
    import pickle
    f = Path(run_dir) / 'state.pkl'
    if not f.exists():
        return None
    st = pickle.load(open(f, 'rb'))
    if st['code_hash'] != chash or st['manifest_hash'] != mhash:
        raise SystemExit(f'BLOCK: run folder {run_dir} was made with other code or other inputs; start a new run-id '
                         f'(code {st["code_hash"][:8]} vs {chash[:8]}, inputs {st["manifest_hash"][:8]} vs {mhash[:8]})')
    return st


def main(res, out, register=None, synthetic55=False, nb55_values=None, code_commit='', verbose=True, copies=None,
         run_id=None, executed=None, fslnet_doc=None):
    """Runs every section into OUT/<run-id>/. A run folder is resumed only if the verification code and the input
    manifest are unchanged (PLAN_56 section 1); otherwise it refuses and a new run-id is needed.
    nb55_values: None (structural checks only) or a dict with keys nb55_path, shared_root, code_dir, scratch
    [, design_overrides, datasets] for the value-level replay of notebook 55 (one dataset per resumable step).
    executed: optional (executed_dir, committed_dir, [notebook file names]) to compare executed and committed code cells."""
    import pickle
    t0 = datetime.datetime.now(datetime.timezone.utc)
    chash = code_hash()
    run_id = run_id or f"{t0:%Y%m%dT%H%M%SZ}_{chash[:8]}"
    run_dir = Path(out) / run_id
    for nb in ('54', '55'):                       # 56 never writes into the folders of 54 or 55
        protected = (Path(res) / FILES[nb]['dir']).resolve()
        if run_dir.resolve() == protected or protected in run_dir.resolve().parents:
            raise SystemExit(f'BLOCK: the output folder {run_dir} lies inside results/{nb}')
    au = Audit(res, run_dir, synthetic55=synthetic55, verbose=verbose)
    au.fslnet_doc = fslnet_doc
    manifest(au)
    mhash = hashlib.sha256('\n'.join(f"{m['file']} {m['sha256']}" for m in au.manifest).encode()).hexdigest()
    state_f = run_dir / 'state.pkl'
    done = []
    flags = {}
    st = resume_state(run_dir, chash, mhash)
    if st is not None:
        flags['complete55'] = st.get('complete55')
        for k in ('checks', 'ledger', 'scorediff', 'sens', 'controls', 'deviations', 'notes', 'realdrift', 'aff_pending', 'ci_shape'):
            setattr(au, k, st.get(k, []))
        done = st['done']
        au.log(f'resuming {run_id}: {len(done)} steps already complete')

    def save(step, c55=None):
        done.append(step)
        if c55 is not None:
            flags['complete55'] = c55
        pickle.dump({'code_hash': chash, 'manifest_hash': mhash, 'done': done, 'complete55': flags.get('complete55'),
                     **{k: getattr(au, k, None) for k in ('checks', 'ledger', 'scorediff', 'sens', 'controls',
                                                          'deviations', 'notes', 'realdrift', 'aff_pending', 'ci_shape')}},
                    open(state_f, 'wb'))
        pd.DataFrame(au.checks).to_csv(run_dir / '56_checks_partial.csv', index=False)

    if 'core' not in done:
        au.log('56A integrity')
        complete55 = completion_checks(au)
        au.pending55 = not complete55
        if not complete55:
            au.notes.append('55: final exports incomplete or not synchronised (PENDING): every 55 section skipped; '
                            'no 55 result is certified or interpreted')
        plan_counts(au); integrity_tables(au); leakage_31B_54(au)
        if complete55:
            markers_55(au)
        group_monotonicity(au); timings_52_53(au); versions_54(au)
        for root, label in (copies or []):
            compare_with_copies(au, root, label)
        if executed:
            notebook_sources(au, *executed)
        au.log('56C ledger 34'); ledger_34(au); historical_tables(au)
        au.log('56C ledger 51-53'); ledger_51(au); ledger_52(au); ledger_53(au)
        au.log('56C interval shapes (page 14)'); ci_shape_report(au)
        au.log('56B/C notebook 54')
        raw54 = pd.read_csv(au.nbdir('54') / '54_raw.csv')
        ledger_54(au, raw54, 'path 1'); reversals_54(au, raw54, 'path 1')
        if (au.nbdir('54') / 'scores').exists():
            H2, S2 = rebuild_54_from_scores(au)
            if len(H2):
                compare_54_paths(au, raw54, H2, S2); ledger_54(au, H2, 'path 2'); reversals_54(au, H2, 'path 2')
        else:
            au.check('B', '54 score folder present', False, 'scores/', 'missing', 'unavailable evidence')
        if complete55:
            au.log('56B/C/E notebook 55')
            h1 = Hits55.from_csv(au.nbdir('55'))
            ledger_55(au, h1, 'path 1'); negative_control_55(au, h1, 'path 1'); tables_55(au, h1, 'path 1')
            h2 = path2_55(au)
            ledger_55(au, h2, 'path 2'); negative_control_55(au, h2, 'path 2'); tables_55(au, h2, 'path 2')
            structure_55(au)
        au.log('56D real drift'); real_drift(au)
        au.log('56F/G/H'); sensitivity(au); random_baselines(au); fslnet_section(au); claims(au, register)
        au.notes.append('exact-test re-checks of the interval search: ' + ', '.join(f'{k} {v}' for k, v in A.CI_CHECK.items()))
        save('core', complete55)
    complete55 = bool(flags.get('complete55'))
    if nb55_values and complete55:
        load = pool_loader_from_notebook(nb55_values['nb55_path'], nb55_values['shared_root'], nb55_values['code_dir'],
                                         nb55_values['scratch'], nb55_values.get('design_overrides', ''))
        for ds in (nb55_values.get('datasets') or DATASETS16):
            if f'replay {ds}' in done:
                continue
            au.log(f'56E value replay {ds}'); replay_values_55(au, load, [ds]); save(f'replay {ds}')
    elif 'no replay' not in done:
        au.notes.append('55: value-level replay not run (' + ('structural checks only)' if complete55 else
                                                            '55 exports pending)')); save('no replay')
    for c in au.checks:                       # undecidable affected-set rows, once all were resolved at full precision
        if c['item'].startswith('55: aff0') and 'membership decidable' in c['item'] and c['status'] != 'pass':
            rows = [r for r in au.aff_pending if r['measure'] == c['item'][4:14]]
            if rows and all(r.get('resolved') for r in rows):
                c.update(status='pass', category='', observed=f'{len(rows)} rows resolved at original precision by the replay')
    recheck_inputs(au)
    meta = {'run_id': run_id, 'utc': t0.isoformat(timespec='seconds'),
            'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
            'code_commit': code_commit, 'code_sha256': chash, 'inputs_manifest_sha256': mhash, 'results_root': str(res),
            'synthetic55': synthetic55, 'value_replay_55': bool(nb55_values), 'steps': done,
            'python': sys.version.split()[0], 'numpy': np.__version__, 'pandas': pd.__version__,
            'recorded_commits': RECORDED_COMMITS,
            'inputs_sha256': {m['file']: m['sha256'] for m in au.manifest}}
    au.log('56I package'); package(au, meta)
    C = pd.DataFrame(au.checks)
    au.log(f'done: {(C.status == "pass").sum()} of {len(C)} checks passed; ledger rows {len(au.ledger)}; outputs in {run_dir}')
    return au



# =========================================================================== #
# additions from Sandesh's PLAN_56 (29 Dec 2026): counts, markers, groups, timings, historical tables, 55 tables
# =========================================================================== #
def plan_counts(au):
    """The expected counts of 56_expected_counts.csv (parsed records), plus the design facts of PLAN_56 section B."""
    rows = []

    def n_csv(p):
        return len(pd.read_csv(p)) if p.exists() else None

    def n_glob(d, pat):
        return len(list(d.glob(pat))) if d.exists() else None
    r, d54, d55 = au.res, au.nbdir('54'), au.nbdir('55')
    items = [('29-34', '34_ledger.csv', 292, n_csv(r / FILES['34']['ledger'])),
             ('51', '51_tests.csv', 72, n_csv(r / FILES['51']['tests'])),
             ('51', '51_leave_one_dataset_out.csv', 45, n_csv(r / FILES['51']['lodo'])),
             ('52', '52_tests.csv', 68, n_csv(r / FILES['52']['tests'])),
             ('52', '52_leave_one_dataset_out.csv', 64, n_csv(r / FILES['52']['lodo'])),
             ('53', '53_tests.csv', 84, n_csv(r / FILES['53']['tests'])),
             ('53', '53_leave_one_dataset_out.csv', 80, n_csv(r / FILES['53']['lodo'])),
             ('54', '54_tests.csv', 24, n_csv(d54 / '54_tests.csv')), ('54', '54_lofo.csv', 72, n_csv(d54 / '54_lofo.csv')),
             ('51', '51_raw.csv', 9120, n_csv(r / FILES['51']['raw'])), ('52', '52_raw.csv', 3584, n_csv(r / FILES['52']['raw'])),
             ('52', '52_agreement.csv', 5120, n_csv(r / '52' / '52_agreement.csv')),
             ('53', '53_raw.csv', 3072, n_csv(r / FILES['53']['raw'])), ('54', '54_raw.csv', 5400, n_csv(d54 / '54_raw.csv')),
             ('54', '54_stability.csv', 738, n_csv(d54 / '54_stability.csv')),
             ('54', '54_winner_reversals.csv', 72, n_csv(d54 / '54_winner_reversals.csv')),
             ('54', '54_tier1_checks.csv', 288, n_csv(d54 / '54_tier1_checks.csv')),
             ('55', '55_cells.csv', 384, n_csv(d55 / '55_cells.csv')), ('55', '55_raw.csv', 5376, n_csv(d55 / '55_raw.csv')),
             ('55', '55_vs_reference.csv', 18432, n_csv(d55 / '55_vs_reference.csv')),
             ('55', '55_agreement.csv', 5760, n_csv(d55 / '55_agreement.csv')),
             ('55', '55_stability.csv', 2304, n_csv(d55 / '55_stability.csv')),
             ('55', '55_manipulation_log.csv', 1664, n_csv(d55 / '55_manipulation_log.csv')),
             ('55', '55_tests.csv', 22, n_csv(d55 / '55_tests.csv')),
             ('55', '55_cell_level_tests.csv', 4, n_csv(d55 / '55_cell_level_tests.csv')),
             ('55', '55_negative_control.csv', 14, n_csv(d55 / '55_negative_control.csv')),
             ('55', '55_leave_one_dataset_out.csv', 64, n_csv(d55 / '55_leave_one_dataset_out.csv')),
             ('54', 'scores/*.npz', 36, n_glob(d54 / 'scores', '*.npz')), ('54', 'row_ids/*.npz', 18, n_glob(d54 / 'row_ids', '*.npz')),
             ('55', 'scores/*.npz', 384, n_glob(d55 / 'scores', '*.npz')), ('55', 'pools/*.npz', 16, n_glob(d55 / 'pools', '*.npz')),
             ('55', 'done/*.json', 384, n_glob(d55 / 'done', '*.json'))]
    rep = json.load(open(d54 / '54_reproduction_report.json')) if (d54 / '54_reproduction_report.json').exists() else {}
    cov = rep.get('tier2', {}).get('coverage', {})
    items += [('54', 'gate records', 900, cov.get('records_54')),
              ('54', 'gate values', 1800, (cov.get('strict_values_compared') or 0) + (cov.get('group_values_compared') or 0)),
              ('54', 'Tier 1 convergence overlap records', 231, rep.get('tier1', {}).get('convergence_records')),
              ('54', 'Tier 1 KS-vs-R_W records', 90, rep.get('tier1', {}).get('ks_records'))]
    for src, what, exp, got in items:
        status = 'PASS' if got == exp else ('UNAVAILABLE' if got is None else 'CHECK')
        au.check('A', f'expected count: {src} {what}', got == exp, exp, got,
                 'unavailable evidence' if got is None else 'missing or unexpected rows')
        rows.append({'Source': src, 'File or record group': what, 'Expected': exp, 'Observed in audit run': got,
                     'Status': status})
    cv = r / '31B_rerun' / '31B_rw_convergence.csv'
    if cv.exists():
        CV = pd.read_csv(cv)
        ns = CV.groupby(['dataset', 'family', 'p']).ngroups
        au.check('A', '54 Tier 1 reconciliation: 31B saved 231 convergence overlaps in 18 settings, all covered by the 18 '
                 'setting-level convergence checks; 90 KS-vs-R_W checks; 288 checks in all',
                 len(CV) == 231 and ns == 18 and rep.get('tier1', {}).get('convergence_records') == 231
                 and rep.get('tier1', {}).get('ks_records') == 90 and rep.get('tier1', {}).get('checks') == 288,
                 (231, 18, 90, 288), (len(CV), ns, rep.get('tier1', {}).get('ks_records'), rep.get('tier1', {}).get('checks')),
                 'missing or unexpected rows')
    for nb in ('51', '52', '53'):
        f = r / nb / f'{nb}_run_meta.json'
        if f.exists():
            au.check('A', f'{nb}: run metadata names the pre-registration commit 2bec45d',
                     '2bec45d2a3624044fc5ae52c18d6fe5360e3a13c' in f.read_text(), '2bec45d', 'absent', 'changed input files')
        else:
            au.check('A', f'{nb}: run metadata file present', False, f.name, 'missing', 'unavailable evidence')
    R = au.csv('51', 'raw')
    if R is not None:
        au.check('A', '51: 15 datasets, 19 events, 38 settings, 114 seeded cells, 80 rows per cell',
                 (R.dataset.nunique(), R.groupby(['dataset', 'event']).ngroups, R.groupby(['dataset', 'event', 'p']).ngroups,
                  R.groupby(['dataset', 'event', 'p', 'seed']).ngroups, set(R.groupby(['dataset', 'event', 'p', 'seed']).size()))
                 == (15, 19, 38, 114, {80}), (15, 19, 38, 114, {80}),
                 (R.dataset.nunique(), R.groupby(['dataset', 'event']).ngroups, R.groupby(['dataset', 'event', 'p']).ngroups,
                  R.groupby(['dataset', 'event', 'p', 'seed']).ngroups), 'missing combinations')
        kd = R.groupby(['dataset', 'event']).K.nunique()
        au.check('A', '51: one K per event (precision uses the event-specific K)', (kd == 1).all(), 1, int(kd.max()),
                 'invalid precision values')
    au.counts = pd.DataFrame(rows)
    return rows


def markers_55(au):
    """Every completion marker has its rows in every cell-keyed table, and every row has its marker."""
    d = au.nbdir('55')
    done = {(p.stem.rsplit('_c', 1)[0], int(p.stem.rsplit('_c', 1)[1][:2]), int(p.stem[-1])) for p in (d / 'done').glob('*.json')}
    per = {'55_raw.csv': 14, '55_vs_reference.csv': 48, '55_stability.csv': 6, '55_agreement.csv': 15, '55_cells.csv': 1}
    for f, k in per.items():
        T = pd.read_csv(d / f)
        c = T.groupby(CK).size()
        keys = {(a, int(b), int(e)) for a, b, e in c.index}
        au.check('A', f'55: {f}: every marker has exactly {k} rows and every row has a marker',
                 keys == done and (c == k).all(), len(done), f'{len(keys)} cells, sizes {sorted(set(c))[:4]}',
                 'incomplete checkpoints', f'without marker {sorted(keys - done)[:3]}; marker without rows {sorted(done - keys)[:3]}')
    scores = {(p.stem.rsplit('_c', 1)[0], int(p.stem.rsplit('_c', 1)[1][:2]), int(p.stem[-1])) for p in (d / 'scores').glob('*.npz')}
    au.check('A', '55: every marker has a score file and vice versa', scores == done, len(done), len(scores),
             'incomplete checkpoints')


def group_monotonicity(au):
    """NL groups are unions of Spearman groups with NMI clusters, so for a fixed ranking NL-group hits can never fall
    below Spearman-group hits (PLAN_56 G): checked on every row of 33, 52 and 53."""
    for nb in ['33', '52', '53']:
        R = au.csv(nb, 'raw')
        if R is None or 'nl_group_precision' not in R:
            continue
        a = np.rint(R.nl_group_precision.to_numpy(float) * DEN)
        b = np.rint(R.group_precision.to_numpy(float) * DEN)
        c = np.rint(R.precision.to_numpy(float) * DEN)
        au.check('A', f'{nb}: strict <= Spearman-group <= NL-group precision in every row', bool(((c <= b) & (b <= a)).all()),
                 len(R), int(((c <= b) & (b <= a)).sum()), 'invalid precision values')


def timings_52_53(au):
    """Model time counted once per model and cell (the per-model timing is repeated on every method row)."""
    for nb, cell in (('52', ['dataset', 'arm', 'q', 'mag', 'seed']), ('53', ['dataset', 'arm', 'q', 'mag'])):
        R = au.csv(nb, 'raw')
        if R is None or 'seconds' not in R:
            continue
        u = R.dropna(subset=['seconds']).drop_duplicates(cell + ['model', 'seconds'])
        per = u.groupby(cell + ['model']).seconds.nunique()
        tot = float(u.seconds.sum()) / 3600
        naive = float(R.seconds.sum()) / 3600
        au.check('A', f'{nb}: one recorded time per model and cell', bool((per == 1).all()), 1, int(per.max()),
                 'duplicates')
        au.controls.append({'notebook': nb, 'control': 'compute time counted once per model and cell', 'ranking': '',
                            'result': f'{tot:.2f} h (summing every row would give {naive:.2f} h)'})


def historical_tables(au):
    """The notebooks' own original test tables (29-33) against the recomputed means: 34 used exact p values where the
    notebooks used scipy's automatic choice, so only means and counts are compared here; p values are in the ledger."""
    L = pd.DataFrame(au.ledger)
    spec = [('29', 'cell (pre-registered)', None), ('30', 'family x prevalence x seed (pre-registered)', None),
            ('31', 'family (pre-registered)', 'family (primary)'), ('31B', 'family (pre-registered)', 'family (primary)'),
            ('32A', 'cell (pre-registered)', 'cell (primary)'), ('32B', 'post batch (pre-registered)', None)]
    n = ok = 0
    for nb, ulab, uval in spec:
        T = au.csv(nb, 'tests')
        if T is None:
            au.check('C', f'{nb}: original test table present', False, 'file', 'missing', 'unavailable evidence')
            continue
        for _, r in T.iterrows():
            if uval is not None and 'unit' in T and r['unit'] != uval:
                continue
            tid = str(r['test']).split()[0]
            m = r['metric'] if 'metric' in T else 'precision'
            g = L[(L.source == f'34 ledger ({nb})') & (L.test == tid) & (L.metric == m) & (L.unit == ulab)]
            if len(g) != 1:
                continue
            n += 1
            ok += abs(float(g.iloc[0].new_mean) - float(r['delta'])) <= 1e-9
    au.check('C', f'29-32: means of the original notebook test tables equal the recomputed means ({n} rows)',
             n > 0 and ok == n, n, ok, 'numerical difference')
    T = au.csv('33', 'tests')
    if T is not None:
        n = ok = 0
        for _, r in T.iterrows():
            ulab = 'dataset (pre-registered)' if r['analysis'].startswith('dataset') else 'cell (assumes independent cells)'
            g = L[(L.source == '34 ledger (33)') & (L.test == r['test'].split()[0]) & (L.metric == r['metric']) & (L.unit == ulab)]
            if len(g) == 1:
                n += 1
                ok += abs(float(g.iloc[0].new_mean) - float(r['delta'])) <= 1e-9
        au.check('C', f'33: means of the original test table equal the recomputed means ({n} rows)', n > 0 and ok == n, n, ok,
                 'numerical difference')


def versions_54(au):
    """Recorded environment and resume history of 54 and 55 (PLAN_56 B): every later session used the versions of the
    first; no search for alternative versions."""
    for nb in ('54', '55'):
        d = au.nbdir(nb)
        base = d / f'{nb}_versions.json'
        if not base.exists():
            au.check('A', f'{nb}: versions file present', False, 'file', 'missing', 'unavailable evidence')
            continue
        v0 = json.load(open(base))
        pk = ('python', 'numpy', 'scipy', 'pandas', 'scikit-learn', 'xgboost', 'shap', 'joblib', 'threadpoolctl', 'torch',
              'fslnet', 'imported')     # package versions only; platform and core count may change between sessions
        flat = lambda v: {k: (x if not isinstance(x, dict) else json.dumps(x, sort_keys=True)) for k, x in v.items() if k in pk}
        sess = sorted(d.glob(f'{nb}_versions_session_*.json'))
        diff = [p.name for p in sess if {k: v for k, v in flat(json.load(open(p))).items() if k in flat(v0)} !=
                {k: v for k, v in flat(v0).items() if k in flat(json.load(open(p)))}]
        au.check('A', f'{nb}: every resumed session ran the recorded versions ({len(sess)} later sessions)', not diff,
                 'same', diff[:3], 'changed input files')
        au.notes.append(f'{nb} versions: ' + ', '.join(f'{k} {v}' for k, v in flat(v0).items())[:400])


def recheck_inputs(au):
    """Read-only snapshot: every input file has the same SHA-256 at the end of the run as at the start."""
    changed = [m['file'] for m in au.manifest if not (au.res / m['file']).exists() or sha256(au.res / m['file']) != m['sha256']]
    au.check('I', f'inputs unchanged during the audit ({len(au.manifest)} files)', not changed, 0, len(changed),
             'changed input files', '; '.join(changed[:5]))


def notebook_sources(au, executed_dir, committed_dir, names):
    """The executed notebooks (Drive) against the committed ones: code cells compared; outputs and metadata ignored."""
    for nm in names:
        a, b = Path(executed_dir) / nm, Path(committed_dir) / nm
        if not (a.exists() and b.exists()):
            au.check('A', f'notebook source {nm}: both copies present', False, 'both', [a.exists(), b.exists()],
                     'unavailable evidence')
            continue
        ca = [''.join(c['source']) for c in json.load(open(a))['cells'] if c['cell_type'] == 'code']
        cb = [''.join(c['source']) for c in json.load(open(b))['cells'] if c['cell_type'] == 'code']
        diff = [i for i, (x, y) in enumerate(zip(ca, cb)) if x.rstrip() != y.rstrip()]
        au.check('A', f'notebook source {nm}: executed code cells equal the committed notebook', len(ca) == len(cb) and not diff,
                 len(cb), f'{len(ca)} cells, differing cells {diff[:5]}', 'changed input files')


PAIRS55 = {'domain-SHAP vs KS': ['domain_shap_rf', 'domain_shap_xgb'], 'permutation importance vs KS': ['perm_domain_rf', 'perm_domain_xgb'],
           'conditional KS vs KS': ['cond_ks'], 'FSL-Net vs KS': ['fslnet']}


def _fmean(xs):
    xs = [x for x in xs if x is not None]
    return (sum(xs, F(0)) / len(xs)) if xs else None


def _cmp_table(au, label, saved, mine, key, cols, tol=1e-12):
    m = saved.merge(mine, on=key, how='outer', suffixes=('_saved', '_mine'), indicator=True)
    au.check('E', f'{label}: every saved row rebuilt and no extra rows', (m._merge == 'both').all(), len(saved),
             m._merge.value_counts().to_dict(), 'missing or unexpected rows')
    b = m[m._merge == 'both']
    bad = []
    for c in cols:
        x, y = b[f'{c}_saved'], b[f'{c}_mine']
        if pd.api.types.is_numeric_dtype(x):
            yy = y.map(lambda v: np.nan if v is None else float(v))
            diff = ~(((x - yy).abs() <= tol) | (x.isna() & yy.isna()))
        else:
            diff = x.astype(str) != y.astype(str)
        if diff.any():
            bad.append((c, int(diff.sum()), b[diff][key + [f'{c}_saved', f'{c}_mine']].head(2).to_dict('records')))
    au.check('E', f'{label}: {len(cols)} columns x {len(b)} rows equal the notebook', not bad, 0,
             sum(n for _, n, _ in bad), 'numerical difference', bad[:3])


def tables_55(au, h, path):
    """Rebuilds 55's descriptive tables (section 3 of PREREG_55) from the integer measures of one path:
    opportunity counts, wrong-winner rates, reliability tables (three versions) and per-condition means."""
    d = au.nbdir('55')
    flagged = au.cache.get(f'55_flagged {path}', set())
    STB = pd.read_csv(d / '55_stability.csv') if path == 'path 1' else au.cache.get('55_stability path 2')
    cdrift = {c: drift_of(a) for c, (a, q) in h.cells.items()}
    stab = {}
    for r in STB.itertuples():
        stab.setdefault((cdrift[(r.dataset, int(r.ci), int(r.rep))], r.reference, r.dataset), []).append(F(int(r.overlap_hits), 10))

    def flag(r, parts=None):
        return f'{r} [FLAGGED: negative control not passed]' if set(parts or [r]) & flagged else r

    def tot(V, k):
        return sum(v[k] for v in V.values())
    # opportunity counts
    OPP = []
    for drift in ('covariate', 'dependency'):
        for lab, pairs in (('R_W', WREF55), ('R_SHAP own model', OWN55), ('R_PI other model', PICROSS55)):
            V = h.verdicts(drift, pairs)
            OPP.append({'drift': drift, 'reference': lab, 'verdicts': tot(V, 'n_all'), 'truth_winner': tot(V, 'truth'),
                        'KS_truth_wins': tot(V, 'ks_truth_win'), 'domainSHAP_truth_wins': tot(V, 'loc_truth_win'),
                        'wrong_fav_domainSHAP': tot(V, 'wrong_fav_loc'), 'wrong_fav_KS': tot(V, 'wrong_fav_ks'),
                        'reference_ties': tot(V, 'ref_tie')})
    OPP = pd.DataFrame(OPP)
    _cmp_table(au, f'55 ({path}) opportunity counts', pd.read_csv(d / '55_opportunity_counts.csv'), OPP, ['drift', 'reference'],
               [c for c in OPP.columns if c not in ('drift', 'reference')], tol=0)
    # wrong-winner rates
    WW = []
    for drift in ('covariate', 'dependency', 'concept'):
        for pl, locs in PAIRS55.items():
            for r in REFS55:
                V = h.verdicts(drift, [(l, r) for l in locs])
                tr = {ds: v for ds, v in V.items() if v['truth'] > 0}
                WW.append({'drift': drift, 'pair': pl, 'reference': flag(r), 'verdicts': tot(V, 'n_all'),
                           'truth_ties': tot(V, 'n_all') - tot(V, 'truth'), 'truth_winner': tot(V, 'truth'),
                           'wrong_rate': _fmean([F(v['wrong'], v['truth']) for v in tr.values()]),
                           'wrong_fav_localizer': _fmean([F(v['wrong_fav_loc'], v['truth']) for v in tr.values()]),
                           'wrong_fav_ks': _fmean([F(v['wrong_fav_ks'], v['truth']) for v in tr.values()]),
                           'correct_rate': _fmean([F(v['correct'], v['truth']) for v in tr.values()]),
                           'ref_tie_rate': _fmean([F(v['ref_tie'], v['truth']) for v in tr.values()]),
                           'coverage': _fmean([1 - F(v['ref_tie'], v['truth']) for v in tr.values()]),
                           'cond_accuracy': _fmean([F(v['correct'], v['correct'] + v['wrong']) for v in tr.values()
                                                    if v['correct'] + v['wrong'] > 0]),
                           'datasets_defined': len(tr)})
    WW = pd.DataFrame(WW)
    _cmp_table(au, f'55 ({path}) wrong-winner rates', pd.read_csv(d / '55_wrong_winner_rates.csv'), WW,
               ['drift', 'pair', 'reference'], [c for c in WW.columns if c not in ('drift', 'pair', 'reference')])
    # reliability tables
    BOTH = lambda r: [(f'domain_shap_{m}', r) for m in TREES]
    V1 = [(r, BOTH(r), [r], [r]) for r in REFS55]
    V2 = [('R_W', BOTH('R_W'), ['R_W'], ['R_W']), ('R_COND', BOTH('R_COND'), ['R_COND'], ['R_COND']),
          ('R_SHAP own model', OWN55, ['R_SHAP_rf', 'R_SHAP_xgb'], ['R_SHAP_rf', 'R_SHAP_xgb']),
          ('R_SHAP other model', [(f'domain_shap_{m}', f'R_SHAP_{OTHER[m]}') for m in TREES], ['R_SHAP_rf', 'R_SHAP_xgb'],
           ['R_SHAP_rf', 'R_SHAP_xgb']),
          ('R_PI own model', [(f'domain_shap_{m}', f'R_PI_{m}') for m in TREES], ['R_PI_rf', 'R_PI_xgb'], ['R_PI_rf', 'R_PI_xgb']),
          ('R_PI other model', PICROSS55, ['R_PI_rf', 'R_PI_xgb'], ['R_PI_rf', 'R_PI_xgb'])]
    REL = []
    for drift in ('covariate', 'dependency'):
        for ver, rd, grp in (('1: every pairing, strict', V1, False), ('2: own vs other model, strict', V2, False),
                             ('3: every pairing, NL-group precision', V1, True)):
            met = 'nl' if grp else 'prec'
            for lab, pairs, stab_refs, prec_refs in rd:
                V = h.verdicts(drift, pairs, grp)
                per_ds = {}
                for c in h.cells_of(drift):
                    per_ds.setdefault(c[0], []).append(sum((h.value(c, r, met) for r in prec_refs), F(0)) / len(prec_refs))
                rec = [sum(v, F(0)) / len(v) for _, v in sorted(per_ds.items())]
                u = A.unit_test(rec)
                tr = {ds: v for ds, v in V.items() if v['truth'] > 0}
                per = {'correct': [F(v['correct'], v['truth']) for v in tr.values()],
                       'wrong_fav_dshap': [F(v['wrong_fav_loc'], v['truth']) for v in tr.values()],
                       'wrong_fav_ks': [F(v['wrong_fav_ks'], v['truth']) for v in tr.values()],
                       'ref_ties': [F(v['ref_tie'], v['truth']) for v in tr.values()],
                       'coverage': [1 - F(v['ref_tie'], v['truth']) for v in tr.values()],
                       'cond_accuracy': [F(v['correct'], v['correct'] + v['wrong']) for v in tr.values() if v['correct'] + v['wrong']],
                       'truth_tie_rate': [F(v['n_all'] - v['truth'], v['n_all']) for v in V.values()]}
                st_ds = {}
                for r in stab_refs:
                    for ds in sorted({c[0] for c in h.cells_of(drift)}):
                        st_ds.setdefault(ds, []).append(_fmean(stab[(drift, r, ds)]))
                REL.append({'drift': drift, 'version': ver, 'reference': flag(lab, stab_refs),
                            'truth_recovery_mean': _fmean(rec), 'truth_recovery_hl': u['hl'],
                            'truth_recovery_ci': f"[{float(u['ci_lo']):.3f}, {float(u['ci_hi']):.3f}]", 'n_datasets': len(rec),
                            **{f'{k}_mean': _fmean(v) for k, v in per.items()},
                            **{f'{k}_n_datasets': len(v) for k, v in per.items()},
                            'verdicts': tot(V, 'n_all'), 'truth_winner_verdicts': tot(V, 'truth'),
                            'decided_verdicts': sum(v['correct'] + v['wrong'] for v in V.values()),
                            'split_half_stability_mean': _fmean([_fmean(v) for v in st_ds.values()])})
    REL = pd.DataFrame(REL)
    _cmp_table(au, f'55 ({path}) reliability tables', pd.read_csv(d / '55_reliability_tables.csv'), REL,
               ['drift', 'version', 'reference'], [c for c in REL.columns if c not in ('drift', 'version', 'reference')])
    # per-condition means of the cell differences (P1-P4)
    PERQ = []
    for k, (drift, a, b) in {'P1': ('covariate', 'R_W', 'R_SHAP'), 'P2': ('dependency', 'R_SHAP', 'R_W')}.items():
        _, dcell = h.recovery(drift, a, b)
        g = {}
        for c, v in dcell.items():
            g.setdefault(h.cells[c], []).append(v)
        PERQ += [{'key': k, 'arm': aq[0], 'q': aq[1], 'mean_difference': _fmean(v)} for aq, v in sorted(g.items())]
    for k, (drift, pa, pb) in {'P3': ('covariate', OWN55, WREF55), 'P4': ('dependency', WREF55, OWN55)}.items():
        va, vb = h.verdicts(drift, pa, by_cell=True), h.verdicts(drift, pb, by_cell=True)
        g = {}
        for c in sorted(va):
            if va[c]['truth'] > 0:
                g.setdefault(h.cells[c], []).append(F(va[c]['wrong'] - vb[c]['wrong'], va[c]['truth']))
        PERQ += [{'key': k, 'arm': aq[0], 'q': aq[1], 'mean_difference': _fmean(v)} for aq, v in sorted(g.items())]
    PERQ = pd.DataFrame(PERQ)
    _cmp_table(au, f'55 ({path}) per-condition means', pd.read_csv(d / '55_per_condition.csv'), PERQ, ['key', 'arm', 'q'],
               ['mean_difference'])
    au.cache[f'55_tables {path}'] = {'opportunity': OPP, 'wrong_winner': WW, 'reliability': REL, 'per_condition': PERQ}


FINAL_EXPORTS55 = ['55_tests.csv', '55_leave_one_dataset_out.csv', '55_opportunity_counts.csv', '55_per_condition.csv',
                   '55_cell_level_tests.csv', '55_dataset_values.csv', '55_negative_control.csv',
                   '55_reliability_tables.csv', '55_levels.csv', '55_agreement_summary.csv', '55_wrong_winner_rates.csv']


def completion_55(d, synthetic=False, mtime_slack=120.0):
    """Safeguard 1 of Sandesh's review (29 Dec 2026): 55 has finished EXPORTING, not only computing. The 384th
    completion marker is written before 55's tests, tables and run metadata, so it proves nothing about them.
    Returns a list of (item, ok, expected, observed). Any failure means PENDING: 56 certifies and interprets no 55
    result, and never reads an interrupted export as a failed prediction."""
    d = Path(d)
    out = []
    grid = {(ds, ci, rep) for ds in DATASETS16 for ci in range(len(CONDS55)) for rep in (0, 1)}

    def keys(sub, ext):
        ks = set()
        for p in (d / sub).glob(f'*{ext}') if (d / sub).exists() else []:
            ds, rest = p.stem.rsplit('_c', 1) if '_c' in p.stem else (p.stem, '')
            try:
                ks.add((ds, int(rest[:2]), int(rest.split('_r')[1])))
            except (ValueError, IndexError):
                ks.add(('unexpected', p.name, -1))
        return ks
    mk, sc = keys('done', '.json'), keys('scores', '.npz')
    out.append(('384 completion markers, one for each expected (dataset, condition, replicate) key', mk == grid,
                384, f'{len(mk & grid)} expected, {len(mk - grid)} unexpected, {len(grid - mk)} missing'))
    out.append(('a score archive for every expected key', sc == grid, 384,
                f'{len(sc & grid)} expected, {len(sc - grid)} unexpected, {len(grid - sc)} missing'))
    miss = [f for f in FINAL_EXPORTS55 + ['55_run_meta.json'] if not (d / f).exists() or (d / f).stat().st_size == 0]
    out.append(('every final export and the run metadata (the last file written) present and non-empty', not miss,
                'all', miss or 'all present'))
    if miss:
        return out
    try:
        meta = json.load(open(d / '55_run_meta.json'))
    except Exception as e:                                       # a half-synchronised file
        out.append(('run metadata readable', False, 'valid JSON', str(e)[:100]))
        return out
    out.append(('run metadata: 384 cells, joint freeze f715371' + ('' if synthetic else ', implementation commit fa40695'),
                meta.get('cells') == 384 and meta.get('prereg_git_hash') == 'f7153717512b012fbc9c3b6e0510debbbef50b11'
                and (synthetic or meta.get('implementation_commit') == 'fa406952c7ae4a92e1ea9f30b8d7f2dac592ee4e'),
                (384, 'f715371'), (meta.get('cells'), str(meta.get('prereg_git_hash'))[:7], str(meta.get('implementation_commit'))[:7])))
    # the metadata belongs to this run: written after the last cell finished, from the same environment record
    fin = []
    for p in (d / 'done').glob('*.json'):
        try:
            fin.append(json.load(open(p))['finished_utc'])
        except Exception:
            fin.append('unreadable')
    last = max(f for f in fin if f != 'unreadable') if any(f != 'unreadable' for f in fin) else ''
    out.append(('run metadata generated after the last cell finished (content times)', 'unreadable' not in fin and
                str(meta.get('generated_utc', '')) >= last, f'>= {last}', meta.get('generated_utc')))
    vj = d / '55_versions.json'
    out.append(('run metadata environment equals 55_versions.json', vj.exists() and
                json.dumps(meta.get('environment_first_session'), sort_keys=True, default=str) ==
                json.dumps(json.load(open(vj)), sort_keys=True, default=str), 'equal', 'differ'))
    # the exports belong to the same analysis as the metadata: primary rows identical
    T = pd.read_csv(d / '55_tests.csv')
    Tp = T[T.variant.astype(str).str.startswith('primary')].set_index('key')
    mp = {r['key']: r for r in meta.get('primary', [])}
    same = set(mp) == set(Tp.index) == {'P1', 'P2', 'P3', 'P4'} and all(
        bool(mp[k]['holds']) == bool(Tp.loc[k, 'holds']) and
        all((pd.isna(mp[k][c]) and pd.isna(Tp.loc[k, c])) or abs(float(mp[k][c]) - float(Tp.loc[k, c])) <= 1e-12 * max(1.0, abs(float(mp[k][c])))
            for c in ('delta', 'p', 'p_holm'))
        for k in mp)                         # CSV keeps 15-16 significant digits, JSON 17
    out.append(('55_tests.csv primary rows equal those recorded in the run metadata (same analysis run)', same,
                'equal', 'differ'))
    V = pd.read_csv(d / '55_dataset_values.csv')
    out.append(('55_dataset_values.csv covers the 16 datasets and the 12 planned tests', len(V) == 16 and
                {'P1', 'P2', 'P3', 'P4', 'X1', 'X2', 'X3', 'X4', 'X5', 'X6', 'X7', 'X8'} <= set(V.columns),
                (16, 12), (len(V), len(V.columns) - 1)))
    # file times: every export written after the last marker and no later than the run metadata (Drive sync order)
    tm = max(p.stat().st_mtime for p in (d / 'done').glob('*.json'))
    tmeta = (d / '55_run_meta.json').stat().st_mtime
    late = [f for f in FINAL_EXPORTS55 if not (tm - mtime_slack <= (d / f).stat().st_mtime <= tmeta + mtime_slack)]
    out.append(('final exports written after the last marker and before the run metadata (file times, '
                f'{int(mtime_slack)} s slack)', not late, 'all in order', late or 'all in order'))
    return out


def completion_checks(au):
    res = completion_55(au.nbdir('55'), synthetic=au.synthetic55)
    for item, ok, exp, obs in res:
        au.check('A', f'55 completion: {item}', ok, exp, obs, 'pending export')
    return all(ok for _, ok, _, _ in res)


def snapshot_hashes(d):
    """SHA-256 of every file under results/55 (used twice, a minute apart, before the audit starts)."""
    return {str(p.relative_to(d)): sha256(p) for p in sorted(Path(d).rglob('*')) if p.is_file()}


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('res'); ap.add_argument('out'); ap.add_argument('--register'); ap.add_argument('--synthetic55', action='store_true')
    ap.add_argument('--code-commit', default='')
    a = ap.parse_args()
    main(a.res, a.out, a.register, a.synthetic55, code_commit=a.code_commit)
