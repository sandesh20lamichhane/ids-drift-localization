"""Extensions to dmkd_lib for notebooks 51-53 (Paper 1, second revision round).

  * Integrated Gradients (Sundararajan et al. 2017) for neural domain
    classifiers: the scikit-learn MLP is copied into an identical torch network
    so gradients are exact                                           (R1)
  * Conditional Shapley values with a Gaussian-copula conditional
    distribution (Aas et al. 2021), estimated by antithetic permutation
    sampling                                                         (R1)
  * Conditional permutation importance: feature j is redrawn from the same
    copula given all other features (conditional feature importance)
  * ResNet and FT-Transformer domain classifiers (Gorishniy et al. 2021),
    default configurations, with a scikit-learn style interface     (R5.6)
  * The exact signed-rank test and interval used by analysis 34, copied here
    so the notebooks need no other file

Lives in MyDrive/PhD_IDS_research/paper1_drift_localization/code/ next to dmkd_lib.py.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, rankdata
from sklearn.base import BaseEstimator, ClassifierMixin

try:
    import torch
    import torch.nn as nn
except Exception:  # pragma: no cover
    torch = None
    nn = None


# --------------------------------------------------------------------------- #
# exact statistics (identical to 34_final_statistics.py)
# --------------------------------------------------------------------------- #
def _clean(x):
    return np.round(np.asarray(x, float), 10)


def _null_dist(r2):
    tot = int(r2.sum())
    probs = np.zeros(tot + 1)
    probs[0] = 1.0
    for v in r2:
        probs[v:] = probs[v:] + probs[:-v].copy()
        probs *= 0.5
    return probs, tot


def exact_signed_rank(x):
    """Exact two-sided Wilcoxon signed-rank p (zeros dropped, mid-ranks for
    ties, all sign patterns enumerated). Returns (p, n_nonzero)."""
    x = _clean(x)
    x = x[x != 0]
    n = len(x)
    if n == 0:
        return 1.0, 0
    r2 = np.round(2 * rankdata(np.abs(x))).astype(np.int64)
    probs, tot = _null_dist(r2)
    t_obs = r2[x > 0].sum()
    mu = tot / 2
    k = np.arange(tot + 1)
    return float(min(1.0, probs[np.abs(k - mu) >= abs(t_obs - mu) - 1e-9].sum())), n


def exact_ci(x, alpha=0.05):
    """Shifts not rejected by the exact test (full scan over Walsh averages and
    the gaps between them). Returns (lo, hi, contiguous)."""
    x = _clean(x)
    n = len(x)
    w = np.unique(np.round((x[:, None] + x[None, :])[np.triu_indices(n)] / 2, 10))
    mids = np.concatenate([[w[0] - 1.0], (w[:-1] + w[1:]) / 2, [w[-1] + 1.0]])
    cand = np.empty(2 * len(w) + 1)
    cand[0::2], cand[1::2] = mids, w
    acc = np.array([exact_signed_rank(x - c)[0] >= alpha for c in cand])
    if not acc.any():
        return np.nan, np.nan, True
    idx = np.flatnonzero(acc)
    contiguous = bool(np.all(np.diff(idx) == 1))
    i0, i1 = idx[0], idx[-1]
    lo = cand[i0] if i0 % 2 == 1 else (-np.inf if i0 == 0 else w[i0 // 2 - 1])
    hi = cand[i1] if i1 % 2 == 1 else (np.inf if i1 == len(cand) - 1 else w[i1 // 2])
    return float(lo), float(hi), contiguous


def floor_p(n_nonzero):
    return 2.0 / 2 ** n_nonzero if n_nonzero > 0 else 1.0


def unit_test(x):
    """Exact test, Hodges-Lehmann estimate and exact-inversion interval for one
    vector of unit-level differences."""
    x = _clean(x)
    n = len(x)
    p, nnz = exact_signed_rank(x)
    hl = float(np.median((x[:, None] + x[None, :])[np.triu_indices(n)] / 2)) if n else np.nan
    lo, hi, contig = exact_ci(x) if n else (np.nan, np.nan, True)
    sd = x.std(ddof=1) if n > 1 else np.nan
    return {'n_units': n, 'n_nonzero': nnz, 'n_pos': int((x > 0).sum()), 'n_neg': int((x < 0).sum()),
            'delta': float(x.mean()) if n else np.nan, 'hl': hl, 'ci_lo': lo, 'ci_hi': hi,
            'ci_contiguous': contig, 'p': p, 'floor': floor_p(nnz),
            'dz': float(x.mean() / sd) if n > 1 and sd > 0 else np.nan}


def holm(pvals):
    p = np.asarray(pvals, float)
    m = len(p)
    out = np.empty(m)
    run = 0.0
    for r, i in enumerate(np.argsort(p, kind='stable')):
        run = max(run, min(1.0, (m - r) * p[i]))
        out[i] = run
    return out


def k_for(d):
    """Number of top features scored: d/5 rounded, between 3 and 10."""
    return int(min(10, max(3, round(d / 5))))


# --------------------------------------------------------------------------- #
# Gaussian-copula conditional distribution
# --------------------------------------------------------------------------- #
class CopulaSampler:
    """Joint distribution = empirical margins + Gaussian copula (Aas et al.
    2021, Sec. 3). Margins map to normal scores through mid-rank ECDFs;
    samples map back through the empirical quantiles, so every sampled value
    is an observed value (discrete and bounded features stay valid)."""

    def __init__(self, X_fit, shrink=0.05):
        X_fit = np.asarray(X_fit, float)
        self.n, self.d = X_fit.shape
        self.sorted = [np.sort(X_fit[:, j]) for j in range(self.d)]
        Z = self.to_z(X_fit)
        C = np.corrcoef(Z, rowvar=False) if self.d > 1 else np.ones((1, 1))
        C = np.nan_to_num(np.atleast_2d(C))
        np.fill_diagonal(C, 1.0)
        self.C = (1 - shrink) * C + shrink * np.eye(self.d)
        self.P = np.linalg.inv(self.C)

    def to_z(self, X):
        X = np.asarray(X, float)
        Z = np.empty_like(X)
        for j in range(self.d):
            s = self.sorted[j]
            u = (np.searchsorted(s, X[:, j], 'left') + np.searchsorted(s, X[:, j], 'right')) / (2.0 * self.n)
            Z[:, j] = norm.ppf(np.clip(u, 0.5 / self.n, 1 - 0.5 / self.n))
        return Z

    def from_z(self, Z, cols):
        out = np.empty(Z.shape, dtype=float)
        U = norm.cdf(Z)
        for i, j in enumerate(cols):
            idx = np.minimum((U[..., i] * self.n).astype(int), self.n - 1)
            out[..., i] = self.sorted[j][idx]
        return out

    def sample_given(self, Zk, S, T, k, rng):
        """Draw k samples of the T coordinates given normal scores Zk (m, |S|)
        of the S coordinates. Returns (m, k, |T|) normal scores."""
        m = Zk.shape[0]
        if len(S) == 0:
            Lc = np.linalg.cholesky(self.C[np.ix_(T, T)])
            return rng.standard_normal((m, k, len(T))) @ Lc.T
        Css = self.C[np.ix_(S, S)]
        Cts = self.C[np.ix_(T, S)]
        B = np.linalg.solve(Css, Cts.T).T                      # (|T|, |S|)
        cov = self.C[np.ix_(T, T)] - B @ Cts.T
        cov = (cov + cov.T) / 2 + 1e-9 * np.eye(len(T))
        Lc = np.linalg.cholesky(cov)
        mean = Zk @ B.T                                        # (m, |T|)
        return mean[:, None, :] + rng.standard_normal((m, k, len(T))) @ Lc.T

    def sample_one(self, Zrow_all, j, k, rng):
        """Draw k normal scores of feature j given all other coordinates, for
        every row of Zrow_all (m, d). Uses the precision matrix."""
        P = self.P
        others = np.delete(np.arange(self.d), j)
        mean = -(Zrow_all[:, others] @ P[j, others]) / P[j, j]
        return mean[:, None] + rng.standard_normal((Zrow_all.shape[0], k)) / np.sqrt(P[j, j])


def conditional_shap(f, X_eval, sampler, n_perm=8, n_mc=16, seed=0):
    """Shapley values with the conditional value function
    v(S) = E[f(X) | X_S = x_S], X from the copula (Aas et al. 2021),
    estimated with n_perm antithetic permutations (Mitchell et al. 2022) and
    n_mc conditional draws per coalition. Per permutation the values telescope,
    so sum_j phi_j(x) = f(x) - mean over permutations of v(empty).
    Returns (phi, v_empty)."""
    X_eval = np.asarray(X_eval, float)
    n, d = X_eval.shape
    rng = np.random.default_rng(seed)
    Zx = sampler.to_z(X_eval)
    perms = []
    for _ in range(max(1, n_perm // 2)):
        p = rng.permutation(d)
        perms += [p, p[::-1].copy()]
    phi = np.zeros((n, d))
    f_full = np.asarray(f(X_eval), float)
    v_empty = []
    for p in perms:
        v_prev = None
        for k in range(-1, d):
            S = p[:k + 1]
            T = p[k + 1:]
            if len(T) == 0:
                v = f_full
            else:
                zt = sampler.sample_given(Zx[:, S], S, T, n_mc, rng)          # (n, n_mc, |T|)
                Xs = np.repeat(X_eval[:, None, :], n_mc, axis=1)
                Xs[:, :, T] = sampler.from_z(zt, T)
                v = np.asarray(f(Xs.reshape(n * n_mc, d)), float).reshape(n, n_mc).mean(1)
            if k == -1:
                v_empty.append(v)
            else:
                phi[:, p[k]] += v - v_prev
            v_prev = v
    return phi / len(perms), np.mean(v_empty, axis=0)


def conditional_perm_importance(model, X, y, sampler, n_repeats=3, seed=0):
    """Accuracy drop when feature j is redrawn from P(x_j | x_-j) under the
    copula (conditional analogue of sklearn's permutation_importance, which
    the existing perm_domain localizer uses)."""
    X = np.asarray(X, float)
    rng = np.random.default_rng(seed)
    base = model.score(X, y)
    Z = sampler.to_z(X)
    out = np.zeros(X.shape[1])
    for j in range(X.shape[1]):
        zj = sampler.sample_one(Z, j, n_repeats, rng)                     # (m, n_repeats)
        vals = sampler.from_z(zj[..., None], [j])[..., 0]
        drops = []
        for r in range(n_repeats):
            Xr = X.copy()
            Xr[:, j] = vals[:, r]
            drops.append(base - model.score(Xr, y))
        out[j] = np.mean(drops)
    return out


# --------------------------------------------------------------------------- #
# torch helpers: integrated gradients, sklearn MLP copy
# --------------------------------------------------------------------------- #
def _device(device=None):
    if device:
        return device
    return 'cuda' if torch is not None and torch.cuda.is_available() else 'cpu'


def sklearn_mlp_to_torch(mlp):
    """Exact torch copy of a fitted binary sklearn MLPClassifier (relu hidden
    layers, logistic output). Returns a module mapping x -> logit."""
    assert mlp.activation == 'relu' and mlp.out_activation_ == 'logistic'
    layers = []
    for i, (W, b) in enumerate(zip(mlp.coefs_, mlp.intercepts_)):
        lin = nn.Linear(W.shape[0], W.shape[1])
        with torch.no_grad():
            lin.weight.copy_(torch.tensor(W.T, dtype=torch.float64))
            lin.bias.copy_(torch.tensor(b, dtype=torch.float64))
        layers.append(lin.double())
        if i < len(mlp.coefs_) - 1:
            layers.append(nn.ReLU())
    return nn.Sequential(*layers)


def integrated_gradients(logit_fn, X_eval, baseline, steps=256, batch=4096, device=None, dtype=None):
    """Integrated Gradients (Sundararajan et al. 2017) of the class-1
    probability sigmoid(logit_fn(x)) along the straight path from the baseline,
    midpoint Riemann sum with `steps` points. Returns (attributions (n, d),
    completeness gap max |sum_j IG_j - (f(x) - f(baseline))|)."""
    dev = _device(device)
    dtype = dtype or torch.float32
    X = torch.tensor(np.asarray(X_eval), dtype=dtype, device=dev)
    b = torch.tensor(np.asarray(baseline), dtype=dtype, device=dev).reshape(1, -1)
    alphas = (torch.arange(steps, dtype=dtype, device=dev) + 0.5) / steps
    n, d = X.shape
    grads = torch.zeros_like(X)
    rows_per = max(1, batch // steps)
    for s in range(0, n, rows_per):
        xb = X[s:s + rows_per]
        path = b + alphas.reshape(1, -1, 1) * (xb - b).unsqueeze(1)          # (m, steps, d)
        path = path.reshape(-1, d).detach().requires_grad_(True)
        out = torch.sigmoid(logit_fn(path).reshape(-1))
        g, = torch.autograd.grad(out.sum(), path)
        grads[s:s + rows_per] = g.reshape(-1, steps, d).mean(1)
    ig = (X - b) * grads
    with torch.no_grad():
        fx = torch.sigmoid(logit_fn(X).reshape(-1))
        fb = torch.sigmoid(logit_fn(b).reshape(-1))
        gap = (ig.sum(1) - (fx - fb)).abs().max().item()
    return ig.detach().cpu().numpy().astype(float), gap


def ig_for(model, X_eval, baseline, steps=256, device=None):
    """IG for a fitted domain classifier: sklearn MLPClassifier (copied to
    torch in float64) or a TorchTabular model."""
    if isinstance(model, TorchTabular):
        model.net_.eval()
        return integrated_gradients(model.net_, X_eval, baseline, steps, device=model.device_)
    net = sklearn_mlp_to_torch(model).to(_device(device))
    return integrated_gradients(net, X_eval, baseline, steps, device=_device(device), dtype=torch.float64)


# --------------------------------------------------------------------------- #
# ResNet and FT-Transformer (Gorishniy et al. 2021), default configurations
# --------------------------------------------------------------------------- #
if nn is not None:
    class _ResNet(nn.Module):
        """Linear -> blocks [BN, Linear, ReLU, Dropout, Linear, Dropout] + skip
        -> BN, ReLU, Linear. Defaults: 2 blocks, width 192, hidden x2,
        dropout 0.15 / 0.0 (rtdl ResNet baseline)."""

        def __init__(self, d_in, n_blocks=2, d_block=192, d_hidden_mult=2.0, dropout1=0.15, dropout2=0.0):
            super().__init__()
            h = int(d_block * d_hidden_mult)
            self.inp = nn.Linear(d_in, d_block)
            self.blocks = nn.ModuleList([nn.Sequential(
                nn.BatchNorm1d(d_block), nn.Linear(d_block, h), nn.ReLU(), nn.Dropout(dropout1),
                nn.Linear(h, d_block), nn.Dropout(dropout2)) for _ in range(n_blocks)])
            self.head = nn.Sequential(nn.BatchNorm1d(d_block), nn.ReLU(), nn.Linear(d_block, 1))

        def forward(self, x):
            x = self.inp(x)
            for blk in self.blocks:
                x = x + blk(x)
            return self.head(x).squeeze(-1)

    class _ReGLU(nn.Module):
        def forward(self, x):
            a, b = x.chunk(2, dim=-1)
            return a * torch.relu(b)

    class _FTBlock(nn.Module):
        def __init__(self, d, heads, attn_drop, ffn_hidden, ffn_drop, res_drop, first):
            super().__init__()
            self.first = first
            self.ln1 = nn.LayerNorm(d)
            self.attn = nn.MultiheadAttention(d, heads, dropout=attn_drop, batch_first=True)
            self.ln2 = nn.LayerNorm(d)
            self.ffn = nn.Sequential(nn.Linear(d, 2 * ffn_hidden), _ReGLU(), nn.Dropout(ffn_drop),
                                     nn.Linear(ffn_hidden, d))
            self.drop = nn.Dropout(res_drop)

        def forward(self, x):
            h = x if self.first else self.ln1(x)          # first block: no LayerNorm before attention
            a, _ = self.attn(h, h, h, need_weights=False)
            x = x + self.drop(a)
            return x + self.drop(self.ffn(self.ln2(x)))

    class _FTTransformer(nn.Module):
        """Feature tokenizer + [CLS] + pre-norm Transformer. Default
        configuration of Gorishniy et al. 2021: 3 blocks, d_token 192,
        8 heads, attention dropout 0.2, ReGLU FFN with hidden 4/3 d_token,
        FFN dropout 0.1, residual dropout 0."""

        def __init__(self, d_in, n_blocks=3, d_token=192, heads=8, attn_drop=0.2, ffn_drop=0.1, res_drop=0.0):
            super().__init__()
            s = d_token ** -0.5
            self.W = nn.Parameter(torch.empty(d_in, d_token).uniform_(-s, s))
            self.B = nn.Parameter(torch.empty(d_in, d_token).uniform_(-s, s))
            self.cls = nn.Parameter(torch.empty(1, 1, d_token).uniform_(-s, s))
            hid = int(d_token * 4 / 3)
            self.blocks = nn.ModuleList([_FTBlock(d_token, heads, attn_drop, hid, ffn_drop, res_drop, i == 0)
                                         for i in range(n_blocks)])
            self.head = nn.Sequential(nn.LayerNorm(d_token), nn.ReLU(), nn.Linear(d_token, 1))

        def forward(self, x):
            tok = x.unsqueeze(-1) * self.W + self.B                       # (n, d, d_token)
            tok = torch.cat([self.cls.expand(x.shape[0], -1, -1), tok], dim=1)
            for blk in self.blocks:
                tok = blk(tok)
            return self.head(tok[:, 0]).squeeze(-1)


ARCH_DEFAULTS = {
    # architecture: (constructor kwargs, AdamW lr, weight decay)
    'resnet': ({}, 1e-3, 1e-5),
    'ftt': ({}, 1e-4, 1e-5),
}


class TorchTabular(BaseEstimator, ClassifierMixin):
    """Binary classifier with a scikit-learn interface. Training: AdamW,
    batch 256, up to max_epochs, early stopping on the log-loss of a
    stratified 20% validation split (patience 16, best weights restored),
    as in Gorishniy et al. 2021."""

    def __init__(self, arch='resnet', seed=0, max_epochs=100, patience=16, batch_size=256, device=None,
                 amp_predict=True):
        self.amp_predict = amp_predict
        self.arch = arch
        self.seed = seed
        self.max_epochs = max_epochs
        self.patience = patience
        self.batch_size = batch_size
        self.device = device

    def _build(self, d_in):
        kw, lr, wd = ARCH_DEFAULTS[self.arch]
        net = _ResNet(d_in, **kw) if self.arch == 'resnet' else _FTTransformer(d_in, **kw)
        return net, lr, wd

    def fit(self, X, y):
        from sklearn.model_selection import train_test_split
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        self.device_ = _device(self.device)
        X = np.asarray(X, np.float32)
        y = np.asarray(y, np.float32)
        tr, va = train_test_split(np.arange(len(y)), test_size=0.2, stratify=y, random_state=self.seed)
        self.net_, lr, wd = self._build(X.shape[1])
        self.net_.to(self.device_)
        opt = torch.optim.AdamW(self.net_.parameters(), lr=lr, weight_decay=wd)
        lossf = nn.BCEWithLogitsLoss()
        Xt = torch.tensor(X[tr], device=self.device_)
        yt = torch.tensor(y[tr], device=self.device_)
        Xv = torch.tensor(X[va], device=self.device_)
        yv = torch.tensor(y[va], device=self.device_)
        g = torch.Generator(device='cpu').manual_seed(self.seed)
        best, best_state, wait = np.inf, None, 0
        for epoch in range(self.max_epochs):
            self.net_.train()
            order = torch.randperm(len(tr), generator=g)
            for s in range(0, len(tr), self.batch_size):
                idx = order[s:s + self.batch_size]
                if len(idx) < 2:
                    continue
                opt.zero_grad()
                lossf(self.net_(Xt[idx]), yt[idx]).backward()
                opt.step()
            self.net_.eval()
            with torch.no_grad():
                vl = lossf(self.net_(Xv), yv).item()
            if vl < best - 1e-6:
                best, wait = vl, 0
                best_state = {k: v.detach().clone() for k, v in self.net_.state_dict().items()}
            else:
                wait += 1
                if wait >= self.patience:
                    break
        self.net_.load_state_dict(best_state)
        self.net_.eval()
        self.epochs_ = epoch + 1
        self.classes_ = np.array([0, 1])
        return self

    def predict_logit(self, X, batch=8192):
        X = np.asarray(X, np.float32)
        out = []
        amp = bool(self.amp_predict) and str(self.device_).startswith('cuda')
        # half precision only for batched prediction on a GPU (SHAP's many forward passes);
        # training and Integrated Gradients stay in float32
        with torch.no_grad(), torch.autocast(device_type='cuda', dtype=torch.float16, enabled=amp):
            for s in range(0, len(X), batch):
                out.append(self.net_(torch.tensor(X[s:s + batch], device=self.device_)).float().cpu().numpy())
        return np.concatenate(out) if out else np.zeros(0)

    def predict_proba(self, X):
        p = 1 / (1 + np.exp(-self.predict_logit(X)))
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_logit(X) > 0).astype(int)


# --------------------------------------------------------------------------- #
# dmkd_lib.model_based, unchanged, also returning the domain classifier
# --------------------------------------------------------------------------- #
def model_based_with_domain(L, X_pre, y_pre, X_post, y_post, kind, seed, shap_n=800, perm_n=1200,
                            perm_repeats=3, rf_params=None):
    """Line-for-line the computation of dmkd_lib.model_based (same random
    draws in the same order, so every score is identical), returning in
    addition the domain classifier and its data split for extra attributions.
    L is the dmkd_lib module (its shap_matrix may be the seeded version)."""
    from sklearn.model_selection import train_test_split
    from sklearn.inspection import permutation_importance
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    rng = np.random.default_rng(seed)
    sc, diag = {}, {}
    domX = np.vstack([X_pre, X_post])
    domy = np.r_[np.zeros(len(X_pre), int), np.ones(len(X_post), int)]
    tr, ev = train_test_split(np.arange(len(domy)), train_size=0.7, stratify=domy, random_state=seed)
    dom = L.make_model(kind, seed, rf_params).fit(domX[tr], domy[tr])
    di = rng.choice(ev, size=min(shap_n, len(ev)), replace=False)
    sc['domain_shap'] = L.normalize(np.abs(L.shap_matrix(dom, domX[di], domX[tr], seed)).mean(0))
    pe = rng.choice(ev, size=min(perm_n, len(ev)), replace=False)
    sc['perm_domain'] = L.normalize(np.clip(permutation_importance(
        dom, domX[pe], domy[pe], n_repeats=perm_repeats, random_state=seed).importances_mean, 0, None))
    diag['domain_acc'] = float(dom.score(domX[ev], domy[ev]))
    f_pre = L.make_model(kind, seed, rf_params).fit(X_pre, y_pre)
    f_post = L.make_model(kind, seed, rf_params).fit(X_post, y_post)
    i_post = rng.choice(len(X_post), size=min(shap_n, len(X_post)), replace=False)
    i_pre = rng.choice(len(X_pre), size=min(shap_n, len(X_pre)), replace=False)
    S_post_fpost = L.shap_matrix(f_post, X_post[i_post], X_post, seed)
    S_post_fpre = L.shap_matrix(f_pre, X_post[i_post], X_pre, seed)
    S_pre_fpre = L.shap_matrix(f_pre, X_pre[i_pre], X_pre, seed)
    a_post = L.normalize(np.abs(S_post_fpost).mean(0))
    a_pre = L.normalize(np.abs(S_post_fpre).mean(0))
    sc['aux_shap'] = a_post
    sc['dual'] = np.abs(a_post - a_pre)
    sc['shap_profile'] = np.abs(np.abs(S_post_fpre).mean(0) - np.abs(S_pre_fpre).mean(0))
    E_ = np.vstack([S_pre_fpre, S_post_fpre])
    t = np.r_[np.zeros(len(S_pre_fpre), int), np.ones(len(S_post_fpre), int)]
    Es = StandardScaler().fit_transform(E_)
    etr, eev = train_test_split(np.arange(len(t)), train_size=0.7, stratify=t, random_state=seed)
    lr = LogisticRegression(max_iter=2000).fit(Es[etr], t[etr])
    sc['expl_shift'] = np.abs(lr.coef_.ravel())
    diag['expl_shift_acc'] = float(lr.score(Es[eev], t[eev]))
    return sc, diag, {'dom': dom, 'X': domX, 'y': domy, 'tr': tr, 'ev': ev}


def domain_only(L, X_pre, X_post, kind, seed, rf_params=None, device=None):
    """The domain classifier of model_based (same 70/30 split and seed) without
    the task models: for notebooks 52-53, where only domain-classifier
    localizers are compared. kind in rf, xgb, mlp (as in dmkd_lib) or
    resnet, ftt (TorchTabular)."""
    from sklearn.model_selection import train_test_split
    domX = np.vstack([X_pre, X_post])
    domy = np.r_[np.zeros(len(X_pre), int), np.ones(len(X_post), int)]
    tr, ev = train_test_split(np.arange(len(domy)), train_size=0.7, stratify=domy, random_state=seed)
    model = TorchTabular(kind, seed=seed, device=device) if kind in ('resnet', 'ftt') else L.make_model(kind, seed, rf_params)
    dom = model.fit(domX[tr], domy[tr])
    return {'dom': dom, 'X': domX, 'y': domy, 'tr': tr, 'ev': ev, 'acc': float(dom.score(domX[ev], domy[ev]))}
