#!/usr/bin/env python3
"""Fig. 1 of Paper 1: study design. A methodological diagram drawn by code; it uses no data.

Run it as a script (python fig_design.py) or paste the whole file into one Colab cell.
It writes fig_design.pdf (vector, for the paper) and fig_design.png (600 dpi) into the folder OUT.

To change the diagram, edit the text in TEXT or the sizes in LAYOUT. Nothing else needs to change.
"""
import subprocess
import sys
from pathlib import Path

import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path('.')

# ---- text of every box: (heading, lines) ------------------------------------------------------------------------
TEXT = {
    'real_data': ('Data', ['3 intrusion datasets,', '9 attack families', '(RD3, XR9, FR9)', '15 other datasets,',
                           '19 events', '(ND15, XN15)', 'gas sensors (GAS)']),
    'real_windows': ('Windows', ['pre: baseline or old data', 'post: a new attack family', 'or new population arrives', '',
                                 'disjoint rows for reference,', 'oracle and evaluation']),
    'real_score': ('Scored against references', [r'$R_W$: Wasserstein distance', r'$R_{SHAP}$: oracle domain-SHAP',
                                                 'SHAP of the other tree model', '(XR9, XN15, FR9)', 'permutation (XR9, XN15)',
                                                 r'gap $\Gamma$, winner reversal', 'unit: family (9) or dataset (15)']),
    'planted_data': ('Data', ['16 tabular datasets:', '3 intrusion, HIGGS,', 'MiniBooNE, Gas,', '10 OpenML tables']),
    'planted_drift': ('Planted drift', ['known intervention set S,', '|S| = 10: covariate,', 'dependency or concept', '',
                                        'own S per cell; nonlinear', 'twins added (not in RA16)']),
    'planted_score': ('Scored against S', ['strict, Spearman-group,', 'NL-group, twin-aware', 'precision@10', '',
                                           'localizers (PB16) and', 'reference rankings (RA16)', 'unit: dataset (n = 16)']),
    'localizers': ('Localizers (same code)', ['label-free', '   KS', '   conditional KS', '   FSL-Net (pre-trained)', '   random', '',
                                              'per model class', '(RF, XGBoost, MLP)', '   domain-SHAP', '   permutation (domain)',
                                              '   aux-SHAP, dual', '   SHAP-profile shift', '   explanation shift']),
    'statistics': ('Statistics of the main experiments (FR9 is descriptive: no tests)',
                   ['exact Wilcoxon signed-rank tests on the unit of analysis; intervals by inverting the same exact test;',
                    'Holm within each pre-registered family; smallest attainable p reported; leave-one-unit-out robustness']),
}
LANES = ('Real drift', 'Planted drift')

# ---- sizes in millimetres; the figure is drawn at its printed width ------------------------------------------------
LAYOUT = {
    'width': 160, 'font_pt': 8, 'line': 3.55, 'pad': 1.7, 'heading': 5.0,
    'lane_height': 33.0, 'gap': 3.5, 'stat_height': 14.8, 'margin': 0.6,
    'columns': {'data': (5.5, 29.5), 'windows': (38.5, 37.0), 'localizers': (79.0, 35.5), 'score': (118.0, 41.4)},   # x, width
}
INK, ARROW, EDGE, WHITE, SHADE = '#191919', '#5c5c5c', '#8c8c8c', '#ffffff', '#f4f4f4'


def use_arial_metrics():
    """Arial, or Liberation Sans, which has the same letter widths. A wider fallback font would leave the boxes."""
    names = {f.name for f in fm.fontManager.ttflist}
    if not names & {'Arial', 'Liberation Sans'} and 'google.colab' in sys.modules:
        subprocess.run(['apt-get', '-qq', 'install', '-y', 'fonts-liberation'], check=True, stdout=subprocess.DEVNULL)
        for f in Path('/usr/share/fonts').rglob('LiberationSans-*.ttf'):
            fm.fontManager.addfont(str(f))
        names = {f.name for f in fm.fontManager.ttflist}
    if not names & {'Arial', 'Liberation Sans'}:
        raise SystemExit('Install Arial or Liberation Sans first (Ubuntu: sudo apt install fonts-liberation).')


def draw_design(out=OUT):
    use_arial_metrics()
    style = {'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Liberation Sans'], 'font.size': LAYOUT['font_pt'],
             'mathtext.default': 'regular', 'pdf.fonttype': 42, 'ps.fonttype': 42}
    c, lane, gap, m = LAYOUT['columns'], LAYOUT['lane_height'], LAYOUT['gap'], LAYOUT['margin']
    y_planted = m + LAYOUT['stat_height'] + gap
    y_real = y_planted + lane + gap
    height = y_real + lane + m
    with plt.rc_context(style):
        fig = plt.figure(figsize=(LAYOUT['width'] / 25.4, height / 25.4))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, LAYOUT['width'])
        ax.set_ylim(0, height)
        ax.axis('off')

        placed = []

        def box(key, x, y, w, h, fill=WHITE):
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=fill, ec=EDGE, lw=0.7))
            heading, lines = TEXT[key]
            top = y + h - LAYOUT['pad'] - 2.2                      # baseline of the heading
            placed.append((ax.text(x + LAYOUT['pad'], top, heading, fontweight='bold', color=INK, va='baseline'), x, y, w, h))
            for i, line in enumerate(lines):                       # one text per line keeps the line spacing equal
                placed.append((ax.text(x + LAYOUT['pad'], top - LAYOUT['heading'] - i * LAYOUT['line'], line, color=INK,
                                       va='baseline'), x, y, w, h))

        box('real_data', c['data'][0], y_real, c['data'][1], lane)
        box('real_windows', c['windows'][0], y_real, c['windows'][1], lane)
        box('real_score', c['score'][0], y_real, c['score'][1], lane)
        box('planted_data', c['data'][0], y_planted, c['data'][1], lane)
        box('planted_drift', c['windows'][0], y_planted, c['windows'][1], lane)
        box('planted_score', c['score'][0], y_planted, c['score'][1], lane)
        box('localizers', c['localizers'][0], y_planted, c['localizers'][1], 2 * lane + gap, SHADE)
        box('statistics', c['data'][0], m, sum(c['score']) - c['data'][0], LAYOUT['stat_height'], SHADE)
        for y, name in zip((y_real, y_planted), LANES):
            ax.text(2.2, y + lane / 2, name, rotation=90, fontweight='bold', color=INK, ha='center', va='center')
            for a, b in (('data', 'windows'), ('windows', 'localizers'), ('localizers', 'score')):
                ax.annotate('', xy=(c[b][0], y + lane / 2), xytext=(sum(c[a]), y + lane / 2),
                            arrowprops=dict(arrowstyle='-|>', lw=0.8, color=ARROW, shrinkA=0, shrinkB=0, mutation_scale=7))
        fig.canvas.draw()                                          # every text must stay at least 0.8 mm inside its box
        to_mm = ax.transData.inverted()
        for text, x, y, w, h in placed:
            if text.get_text().strip():
                (x0, y0), (x1, y1) = to_mm.transform(text.get_window_extent())
                room = min(x + w - x1, y0 - y)
                if room < 0.8:
                    print(f'WARNING: too long or too low by {0.8 - room:.1f} mm: {text.get_text()!r}')
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        fig.savefig(out / 'fig_design.pdf')
        fig.savefig(out / 'fig_design.png', dpi=600)
    return fig


if __name__ == '__main__':
    draw_design()
    print('written: fig_design.pdf and fig_design.png in', OUT.resolve())
