#!/usr/bin/env python3
"""Build the manuscript's tables from the analysis-34 outputs.

    python make_tables.py <results/34 folder> <tables folder>

Every number in tables/*.tex comes from the CSV files written by
update_code/34_final_statistics.py; nothing is typed by hand.
"""
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import numpy as np
import pandas as pd


def half_up(v, k=3):
    """v with k decimals; an exact half is rounded away from zero, which Python's own formatting does not guarantee."""
    return Decimal(repr(round(float(v), 9))).quantize(Decimal(1).scaleb(-k), ROUND_HALF_UP)


R34, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
L = pd.read_csv(R34 / '34_ledger.csv', dtype={'notebook': str})

EXP = {'29': 'PB3', '30': 'RD1', '31': 'RD2', '31B': 'RD3', '32A': 'PB6', '32B': 'GAS', '33': 'PB16'}
RS, RW = r'$\RS$', r'$\RW$'
LABEL = {
    'P1': 'Covariate: KS $>$ domain-SHAP (trees)', 'P2': 'Dependency: domain-SHAP $>$ KS',
    'P3': 'Covariate, KS: NL-group $>$ Spearman-group', 'S1': 'Dependency: FSL-Net $>$ KS',
    'S2': 'Concept: aux-SHAP $>$ KS', 'S3': 'Concept: aux-SHAP $>$ dual',
    'S4': 'Covariate: KS $>$ explanation shift', 'S5': 'Dependency: FSL-Net $>$ domain-SHAP',
    'C1': f'{RS}: domain-SHAP $>$ KS (trees)', 'C2': f'{RW}: KS $>$ domain-SHAP (trees)',
    'C3': r'Circularity gap $\Gamma>0$ (trees)', 'C4': f'{RW}: FSL-Net vs KS (no direction)',
    'C5': f'{RW}: dual not above domain-SHAP', 'C6': f'{RW}: KS $>$ explanation shift',
    'C1-rf': f'{RS}: domain-SHAP vs KS (RF)', 'C2-rf': f'{RW}: KS vs domain-SHAP (RF)',
    'C3-rf': r'$\Gamma>0$ (RF)', 'C1-xgb': f'{RS}: domain-SHAP $>$ KS (XGBoost)',
    'C2-xgb': f'{RW}: KS $>$ domain-SHAP (XGBoost)', 'C3-xgb': r'$\Gamma>0$ (XGBoost)',
    'C1-mlp': f'{RS}: domain-SHAP $>$ KS (MLP)', 'C2-mlp': f'{RW}: KS vs domain-SHAP (MLP)',
    'C3-mlp': r'$\Gamma>0$ (MLP)',
    'B1': f'{RS}: domain-SHAP $>$ KS (trees)', 'B2': f'{RW}: KS $>$ domain-SHAP (trees)',
    'B3': r'$\Gamma>0$ (trees)', 'B4': f'{RW}: FSL-Net vs KS (no direction)',
    'B5': f'{RW}: dual not above domain-SHAP', 'B3-rf': r'$\Gamma>0$ (RF)', 'B3-xgb': r'$\Gamma>0$ (XGBoost)',
    'B3-mlp': r'$\Gamma>0$ (MLP)',
}
METHOD = {'ks': 'KS', 'cond_ks': 'conditional KS', 'fslnet': 'FSL-Net', 'random': 'random',
          'domain_shap': 'domain-SHAP', 'perm_domain': 'permutation domain', 'aux_shap': 'aux-SHAP',
          'dual': 'dual', 'shap_profile': 'SHAP-profile shift', 'expl_shift': 'explanation shift'}


def fp(p):
    """p value for a table: three decimals down to 0.001, then a power of ten."""
    if p >= 0.001:
        return f'{half_up(p)}'
    m, e = f'{p:.1e}'.split('e')
    return f'${m}{{\\times}}10^{{{int(e)}}}$'


def fci(lo, hi):
    if np.isnan(lo) or np.isnan(hi):
        return 'empty'
    f = lambda v: r'-\infty' if v == -np.inf else (r'\infty' if v == np.inf else f'{half_up(v, 2):+}')
    return f'$[{f(lo)}, {f(hi)}]$'          # math mode: a true minus sign


def fd(v, k=3):
    return f'${half_up(v, k):+}$'                  # math mode: a true minus sign


def short_verdict(r):
    v = r.verdict
    base = v.split(' (could not reach')[0]
    if base.startswith('holds') and r.direction in ('not_higher', 'equal') and not r.p_holm_exact < 0.05:
        out = 'holds (n.s.)'
    elif base.startswith('holds'):
        out = 'holds'
        if str(r.notebook) == '33' and r.test == 'P3':
            out += r'$^\ddagger$'          # nested groupings: the sign is fixed by construction
    elif base.startswith('fails (n.s.)'):
        out = 'fails (n.s.)'
    elif base.startswith('fails'):
        out = 'fails'
    elif base.startswith('no significant'):
        out = 'n.s.'
    elif base in ('focal higher', 'ref higher'):
        pair = r.label.split(':')[-1].split('(')[0].strip().split(' vs ')
        out = f'{pair[0] if base == "focal higher" else pair[1]} higher'
    else:
        out = base
    if 'could not reach' in v:
        out += r'$^\dagger$'
    return out


def table(body_rows, header, align, caption, label, resize=True, size=r'\small', star=False):
    env = 'table*' if star else 'table'
    lines = [f'\\begin{{{env}}}[t]', r'\centering', size, f'\\caption{{{caption}}}', f'\\label{{{label}}}']
    tab = [f'\\begin{{tabular}}{{{align}}}', r'\toprule', ' & '.join(header) + r' \\', r'\midrule']
    for r in body_rows:
        tab.append(r if isinstance(r, str) else ' & '.join(r) + r' \\')
    tab += [r'\bottomrule', r'\end{tabular}']
    if resize:
        lines += [r'\resizebox{\textwidth}{!}{%'] + tab + ['}']
    else:
        lines += tab
    lines.append(f'\\end{{{env}}}')
    return '\n'.join(lines) + '\n'


