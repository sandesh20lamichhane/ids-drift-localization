"""Evidence for the claims register: every value is recomputed from the released per-cell files, never copied from the text."""
import math, functools
from fractions import Fraction as Fr
from pathlib import Path
import numpy as np, pandas as pd

class Ev:
    def __init__(s, res, ledger, repo):
        s.S, s.L, s.R = Path(res), ledger, Path(repo)
        s.supp = s.R/'update_code/results/supplement'; s.att = s.R/'update_code/results/31B_attempted'
    @functools.lru_cache(None)
    def csv(s, p): return pd.read_csv(s.S/p)
    # ---- exact signed-rank p (second implementation: integer counts over doubled mid-ranks)
    @staticmethod
    def p(x):
        x=[Fr(v).limit_denominator(10**6) for v in np.round(np.asarray(x,float),10)]; x=[v for v in x if v!=0]; n=len(x)
        if not n: return 1.0
        a=sorted(abs(v) for v in x); rk={v:(2*a.index(v)+a.count(v)+1) for v in set(a)}
        cnt={0:1}
        for v in x:
            r=rk[abs(v)]; new=dict(cnt)
            for k,c in cnt.items(): new[k+r]=new.get(k+r,0)+c
            cnt=new
        w=sum(rk[abs(v)] for v in x if v>0); tot=sum(rk[abs(v)] for v in x); lo=min(w,tot-w)
        return min(1.0, float(Fr(2*sum(c for k,c in cnt.items() if k<=lo),2**n)))
    # ---- ledger
    SRC={'29':'34 ledger (29)','30':'34 ledger (30)','31':'34 ledger (31)','31B':'34 ledger (31B)','32A':'34 ledger (32A)','32B':'34 ledger (32B)','33':'34 ledger (33)','51':'51','52':'52','53':'53','54':'54 (path 1)','55':'55 (path 1)'}
    UNIT={'29':'cell (pre-registered)','30':'family x prevalence x seed (pre-registered)','31':'family (pre-registered)','31B':'family (pre-registered)','32A':'cell (pre-registered)','32B':'post batch (pre-registered)','33':'dataset (pre-registered)','51':'dataset (primary)','52':'dataset','53':'dataset','54':'dataset+family','55':'dataset'}
    MET={'s':'precision','g':'group_precision','n':'nl_group_precision'}
    FLD={'d':'new_mean','hl':'new_hl','lo':'new_ci_lo','hi':'new_ci_hi','p':'new_p','h':'new_p_holm','floor':'new_holm_floor'}
    def row(s, nb, test, m=None, unit=None):
        m=m or ('n' if nb in('33','52','53') else 's'); L=s.L
        q=L[(L.source==s.SRC[nb])&(L.test==test)&(L.leave_out.fillna('')=='')&(L.unit==(unit or s.UNIT[nb]))]
        if nb=='54': q=q[q.metric=={'s':'strict','g':'group'}[m]]
        elif nb=='55': q=q[q.metric.str.startswith(('primary','exploratory') if m=='s' else 'robustness: NL')]
        else: q=q[q.metric==s.MET[m]]
        assert len(q)==1,(nb,test,m,unit,len(q)); return q.iloc[0]
    def led(s, nb, test, f, m=None, unit=None):
        r=s.row(nb,test,m,unit)
        return (int(r.new_n_pos),int(r.new_n_units)) if f=='of' else float(r[s.FLD[f]])
    # ---- real drift, tree models
    def _lv(s, nb, ref, meth, met='precision'):
        """unit means of a method over the two tree models under a reference: W, own, other, PIown, PIother, COND"""
        o={'rf':'xgb','xgb':'rf'}; D={'31B':'31B_rerun/31B_raw.csv','54':'54/54_raw.csv','51':'51/51_raw.csv','30':'30_real_drift_raw.csv','31':'31_disjoint_raw.csv'}
        r=s.csv(D[nb]); u=['dataset','family'] if nb!='51' else ['dataset']; out=[]
        for m in('rf','xgb'):
            ref2={'W':'R_W','own':'R_SHAP_'+m,'other':'R_SHAP_'+o[m],'PIown':'R_PI_'+m,'PIother':'R_PI_'+o[m],'COND':'R_COND'}[ref]
            q=r[r.reference==(ref2 if (r.reference==ref2).any() else ref)]
            if ref=='W' and not (r.reference=='R_W').any(): q=r[r.reference=='wasserstein']
            q=q[q.method==meth]; q=q[q.model==m] if meth not in('ks','fslnet','cond_ks') else q
            out.append(q.groupby(u)[met].mean())
        return (out[0]+out[1])/2
    def lead(s, nb, ref, met='precision'): return (s._lv(nb,ref,'domain_shap',met)-s._lv(nb,ref,'ks',met)).round(10)
    def gap(s, nb, ref, met='precision'): return (s.lead(nb,ref,met)-s.lead(nb,'W',met)).round(10)
    def rev(s, nb, ref='own', met='precision'):
        a,b=s.lead(nb,'W',met),s.lead(nb,ref,met); return (int((a*b<0).sum()),len(a))
    @staticmethod
    def pos(x): return (int((x>0).sum()),len(x))
    # ---- 55
    @functools.lru_cache(None)
    def _55(s):
        R=s.csv('55/55_raw.csv').copy(); V=s.csv('55/55_vs_reference.csv')
        R['fam']=R.arm.map(lambda a:'cov' if a.startswith('cov') else 'dep' if a.startswith('dep') else 'con')
        ref=R[R.kind=='reference'].pivot_table(index=['fam','dataset'],columns='name',values='hits10')/10
        ref['SHAP']=(ref.R_SHAP_rf+ref.R_SHAP_xgb)/2; ref['PI']=(ref.R_PI_rf+ref.R_PI_xgb)/2
        k=['fam','dataset','ci','rep']; L=R[R.kind=='localizer'].pivot_table(index=k,columns='name',values='hits10')
        W=V.pivot_table(index=['dataset','ci','rep'],columns=['reference','localizer'],values='hits'); o={'rf':'xgb','xgb':'rf'}; out=[]
        for m in o:
            t=L['domain_shap_'+m]-L['ks']; ix=pd.MultiIndex.from_arrays([L.index.get_level_values(i) for i in(1,2,3)])
            for nm,r in(('W','R_W'),('own','R_SHAP_'+m),('other','R_SHAP_'+o[m]),('PIown','R_PI_'+m),('PIother','R_PI_'+o[m]),('COND','R_COND')):
                d=(W[(r,'domain_shap_'+m)]-W[(r,'ks')]).loc[ix].to_numpy(); out.append(pd.DataFrame({'fam':L.index.get_level_values(0),'dataset':L.index.get_level_values(1),'m':m,'ref':nm,'t':t.to_numpy(),'r':d}))
        return ref,pd.concat(out)
    def rec(s,f,r): return float(s._55()[0].loc[f][r].mean())
    def win(s,f,ref,k,m=None):
        X=s._55()[1]; X=X[(X.fam==f)&(X.ref==ref)&(X.t!=0)]; X=X if m is None else X[X.m==m]; sg=np.sign(X.t)*np.sign(X.r)
        return float({'corr':sg==1,'wrong':sg==-1,'tie':sg==0}[k].groupby(X.dataset).mean().mean())
    def const(s,f):
        X=s._55()[1]; X=X[(X.fam==f)&(X.ref=='W')&(X.t!=0)]; return float(((X.t<0) if f=='cov' else (X.t>0)).groupby(X.dataset).mean().mean())
    def ownother(s,f):
        X=s._55()[1]; X=X[X.fam==f]; g=X.groupby(['ref','dataset']).r.mean()/10; return (g['own']-g['other']).round(10)
    # ---- planted
    def pl(s,nb,fam,meth,met='precision',models=None,q=None,by=None):
        D={'33':'33/33_raw.csv','52':'52/52_raw.csv','53':'53/53_raw.csv','29':'29_planted_v2_raw.csv','32A':'32/32A_planted_raw.csv'}
        r=s.csv(D[nb]); r=r[r.arm.str.startswith(fam)&(r.method==meth)]
        if models: r=r[r.model.isin(models)]
        if q is not None: r=r[r.q==q]
        return r.groupby('dataset')[met].mean()
    def prev(s,nb,q,models,met='nl_group_precision'): return (s.pl(nb,'cov','ks',met,q=q)-s.pl(nb,'cov','domain_shap',met,models,q)).round(10)
    def acc(s,nb,q,models): return float(s.pl(nb,'cov','domain_shap','domain_acc',models,q).mean())
    def t34(s,f,**k):
        d=s.csv('34/'+f+'.csv')
        for a,b in k.items(): d=d[d[a]==b]
        assert len(d)==1,(f,k,len(d)); return d.iloc[0]
    def sup(s,f,**k):
        d=pd.read_csv(s.supp/(f+'.csv'))
        for a,b in k.items(): d=d[d[a].astype(str).str.contains(b,regex=False) if isinstance(b,str) else d[a]==b]
        assert len(d)==1,(f,k,len(d)); return d.iloc[0]
