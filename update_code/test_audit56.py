"""Tests for notebook 56's engine (audit56_lib.py): run with `python3 test_audit56.py` (no pytest needed).

1. the exact signed-rank p against a full enumeration of all 2^n sign patterns (ties and zeros included)
2. the floating-point recursion against the exact counts
3. scipy's exact mode where it applies (no ties, no zeros)
4. the confidence set against a fine grid inversion, and its closure rules
5. Holm against hand-worked cases; the Holm floor against a direct search over p-value configurations
6. stable rankings, hits and group hits against hand-worked cases
"""
import itertools
import math
import random
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit56_lib as A  # noqa: E402

F = Fraction
FAILS = []


def check(name, ok, detail=''):
    if not ok:
        FAILS.append(f'{name}: {detail}')
        print('FAIL', name, detail)


def brute_p(d):
    nz = [v for v in d if v != 0]
    n = len(nz)
    if n == 0:
        return F(1)
    a = [abs(v) for v in nz]
    # mid-ranks by direct counting
    ranks = [F(sum(1 for u in a if u < v) + 1 + sum(1 for u in a if u <= v), 2) for v in a]
    mu = sum(ranks) / 2
    tobs = sum(r for r, v in zip(ranks, nz) if v > 0)
    cnt = 0
    for signs in itertools.product([0, 1], repeat=n):
        t = sum(r for r, s in zip(ranks, signs) if s)
        if abs(t - mu) >= abs(tobs - mu):
            cnt += 1
    return min(F(1), F(cnt, 2 ** n))


def test_p_enumeration():
    rng = random.Random(56)
    for trial in range(400):
        n = rng.randint(1, 12)
        d = [F(rng.randint(-4, 4), rng.choice([1, 2, 4, 10])) for _ in range(n)]
        p = A.signed_rank(d)['p']
        bp = brute_p(d)
        check('p vs enumeration', p == bp, f'{d}: {p} vs {bp}')


def test_float_recursion():
    rng = random.Random(7)
    for trial in range(60):
        n = rng.randint(5, 60)
        d = [F(rng.randint(-6, 6), 20) for _ in range(n)]
        nz = [v for v in d if v != 0]
        if not nz:
            continue
        r2 = A.doubled_midranks([abs(v) for v in nz])
        c = A.null_counts(r2)
        pf = A.null_probs_float(r2)
        ok = np.allclose(np.array([x / 2 ** len(nz) for x in c], float), pf, rtol=1e-10, atol=1e-300)
        check('float recursion', ok, f'n={len(nz)}')


def test_scipy_exact():
    from scipy.stats import wilcoxon
    rng = np.random.default_rng(3)
    for trial in range(100):
        n = int(rng.integers(5, 25))
        x = rng.permutation(np.arange(1, n + 1)) * rng.choice([-1, 1], size=n)   # distinct |x|, no zeros
        p = A.signed_rank([F(int(v)) for v in x])['p']
        ps = wilcoxon(x, method='exact').pvalue
        check('scipy exact', abs(float(p) - ps) < 1e-12, f'{x}: {float(p)} vs {ps}')


def test_ci_grid():
    rng = random.Random(11)
    for trial in range(40):
        n = rng.randint(4, 14)
        d = [F(rng.randint(-5, 8), 10) for _ in range(n)]
        lo, hi, contig = A.confidence_set(d)
        step = F(1, 400)
        grid = [k * step for k in range(-1200, 1601)]           # step 0.0025: inside every Walsh gap (multiples of 1/20)
        acc = {g for g in grid if A.signed_rank([v - g for v in d])['p'] >= A.ALPHA}
        if lo is None:
            check('ci empty', not acc, f'{d}')
            continue
        if lo == -math.inf or hi == math.inf:
            continue
        # closure rules: nothing outside [lo, hi] is accepted; the ends are within one grid step of the accepted
        # grid points (an end can be a rejected Walsh average next to an accepted gap); if contiguous, every grid
        # point strictly inside is accepted
        check('ci outside', all(lo <= g <= hi for g in acc), f'{d}')
        check('ci ends', min(acc) - lo <= step and hi - max(acc) <= step, f'{d}: [{lo}, {hi}] vs [{min(acc)}, {max(acc)}]')
        if contig:
            check('ci inside', all(g in acc for g in grid if lo < g < hi), f'{d}')
    # hand-worked: 16 positive equal differences -> p = 2^-15, CI is the single point (all Walsh averages equal)
    d = [F(1, 10)] * 16
    t = A.unit_test(d)
    check('all equal', t['p'] == F(2, 2 ** 16) and t['ci_lo'] == t['ci_hi'] == F(1, 10), str(t))
    # 10 equal positives and 6 zeros: p = 2^-9 and the interval is [0.05, 0.10] (0.05 = a Walsh average)
    d = [F(1, 10)] * 10 + [F(0)] * 6
    t = A.unit_test(d)
    check('zeros', t['p'] == F(1, 512) and (t['ci_lo'], t['ci_hi']) == (F(1, 20), F(1, 10)), str(t))