def ledger_rows(sub):
    rows = []
    for r in sub.itertuples():
        rows.append([EXP[r.notebook], f'{r.test} {LABEL.get(r.test, r.label)}', f'{r.n_pos}/{r.n_units}', fd(r.delta),
                     fd(r.hl), fci(r.ci_lo, r.ci_hi), fp(r.p_exact), fp(r.p_holm_exact), fp(r.holm_floor), short_verdict(r)])
    return rows


# --------------------------------------------------------------------------- main ledger
pick = lambda nb, unit, metric, tests: L[(L.notebook == nb) & (L.unit == unit) & (L.metric == metric)
                                        & L.test.isin(tests)].set_index('test').loc[tests].reset_index()
main = pd.concat([
    pick('33', 'dataset (pre-registered)', 'nl_group_precision', ['P1', 'P2', 'P3', 'S1', 'S2', 'S3', 'S4', 'S5']),
    pick('31B', 'family (pre-registered)', 'precision', ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C3-rf', 'C3-xgb', 'C3-mlp']),
    pick('32B', 'post batch (pre-registered)', 'precision', ['B1', 'B2', 'B3'])])
rows = ledger_rows(main)
rows.insert(8, r'\midrule')
rows.insert(18, r'\midrule')
(OUT / 'tab_ledger.tex').write_text(table(
    rows, ['Exp.', 'Test', '$+$/$n$', r'$\Delta$', 'HL', r'95\% CI', '$p$', r'$p_{\mathrm{Holm}}$', 'Floor', 'Verdict'],
    'llrrrlllll',
    r'Pre-registered tests the conclusions rest on. Units: datasets (PB16, NL-group precision), attack families '
    r'(RD3, strict precision) and gas-sensor batches (GAS, strict precision). $+$/$n$: units with a positive '
    r'difference. $\Delta$: mean difference. HL: Hodges--Lehmann estimate of the signed-rank location shift '
    r'(pseudo-median); the 95\% CI is for this shift, not for $\Delta$, and is the hull of the shifts the exact '
    r'test does not reject. $p$: exact two-sided signed-rank test (all sign patterns, mid-ranks for ties). $p_{\mathrm{Holm}}$: Holm-adjusted within the pre-registered family (PB16 primary: '
    r'P1--P3; PB16 exploratory: S1--S5; RD3: C1--C6 and, separately, the nine per-model tests; GAS: eight tests). '
    r'Floor: the smallest Holm-adjusted $p$ the test could attain over every order its family allows; '
    r"$^\dagger$: the floor is above 0.05. ``holds (n.s.)'' marks a prediction of no difference or no advantage that "
    r'counts as holding under the pre-registered rule because the test is not significant; it does not establish equivalence. '
    r'Test names are those of the pre-registrations: the circularity gap of C3 is the reference-switching gap of \cref{def:gap}.', 'tab:ledger'))

# --------------------------------------------------------------------------- real-drift levels
lev = pd.read_csv(R34 / '34_real_drift_levels.csv')
lev = lev[lev.metric == 'precision']
qty = [('KS | R_W', r'KS, scored against $\RW$'), ('domain-SHAP trees | R_W', r'domain-SHAP, against $\RW$'),
       ('FSL-Net | R_W', r'FSL-Net, against $\RW$'), ('KS | R_SHAP trees', r'KS, against $\RS$'),
       ('domain-SHAP trees | R_SHAP', r'domain-SHAP, against $\RS$'),
       ('circularity gap (trees)', r'Reference-switching gap $\Gamma$')]
cols = [('31B', 'RD3'), ('31', 'RD2'), ('30', 'RD1')]
rows = []
for q, name in qty:
    r = [name]
    for nb, _ in cols:
        v = lev[(lev.notebook == nb) & (lev.quantity == q)]
        r.append(f'{v["mean"].iloc[0]:.3f}' if len(v) else '--')
    rows.append(r)
(OUT / 'tab_realdrift.tex').write_text(table(
    rows, ['Mean precision@10 over nine families', 'RD3', 'RD2', 'RD1'], 'lrrr',
    r'Real attack-family drift, tree models: mean precision@10 over the same nine families under the Wasserstein '
    r'reference $\RW$ and the oracle-SHAP reference $\RS$. RD3 (row-independent roles) is primary; RD1 and RD2 '
    r'are the superseded versions.', 'tab:realdrift', resize=False))

# --------------------------------------------------------------------------- planted levels
m = pd.read_csv(R34 / '34_planted_methods_33.csv')
order = [('ks', 'label-free'), ('cond_ks', 'label-free'), ('fslnet', 'label-free'), ('random', 'label-free'),
         ('domain_shap', 'trees'), ('domain_shap', 'mlp'), ('perm_domain', 'all'), ('aux_shap', 'all'),
         ('dual', 'all'), ('shap_profile', 'all'), ('expl_shift', 'all')]
rows = []
for meth, mod in order:
    name = METHOD[meth] + {'trees': ' (RF, XGBoost)', 'mlp': ' (MLP)'}.get(mod, '')
    r = [name]
    for drift in ['covariate', 'dependency', 'concept']:
        v = m[(m.drift == drift) & (m.method == meth) & (m.models == mod)].iloc[0]
        r.append(f'{v.strict:.2f} / {v.twin_aware:.2f} / {v.nl_group:.2f}')
    rows.append(r)
cbd = pd.read_csv(R34 / '34_chance_by_dataset.csv')   # per dataset, from all 24 random cells (drift-independent)
chance_row = ['chance level'] + [f'{cbd.strict.mean():.2f} / {cbd.twin_aware.mean():.2f} / {cbd.nl_group.mean():.2f}'] * 3
rows.append(r'\midrule')
rows.append(chance_row)
(OUT / 'tab_planted.tex').write_text(table(
    rows, ['Localizer', 'Covariate', 'Dependency', 'Concept'], 'llll',
    r'Planted benchmark PB16 (16 datasets, 384 cells): mean precision@10 as strict / twin-aware / NL-group. '
    r'Cells and model classes are averaged within a dataset, then over the 16 datasets. Chance level per dataset: '
    "$10/d$, $20/d$ ($d$ includes the 20 twins) and the random ranking's NL-group precision over all 24 cells of "
    r'the dataset, which does not depend on the drift type; then averaged over datasets.',
    'tab:planted', resize=True))

# --------------------------------------------------------------------------- dependency pairs
dp = pd.read_csv(R34 / '34_dependency_pairs_33.csv')
pairs = [('fslnet', 'cond_ks'), ('fslnet', 'perm_domain'), ('fslnet', 'domain_shap'), ('cond_ks', 'perm_domain'),
         ('cond_ks', 'domain_shap'), ('perm_domain', 'domain_shap'), ('cond_ks', 'ks'), ('perm_domain', 'ks')]
mets = ['precision', 'group_precision', 'nl_group_precision', 'twin_aware']
rows = []
for f, r_ in pairs:
    row = [f'{METHOD[f]} vs {METHOD[r_]}']
    for mt in mets:
        v = dp[(dp.focal == f) & (dp.ref == r_) & (dp.metric == mt)].iloc[0]
        row.append(f'{fd(v.delta)} ({v.n_pos}/{v.n_pos + v.n_neg}, {fp(v.p_holm_exact_within_metric)})')
    rows.append(row)
means = ['mean: FSL-Net / cond.\\ KS']
for mt in mets:
    v = dp[(dp.focal == 'fslnet') & (dp.ref == 'cond_ks') & (dp.metric == mt)].iloc[0]
    means.append(f'{v.focal_mean:.3f} / {v.ref_mean:.3f}')
rows.append(r'\midrule')
rows.append(means)
(OUT / 'tab_deppairs.tex').write_text(table(
    rows, ['Comparison', 'Strict', 'Spearman-group', 'NL-group', 'Twin-aware'], 'lllll',
    r'Dependency drift, PB16 (exploratory, not pre-registered): differences between multivariate localizers '
    r'(dataset level, model-based localizers averaged over model classes). Each entry: mean difference '
    r'(datasets positive / nonzero, Holm-adjusted exact $p$ over the eight comparisons within the score). '
    r'Twin-aware precision was defined after the experiment.', 'tab:deppairs'))

# --------------------------------------------------------------------------- robustness of P1-P3
lo = pd.read_csv(R34 / '34_lodo_33_summary.csv')
pm = pd.read_csv(R34 / '34_per_model_33.csv')
d33 = L[(L.notebook == '33') & (L.unit == 'dataset (pre-registered)')]
rows = []
for t in ['P1', 'P2', 'P3']:
    r = [t]
    for mt in ['nl_group_precision', 'precision', 'group_precision']:
        v = d33[(d33.test == t) & (d33.metric == mt)]
        r.append(f'{fd(v.delta.iloc[0])} ({v.n_pos.iloc[0]}/16, {fp(v.p_holm_exact.iloc[0])})' if len(v) else '--')
    w = lo[(lo.metric == 'nl_group_precision') & (lo.test == t)].iloc[0]
    worst = '' if w.worst_drop.startswith('any') else f', worst {fp(w.worst_p_holm)}'
    r.append(f'{w.runs_significant}/{w.runs}{worst}')
    if t == 'P3':
        r.append('--')
    else:
        pmt = pm[(pm.metric == 'nl_group_precision') & pm.test.str.startswith(t + '-')]
        r.append(', '.join(f'{x.test.split("-")[1].upper().replace("XGB", "XGB")} {fd(x.delta, 2)} ({x.n_pos}/16)'
                           for x in pmt.itertuples()))
    rows.append(r)
# Keep the original values, with separate panels for score and model sensitivity.
parts = [r'\begin{table}[t]',r'\centering\small',r'\setlength{\tabcolsep}{4pt}',
 r'\caption{Robustness of the primary PB16 tests. Panel A gives the mean contrast, the number of datasets with a positive contrast and the Holm-adjusted exact $p$. The family comprises P1--P3 for NL-group precision and P1--P2 for the other scores. Panel B uses NL-group precision. The first column after the test counts significant leave-one-dataset-out runs after Holm correction over the three tests. Model-specific results are exploratory. The registered comparison averages RF and XGBoost for P1 and all three models for P2. P3 compares nested groupings and cannot be negative.}',
 r'\label{tab:robust}',r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lccc@{}}',
 r'\toprule',r'\multicolumn{4}{@{}l}{\textbf{A. Scoring rule}} \\',
 r'Test & NL-group & Strict & Spearman-group \\',r'\midrule']
