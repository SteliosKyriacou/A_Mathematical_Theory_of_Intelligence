"""Reference agents for the fair-comparison conditions (exact posterior engine bs_exact).

  greedy        shots only (condition N; also the attainable shots-only reference on any board set):
                shoot argmax_x p(x|h) (ties -> higher EIG -> random, seeded; exact ties are common by symmetry and
                make single trajectories noisy, hence several seeds per board).
  qa_exact      Bayes question-asker with EXACT answers (conditions H/T/F as played by the AIs): before each shot,
                while budget remains (15/game), ask the menu question with the largest myopic value for goal G1,
                    gain(q) = E_answer[ max_x p(x | h, answer) ] - max_x p(x | h),
                if gain > DELTA; then shoot argmax p under the posterior that conditions on all answers.
  qa_*_info     variant that asks the max-information question (max H(answer)) at each of the first 15
                decisions (binary-search style, ~1 bit/question), then shoots argmax p.
  qa_noisy      same as qa_exact, answers correct with prob 0.925 (condition Q; noise model = the referee's), posterior uses
                the likelihood 0.925/0.075 per answer; several noise seeds per board.
Question menu (the referee's formal questions): kind 'tiles' with ship in {any, unsunk colours} and tile sets
{8 rows, 8 columns, 4 quadrants, 4 halves, top-k hidden tiles by p (k = 1..4, 6, 8, 12, 16), each single tile among the
top 8} (restricted to hidden tiles), 'horizontal' per unsunk colour, 'length' per unsunk colour and length in L.
Question values are estimated on 12,000 exact posterior draws (bs_exact.sample; IS+resampling in broad states).
Boards: the 18 human boards (B01..B18 = sets H/N/Q sources) and the 18 referee fresh boards (F).
Output: out/ref_nq_games.jsonl (one line per game incl. the full step sequence), log to out/ref_nq.log.
Usage: python ref_agents_nq.py [--noisy-seeds 3] [--procs 14]   (resumable: out/ref_nq_partial.jsonl)
"""
import argparse
import json
import math
import os
import time
from multiprocessing import Pool
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import bs_core as B
import bs_exact as E

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SEC = HERE / "secrets" / "boards.json"
MAXS, MAXQ = 40, 15
EPS_NOISY = 0.075
DELTA = 0.02
NSAMP = 12000
TILE = np.array([np.uint64(1) << np.uint64(x) for x in range(64)], dtype=np.uint64)


def draw(obs, n, rng):
    soft = any(E._qeps(q) > 0 for q in obs.questions)
    if E.work_bound(obs) <= (E.EXACT_CELLS_SOFT if soft else E.EXACT_CELLS):
        return E.sample(obs, n, rng)
    hard = obs.copy(); hard.questions = [q for q in obs.questions if E._qeps(q) == 0]
    try:
        post = B.posterior(hard, rng, n_is=200_000, exact_cap=0)
    except ValueError:
        return E.sample(obs, n, rng)
    lw = np.log(post["w"])
    for q in obs.questions:
        if E._qeps(q) > 0:
            t = B.question_truth(post["cfg"], q[:3]) == bool(q[3])
            lw += np.where(t, math.log(1 - E._qeps(q)), math.log(E._qeps(q)))
    w = np.exp(lw - lw.max()); w /= w.sum()
    if 1.0 / np.sum(w ** 2) < E.MIN_ESS:
        return E.sample(obs, n, rng)
    return post["cfg"][rng.choice(len(w), n, p=w)]


