#!/usr/bin/env python3
"""Add the two primary tests of XN15 (notebook 57) to the two ledger tables.

    python make_tables_xn15.py <57_tests.csv> <folder with audit56_lib.py> <tables folder>

Run after make_tables_followups.py. The numbers come from the released file; nothing is typed by hand.
"""
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import pandas as pd
sys.path.insert(0, sys.argv[2])
import audit56_lib as S


def half_up(v, k=3):
    """v with k decimals; an exact half is rounded away from zero, which Python's own formatting does not guarantee."""
    return Decimal(repr(round(float(v), 9))).quantize(Decimal(1).scaleb(-k), ROUND_HALF_UP)


T, OUT = pd.read_csv(sys.argv[1]), Path(sys.argv[3])
LAB = ['H1 Lead over KS, other-model SHAP (no direction)', 'H2 Same-model minus other-model SHAP (no direction)']
FL = S.holm_floor([S.floor_p(int(n)) for n in T.n_nonzero])
VER = {'positive': ('lead $>0$', 'effect $>0$'), 'negative': ('lead $<0$', 'effect $<0$')}


def fp(p):
    if p >= 0.001:
        return f'{half_up(p)}'
    m, e = f'{p:.1e}'.split('e')
    return f'${m}{{\\times}}10^{{{int(e)}}}$'


def rows(hl):
    out = []
    for i, r in enumerate(T.itertuples()):
        c = ['XN15', LAB[i], f'{r.n_pos}/{r.n_units}', f'${half_up(r.mean):+}$'] + ([f'${half_up(r.hl):+}$'] if hl else [])
        c += [f'$[{half_up(r.ci_lo, 2):+}, {half_up(r.ci_hi, 2):+}]$', fp(r.p), fp(r.p_holm), fp(float(FL[i])), VER[r.verdict][i]]
        out.append(' & '.join(c) + r' \\')
    return out


# Apply the final caption text after the other series have been added.
# Only labels and captions come from this mapping. Each numeric row is built from the release.
CAP = {'tab_ledger.tex': "\\caption{Pre-registered tests the conclusions rest on. Units: datasets (PB16, NL-group precision), attack families (RD3 and XR9, strict precision), gas-sensor batches (GAS, strict precision) and datasets (ND15, RA16 and XN15, strict precision). $+$/$n$: units with a positive difference. $\\Delta$: mean difference. HL: Hodges--Lehmann estimate of the signed-rank location shift (pseudo-median); the 95\\% CI is for this shift, not for $\\Delta$. $p$: exact two-sided signed-rank test (\\cref{sec:stats}). $p_{\\mathrm{Holm}}$: Holm-adjusted within the pre-registered family (PB16 primary: P1--P3; PB16 exploratory: S1--S5; RD3: C1--C6 and, separately, the nine per-model tests; GAS: eight tests; ND15: N1--N3; XR9: A1--A2 and, separately, E1--E6; RA16: P1--P4; XN15: H1--H2). RA16's P1 to P4 are its own tests, not those of PB16; own: SHAP reference of the localizer's own model class. Floor: the smallest Holm-adjusted $p$ the test could attain over every order its family allows; $^\\dagger$: the floor is above 0.05. ``holds (n.s.)'' marks a prediction of no difference or no advantage that counts as holding under the pre-registered rule because the test is not significant; it does not establish equivalence. $^\\ddagger$: descriptive only; the groupings are nested, so this difference cannot be negative (\\cref{sec:res-redundancy}). Test names are those of the pre-registrations: the circularity gap of C3 is the reference-switching gap of \\cref{def:gap}.}", 'tab_fullledger.tex': "\\caption{Every pre-registered test at its pre-registered unit and score (strict precision; NL-group precision for PB16, AT16 and NS16). PB3 and PB6 use cells as units, as pre-registered, which assumes independent cells (\\cref{sec:stats}); RD1 uses family $\\times$ prevalence $\\times$ seed. ND15, RA16 and XN15 use the dataset and XR9 the attack family. Holm families: ND15 N1--N3 and X1--X9, XR9 A1--A2 and E1--E6, RA16 P1--P4 and X1--X8, XN15 H1--H2; own/other: reference from the same/other tree model as the localizer. Columns and marks as in \\cref{tab:ledger} (without HL). Hypothesis labels follow each pre-registration; the full wording is in the repository. ``fails (n.s.)'': the predicted difference was not significant, so the test is inconclusive; it does not show the opposite. $^\\ddagger$: descriptive only; the groupings are nested, so this difference cannot be negative (\\cref{sec:res-redundancy}).}\\label{tab:fullledger}\\\\"}
for name, hl in (('tab_ledger.tex', True), ('tab_fullledger.tex', False)):
    t = (OUT / name).read_text()
    assert 'XN15 &' not in t, 'already added'
    captions = [s for s in t.splitlines() if s.startswith(r'\caption')]
    assert len(captions) == 1 and 'ND15 &' in t and 'XR9 &' in t and 'RA16 &' in t
    t = t.replace(captions[0], CAP[name])
    end = '\\bottomrule' if hl else '\\end{longtable}'
    assert t.count(end) == 1
    (OUT / name).write_text(t.replace(end, '\n'.join(['\\midrule'] + rows(hl)) + '\n' + end))
print('\n'.join(rows(True)))