parts.extend(' & '.join(row[:4])+r' \\' for row in rows)
parts += [r'\bottomrule',r'\end{tabular*}',r'\par\medskip',
 r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}llccc@{}}', r'\toprule',
 r'\multicolumn{5}{@{}l}{\textbf{B. Dataset omission and model class}} \\',
 r'Test & One dataset out & RF & XGBoost & MLP \\',r'\midrule']
for row in rows:
    model = {} if row[5]=='--' else dict(item.split(' ',1) for item in row[5].split(', '))
    assert not model or set(model)=={'RF','XGB','MLP'}
    parts.append(' & '.join([row[0],row[4]]+[model.get(m,'--') for m in ('RF','XGB','MLP')])+r' \\')
parts += [r'\bottomrule',r'\end{tabular*}',r'\end{table}']
(OUT/'tab_robust.tex').write_text('\n'.join(parts)+'\n')

# --------------------------------------------------------------------------- chance adjustment
a = pd.read_csv(R34 / '34_chance_adjusted_tests.csv')
nice_adj = {'raw (P3 as pre-registered)': 'raw (P3, pre-registered)', 'excess over chance': 'excess over chance',
            'normalized': 'normalized', 'none (no grouping)': 'none needed'}
rows = []
for r in a[a.test.isin(['P3', 'T1'])].itertuples():
    if r.test == 'P3':
        comp = 'NL-group minus Spearman-group' if 'NL' in r.scoring else 'twin-aware minus strict'
    else:
        who = r.label.split(':')[0].replace('covariate ', '')
        comp = f'{METHOD.get(who, who)}: twins of planted minus unplanted'
    adj = r.adjustment.replace('datasets with chance >= 0.5 removed', 'datasets with chance $\\geq 0.5$ removed')
    rows.append([comp, nice_adj.get(adj, adj), f'{r.n_pos}/{r.n_units}', fd(r.delta), fci(r.ci_lo, r.ci_hi), fp(r.p_exact)])
