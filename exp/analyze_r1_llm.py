#!/usr/bin/env python3
"""Round-1 revision: instance-level (clustered) inference for the LLM Wordle games.

Games are nested in instances (3-8 per set) and strategy (at least the opener) is constant within an
instance, so game-level resampling is anti-conservative. For each set we report
  * the agent - Bayes-greedy difference in guesses, with (i) the game-level bootstrap CI (as in the
    first version, for reference), (ii) an instance-cluster bootstrap CI (resample instances with
    replacement, keep all their games), (iii) a one-sample t-test on instance means (df = #instances-1),
    (iv) exact sign and Wilcoxon tests at the game level (anti-conservative; reported for transparency);
  * Holm correction across the five contrasts (four agent-vs-Bayes, one O-vs-wave-1);
  * a TOST equivalence test for set M with a stated margin;
  * instance-level opener counts with one-sided Fisher exact tests (priming ablation);
  * instance-clustered CIs for s_2, s_3, s_4.
Inputs: exp/out/ai_per_game.csv (wave 1), exp/v2/out/ai2_per_game.csv (sets O, R, M).
Output: exp/out/ai_r1_clustered.json. Deterministic (default_rng(2027), B = 10,000).
"""
import json, os, math
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(2027)
B = 10_000
MARGIN = 0.25   # equivalence margin in guesses (~ the Bayes-greedy vs consistent-random gap on M, 0.24)


def cluster_boot(df, col, rng, B=B, alpha=0.05):
    groups = [g[col].to_numpy() for _, g in df.groupby('player')]
    G = len(groups)
    vals = np.empty(B)
    for b in range(B):
        pick = rng.integers(0, G, size=G)
        v = np.concatenate([groups[i] for i in pick])
        vals[b] = v.mean()
    return np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)]).tolist(), vals


def game_boot(x, rng, B=B):
    idx = rng.integers(0, len(x), size=(B, len(x)))
    return np.percentile(x[idx].mean(1), [2.5, 97.5]).tolist()


