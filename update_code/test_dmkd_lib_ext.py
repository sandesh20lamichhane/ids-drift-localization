"""Checks of dmkd_lib_ext.py (Paper 1, notebooks 51-53). Run from update_code/:
    python test_dmkd_lib_ext.py
Takes a few minutes on a CPU (the FT-Transformer check is the slow part)."""
import time, itertools, importlib.util, numpy as np, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dmkd_lib as L
import dmkd_lib_ext as E
spec = importlib.util.spec_from_file_location('s34', str(HERE / '34_final_statistics.py'))
S34 = importlib.util.module_from_spec(spec); spec.loader.exec_module(S34)
rng = np.random.default_rng(0)
# 1 exact test identical to analysis 34
for _ in range(200):
    x = np.round(rng.normal(0.1, 0.2, size=rng.integers(3, 16)), 2)
    assert abs(E.exact_signed_rank(x)[0] - S34.exact_signed_rank(x)[0]) < 1e-12
    a, b = E.exact_ci(x), S34.exact_ci(x)
    assert np.allclose(np.nan_to_num(a[:2], posinf=9, neginf=-9), np.nan_to_num(b[:2], posinf=9, neginf=-9)) and a[2] == b[2]
print('1 exact test and interval identical to analysis 34')
# 2 copula conditional moments on Gaussian data
C = np.array([[1, .8, .3], [.8, 1, .5], [.3, .5, 1]])
X = rng.multivariate_normal(np.zeros(3), C, size=20000)
cs = E.CopulaSampler(X, shrink=0.0)
z = np.array([[1.0, -0.5]])
smp = cs.sample_given(z, np.array([0, 1]), np.array([2]), 20000, rng)[0, :, 0]
B = np.linalg.solve(C[:2, :2], C[:2, 2]); mu = z[0] @ B; var = C[2, 2] - C[2, :2] @ B
print('2 conditional mean %.3f (true %.3f), var %.3f (true %.3f)' % (smp.mean(), mu, smp.var(), var))
assert abs(smp.mean() - mu) < 0.03 and abs(smp.var() - var) < 0.03
zz = cs.sample_one(np.array([[1.0, -0.5, 0.0]]), 2, 20000, rng)[0]
assert abs(zz.mean() - mu) < 0.03 and abs(zz.var() - var) < 0.03
# discrete margin: sampled values are observed values
Xd = np.column_stack([rng.integers(0, 3, 5000), rng.normal(size=5000)])
cd = E.CopulaSampler(Xd)
v = cd.from_z(cd.sample_given(cd.to_z(Xd[:5])[:, [1]], np.array([1]), np.array([0]), 50, rng), [0])
assert set(np.unique(v)) <= {0, 1, 2}
print('   discrete margins keep observed values')
# 3 conditional Shapley: f = x1, Gaussian with rho(x1,x2)=0.9, x3 independent; exact enumeration for comparison
rho = 0.9; C3 = np.array([[1, rho, 0], [rho, 1, 0], [0, 0, 1.]])
X3 = rng.multivariate_normal(np.zeros(3), C3, size=40000)
cs3 = E.CopulaSampler(X3, shrink=0.0)
f = lambda Z: Z[:, 0]
xe = np.array([[1.0, 1.0, 1.0], [0.5, -1.0, 2.0]])
def v_true(x, S):
    S = list(S)
    if 0 in S: return x[0]
    if 1 in S: return rho * x[1]
    return 0.0
def shap_exact(x):
    phi = np.zeros(3)
    for perm in itertools.permutations(range(3)):
        pre = []
        for j in perm:
            phi[j] += v_true(x, pre + [j]) - v_true(x, pre); pre.append(j)
    return phi / 6
t0 = time.time(); phi, v0 = E.conditional_shap(f, xe, cs3, n_perm=32, n_mc=400, seed=1)
for i in range(2):
    print('3 conditional SHAP est', phi[i].round(3), 'exact', shap_exact(xe[i]).round(3), 'efficiency gap', round(phi[i].sum() - (f(xe[i:i+1])[0] - v0[i]), 6))
    assert np.allclose(phi[i], shap_exact(xe[i]), atol=0.08)
    assert abs(phi[i].sum() - (f(xe[i:i+1])[0] - v0[i])) < 1e-9
print('   %.1fs' % (time.time() - t0))
# 4 conditional permutation importance vs marginal: x2 near-copy of x1, model uses x1 only
from sklearn.linear_model import LogisticRegression
from sklearn.inspection import permutation_importance
Xa = rng.multivariate_normal(np.zeros(3), np.array([[1, .95, 0], [.95, 1, 0], [0, 0, 1.]]), size=6000)
ya = (Xa[:, 0] + 0.3 * rng.normal(size=6000) > 0).astype(int)
lr = LogisticRegression().fit(Xa[:, [0, 1, 2]] * np.array([1, 0, 0]) , ya)   # trained on x1 only (others zeroed)
class Only1:
    def score(self, X, y): return lr.score(X * np.array([1, 0, 0]), y)
    def fit(self, X, y): return self
    def predict(self, X): return lr.predict(X * np.array([1, 0, 0]))