(OUT / 'tab_chance.tex').write_text(table(
    rows, ['Comparison', 'Scale', '$+$/$n$', r'$\Delta$', r'95\% CI', '$p$'], 'llrrll',
    r'Covariate drift, PB16: gain in KS precision when redundant or twin features are credited, raw and corrected '
    r'for chance per dataset (corrections post hoc, not pre-registered), and the share of twins of planted features '
    r'minus the share of twins of unplanted features in the top 10, which needs no grouping. Exact $p$, unadjusted.', 'tab:chance'))

# --------------------------------------------------------------------------- leave-one-out, RD3
l = pd.read_csv(R34 / '34_leave_one_out_31B.csv')
l = l[l.metric == 'precision']
rows = []
for tid in ['C1', 'C2', 'C3', 'C4', 'C5', 'C6']:
    fam_ = l[(l.left_out == 'family') & (l.test == tid)]
    ds_ = l[(l.left_out == 'dataset') & (l.test == tid)].sort_values('dropped')
    rows.append([tid, f'{int((fam_.p_holm_exact < 0.05).sum())}/{len(fam_)}',
                 f'{fd(fam_.delta.min(), 2)} to {fd(fam_.delta.max(), 2)}', f'{int((ds_.delta > 0).sum())}/{len(ds_)}',
                 ', '.join(fd(d, 2) for d in ds_.delta)])
(OUT / 'tab_loo31b.tex').write_text(table(
    rows, ['Test', 'Significant, one family out', r'$\Delta$ range', 'Positive, one dataset out',
           r'$\Delta$ without CICIDS / CSE / UNSW'], 'lllll',
    r'RD3 leave-one-out (strict precision; Holm over C1--C6 in each run). With eight families the smallest attainable '
    r'Holm-adjusted $p$ is 0.047; whether a test reaches it depends on the ranks and on the other tests of the '
    r'family, not only on the number of families in the predicted direction. With one dataset out '
    r'(five to seven families) significance is unreachable and only the sign is informative.', 'tab:loo31b'))

# --------------------------------------------------------------------------- appendix: every primary-unit test
prim = [('29', 'cell (pre-registered)', 'precision'), ('30', 'family x prevalence x seed (pre-registered)', 'precision'),
        ('31', 'family (pre-registered)', 'precision'), ('31B', 'family (pre-registered)', 'precision'),
        ('32A', 'cell (pre-registered)', 'precision'), ('32B', 'post batch (pre-registered)', 'precision'),
        ('33', 'dataset (pre-registered)', 'nl_group_precision')]
lines = [r'\begin{footnotesize}', r'\setlength{\tabcolsep}{3pt}', r'\begin{longtable}{@{}l>{\raggedright\arraybackslash}p{3.2cm}rrllll>{\raggedright\arraybackslash}p{1.75cm}@{}}',
         r'\caption{Every pre-registered test at its pre-registered unit and score (strict precision; NL-group '
         r'precision for PB16, AT16 and NS16). PB3 and PB6 use cells as units, as pre-registered, which assumes independent cells '
         r'(\cref{sec:stats}); RD1 uses family $\times$ prevalence $\times$ seed. Columns and marks as in \cref{tab:ledger} (without HL). '
         r'Hypothesis labels follow each pre-registration; the full wording is in the repository. '
         r"``fails (n.s.)'': the "
         r'predicted difference was not significant, so the test is inconclusive; it does not show the opposite.}'
         r'\label{tab:fullledger}\\', r'\toprule',
         r'Exp. & Test & $+$/$n$ & $\Delta$ & 95\% CI & $p$ & $p_{\mathrm{Holm}}$ & Floor & Verdict \\', r'\midrule',
         r'\endfirsthead', r'\toprule',
         r'Exp. & Test & $+$/$n$ & $\Delta$ & 95\% CI & $p$ & $p_{\mathrm{Holm}}$ & Floor & Verdict \\', r'\midrule',
         r'\endhead', r'\bottomrule', r'\endfoot']
for k, (nb, unit, metric) in enumerate(prim):
    sub = L[(L.notebook == nb) & (L.unit == unit) & (L.metric == metric)]
    if k:
        lines.append(r'\midrule')
    for r in sub.itertuples():
        lab = r.label.replace('R_SHAP', r'$\RS$').replace('R_W', r'$\RW$').replace('_', r'\_')
        lines.append(' & '.join([EXP[nb], f'{r.test} {lab}', f'{r.n_pos}/{r.n_units}', fd(r.delta),
                                 fci(r.ci_lo, r.ci_hi), fp(r.p_exact), fp(r.p_holm_exact), fp(r.holm_floor),
                                 short_verdict(r)]) + r' \\')
lines += [r'\end{longtable}', r'\end{footnotesize}']
(OUT / 'tab_fullledger.tex').write_text('\n'.join(lines) + '\n')

# =========================================================================== supplement (no new experiments)
# Written by update_code/supplementary_analyses.py from released raw files; see its docstring.
SUP = R34.parent / 'supplement'
DS = {'UNSW-NB15': 'UNSW-NB15', 'CICIDS2017': 'CICIDS2017', 'CSE-CIC-IDS2018': 'CSE-CIC-IDS2018'}
f2 = lambda v: f'{v:.2f}'

