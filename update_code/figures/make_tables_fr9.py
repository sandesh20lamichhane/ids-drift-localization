#!/usr/bin/env python3
"""Table of FR9 (notebook 58): attack families without artefact and coded features.

    python make_tables_fr9.py <58_raw.csv> <tables folder>

Every value is computed from the released hit counts as an exact fraction; nothing is typed by hand.
"""
import sys
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as F
from pathlib import Path
import pandas as pd


def half_up(v, k=3):
    """v with k decimals; an exact half is rounded away from zero, which Python's own formatting does not guarantee."""
    return Decimal(repr(round(float(v), 9))).quantize(Decimal(1).scaleb(-k), ROUND_HALF_UP)


raw = pd.read_csv(sys.argv[1])
H = {tuple(r[:7]): (int(r[7]), int(r[8])) for r in raw[['dataset', 'family', 'p', 'seed', 'arm', 'localizer', 'reference', 'hits', 'group_hits']].itertuples(index=False)}
FAM = list(raw[['dataset', 'family']].drop_duplicates().itertuples(index=False, name=None))
P, SEEDS, K, OTHER = sorted(raw.p.unique()), sorted(raw.seed.unique()), 10, {'rf': 'xgb', 'xgb': 'rf'}


def lead(q, fam, arm, score, models=('rf', 'xgb')):
    """Domain-SHAP minus KS under one reference: W Wasserstein, M same-model SHAP, C SHAP of the other tree model."""
    s = 0
    for m in models:
        ref = {'W': 'R_W', 'M': f'R_SHAP_{m}', 'C': f'R_SHAP_{OTHER[m]}'}[q]
        s += sum(H[(*fam, p, sd, arm, f'domain_shap_{m}', ref)][score] - H[(*fam, p, sd, arm, 'ks', ref)][score] for p in P for sd in SEEDS)
    return F(s, K * len(P) * len(SEEDS) * len(models))


mean = lambda x: sum(x, F(0)) / len(x)
fmt = lambda x: '$0$' if x == 0 else f'${half_up(x):+}$'
out = []
for ds, name in (('unsw_nb15', 'UNSW-NB15'), ('cicids2017', 'CICIDS2017'), ('cse_cic_ids2018', 'CSE-CIC-IDS2018')):
    fams = [f for f in FAM if f[0] == ds]
    for label, fs in [(f'{name} ({len(fams)} families)', fams)] + ([(f'\\quad {f[1]}', [f]) for f in fams] if ds == 'unsw_nb15' else []):
        v = [mean([lead('C', f, a, s, m) for f in fs]) for a, s, m in (('full', 0, ('rf', 'xgb')), ('reduced', 0, ('rf', 'xgb')), ('reduced', 0, ('rf',)), ('reduced', 0, ('xgb',)), ('full', 1, ('rf', 'xgb')), ('reduced', 1, ('rf', 'xgb')))]
        out.append(' & '.join([label] + [fmt(x) for x in v]) + r' \\')
con = []
for label, a, b in (('SHAP same model minus $\\RW$ (gap $\\Gamma$)', 'M', 'W'), ('SHAP same model minus other model (matching)', 'M', 'C'), ('SHAP other model minus $\\RW$', 'C', 'W')):
    c = []
    for s, arm in ((0, 'full'), (0, 'reduced'), (1, 'full'), (1, 'reduced')):
        x = [lead(a, f, arm, s) - lead(b, f, arm, s) for f in FAM]
        c.append(f'{fmt(mean(x))} ({sum(y > 0 for y in x)}/9)')
    con.append(' & '.join([label, c[0], c[1], '', '', c[2], c[3]]) + r' \\')
r = []
for s, arm in ((0, 'full'), (0, 'reduced'), (1, 'full'), (1, 'reduced')):
    r.append(f"{sum(lead('M', f, arm, s) * lead('W', f, arm, s) < 0 for f in FAM)}/9")
con.append(' & '.join(['Winner reversals, $\\RW$ to SHAP same model', r[0], r[1], '', '', r[2], r[3]]) + r' \\')
tex = r"""\begin{table}[t]
\centering\small
\caption{Attack families with all features and with the reduced sets of FR9 (eight of 42 features removed from UNSW-NB15, three of 82 from each CIC dataset). Top: lead of domain-SHAP over KS under the SHAP reference of the other tree model; positive values favour domain-SHAP. RF and XGB: the random forest or XGBoost is the localizer and the other model the reference. Bottom: change of the lead between two references, mean over the nine families, with the number of families in which it is positive. With the reduced sets, two families are ties under $\RW$ and group precision. Descriptive; no tests}
\label{tab:fr9}
\resizebox{\textwidth}{!}{%
\begin{tabular}{@{}lrrrrrr@{}}
\toprule
 & \multicolumn{4}{c}{Strict precision} & \multicolumn{2}{c}{Group precision} \\
\cmidrule(lr){2-5}\cmidrule(l){6-7}
 & All & Reduced & RF, reduced & XGB, reduced & All & Reduced \\
\midrule
\multicolumn{7}{@{}l}{\emph{Cross-model lead of domain-SHAP over KS}} \\
""" + '\n'.join(out) + r"""
\midrule
\multicolumn{7}{@{}l}{\emph{All nine families}} \\
""" + '\n'.join(con) + r"""
\bottomrule
\end{tabular}}
\end{table}
"""
(Path(sys.argv[2]) / 'tab_fr9.tex').write_text(tex)
print(tex)
