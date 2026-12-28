#!/usr/bin/env python3
"""Round-1 revision: one-sided and distribution-free forensic bounds, composition sensitivity,
MCM integer-rounding analysis, and day-mean / user-clustered Kaggle estimates.

Inputs (all tracked or produced by run_v2.sh):
  out/v2_wordlebot_per_day.csv, ../data/human_mcm.csv, out/v2_forensics.json,
  data/kaggle_games.parquet (optional; Kaggle part skipped if absent)
Output: out/forensics_bounds.json  (+ printed summary)
Deterministic: numpy default_rng(2027), B = 10,000 (bootstrap-t: 2,000 inner-free, see below).

Estimand. Theorem 1 bounds the success probability in expectation over a uniformly drawn answer,
so the estimand is the mean over answer-days of the per-day first-try rate (the day-mean), not the
play-weighted pooled rate (days with more plays would get more weight, and play volume can depend
on the answer). Days are treated as exchangeable draws from the answer process; they are in fact
drawn without replacement from an editor-curated list, which this analysis does not model.
"""
import json, math, os
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
RNG = np.random.default_rng(2027)
B = 10_000
M = 2315
S0 = 1 / M
LAUNCH = pd.Timestamp('2022-04-07')
ALPHA = 0.05


def bits(s, s0=S0):
    return math.log2(s / s0) if s > 0 else float('-inf')


def one_sided_boot(x, rng, B=B):
    """Percentile and bootstrap-t one-sided (lower, 95%) bounds for the mean of x."""
    n = len(x)
    idx = rng.integers(0, n, size=(B, n))
    xb = x[idx]
    means = xb.mean(1)
    perc = float(np.percentile(means, 100 * ALPHA))
    sd = x.std(ddof=1)
    sdb = xb.std(1, ddof=1)
    t = (means - x.mean()) / (sdb / math.sqrt(n))
    tq = float(np.percentile(t, 100 * (1 - ALPHA)))
    boot_t = float(x.mean() - tq * sd / math.sqrt(n))
    two = np.percentile(means, [2.5, 97.5]).tolist()
    return {'mean': float(x.mean()), 'perc_lower95': perc, 'boot_t_lower95': boot_t, 'two_sided95': two}


def cp_lower(k, n, alpha):
    return 0.0 if k == 0 else float(stats.beta.ppf(alpha, k, n - k + 1))


def markov_binomial_bound(x, thresholds, alpha=ALPHA):
    """Distribution-free lower confidence bound on E[X] for X >= 0, using
    E[X] >= c * P(X > c) and a one-sided Clopper-Pearson bound on P(X > c), simultaneous over a
    pre-specified grid of thresholds (Bonferroni)."""
    n = len(x)
    a = alpha / len(thresholds)
    best = (0.0, None, None)
    rows = []
    for c in thresholds:
        k = int((x > c).sum())
        lb = c * cp_lower(k, n, a)
        rows.append({'c': c, 'k': k, 'bound': lb})
        if lb > best[0]:
            best = (lb, c, k)
    return {'bound': best[0], 'c': best[1], 'k': best[2], 'n': n, 'grid_size': len(thresholds),
            'alpha_per_threshold': a, 'grid': rows}


def null_test(x, c):
    """Test of H0: E[X] <= s0 via Markov: under H0, P(X > c) <= s0/c; Binomial tail p-value."""
    n = len(x)
    k = int((x > c).sum())
    p0 = min(1.0, S0 / c)
    return {'c': c, 'k': k, 'n': n, 'p0_max': p0, 'p_value': float(stats.binom.sf(k - 1, n, p0))}


