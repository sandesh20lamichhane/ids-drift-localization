import sys, numpy as np, pandas as pd
from scipy.stats import wilcoxon, norm
d=pd.read_csv(sys.argv[1])
print(d.method.unique(), d.model.unique(), d.arm.unique(), d.q.unique(), d.seed.unique())
def hl_ci(x,alpha=0.05):
    x=np.asarray(x); n=len(x)
    w=np.sort([(x[i]+x[j])/2 for i in range(n) for j in range(i,n)])
    N=len(w); m=n*(n+1)/4; s=np.sqrt(n*(n+1)*(2*n+1)/24)
    k=int(np.floor(m-norm.ppf(1-alpha/2)*s))
    k=max(k,0)
    return np.median(w), w[k], w[N-1-k]
def test(name, sub, focal, ref, models):
    s=sub[sub.model.isin(models)]
    keys=['dataset','arm','q','seed']
    p=s.pivot_table(index=keys,columns='method',values='precision',aggfunc='mean')  # average over models
    diff=(p[focal]-p[ref]).dropna()
    st=wilcoxon(diff) if (diff!=0).any() else None
    hl,lo,hi=hl_ci(diff)
    print(f"{name}: n={len(diff)} mean={diff.mean():+.3f} HL={hl:+.3f} CI=[{lo:+.3f},{hi:+.3f}] p={st.pvalue if st else 1:.2g} dz={diff.mean()/diff.std(ddof=1):+.2f}")
    # per dataset
    for ds,g in diff.groupby(level=0): print(f"   {ds}: mean={g.mean():+.3f} n={len(g)}")
d['q']=d['q'].fillna(-1)
test('P1 cov KS vs dom (trees)', d[d.arm=='covariate'],'ks','domain_shap',['rf','xgb'])
test('P2 dep dom vs KS', d[d.arm=='dependency'],'domain_shap','ks',d.model.unique())
test('P3 dep condKS vs KS', d[d.arm=='dependency'],'cond_ks','ks',d.model.unique())
test('P4 concept aux vs KS', d[d.arm=='concept'],'aux_shap','ks',d.model.unique())
test('P5 all dual vs aux', d,'dual','aux_shap',d.model.unique())
test('P5 concept only dual vs aux', d[d.arm=='concept'],'dual','aux_shap',d.model.unique())
test('P6 cov KS vs random', d[d.arm=='covariate'],'ks','random',d.model.unique())