# --------------------------------------------------------------------------- shift size and prevalence
s = pd.read_csv(SUP / 'S_shift_size.csv')
rows, last = [], None
for r in s.itertuples():
    if last is not None and r.experiment != last:
        rows.append(r'\midrule')
    last = r.experiment
    kind = 'additive' if r.arm == 'covariate_add' else 'quantile'
    size = '1 SD' if kind == 'additive' else f'$\\tau={r.mag:.2f}$'
    rows.append([r.experiment, kind, size, f'{r.q:.2f}', f2(r.ks), f2(r.domshap_trees), f2(r.domshap_mlp),
                 f2(r.fslnet), fd(r.ks_minus_domshap_trees, 2), f'{r.datasets_ks_ahead}/{r.n_datasets}'])
(OUT / 'tab_shiftsize.tex').write_text(table(
    rows, ['Exp.', 'Shift', 'Size', '$q$', 'KS', 'dom-SHAP (trees)', 'dom-SHAP (MLP)', 'FSL-Net',
           r'KS $-$ dom-SHAP', 'KS ahead'], 'lllrrrrrrr',
    r'Covariate drift by shift size and prevalence $q$ (post hoc, from the released raw results; no new runs). '
    r'Strict precision@10, mean over datasets of the mean over cells; dom-SHAP (trees) is the average of RF and '
    r'XGBoost. KS ahead: datasets in which KS beats dom-SHAP (trees). PB3 and PB6 have three datasets each, so '
    r'no dataset-level test is possible; the PB16 rows are the conditions behind P1.', 'tab:shiftsize'))

# --------------------------------------------------------------------------- MLP under the Wasserstein reference
n = pd.read_csv(SUP / 'S_neural.csv')
rows = []
for ds in DS:
    d = n[n.dataset == ds].set_index('model')
    rows.append([DS[ds]] + [fd(d.loc[m, 'earlier_p050_mean'], 3) for m in ('rf', 'xgb', 'mlp')]
                + [fd(d.loc[m, 'rd3_p050_mean'], 3) for m in ('rf', 'xgb', 'mlp')]
                + [fd(d.loc['mlp', 'rd3_both_p_mean'], 3)])
GROUP = (r'& \multicolumn{3}{c}{Earlier runs, $p=0.50$} & \multicolumn{3}{c}{RD3, $p=0.50$} & RD3 \\' '\n'
         r'\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-8}' '\n')
(OUT / 'tab_neural.tex').write_text(table(
    rows, ['Dataset', 'RF', 'XGBoost', 'MLP', 'RF', 'XGBoost', 'MLP', r'MLP, both $p$'], 'lrrrrrrr',
    r'Domain-SHAP minus KS, precision@10 against $\RW$, by model class. Earlier runs: exploratory notebooks 13, 14 '
    r'and 25, whose roles could share rows (three seeds). RD3: the row-independent primary real-drift experiment '
    r'(five seeds). Positive values favour domain-SHAP.', 'tab:neural').replace(
    r'\toprule' '\n', r'\toprule' '\n' + GROUP, 1))

# --------------------------------------------------------------------------- earlier exploratory evidence (appendix)
g = pd.read_csv(SUP / 'S_geometry.csv').set_index('dataset')
rows = [[DS[d], str(int(g.loc[d, 'n_features'])), str(int(g.loc[d, 'n_nondegenerate'])),
         f2(g.loc[d, 'median_redundancy']), f"{g.loc[d, 'leakage_floor_size5']:g}",
         str(int(g.loc[d, 'rd3_groups_spearman090']))] for d in DS]
(OUT / 'tab_geometry.tex').write_text(table(
    rows, ['Dataset', '$d$', 'Non-degenerate', 'Median redundancy', 'Lowest leakage found', 'RD3 groups'],
    'lrrrrr',
    r'Redundancy geometry of the intrusion-detection features (earlier exploratory notebooks 07g, 07h, 09 and 23; '
    r'RD3 for the last column). Redundancy of a feature: its largest absolute Pearson correlation with another '
    r'feature. Non-degenerate: modal value on at most 90\% of rows and at least 20 distinct values. '
    r'Lowest leakage found: mean redundancy to features outside the set, for the best set of five non-degenerate '
    r'features among those examined; the searches differ between datasets and were not exhaustive. RD3 groups: redundancy groups at $|\rho_{\text{Spearman}}|\geq0.90$.',
    'tab:geometry', resize=False))

st = pd.read_csv(SUP / 'S_stability.csv')
sup = st[st.source.str.startswith('07d')]
pick = lambda m, meth, k: sup[(sup.model == m) & (sup.method == meth) & (sup.kind == k)]['mean'].item()
dom = st[st.source.str.startswith('25')]
dpick = lambda m, meth: dom[(dom.model == m) & (dom.method == meth)]['mean'].item()
u13 = st[st.source.str.startswith('13')]
upick = lambda m, meth: u13[(u13.model == m) & (u13.method == meth)]['mean'].item()
rows = [['Supervised RF, CICIDS2017, top 15', f2(pick('RandomForest', 'shap', 'self')),
         f2(pick('RandomForest', 'perm', 'self')), f2(pick('RandomForest', 'gain', 'self')),
         f2(pick('RandomForest', 'shap-perm', 'cross'))],
        ['Supervised XGBoost, CICIDS2017, top 15', f2(pick('XGBoost', 'shap', 'self')),
         f2(pick('XGBoost', 'perm', 'self')), f2(pick('XGBoost', 'gain', 'self')),
         f2(pick('XGBoost', 'shap-perm', 'cross'))],
        r'\midrule']
for dsn, fn in [('UNSW-NB15', upick), ('CSE-CIC-IDS2018', dpick)]:
    for m, nm in [('rf', 'RF'), ('xgb', 'XGBoost'), ('mlp', 'MLP')]:
        rows.append([f'Domain classifier {nm}, {dsn}, top 10', f2(fn(m, 'domain_shap')), f2(fn(m, 'perm_domain')),
                     '--', '--'])