def main():
    res = {'notes': __doc__.strip().splitlines()[0]}
    wb = pd.read_csv(os.path.join(OUT, 'v2_wordlebot_per_day.csv'), parse_dates=['date']).set_index('date')
    mcm = pd.read_csv(os.path.join(HERE, '..', 'data', 'human_mcm.csv'), parse_dates=['date']).set_index('date')
    days = [d for d in mcm.index if d >= LAUNCH and d in wb.index and wb.loc[d, 'n_all'] >= 1000]
    assert len(days) == 268, len(days)
    w = wb.loc[days]
    x = w.wb_all_s1.to_numpy()
    # ---------------------------------------------------------------- 1. WordleBot certificates
    ob = one_sided_boot(x, RNG)
    grid = list(S0 * 2 ** np.arange(0.5, 6.01, 0.25))       # 23 thresholds, 1.4 s0 .. 64 s0, fixed a priori
    mb = markov_binomial_bound(x, grid)
    res['wordlebot_all'] = {
        'days': len(x), 'day_mean': ob['mean'], 'bits': bits(ob['mean']),
        'two_sided95_s1': ob['two_sided95'], 'two_sided95_bits': [bits(v) for v in ob['two_sided95']],
        'one_sided_percentile_lower95': ob['perc_lower95'], 'bits_percentile_lower95': bits(ob['perc_lower95']),
        'one_sided_boot_t_lower95': ob['boot_t_lower95'], 'bits_boot_t_lower95': bits(ob['boot_t_lower95']),
        'distribution_free': {k: v for k, v in mb.items() if k != 'grid'},
        'bits_distribution_free': bits(mb['bound']),
        'pooled_rate_not_estimand': float((w.wb_all_s1 * w.n_all).sum() / w.n_all.sum()),
        'days_above_s0': int((x > S0).sum()),
        'median_day': float(np.median(x)),
        'markov_at_median_bits': bits(0.5 * float(np.median(x))),
        'max_day': float(x.max()),
    }
    # formal versions of "every day exceeds s0"
    res['wordlebot_all']['null_test_s0'] = [null_test(x, c) for c in (2 * S0, 4 * S0)]
    # ---------------------------------------------------------------- 2. composition sensitivity
    comp = {}
    for col, lab in (('wb_normal_s1', 'normal_mode'), ('wb_hard_s1', 'hard_mode')):
        v = w[col].to_numpy()
        o = one_sided_boot(v, RNG)
        comp[lab] = {'day_mean': o['mean'], 'bits': bits(o['mean']), 'bits_two_sided95': [bits(t) for t in o['two_sided95']],
                     'bits_percentile_lower95': bits(o['perc_lower95']), 'bits_boot_t_lower95': bits(o['boot_t_lower95'])}
    f = {e['label']: e for e in json.load(open(os.path.join(OUT, 'v2_forensics.json')))}
    for lab in ('2026_wordlebot_all', '2026_wordlebot_botuser_all', '2026_wordlebot_normal', '2026_wordlebot_hard'):
        e = f[lab]
        comp[lab + '_vs_uniform2406'] = {'s1_daymean': e['s1_daymean'], 'bits': e['bits_static'], 'bits_ci': e['bits_static_ci']}
    allb = [comp['normal_mode']['bits'], comp['hard_mode']['bits'], f['2026_wordlebot_all']['bits_static'], f['2026_wordlebot_botuser_all']['bits_static']]
    comp['spread_2022_normal_minus_hard_bits'] = comp['normal_mode']['bits'] - comp['hard_mode']['bits']
    comp['spread_2026_general_minus_botuser_bits'] = f['2026_wordlebot_all']['bits_static'] - f['2026_wordlebot_botuser_all']['bits_static']
    comp['range_bits'] = [min(allb), max(allb)]
    res['composition'] = comp
    # ---------------------------------------------------------------- 3. MCM integer rounding
    mc = mcm.loc[days]
    pc = ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'pX']
    P = mc[pc].to_numpy(float)
    S = P.sum(1)
    p1 = P[:, 0]
    s1_point = p1 / S
    lo = np.maximum(p1 - 0.5, 0) / S
    hi = (p1 + 0.5) / S
    cum2 = P[:, :2].sum(1)
    s2_lo = np.maximum(cum2 - 1.0, 0) / S
    s2_hi = (cum2 + 1.0) / S
    wb_round = np.floor(x * 100 + 0.5)            # WordleBot rounded to integer percent (round half up)
    wb_round_mean = float((wb_round / 100).mean())
    d_matched = p1 / 100 - wb_round / 100           # MCM (integer %, unnormalized) minus rounded WordleBot
    idx = RNG.integers(0, len(days), size=(B, len(days)))
    dm = d_matched[idx].mean(1)
    rat_b = (p1[idx] / 100).mean(1) / np.maximum((wb_round[idx] / 100).mean(1), 1e-12)
    # multiplier k such that rounding k * WordleBot reproduces the MCM mean of integer percents
    target = (p1 / 100).mean()
    ks = np.round(np.arange(0.5, 4.001, 0.01), 2)
    fit = [float((np.floor(np.minimum(k * x, 1) * 100 + 0.5) / 100).mean()) for k in ks]
    kstar = float(ks[int(np.argmin([abs(v - target) for v in fit]))])
    # bootstrap CI for k*
    kb = []
    for b in range(1000):
        ii = idx[b]
        t = (p1[ii] / 100).mean()
        xs = x[ii]
        vals = [abs(float((np.floor(np.minimum(k * xs, 1) * 100 + 0.5) / 100).mean()) - t) for k in ks]
        kb.append(float(ks[int(np.argmin(vals))]))
    res['mcm_rounding'] = {
        'days': len(days),
        'p1_value_counts': {str(int(k)): int(v) for k, v in zip(*np.unique(p1, return_counts=True))},
        's1_point_renormalized': float(s1_point.mean()), 'bits_point': bits(float(s1_point.mean())),
        's1_interval': [float(lo.mean()), float(hi.mean())], 'bits_interval': [bits(float(lo.mean())), bits(float(hi.mean()))],
        's2_point': float((cum2 / S).mean()), 's2_interval': [float(s2_lo.mean()), float(s2_hi.mean())],
        's2_share_of_ceiling_interval': [float(s2_lo.mean()) / (150 / M), float(s2_hi.mean()) / (150 / M)],
        'mcm_integer_mean_s1': float(target),
        'wordlebot_rounded_mean_s1': wb_round_mean,
        'matched_diff_mean': float(d_matched.mean()), 'matched_diff_two_sided95': np.percentile(dm, [2.5, 97.5]).tolist(),
        'matched_ratio': float(target / wb_round_mean), 'matched_ratio_two_sided95': np.percentile(rat_b, [2.5, 97.5]).tolist(),
        'days_mcm_ge1pct': int((p1 >= 1).sum()), 'days_wb_rounded_ge1pct': int((wb_round >= 1).sum()),
        'days_wb_gt_0p5pct': int((x > 0.005).sum()),
        'multiplier_k_reproducing_mcm_mean': kstar, 'multiplier_k_two_sided95': np.percentile(kb, [2.5, 97.5]).tolist(),
        'sign_test_days_mcm_gt_wbround': {'gt': int((p1 > wb_round).sum()), 'lt': int((p1 < wb_round).sum()),
                                           'p_two_sided': float(stats.binomtest(int((p1 > wb_round).sum()), int((p1 != wb_round).sum())).pvalue)},
    }
    # ---------------------------------------------------------------- 4. s2 share net of outside information
    s2 = w.wb_all_s2.to_numpy()
    eps = (2 ** res['wordlebot_all']['bits'] - 1) / (M - 1)
    res['s2_net'] = {'s2': float(s2.mean()), 'eps': eps, 's2_minus_eps': float(s2.mean() - eps),
                     'share_raw': float(s2.mean() / (150 / M)), 'share_net': float((s2.mean() - eps) / (150 / M))}
    # ---------------------------------------------------------------- 5. Kaggle: day-mean and user clusters
    pq = os.path.join(HERE, 'data', 'kaggle_games.parquet')
    if os.path.exists(pq):
        kg = pd.read_parquet(pq, columns=['date', 'user', 'game', 'trial'])
        kg['tr'] = kg.trial.astype(int)
        kg['date'] = pd.to_datetime(kg['date'])
        ku = kg.groupby('user').agg(first=('game', 'min'), last=('game', 'max'), posts=('game', 'size'),
                                    ones=('tr', lambda s: int((s == 1).sum())))
        ku['span'] = ku['last'] - ku['first'] + 1
        ku['frac'] = ku.posts / ku.span
        coh = {'kaggle_all': None,
               'kaggle_reg70_screened': ku[(ku.span >= 60) & (ku.frac >= 0.7) & (ku.ones < 3)].index}
        kres = {}
        post = kg[kg.date.isin(days)]          # same post-launch days as the WordleBot/MCM comparison
        for name, members in coh.items():
            sub = post if members is None else post[post.user.isin(members)]
            byday = sub.groupby('date').tr.agg(lambda s: float((s == 1).mean()))
            v = byday.to_numpy()
            o = one_sided_boot(v, RNG)
            r = {'days': len(v), 'day_mean': o['mean'], 'bits_day_mean': bits(o['mean']),
                 'day_mean_two_sided95': o['two_sided95'], 'bits_day_mean_two_sided95': [bits(t) for t in o['two_sided95']],
                 'pooled': float((sub.tr == 1).mean()), 'bits_pooled': bits(float((sub.tr == 1).mean()))}
            if members is not None:
                # user-cluster bootstrap of the pooled rate (resample users)
                g = sub.groupby('user').tr.agg(n='size', k=lambda s: int((s == 1).sum()))
                n_ = g.n.to_numpy(); k_ = g.k.to_numpy()
                ii = RNG.integers(0, len(g), size=(2000, len(g)))
                pb = k_[ii].sum(1) / n_[ii].sum(1)
                r['pooled_user_cluster_two_sided95'] = np.percentile(pb, [2.5, 97.5]).tolist()
                r['users'] = int(len(g))
            kres[name] = r
        res['kaggle_post_launch'] = kres
    json.dump(res, open(os.path.join(OUT, 'forensics_bounds.json'), 'w'), indent=1, default=float)
    wa = res['wordlebot_all']
    print('WordleBot day-mean %.4f%% = %.3f bits; two-sided %s' % (100 * wa['day_mean'], wa['bits'], ['%.3f' % b for b in wa['two_sided95_bits']]))
    print('  one-sided lower95: percentile %.3f bits, bootstrap-t %.3f bits, distribution-free %.3f bits (c=%.5f, k=%d)'
          % (wa['bits_percentile_lower95'], wa['bits_boot_t_lower95'], wa['bits_distribution_free'], wa['distribution_free']['c'], wa['distribution_free']['k']))
    print('  Markov at median: %.3f bits; null tests' % wa['markov_at_median_bits'], wa['null_test_s0'])
    print('composition', json.dumps(res['composition'], default=float)[:900])
    print('MCM rounding', json.dumps({k: v for k, v in res['mcm_rounding'].items()}, default=float))
    print('s2 net', res['s2_net'])
    if 'kaggle_post_launch' in res:
        print('kaggle', json.dumps(res['kaggle_post_launch'], default=float))


if __name__ == '__main__':
    main()