def menu(obs, p_hidden):
    hid = ~np.array([(obs.revealed >> x) & 1 for x in range(64)], dtype=bool)
    sets = []
    for r in range(8):
        sets.append([r * 8 + c for c in range(8)])
    for c in range(8):
        sets.append([r * 8 + c for r in range(8)])
    for r0 in (0, 4):
        for c0 in (0, 4):
            sets.append([r * 8 + c for r in range(r0, r0 + 4) for c in range(c0, c0 + 4)])
    sets += [list(range(32)), list(range(32, 64)), [r * 8 + c for r in range(8) for c in range(4)],
             [r * 8 + c for r in range(8) for c in range(4, 8)]]
    order = [x for x in np.argsort(-np.nan_to_num(p_hidden, nan=-1)) if hid[x]]
    for k in (1, 2, 3, 4, 6, 8, 12, 16):
        sets.append(order[:k])
    for x in order[1:8]:
        sets.append([x])
    masks = []
    for s in sets:
        m = sum(1 << int(x) for x in s if hid[x])
        if m and m not in masks:
            masks.append(m)
    qs = []
    unsunk = [c for c in range(1, 5) if not obs.sunk[c - 1]]
    for m in masks:
        qs.append(("tiles", None, m))
        for c in unsunk:
            qs.append(("tiles", c, m))
    for c in unsunk:
        qs.append(("horizontal", c, None))
        for L in sorted(set(obs.L)):
            qs.append(("length", c, L))
    return qs, hid


def choose_question(obs, rng, eps, p_now, by_info=False):
    cfg = draw(obs, NSAMP, rng)
    qs, hid = menu(obs, p_now)
    M = B.SPAN_MASK[cfg]                                  # n x 4
    occ = M[:, 0] | M[:, 1] | M[:, 2] | M[:, 3]
    Occ = ((occ[:, None] & TILE[None, :]) != 0).astype(np.float32)
    Tr = np.zeros((len(cfg), len(qs)), dtype=bool)
    for j, q in enumerate(qs):
        if q[0] == "tiles":
            src = occ if q[1] is None else M[:, q[1] - 1]
            Tr[:, j] = (src & np.uint64(q[2])) != 0
        else:
            Tr[:, j] = B.question_truth(cfg, q)
    v_now = float(np.max(Occ.mean(0)[hid]))
    ev = np.zeros(len(qs)); info = np.zeros(len(qs))
    for a in (True, False):
        lik = np.where(Tr == a, 1 - eps, eps).astype(np.float32) if eps > 0 else (Tr == a).astype(np.float32)
        Pa = lik.mean(0)
        S = lik.T @ Occ                                       # C x 64
        with np.errstate(invalid="ignore", divide="ignore"):
            pa = S / np.maximum(lik.sum(0), 1e-12)[:, None]
        ev += Pa * np.max(pa[:, hid], axis=1)
        info -= np.where(Pa > 0, Pa * np.log2(np.maximum(Pa, 1e-12)), 0)
    gain = ev - v_now
    if by_info:      # information-maximising variant: max H(answer) (= max mutual information for symmetric noise)
        j = int(np.argmax(np.round(info, 6) * 1e3 + gain))
        return qs[j], float("inf")
    j = int(np.argmax(np.round(gain, 6) * 1e3 + info))
    return qs[j], float(gain[j])


def play(agent, cfg, seed):
    rng = np.random.default_rng(seed)
    eps = EPS_NOISY if agent.startswith("qa_noisy") else 0.0
    obs = B.Obs(B.config_lengths(cfg))
    steps = []
    nq = nshots = 0
    while nshots < MAXS and not all(obs.sunk):
        tt = E.posterior_tables(obs, rng)
        p = np.nan_to_num(tt["hit"], nan=-1)
        if agent != "greedy" and nq < MAXQ:
            q, gain = choose_question(obs, rng, eps, tt["hit"], by_info=agent.endswith("_info"))
            if gain > DELTA:
                truth = bool(B.question_truth(np.array(cfg), q)[0])
                ans = truth if (eps == 0 or rng.random() >= eps) else (not truth)
                qq = (q[0], q[1], q[2], ans) + ((eps,) if eps > 0 else ())
                obs.questions.append(qq)
                steps.append({"type": "q", "kind": q[0], "color": q[1], "arg": q[2], "answer": ans, "truth": truth,
                              "eps": eps, "gain": gain if math.isfinite(gain) else None})
                nq += 1
                continue
        key = np.round(p, 9) * 1e3 + np.nan_to_num(tt["eig"], nan=-1) + 1e-7 * rng.random(64)  # exact ties: random
        x = int(np.argmax(key))
        o = B.shot_outcome(cfg, obs.hits, x)
        obs.add_shot(x, o)
        steps.append({"type": "shot", "tile": B.tile_name(x), "outcome": o})
        nshots += 1
    return steps, obs


