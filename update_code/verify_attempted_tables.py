"""Rebuild RD3 Attempted flow counts and tree comparisons from public tables, with Python 3.10+."""
import csv
from collections import defaultdict
from fractions import Fraction as F
from statistics import mean
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "results"
def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
def records(kind):
    return read(f"31B_attempted/31B_attempted_{kind}.csv")
checks = records("checks")
assert len(checks) == 162 and all(r["ok"] == "True" for r in checks)
print("Recorded row-alignment checks: 162/162. Re-aggregation below uses no private indices.")
samples = records("samples")
def key(r):
    return tuple(r[c] for c in ("dataset","family","p","seed","sample"))
counts = defaultdict(lambda:[0,0])
for r in records("by_category"):
    a = counts[key(r), r["part"]]
    a[0] += int(r["attempted"])
    a[1] += int(r["rows"])
    assert 0 <= int(r["attempted"]) <= int(r["rows"])
roles = records("roles")
assert len(samples)==192 and len(roles)==72
assert len({key(r) for r in samples+roles})==264
for r in samples+roles:
    for part in ("family","baseline"):
        assert counts[key(r),part] == [int(r[part+'_attempted']),int(r[part+'_rows'])]
    assert int(r['rows'])==int(r['family_rows'])+int(r['baseline_rows'])
assert {k for k,part in counts} == {key(r) for r in samples+roles}
def frac(a,b):
    return f"{a}/{b} ({100*a/b:.2f}%)"
def peak(rows):
    return max(F(int(r['family_attempted']),int(r['family_rows'])) for r in rows if int(r['family_rows']))
print("Table 13 | Sample | family | peak | background | all")
for label in ('R_W','oracle train','oracle SHAP rows','evaluation'):
    rows=[r for r in samples if r['sample'] in (label+' pre',label+' post')]
    assert len(rows)==(120 if label=='evaluation' else 24)
    a,b,c,d=[sum(int(r[col]) for r in rows) for col in ('family_attempted','family_rows','baseline_attempted','baseline_rows')]
    print(label,frac(a,b),f'{float(peak(rows)):.2%}',frac(c,d),frac(a+c,b+d),sep=' | ')

raw=read('31B_rerun/31B_raw.csv')
scores={}
for r in raw:
    k=tuple(r[c] for c in ('dataset','family','p','seed','model','method','reference'))
    assert k not in scores
    scores[k]=[F(r[c]) for c in ('precision','group_precision')]
families=sorted({k[:2] for k in scores})
assert len(families)==9
def margin(pair,p,t,metric):
    def diff(model,seed):
        ref='R_W' if t=='W' else 'R_SHAP_'+model
        return (scores[(*pair,p,seed,model,'domain_shap',ref)][metric]-
                scores[(*pair,p,seed,'none','ks',ref)][metric])
    return mean(diff(m,s) for m in ('rf','xgb') for s in ('42','1','7','13','99'))
def report(pair,metric):
    w,h=[[margin(pair,p,t,metric) for p in ('0.1','0.5')] for t in ('W','SHAP')]
    x,y=[v-u for u,v in zip(w,h)]
    return x,y,mean(h)-mean(w),mean(w)*mean(h)<0
def display(a):
    x,y,g,r=a
    return f'{float(x):+.2f} {float(y):+.2f} {float(g):+.3f} {"yes" if r else "no"}'
print('Table 14 | dataset, family | evaluation and peak | strict 0.10 0.50 mean reversal | grouped 0.10 0.50 mean reversal')
for pair in families:
    evals=[r for r in samples if key(r)[:2]==pair and r['sample']=='evaluation post']
    exposure='n/a'
    if pair[0]!='unsw_nb15':
        assert len(evals)==10
        exposure=f"{sum(int(r['family_attempted']) for r in evals)}/{sum(int(r['family_rows']) for r in evals)} {float(peak(evals)):.2%}"
    print(*pair,exposure,*(display(report(pair,m)) for m in range(2)),sep=' | ')
for label,pairs in [('UNSW', [k for k in families if k[0]=='unsw_nb15']),('CIC',[k for k in families if k[0]!='unsw_nb15']),('All',families)]:
    def totals(m):
        v=[report(k,m) for k in pairs]
        return f"{float(mean(r[2] for r in v)):+.3f} {sum(r[3] for r in v)}/{len(v)}"
    print(label,totals(0),totals(1),sep=' | ')
