#!/usr/bin/env python3
"""Two post hoc checks of the paper, from the released hit counts. Neither was pre-registered.

    python posthoc_reference_checks.py <results folder>

1. Sections 6.2 and S6: lead of domain-SHAP (mean of the two tree models) over KS when only the tree model behind the
   SHAP reference changes, on the nine attack families (58_raw.csv) and the 15 other datasets (57_raw.csv).
2. Section 5: planted drift (55_raw.csv, 55_vs_reference.csv), cases in which the Wasserstein reference and the
   SHAP reference of the localizer's own model class name opposite winners. Cases are pooled over datasets.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RES = Path(sys.argv[1])
TREES = ('rf', 'xgb')


def leads(raw, column, levels, unit):
    """mean lead per unit under each reference; the levels between cell and unit are averaged in turn"""
    r = raw.assign(v=raw[column] / raw.K)
    cell = r.pivot_table(index=levels, columns=['localizer', 'reference'], values='v', aggfunc='first')
    out = {}
    for ref in TREES:
        x = sum(cell[f'domain_shap_{m}', f'R_SHAP_{ref}'] for m in TREES) / 2 - cell['ks', f'R_SHAP_{ref}']
        for n in range(len(levels) - 1, unit - 1, -1):
            x = x.groupby(level=levels[:n]).mean()
        out[ref] = x.round(10)
    return pd.DataFrame(out)


a = pd.read_csv(RES / '58/58_raw.csv')
b = pd.read_csv(RES / '57/57_raw.csv', dtype={'draw': str})
b = b[(b.features == 'all') & (b.draw == 'original')]
fam, ds = (['dataset', 'family', 'p', 'seed'], 2), (['dataset', 'event', 'p', 'seed'], 1)
print('1. Lead of domain-SHAP over KS by the model of the SHAP reference (random forest, XGBoost)')
for name, raw, (lv, unit) in (('nine families, all features', a[a.arm == 'full'], fam),
                              ('nine families, reduced sets', a[a.arm == 'reduced'], fam),
                              ('15 other datasets', b, ds)):
    for score, column in (('strict', 'hits'), ('group', 'group_hits')):
        x = leads(raw, column, lv, unit)
        flip = x[x.rf * x.xgb < 0]
        print(f'   {name:29s} {score:6s} {x.rf.mean():+.3f} {x.xgb.mean():+.3f}   winner differs in {len(flip)} of {len(x)}',
              sorted({i[0] if isinstance(i, tuple) else i for i in flip.index}))

raw = pd.read_csv(RES / '55/55_raw.csv')
key = ['dataset', 'di', 'ci', 'arm', 'q', 'mag', 'rep']
truth = raw[raw.kind == 'localizer'].pivot_table(index=key, columns='name', values='hits10')
hits = pd.read_csv(RES / '55/55_vs_reference.csv').pivot_table(index=key, columns=['localizer', 'reference'], values='hits')
print('2. Opposite verdicts of the two references on planted drift')
for drift, best, side in (('covariate', 'W', -1), ('dependency', 'S', 1)):
    rows = []
    for m in TREES:
        d = f'domain_shap_{m}'
        v = pd.DataFrame({'T': np.sign(truth[d] - truth['ks']),
                          'W': np.sign(hits[d, 'R_W'] - hits['ks', 'R_W']),
                          'S': np.sign(hits[d, f'R_SHAP_{m}'] - hits['ks', f'R_SHAP_{m}'])})
        rows.append(v[v.index.get_level_values('arm').str.startswith(drift) & (v['T'] != 0)])
    v = pd.concat(rows)
    o = v[v.W * v.S < 0]
    print(f'   {drift:10s} decided cases {len(v)} (the usual winner wins {(v["T"] == side).sum()}); opposite verdicts {len(o)}: '
          f'Wasserstein right {(o.W == o["T"]).sum()}, SHAP right {(o.S == o["T"]).sum()}, constant rule right {(o["T"] == side).sum()}')