def job(args):
    agent, board, src_set, cfg, seed = args
    t0 = time.time()
    steps, obs = play(agent, tuple(cfg), seed)
    L = B.config_lengths(cfg)
    shots = [s for s in steps if s["type"] == "shot"]
    hits = sum(s["outcome"] > 0 for s in shots)
    r = {"agent": agent, "board": board, "set": src_set, "seed": seed, "cfg": list(cfg), "lengths": list(L),
         "steps": steps, "n_shots": len(shots), "hits": hits, "won": int(all(obs.sunk)),
         "n_questions": sum(s["type"] == "q" for s in steps), "precision": hits / len(shots), "sec": time.time() - t0}
    with open(OUT / "ref_nq_partial.jsonl", "a") as f:
        f.write(json.dumps(r) + "\n")
    with open(OUT / "ref_nq.log", "a") as f:
        f.write(f"{agent} {board} seed={seed} shots={r['n_shots']} q={r['n_questions']} won={r['won']} "
                f"prec={r['precision']:.3f} {r['sec']:.0f}s\n")
    return r


def boards():
    S = json.load(open(SEC))
    hb = {}
    for gid, v in S.items():
        if v["set"] == "H":
            hb[v["source"]] = ("HB", v["cfg"])
        if v["set"] == "F":
            hb[gid] = ("F", v["cfg"])
    return hb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--noisy-seeds", type=int, default=3)
    ap.add_argument("--greedy-seeds", type=int, default=5)
    ap.add_argument("--qa-seeds", type=int, default=3)
    ap.add_argument("--noisy-info-seeds", type=int, default=1, help="qa_noisy_info is ~20x slower (early broad posterior with noisy answers)")
    ap.add_argument("--procs", type=int, default=14)
    ap.add_argument("--agents", default="greedy,qa_exact,qa_exact_info,qa_noisy,qa_noisy_info")
    a = ap.parse_args()
    ags = a.agents.split(",")
    jobs = []
    for bid, (st, cfg) in sorted(boards().items()):
        for ag in ags:
            if ag.startswith("qa_noisy"):
                if st == "HB":
                    ns = a.noisy_info_seeds if ag.endswith("_info") else a.noisy_seeds
                    jobs += [(ag, bid, st, cfg, 7000 + k) for k in range(ns)]
            else:
                ns = a.greedy_seeds if ag == "greedy" else a.qa_seeds
                jobs += [(ag, bid, st, cfg, 7000 + k) for k in range(ns)]
    jobs.sort(key=lambda j: j[0] == "greedy")   # slowest first
    done = {}
    part = OUT / "ref_nq_partial.jsonl"
    if part.exists():
        for line in open(part):
            r = json.loads(line)
            done[(r["agent"], r["board"], r["seed"])] = r
    todo = [j for j in jobs if (j[0], j[1], j[4]) not in done]
    print(f"{len(jobs)} jobs, {len(done)} already done, {len(todo)} to run", flush=True)
    with Pool(a.procs) as p:
        new = p.map(job, todo, chunksize=1)
    allr = dict(done)
    for r in new:
        allr[(r["agent"], r["board"], r["seed"])] = r
    res = [allr[(j[0], j[1], j[4])] for j in jobs]
    with open(OUT / "ref_nq_games.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    import collections
    agg = collections.defaultdict(list)
    for r in res:
        agg[(r["agent"], r["set"])].append(r)
    for k, rr in sorted(agg.items()):
        print(k, len(rr), "won", np.mean([r["won"] for r in rr]), "shots", np.mean([r["n_shots"] for r in rr]),
              "q", np.mean([r["n_questions"] for r in rr]), "prec(pooled)",
              sum(r["hits"] for r in rr) / sum(r["n_shots"] for r in rr))


if __name__ == "__main__":
    main()