def holm_floor_direct(floors):
    """Direct search: every test's p takes a value from the finite set {its floor} U {every larger floor} U {1};
    the smallest adjusted p of each test over all such configurations."""
    m = len(floors)
    vals = sorted(set(floors) | {F(1)})
    best = [F(1)] * m
    for conf in itertools.product(*[[v for v in vals if v >= f] for f in floors]):
        adj = A.holm(list(conf))
        best = [min(b, a) for b, a in zip(best, adj)]
    return best


def test_holm():
    check('holm', A.holm([F(1, 100), F(4, 100), F(3, 100)]) == [F(3, 100), F(6, 100), F(6, 100)])
    check('holm ties', A.holm([F(2, 100), F(2, 100)]) == [F(4, 100), F(4, 100)])
    rng = random.Random(5)
    for trial in range(40):
        m = rng.randint(2, 5)
        floors = [A.floor_p(rng.randint(3, 10)) for _ in range(m)]
        check('holm floor', A.holm_floor(floors) == holm_floor_direct(floors), f'{floors}')


def test_ranking():
    s = np.array([0.5, 0.9, 0.5, 0.1, 0.9])
    check('stable order', A.stable_order(s) == [1, 4, 0, 2, 3])
    check('top2', A.top_k(s, 2) == [1, 4])
    check('hits', A.hits([1, 4, 0], [0, 3]) == 1)
    g = np.array([0, 0, 1, 2, 2])
    check('group hits', A.group_hits([1, 2, 3], [0], g) == 1)   # feature 1 shares group 0 with feature 0
    try:
        A.stable_order([0.1, float('nan')])
        check('nan', False)
    except ValueError:
        pass


def test_fractions():
    check('frac float', A.frac_from_float(0.1 + 0.2) == F(3, 10))
    check('frac mean', A.frac_from_float(np.mean([0.1, 0.2, 0.4])) == F(7, 30))
    try:
        A.frac_from_float(math.pi)
        check('frac pi', False)
    except ValueError:
        pass
    check('rounded', A.frac_rounded(1 / 3) == F(3333333333, 10 ** 10))


def test_plan_fixtures():
    """PLAN_56 section 5 engine fixtures: exact tie, equal absolute ranks, all-zero sample, a reference that always ties."""
    u = A.unit_test([F(1, 10)] * 6)
    check('exact tie: six equal positives give p = 2/64', u['p'] == F(2, 64) and u['n_pos'] == 6)
    d = [F(1), F(-1), F(2), F(-2), F(3)]
    check('equal absolute ranks: p equals full enumeration', A.signed_rank(d)['p'] == brute_p(d))
    u = A.unit_test([F(0)] * 10)
    check('all-zero sample (10 units): p = 1, no nonzero unit, interval [0, 0]',
          u['p'] == 1 and u['n_nonzero'] == 0 and u['ci_lo'] == 0 and u['ci_hi'] == 0, u)
    u = A.unit_test([F(0)] * 5)
    check('all-zero sample (5 units): p = 1 and an unbounded interval (no shift can reach p < 0.05 with 5 units)',
          u['p'] == 1 and u['ci_lo'] == -math.inf and u['ci_hi'] == math.inf, u)
    import audit56 as M
    cells = {('d1', 4, r): ('dependency', 0.1) for r in (0, 1)}
    raw = {c: {n: {'hits10': h, 'nl_hits': h} for n, h in (('ks', 3), ('domain_shap_rf', 5), ('domain_shap_xgb', 2))}
           for c in cells}
    vs = {c: {(l, 'R_W'): (4, 4) for l in ('ks', 'domain_shap_rf', 'domain_shap_xgb')} for c in cells}
    h = M.Hits55(cells, raw, vs, {'d1': 20})
    V = h.verdicts('dependency', [('domain_shap_rf', 'R_W'), ('domain_shap_xgb', 'R_W')])
    v = V['d1']
    check('always-tying reference: every truth winner is a reference tie, no wrong or correct verdict',
          v['truth'] == 4 and v['ref_tie'] == 4 and v['wrong'] == 0 and v['correct'] == 0, v)
    check('always-tying reference: wrong rate 0, coverage 0 (reportable, not an error)',
          h.rate(V, 'wrong') == {('d1',): 0} and h.rate(V, 'ref_tie') == {('d1',): 1})


