"""Supplementary analyses for the DMKD manuscript (no new experiments).

Everything here is recomputed from result files that already exist:

  results/earlier/   raw CSVs and summary JSONs of the earlier exploratory
                     notebooks (07d, 12, 13, 13b, 14, 23, 25, 25b), copied
                     unchanged from reports/tables and data/processed
  results/29_..., results/32/, results/33/, results/31B_rerun/
                     raw results of the pre-registered experiments

It writes to results/supplement/:

  S_sweep.csv            redundancy sweep (notebook 12): precision@5 of SHAP
                         by partner correlation rho, mean / min / max over seeds
  S_geometry.csv         redundancy geometry of the three IDS datasets
  S_stability.csv        self-stability of attribution rankings across seeds
  S_explainer.csv        TreeSHAP vs permutation SHAP on the same domain classifier
  S_neural.csv           MLP domain-SHAP minus KS under the Wasserstein reference,
                         earlier runs (13, 14, 25) beside the row-independent RD3
  S_shift_size.csv       KS minus domain-SHAP by shift size and prevalence
                         (PB3, PB6, PB16), dataset means
  S_shift_size_by_dataset.csv
  S_checks.csv           every recomputed number checked against the summary
                         the original notebook wrote; the script stops if one
                         does not match

Usage:  python supplementary_analyses.py --results update_code/results
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

TOL = 1e-9
CHECKS = []


def check(name, recomputed, reference, tol=TOL):
    ok = bool(np.isclose(recomputed, reference, atol=tol, rtol=0))
    CHECKS.append({'check': name, 'recomputed': recomputed, 'reference': reference,
                   'abs_diff': abs(recomputed - reference), 'pass': ok})
    return ok


def load_json(path):
    with open(path) as f:
        return json.load(f)


# --------------------------------------------------------------------------- 12
def sweep(E):
    """Notebook 12: planted concept target S (|S|=5) in 42 Gaussian features,
    one partner outside S per feature of S with correlation rho, P(X) fixed,
    label = median split of X_S w. SHAP of a model trained on the post window,
    precision@5 against S. KS is the input-only baseline (chance by design)."""
    raw = pd.read_csv(E / '12_mlp_identifiability_sweep_raw.csv')
    g = raw.groupby(['method', 'rho']).precision
    out = pd.concat({'mean': g.mean(), 'min': g.min(), 'max': g.max(),
                     'n_seeds': g.size()}, axis=1).reset_index()
    rec = raw[raw.method != 'ks'].groupby('method').recall.min().rename('min_recall_over_rho')
    out = out.merge(rec, on='method', how='left')
    ref = load_json(E / 'phase3_12_mlp_identifiability.json')
    out['chance'] = ref['chance']
    for m, curve in ref['precision_vs_rho'].items():
        for rho, v in curve.items():
            r = out[(out.method == m) & np.isclose(out.rho, float(rho))]['mean'].item()
            check(f'12 {m} rho={rho}', r, v)
    check('12 chance 5/42', 5 / 42, ref['chance'])
    return out


# --------------------------------------------------------------------------- 23/09/07g + RD3
def geometry(E, R):
    geo = pd.read_csv(E / '23_three_dataset_geometry.csv')
    j23 = load_json(E / 'phase6_23_cse2018_geometry.json')
    j09 = load_json(E / 'phase2_09_unsw_geometry.json')
    j07g = load_json(E / 'phase1_07g_decorrelated_limit.json')
    cse = geo[geo.dataset == 'CSE-CIC-IDS2018'].iloc[0]
    unsw = geo[geo.dataset == 'UNSW-NB15'].iloc[0]
    cic = geo[geo.dataset == 'CICIDS2017'].iloc[0]
    check('23 CSE median redundancy', cse.median_redundancy, j23['median_redundancy'])
    check('23 CSE leakage floor', cse.leakage_floor_size5, j23['leakage_floor_size5'])
    check('09 UNSW median redundancy', unsw.median_redundancy,
          round(j09['geometry']['median_redundancy'], 3))
    check('09 UNSW leakage floor', unsw.leakage_floor_size5, round(j09['min_leakage'], 2), tol=5e-3)
    check('07g CICIDS median redundancy', cic.median_redundancy,
          round(j07g['redundancy']['median'], 2))
    check('09 CICIDS leakage floor', cic.leakage_floor_size5,
          j09['cicids_reference']['leakage_floor'])
    rd3 = load_json(R / '31B_rerun' / '31B_geometry.json')
    key = {'UNSW-NB15': 'unsw_nb15', 'CICIDS2017': 'cicids2017',
           'CSE-CIC-IDS2018': 'cse_cic_ids2018'}
    geo['rd3_features'] = [rd3[key[d]]['d'] for d in geo.dataset]
    geo['rd3_groups_spearman090'] = [rd3[key[d]]['n_groups'] for d in geo.dataset]
    return geo


# --------------------------------------------------------------------------- 07d, 13, 25
def stability(E):
    rows = []
    post = ['wednesday', 'thursday', 'friday']      # post-drift days, as in 07d
    s = pd.read_csv(E / '07d_self_stability.csv')
    s = s[s.day.isin(post)]
    for (model, method), v in s.groupby(['model', 'method']).self_jaccard:
        rows.append({'source': '07d supervised oracle, CICIDS2017 post-drift days, top-15, 5 seeds',
                     'model': model, 'method': method, 'kind': 'self',
                     'mean': v.mean(), 'min': v.min(), 'n': len(v)})
    c = pd.read_csv(E / '07d_cross_disagreement.csv')
    c = c[c.day.isin(post)]
    for (model, pair), v in c.groupby(['model', 'pair']).jaccard:
        rows.append({'source': '07d supervised oracle, CICIDS2017 post-drift days, top-15, 5 seeds',
                     'model': model, 'method': pair, 'kind': 'cross',
                     'mean': v.mean(), 'min': v.min(), 'n': len(v)})
    j = load_json(E / 'phase1_07d_disagreement.json')
    out = pd.DataFrame(rows)
    pick = lambda m, meth, k: out[(out.model == m) & (out.method == meth) & (out.kind == k)]['mean'].item()
    check('07d rf shap self', pick('RandomForest', 'shap', 'self'), j['rf']['shap_self'])
    check('07d rf perm self', pick('RandomForest', 'perm', 'self'), j['rf']['perm_self'])
    for pair, key in [('shap-perm', 'shap_perm'), ('shap-gain', 'shap_gain'), ('perm-gain', 'perm_gain')]:
        check(f'07d rf {pair}', pick('RandomForest', pair, 'cross'), j['rf'][key])
        check(f'07d xgb {pair}', pick('XGBoost', pair, 'cross'), j['xgb'][key])
    # domain-classifier localizers: top-10 self-stability across seeds (notebook 25 raw,
    # notebook 13 summary; both under the old row design, which does not affect stability)
    st = pd.read_csv(E / '25_cse2018_stability.csv')
    for (model, method), v in st.groupby(['model', 'method']).self_stability:
        if method in ('domain_shap', 'perm_domain', 'ks'):
            rows.append({'source': '25 domain classifier, CSE-CIC-IDS2018, top-10, 3 seeds',
                         'model': model, 'method': method, 'kind': 'self',
                         'mean': v.mean(), 'min': v.min(), 'n': len(v)})
    j25 = load_json(E / 'phase6_25_cse2018_benchmark.json')
    for m in ('rf', 'xgb', 'mlp'):
        v = st[(st.model == m) & (st.method == 'domain_shap')].self_stability.mean()
        check(f'25 {m} domain_shap stability', v, j25['by_model'][m]['domain_shap_stability'])
    s13 = pd.read_csv(E / '13_mlp_unsw_model_summary.csv', index_col=0)
    for m in ('rf', 'xgb', 'mlp'):
        for meth in ('domain_shap', 'perm_domain'):
            rows.append({'source': '13 domain classifier, UNSW-NB15, top-10, 3 seeds (summary only)',
                         'model': m, 'method': meth, 'kind': 'self',
                         'mean': s13.loc[m, f'{meth}_stability'], 'min': np.nan, 'n': np.nan})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- 13b, 14, 25b
def explainer(E):
    files = {'UNSW-NB15': ('13b_explainer_control_raw.csv', 'phase3_13b_explainer_control.json'),
             'CICIDS2017': ('14_cicids_control_raw.csv', 'phase3_14_mlp_cicids_benchmark.json'),
             'CSE-CIC-IDS2018': ('25b_explainer_control_raw.csv', 'phase6_25b_cse2018_explainer_control.json')}
    rows = []
    for ds, (f, jf) in files.items():
        r = pd.read_csv(E / f)
        j = load_json(E / jf)
        jm = j['by_model'] if 'by_model' in j else j['control_by_model']
        for m in ('rf', 'xgb', 'mlp'):
            sub = r[r.model == m]
            tree = sub[sub.variant == 'treeshap'].precision.mean() if m != 'mlp' else np.nan
            perm = sub[sub.variant == 'perm'].precision.mean()
            agree = sub.agree_tree_perm.dropna()
            rows.append({'dataset': ds, 'model': m, 'n_runs': sub[sub.variant == 'perm'].shape[0],
                         'treeshap_precision_RW': tree, 'permshap_precision_RW': perm,
                         'spearman_tree_vs_perm_mean': agree.mean() if len(agree) else np.nan,
                         'spearman_tree_vs_perm_min': agree.min() if len(agree) else np.nan})
            check(f'{ds} {m} perm-SHAP precision', perm, jm[m]['perm'])
            if m != 'mlp':
                check(f'{ds} {m} TreeSHAP precision', tree, jm[m]['treeshap'])
                if 'tree_perm_agreement' in j:
                    check(f'{ds} {m} TreeSHAP-perm agreement', agree.mean(), j['tree_perm_agreement'][m])
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- neural exception
def neural(E, R):
    earlier = {'UNSW-NB15': ('13_mlp_unsw_raw.csv', 'phase3_13_mlp_unsw_benchmark.json', 'by_model'),
               'CICIDS2017': ('14_cicids_raw.csv', 'phase3_14_mlp_cicids_benchmark.json', 'replication_by_model'),
               'CSE-CIC-IDS2018': ('25_cse2018_raw.csv', 'phase6_25_cse2018_benchmark.json', 'by_model')}
    key = {'UNSW-NB15': 'unsw_nb15', 'CICIDS2017': 'cicids2017', 'CSE-CIC-IDS2018': 'cse_cic_ids2018'}
    rd3 = pd.read_csv(R / '31B_rerun' / '31B_raw.csv')
    rw = rd3[rd3.reference == 'R_W']
    ks3 = rw[rw.method == 'ks'].groupby(['dataset', 'family', 'p', 'seed']).precision.mean()
    rows = []
    for ds, (f, jf, jk) in earlier.items():
        r = pd.read_csv(E / f)
        w = r[r['gt'] == 'wasserstein']
        ks = w[w.method == 'ks'].groupby(['family', 'seed']).precision.mean()
        j = load_json(E / jf)[jk]
        for m in ('rf', 'xgb', 'mlp'):
            d_old = (w[(w.method == 'domain_shap') & (w.model == m)]
                     .groupby(['family', 'seed']).precision.mean() - ks)
            check(f'{ds} {m} earlier KS minus domain-SHAP (R_W)', -d_old.mean(), j[m]['ks_minus_dom'])
            dom3 = (rw[(rw.method == 'domain_shap') & (rw.model == m)]
                    .groupby(['dataset', 'family', 'p', 'seed']).precision.mean() - ks3)
            dom3 = dom3.xs(key[ds], level='dataset')
            fam_old = d_old.groupby('family').mean()
            fam_new = dom3.xs(0.5, level='p').groupby('family').mean()
            rows.append({'dataset': ds, 'model': m,
                         'earlier_p050_mean': d_old.mean(), 'earlier_families': len(fam_old),
                         'earlier_families_positive': int((fam_old > 0).sum()),
                         'rd3_p050_mean': fam_new.mean(), 'rd3_families': len(fam_new),
                         'rd3_p050_families_positive': int((fam_new > 0).sum()),
                         'rd3_p010_mean': dom3.xs(0.1, level='p').mean(),
                         'rd3_both_p_mean': dom3.mean()})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- shift size
def shift_size(R):
    exps = {'PB3': R / '29_planted_v2_raw.csv', 'PB6': R / '32' / '32A_planted_raw.csv',
            'PB16': R / '33' / '33_raw.csv'}
    per = []
    for name, f in exps.items():
        r = pd.read_csv(f)
        r = r[r.arm.isin(['covariate_add', 'covariate_quantile'])]
        k = ['dataset', 'arm', 'mag', 'q', 'seed']
        ks = r[r.method == 'ks'].groupby(k).precision.mean()
        tree = r[(r.method == 'domain_shap') & r.model.isin(['rf', 'xgb'])].groupby(k).precision.mean()
        mlp = r[(r.method == 'domain_shap') & (r.model == 'mlp')].groupby(k).precision.mean()
        fsl = r[r.method == 'fslnet'].groupby(k).precision.mean()
        cell = pd.DataFrame({'ks': ks, 'domshap_trees': tree, 'domshap_mlp': mlp, 'fslnet': fsl}).reset_index()
        d = cell.groupby(['dataset', 'arm', 'mag', 'q'])[['ks', 'domshap_trees', 'domshap_mlp', 'fslnet']].mean()
        d['n_cells'] = cell.groupby(['dataset', 'arm', 'mag', 'q']).size()
        d['ks_minus_domshap_trees'] = d.ks - d.domshap_trees
        d.insert(0, 'experiment', name)
        per.append(d.reset_index())
    per = pd.concat(per, ignore_index=True)
    g = per.groupby(['experiment', 'arm', 'mag', 'q'])
    summ = g[['ks', 'domshap_trees', 'domshap_mlp', 'fslnet', 'ks_minus_domshap_trees']].mean()
    summ['n_datasets'] = g.size()
    summ['datasets_ks_ahead'] = g.ks_minus_domshap_trees.apply(lambda v: int((v > 0).sum()))
    summ['datasets_domshap_ahead'] = g.ks_minus_domshap_trees.apply(lambda v: int((v < 0).sum()))
    order = {'PB3': 0, 'PB6': 1, 'PB16': 2}
    summ = summ.reset_index().sort_values(['experiment', 'arm', 'mag', 'q'],
                                          key=lambda s: s.map(order) if s.name == 'experiment' else s)
    return summ, per


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', required=True, help='update_code/results')
    ap.add_argument('--out', default=None, help='default: <results>/supplement')
    a = ap.parse_args()
    R = Path(a.results)
    E = R / 'earlier'
    out = Path(a.out) if a.out else R / 'supplement'
    out.mkdir(parents=True, exist_ok=True)

    sweep(E).to_csv(out / 'S_sweep.csv', index=False)
    geometry(E, R).to_csv(out / 'S_geometry.csv', index=False)
    stability(E).to_csv(out / 'S_stability.csv', index=False)
    explainer(E).to_csv(out / 'S_explainer.csv', index=False)
    neural(E, R).to_csv(out / 'S_neural.csv', index=False)
    summ, per = shift_size(R)
    summ.to_csv(out / 'S_shift_size.csv', index=False)
    per.to_csv(out / 'S_shift_size_by_dataset.csv', index=False)

    checks = pd.DataFrame(CHECKS)
    checks.to_csv(out / 'S_checks.csv', index=False)
    bad = checks[~checks['pass']]
    print(f'{len(checks)} checks against the original summaries, {len(bad)} failed')
    if len(bad):
        print(bad.to_string())
        raise SystemExit('a recomputed number does not match its original summary')
    print('wrote', sorted(p.name for p in out.glob('S_*.csv')))


if __name__ == '__main__':
    main()