def contrast(df, name):
    d = df['diff'].to_numpy()
    inst = df.groupby('player')['diff'].mean()
    ci_c, vals = cluster_boot(df, 'diff', RNG)
    ci90 = np.percentile(vals, [5, 95]).tolist()
    nz = d[d != 0]
    sign_p = float(stats.binomtest(int((nz < 0).sum()), len(nz)).pvalue) if len(nz) else 1.0
    try:
        wil_p = float(stats.wilcoxon(d[d != 0]).pvalue) if len(nz) else 1.0
    except ValueError:
        wil_p = 1.0
    t_p = float(stats.ttest_1samp(inst.to_numpy(), 0).pvalue) if len(inst) > 1 and inst.std() > 0 else 1.0
    return {'set': name, 'games': len(d), 'instances': int(inst.size), 'mean_diff': float(d.mean()),
            'game_boot_ci95': game_boot(d, RNG), 'cluster_boot_ci95': ci_c, 'cluster_boot_ci90': ci90,
            'instance_means': {k: float(v) for k, v in inst.items()},
            'instance_t_p': t_p, 'game_sign_test_p': sign_p, 'game_sign_counts': [int((nz < 0).sum()), int((nz > 0).sum()), int((d == 0).sum())],
            'game_wilcoxon_p': wil_p}


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def main():
    w1 = pd.read_csv(os.path.join(HERE, 'out', 'ai_per_game.csv'))
    w1['n'] = w1['solved_at']
    w1['diff'] = w1['n'] - w1['bayes_n']
    v2 = pd.read_csv(os.path.join(HERE, 'v2', 'out', 'ai2_per_game.csv'))
    v2['n'] = v2['solved_at']
    v2['diff'] = v2['n'] - v2['bayes_n']
    res = {'margin_guesses': MARGIN, 'contrasts': []}
    sets = {'wave1': w1}
    for s in ('O', 'R', 'M'):
        sets[s] = v2[v2.set == s].copy()
    for name, df in sets.items():
        res['contrasts'].append(contrast(df, name))
    # R against the 2315-list solver (the more meaningful comparator)
    r = sets['R'].copy()
    r['diff'] = r['n'] - r['bayes_n_prior_a']
    res['R_vs_2315_solver'] = contrast(r, 'R_vs_2315')
    # O vs wave 1 on the same words: instance means compared (two-sample, instances independent)
    o = sets['O'].merge(w1[['game', 'n', 'player']], left_on='orig_game', right_on='game', suffixes=('', '_w1'))
    o['d_same_word'] = o['n'] - o['n_w1']
    io = sets['O'].groupby('player')['n'].mean().to_numpy()
    iw = w1.groupby('player')['n'].mean().to_numpy()
    # two-sample cluster bootstrap of the difference in means
    go = [g['n'].to_numpy() for _, g in sets['O'].groupby('player')]
    gw = [g['n'].to_numpy() for _, g in w1.groupby('player')]
    vals = np.empty(B)
    for b in range(B):
        a = np.concatenate([go[i] for i in RNG.integers(0, len(go), len(go))])
        c = np.concatenate([gw[i] for i in RNG.integers(0, len(gw), len(gw))])
        vals[b] = a.mean() - c.mean()
    welch = stats.ttest_ind(io, iw, equal_var=False)
    mw = stats.mannwhitneyu(io, iw, alternative='two-sided', method='exact')
    res['O_vs_wave1'] = {'mean_diff_same_words': float(o['d_same_word'].mean()),
                         'word_paired_game_boot_ci95': game_boot(o['d_same_word'].to_numpy(), RNG),
                         'cluster_boot_ci95_two_sample': np.percentile(vals, [2.5, 97.5]).tolist(),
                         'instance_means_O': io.tolist(), 'instance_means_wave1': iw.tolist(),
                         'welch_instance_p': float(welch.pvalue), 'mannwhitney_instance_p': float(mw.pvalue)}
    # Holm over the five contrasts using the instance-level p-values
    names = [c['set'] for c in res['contrasts']] + ['O_vs_wave1']
    ps = [c['instance_t_p'] for c in res['contrasts']] + [res['O_vs_wave1']['welch_instance_p']]
    res['holm_instance_level'] = dict(zip(names, holm(ps)))
    psg = [c['game_sign_test_p'] for c in res['contrasts']] + [res['O_vs_wave1']['mannwhitney_instance_p']]
    res['holm_game_sign_tests'] = dict(zip(names, holm(psg)))
    # TOST for M: equivalence if the 90% CI lies within (-MARGIN, MARGIN)
    m = next(c for c in res['contrasts'] if c['set'] == 'M')
    res['tost_M'] = {'margin': MARGIN, 'cluster_ci90': m['cluster_boot_ci90'],
                     'equivalent_cluster': bool(m['cluster_boot_ci90'][0] > -MARGIN and m['cluster_boot_ci90'][1] < MARGIN)}
    dM = sets['M']['diff'].to_numpy()
    ci90g = np.percentile(dM[RNG.integers(0, len(dM), size=(B, len(dM)))].mean(1), [5, 95]).tolist()
    res['tost_M']['game_ci90'] = ci90g
    res['tost_M']['equivalent_game'] = bool(ci90g[0] > -MARGIN and ci90g[1] < MARGIN)
    # instance-level tests on M via t (TOST with t on instance means)
    im = sets['M'].groupby('player')['diff'].mean().to_numpy()
    se = im.std(ddof=1) / math.sqrt(len(im))
    tl = (im.mean() + MARGIN) / se
    tu = (im.mean() - MARGIN) / se
    res['tost_M']['instance_t_p'] = float(max(stats.t.sf(tl, len(im) - 1), stats.t.cdf(tu, len(im) - 1)))
    # priming: openers per instance
    op = {}
    for name, df in sets.items():
        g = df.groupby('player')['opener'].agg(lambda s: s.mode().iloc[0]) if 'opener' in df else None
        if g is None:
            continue
        op[name] = {'instances': int(g.size), 'crane': int((g == 'crane').sum()), 'per_instance': g.to_dict(),
                    'constant_within_instance': bool(df.groupby('player')['opener'].nunique().max() == 1)}
    w1_crane = op['wave1']['crane'] if 'wave1' in op else 8
    w1_n = op['wave1']['instances'] if 'wave1' in op else 8
    fo = stats.fisher_exact([[w1_crane, w1_n - w1_crane], [op['O']['crane'], op['O']['instances'] - op['O']['crane']]], alternative='greater')
    cr = op['O']['crane'] + op['R']['crane']; nr = op['O']['instances'] + op['R']['instances']
    fr = stats.fisher_exact([[w1_crane, w1_n - w1_crane], [cr, nr - cr]], alternative='greater')
    res['priming'] = {'openers': op, 'fisher_one_sided_wave1_vs_O_p': float(fo.pvalue), 'fisher_one_sided_wave1_vs_O_plus_R_p': float(fr.pvalue)}
    # instance-clustered s_k
    sk = {}
    for name, df in sets.items():
        sk[name] = {}
        for k in (2, 3, 4):
            df = df.copy()
            df['w'] = (df['n'] <= k).astype(float)
            ci, _ = cluster_boot(df, 'w', RNG, B=4000)
            sk[name][str(k)] = {'s': float(df['w'].mean()), 'cluster_ci95': ci}
    res['s_k_clustered'] = sk
    json.dump(res, open(os.path.join(HERE, 'out', 'ai_r1_clustered.json'), 'w'), indent=1)
    for c in res['contrasts'] + [res['R_vs_2315_solver']]:
        print('%-10s diff %+.3f game CI %s cluster CI %s inst-t p %.3f sign p %.3f (%s) wilcoxon p %.3f' % (
            c['set'], c['mean_diff'], np.round(c['game_boot_ci95'], 3), np.round(c['cluster_boot_ci95'], 3), c['instance_t_p'],
            c['game_sign_test_p'], c['game_sign_counts'], c['game_wilcoxon_p']))
    print('O vs wave1', json.dumps(res['O_vs_wave1']))
    print('Holm inst', res['holm_instance_level'])
    print('Holm game-sign', res['holm_game_sign_tests'])
    print('TOST M', res['tost_M'])
    print('priming', {k: v for k, v in res['priming'].items() if k != 'openers'}, {k: (v['crane'], v['instances'], v['constant_within_instance']) for k, v in op.items()})
    print('s_k', json.dumps(sk))


if __name__ == '__main__':
    main()