def test_resume_guard():
    import tempfile
    import pickle
    import audit56 as M
    d = Path(tempfile.mkdtemp(prefix='audit56_resume_'))
    pickle.dump({'code_hash': 'c', 'manifest_hash': 'm1', 'done': []}, open(d / 'state.pkl', 'wb'))
    check('resume with the same code and inputs is allowed', M.resume_state(d, 'c', 'm1') is not None)
    try:
        M.resume_state(d, 'c', 'm2')
        check('resume refused after a changed input hash', False)
    except SystemExit as e:
        check('resume refused after a changed input hash', str(e).startswith('BLOCK'))
    try:
        M.resume_state(d, 'c2', 'm1')
        check('resume refused after changed code', False)
    except SystemExit:
        pass


if __name__ == '__main__' and '--faults' not in sys.argv and '--replay-fault' not in sys.argv:
    for fn in [test_plan_fixtures, test_resume_guard, test_fractions, test_p_enumeration, test_float_recursion, test_scipy_exact, test_ci_grid, test_holm,
               test_ranking]:
        n0 = len(FAILS)
        fn()
        print('ok' if len(FAILS) == n0 else 'FAILED', fn.__name__)
    if FAILS:
        sys.exit(1)
    print('all engine tests passed')


# --------------------------------------------------------------------------- #
# fault injection on the dry-run outputs of notebooks 54 and 55 (each fault must be caught)
#   python3 test_audit56.py --faults DRY_RESULTS_ROOT
# where DRY_RESULTS_ROOT holds 54/, 55/ and 31B_rerun/ from the builders' dry runs (synthetic data)
# --------------------------------------------------------------------------- #
def fault_tests(dry_root):
    import shutil
    import tempfile
    import pandas as pd
    import audit56 as M
    tmp = Path(tempfile.mkdtemp(prefix='audit56_faults_'))
    for sub in ['54', '55', '31B_rerun']:
        shutil.copytree(Path(dry_root) / sub, tmp / sub, symlinks=False)

    def fresh():
        return M.Audit(tmp, tmp / '_out', synthetic55=True, verbose=False)

    def failed(au, words):
        C = pd.DataFrame(au.checks)
        return any(all(w in it for w in words) for it in C[C.status == 'FAIL'].item)

    def run(name, mutate, restore, fn, words):
        mutate()
        try:
            au = fresh()
            fn(au)
            ok = failed(au, words)
        finally:
            restore()
        check(f'fault caught: {name}', ok, f'no failed check containing {words}')
        print('  caught' if ok else '  MISSED', name)

    d55, d54 = tmp / '55', tmp / '54'
    raw = d55 / '55_raw.csv'
    raw_txt = raw.read_text()

    def restore_raw():
        raw.write_text(raw_txt)

    # 0. the clean copy passes the checks that the faults target
    au = fresh()
    M.integrity_55(au); h2 = M.path2_55(au); M.structure_55(au); M.leakage_31B_54(au)
    C = pd.DataFrame(au.checks)
    check('clean copy passes', (C.status == 'pass').all(), C[C.status != 'pass'].item.tolist())
    # 1. a dropped row, 2. a duplicated row, 3. one changed hit count
    lines = raw_txt.splitlines(True)
    run('dropped row', lambda: raw.write_text(''.join(lines[:5] + lines[6:])), restore_raw, M.integrity_55, ['55_raw.csv rows'])
    run('duplicated row', lambda: raw.write_text(''.join(lines + [lines[5]])), restore_raw, M.integrity_55, ['duplicate'])

    def change_hit():
        R = pd.read_csv(raw)
        R.loc[7, 'hits10'] = (R.loc[7, 'hits10'] + 1) % 11
        R.to_csv(raw, index=False)
    run('changed hit count', change_hit, restore_raw, M.path2_55, ['hits10 from score vectors'])
    # 4. a score vector whose top 10 changes (swap the 1st and 11th feature of one localizer)
    f = sorted((d55 / 'scores').glob('*_c00_r0.npz'))[0]
    blob = f.read_bytes()

    def edit_npz(edit):
        def m():
            z = dict(np.load(f))
            edit(z)
            np.savez_compressed(f.with_suffix(''), **z)
            f.with_suffix('').with_suffix('.npz').replace(f) if False else None
        return m

    def save(z):
        tmpf = f.parent / '_tmp.npz'
        np.savez_compressed(tmpf, **z)
        tmpf.replace(f)

    def restore_npz():
        f.write_bytes(blob)

    def swap_top(z):
        s = z['loc__ks'].copy()
        o = A.stable_order(s)
        s[o[0]], s[o[10]] = s[o[10]], s[o[0]]
        z['loc__ks'] = s
        save(z)
    run('swapped top-10 feature', lambda: swap_top(dict(np.load(f))), restore_npz, M.path2_55, ['from score vectors'])

    def s_outside(z):
        pool = np.load(d55 / 'pools' / f'{f.stem.rsplit("_c", 1)[0]}.npz')
        bad = [j for j in range(len(z['feature_names'])) if j not in set(pool['plantable'].tolist())]
        if not bad:                                   # every column plantable in this pool: use an index beyond them
            bad = [len(z['feature_names'])]
        S = z['S'].copy()
        S[0] = bad[0]
        z['S'] = S
        save(z)
    run('planted feature outside the plantable set', lambda: s_outside(dict(np.load(f))), restore_npz, M.structure_55,
        ['planted features are plantable'])

    def overlap_parts(z):
        r = z['rows__ev_post'].copy()
        r[0] = z['rows__ref_pre'][0]
        z['rows__ev_post'] = np.sort(r)
        save(z)
    run('overlapping parts', lambda: overlap_parts(dict(np.load(f))), restore_npz, M.structure_55, ['disjoint'])
    fd = sorted((d55 / 'scores').glob('*_c06_r0.npz'))[0]           # a dependency cell (q = 0.50)
    blob_d = fd.read_bytes()

    def fixed_point():
        z = dict(np.load(fd))
        z['donor_src__ev_post'] = z['cycle_order__ev_post'].copy()
        tmpf = fd.parent / '_tmp.npz'
        np.savez_compressed(tmpf, **z)
        tmpf.replace(fd)
    run('cycle with a fixed point', fixed_point, lambda: fd.write_bytes(blob_d), M.structure_55, ['own donor'])

    def broken_cycle():
        z = dict(np.load(fd))
        o = z['cycle_order__ev_post'].copy()
        o[[0, 1]] = o[[1, 0]]
        z['cycle_order__ev_post'] = o
        z['donor_src__ev_post'] = np.roll(o, -1)
        tmpf = fd.parent / '_tmp.npz'
        np.savez_compressed(tmpf, **z)
        tmpf.replace(fd)
    run('cycle order not the pre-registered draw', broken_cycle, lambda: fd.write_bytes(blob_d), M.structure_55,
        ['cycle order replayed'])
    # 5. a float residue that would flip a sign if signs were read from floats
    df = pd.DataFrame({'precision': [0.1 + 0.2, 0.3]})
    au = fresh()
    n = M.exact_num(au, df, 'precision', 'T', 'residue')
    check('float residue: exact numerators equal', n[0] == n[1] and (pd.DataFrame(au.checks).status == 'pass').all())
    print('  caught' if n[0] == n[1] else '  MISSED', 'float residue')
    # 6. 54: a changed group hit and a broken stability overlap
    r54 = d54 / '54_raw.csv'
    t54 = r54.read_text()

    def change54():
        R = pd.read_csv(r54)
        R.loc[3, 'group_hits'] = (R.loc[3, 'group_hits'] + 1) % 11
        R.to_csv(r54, index=False)

    def fn54(au):
        raw = pd.read_csv(au.nbdir('54') / '54_raw.csv')
        H2, S2 = M.rebuild_54_from_scores(au)
        M.compare_54_paths(au, raw, H2, S2)
    run('54 changed group hit', change54, lambda: r54.write_text(t54), fn54, ['group_hits from score vectors'])
    # 7. leakage: a 31B oracle row moved into an evaluation window
    rid = sorted((tmp / '31B_rerun' / '31B_row_ids').glob('*_p0.1_windows.npz'))[0]
    blob_w = rid.read_bytes()

    def leak():
        z = dict(np.load(rid))
        k = [k for k in z if k.startswith('seed') and k.endswith('_pre')][0]
        w = z[k].copy()
        w[0] = z['oracle_train'][0]
        z[k] = w
        tmpf = rid.parent / '_tmp.npz'
        np.savez_compressed(tmpf, **z)
        tmpf.replace(rid)
    run('31B evaluation window shares a row with oracle training', leak, lambda: rid.write_bytes(blob_w),
        M.leakage_31B_54, ['roles are disjoint'])
    # 8. PLAN_56 section 5: missing and extra keys, a duplicated checkpoint, reordered columns, a planted-set mismatch,
    #    an empty stability filter
    vsf = d55 / '55_vs_reference.csv'
    vs_txt = vsf.read_text()
    vl = vs_txt.splitlines(True)
    run('missing key (55_vs_reference row dropped)', lambda: vsf.write_text(''.join(vl[:9] + vl[10:])),
        lambda: vsf.write_text(vs_txt), M.path2_55, ['55_vs_reference.csv: every saved row'])

    def extra_key():
        V = pd.read_csv(vsf)
        x = V.iloc[[0]].copy()
        x['localizer'] = 'not_a_localizer'
        pd.concat([V, x]).to_csv(vsf, index=False)
    run('extra key (55_vs_reference row with an unknown localizer)', extra_key, lambda: vsf.write_text(vs_txt), M.path2_55,
        ['55_vs_reference.csv: every saved row'])
    mk = sorted((d55 / 'done').glob('*.json'))[0]
    ghost = mk.parent / mk.name.replace('_c00_', '_c99_')
    run('duplicated checkpoint (a marker for a cell that has no rows)', lambda: shutil.copy(mk, ghost),
        lambda: ghost.unlink(), M.markers_55, ['every marker has exactly'])
    stf = d55 / '55_stability.csv'
    st_txt = stf.read_text()
    run('duplicated checkpoint rows (one cell written twice)', lambda: stf.write_text(st_txt + ''.join(st_txt.splitlines(True)[1:7])),
        lambda: stf.write_text(st_txt), M.markers_55, ['55_stability.csv: every marker'])

    def reorder_csv_columns():
        R = pd.read_csv(raw)
        R[R.columns[::-1]].to_csv(raw, index=False)
    reorder_csv_columns()
    try:
        au = fresh()
        M.integrity_55(au); M.path2_55(au)
        C = pd.DataFrame(au.checks)
        ok = (C.status == 'pass').all()
    finally:
        restore_raw()
    check('reordered CSV columns are read by name (no false alarm)', ok)
    print('  no false alarm' if ok else '  FALSE ALARM', 'reordered CSV columns')

    def reorder_features(z):
        co = z['column_order'].copy()
        co[[0, 1]] = co[[1, 0]]
        z['column_order'] = co
        save(z)
    run('reordered feature columns in a score file', lambda: reorder_features(dict(np.load(f))), restore_npz,
        M.structure_55, ['feature order is the pool order'])
    cf = d55 / '55_cells.csv'
    c_txt = cf.read_text()

    def s_mismatch():
        Cc = pd.read_csv(cf)
        s0 = Cc.loc[0, 'S'].split()
        Cc.loc[0, 'S'] = ' '.join(s0[1:] + s0[:1])
        Cc.to_csv(cf, index=False)
    run('planted-set mismatch between 55_cells.csv and the score file', s_mismatch, lambda: cf.write_text(c_txt),
        M.structure_55, ['S in 55_cells.csv equals the score file'])
    sf54 = d54 / '54_stability.csv'
    s54 = sf54.read_text()

    def unstable():
        Sx = pd.read_csv(sf54)
        Sx.loc[Sx.measure == 'split_half', 'overlap'] = 0.5
        Sx.to_csv(sf54, index=False)
    unstable()
    try:
        au = fresh()
        raw54 = pd.read_csv(d54 / '54_raw.csv')
        M.ledger_54(au, raw54, 'path 1')
        out = M.stability_filter_54(au)
        ok = len(out) == 3 and all(o['settings_kept'] == 0 and o['families'] == 0 for o in out)
    finally:
        sf54.write_text(s54)
    check('empty stability filter: 0 settings kept, reported without an error', ok)
    print('  reported' if ok else '  FAILED', 'empty stability filter')
    # 9. a changed input file (hash comparison with a copy)
    def hashfn(au):
        M.manifest(au, scope=('55',))
        M.compare_with_copies(au, Path(dry_root), 'dry-run copy')
    run('changed input file', lambda: (d55 / '55_cells.csv').write_text((d55 / '55_cells.csv').read_text() + '\n'),
        lambda: shutil.copy(Path(dry_root) / '55' / '55_cells.csv', d55 / '55_cells.csv'), hashfn, ['identical'])
    shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- #
