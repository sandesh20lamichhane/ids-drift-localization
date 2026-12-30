"""Named evidence functions used by register56b.py, and the builder of the claims register."""
import re, math
import numpy as np, pandas as pd
import tokens56b, register56b

TR=['rf','xgb']; AL=['rf','xgb','mlp']; IDS=['cicids2017','cse_cic_ids2018','unsw_nb15']
T54={'W':'W','own':'own','other':'other','PIother':'PIother','PIown':'PIown','COND':'COND'}

def fn(e, name):
    a=name.split(); h=a[0]
    M={'g':'group_precision'}
    if h in('rev31B','rev51'): return e.rev(h[3:],'own',M.get(a[1],'precision') if len(a)>1 else 'precision')
    if h=='rec': return e.rec(a[1],a[2])
    if h=='win': return e.win(a[1],a[2],a[3],a[4] if len(a)>4 else None)
    if h=='const': return e.const(a[1])
    if h=='miss': return 1-e.rec('dep','R_SHAP_rf')
    if h=='chance55': return float(e.csv('55/55_negative_control.csv').query("kind=='reference (tested)'").mean_chance_c_r.mean())
    if h=='oo':
        d=e.ownother(a[1]); return float(d.mean()) if a[2]=='d' else e.p(d)
    if h=='lead': return float(e.lead(a[1],a[2],M.get(a[3],'precision') if len(a)>3 else 'precision').mean())
    if h=='leadpos': return e.pos(e.lead(a[1],a[2]))
    if h=='leadp': return e.p(e.lead(a[1],a[2]))
    if h=='gap': return float(e.gap(a[1],a[2]).mean())
    if h=='lv': return float(e._lv(a[1],a[2],a[3]).mean())
    if h=='ksrise': return e.pos((e._lv(a[1],'own','ks')-e._lv(a[1],'W','ks')).round(10))
    if h=='famgap': return float(e.gap('31B','own')[(a[1],a[2])])
    if h=='dsgap': return float(e.gap('31B','own',M.get(a[2],'precision') if len(a)>2 else 'precision')[a[1]].mean())
    if h=='nounsw':
        g=e.gap('54',a[1]); return float(g[g.index.get_level_values(0)!='unsw_nb15'].mean())
    if h=='gap9':
        g=lambda nb:(lambda v:float(v[v.index.get_level_values(1)!='Portscan'].mean()))(e.gap(nb,'own'))
        return max(abs(g(n)-float(e.gap('31B','own').mean())) for n in('30','31')) if a[1]=='change' else g(a[1])
    if h=='rd2':
        r=e.csv('31_disjoint_raw.csv'); r=r[r.family!='Portscan']; u=['dataset','family']; w=r[r.reference=='R_W']; g=lambda m,s=None:(w[w.method==m] if s is None else w[(w.method==m)&w.model.isin(s)]).groupby(u).precision.mean()
        keep=lambda x:x[x.index.get_level_values(1)!='Portscan']
        ps=[e.p(keep(e.lead('31','own'))),e.p(keep(e.lead('31','W'))),e.p(keep(e.gap('31','own'))),e.p((g('fslnet')-g('ks')).round(10)),e.p((g('dual',AL)-g('domain_shap',AL)).round(10)),e.p((g('ks')-g('expl_shift',AL)).round(10))]
        o=np.argsort(ps); run=0; adj=[0]*6
        for i,j in enumerate(o): run=max(run,min(1,(6-i)*ps[j])); adj[j]=run
        return adj[1]
    if h=='rw4000':
        c=e.csv('31B_rerun/31B_rw_convergence.csv'); g=c[(c.anchor_n==4000)&(c.largest_n>4000)].groupby(['dataset','family','p']).top10_overlap.mean().round(10); return float(g.mean()) if a[1]=='mean' else (int((g<.8).sum()),len(g))
    if h=='rwfull':
        c=e.csv('31B_rerun/31B_rw_convergence.csv'); g=c[c.anchor_n==c.largest_n].groupby(['dataset','family','p']).top10_overlap.mean().round(10); return float(g.mean()) if a[1]=='mean' else (int((g<.8).sum()),len(g))
    if h=='gas':
        c=e.csv('32/32B_rw_convergence.csv'); g=c[c.anchor_n==c.largest_n].groupby('post_batch').top10_overlap.mean(); return float(g.min() if a[1]=='min' else g.max())
    if h=='lodo51':
        d=e.csv('51/51_leave_one_dataset_out.csv'); d=d[d.test.str.startswith('N1')].delta; return float(d.min() if a[1]=='min' else d.max())
    if h=='nd':
        d=e.csv('51/51_reference_sizes.csv'); return (int((d.n_ref<4000).sum()),len(d))
    if h=='stab':
        d=e.csv('54/54_stability.csv'); return float(d[(d.measure=='split_half')&(d.reference==a[1])].overlap.mean())
    if h=='chance54': return float(e.csv('54/54_raw.csv').groupby(['dataset','family']).chance.mean().mean())
    if h=='noncontiguous':
        L=e.L[e.L.source.str.startswith('34 ledger')]; return (int((L.new_ci_contiguous.astype(str)=='False').sum()),len(L))
    if h in('pl33','pl52'):
        met='twin_aware' if a[3]=='twin' else a[3]
        if met=='twin_aware': return float(e.t34('34_planted_methods_33',drift={'cov':'covariate','dep':'dependency'}[a[1]],method=a[2],models='label-free').twin_aware)
        return float(e.pl(h[2:],a[1],a[2],met).mean())
    if h=='chance33': return float(e.csv('34/34_chance_by_dataset.csv').strict.mean())
    if h=='pm':
        d=e.csv('34/34_per_model_33.csv'); r=d[(d.test==a[1])&(d.metric=='nl_group_precision')].iloc[0]; return {'d':float(r.delta),'of':(int(r.n_pos),int(r.n_units)),'p':float(r.p_exact)}[a[2]]
    if h=='prev': return float(e.prev(a[1],float(a[2]),[a[3]]).mean())
    if h=='prevneg': 
        v=e.prev('33',.5,['rf'],'precision'); return (int((v<0).sum()),len(v))
    if h=='acc': return e.acc(a[1],float(a[2]),TR)
    if h=='pair':
        d=e.csv('34/34_dependency_pairs_33.csv'); r=d[(d.focal=='fslnet')&(d['ref']=='cond_ks')&(d.metric==a[1])].iloc[0]
        return {'d':float(r.delta),'nz':(int(r.n_pos),int(r.n_nonzero)),'of':(int(r.n_pos),int(r.n_units)),'h':float(r.p_holm_exact_within_metric),'p':float(r.p_exact)}[a[2]]
    if h=='lodo33':
        r=e.t34('34_lodo_33_summary',metric='nl_group_precision',test=a[1]); return (int(r.runs_significant),int(r.runs))
    if h=='P2':
        if a[1]=='old': return float(e.csv('34/34_ledger.csv').query("notebook=='33' and test=='P2' and metric=='nl_group_precision' and unit=='dataset (pre-registered)'").ci_hi.iloc[0])
        v=lambda m:(e.pl('33','dep','domain_shap','nl_group_precision',m)-e.pl('33','dep','ks','nl_group_precision')).round(10)
        if a[1]=='dz': x=v(AL); return float(x.mean()/x.std())
        return float(v(TR).mean()) if a[2]=='d' else e.p(v(TR))
    if h=='cons':
        r=e.t34('34_consistency_planted',test_33=a[1]); return float(r['mean_'+a[2]])
    if h=='con':
        v=[float(e.pl('33','con',m).mean()) for m in('ks','cond_ks','fslnet')]; return min(v) if a[2]=='min' else max(v)
    if h=='U46':
        v=[e.led('53',t,'d') for t in('U4','U5','U6')]; return min(v) if a[1]=='min' else max(v)
    if h=='agree':
        d=e.csv('52/52_agreement.csv'); pr={'ig':('mlp','domain_shap','ig'),'trees':('xgb','domain_shap','tree_shap_interventional')}[a[1]]
        d=d[(d.model==pr[0])&(((d.method_a==pr[1])&(d.method_b==pr[2]))|((d.method_a==pr[2])&(d.method_b==pr[1])))]
        return float(d.spearman.mean())
    if h=='ig': return float((e.pl('52','dep','ig','nl_group_precision')-e.pl('52','dep','ks','nl_group_precision'))['cse_cic_ids2018'])
    if h=='at16':
        v=(e.pl('52','dep','domain_shap','nl_group_precision')-e.pl('52','dep','ks','nl_group_precision')).round(10); return {'d':float(v.mean()),'of':e.pos(v),'p':e.p(v)}[a[2]]
    if h=='cs':
        v=e.pl('52','dep','cond_shap','nl_group_precision')-e.pl('52','dep','ks','nl_group_precision')
        return float(v[IDS].mean()) if a[1]=='ids' else float(v.drop(IDS).mean()) if a[1]=='others' else float(v[a[1]])
    if h=='twin':
        d=e.csv('34/34_twins_grouped_by_dataset.csv')
        if a[1]=='missed': return 1-float(d.twins_grouped_spearman.mean())
        if a[1]=='grouped': return float(d['twins_grouped_'+a[2]].mean())
        return float(d[d.dataset.isin(IDS+['gas_drift'])].twins_grouped_nl.max())
    if h=='ts':
        d=e.csv('34/34_chance_adjusted_tests.csv'); r=d[d.label.str.contains(f'covariate {a[1]}: drifting-twin')].iloc[0]; return float(r.delta if a[2]=='d' else r.p_exact)
    if h=='ch':
        d=e.csv('34/34_chance_by_dataset.csv'); return float(d.nl_group.max()) if a[1]=='max' else float(d[a[1]].mean())
    if h=='ceil':
        d=e.csv('34/34_chance_by_dataset.csv'); return float((d.nl_group-d.spearman_group).mean())
    if h in('ex','no','np'):
        r=e.t34('34_chance_adjusted_levels',drift='covariate',scoring=a[1],method='ks'); return float(r[{'ex':'excess_per_dataset','no':'normalized_per_dataset','np':'normalized_pooled'}[h]])
    if h=='p3':
        d=e.csv('34/34_chance_adjusted_tests.csv'); d=d[(d.test=='P3')&d.label.str.contains('NL')]
        r=d[d.adjustment.str.startswith({'excess':'excess','norm':'normalized','normflag':'normalized, datasets'}[a[1]])]; r=(r[r.adjustment=='normalized'] if a[1]=='norm' else r).iloc[0]
        return {'d':float(r.delta),'of':(int(r.n_pos),int(r.n_units)),'p':float(r.p_exact)}[a[2]]
    if h=='geo':
        d=pd.read_csv(e.supp/'S_geometry.csv')
        if a[1]=='red': return float(d.median_redundancy.min() if a[2]=='min' else d.median_redundancy.max())
        return float(d[d.dataset.str.startswith(a[2])].leakage_floor_size5.iloc[0])
    if h=='sweep':
        d=pd.read_csv(e.supp/'S_sweep.csv')
        return float(d.min_recall_over_rho.min()) if a[1]=='recall' else float(d[(d.method==a[1])&(d.rho==float(a[2]))]['mean'].iloc[0])
    if h=='loo': return float(e.csv('34/34_leave_one_out_31B.csv').query("metric=='precision' and left_out=='family'").floor_holm.max())
    if h=='neu':
        d=pd.read_csv(e.supp/'S_neural.csv'); r=d[d.dataset.str.startswith(a[1])&(d.model=='mlp')].iloc[0]; return float(r.earlier_p050_mean if a[2]=='earlier' else r.rd3_p050_mean)
    if h=='expl':
        d=pd.read_csv(e.supp/'S_explainer.csv'); t=d[d.model!='mlp']; m=d[d.model=='mlp']
        return {'min':t.spearman_tree_vs_perm_mean.min(),'max':t.spearman_tree_vs_perm_mean.max(),'minmin':t.spearman_tree_vs_perm_min.min(),'diff':(t.treeshap_precision_RW-t.permshap_precision_RW).abs().max(),'mlp':m.permshap_precision_RW.agg(a[2]) if a[1]=='mlp' else 0,'treeperm':t.permshap_precision_RW.agg(a[2]) if a[1]=='treeperm' else 0}[a[1]]
    if h=='st':
        d=pd.read_csv(e.supp/'S_stability.csv')
        if a[1] in('RandomForest','XGBoost'): return float(d[(d.model==a[1])&(d.method==('perm' if len(a)>2 else 'shap'))]['mean'].iloc[0])
        d=d[d.source.str.contains('domain classifier')]
        if a[1]=='ks': return float(d[d.method=='ks']['mean'].iloc[0])
        v=d[d.method=={'ds':'domain_shap','perm':'perm_domain'}[a[1]]]['mean']; return float(v.min() if a[2]=='min' else v.max())
    if h=='shift':
        d=pd.read_csv(e.supp/'S_shift_size.csv')
        if a[1]=='weak': r=d[(d.experiment=='PB6')&(d.mag==.05)&(d.q==.1)].iloc[0]; return float(r.ks if a[2]=='ks' else r.ks_minus_domshap_trees)
        d=d[d.experiment==a[1]]
        if a[2]=='ahead': return (int(d.datasets_ks_ahead.sum()),int(d.n_datasets.sum()))
        return float(d[(d.arm=='covariate_add')&(d.q==float(a[2]))].ks_minus_domshap_trees.iloc[0])
    if h=='lodo53':
        d=e.csv('53/53_leave_one_dataset_out.csv'); d=d[d.test.str.startswith('T4')]; return (int((d.p_holm<.05).sum()),len(d)) if a[2]=='n' else float(d.p_holm.max())
    if h=='ns':
        r=e.csv('53/53_raw.csv'); r=r[(r.arm=='covariate_quantile')&(r.mag==.05)&(r.q==.1)]
        q=r[(r.method=='domain_shap')&(r.model=='mlp')] if a[1]=='mlp' else r[(r.method=='domain_shap')&r.model.isin(TR)] if a[1]=='domain_shap' else r[r.method==a[1]]
        return float(q.groupby('dataset').nl_group_precision.mean().mean())
    if h=='nsadd':
        r=e.csv('53/53_raw.csv'); r=r[(r.arm=='covariate_add')&np.isclose(r.mag,float(a[1]))&(r.q==.5)]; g=lambda q:q.groupby('dataset').nl_group_precision.mean()
        return float((g(r[r.method=='ks'])-g(r[(r.method=='domain_shap')&r.model.isin(TR)])).mean())
    if h=='att':
        if a[1] in('gold','slow'):
            c=pd.read_csv(e.att/'31B_attempted_by_category.csv'); c=c[c.dataset.str.contains('cse')&(c.family=='DoS')&c['sample'].str.startswith('role h_')&c.category.str.contains({'gold':'GoldenEye','slow':'Slowloris'}[a[1]])]; return float(c.attempted.sum()/c.rows.sum())
        d=pd.read_csv(e.att/'31B_attempted_samples.csv'); g=lambda s:d[d['sample'].str.startswith(s)]
        if a[1]=='eval': q=g('evaluation'); return float(q.family_attempted.sum()/q.family_rows.sum())
        if a[1]=='evalmax': return float(g('evaluation').family_share.max())
        if a[1]=='rwmax': return float(g('R_W').family_share.max())
        if a[1]=='trainmax': return float(g('oracle train').family_share.max())
        if a[1]=='bg': q=g('evaluation'); return float(q.baseline_attempted.sum()/q.baseline_rows.sum())
        if a[1]=='expl': q=g('oracle SHAP'); return float((q.family_attempted.sum()+q.baseline_attempted.sum())/q['rows'].sum())
    raise KeyError(name)