rows.append(r'\midrule')
rows.append([r'KS on the same windows, CSE-CIC-IDS2018, top 10', r'\multicolumn{4}{l}{' + f2(dpick('rf', 'ks')) + '}'])
(OUT / 'tab_stability.tex').write_text(table(
    rows, ['Ranking', 'SHAP', 'Permutation', 'Gain', 'SHAP vs permutation'], 'lrrrr',
    r'Self-stability of feature rankings across seeds: mean pairwise Jaccard overlap of the top-$k$ sets '
    r'(earlier exploratory notebooks 07d, 13 and 25). Supervised: attack-versus-benign models on the three '
    r'post-drift days of CICIDS2017, five seeds. Domain classifier: pre-versus-post classifiers on the '
    r'family-arrival windows, three seeds, which redraw the windows; the last row is KS on the same windows. '
    r'Last column: overlap between the SHAP and permutation rankings of the same model.', 'tab:stability'))

e = pd.read_csv(SUP / 'S_explainer.csv')
rows = []
for ds in DS:
    for m, nm in [('rf', 'RF'), ('xgb', 'XGBoost'), ('mlp', 'MLP')]:
        r = e[(e.dataset == ds) & (e.model == m)].iloc[0]
        rows.append([DS[ds] if m == 'rf' else '', nm, str(int(r.n_runs)),
                     '--' if m == 'mlp' else f2(r.treeshap_precision_RW), f2(r.permshap_precision_RW),
                     '--' if m == 'mlp' else f'{r.spearman_tree_vs_perm_mean:.3f} ({r.spearman_tree_vs_perm_min:.3f})'])
(OUT / 'tab_explainer.tex').write_text(table(
    rows, ['Dataset', 'Model', 'Runs', 'TreeSHAP', 'Permutation SHAP', r'Spearman, mean (min)'], 'llrrrl',
    r'Explainer control (earlier exploratory notebooks 13b, 14 and 25b): domain-SHAP of the same domain classifier '
    r'computed with TreeSHAP and with the model-agnostic permutation explainer that the MLP uses. Precision@10 '
    r'against $\RW$; last column: rank correlation of the two importance vectors.', 'tab:explainer', resize=False))

# =========================================================================== Attempted flows in RD3 (post hoc audit)
# Counts from 31B_attempted_count.ipynb (results/31B_attempted, counts only, nothing refitted) and
# gaps recomputed from 31B_raw.csv with the trees rule of the 31B notebook. Skipped if the audit is absent.
ATT = R34.parent / '31B_attempted' / '31B_attempted_samples.csv'
if ATT.exists():
    a = pd.read_csv(ATT)
    big = lambda v: f'{int(v):,}'.replace(',', '{,}')
    pct = lambda num, den: f'{100 * num / den:.2f}\\%'
    rows = []
    for name, pre, post in [(r'$\RW$ samples', 'R_W pre', 'R_W post'),
                            ('Oracle training rows', 'oracle train pre', 'oracle train post'),
                            ('Oracle SHAP rows (explained)', 'oracle SHAP rows pre', 'oracle SHAP rows post'),
                            ('Evaluation windows', 'evaluation pre', 'evaluation post')]:
        both = a[a['sample'].isin([pre, post])]; po = a[a['sample'] == post]
        fa, fr = both.family_attempted.sum(), both.family_rows.sum()
        ba, br = both.baseline_attempted.sum(), both.baseline_rows.sum()
        mx = (po.family_attempted / po.family_rows).max()
        rows.append([name, f'{big(fa)}/{big(fr)}', pct(fa, fr), f'{100 * mx:.2f}\\%',
                     f'{big(ba)}/{big(br)}', pct(ba, br), f'{big(fa + ba)}/{big(fr + br)}', pct(fa + ba, fr + br)])
    GROUPH = (r'& \multicolumn{3}{c}{Arriving family} & \multicolumn{2}{c}{Background} & \multicolumn{2}{c}{All rows} \\' '\n'
              r'\cmidrule(lr){2-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}' '\n')
    t = table(rows, ['Sample', 'Flagged', 'Share', 'Max.\\ per sample', 'Flagged', 'Share', 'Flagged', 'Share'],
              'lrrrrrrr',
              r'Flows flagged \emph{Attempted} in the RD3 samples of the six CIC families (post hoc count from the saved '
              r'row indices; nothing was refitted). Counts are draws summed over families, both prevalences and, for the '
              r'evaluation windows, five seeds, so one flow can be counted more than once. Arriving family: the attack '
              r'rows of the arriving family, which occur only in post samples; Max.\ per sample: the largest share among '
              r'the arriving-family rows of a single post sample. Background: all other rows, pre and post together. '
              r'UNSW-NB15 has no such flag.', 'tab:attempted')
    t = t.replace(r'\midrule', r'\midrule', 1)
    t = t.replace(' & '.join(['Sample', 'Flagged', 'Share', 'Max.\\ per sample', 'Flagged', 'Share', 'Flagged', 'Share']) + r' \\',
                  GROUPH + ' & '.join(['Sample', 'Flagged', 'Share', 'Max.\\ per sample', 'Flagged', 'Share', 'Flagged', 'Share']) + r' \\')
    (OUT / 'tab_attempted.tex').write_text(t)

    raw = pd.read_csv(R34.parent / '31B_rerun' / '31B_raw.csv')
    raw['ref'] = np.where(raw.reference.str.startswith('R_SHAP'), 'R_SHAP', 'R_W')
    trees = raw[raw.model.isin(['rf', 'xgb']) | ((raw.model == 'none') & raw.reference.isin(['R_W', 'R_SHAP_rf', 'R_SHAP_xgb']))]
    def gap(unit, metric):
        piv = trees.groupby(unit + ['ref', 'method'])[metric].mean().unstack('method')
        d = (piv['domain_shap'] - piv['ks']).unstack('ref').dropna()
        return d['R_SHAP'] - d['R_W'], (np.sign(d['R_SHAP']) * np.sign(d['R_W']) < 0)
    GF, RF_ = {}, {}
    for metric in ('precision', 'group_precision'):
        GF[metric], RF_[metric] = gap(['dataset', 'family'], metric)
        GF[metric + 'p'], _ = gap(['dataset', 'family', 'p'], metric)
    ev = a[a['sample'] == 'evaluation post']
    DSN = {'unsw_nb15': 'UNSW-NB15', 'cicids2017': 'CICIDS2017', 'cse_cic_ids2018': 'CSE-CIC-IDS2018'}
    rows, last = [], None
    order = [('unsw_nb15', f) for f in ('Exploits', 'Fuzzers', 'Generic')] + \
            [('cicids2017', f) for f in ('DoS Hulk', 'DDoS')] + \
            [('cse_cic_ids2018', f) for f in ('DoS', 'DDoS', 'Infiltration', 'Bot')]
    for ds, fam in order:
        if last is not None and ds != last:
            rows.append(r'\midrule')
        e = ev[(ev.dataset == ds) & (ev.family == fam)]
        expo = ['--', '--'] if e.empty else [f'{big(e.family_attempted.sum())}/{big(e.family_rows.sum())}',
                                             f'{100 * (e.family_attempted / e.family_rows).max():.2f}\\%']
        cells = []
        for metric in ('precision', 'group_precision'):
            g = GF[metric + 'p']
            cells += [fd(g.loc[(ds, fam, 0.1)], 2), fd(g.loc[(ds, fam, 0.5)], 2), fd(GF[metric].loc[(ds, fam)], 3),
                      'yes' if RF_[metric].loc[(ds, fam)] else 'no']
        rows.append([DSN[ds] if ds != last else '', fam] + expo + cells)
        last = ds
    rows.append(r'\midrule')
    for lab, m in [('UNSW-NB15 (3 families)', lambda i: i[0] == 'unsw_nb15'), ('CIC (6 families)', lambda i: i[0] != 'unsw_nb15'),
                   ('All (9 families)', lambda i: True)]:
        cells = []
        for metric in ('precision', 'group_precision'):
            g, rv = GF[metric], RF_[metric]
            idx = [i for i in g.index if m(i)]
            cells += ['', '', fd(g.loc[idx].mean(), 3), f'{int(rv.loc[idx].sum())}/{len(idx)}']
        rows.append([r'\multicolumn{2}{l}{' + lab + '}', '', ''] + cells)
    GROUPH = (r'& & \multicolumn{2}{c}{Flagged, evaluation} & \multicolumn{4}{c}{Strict precision} & \multicolumn{4}{c}{Group precision} \\' '\n'
              r'\cmidrule(lr){3-4}\cmidrule(lr){5-8}\cmidrule(lr){9-12}' '\n')
    hdr = ['Dataset', 'Family', 'Draws', 'Max.', '$p=0.10$', '$p=0.50$', r'$\Gamma$', 'Rev.', '$p=0.10$', '$p=0.50$', r'$\Gamma$', 'Rev.']
    t = table(rows, hdr, 'llrrrrrlrrrl',
              r'Attempted exposure and the reference-switching gap by family (descriptive, post hoc). Flagged, evaluation: '
              r'flagged arriving-family rows over all arriving-family rows in the ten evaluation windows, and the largest '
              r'share in one window. $\Gamma$ by prevalence and over both prevalences (trees, as in C3); Rev.: winner '
              r'reversal. The two prevalences of a family share its rows and are not independent, and no test is made '
              r'on the subsets.', 'tab:attemptedfam')
    t = t.replace(' & '.join(hdr) + r' \\', GROUPH + ' & '.join(hdr) + r' \\')
    (OUT / 'tab_attemptedfam.tex').write_text(t)
    print('attempted audit: strict settings positive', int((GF['precisionp'] > 0).sum()), 'of', len(GF['precisionp']),
          '| group', int((GF['group_precisionp'] > 0).sum()), 'of', len(GF['group_precisionp']))

