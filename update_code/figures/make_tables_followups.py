#!/usr/bin/env python3
"""Add the tests of ND15 (notebook 51), XR9 (54) and RA16 (55) to the two ledger tables.

    python make_tables_followups.py <56_ledger.csv> <tables folder>

Run after make_tables.py. The numbers come from the ledger recomputed by notebook 56; nothing is typed by hand.
It also writes the audited interval of P2 (PB16), which make_tables.py takes from 34_ledger.csv.
"""
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import pandas as pd


def half_up(v, k=3):
    """v with k decimals; an exact half is rounded away from zero, which Python's own formatting does not guarantee."""
    return Decimal(repr(round(float(v), 9))).quantize(Decimal(1).scaleb(-k), ROUND_HALF_UP)


L, OUT = pd.read_csv(sys.argv[1]), Path(sys.argv[2])
RS, RW = r'$\RS$', r'$\RW$'
RP, RC, G = r'$R_{\mathrm{PI}}$', r'$R_{\mathrm{COND}}$', r'$\Gamma$'
ND = {'N1': r'$\Gamma>0$ (trees)', 'N2': f'{RS}: domain-SHAP $>$ KS (trees)', 'N3': f'{RW}: KS $>$ domain-SHAP (trees)',
      'X1': r'$\Gamma>0$ (RF)', 'X2': r'$\Gamma>0$ (XGBoost)', 'X3': r'$\Gamma>0$ (MLP)',
      'X4': f'{RW}: FSL-Net vs KS (no direction)', 'X5': f'{RW}: KS $>$ explanation shift',
      'X6': f'{RW}: domain-SHAP $>$ dual', 'X7': f'conditional KS vs KS: gap from {RW} to {RC}',
      'X8': f'Integrated Gradients vs KS (MLP): {G}', 'X9': f'conditional SHAP vs KS (XGBoost): {G}'}
XR = {'A1': 'Gap, other-model SHAP (no direction)', 'A2': 'Gap, other-model permutation (no direction)',
      'E1': 'Same-model minus other-model SHAP gap', 'E2': 'Gap, other-model SHAP (RF localizer)',
      'E3': 'Gap, other-model SHAP (XGBoost localizer)', 'E4': 'Gap, tree SHAP references (MLP localizer)',
      'E5': 'Gap, same-model permutation', 'E6': 'Other-model SHAP gap minus permutation gap'}
RA = {'P1': f'Covariate, recovery: {RW} $>$ {RS}', 'P2': f'Dependency, recovery: {RS} $>$ {RW}',
      'P3': f'Covariate, wrong winner: {RS} (own) $>$ {RW}', 'P4': f'Dependency, wrong winner: {RW} $>$ {RS} (own)',
      'X1': f'Dependency, recovery: {RP} $>$ {RW}', 'X2': f'Dependency, recovery: {RC} $>$ {RW}',
      'X3': f'Covariate, recovery: {RW} $>$ {RP}', 'X4': f'Dependency, recovery: {RP} vs {RS} (no direction)',
      'X5': f'Dependency, wrong winner: {RW} $>$ {RP} (other)', 'X6': f'Covariate, wrong winner: {RP} (other) vs {RW} (no direction)',
      'X7': f'Covariate, wrong for domain-SHAP: {RS} $>$ {RW}', 'X8': f'Dependency, wrong for KS: {RW} $>$ {RS}'}


def fp(p):
    if p >= 0.001:
        return f'{half_up(p)}'
    m, e = f'{p:.1e}'.split('e')
    return f'${m}{{\\times}}10^{{{int(e)}}}$'


def fd(v):
    return f'${half_up(v):+}$'


def verdict(exp, r):
    if exp == 'ND15' and r.test == 'X4' or exp == 'RA16' and r.test == 'X4':
        return 'n.s.'
    if exp == 'RA16' and r.test == 'X6':
        return f'{RP} higher'
    if exp == 'XR9':
        return 'gap $>0$' if r.new_p_holm < 0.05 else 'n.s.'
    assert r.new_verdict == 'holds', (exp, r.test, r.new_verdict)
    return 'holds'


def rows(exp, d, lab, hl):
    out = []
    for r in d.itertuples():
        c = [exp, f'{r.test} {lab[r.test]}', f'{int(r.new_n_pos)}/{int(r.new_n_units)}', fd(r.new_mean)]
        if hl:
            c.append(fd(r.new_hl))
        c += [f'$[{half_up(r.new_ci_lo, 2):+}, {half_up(r.new_ci_hi, 2):+}]$', fp(r.new_p), fp(r.new_p_holm), fp(r.new_holm_floor), verdict(exp, r)]
        out.append(' & '.join(c) + r' \\')
    return out


S = [('ND15', L[(L.source == '51') & (L.unit == 'dataset (primary)') & (L.metric == 'precision')], ND, ['N1', 'N2', 'N3']),
     ('XR9', L[(L.source == '54 (path 1)') & (L.metric == 'strict')], XR, ['A1', 'A2', 'E1']),
     ('RA16', L[(L.source == '55 (path 1)') & L.metric.str.startswith(('primary', 'exploratory'))], RA, ['P1', 'P2', 'P3', 'P4'])]
p2 = L[(L.source == '34 ledger (33)') & (L.test == 'P2') & (L.metric == 'nl_group_precision') & (L.unit == 'dataset (pre-registered)')].iloc[0]
new_ci = f'$[{half_up(p2.new_ci_lo, 2):+}, {half_up(p2.new_ci_hi, 2):+}]$'
for name, hl in (('tab_ledger.tex', True), ('tab_fullledger.tex', False)):
    t = (OUT / name).read_text()
    assert 'ND15 &' not in t, 'already added: run make_tables.py first'
    add = []
    for exp, d, lab, keep in S:
        assert len(d) == len(lab)
        add += ['\\midrule'] + rows(exp, d[d.test.isin(keep)] if hl else d, lab, hl)
    end = '\\bottomrule' if hl else '\\end{longtable}'      # the long table keeps its bottom rule in the footer
    assert t.count(end) == 1
    t = t.replace(end, '\n'.join(add) + '\n' + end)
    lines = t.split('\n')
    k = [i for i, s in enumerate(lines) if s.startswith('PB16 & P2 ')]
    assert len(k) == 1 and '$[+0.01, +0.10]$' in lines[k[0]]
    lines[k[0]] = lines[k[0]].replace('$[+0.01, +0.10]$', new_ci)
    (OUT / name).write_text('\n'.join(lines))
print('added', [len(d) for _, d, _, _ in S], 'P2 interval', new_ci)