LED=re.compile(r'^(-?)(\d\d[AB]?)\.([A-Z]\d(?:-\w+)?)\.(d|hl|lo|hi|p|h|floor|of)(?:\.(s|g|n))?(\.fp)?$')
def evaluate(e, spec):
    """(kind, value, ledger key)"""
    if spec=='C': return 'design constant',None,None
    if spec.startswith('M:'): return 'documented source',None,None
    if spec.startswith('P:'): return 'private archive needed',None,None
    m=LED.match(spec)
    if m:
        sg,nb,t,f,me,fp=m.groups(); unit='family x prevalence (sensitivity)' if fp else None
        v=e.led(nb,t,f,me,unit); r=e.row(nb,t,me,unit)
        return 'ledger',(-v if sg else v),dict(source=r.source,test=t,metric=r.metric,unit=r.unit,field=('new_n_pos' if f=='of' else e.FLD[f]))
    if spec[:2] in('>=','<='): return 'bound '+spec[:2],fn(e,spec[2:]),None
    neg=spec.startswith('-'); v=fn(e,spec[1:] if neg else spec); return 'recomputed',(-v if neg else v),None

def printed(tok):
    """(kind, number, half unit of the last printed digit)"""
    t=tok.replace('\\%','%')
    if ' of ' in t: a=re.findall(r'\d+',t); return 'count',(int(a[0]),int(a[1])),0
    if 'times' in t:
        m,x=re.match(r'([\d.]+)\\times10\^\{-(\d+)\}',t).groups(); d=len(m.split('.')[1]) if '.' in m else 0; return 'number',float(m)*10**-int(x),.5*10**(-d-int(x))
    p=t.endswith('%'); t=t.rstrip('%'); d=len(t.split('.')[1]) if '.' in t else 0; s=.01 if p else 1; return 'number',float(t)*s,.5*10**-d*s

