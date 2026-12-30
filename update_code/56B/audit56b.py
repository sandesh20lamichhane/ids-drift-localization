"""Notebook 56B: dated correction to the audit of notebook 56 (Paper 1).

The original run folder is read only: its files are hashed before and after, and nothing is written into it. The audit
code of notebook 56 is used unchanged, at its pinned commit; no rule, threshold or decision category is edited.
Every finding of the original run that was not PASS gets its own disposition here, with the evidence.

    python audit56b.py --results R --original-run O --notebooks N --repo G --manuscript M --out W [--stage after-55]
"""
from __future__ import annotations
import argparse, contextlib, datetime, hashlib, importlib, io, json, re, shutil, subprocess, sys, tempfile
from fractions import Fraction as F
from pathlib import Path
import warnings; warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

HERE=Path(__file__).resolve().parent
PIN='59400c66c420b578036e3210fdf670272969b1ab'      # audit code of notebook 56
FIX='757371dc6746d1a0b4be6e92f80e8707f2ca4b99'      # notebook 51 with deviation 1; its parent is the version of the first run
TEN=[('52',t) for t in('B3','B4','B5','B8')]+[('53',t) for t in('T2','U1','U2','U3','U7','U9')]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

class B:
    """Checks of 56B. Same vocabulary as notebook 56 (PASS or not); a check that does not pass must be explained."""
    def __init__(s): s.rows=[]
    def check(s,sec,item,ok,expected='',observed='',note=''):
        s.rows.append(dict(section=sec,item=item,result='PASS' if ok else 'NOT PASSED',expected=str(expected)[:400],observed=str(observed)[:400],note=note)); 
        if not ok: print('  NOT PASSED',sec,item,'| expected',expected,'| observed',observed)
        return bool(ok)

