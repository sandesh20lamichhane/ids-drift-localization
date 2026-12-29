"""Screening and size check of the natural-drift candidates for notebook 51 (Paper 1).

Run before PREREG_51_natural_drift.md was committed. No localizer is run here:
the screen measures only how strong and how stable each event's drift is, and
the size check computes the role sizes of notebook 51's split.

usage: python 50_screen_natural_drift.py --data DIR --out update_code/results/50
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp, wasserstein_distance
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dmkd_lib_ext as E  # noqa: E402
import natural_drift_data as N  # noqa: E402

# notebook 51 design (PREREG_51 section 3)
SPLIT_SEED, SCALER_FRAC, ORACLE_HOLD = 2051, 0.10, 0.3
N_REF_MAX, WINDOW, MIN_SIZE, HOLDOUT_MAX = 4000, 2000, 1000, 500
INCLUDED = ['acs_pubcov', 'covertype', 'diabetes130', 'online_news', 'census_kdd', 'fars', 'bank_marketing', 'kick',
            'road_safety', 'rialto', 'dota2', 'appliances', 'credit_default', 'beijing_air', 'gas_turbine']


def screen_event(Xn, e, K, y):
    from xgboost import XGBClassifier
    A = np.flatnonzero(e['pre']); B = np.flatnonzero(e['post'])
    rng = np.random.default_rng(0)
    allr = np.r_[A, B]; res = rng.choice(allr, size=len(allr) // 10, replace=False)
    mu, sd = Xn[res].mean(0), Xn[res].std(0); sd[sd == 0] = 1
    Z = (Xn - mu) / sd
    n = min(2000, len(A) // 6, len(B) // 3)
    a = rng.permutation(A); b = rng.permutation(B)
    tr = np.r_[a[:n], b[:n]]; te = np.r_[a[n:2 * n], b[n:2 * n]]
    lab = np.r_[np.zeros(n), np.ones(n)]
    m = XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1, tree_method='hist', n_jobs=4).fit(Z[tr], lab)
    auc = roc_auc_score(lab, m.predict_proba(Z[te])[:, 1])
    d = Xn.shape[1]
    rw1 = np.array([wasserstein_distance(Z[a[:n], j], Z[b[:n], j]) for j in range(d)])
    rw2 = np.array([wasserstein_distance(Z[a[n:2 * n], j], Z[b[n:2 * n], j]) for j in range(d)])
    ks = np.array([ks_2samp(Z[a[:n], j], Z[b[:n], j]).statistic for j in range(d)])
    return {'pre': len(A), 'post': len(B), 'n_check': n, 'domain_auc': round(auc, 3),
            'rw_split_half_topK': len(set(np.argsort(-rw1)[:K]) & set(np.argsort(-rw2)[:K])) / K,
            'max_ks': round(ks.max(), 3), 'n_ks_gt_0.1': int((ks > 0.1).sum()), 'pos_rate': round(float(y.mean()), 3)}


def _dedupe_first(X):
    X = np.ascontiguousarray(X) + 0.0
    key = X.view(np.dtype((np.void, X.shape[1] * X.dtype.itemsize))).ravel()
    return np.sort(np.unique(key, return_index=True)[1])


def _split_roles(idx, fracs, rng, block=1):
    idx = np.sort(idx)
    blocks = [idx[i:i + block] for i in range(0, len(idx), block)]
    order = rng.permutation(len(blocks))
    cuts = (np.cumsum(fracs)[:-1] * len(blocks)).astype(int)
    return [np.sort(np.concatenate([blocks[b] for b in part])) if len(part) else np.array([], int)
            for part in np.split(order, cuts)]


def _max_n(p, old, new):
    if p >= 1.0:
        return len(new)
    return int(min(np.floor(len(old) / (1 - p)), np.floor(len(new) / p)))


def size_event(Xn, e, block):
    """Role sizes of notebook 51's split (same seeds and steps as its run cell)."""
    rows0 = np.flatnonzero(e['pre'] | e['post']); side0 = e['post'][rows0].astype(int)
    keep = _dedupe_first(Xn[rows0]); Xe = Xn[rows0][keep]; side = side0[keep]
    rng0 = np.random.default_rng(SPLIT_SEED)
    res = rng0.choice(len(Xe), size=int(len(Xe) * SCALER_FRAC), replace=False)
    mu_, sd_ = Xe[res].mean(0), Xe[res].std(0); sd_[sd_ == 0] = 1.0
    Xz = ((Xe - mu_) / sd_).astype(np.float32) + 0.0
    usable = np.ones(len(Xz), bool); usable[res] = False
    order = np.r_[np.flatnonzero(~usable), np.flatnonzero(usable)]
    k2 = np.sort(order[_dedupe_first(Xz[order])]); side, usable = side[k2], usable[k2]
    srng = np.random.default_rng(SPLIT_SEED)
    old_all = np.flatnonzero(usable & (side == 0)); new_all = np.flatnonzero(usable & (side == 1))
    o = _split_roles(old_all, [1 / 6] * 6, srng, block)
    n_rw, n_or_tr, n_or_ho, n_ev = _split_roles(new_all, [1 / 3, (1 / 3) * (1 - ORACLE_HOLD), (1 / 3) * ORACLE_HOLD, 1 / 3], srng, block)
    o_or_pre, o_ho_pre = _split_roles(o[2], [1 - ORACLE_HOLD, ORACLE_HOLD], srng, block)
    o_or_post, o_ho_post = _split_roles(o[3], [1 - ORACLE_HOLD, ORACLE_HOLD], srng, block)
    out = []
    for p in [0.5, 1.0]:
        n_ref = int(min(N_REF_MAX, len(o[0]), _max_n(p, o[1], n_rw), len(o_or_pre), _max_n(p, o_or_post, n_or_tr)))
        n_ho = int(min(HOLDOUT_MAX, len(o_ho_pre), _max_n(p, o_ho_post, n_or_ho)))
        window = int(min(WINDOW, len(o[4]), _max_n(p, o[5], n_ev)))
        out.append({'p': p, 'duplicates_removed': len(rows0) - len(keep), 'n_ref': n_ref, 'n_oracle_holdout': n_ho,
                    'window': window, 'ok': min(n_ref, window) >= MIN_SIZE})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', default='data_natural')
    ap.add_argument('--out', default='results/50')
    a = ap.parse_args()
    N.DATA_DIR = Path(a.data)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    scr, siz = [], []
    for name, loader in N.LOADERS.items():
        X, y, events = loader()
        Xn = X.to_numpy(np.float32); d = Xn.shape[1]; K = E.k_for(d)
        for e in events:
            r = {'dataset': name, 'event': e['event'], 'shift': e['shift'], 'rows': len(X), 'd': d, 'K': K,
                 **screen_event(Xn, e, K, y)}
            r['included'] = bool(name in INCLUDED and r['domain_auc'] >= 0.60)
            scr.append(r); print(r, flush=True)
            if r['included']:
                for s in size_event(Xn, e, N.TIME_BLOCKS.get(name, 1)):
                    siz.append({'dataset': name, 'event': e['event'], **s}); print('  ', siz[-1], flush=True)
    pd.DataFrame(scr).to_csv(out / '50_screening.csv', index=False)
    pd.DataFrame(siz).to_csv(out / '50_size_check.csv', index=False)
    sz = pd.DataFrame(siz)
    print('included: datasets', sz.dataset.nunique(), 'events', sz.groupby(['dataset', 'event']).ngroups,
          '| all role sizes ok:', bool(sz.ok.all()))


if __name__ == '__main__':
    main()