def judge(tok, v):
    k,x,h=printed(tok)
    if k=='count': return 'supported' if tuple(v)==x else 'printed value differs'
    if isinstance(v,tuple): return 'printed value differs'
    d=abs(abs(v)-abs(x)) if not tok.startswith(('+','-')) else abs(v-x)
    if d<=h+1e-9: return 'supported (exact tie in rounding)' if abs(d-h)<=1e-9 else 'supported'
    return 'printed value differs'

def build(e, tex):
    out=[]; n=0
    for f,i,p,T in tokens56b.tokens(tex):
        key=(f,i); start,specs=register56b.K.get(key,('',[]))
        if not (start and p.startswith(start)):      # the paragraph may have moved: find it again by its opening words
            c=[v for (g,_),v in register56b.K.items() if g==f and v[0] and p.startswith(v[0])]
            if len(c)==1: start,specs=c[0]
        aligned=len(specs)==len(T) and p.startswith(start)
        for j,m in enumerate(T):
            n+=1; spec=specs[j] if aligned else None
            ctx=re.sub(r'\s+',' ',p[max(0,m.start()-70):m.end()+25])
            row=dict(claim_id=f'T{n:03d}',location=f'{f}, paragraph {i}',printed=m.group(0).replace('\\%','%').replace('\\times10^{','e').replace('}',''),context=ctx,evidence=spec or '')
            if spec is None: row.update(kind='unregistered',recomputed='',decision='UNREGISTERED: text changed since the register was written')
            else:
                kind,v,key2=evaluate(e,spec); row['kind']=kind
                if v is None: row.update(recomputed='',decision={'design constant':'design constant','documented source':'documented, not recomputed','private archive needed':'not recomputable from public files'}[kind])
                elif kind.startswith('bound'):
                    x=printed(m.group(0))[1]; ok=v>=x-1e-12 if '>=' in kind else v<=x+1e-12
                    row.update(recomputed=repr(float(v)),decision='supported (stated as a bound)' if ok else 'printed value differs')
                else: row.update(recomputed=f'{v[0]} of {v[1]}' if isinstance(v,tuple) else repr(float(v)),decision=judge(m.group(0),v))
                if key2: row.update({'ledger_'+a:b for a,b in key2.items()})
            out.append(row)
    return pd.DataFrame(out)