print('tables written:', sorted(p.name for p in OUT.glob('*.tex')))

# =========================================================================== follow-ups AT16 (notebook 52), NS16 (notebook 53)
# Read from the notebooks' own outputs in results/51-54_tables (tests, leave-one-dataset-out). Direction counts
# are the test rows' n_pos / n_neg / n_nonzero, which the exact-test code computes from differences rounded to 1e-10,
# so an exact tie is counted as a tie (the notebooks' separate direction files are not used: they misclassify ties).
FU = {'52': ('AT16', R34.parent / '51-54_tables'), '53': ('NS16', R34.parent / '51-54_tables')}
FU_LABEL = {
    'A1': 'Covariate: KS $>$ IG (MLP)', 'A2': 'Covariate: KS $>$ conditional SHAP',
    'A3': 'Dependency: IG (MLP) $>$ KS', 'A4': 'Dependency: conditional SHAP $>$ KS',
    'B1': 'Covariate: KS $>$ conditional permutation imp.', 'B2': 'Dependency: conditional permutation imp. $>$ KS',
    'B3': 'Covariate: IG vs permutation SHAP (MLP)', 'B4': 'Dependency: IG vs permutation SHAP (MLP)',
    'B5': 'Covariate: conditional vs marginal SHAP', 'B6': 'Dependency: conditional vs marginal SHAP',
    'B7': 'Covariate: interventional vs path TreeSHAP (XGBoost)',
    'B8': 'Covariate: conditional SHAP gains more from NL groups',
    'T1': 'Covariate: KS $>$ domain-SHAP (MLP)', 'T2': 'Covariate: KS $>$ domain-SHAP (ResNet)',
    'T3': 'Covariate: KS $>$ domain-SHAP (FT-Transformer)', 'T4': 'Weakest covariate shifts: KS $>$ domain-SHAP (trees)',
    'T5': 'Strongest covariate shifts: KS $>$ domain-SHAP (trees)',
    'U1': 'Dependency: domain-SHAP $>$ KS (MLP)', 'U2': 'Dependency: domain-SHAP $>$ KS (ResNet)',
    'U3': 'Dependency: domain-SHAP $>$ KS (FT-Transformer)', 'U4': 'Covariate: KS $>$ IG (MLP)',
    'U5': 'Covariate: KS $>$ IG (ResNet)', 'U6': 'Covariate: KS $>$ IG (FT-Transformer)',
    'U7': 'Dependency: domain-SHAP $>$ KS (trees)', 'U8': 'KS lead larger at strongest than weakest shifts (trees)',
    'U9': 'Weakest covariate shifts: KS $>$ domain-SHAP (neural)'}