ca = E.CopulaSampler(Xa)
cfi = E.conditional_perm_importance(Only1(), Xa[:3000], ya[:3000], ca, 3, 0)
pfi = permutation_importance(Only1(), Xa[:3000], ya[:3000], n_repeats=3, random_state=0, scoring=lambda m, X, y: m.score(X, y)).importances_mean
print('4 conditional PI', cfi.round(3), ' marginal PI', pfi.round(3))
assert cfi[0] < 0.6 * pfi[0] and abs(cfi[1]) < 0.02 and abs(cfi[2]) < 0.02
# 5 IG on sklearn MLP: exact copy and completeness
from sklearn.neural_network import MLPClassifier
import torch
Xm = rng.normal(size=(3000, 20)); ym = (Xm[:, 0] * Xm[:, 1] + Xm[:, 2] > 0).astype(int)
mlp = MLPClassifier(**E.__dict__.get('MLP', {}), hidden_layer_sizes=(256, 128, 64), max_iter=200, early_stopping=True, random_state=0).fit(Xm, ym)
net = E.sklearn_mlp_to_torch(mlp)
pt = torch.sigmoid(net(torch.tensor(Xm[:500], dtype=torch.float64))).detach().numpy().ravel()
print('5 torch copy max |p - sklearn p| =', np.abs(pt - mlp.predict_proba(Xm[:500])[:, 1]).max())
assert np.abs(pt - mlp.predict_proba(Xm[:500])[:, 1]).max() < 1e-6
t0 = time.time(); ig, gap = E.ig_for(mlp, Xm[:300], Xm.mean(0), steps=256)
print('   IG completeness gap %.2e, %.2fs; top features by mean|IG|:' % (gap, time.time() - t0), np.argsort(-np.abs(ig).mean(0))[:3])
assert gap < 0.02
# 6 ResNet / FT-T fit time and accuracy on CPU
for arch in ['resnet', 'ftt']:
    Xd = rng.normal(size=(4000, 60)).astype(np.float32); yd = np.r_[np.zeros(2000), np.ones(2000)].astype(int)
    Xd[yd == 1, :5] += 0.5
    t0 = time.time(); m = E.TorchTabular(arch, seed=0).fit(Xd[::2], yd[::2])
    acc = m.score(Xd[1::2], yd[1::2]); tfit = time.time() - t0
    t0 = time.time(); igs, gap = E.ig_for(m, Xd[1::2][:150], Xd[yd == 0].mean(0)); tig = time.time() - t0
    print(f'6 {arch}: acc {acc:.3f}, epochs {m.epochs_}, fit {tfit:.1f}s, IG gap {gap:.1e} ({tig:.1f}s), top5 by IG', sorted(np.argsort(-np.abs(igs).mean(0))[:5]))
    # sanity check that the model learns (chance 0.50, Bayes 0.71 here); the FT-Transformer at its default
    # settings early-stops after few epochs on 1,600 training rows and gave 0.63-0.67 in repeated CPU runs
    assert acc > 0.60 and gap < 0.02

# 7 model_based_with_domain repeats dmkd_lib.model_based exactly (MLP permutation SHAP seeded, as in the notebooks)
import shap
def _shap_matrix_seeded(model, X_eval, X_bg, seed, bg_n=100):
    if L._is_tree(model):
        return L._class1(shap.TreeExplainer(model).shap_values(X_eval, check_additivity=False))
    r = np.random.default_rng(seed)
    bg = X_bg[r.choice(len(X_bg), size=min(bg_n, len(X_bg)), replace=False)]
    ex = shap.PermutationExplainer(lambda Z: model.predict_proba(np.asarray(Z))[:, 1], bg, seed=seed)
    return np.asarray(ex(X_eval, max_evals=2 * X_eval.shape[1] + 1, silent=True).values)
L.shap_matrix = _shap_matrix_seeded
r1 = np.random.default_rng(1)
Xa = r1.normal(size=(600, 12)); Xb = r1.normal(size=(600, 12)); Xb[:, :3] += 0.4
ya = (Xa[:, 3] > 0).astype(int); yb = (Xb[:, 3] > 0).astype(int)
for kind in ['xgb', 'mlp', 'rf']:
    a, da = L.model_based(Xa, ya, Xb, yb, kind, 7, shap_n=60, perm_n=100)
    b, db, info = E.model_based_with_domain(L, Xa, ya, Xb, yb, kind, 7, shap_n=60, perm_n=100)
    assert set(a) == set(b) and all(np.array_equal(a[k], b[k]) for k in a) and da == db, kind
    dm = E.domain_only(L, Xa, Xb, kind, 7)
    assert np.isclose(dm['acc'], da['domain_acc']), kind
    print('7', kind, 'identical to dmkd_lib.model_based; domain_only gives the same classifier')
print('all tests passed')
