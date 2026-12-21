"""Shared code for the DMKD revision runs (notebooks 29 and 30).

Answers the Computer Networks reviews:
  * published localizers are evaluated (Mougan et al. explanation shift,
    a Pawlicki-style SHAP-profile shift, FSL-Net, conditional KS)   R4.3, R5.1
  * label-free localizers are computed ONCE per window pair, never per model,
    so KS cannot be counted several times                           R4.6, R5.4
  * group-level (redundancy-aware) scoring next to strict scoring   R4.8, R5.5
  * support-preserving quantile shifts and prevalence sweeps        R4.7, R5.6
  * Hodges-Lehmann intervals that invert the same Wilcoxon test     R4.6

Lives in  MyDrive/phd_thesis/update_code/ ; the notebooks add that folder and
the repo root (MyDrive/phd_thesis) to sys.path.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp, wilcoxon, norm as _norm, spearmanr
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.inspection import permutation_importance
from sklearn.preprocessing import StandardScaler

try:
    import shap
except Exception:  # pragma: no cover
    shap = None

# --------------------------------------------------------------------------- #
# models
# --------------------------------------------------------------------------- #
MLP_PARAMS = dict(hidden_layer_sizes=(256, 128, 64), activation='relu',
                  alpha=1e-4, max_iter=300, early_stopping=True,
                  n_iter_no_change=15)


def make_model(kind, seed, rf_params=None):
    if kind == 'rf':
        p = rf_params or dict(n_estimators=100, max_depth=12, n_jobs=-1)
        return RandomForestClassifier(**{**p, 'random_state': seed})
    if kind == 'mlp':
        return MLPClassifier(**{**MLP_PARAMS, 'random_state': seed})
    if kind == 'xgb':
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1,
                             subsample=0.9, colsample_bytree=0.9, n_jobs=-1,
                             tree_method='hist', random_state=seed,
                             eval_metric='logloss')
    raise ValueError(kind)


def _is_tree(model):
    return type(model).__name__ in {'RandomForestClassifier', 'XGBClassifier',
                                    'GradientBoostingClassifier',
                                    'ExtraTreesClassifier'}


def _class1(sv):
    if isinstance(sv, list):
        return np.asarray(sv[1] if len(sv) > 1 else sv[0])
    a = np.asarray(sv)
    if a.ndim == 3:
        return a[:, :, 1] if a.shape[2] > 1 else a[:, :, 0]
    return a


def shap_matrix(model, X_eval, X_bg, seed, bg_n=100):
    """Per-sample class-1 SHAP values, shape (n_eval, d).
    TreeSHAP for trees, PermutationExplainer otherwise (same path as the
    paper's validated agnostic route)."""
    if shap is None:
        raise ImportError('pip install shap')
    if _is_tree(model):
        return _class1(shap.TreeExplainer(model).shap_values(X_eval, check_additivity=False))
    rng = np.random.default_rng(seed)
    bg = X_bg[rng.choice(len(X_bg), size=min(bg_n, len(X_bg)), replace=False)]
    f = lambda Z: model.predict_proba(np.asarray(Z))[:, 1]
    ex = shap.PermutationExplainer(f, bg)
    return np.asarray(ex(X_eval, max_evals=2 * X_eval.shape[1] + 1, silent=True).values)


def normalize(v):
    v = np.abs(np.asarray(v, float))
    s = v.sum()
    return v / s if s > 0 else v


# --------------------------------------------------------------------------- #
# label-free localizers (computed once per window pair)
# --------------------------------------------------------------------------- #
def ks_scores(X_pre, X_post):
    return np.array([ks_2samp(X_pre[:, j], X_post[:, j]).statistic
                     for j in range(X_pre.shape[1])])


def cond_ks_scores(X_pre, X_post, seed, alpha=1.0):
    """KS on ridge residuals of x_j given x_{-j}, fitted on half of the pre
    window (light stand-in for Kulinski et al.'s conditional tests)."""
    rng = np.random.default_rng(seed)
    fit = rng.random(len(X_pre)) < 0.5
    A, B = X_pre[fit], X_pre[~fit]
    d = X_pre.shape[1]
    out = np.zeros(d)
    for j in range(d):
        rest = np.delete(np.arange(d), j)
        r = Ridge(alpha=alpha).fit(A[:, rest], A[:, j])
        out[j] = ks_2samp(B[:, j] - r.predict(B[:, rest]),
                          X_post[:, j] - r.predict(X_post[:, rest])).statistic
    return out


_FSLNET = {}


def fslnet_scores(X_pre, X_post, device=None):
    """FSL-Net (Barrabes et al., ICML 2025), pre-trained, no fine-tuning.
    pip install git+https://github.com/AI-sandbox/FSL-Net.git  (CC BY-NC 4.0)"""
    import torch
    from fslnet.fslnet import FSLNet
    device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
    if device not in _FSLNET:
        _FSLNET[device] = FSLNet.from_pretrained(device=device)
    m = _FSLNET[device]
    ref = torch.tensor(X_pre, dtype=torch.float32, device=device)
    que = torch.tensor(X_post, dtype=torch.float32, device=device)
    with torch.no_grad():
        p, _ = m(ref, que)
    return p.detach().cpu().numpy().ravel()


def label_free(X_pre, X_post, seed, use_fslnet=True):
    rng = np.random.default_rng(seed)
    out = {'ks': ks_scores(X_pre, X_post),
           'cond_ks': cond_ks_scores(X_pre, X_post, seed),
           'random': rng.random(X_pre.shape[1])}
    if use_fslnet:
        out['fslnet'] = fslnet_scores(X_pre, X_post)
    return out


# --------------------------------------------------------------------------- #
# model-based localizers (computed per model class)
# --------------------------------------------------------------------------- #
def model_based(X_pre, y_pre, X_post, y_post, kind, seed, shap_n=800,
                perm_n=1200, perm_repeats=3, rf_params=None):
    """Returns ({method: scores}, diagnostics).

    domain_shap   : mean|SHAP| of a pre-vs-post domain classifier
    perm_domain   : permutation importance of the same classifier
    aux_shap      : mean|SHAP| of a task model retrained on the post window
    dual          : |aux_shap - pre_shap| (the paper's own construct)
    shap_profile  : |mean|SHAP|(f_pre on post) - mean|SHAP|(f_pre on pre)|,
                    one frozen model, two windows (Pawlicki-style SHAP shift;
                    check against their paper before naming it theirs)
    expl_shift    : Mougan et al. explanation shift: logistic regression that
                    separates f_pre's SHAP vectors on pre vs post; feature j is
                    scored by |coef_j| on standardized explanation coordinates
    """
    rng = np.random.default_rng(seed)
    sc, diag = {}, {}
    # domain classifier
    domX = np.vstack([X_pre, X_post])
    domy = np.r_[np.zeros(len(X_pre), int), np.ones(len(X_post), int)]
    tr, ev = train_test_split(np.arange(len(domy)), train_size=0.7,
                              stratify=domy, random_state=seed)
    dom = make_model(kind, seed, rf_params).fit(domX[tr], domy[tr])
    di = rng.choice(ev, size=min(shap_n, len(ev)), replace=False)
    sc['domain_shap'] = normalize(np.abs(shap_matrix(dom, domX[di], domX[tr], seed)).mean(0))
    pe = rng.choice(ev, size=min(perm_n, len(ev)), replace=False)
    sc['perm_domain'] = normalize(np.clip(permutation_importance(
        dom, domX[pe], domy[pe], n_repeats=perm_repeats,
        random_state=seed).importances_mean, 0, None))
    diag['domain_acc'] = float(dom.score(domX[ev], domy[ev]))
    # task models
    f_pre = make_model(kind, seed, rf_params).fit(X_pre, y_pre)
    f_post = make_model(kind, seed, rf_params).fit(X_post, y_post)
    i_post = rng.choice(len(X_post), size=min(shap_n, len(X_post)), replace=False)
    i_pre = rng.choice(len(X_pre), size=min(shap_n, len(X_pre)), replace=False)
    S_post_fpost = shap_matrix(f_post, X_post[i_post], X_post, seed)
    S_post_fpre = shap_matrix(f_pre, X_post[i_post], X_pre, seed)
    S_pre_fpre = shap_matrix(f_pre, X_pre[i_pre], X_pre, seed)
    a_post = normalize(np.abs(S_post_fpost).mean(0))
    a_pre = normalize(np.abs(S_post_fpre).mean(0))
    sc['aux_shap'] = a_post
    sc['dual'] = np.abs(a_post - a_pre)
    sc['shap_profile'] = np.abs(np.abs(S_post_fpre).mean(0) - np.abs(S_pre_fpre).mean(0))
    # explanation shift (Mougan et al.)
    E = np.vstack([S_pre_fpre, S_post_fpre])
    t = np.r_[np.zeros(len(S_pre_fpre), int), np.ones(len(S_post_fpre), int)]
    Es = StandardScaler().fit_transform(E)
    etr, eev = train_test_split(np.arange(len(t)), train_size=0.7, stratify=t,
                                random_state=seed)
    lr = LogisticRegression(max_iter=2000).fit(Es[etr], t[etr])
    sc['expl_shift'] = np.abs(lr.coef_.ravel())
    diag['expl_shift_acc'] = float(lr.score(Es[eev], t[eev]))
    return sc, diag


# --------------------------------------------------------------------------- #
# drift constructions on z-scored real flow vectors
# --------------------------------------------------------------------------- #
def synth_labels(X, S, rng):
    w = np.zeros(X.shape[1]); w[S] = rng.normal(size=len(S))
    s = X @ w
    return (s > np.median(s)).astype(int), w


def quantile_shift(col_post, sorted_pool, tau):
    """Move each value up by tau in the pool's empirical CDF. The result is
    always an observed value, so non-negative / integer / flag features stay
    valid (answers R4.7 on impossible values)."""
    n = len(sorted_pool)
    u = np.searchsorted(sorted_pool, col_post, side='right') / n
    idx = np.minimum(((u + tau) * n).astype(int), n - 1)
    return sorted_pool[idx]


def build_arm(POOL, nondegen, arm, q, mag, seed, window, gt_size, sorted_cols=None):
    """arm in {covariate_add, covariate_quantile, dependency, concept}.
    mag = additive shift in z-units (covariate_add) or CDF step tau
    (covariate_quantile); ignored otherwise.
    Returns X_pre, y_pre, X_post, y_post, S."""
    rng = np.random.default_rng(seed)
    rows = rng.permutation(len(POOL))
    X_pre = POOL[rows[:window]].copy()
    X_post = POOL[rows[window:2 * window]].copy()
    S = rng.choice(nondegen, size=gt_size, replace=False)
    if arm == 'concept':
        S1 = rng.choice(np.setdiff1d(nondegen, S), size=gt_size, replace=False)
        y_pre, _ = synth_labels(X_pre, S1, rng)
        y_post, _ = synth_labels(X_post, S, rng)
        return X_pre, y_pre, X_post, y_post, S
    R = rng.choice(np.setdiff1d(nondegen, S), size=gt_size, replace=False)
    y_pre, w = synth_labels(X_pre, R, rng)
    hit = rng.random(window) < q
    if arm == 'covariate_add':
        X_post[np.ix_(hit, S)] += mag
    elif arm == 'covariate_quantile':
        for j in S:
            X_post[hit, j] = quantile_shift(X_post[hit, j], sorted_cols[j], mag)
    elif arm == 'dependency':
        donors = rng.choice(len(POOL), size=int(hit.sum()), replace=False)
        X_post[np.ix_(hit, S)] = POOL[np.ix_(donors, S)]
    else:
        raise ValueError(arm)
    y_post = (X_post @ w > np.median(X_pre @ w)).astype(int)
    return X_pre, y_pre, X_post, y_post, S


# --------------------------------------------------------------------------- #
# scoring: strict and group-level
# --------------------------------------------------------------------------- #
def topk(scores, k):
    return np.argsort(-np.asarray(scores), kind='stable')[:k]


def precision_at_k(scores, S, k):
    return len(set(topk(scores, k)) & set(np.asarray(S).tolist())) / k


def redundancy_groups(X, thr=0.90, method='spearman'):
    """Features with |rank correlation| >= thr (average linkage) share a group.
    method='mi' is not offered here; use group_labels_mi for a nonlinear
    variant."""
    rho = np.nan_to_num(spearmanr(X).correlation if X.shape[1] > 2
                        else np.corrcoef(X.T))
    D = 1 - np.abs(rho)
    np.fill_diagonal(D, 0)
    Z = linkage(squareform(D, checks=False), method='average')
    return fcluster(Z, t=1 - thr, criterion='distance')


def group_precision_at_k(scores, S, k, groups):
    """Share of top-k features that sit in a group containing a planted
    feature: a near-duplicate of a drifted feature counts as a hit."""
    hit_groups = set(groups[np.asarray(S)])
    return float(np.mean([groups[j] in hit_groups for j in topk(scores, k)]))


def group_recall_at_k(scores, S, k, groups):
    """Share of planted groups reached by the top-k."""
    planted = set(groups[np.asarray(S)])
    got = set(groups[topk(scores, k)])
    return len(planted & got) / len(planted)


# --------------------------------------------------------------------------- #
# statistics with KS counted once
# --------------------------------------------------------------------------- #
def _wilcoxon_crit(n, alpha):
    """Largest c with P(W+ <= c-1) <= alpha/2 under the exact null (no ties)."""
    counts = np.zeros(n * (n + 1) // 2 + 1); counts[0] = 1
    for i in range(1, n + 1):
        counts[i:] = counts[i:] + counts[:-i].copy()
    cdf = np.cumsum(counts) / 2 ** n
    c = 0
    while c < len(cdf) and cdf[c] <= alpha / 2:
        c += 1
    return c


def hodges_lehmann_ci(x, alpha=0.05):
    """Median of Walsh averages and the distribution-free CI that inverts the
    exact Wilcoxon signed-rank test, so CI and p never disagree. Returns
    (-inf, inf) when n is too small for any interval at this alpha."""
    x = np.asarray(x, float); n = len(x)
    w = np.sort((x[:, None] + x[None, :])[np.triu_indices(n)] / 2)
    N = len(w)
    c = _wilcoxon_crit(n, alpha) if n <= 60 else int(np.floor(
        n * (n + 1) / 4 - _norm.ppf(1 - alpha / 2) * np.sqrt(n * (n + 1) * (2 * n + 1) / 24))) + 1
    if c < 1:
        return float(np.median(w)), -np.inf, np.inf
    return float(np.median(w)), float(w[c - 1]), float(w[N - c])


def paired_test(res, focal, ref, unit, filt=None, metric='precision'):
    """res: long table with columns unit + ['model','method',metric].
    Label-free methods carry model == 'none'. Each method is first averaged
    over models within a unit, so a model-independent score enters once."""
    r = res if filt is None else res[filt]
    piv = r.groupby(unit + ['method'])[metric].mean().unstack('method')
    diff = (piv[focal] - piv[ref]).dropna().to_numpy()
    p = wilcoxon(diff).pvalue if np.any(diff != 0) else 1.0
    hl, lo, hi = hodges_lehmann_ci(diff)
    sd = diff.std(ddof=1)
    return {'focal': focal, 'ref': ref, 'n_units': len(diff), 'delta': diff.mean(),
            'hl': hl, 'ci_lo': lo, 'ci_hi': hi, 'p': p,
            'dz': diff.mean() / sd if sd > 0 else np.nan}


def holm(pvals):
    p = np.asarray(pvals, float); m = len(p)
    out = np.empty(m); run = 0.0
    for r, i in enumerate(np.argsort(p)):
        run = max(run, min(1.0, (m - r) * p[i])); out[i] = run
    return out