NO_DIRECTION = {'B3': ('IG', 'permutation SHAP'), 'B4': ('IG', 'permutation SHAP'),
                'B5': ('conditional', 'marginal'), 'B6': ('conditional', 'marginal'),
                'B7': ('interventional', 'path')}


def holm_floor(floors, i):
    """Smallest Holm-adjusted p that test i can attain, every test at or above its own floor and in any order:
    the tests ranked ahead of i (any subset, best placed in increasing order of floor) enter Holm's running maximum."""
    m = len(floors)
    others = [j for j in range(m) if j != i]
    best = np.inf
    for mask in range(2 ** len(others)):
        ahead = sorted(floors[others[b]] for b in range(len(others)) if mask >> b & 1)
        seq = ahead + [floors[i]]
        run = np.maximum.accumulate(np.array(seq))           # p-values must be non-decreasing along the order
        best = min(best, max((m - k) * run[k] for k in range(len(seq))))
    return min(best, 1.0)


def fu_tests(nb):
    t = pd.read_csv(FU[nb][1] / f'{nb}_tests.csv')
    t = t[t.analysis.str.startswith('dataset')].copy()
    t['code'] = t.test.str.split().str[0]
    t['n_tie'] = t.n_units - t.n_nonzero
    t['holm_floor'] = np.nan
    for (fam, met), g in t.groupby(['family', 'metric']):
        fl = g.floor.to_numpy()
        for k, idx in enumerate(g.index):
            t.loc[idx, 'holm_floor'] = holm_floor(fl, k)
    return t


def fu_verdict(r):
    if r.code in NO_DIRECTION:
        if r.p_holm >= 0.05:
            return 'n.s.'
        a, b = NO_DIRECTION[r.code]
        return '\\hspace{0pt}' + f'{a if r.delta > 0 else b} higher'   # lets TeX hyphenate a long first word
    if r.p_holm < 0.05 and r.delta > 0:
        return 'holds'
    return 'fails (n.s.)' if r.p_holm >= 0.05 else 'fails'


FT = {nb: fu_tests(nb) for nb in FU}
FL = {nb: pd.read_csv(FU[nb][1] / f'{nb}_leave_one_dataset_out.csv') for nb in FU}
rows = []
HEAD = {'52': r'\multicolumn{9}{@{}l}{\emph{AT16: attribution methods of one domain classifier}} \\',
        '53': r'\multicolumn{9}{@{}l}{\emph{NS16: neural domain classifiers and covariate shift size}} \\'}
for nb, codes in [('52', ['A1', 'A2', 'A3', 'A4']), ('53', ['T1', 'T2', 'T3', 'T4', 'T5'])]:
    t = FT[nb]
    if rows:
        rows.append(r'\midrule')
    rows.append(HEAD[nb])
    for c in codes:
        v = {m: t[(t.code == c) & (t.metric == m)].iloc[0] for m in ['nl_group_precision', 'precision', 'group_precision']}
        p = v['nl_group_precision']
        lo = FL[nb][FL[nb].test.str.split().str[0] == c]
        sig = int(((lo.p_holm < 0.05) & (lo.delta > 0)).sum())
        worst = '' if sig == len(lo) else f', worst {fp(lo.p_holm.max())}'
        rows.append([f'{c} {FU_LABEL[c]}', f'{p.n_pos}/{p.n_tie}/{p.n_neg}', fd(p.delta), fci(p.ci_lo, p.ci_hi),
                     fp(p.p_holm), fp(v['precision'].p_holm), fp(v['group_precision'].p_holm),
                     f'{sig}/{len(lo)}{worst}', fu_verdict(p)])
(OUT / 'tab_followup.tex').write_text(table(
    rows, ['Test', '$+$/tie/$-$', r'$\Delta$', r'95\% CI', r'$p_{\mathrm{Holm}}$', 'Strict', 'Spearman-gr.',
           'One dataset out', 'Verdict'],
    '@{}lrrlllllr@{}',
    r'Primary tests of the two follow-up experiments on the 16 PB16 datasets (new planted sets; dataset level, '
    r'NL-group precision@10). $+$/tie/$-$: datasets with a positive, zero and negative difference. $\Delta$: mean '
    r'difference (0.10 is 10 percentage points). CI and $p$ as in \cref{tab:ledger}; Holm over the four primary '
    r'tests of AT16 and, separately, the five of NS16. Strict, Spearman-gr.: Holm-adjusted $p$ of the same test '
    r'under strict and Spearman-group precision. One dataset out: runs out of 16 that stay positive and significant '
    r'(Holm within each run). AT16, NS16 and PB16 share their datasets, so these are not independent replications.',
    'tab:followup'))

# --------------------------------------------------------------------------- full ledger: append AT16 and NS16
fl = (OUT / 'tab_fullledger.tex').read_text().split('\n')
end = fl.index(r'\end{longtable}')
add = []
for nb in FU:
    t = FT[nb][FT[nb].metric == 'nl_group_precision']
    add.append(r'\midrule')
    for r in t.itertuples():
        add.append(' & '.join([FU[nb][0], f'{r.code} {FU_LABEL[r.code]}', f'{r.n_pos}/{r.n_units}', fd(r.delta),
                               fci(r.ci_lo, r.ci_hi), fp(r.p), fp(r.p_holm), fp(r.holm_floor), fu_verdict(r)]) + r' \\')
fl = fl[:end] + add + fl[end:]
(OUT / 'tab_fullledger.tex').write_text('\n'.join(fl))
