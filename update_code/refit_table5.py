import pandas as pd, numpy as np
from scipy.stats import wilcoxon, norm
def hl_ci(x,alpha=0.05):
    x=np.asarray(x); n=len(x)
    w=np.sort([(x[i]+x[j])/2 for i in range(n) for j in range(i,n)]); N=len(w)
    k=max(int(np.floor(n*(n+1)/4-norm.ppf(1-alpha/2)*np.sqrt(n*(n+1)*(2*n+1)/24))),0)
    return w[k], w[N-1-k]
rows=[]
def add(name,unit,diff):
    diff=np.asarray(diff,float); p=wilcoxon(diff).pvalue if (diff!=0).any() else 1.0
    lo,hi=hl_ci(diff); dz=diff.mean()/diff.std(ddof=1) if diff.std()>0 else np.nan
    rows.append(dict(comparison=name,unit=unit,n=len(diff),delta=diff.mean(),ci_lo=lo,ci_hi=hi,p=p,dz=dz))
def piv(r,gt,models):
    r=r[(r['gt']==gt)&r.model.isin(models)]
    return r.pivot_table(index=['family','seed'],columns='method',values='precision',aggfunc='mean')
U=pd.read_csv('13_mlp_unsw_raw.csv'); C=pd.read_csv('25_cse2018_raw.csv')
T=['rf','xgb']; u='family x seed (models averaged)'
p=piv(U,'wasserstein',T); add('KS vs domain-SHAP (UNSW)',u,p.ks-p.domain_shap)
p=piv(U,'wasserstein',['rf','xgb','mlp']); add('dual-IDS vs domain-SHAP (UNSW)',u,p.dual_ids-p.domain_shap)
d=pd.read_csv('15_significance_pairs.csv'); add('dual vs aux (CICIDS)','day x seed (unchanged)',d[d.comparison.str.contains('dual vs')]['diff'])
p=piv(U,'wasserstein',T); add('KS vs random (UNSW)',u,p.ks-p.random)
p=piv(C,'wasserstein',T); add('KS vs domain-SHAP (2018, trees)',u,p.ks-p.domain_shap)
p=piv(C,'wasserstein',['rf','xgb','mlp']); add('dual-IDS vs domain-SHAP (2018)',u,p.dual_ids-p.domain_shap)
p=piv(C,'wasserstein',T); add('KS vs random (2018, trees)',u,p.ks-p.random)
p=piv(C,'wasserstein',['mlp']); add('domain-SHAP (MLP) vs KS (2018)','family x seed (one model)',p.domain_shap-p.ks)
p=piv(U,'domain_oracle_shap',T); add('GT_ex: domain-SHAP vs KS (UNSW)',u,p.domain_shap-p.ks)
p=piv(C,'domain_oracle_shap',T); add('GT_ex: domain-SHAP vs KS (2018, trees)',u,p.domain_shap-p.ks)
t=pd.DataFrame(rows)
o=np.argsort(t.p.values); m=len(t); adj=np.empty(m); run=0
for i,j in enumerate(o): run=max(run,min(1,(m-i)*t.p.values[j])); adj[j]=run
t['p_holm']=adj
pd.set_option('display.width',200); print(t.round(3).to_string(index=False))
t.to_csv('/tmp/s/table5_refit.csv',index=False)