# value-level fault: half-sample dependency donors taken from the whole part (crossing halves)
#   python3 test_audit56.py --replay-fault RESULTS_55_DIR NB55_IPYNB SHARED_ROOT CODE_DIR [DESIGN_OVERRIDES]
# --------------------------------------------------------------------------- #
def replay_fault(d55_src, nb55, shared, code, overrides=''):
    import shutil
    import tempfile
    import pandas as pd
    from scipy.stats import wasserstein_distance
    import audit56 as M
    tmp = Path(tempfile.mkdtemp(prefix='audit56_replay_'))
    shutil.copytree(d55_src, tmp / '55')
    load = M.pool_loader_from_notebook(nb55, shared, code, tmp / '_scratch', overrides)
    ds = M.DATASETS16[0]
    f = tmp / '55' / 'scores' / f'{ds}_c06_r0.npz'                  # dependency, q = 0.50
    z = dict(np.load(f))
    P = load(ds)
    S = np.asarray(z['S'])
    pre, post0 = P['M_main'][z['rows__ref_pre']], P['M_main'][z['rows__ref_post']]
    post = post0.copy()
    o, src = z['cycle_order__ref_post'], z['donor_src__ref_post']
    post[np.ix_(o, S)] = post0[np.ix_(src, S)]
    pa, qa = z['halfposA__ref_pre'], z['halfposA__ref_post']
    crossing = np.array([wasserstein_distance(pre[pa][:, j], post[qa][:, j]) for j in range(pre.shape[1])])
    check('the crossing-donor half differs from the saved half (the fault is real)',
          not np.allclose(crossing, z['halfA__R_W'], rtol=0, atol=1e-12))
    z['halfA__R_W'] = crossing
    np.savez_compressed(tmp / '55' / 'scores' / '_tmp.npz', **z)
    (tmp / '55' / 'scores' / '_tmp.npz').replace(f)
    au = M.Audit(tmp, tmp / '_out', synthetic55=True, verbose=False)
    M.replay_values_55(au, load, [ds])
    C = pd.DataFrame(au.checks)
    bad = C[(C.status == 'FAIL')]
    ok = any('donors never cross halves' in i for i in bad['item']) and len(bad) == 1
    check('donor crossing halves caught by the value replay (and nothing else fails)', ok, bad['item'].tolist())
    print('  caught' if ok else '  MISSED', 'donor crossing halves')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__' and '--replay-fault' in sys.argv:
    i = sys.argv.index('--replay-fault')
    replay_fault(*sys.argv[i + 1:i + 6])
    if FAILS:
        print('\n'.join(FAILS))
        sys.exit(1)
    print('value-level fault test passed')


if __name__ == '__main__' and '--faults' in sys.argv:
    fault_tests(sys.argv[sys.argv.index('--faults') + 1])
    if FAILS:
        print('\n'.join(FAILS))
        sys.exit(1)
    print('all fault-injection tests passed')
