"""Power simulation for notebooks 51-53 (Paper 1, second revision round).

Run before the pre-registrations PREREG_51/52/53 were committed; its printed
tables are copied into them. Usage:
    python 50_power_simulation.py --out update_code/results/50

Inputs are the effect sizes and variance components measured in notebooks
31B (real drift, IDS) and 33 (planted, 16 datasets), hard-coded below with
their source, so the script needs no data files.

Model. Unit u (a dataset) has a true mean difference mu_u ~ N(mu, tau^2);
it contributes c cells with difference mu_u + e, e ~ N(0, sigma_w^2), each
cell rounded to the precision grid of its K (steps of 1/K, both methods
scored on the same cell, so the difference moves in steps of 1/K). The test
is the exact two-sided signed-rank test on the unit means. Reported: the
rejection rate at alpha = 0.05/m (the first Holm step for m tests, the
binding one when one test is far from the others) and at 0.05, the false
positive rate when mu = 0, and the cell-level test's false positive rate
when cells are wrongly treated as independent.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dmkd_lib_ext as E  # noqa: E402

REPS = 2000

# measured inputs (see the docstring)
IDS_31B = {'gap_mean': 0.294, 'gap_sd_family': 0.183, 'within_family_sd_seed': 0.142,
           'C1_dz_family': 1.23, 'C2_dz_family': 1.14, 'gap_dz_family': 1.60}
NB33 = {'P1_dz_dataset': 2.85, 'P2_dz_dataset': 0.51, 'cell_sd_within_P1': 0.137,
        'cell_sd_within_P2': 0.198, 'P1_mlp_dz_dataset': 1.76}


def _pvals_table(n):
    """Exact two-sided p for every attainable rank sum, n units, no ties."""
    pr = E._null_dist(2 * np.arange(1, n + 1))[0]
    tot = len(pr) - 1
    mu = tot / 2
    k = np.arange(tot + 1)
    return np.array([pr[np.abs(k - mu) >= abs(t - mu) - 1e-9].sum() for t in k])


def simulate(n_units, cells, mu, tau, sigma_w, K, alpha, rng, reps=REPS):
    """Rejection rate of the unit-level exact test and of a cell-level test."""
    rej_unit = rej_cell = 0
    for _ in range(reps):
        mu_u = rng.normal(mu, tau, n_units)
        cell = mu_u[:, None] + rng.normal(0, sigma_w, (n_units, cells))
        cell = np.round(cell * K) / K
        unit = cell.mean(1)
        p_unit = E.exact_signed_rank(unit)[0]
        rej_unit += p_unit <= alpha
        x = cell.ravel()
        x = x[x != 0]
        if len(x) > 0:
            from scipy.stats import wilcoxon
            rej_cell += wilcoxon(x).pvalue <= alpha
    return rej_unit / reps, rej_cell / reps


def mde(n_units, cells, tau, sigma_w, K, alpha, target, rng, grid):
    for mu in grid:
        if simulate(n_units, cells, mu, tau, sigma_w, K, alpha, rng, reps=600)[0] >= target:
            return float(mu)
    return np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='results/50')
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2050)
    rows = []

    # ---------------- notebook 51: real drift, 15 datasets ----------------
    # cells per dataset: events (1-2) x prevalence (2) x seeds (3) = 6-12; 8 used here.
    # between-dataset sd tau and within-dataset cell sd from 31B (family level / seed level);
    # K = 5 (the median of the datasets' K); m = 3 primary tests.
    for n in [12, 15]:
        for tau in [0.12, 0.18, 0.25]:
            for mu in [0.0, 0.05, 0.10, 0.15, 0.20, 0.30]:
                for alpha, lab in [(0.05 / 3, 'alpha/3'), (0.05, 'alpha')]:
                    pu, pc = simulate(n, 8, mu, tau, IDS_31B['within_family_sd_seed'], 5, alpha, rng)
                    rows.append({'notebook': '51 real drift', 'units': n, 'cells_per_unit': 8, 'tau': tau,
                                 'sigma_w': IDS_31B['within_family_sd_seed'], 'K': 5, 'mu': mu,
                                 'dz_unit_approx': mu / np.sqrt(tau ** 2 + IDS_31B['within_family_sd_seed'] ** 2 / 8),
                                 'alpha': lab, 'power_unit_test': pu, 'rejection_cell_test': pc})
    # ---------------- notebooks 52 and 53: planted, 16 datasets ----------------
    # 52: 16 cells per dataset and drift type (8 conditions x 2 seeds) -> 8 per drift type; m = 4
    # 53: 12 covariate cells per dataset (one seed) for each architecture; the weakest and strongest
    #     tiers have 4 cells each (2 shift types x 2 prevalences); m = 5
    for nb, cells, m in [('52 attribution', 8, 4), ('53 tier (4 cells)', 4, 5), ('53 architecture (12 cells)', 12, 5)]:
        for tau in [0.06, 0.11, 0.18]:
            for mu in [0.0, 0.03, 0.05, 0.08, 0.12, 0.17]:
                for alpha, lab in [(0.05 / m, f'alpha/{m}'), (0.05, 'alpha')]:
                    pu, pc = simulate(16, cells, mu, tau, NB33['cell_sd_within_P2'], 10, alpha, rng)
                    rows.append({'notebook': nb, 'units': 16, 'cells_per_unit': cells, 'tau': tau,
                                 'sigma_w': NB33['cell_sd_within_P2'], 'K': 10, 'mu': mu,
                                 'dz_unit_approx': mu / np.sqrt(tau ** 2 + NB33['cell_sd_within_P2'] ** 2 / cells),
                                 'alpha': lab, 'power_unit_test': pu, 'rejection_cell_test': pc})
    tab = pd.DataFrame(rows)
    tab.to_csv(out / '50_power.csv', index=False)

    # minimum detectable mean difference (80% and 90% power, first Holm step)
    mrows = []
    for nb, n, cells, sw, K, m, taus in [('51 real drift', 15, 8, IDS_31B['within_family_sd_seed'], 5, 3, [0.12, 0.18, 0.25]),
                                         ('52 attribution', 16, 8, NB33['cell_sd_within_P2'], 10, 4, [0.06, 0.11, 0.18]),
                                         ('53 tier', 16, 4, NB33['cell_sd_within_P2'], 10, 5, [0.06, 0.11, 0.18]),
                                         ('53 architecture', 16, 12, NB33['cell_sd_within_P2'], 10, 5, [0.06, 0.11, 0.18])]:
        for tau in taus:
            for target in [0.8, 0.9]:
                mrows.append({'notebook': nb, 'units': n, 'cells_per_unit': cells, 'tau': tau, 'alpha': f'0.05/{m}',
                              'target_power': target,
                              'mde_mean_difference': mde(n, cells, tau, sw, K, 0.05 / m, target, rng,
                                                         np.round(np.arange(0.01, 0.61, 0.01), 2))})
    mt = pd.DataFrame(mrows)
    mt.to_csv(out / '50_mde.csv', index=False)

    # floors of the exact test (smallest attainable p) and leave-one-out floors
    fl = pd.DataFrame([{'units': n, 'floor': E.floor_p(n), 'floor_x3': 3 * E.floor_p(n), 'floor_x4': 4 * E.floor_p(n),
                        'floor_x5': 5 * E.floor_p(n)} for n in [8, 9, 12, 14, 15, 16]])
    fl.to_csv(out / '50_floors.csv', index=False)
    pd.set_option('display.width', 200)
    print('== power (unit-level exact test; cell-level test shown for its false-positive rate at mu = 0) ==')
    print(tab[tab.alpha.str.contains('/')].pivot_table(index=['notebook', 'units', 'tau'], columns='mu',
                                                       values='power_unit_test').round(2).to_string())
    print('== cell-level test rejection at mu = 0 (nominal alpha) ==')
    print(tab[(tab.mu == 0) & (tab.alpha == 'alpha')][['notebook', 'tau', 'power_unit_test', 'rejection_cell_test']].round(3).to_string())
    print('== minimum detectable mean difference ==')
    print(mt.pivot_table(index=['notebook', 'tau'], columns='target_power', values='mde_mean_difference').to_string())
    print('== floors ==')
    print(fl.to_string())


if __name__ == '__main__':
    main()