def git(repo,*a): return subprocess.run(['git','-C',str(repo),*a],capture_output=True,check=True).stdout
def cells(nb): return [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']

# ------------------------------------------------------------------ 1. notebook 51
RUN=re.compile(r'^\s+(\w+) \| (.+?) \| p=([\d.]+) seed=(\d+)\s+\d+s',re.M)
def text(nb): return '\n'.join(''.join(o['text']) if 'text' in o else '' for c in nb['cells'] for o in c.get('outputs',[]))
def errors(nb): return [o.get('ename','')+': '+o.get('evalue','') for c in nb['cells'] for o in c.get('outputs',[]) if o.get('output_type')=='error']
def notebook51(b,M,a,tmp):
    N=Path(a.notebooks); first=json.load(open(N/'51_natural_drift.ipynb')); res=json.load(open(N/'51_natural_drift_resume.ipynb'))
    rev=lambda c:json.loads(git(a.repo,'show',f'{c}:update_code/51_natural_drift.ipynb'))
    before,after,pinned=rev(FIX+'^'),rev(FIX),rev(PIN)
    b.check('1','the committed notebook 51 at the audit pin equals the version of deviation 1 (757371d)',cells(pinned)==cells(after))
    # the unmodified comparison function of notebook 56, once per file
    def official(executed,committed,label):
        d=Path(tmp)/label; (d/'x').mkdir(parents=True); (d/'c').mkdir()
        json.dump(executed,open(d/'x/51_natural_drift.ipynb','w')); json.dump(committed,open(d/'c/51_natural_drift.ipynb','w'))
        au=M.Audit(a.results,d/'o',verbose=False); M.notebook_sources(au,d/'x',d/'c',['51_natural_drift.ipynb']); return au.checks[-1]
    r=official(first,pinned,'orig'); b.check('1','the original finding is reproduced: 51_natural_drift.ipynb against the pinned notebook differs in cell 3',r['status']=='FAIL' and '[3]' in r['observed'],'cell 3',r['observed'],'same function and inputs as in notebook 56')
    r=official(first,before,'first'); b.check('1','first run: 51_natural_drift.ipynb equals the notebook committed when it ran (before deviation 1)',r['status']=='pass',r['expected'],r['observed'])
    r=official(res,pinned,'resume'); b.check('1','resumed run: 51_natural_drift_resume.ipynb equals the committed notebook',r['status']=='pass',r['expected'],r['observed'])
    x,y=cells(before),cells(after); diff=[i for i,(u,v) in enumerate(zip(x,y)) if u!=v]; import difflib
    dl=[l for l in difflib.ndiff(x[3].split('\n'),y[3].split('\n')) if l[:2] in('- ','+ ')]
    b.check('1','the two versions differ only by added lines in cell 3',diff==[3] and all(l.startswith('+ ') for l in dl),'only additions',f'cells {diff}; {sum(l[0]=="+" for l in dl)} lines added, {sum(l[0]=="-" for l in dl)} removed')
    ev=lambda nb:[(d,e,float(p),int(s)) for d,e,p,s in RUN.findall(text(nb))]
    A,C=ev(first),ev(res); raw=pd.read_csv(Path(a.results)/'51/51_raw.csv'); allc=set(map(tuple,raw[['dataset','event','p','seed']].drop_duplicates().itertuples(index=False,name=None)))
    b.check('1','the first run stopped with an error and the resumed run finished',bool(errors(first)) and not errors(res) and 'experiment finished' in text(res),'',f'first: {(errors(first) or ["no error"])[0][:120]}')
    b.check('1','the cells logged by the two runs do not overlap and together are the cells in 51_raw.csv',not set(A)&set(C) and set(A)|set(C)==allc and len(A)+len(C)==len(allc),len(allc),f'first {len(A)}, resumed {len(C)}, together {len(set(A)|set(C))}',f'first run: {len({k[:2] for k in A})} events; resumed run: {len({k[:2] for k in C})} events')
    # the added function, taken from the committed cell, against the original one
    sys.path.insert(0,str(Path(tmp)/'code')); (Path(tmp)/'code').mkdir()
    (Path(tmp)/'code/dmkd_lib.py').write_bytes(git(a.repo,'show',f'{PIN}:update_code/dmkd_lib.py')); L=importlib.import_module('dmkd_lib'); orig=L.redundancy_groups
    t=y[3]; s=t.index('def _redundancy_groups_safe'); code=t[s:t.index('L.redundancy_groups = _redundancy_groups_safe')]
    ns=dict(np=np,_redundancy_groups_orig=orig); exec(code,ns); safe=ns['_redundancy_groups_safe']; rng=np.random.default_rng(56); same=0; part=0; crash=0; alike=0
    canon=lambda g:[sorted(np.flatnonzero(np.asarray(g)==v).tolist()) for v in dict.fromkeys(np.asarray(g).tolist())]
    for i in range(200):
        d=int(rng.integers(5,40)); Z=rng.normal(size=(300,d)); Z[:,1]=Z[:,0]+rng.normal(size=300)*.05; same+=np.array_equal(safe(Z,.9),orig(Z,.9))
        W=Z.copy(); W[:,2]=1.0; g=safe(W,.9); keep=[j for j in range(d) if j!=2]
        part+=int((g==g[2]).sum()==1 and sorted(canon(g[keep]))==sorted(canon(orig(W[:,keep],.9))))
        try: alike+=int(sorted(canon(orig(W,.9)))==sorted(canon(g)))
        except Exception: crash+=1
    b.check('1','without a constant feature the added function returns exactly the original groups (200 random tables)',same==200,200,same)
    b.check('1','with a constant feature it gives that feature its own group and leaves all others unchanged (200 tables)',part==200,200,part,f'original function on the same 200 tables with SciPy {__import__("scipy").__version__}: stops with an error in {crash}, gives the same groups in {alike}. In the first Colab run it stopped with an error at the first event with a constant feature')
    b.check('1','the change cannot have altered the ten finished events: on a constant feature the original code either stops or gives the same groups',crash+alike==200,200,crash+alike)

# ------------------------------------------------------------------ 2-3. ledger, directions, intervals
def capture(M):
    """Observes the unit vectors that the unmodified audit code compares; changes nothing."""
    X={}; f=M.compare_row
    def g(au,source,family,test,metric,unit,mine,orig,colmap=None,direction='pos',loo=''):
        X[(source,test,metric,unit,str(loo or ''))]=[F(v) for v in mine.get('_x',[])]; return f(au,source,family,test,metric,unit,mine,orig,colmap,direction,loo)
    M.compare_row=g; return X
def p_count(d):
    """Second implementation of the exact two-sided signed-rank p: integer counts over all sign patterns, doubled mid-ranks."""
    x=[v for v in d if v!=0]; n=len(x)
    if not n: return F(1)
    a=sorted(abs(v) for v in x); r={}; 
    for i,v in enumerate(a): r.setdefault(v,[]).append(i+1)
    r={v:min(q)+max(q) for v,q in r.items()}; c={0:1}
    for v in x:
        k=r[abs(v)]; e=dict(c)
        for s,m in c.items(): e[s+k]=e.get(s+k,0)+m
        c=e
    tot=sum(r[abs(v)] for v in x); w=sum(r[abs(v)] for v in x if v>0); lo=min(w,tot-w)
    return min(F(1),F(2*sum(m for s,m in c.items() if s<=lo),2**n))
def interval(d,al=F(1,20)):
    """(lo, hi, shape) of the shifts not rejected, by testing every Walsh average and every gap between them."""
    w=sorted({(d[i]+d[j])/2 for i in range(len(d)) for j in range(i,len(d))}); pts=[('gap',None,w[0],w[0]-1)]
    for i,v in enumerate(w):
        pts.append(('pt',v,v,v)); nx=w[i+1] if i+1<len(w) else None; pts.append(('gap',v,nx,(v+nx)/2 if nx is not None else v+1))
    acc=[p_count([v-q[3] for v in d])>=al for q in pts]
    if not any(acc): return None,None,'empty'
    runs=[]; cur=[]
    for q,ok in zip(pts,acc):
        if ok: cur.append(q)
        elif cur: runs.append(cur); cur=[]
    if cur: runs.append(cur)
    lo,hi=runs[0][0],runs[-1][-1]
    return (float('-inf') if lo[1] is None else lo[1]),(float('inf') if hi[2] is None else hi[2]),'+'.join('point' if len(r)==1 and r[0][0]=='pt' else 'interval' for r in runs)

def ledger(b,M,a,O):
    X=capture(M); au=M.Audit(a.results,Path(a.out)/'_work',verbose=False)
    M.ledger_34(au); M.ledger_51(au); M.ledger_52(au); M.ledger_53(au); M.ci_shape_report(au)
    raw=pd.read_csv(Path(a.results)/'54/54_raw.csv'); M.ledger_54(au,raw,'path 1'); h=M.Hits55.from_csv(Path(a.results)/'55'); M.ledger_55(au,h,'path 1')
    new=pd.DataFrame(au.ledger); old=pd.read_csv(O/'56_ledger.csv'); k=['source','family','test','metric','unit','leave_out']
    for d in(new,old): d['leave_out']=d.leave_out.fillna('').astype(str)
    old1=old[~old.source.str.contains('path 2')]; j=old1.merge(new,on=k,suffixes=('_o','_n'),how='outer',indicator=True)
    num=['new_mean','new_p','new_p_holm','new_hl','new_ci_lo','new_ci_hi','new_n_pos','new_n_neg','new_n_tie','new_holm_floor']; bad=0
    for c in num:
        u,v=pd.to_numeric(j[c+'_o'],errors='coerce').to_numpy(float),pd.to_numeric(j[c+'_n'],errors='coerce').to_numpy(float); eq=(np.abs(u-v)<=1e-12*np.maximum(1,np.abs(u)))|(np.isnan(u)&np.isnan(v))|(u==v); bad+=int((~eq).sum())
    ver=(j.new_verdict_o.fillna('')!=j.new_verdict_n.fillna('')).sum()
    b.check('2','the unmodified code of notebook 56, run again on hash-verified inputs, gives the original ledger',(j._merge=='both').all() and bad==0 and ver==0,f'{len(old1)} rows equal',f'{int((j._merge=="both").sum())} rows matched, {bad} values differ, {ver} verdicts differ','path 1 (saved tables); path 2 needs the private score vectors and is taken from the original run')
    return au,new,old,X

def tex_rows(tex):
    t=(Path(tex)/'tables/tab_fullledger.tex').read_text(); out={}
    for l in t.split('\n'):
        c=[x.strip() for x in l.rstrip('\\ ').split(' & ')]
        if len(c)>=9 and re.match(r'^(PB|RD|GAS|AT|NS|ND|XR|RA)',c[0]): out[(c[0],c[1].split(' ')[0])]=c
    return out
def directions(b,a,new,X,O):
    T=tex_rows(a.manuscript); rel=Path(a.repo)/'update_code/results/51-54_tables'; rows=[]
    for nb,exp in(('52','AT16'),('53','NS16')):
        raw=pd.read_csv(Path(a.results)/f'{nb}/{nb}_raw.csv'); h=np.rint(raw.nl_group_precision*10); ok=(np.abs(raw.nl_group_precision*10-h)<1e-9).all()
        b.check('3',f'{nb}: every NL-group precision in the raw file is a whole number of hits out of 10',ok,len(raw),int((np.abs(raw.nl_group_precision*10-h)<1e-9).sum()))
        D=pd.read_csv(Path(a.results)/f'{nb}/{nb}_direction_by_dataset.csv'); Cc=pd.read_csv(git_file(a.repo,f'update_code/results/51-54_tables/{nb}_direction_by_dataset_corrected.csv'))
        for r in D.itertuples():
            t=r.test.split(' ')[0]; x=X[(nb,t,'nl_group_precision','dataset','')]; pos,neg=sum(v>0 for v in x),sum(v<0 for v in x); tie=len(x)-pos-neg
            q=Cc[Cc.test==r.test].iloc[0]; L=new[(new.source==nb)&(new.test==t)&(new.metric=='nl_group_precision')&(new.unit=='dataset')&(new.leave_out=='')].iloc[0]; m=T[(exp,t)][2]
            rows.append(dict(notebook=nb,test=t,listed_in_56=(nb,t) in TEN,original_file=f'{r.datasets_predicted_direction}/{r.datasets_opposite}',exact_plus=pos,exact_tie=tie,exact_minus=neg,
                original_equals_exact=(r.datasets_predicted_direction,r.datasets_opposite)==(pos,neg),released_corrected=f'{q.datasets_positive}/{q.datasets_tied}/{q.datasets_negative}',released_ok=(q.datasets_positive,q.datasets_tied,q.datasets_negative)==(pos,tie,neg),
                ledger_ok=(int(L.new_n_pos),int(L.new_n_tie),int(L.new_n_neg))==(pos,tie,neg),manuscript=m,manuscript_ok=m==f'{pos}/{len(x)}'))
    R=pd.DataFrame(rows); ten=R[R.listed_in_56]
    b.check('3','the ten listed counts are wrong in the original side files, exactly as notebook 56 reported',len(ten)==10 and not ten.original_equals_exact.any(),10,int((~ten.original_equals_exact).sum()))
    b.check('3','all other direction counts in those files are right (no eleventh error)',R[~R.listed_in_56].original_equals_exact.all(),int((~R.listed_in_56).sum()),int(R[~R.listed_in_56].original_equals_exact.sum()))
    b.check('3','the released corrected files equal the exact counts, ties included',R.released_ok.all(),len(R),int(R.released_ok.sum()))
    b.check('3','the ledger counts equal the exact counts',R.ledger_ok.all(),len(R),int(R.ledger_ok.sum()))
    b.check('3','the counts printed in the manuscript ledger equal the exact counts',R.manuscript_ok.all(),len(R),int(R.manuscript_ok.sum()))
    return R
def git_file(repo,p): return io.BytesIO(git(repo,'show',f'origin/main:{p}'))

def intervals(b,a,au,new,X,O):
    S=pd.DataFrame(au.ci_shape); So=pd.read_csv(O/'56_ci_shape.csv'); b.check('4','interval shapes equal the original 56_ci_shape.csv',(S.new_ci_shape.fillna('').tolist()==So.new_ci_shape.fillna('').tolist()),len(So),len(S))
    L=new[(new.leave_out=='')&(new.source.str.startswith('34 ledger')|new.source.isin(['51','52','53','54 (path 1)']))]; rows=[]
    flag=lambda r:str(r.new_ci_contiguous)=='False' or (r.new_p<.05 and (r.new_ci_lo==0 or r.new_ci_hi==0))
    for r in L.itertuples():
        x=X[(r.source,r.test,r.metric,r.unit,'')]
        if len(x)>20 and not (flag(r) and len(x)<=60): continue
        lo,hi,sh=interval(x); p=p_count(x); f=lambda v:np.nan if v is None else float(v)
        eq=lambda u,v:(np.isnan(u) and np.isnan(v)) or u==v or abs(u-v)<1e-12
        rows.append(dict(source=r.source,test=r.test,metric=r.metric,unit=r.unit,n=len(x),p=float(p),lo=f(lo),hi=f(hi),hi_fraction=str(hi),shape=sh,agrees=eq(f(lo),float(r.new_ci_lo)) and eq(f(hi),float(r.new_ci_hi)) and abs(float(p)-r.new_p)<1e-12 and (sh==r.new_ci_shape)))
    R=pd.DataFrame(rows); b.check('4','a second, separately written implementation gives the same p, interval ends and shape',R.agrees.all(),len(R),int(R.agrees.sum()),'every test with at most 20 units, plus every flagged test with at most 60')
    q=R[(R.source=='34 ledger (33)')&(R.test=='P2')&(R.metric=='nl_group_precision')&(R.unit=='dataset (pre-registered)')].iloc[0]
    b.check('4','notebook 33, P2: the upper end of the interval is 3/32 = 0.09375 and the interval is contiguous',q.hi_fraction=='3/32' and q['shape']=='interval','3/32, interval',f'{q.hi_fraction} = {q.hi}, {q["shape"]}; lower end {q.lo:.6f}; p {q.p:.6f}')
    G=new[new.source.str.startswith('34 ledger')]; nc=int((G.new_ci_contiguous.astype(str)=='False').sum()); z=G[(G.new_p<.05)&((G.new_ci_lo==0)|(G.new_ci_hi==0))]; viol=[f'{r.source[11:-1]} {r.test} {r.metric}' for r in z.itertuples()]
    allt=' '.join((Path(a.manuscript)/f).read_text() for f in('sec_methods.tex','sec_planted.tex','sec_appendix.tex')); sp=re.sub(r'\s+',' ',allt)
    b.check('4','manuscript: "7 of the 292 pre-registered tests" are not contiguous',nc==7 and 'in 7 of the 292 pre-registered tests' in sp and 'In seven tests the accepted set is not contiguous' in sp,'7, both places',nc)
    b.check('4','manuscript: 288 of the 292 intervals exclude zero exactly when p < 0.05, and the four exceptions are named',len(z)==4 and 'in 288 of these tests the interval excludes zero' in sp and 'A7 of PB6 and B1 of GAS under strict precision, and C4 and C1-xgb of RD3' in sp,4,'; '.join(viol))
    N=new[(new.source.isin(['51','54 (path 1)'])&new.unit.isin(['dataset (primary)','dataset+family'])&new.metric.isin(['precision','strict'])&(new.leave_out==''))|((new.source=='55 (path 1)')&new.metric.str.startswith(('primary','exploratory')))]
    ok=((N.new_ci_contiguous.astype(str)!='False')&(((N.new_ci_lo>0)|(N.new_ci_hi<0))==(N.new_p<.05))).all(); b.check('4','manuscript: the tests of ND15, XR9 and RA16 have contiguous intervals that exclude zero exactly when p < 0.05',ok and len(N)==32,32,len(N))
    T=tex_rows(a.manuscript); t4=(Path(a.manuscript)/'tables/tab_ledger.tex').read_text(); b.check('4','manuscript: P2 of PB16 is printed as [0.008, 0.094] in the text and [+0.01, +0.09] in both tables','[0.008, 0.094]' in sp and T[('PB16','P2')][4]=='$[+0.01, +0.09]$' and re.search(r'PB16 & P2 .*\$\[\+0\.01, \+0\.09\]\$',t4) is not None)
    b.check('4','manuscript: the old interval [0.008, 0.096] appears only where the correction is explained',len(re.findall(r'0\.008, ?0\.096',sp))==1 and 'instead of $[0.008,0.096]$' in sp,1,len(re.findall(r'0\.008, ?0\.096',sp)))
    return R

# ------------------------------------------------------------------ 5. FSL-Net
def fslnet(b,M,a,au):
    au.fslnet_doc=HERE/'fslnet_training_documentation.csv'; n=len(au.checks); M.fslnet_section(au); r=au.checks[n]
    b.check('5','the check of notebook 56 for the FSL-Net documentation table passes with the unmodified code',r['status']=='pass','table present','table present' if r['status']=='pass' else r['observed'],"the original check has one fixed text for this field ('missing'), so its status is used here")
    d=pd.read_csv(HERE/'fslnet_training_documentation.csv'); b.check('5','every row of the documentation table names its source and location',d[['source','location','status']].notna().all().all(),len(d),len(d))
    o=pd.read_csv(HERE/'fslnet_dataset_overlap.csv'); r=pd.read_csv(Path(a.results)/'33/33_raw.csv'); nm={'UNSW-NB15':'unsw_nb15','CICIDS2017':'cicids2017','CSE-CIC-IDS2018':'cse_cic_ids2018'}
    rows=[]
    for met in('precision','nl_group_precision'):
        for fam in('dep','cov'):
            q=r[r.arm.str.startswith(fam)]; g=lambda m:q[q.method==m].groupby('dataset')[met].mean()
            for base in('ks','cond_ks','domain_shap'):
                v=(g('fslnet')-g(base)).round(10); i=v.index.isin(nm.values())
                rows.append(dict(score=met,drift=fam,comparison=f'FSL-Net minus {base}',other_n=int((~i).sum()),other_mean=v[~i].mean(),other_positive=int((v[~i]>0).sum()),intrusion_n=int(i.sum()),intrusion_mean=v[i].mean(),intrusion_positive=int((v[i]>0).sum())))
    return pd.DataFrame(rows)

# ------------------------------------------------------------------ 6. claims register
def register(b,M,a,au,new):
    import evidence56b,claims56b
    e=evidence56b.Ev(a.results,new,a.repo); R=claims56b.build(e,a.manuscript); R.insert(1,'stage',a.stage)
    n=lambda s:int(R.decision.str.startswith(s).sum())
    b.check('6','every number in the manuscript text is in the register',n('UNREG')==0,len(R),len(R)-n('UNREG'))
    d=R[R.decision=='printed value differs']; b.check('6','every recomputed number in the text is supported as printed',d.empty,0,len(d),'; '.join(f'{x.claim_id} {x.location}: printed {x.printed}, recomputed {x.recomputed}' for x in d.itertuples()))
    # tables
    with tempfile.TemporaryDirectory() as t:
        t=Path(t); (t/'r').mkdir(); 
        run=lambda *c:subprocess.run([sys.executable,*map(str,c)],capture_output=True,text=True)
        r1=run(Path(a.manuscript)/'make_tables.py',Path(a.results)/'34',t/'r'); led=t/'56_ledger.csv'; new.to_csv(led,index=False); r2=run(Path(a.manuscript)/'make_tables_followups.py',led,t/'r')
        diff=[]
        strip=lambda s:re.sub(r'\\caption\{.*?\}\\?\\?\s*(?=\\label|\n\\toprule|\\toprule)','',s,flags=re.S)
        body=lambda s:[l for l in s.split('\n') if ' & ' in l or 'midrule' in l]
        for p in sorted((Path(a.manuscript)/'tables').glob('*.tex')):
            q=t/'r'/p.name
            if not q.exists() or body(q.read_text())!=body(p.read_text()): diff.append(p.name)
        b.check('6','all 16 table files regenerate from the result files with identical rows',not diff and r1.returncode==0 and r2.returncode==0,16,f'{16-len(diff)} identical',('differ: '+', '.join(diff)+' '+(r1.stderr+r2.stderr)[-300:]) if diff else '')
    inl=inline_tables(e,a.manuscript); bad=inl[~inl.ok]; b.check('6','every number in the four tables written inside the text files is supported',bad.empty,len(inl),int(inl.ok.sum()),'; '.join(f'{x.table} {x.cell}: {x.printed} vs {x.recomputed}' for x in bad.itertuples()))
    # the register in notebook 56's own format, through its unmodified claims() function
    q=R[R.kind=='ledger']; keep=[]
    for x in q.itertuples():
        if x.printed.startswith('-') and not x.evidence.startswith('-') or not x.evidence.startswith('-'):
            pr=x.printed; 
            if ' of ' in pr: pr,dec=pr.split(' of ')[0],0
            elif 'e' in pr: m,ex=pr.split('e'); dec=(len(m.split('.')[1]) if '.' in m else 0)-int(ex); pr=f'{float(pr):.{dec}f}'
            else: dec=len(pr.split('.')[1])
            keep.append(dict(claim_id=x.claim_id,location=x.location,printed=pr,decimals=dec,evidence_kind='ledger',source=x.ledger_source,test=x.ledger_test,metric=x.ledger_metric,unit=x.ledger_unit,field=x.ledger_field))
    f=Path(a.out)/'56B_claims_register_format56.csv'; K=pd.DataFrame(keep); K.to_csv(f,index=False); m0=len(au.checks); M.claims(au,f); flagged=au.checks[m0:]; tie=set(R[R.decision.str.contains('tie')].claim_id)
    fl=[c for c in flagged if not any(t in c['item'] for t in tie)]
    b.check('6','the register passes the unmodified claims function of notebook 56, apart from exact rounding ties',not fl,0,len(fl),f'{len(K)} ledger claims read; {len(flagged)-len(fl)} flagged only because the value lies exactly between two printed digits')
    return R,inl

def inline_tables(e,tex):
    """tab:leads, tab:prev, tab:refacc (values) and tab:nd15data (d and K)."""
    out=[]; num=lambda s:float(s.replace('$','').replace('{','').replace('}',''))
    def add(t,cell,pr,v,dec): out.append(dict(table=t,cell=cell,printed=pr,recomputed=v,ok=abs(num(pr)-v)<=.5*10**-dec+1e-9))
    get=lambda f,l:(lambda s:s[s.index('\\label{'+l+'}'):])((Path(tex)/f).read_text()); rows=lambda s:[[c.strip() for c in r.strip().rstrip('\\').strip().split(' & ')] for r in s[:s.index('\\end{table}')].split('\n') if r.count(' & ')>=3]
    st=e.csv('54/54_stability.csv'); sh=lambda r:float(st[(st.measure=='split_half')&(st.reference==r)].overlap.mean())
    key={'Wasserstein $\\RW$':'W','SHAP, same model':'own','SHAP, other tree model':'other','Permutation, same model':'PIown','Permutation, other tree model':'PIother','Conditional KS':'COND'}; half={'W':['R_W'],'own':['R_SHAP_rf','R_SHAP_xgb'],'other':['R_SHAP_xgb','R_SHAP_rf'],'PIown':['R_PI_rf','R_PI_xgb'],'PIother':['R_PI_xgb','R_PI_rf']}
    nb='54'
    for r in rows(get('sec_realdrift.tex','tab:leads'))[1:]:
        if r[0].startswith('Random'):
            ch=float(e.csv('54/54_raw.csv').groupby(['dataset','family']).chance.mean().mean()) if nb=='54' else float(e.csv('51/51_raw.csv').groupby('dataset').chance.mean().mean())
            for i in(2,3): add('tab:leads',f'{nb} random',r[i],ch,3)
            add('tab:leads',f'{nb} random gap',r[6],-float(e.lead(nb,'W').mean()),3); nb='51'; continue
        k=key[r[0]]; 
        if nb=='54':
            for v,q in zip(r[1].split(' / '),half[k]): add('tab:leads',f'54 {k} split-half',v,sh(q),2)
        add('tab:leads',f'{nb} {k} domain-SHAP',r[2],float(e._lv(nb,k,'domain_shap').mean()),3); add('tab:leads',f'{nb} {k} KS',r[3],float(e._lv(nb,k,'ks').mean()),3); L=e.lead(nb,k); add('tab:leads',f'{nb} {k} lead',r[4],float(L.mean()),3)
        out.append(dict(table='tab:leads',cell=f'{nb} {k} count',printed=r[5],recomputed='%d/%d'%e.pos(L),ok=r[5]=='%d/%d'%e.pos(L)))
        if k!='W': add('tab:leads',f'{nb} {k} gap',r[6],float(e.gap(nb,k).mean()),3); add('tab:leads',f'{nb} {k} reversals',r[7],e.rev(nb,k)[0],0)
    for r in rows(get('sec_planted.tex','tab:prev')):
        if r[0] not in('PB16','NS16'): continue
        n={'PB16':'33','NS16':'53'}[r[0]]; m={'RF':['rf'],'XGBoost':['xgb'],'tree average':['rf','xgb']}[r[2]]; q=float(r[1])
        for i,met in((3,'nl_group_precision'),(5,'precision')):
            v=e.prev(n,q,m,met); add('tab:prev',f'{r[0]} {q} {r[2]} {met}',r[i],float(v.mean()),3); c=f'{int((v>0).sum())}/{int((v==0).sum())}/{int((v<0).sum())}'; out.append(dict(table='tab:prev',cell=f'{r[0]} {q} {r[2]} {met} count',printed=r[i+1],recomputed=c,ok=c==r[i+1]))
        add('tab:prev',f'{r[0]} {q} {r[2]} accuracy',r[7],e.acc(n,q,m),2)
    S=e.csv('55/55_stability.csv').copy(); S['fam']=S.arm.str[:3]; a1={'Wasserstein $\\RW$':'R_W','Conditional KS':'R_COND','SHAP, random forest':'R_SHAP_rf','SHAP, XGBoost':'R_SHAP_xgb','Permutation, random forest':'R_PI_rf','Permutation, XGBoost':'R_PI_xgb'}; a2={'Wasserstein $\\RW$':'W','SHAP, own':'own','SHAP, other':'other','Permutation, own':'PIown','Permutation, other':'PIother','Conditional KS':'COND'}; part=0
    for r in rows(get('sec_planted.tex','tab:refacc')):
        if r[0]=='Verdicts': part=1; continue
        if r[0]=='Reference' or not r[0]: continue
        for i,f in((1,'cov'),(3,'dep')):
            if not part: add('tab:refacc',f'{r[0]} {f}',r[i],e.rec(f,a1[r[0]]),2); add('tab:refacc',f'{r[0]} {f} split-half',r[i+1],float(S[(S.fam==f)&(S.reference==a1[r[0]])].overlap_hits.mean()/10),2)
            elif r[0]=='Constant rule': c,w=r[i].split(' / '); add('tab:refacc',f'constant {f}',c,e.const(f),2); add('tab:refacc',f'constant {f} wrong',w,1-e.const(f),2)
            else: c,w=r[i].split(' / '); add('tab:refacc',f'{r[0]} {f} correct',c,e.win(f,a2[r[0]],'corr'),2); add('tab:refacc',f'{r[0]} {f} wrong',w,e.win(f,a2[r[0]],'wrong'),2); add('tab:refacc',f'{r[0]} {f} tie',r[i+1],e.win(f,a2[r[0]],'tie'),2)
    raw=e.csv('51/51_raw.csv').groupby('dataset')[['d','K']].first(); want=sorted(map(tuple,raw.astype(int).to_numpy().tolist())); got=sorted((int(r[-2]),int(r[-1])) for r in rows(get('sec_appendix.tex','tab:nd15data')) if r[-1].isdigit()); out.append(dict(table='tab:nd15data',cell='d and K of the 15 datasets',printed=str(got),recomputed=str(want),ok=got==want))
    return pd.DataFrame(out)

# ------------------------------------------------------------------ 7. dispositions and report
def dispositions(O,b,R,V,stage):
    C=pd.read_csv(O/'56_checks.csv'); N=C[C.decision!='PASS'].reset_index(drop=True); ok=lambda s:all(r['result']=='PASS' for r in b.rows if r['section']==s); out=[]
    for i,r in N.iterrows():
        t=r['item']
        if '51_natural_drift' in t: d,w=('RESOLVED','Wrong file, not wrong code. Notebook 56 compares by file name, and 51_natural_drift.ipynb on Drive is the first run, which stopped at event 11. It equals the notebook committed at that time. The run that finished, 51_natural_drift_resume.ipynb, equals the committed notebook in all 11 code cells. No result changes.') if ok('1') else ('OPEN','see section 1')
        elif 'direction file counts' in t: d,w=('CORRECTED','The side file counted an exact tie as a win or a loss. The released corrected file, the ledger and the manuscript give the exact count. No test used the side file.') if ok('3') else ('OPEN','see section 3')
        elif 'non-contiguous' in t: d,w=('CORRECTED','The manuscript now says 7 of the 292, in both places.') if ok('4') else ('OPEN','see section 4')
        elif 'excludes zero' in t: d,w=('CORRECTED','The manuscript now says 288 of the 292 and names the four exceptions.') if ok('4') else ('OPEN','see section 4')
        elif 'ledger row 33 P2' in t: d,w=('CORRECTED','Upper end 3/32 = 0.09375, confirmed by two implementations. The analysis had rounded differences to 1e-10, which broke an exact tie. p, Holm p and the verdict are unchanged.') if ok('4') else ('OPEN','see section 4')
        elif 'FSL-Net' in t: d,w=('SUPPLIED, LIMITATION REMAINS',"The table is written from the published paper and the released code. FSL-Net's authors do not publish the list of their 1,032 OpenML training datasets, so overlap with at least 14 of the 16 PB16 datasets cannot be excluded.") if ok('5') else ('OPEN','see section 5')
        elif 'claims register' in t: d,w=(f'SUPPLIED FOR STAGE {stage}','The register covers every number in the text, the four inline tables and all 16 table files. It must be rebuilt after notebooks 57 and 58.')
        else: d,w='OPEN','no disposition written'
        out.append(dict(no=i+1,original_section=r['section'],original_item=t,original_decision=r['decision'],disposition_56B=d,explanation=w))
    return pd.DataFrame(out)

def main():
    ap=argparse.ArgumentParser(); [ap.add_argument('--'+k,required=True) for k in('results','original-run','notebooks','repo','manuscript','out')]; ap.add_argument('--stage',default='after-55'); ap.add_argument('--first-pass',default=''); a=ap.parse_args(); a.original_run=Path(a.original_run)
    O=a.original_run; out=Path(a.out); t0=datetime.datetime.now(datetime.timezone.utc); assert out.resolve()!=O.resolve() and O.resolve() not in out.resolve().parents; out.mkdir(parents=True,exist_ok=True)
    b=B(); before={p.name:sha(p) for p in sorted(O.iterdir()) if p.is_file()}; meta=json.load(open(O/'56_run_meta.json'))
    with tempfile.TemporaryDirectory() as tmp:
        code=Path(tmp)/'audit'; code.mkdir()
        for f in('audit56.py','audit56_lib.py','test_audit56.py'): (code/f).write_bytes(git(a.repo,'show',f'{PIN}:update_code/{f}'))
        sys.path[:0]=[str(code),str(HERE)]; import audit56 as M
        b.check('0','the audit code is the one of the original run (SHA-256)',M.code_hash()==meta['code_sha256'],meta['code_sha256'][:16],M.code_hash()[:16])
        mf=dict(pd.read_csv(O/'56_manifest.csv')[['file','sha256']].itertuples(index=False)); have={str(p.relative_to(a.results)):sha(p) for p in Path(a.results).rglob('*') if p.is_file()}; both=[k for k in have if k in mf]; wrong=[k for k in both if have[k]!=mf[k]]
        b.check('0','every input file that notebook 56 hashed is byte-identical here',not wrong,len(both),len(both)-len(wrong),f'{len(mf)-len(both)} files of the original manifest are private archives or not needed here')
        r=subprocess.run([sys.executable,'test_audit56.py'],cwd=code,capture_output=True,text=True); b.check('0','the engine tests of notebook 56 pass',r.returncode==0 and 'all engine tests passed' in r.stdout,'pass',r.stdout.strip().split('\n')[-1])
        print('1 notebook 51'); notebook51(b,M,a,tmp)
        print('2 ledger'); au,new,old,X=ledger(b,M,a,O)
        print('3 directions'); D=directions(b,a,new,X,O); print('4 intervals'); I=intervals(b,a,au,new,X,O); print('5 FSL-Net'); Fs=fslnet(b,M,a,au); print('6 claims'); R,inl=register(b,M,a,au,new)
    after={p.name:sha(p) for p in sorted(O.iterdir()) if p.is_file()}; b.check('0','the original run folder is unchanged (every file hashed before and after)',before==after,len(before),sum(after.get(k)==v for k,v in before.items()))
    shutil.rmtree(out/'_work',ignore_errors=True)
    V=pd.DataFrame(b.rows).sort_values('section',kind='stable').reset_index(drop=True); P=dispositions(O,b,R,V,a.stage)
    pd.DataFrame([dict(file=k,sha256=v) for k,v in before.items()]).to_csv(out/'56B_original_run_sha256.csv',index=False)
    for n,d in(('56B_checks',V),('56B_dispositions',P),('56B_direction_counts',D),('56B_intervals',I),('56B_fslnet_by_source',Fs),('56B_claims_register',R),('56B_claims_inline_tables',inl)): d.to_csv(out/f'{n}.csv',index=False)
    for f in('fslnet_training_documentation.csv','fslnet_dataset_overlap.csv'): shutil.copy(HERE/f,out/f'56B_{f}')
    dc=R.decision.value_counts().to_dict(); np_=V[V.result!='PASS']
    m=dict(run=f'{t0:%Y-%m-%dT%H:%M:%SZ}',stage=a.stage,corrects=O.name,audit_code=PIN,manuscript_sha256=hashlib.sha256(b''.join(p.read_bytes() for p in sorted(Path(a.manuscript).rglob('*.tex')))).hexdigest(),code_sha256={p.name:sha(p) for p in sorted(HERE.glob('*.py'))},python=sys.version.split()[0],numpy=np.__version__,pandas=pd.__version__,checks=len(V),passed=int((V.result=='PASS').sum())); json.dump(m,open(out/'56B_run_meta.json','w'),indent=1)
    esc=lambda s:str(s).replace('|','\\|')
    T=['# RESULTS_56B: dated correction to the audit of notebook 56 (Paper 1)','',f'Run {m["run"]}; stage: {a.stage}. Corrects run `{O.name}`, which is left unchanged.','',f'**{m["passed"]} of {m["checks"]} checks passed.** Audit code of notebook 56 used unchanged at commit {PIN[:7]}; no rule was edited.','',
       '## What happened to the 16 findings of notebook 56','','| # | Original finding | Original decision | Disposition | Explanation |','|---|---|---|---|---|']+[f'| {r.no} | {esc(r.original_item)[:150]} | {r.original_decision} | {r.disposition_56B} | {esc(r.explanation)} |' for r in P.itertuples()]+['',
       '## Checks that did not pass','']+([f'- [{r.section}] {r.item}: expected {r.expected}, observed {r.observed}. {r.note}' for r in np_.itertuples()] or ['- none'])+['','## Checks by section','','| Section | Checks | Passed |','|---|---|---|']+[f'| {n} | {int((V.section==s).sum())} | {int(((V.section==s)&(V.result=="PASS")).sum())} |' for s,n in(('0','0 Original run preserved, same code and inputs'),('1','1 Notebook 51, both files'),('2','2 Ledger recomputed'),('3','3 Direction counts'),('4','4 Confidence intervals'),('5','5 FSL-Net documentation'),('6','6 Claims register'))]+['',
       '## Claims register','',f'{len(R)} numbers in the text and {len(inl)} in the four inline tables.','','| Decision | Numbers in the text |','|---|---|']+[f'| {k} | {v} |' for k,v in dc.items()]+['']
    if a.first_pass:
        Q=pd.read_csv(Path(a.first_pass)/'56B_claims_register.csv'); q=Q[Q.decision=='printed value differs']; pd.read_csv(Path(a.first_pass)/'56B_checks.csv').to_csv(out/'56B_first_pass_checks.csv',index=False)
        fc=pd.read_csv(Path(a.first_pass)/'56B_checks.csv'); ff=fc[fc.result!='PASS']
        T+=['## First pass, before any correction','',f'On the manuscript as it stood before this run, {int((fc.result=="PASS").sum())} of {len(fc)} checks passed. The two that did not:','',
            '1. **Numbers in the text supported as printed.** Two were not. Both were real errors in the manuscript and are corrected there (next table).',
            '2. **Old interval [0.008, 0.096] only where the correction is explained.** The manuscript was right and this check, written for 56B, was wrong: it counted every "0.096" in the file, including two unrelated values of +0.096. It now looks for the interval itself. It is not a check of notebook 56.','',
            'The first-pass results are kept in `56B_first_pass_checks.csv`.',''] if len(ff)==2 else ['## First pass, before any correction','']+[f'- [{r.section}] {r.item}: expected {r.expected}, observed {r.observed}' for r in ff.itertuples()]+['']
        T+=['## Correction to the first release of 56B (30 December 2026)','',
            "The first release said that 13 of PB16's 16 datasets have a copy on OpenML, and that none was found for the three intrusion-detection datasets. That was wrong. CIC-IDS-2017 is on OpenML (ID 45277), and a second search reports a copy of UNSW-NB15, whose ID was not confirmed here. The count is therefore given as at least 14. The manuscript also compared FSL-Net's lead on the 13 tables with its lead on the three intrusion-detection datasets. That comparison no longer separates tables that are on OpenML from tables that are not, so it was removed. `56B_fslnet_by_source.csv` is kept as a plain split between the intrusion-detection datasets and the others. No test or conclusion used it.",'']
        T+=['## Errors the register found in the manuscript, now corrected','','| Where | Printed | Recomputed | Now |','|---|---|---|---|']
        for x in q.itertuples(): now=R[(R.location==x.location)&(R.evidence==x.evidence)]; T.append(f'| {x.location} | {x.printed} | {float(x.recomputed):.4f} | {now.printed.iloc[0] if len(now) else "reworded"} |')
        T.append('')
    npriv=int(R.decision.str.startswith('not recomputable').sum()); ndoc=int(R.decision.str.startswith('documented').sum()); tie=int(R.decision.str.contains('tie').sum())
    T+=['## What remains open, and why','',
        "1. **FSL-Net's training list is not published.** Overlap with at least 14 of PB16's 16 datasets and with nine ND15 tables cannot be excluded. This cannot be fixed from here; the manuscript states it as a limitation.",
        f'2. **{npriv} numbers in the text need the private score vectors of notebook 54** (the check without the time-to-live features). They were checked on 29 December 2026 with check_unsw.py and are not recomputed here.',
        f'3. **{ndoc} numbers are documented but not recomputed**: power and error-rate simulations, implementation settings, and values printed by the original notebooks before the exact tests.',
        '4. **Checks that need private files are taken from the original run**: score vectors (path 2), row indices, and the value replay of notebook 55. Notebook 56 passed all of them; 56B does not repeat them.',
        f'5. **{tie} printed numbers lie exactly between two roundings** (for example 0.1125 printed as 0.113). Both roundings are correct; listed in the register.',
        '6. **The register is for this stage only.** Notebooks 57 and 58 will change the manuscript, so the register must be extended and this notebook run again.','']
    (out/'RESULTS_56B.md').write_text('\n'.join(T)); print('\n'.join(T[:6])); print(V.result.value_counts().to_string()); print(dc)
if __name__=='__main__': main()
