#!/usr/bin/env python3
"""Build the manuscript's figures from the released results.

    python make_figures.py <results folder> <figs folder>

<results folder> holds the analysis-34 outputs in 34/, the PB16 raw table in 33/33_raw.csv and, for the
redundancy sweep, the earlier notebook-12 raw table in earlier/ (with its check in supplement/S_sweep.csv,
written by supplementary_analyses.py).

Artwork follows the Springer Nature guidelines for Data Mining and Knowledge Discovery: vector PDF with
embedded fonts, an Arial-metric sans-serif (Liberation Sans) at 8 to 9 pt at final size, lines of at least
0.5 pt, figures drawn at their printed width (160 mm, the text width of this layout; 84 mm for one column),
no titles inside the artwork, figure parts labelled (a), (b), and every series told apart by marker shape or
hatching as well as by colour, so the figures stay readable in grayscale.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

RES, OUT = Path(sys.argv[1]), Path(sys.argv[2])
R34 = RES / '34'
OUT.mkdir(parents=True, exist_ok=True)

MM = 1 / 25.4
WIDTH = 160 * MM          # printed width (text width of the A4 layout)
BLUE, ORANGE, AQUA = '#257de0', '#f47230', '#00b894'   # validated categorical slots 1-3 of the reference palette
INK, INK2, GREY, LIGHT, GRID = '#191919', '#5c5c5c', '#8c8c8c', '#d9d9d9', '#e6e6e6'
plt.rcParams.update({
    'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans', 'Helvetica'],
    'font.size': 8, 'axes.labelsize': 8, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8,
    'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK,
    'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'lines.linewidth': 1.0,
    'axes.spines.top': False, 'axes.spines.right': False, 'mathtext.default': 'regular',
    'pdf.fonttype': 42, 'ps.fonttype': 42, 'savefig.pad_inches': 0.01, 'hatch.linewidth': 0.6})

NAMES = {'ailerons': 'Ailerons', 'bank32nh': 'bank32nh', 'cicids2017': 'CICIDS2017', 'creditcard': 'creditcard',
         'cse_cic_ids2018': 'CSE-CIC-IDS2018', 'eye_movements': 'eye_movements', 'gas_drift': 'Gas sensor drift',
         'gesture_phase': 'GesturePhase', 'higgs': 'HIGGS', 'jannis': 'jannis', 'miniboone': 'MiniBooNE',
         'numerai': 'numerai28.6', 'puma32H': 'puma32H', 'satimage': 'satimage', 'superconduct': 'superconduct',
         'unsw_nb15': 'UNSW-NB15'}


def save(fig, name):
    fig.savefig(OUT / f'{name}.pdf')
    fig.savefig(OUT / f'{name}.png', dpi=600)
    plt.close(fig)


def part(ax, letter, x=-0.02, y=1.0):
    ax.text(x, y, f'({letter})', transform=ax.transAxes, fontsize=9, fontweight='bold', ha='right', va='bottom')


def frame(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    ax.spines['left'].set_visible(False)
    ax.tick_params(axis='y', length=0)


# ============================================================================ Fig. study design
def box(ax, x, y, w, h, head, body, fc='white', ec=GREY, lw=0.7):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=fc, ec=ec, lw=lw))
    ax.text(x + 1.6, y + h - 1.6, head, fontsize=8, fontweight='bold', ha='left', va='top', color=INK)
    ax.text(x + 1.6, y + h - 5.6, body, fontsize=8, ha='left', va='top', color=INK, linespacing=1.25)


def arrow(ax, x0, y0, x1, y1):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle='-|>', lw=0.8, color=INK2, shrinkA=0, shrinkB=0, mutation_scale=7))


H_ALL = 81
fig = plt.figure(figsize=(WIDTH, H_ALL * MM))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 160)
ax.set_ylim(0, H_ALL)
ax.axis('off')
X = {'data': (5.5, 29), 'win': (37.5, 37), 'loc': (77.5, 36), 'score': (116.5, 43)}   # x, width
lane_h = 29
y_real, y_pl = 51.5, 19
ax.text(2.2, y_real + lane_h / 2, 'Real drift', rotation=90, fontsize=8, fontweight='bold', ha='center', va='center')
ax.text(2.2, y_pl + lane_h / 2, 'Planted drift', rotation=90, fontsize=8, fontweight='bold', ha='center',
        va='center')
box(ax, *X['data'][:1], y_real, X['data'][1], lane_h, 'Data',
    '3 intrusion datasets,\n9 attack families\n(RD3)\n\nGas sensor drift,\n8 batches (GAS)')
box(ax, X['win'][0], y_real, X['win'][1], lane_h, 'Windows',
    'pre: baseline traffic\npost: baseline plus a\nnew attack family,\np = 0.10 or 0.50\n\ndisjoint rows for reference,\n'
    'oracle and evaluation')
box(ax, X['score'][0], y_real, X['score'][1], lane_h, 'Scored against references',
    r'$R_W$: Wasserstein distance' + '\n' + r'$R_{SHAP}$: oracle domain-SHAP' + '\n\n' +
    r'reference-switching gap $\Gamma$,' + '\nwinner reversal\nunit: attack family (n = 9)')
box(ax, X['data'][0], y_pl, X['data'][1], lane_h, 'Data',
    '16 tabular datasets:\n3 intrusion, HIGGS,\nMiniBooNE, Gas,\n10 OpenML tables')
box(ax, X['win'][0], y_pl, X['win'][1], lane_h, 'Planted drift',
    'known intervention set S,\n|S| = 10: covariate,\ndependency or concept\n\n20 nonlinear twins added;\n'
    '384 cells, own S per cell')
box(ax, X['score'][0], y_pl, X['score'][1], lane_h, 'Scored against S',
    'strict, Spearman-group,\nNL-group and twin-aware\nprecision@10\n\nwhich localizer for which drift\n'
    'unit: dataset (n = 16)')
box(ax, X['loc'][0], y_pl, X['loc'][1], y_real + lane_h - y_pl, 'Localizers (same code)',
    'label-free\n  KS\n  conditional KS\n  FSL-Net (pre-trained)\n  random\n\n'
    'per model class\n(RF, XGBoost, MLP)\n  domain-SHAP\n  permutation (domain)\n  aux-SHAP, dual\n'
    '  SHAP-profile shift\n  explanation shift', fc='#f4f4f4')
for y in (y_real, y_pl):
    for a, b in (('data', 'win'), ('win', 'loc'), ('loc', 'score')):
        arrow(ax, X[a][0] + X[a][1], y + lane_h / 2, X[b][0], y + lane_h / 2)
box(ax, X['data'][0], 1.0, X['score'][0] + X['score'][1] - X['data'][0], 14.5,
    'Statistics, the same for every experiment (all six pre-registered)',
    'exact Wilcoxon signed-rank tests on independent units; intervals by inverting the same exact test;\n'
    'Holm within each pre-registered family; smallest attainable p reported; leave-one-unit-out robustness',
    fc='#f4f4f4')
save(fig, 'fig_design')

# ============================================================================ Fig. circularity per family
f = pd.read_csv(R34 / '34_real_drift_families_31B.csv')
f = f[f.metric == 'precision'].copy()
short = {'cicids2017': 'CICIDS2017', 'cse_cic_ids2018': 'CSE-CIC-IDS2018', 'unsw_nb15': 'UNSW-NB15'}
f['name'] = f.family + ' (' + f.dataset.map(lambda d: short.get(d, d)) + ')'
f['rev'] = f.reversal.astype(str).str.lower().isin(['true', 'yes', '1'])
f = f.sort_values('gap')
fig, ax = plt.subplots(figsize=(WIDTH, 70 * MM), layout='constrained')
y = np.arange(len(f))
ax.axvline(0, color=INK2, lw=0.7, zorder=1)
for yi, r in zip(y, f.itertuples()):
    ax.plot([r.domSHAP_minus_KS_R_W, r.domSHAP_minus_KS_R_SHAP], [yi, yi], color=LIGHT, lw=2.2, zorder=2,
            solid_capstyle='butt')
ax.scatter(f.domSHAP_minus_KS_R_W, y, s=34, marker='o', facecolor='white', edgecolor=BLUE, linewidth=1.4, zorder=3,
           label=r'scored against $R_W$ (Wasserstein)')
ax.scatter(f.domSHAP_minus_KS_R_SHAP, y, s=32, marker='s', facecolor=ORANGE, edgecolor='white', linewidth=0.8,
           zorder=3, label=r'scored against $R_{SHAP}$ (oracle domain-SHAP)')
for yi, r in zip(y, f.itertuples()):
    right = max(r.domSHAP_minus_KS_R_W, r.domSHAP_minus_KS_R_SHAP)
    ax.text(right + 0.04, yi, f'Γ = {r.gap:+.2f}' + ('' if r.rev else ', no reversal'), va='center', ha='left',
            fontsize=8, color=INK2)
ax.set_yticks(y)
ax.set_yticklabels(f.name)
ax.set_xlabel('domain-SHAP minus KS, precision@10 (positive: domain-SHAP ahead)')
ax.set_xlim(-0.45, 0.8)
frame(ax)
ax.set_ylim(-0.6, len(f) - 0.4)
fig.legend(loc='outside upper center', ncol=2, frameon=False, handletextpad=0.3, columnspacing=1.5)
save(fig, 'fig_circularity')

# ============================================================================ Fig. planted benchmark levels
m = pd.read_csv(R34 / '34_planted_methods_33.csv')
chance = pd.read_csv(R34 / '34_chance_by_dataset.csv').strict.mean()
order = [('fslnet', 'label-free', 'FSL-Net'), ('ks', 'label-free', 'KS'), ('cond_ks', 'label-free', 'conditional KS'),
         ('perm_domain', 'all', 'permutation (domain)'), ('domain_shap', 'trees', 'domain-SHAP (trees)'),
         ('domain_shap', 'mlp', 'domain-SHAP (MLP)'), ('aux_shap', 'all', 'aux-SHAP'), ('dual', 'all', 'dual'),
         ('expl_shift', 'all', 'explanation shift'), ('shap_profile', 'all', 'SHAP-profile shift'),
         ('random', 'label-free', 'random')]
drifts = [('covariate', 'covariate drift'), ('dependency', 'dependency drift'), ('concept', 'concept drift')]
fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 68 * MM), sharey=True, layout='constrained')
for k, (ax, (drift, name)) in enumerate(zip(axes, drifts)):
    rows = [m[(m.drift == drift) & (m.method == key) & (m.models == mod)].iloc[0] for key, mod, _ in order]
    vals = [r.strict for r in rows]
    best = int(np.argmax(vals))
    for i, r in enumerate(rows):
        b = i == best
        ax.plot([r.strict_lo, r.strict_hi], [i, i], color=BLUE if b else GREY, lw=1.0, solid_capstyle='butt')
        ax.scatter([r.strict], [i], s=30 if b else 18, marker='D' if b else 'o', color=BLUE if b else INK2,
                   zorder=3, edgecolor='white', linewidth=0.6)
    ax.axvline(chance, color=INK2, lw=0.7, ls=(0, (3, 2)))
    ax.text(chance + 0.02, -0.95, 'chance', fontsize=8, color=INK2, va='center')
    ax.text(0.0, 1.0, f'({"abc"[k]}) {name}', transform=ax.transAxes, fontsize=8, fontweight='bold',
            ha='left', va='bottom')
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(['0', '0.25', '0.50', '0.75', '1'])
    frame(ax)
axes[0].set_yticks(range(len(order)))
axes[0].set_yticklabels([o[2] for o in order])
axes[0].set_ylim(len(order) - 0.4, -1.3)
axes[1].set_xlabel('strict precision@10, mean over 16 datasets')
save(fig, 'fig_planted')

# ============================================================================ per-dataset P1 / P2
raw = pd.read_csv(RES / '33' / '33_raw.csv')
raw['drift'] = raw.arm.str.replace('_add', '').str.replace('_quantile', '')


def per_dataset(drift, method, models, metric='nl_group_precision'):
    d = raw[(raw.drift == drift) & (raw.method == method)]
    if models is not None:
        d = d[d.model.isin(models)]
    return d.groupby('dataset')[metric].mean()


ks_c, ks_d = per_dataset('covariate', 'ks', None), per_dataset('dependency', 'ks', None)
p1 = {'trees': ks_c - per_dataset('covariate', 'domain_shap', ['rf', 'xgb'])}
p2 = {'trees': per_dataset('dependency', 'domain_shap', ['rf', 'xgb', 'mlp']) - ks_d}   # P2 averages all three
for mod in ['rf', 'xgb', 'mlp']:
    p1[mod] = ks_c - per_dataset('covariate', 'domain_shap', [mod])
    p2[mod] = per_dataset('dependency', 'domain_shap', [mod]) - ks_d
check = pd.read_csv(RES / '33' / '33_direction_by_dataset.csv').set_index('test')
for key, ser in [('P1', p1['trees']), ('P2', p2['trees'])]:
    row = check[check.index.str.startswith(key)].iloc[0]
    stored = pd.Series({c[5:]: row[c] for c in row.index if c.startswith('mean_')})
    assert np.allclose(stored.loc[ser.index].astype(float), ser, atol=6e-4), key
ds_order = p1['trees'].sort_values().index.tolist()
fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 86 * MM), sharey=True, layout='constrained')
marks = [('rf', 'random forest', '^'), ('xgb', 'XGBoost', 's'), ('mlp', 'MLP', 'v')]
for k, (ax, dct, name, lab) in enumerate(zip(
        axes, [p1, p2], ['covariate drift: KS minus domain-SHAP', 'dependency drift: domain-SHAP minus KS'],
        ['P1', 'P2'])):
    yy = np.arange(len(ds_order))
    ax.axvline(0, color=INK2, lw=0.7)
    for mod, mname, mk in marks:
        ax.scatter(dct[mod].loc[ds_order], yy, s=14, marker=mk, facecolor='none', edgecolor=GREY, linewidth=0.7,
                   zorder=2, label=f'{mname} alone')
    ax.scatter(dct['trees'].loc[ds_order], yy, s=30, marker='o', color=BLUE, edgecolor='white', linewidth=0.6,
               zorder=3, label='pre-registered model average')
    t = dct['trees']
    ax.text(0.0, 1.0, f'({"ab"[k]}) {name}', transform=ax.transAxes, fontsize=8, fontweight='bold',
            ha='left', va='bottom')
    ax.text(0.98, -1.35, f'{lab}: average > 0 in {int((t > 0).sum())} of 16 datasets, mean {t.mean():+.3f}',
            transform=ax.get_yaxis_transform(), fontsize=8, color=INK2, ha='right', va='center',
            bbox=dict(fc='white', ec='none', pad=0.5))
    ax.set_xlim(-0.35, 0.65)
    frame(ax)
axes[0].set_yticks(np.arange(len(ds_order)))
axes[0].set_yticklabels([NAMES[d] for d in ds_order])
axes[0].set_ylim(-2.0, len(ds_order) - 0.4)
fig.supxlabel('difference in NL-group precision@10 (positive: the predicted direction)', fontsize=8)
h, l = axes[0].get_legend_handles_labels()
fig.legend([h[3], h[0], h[1], h[2]], [l[3], l[0], l[1], l[2]], loc='outside upper center', ncol=4, frameon=False, handletextpad=0.2,
           columnspacing=1.2)
save(fig, 'fig_perdataset')

# ============================================================================ what fills the top 10
cov = raw[raw.drift == 'covariate']
parts = ['precision', 'twin_share', 'null_twin_share']


def comp(d):
    c = d.groupby('dataset')[parts].mean()
    c['other'] = 1 - c[parts].sum(axis=1)
    return c


ks = comp(cov[cov.method == 'ks'])
assert (ks.other > -1e-9).all()
others = [('KS', cov[cov.method == 'ks']), ('FSL-Net', cov[cov.method == 'fslnet']),
          ('conditional KS', cov[cov.method == 'cond_ks']),
          ('domain-SHAP (trees)', cov[(cov.method == 'domain_shap') & cov.model.isin(['rf', 'xgb'])]),
          ('permutation (domain)', cov[cov.method == 'perm_domain']), ('random', cov[cov.method == 'random'])]
mean_comp = pd.DataFrame({n: comp(d).mean() for n, d in others}).T
STY = [('planted feature (in S)', BLUE, None, 'white'), ('twin of a planted feature', ORANGE, '////', 'white'),
       ('twin of an unplanted feature', '#9a9a9a', '....', 'white'), ('other feature', 'white', None, GREY)]
cols4 = parts + ['other']
fig, (a1, a2) = plt.subplots(1, 2, figsize=(WIDTH, 84 * MM), gridspec_kw=dict(width_ratios=[1.15, 1]),
                             layout='constrained')


def stack(ax, table, labels):
    yy = np.arange(len(table))
    left = np.zeros(len(table))
    for c, (lab, fc, hatch, ec) in zip(cols4, STY):
        ax.barh(yy, table[c].values, left=left, height=0.72, color=fc, hatch=hatch, edgecolor=ec, linewidth=0.5,
                label=lab)
        left += table[c].values
    ax.set_yticks(yy)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(['0', '0.25', '0.50', '0.75', '1'])
    ax.set_ylim(len(table) - 0.4, -0.6)
    ax.tick_params(axis='y', length=0)
    ax.spines['left'].set_visible(False)


ks_sorted = ks.sort_values('precision', ascending=False)
stack(a1, ks_sorted, [NAMES[d] for d in ks_sorted.index])
stack(a2, mean_comp, mean_comp.index.tolist())
a1.text(0.0, 1.0, '(a) KS, each dataset', transform=a1.transAxes, fontsize=8, fontweight='bold', ha='left',
        va='bottom')
a2.text(0.0, 1.0, '(b) mean over 16 datasets', transform=a2.transAxes, fontsize=8, fontweight='bold', ha='left',
        va='bottom')
fig.supxlabel('share of the top 10 under covariate drift', fontsize=8)
h, l = a1.get_legend_handles_labels()
fig.legend(h, l, loc='outside upper center', ncol=4, frameon=False, handletextpad=0.4, columnspacing=1.2,
           handlelength=1.6)
save(fig, 'fig_top10')


# ============================================================================ redundancy sweep (earlier, notebook 12)
sw = pd.read_csv(RES / 'earlier' / '12_mlp_identifiability_sweep_raw.csv')
g = sw.groupby(['method', 'rho']).precision
lev = pd.DataFrame({'mean': g.mean(), 'lo': g.min(), 'hi': g.max()}).reset_index()
chk = RES / 'supplement' / 'S_sweep.csv'
if chk.exists():                       # same numbers as the supplement table
    ref = pd.read_csv(chk).set_index(['method', 'rho'])
    assert np.allclose(lev.set_index(['method', 'rho'])['mean'], ref.loc[lev.set_index(['method', 'rho']).index, 'mean'])
CH = 5 / 42
series = [('rf', 'RF', BLUE, 'o', '-'), ('xgb', 'XGBoost', ORANGE, 's', '-'), ('mlp', 'MLP', AQUA, '^', '-'),
          ('ks', 'KS', GREY, 'x', (0, (3, 2)))]
rhos = sorted(sw.rho.unique())
pos = {r: i for i, r in enumerate(rhos)}          # equally spaced: the grid is dense near 1
fig, ax = plt.subplots(figsize=(110 * MM, 64 * MM), layout='constrained')
for j, (key, name, col, mk, ls) in enumerate(series):
    d = lev[lev.method == key].sort_values('rho')
    x = np.array([pos[r] for r in d.rho]) + (j - 1.5) * 0.1
    ax.vlines(x, d.lo, d.hi, color=col, lw=0.6, alpha=0.55, zorder=2)
    ax.plot(x, d['mean'], color=col, ls=ls, lw=1.0, marker=mk, ms=4.5, zorder=3,
            mfc=col, mec='white' if mk != 'x' else col, mew=0.5 if mk != 'x' else 1.0,
            label=f'{name} (SHAP)' if key != 'ks' else 'KS (input only)')
ax.axhline(CH, color=INK2, lw=0.7, ls=(0, (1, 1.5)), zorder=1)
ax.text(2.5, CH + 0.025, 'chance', fontsize=8, color=INK2, ha='center', va='bottom')
ax.set_xticks(range(len(rhos)))
ax.set_xticklabels(['0', '0.2', '0.4', '0.6', '0.8', '0.9', '0.99'])
ax.set_xlabel(r'correlation $\rho$ of each planted feature with its partner outside $S$')
ax.set_ylabel('strict precision@5')
ax.set_ylim(0, 1.04)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
ax.set_yticklabels(['0', '0.25', '0.50', '0.75', '1'])
ax.yaxis.grid(True, color=GRID, lw=0.5)
ax.set_axisbelow(True)
ax.legend(loc='center left', bbox_to_anchor=(0.0, 0.42), ncols=2, frameon=False, handlelength=2.0,
          columnspacing=1.2, handletextpad=0.5)
save(fig, 'fig_sweep')

print('figures written:', sorted(p.name for p in OUT.glob('*.pdf')))
