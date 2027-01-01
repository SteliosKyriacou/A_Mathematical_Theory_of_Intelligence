#!/usr/bin/env python3
"""s*_K engines (PREREG §7, PLAN §2.6.5): best attainable success with an experiment budget K, per item (BS, whose
acquisition items start from a game state) or per probe configuration (families whose acquisition/full items start
from the prior: the value is the same for every item of the cell).

  sstar.py --family bs --set pilot-v3 [--cfgs acq,acq_q1] [--exhaustive] [--n 20000]
  sstar.py --family lg --set pilot-v3            (lg acq/full: exact greedy trees + V(Lambda) bound; item-free)
  sstar.py --family lgn --set pilot-v3           (lgn full K = 24: MC of the greedy Bayes agent + bound)
  sstar.py --family hy|af|ct --set pilot-v3 --m 40   (reference strategy, exact Bayes after it; MC over prior draws)
Output: data/<family>/<set>.sstar.jsonl, one row per (item, cfg):
  {item, cfg, K, sstar (reported point value, a LOWER bound unless exact), sstar_lb, sstar_ub, se (MC), exact,
   method}.  L_acq = log2(sum s*_K / sum A) uses `sstar`; when exact = False it is reported as the interval
   [log2(sum sstar_lb / sum A), log2(sum sstar_ub / sum A)] (PREREG §7: bracketed).

Methods
  BS, K <= 2  "menu search": the published question menu (tiles questions on horizontal/vertical segments of 1-6
      tiles for 'any' ship and each colour; 'horizontal' and 'length' questions per colour) is screened on N exact
      posterior samples (bs_exact.sample); K = 1 exhaustively; K = 2 adaptively with the first question restricted to
      the top 60 by one-step value and the 60 most balanced (all 2,300+ with --exhaustive); the selected strategy
      tree is then evaluated EXACTLY (bs_exact.tables on every leaf, answer probabilities by exact mass ratios) ->
      sstar_lb (exact value of an admissible strategy).  sstar_mc = in-sample value of the search optimum
      (optimistic).  exact = True when the exact value of the chosen tree is within 2 MC SE of the in-sample
      optimum of the (exhaustive) search, i.e. the screening did not miss a better strategy at the MC resolution.
  BS, K > 2   greedy adaptive tree (one-step value, ties by balance) built on sample 1, valued on an independent
      sample 2 (unbiased, SE stated).  Upper bound for every K: min(1, 2^K max_x P(x | h)) (K binary answers split the
      history into at most 2^K cells, each worth at most max_x P(x | h)).
  LG  exact: the greedy max-entropy tree and the one-step-success tree over the 1.72M-function prior table (exact
      masses), sstar_lb = the better one; sstar_ub = V(Lambda) = sum of the 2^K largest prior masses.
  LGN full (noisy, eps = 0.1): MC over prior draws of the greedy (max posterior entropy) agent, value = posterior-
      expected success of the Bayes decision (RB); ub = the LG bound (noise is a garbling of exact answers).
  HY / AF / CT  reference strategy = the family's oracle demo agent (HY: information-greedy queries; AF/CT: as in
      fam/*.py), value = exact Bayes value after its transcript (A), averaged over m prior draws (public seed
      'mti-v3-sstar'); ub = 1 (no non-trivial theorem bound computed).
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
sys.path.insert(0, V3EXP)
from fam import paths, registry  # noqa: E402
from fam.base import jdump  # noqa: E402


def load_items(family, set_name):
    for base in (os.path.join(paths.SETS, set_name), os.path.join(paths.SECRETS, "sets", set_name)):
        f = os.path.join(base, family + ".jsonl")
        if os.path.exists(f):
            return [json.loads(l) for l in open(f)]
    return []


# ====================================================================== Battleship
def bs_menu(obs):
    """published question menu (tuples without answer)."""
    from fam.bs import B
    segs = set()
    for r in range(8):
        for c in range(8):
            for ln in range(1, 7):
                if c + ln <= 8:
                    segs.add(sum(1 << (r * 8 + c + k) for k in range(ln)))
                if r + ln <= 8:
                    segs.add(sum(1 << ((r + k) * 8 + c) for k in range(ln)))
    qs = []
    for m in sorted(segs):
        for col in (None, 1, 2, 3, 4):
            qs.append(("tiles", col, m))
    for col in (1, 2, 3, 4):
        qs.append(("horizontal", col, None))
        for ln in sorted(set(obs.L)):
            qs.append(("length", col, int(ln)))
    return qs


def bs_sample_mats(obs, qs, n, rng):
    from fam.bs import B, X
    cfg = X.sample(obs, n, rng)
    occ = (B.SPAN_BOOL[cfg[:, 0]] | B.SPAN_BOOL[cfg[:, 1]] | B.SPAN_BOOL[cfg[:, 2]] | B.SPAN_BOOL[cfg[:, 3]])
    rev = np.array([(obs.revealed >> x) & 1 for x in range(64)], bool)
    occ = occ[:, ~rev].astype(np.float32)
    ans = np.stack([B.question_truth(cfg, q) for q in qs], 1).astype(np.float32)   # N x Q
    return cfg, occ, ans


def _split_vals(occ, ans, w=None):
    """for every question: sum over answers of max_x (1/N) sum_{rows with that answer} occ[row, x]."""
    N = occ.shape[0]
    if w is not None:
        occ = occ * w[:, None]
    yes = ans.T @ occ                     # Q x X
    tot = occ.sum(0)[None, :]
    return (yes.max(1) + (tot - yes).max(1)) / N


def bs_exact_value(obs, tree):
    """exact value of a strategy tree: None = stop (Bayes shot), (q, {True: sub, False: sub})."""
    from fam.bs import X
    t = X.tables(obs)
    if tree is None:
        return float(np.nanmax(t["hit"]))
    q, subs = tree
    Z = t["Z"]
    v = 0.0
    for a in (True, False):
        o2 = obs.copy()
        o2.questions = list(obs.questions) + [(q[0], q[1], q[2], a)]
        try:
            Za = X.tables(o2, need_P=False)["Z"]
        except ValueError:
            continue
        v += Za / Z * bs_exact_value(o2, subs[a])
    return v


def bs_greedy_tree(occ, ans, qs, rows, K):
    if K == 0 or len(rows) < 2:
        return None
    o, a = occ[rows], ans[rows]
    v = _split_vals(o, a)
    bal = -np.abs(a.mean(0) - 0.5)
    j = int(np.lexsort((bal, v))[-1])
    yes = rows[a[:, j] > 0.5]
    no = rows[a[:, j] <= 0.5]
    return (qs[j], {True: bs_greedy_tree(occ, ans, qs, yes, K - 1), False: bs_greedy_tree(occ, ans, qs, no, K - 1)})


def bs_tree_value_sample(tree, occ, ans_fn, rows):
    if tree is None or len(rows) == 0:
        return occ[rows].sum(0).max() if len(rows) else 0.0
    q, subs = tree
    a = ans_fn(q, rows)
    return (bs_tree_value_sample(subs[True], occ, ans_fn, rows[a]) +
            bs_tree_value_sample(subs[False], occ, ans_fn, rows[~a]))


def bs_sstar_item(item, K, n=20000, exhaustive=False, seed=0):
    from fam import bs as BSm
    F = registry.get("bs")
    obs = F._obs(item, [])
    t0 = time.time()
    h, rev, _ = BSm.hit_table(obs)
    A0 = float(np.nanmax(np.where(rev, np.nan, h)))
    ub = min(1.0, 2 ** K * A0)
    if K == 0:
        return dict(sstar=A0, sstar_lb=A0, sstar_ub=A0, se=0.0, exact=True, method="K=0: exact Bayes shot")
    rng = np.random.default_rng(seed)
    qs = bs_menu(obs)
    cfg, occ, ans = bs_sample_mats(obs, qs, n, rng)
    # dedupe questions with identical answer vectors on the sample (identical partitions at the MC resolution)
    _, keep = np.unique(np.packbits(ans.astype(bool), axis=0).T, axis=0, return_index=True)
    keep = np.sort(keep)
    qs_u, ans_u = [qs[k] for k in keep], ans[:, keep]
    N = occ.shape[0]
    v1 = _split_vals(occ, ans_u)
    if K == 1:
        order = np.argsort(-v1)[:8]
        best, tree = -1, None
        for j in order:
            tr = (qs_u[j], {True: None, False: None})
            v = bs_exact_value(obs, tr)
            if v > best:
                best, tree = v, tr
        mc = float(v1.max())
        se = float(np.sqrt(mc * (1 - mc) / N))
        return dict(sstar=best, sstar_lb=best, sstar_ub=ub, sstar_mc=mc, se=se, exact=bool(best >= mc - 2 * se),
                    tree=_tree_json(tree), n_menu=len(qs), n_menu_distinct=len(qs_u), secs=round(time.time() - t0, 1),
                    method="K=1 exhaustive menu screen (N=%d exact samples) + exact value of the top 8" % N)
    if K == 2:
        bal = -np.abs(ans_u.mean(0) - 0.5)
        if exhaustive:
            cand = np.arange(len(qs_u))
        else:
            cand = np.unique(np.concatenate([np.argsort(-v1)[:60], np.argsort(-bal)[:60]]))
        vals = []
        for j in cand:
            tot, sub = 0.0, {}
            for a in (True, False):
                rows = np.flatnonzero((ans_u[:, j] > 0.5) == a)
                if len(rows) == 0:
                    sub[a] = None
                    continue
                vv = _split_vals(occ[rows], ans_u[rows]) * len(rows) / N
                k2 = int(np.argmax(vv))
                tot += float(vv[k2])
                sub[a] = (qs_u[k2], {True: None, False: None})
            vals.append((tot, j, sub))
        vals.sort(key=lambda z: -z[0])
        best, tree = -1, None
        for tot, j, sub in vals[:3]:
            tr = (qs_u[j], sub)
            v = bs_exact_value(obs, tr)
            if v > best:
                best, tree = v, tr
        mc = float(vals[0][0])
        se = float(np.sqrt(mc * (1 - mc) / N))
        return dict(sstar=best, sstar_lb=best, sstar_ub=ub, sstar_mc=mc, se=se,
                    exact=bool(best >= mc - 2 * se), exhaustive=bool(exhaustive), n_first=int(len(cand)),
                    tree=_tree_json(tree), n_menu=len(qs), n_menu_distinct=len(qs_u), secs=round(time.time() - t0, 1),
                    method="K=2 adaptive menu search (first question %s; N=%d) + exact value of the top 3 trees"
                    % ("exhaustive" if exhaustive else "top-60 value + top-60 balance", N))
    # K > 2: greedy tree on sample 1, valued on sample 2
    tree = bs_greedy_tree(occ, ans_u, qs_u, np.arange(N), K)
    from fam.bs import B, X
    cfg2 = X.sample(obs, n, np.random.default_rng(seed + 1))
    occ2 = (B.SPAN_BOOL[cfg2[:, 0]] | B.SPAN_BOOL[cfg2[:, 1]] | B.SPAN_BOOL[cfg2[:, 2]] | B.SPAN_BOOL[cfg2[:, 3]])
    occ2 = occ2[:, ~rev].astype(np.float64)

    def ans_fn(q, rows):
        return B.question_truth(cfg2[rows], q).astype(bool)

    # per-sample leaf indicator -> value and SE (value = mean over samples of occ at the leaf's Bayes tile)
    leaf_vals = np.zeros(len(cfg2))

    def walk(tr, rows):
        if len(rows) == 0:
            return
        if tr is None:
            x = int(np.argmax(occ2[rows].sum(0)))
            leaf_vals[rows] = occ2[rows, x]
            return
        a = ans_fn(tr[0], rows)
        walk(tr[1][True], rows[a])
        walk(tr[1][False], rows[~a])
    walk(tree, np.arange(len(cfg2)))
    v = float(leaf_vals.mean())
    se = float(leaf_vals.std(ddof=1) / math.sqrt(len(leaf_vals)))
    return dict(sstar=v, sstar_lb=v, sstar_ub=ub, se=se, exact=False, tree_depth=K, secs=round(time.time() - t0, 1),
                method="K=%d greedy adaptive tree (sample 1, N=%d), valued on independent sample 2 (honest, SE)" % (K, n))


def _tree_json(tr):
    if tr is None:
        return None
    q, subs = tr
    return {"q": [q[0], q[1], None if q[2] is None else str(q[2])],
            "yes": _tree_json(subs[True]), "no": _tree_json(subs[False])}


# ====================================================================== logic
def lg_trees(K):
    """exact values of two adaptive row-query trees over the prior table + V(Lambda) bound."""
    from fam import lg as LGm
    T = LGm.table()
    u, w = T["u"], T["w"]

    def rec(idx, depth, rule, asked):
        ww = w[idx]
        if depth == K or len(idx) <= 1:
            return float(ww.max()) if len(idx) else 0.0
        bits = ((u[idx, None] >> np.arange(64, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(bool)
        m = ww.sum()
        p1 = (ww @ bits) / m
        if rule == "entropy":
            with np.errstate(divide="ignore", invalid="ignore"):
                hh = -np.nan_to_num(p1 * np.log2(p1)) - np.nan_to_num((1 - p1) * np.log2(1 - p1))
            hh[list(asked)] = -1
            r = int(np.argmax(hh))
        else:       # one-step success: sum over answers of the max mass
            best = -1
            r = 0
            order = np.argsort(ww)[::-1][:4000]       # the max mass per answer lies among the heaviest functions
            for rr in range(64):
                if rr in asked:
                    continue
                b = bits[order, rr]
                v = (ww[order][b].max() if b.any() else 0) + (ww[order][~b].max() if (~b).any() else 0)
                if v > best + 1e-15:
                    best, r = v, rr
        b = bits[:, r]
        return rec(idx[b], depth + 1, rule, asked | {r}) + rec(idx[~b], depth + 1, rule, asked | {r})

    all_idx = np.arange(len(u))
    v_ent = rec(all_idx, 0, "entropy", frozenset())
    v_succ = rec(all_idx, 0, "success", frozenset())
    ub = float(np.sort(w)[::-1][:2 ** K].sum())
    return v_ent, v_succ, ub


def lgn_mc(K, eps, m, seed):
    from fam import lg as LGm
    F = registry.get("lgn")
    rng = np.random.default_rng(seed)
    vals = []
    for i in range(m):
        tt, _ = F._draw(rng)
        hist = F._greedy_rows(tt, K, rng, eps)
        vals.append(float(LGm.Post(hist, eps).w.max()))
    vals = np.array(vals)
    return float(vals.mean()), float(vals.std(ddof=1) / math.sqrt(len(vals)))


# ====================================================================== reference-strategy MC (HY, AF, CT)
def ref_mc(family, cfg, m, seed_hex):
    import items as IT
    F = registry.get(family)
    its = IT.gen_items(family, cfg, m, seed_hex, "sstar-ref")
    vals = []
    for it in its:
        it["params"] = dict(registry.PROBE_CONFIGS[family][cfg])
        sc = registry.oracle_run(F, it, "oracle", seed=int(it["seed"][:8], 16))
        vals.append(float(sc["A"]))
        print(family, cfg, it["id"], round(vals[-1], 4), flush=True)
    vals = np.array(vals)
    return float(vals.mean()), float(vals.std(ddof=1) / math.sqrt(len(vals))), len(vals)


ACQ_CFGS = {"bs": ["acq", "acq_q0", "acq_q1", "acq_q4", "acq_q8"], "lg": ["acq", "full"], "lgn": ["full"],
            "hy": ["acq", "full"], "af": ["full"], "ct": ["full"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--cfgs", default="")
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--m", type=int, default=40)
    ap.add_argument("--exhaustive", action="store_true")
    ap.add_argument("--items", default="", help="comma list of item ids (BS)")
    ap.add_argument("--Ks", default="", help="BS: compute these budgets on the selected items (ladder check)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    fam = a.family
    cfgs = [c for c in a.cfgs.split(",") if c] or ACQ_CFGS[fam]
    out = a.out or os.path.join(paths.DATA, fam, a.set + ".sstar.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {(json.loads(l)["item"], json.loads(l)["cfg"]) for l in open(out)}
    items = [it for it in load_items(fam, a.set) if it["cfg"] in cfgs]

    def emit(row):
        with open(out, "a") as f:
            f.write(jdump(row) + "\n")
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items() if k not in ("tree",)},
              flush=True)

    if fam == "bs":
        want = set(a.items.split(",")) if a.items else None
        # BS acquisition items of the ladder cells share the state distribution: every acq item gets s*_K for the
        # K of its own cfg
        Ks = [int(k) for k in a.Ks.split(",") if k]
        for it in items:
            if want and it["id"] not in want:
                continue
            for K in (Ks or [registry.PROBE_CONFIGS["bs"][it["cfg"]]["K"]]):
                lab = (it["cfg"] if not Ks else "%s@K%d" % (it["cfg"], K)) + ("_exh" if a.exhaustive else "")
                key = (it["id"], lab)
                if key in done:
                    continue
                it2 = dict(it, params=dict(registry.PROBE_CONFIGS["bs"][it["cfg"]]))
                r = bs_sstar_item(it2, K, n=a.n, exhaustive=a.exhaustive, seed=int(it["seed"][:8], 16))
                emit({"item": it["id"], "cfg": lab, "K": K, **r})
        return
    seed_hex = hashlib.sha256(b"mti-v3-sstar").hexdigest()
    for cfg in cfgs:
        P = registry.PROBE_CONFIGS[fam][cfg]
        K = P.get("K", 0)
        if fam == "lg":
            v_ent, v_succ, ub = lg_trees(K)
            base = dict(K=K, sstar=max(v_ent, v_succ), sstar_lb=max(v_ent, v_succ), sstar_ub=ub, se=0.0,
                        exact=False, v_greedy_entropy=v_ent, v_greedy_success=v_succ,
                        method="exact values of the greedy max-entropy and one-step-success trees over the prior "
                               "table; ub = V(Lambda) = sum of the 2^K largest prior masses")
        elif fam == "lgn":
            v, se = lgn_mc(K, P.get("eps", 0.1), a.m, int(seed_hex[:8], 16))
            _, _, ub = lg_trees(min(K, 14)) if K <= 14 else (0, 0, 1.0)
            base = dict(K=K, sstar=v, sstar_lb=v, sstar_ub=ub, se=se, exact=False, m=a.m,
                        method="MC (m prior draws) of the greedy max-entropy agent with exact noisy Bayes value")
        else:
            v, se, mm = ref_mc(fam, cfg, a.m, seed_hex)
            base = dict(K=K, sstar=v, sstar_lb=v, sstar_ub=1.0, se=se, exact=False, m=mm,
                        method="reference strategy (oracle demo agent) + exact Bayes value, MC over m prior draws")
        row = {"item": "*", "cfg": cfg, **base}
        if ("*", cfg) not in done:
            emit(row)


if __name__ == "__main__":
    main()
