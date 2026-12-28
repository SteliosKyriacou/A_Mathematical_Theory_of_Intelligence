"""Reference agents for Battleship (shots only, no questions), played on the SAME 18 human boards and on
fresh boards from the same generator.

Agents: greedy_hit (Bayes-greedy: shoot argmax_x p(x|h); ties -> higher EIG -> lower index),
        greedy_eig (shoot argmax EIG; ties -> higher p), random (uniform over hidden tiles).
Also: blind completion value s0_k(L) = max_{|T|=k} pi_L(all ship tiles in T) (lower bound by greedy
tile-removal on 400k weighted prior samples; Gamma for the completion goal is therefore an upper estimate).
Outputs: out/ref_games.jsonl, out/ref_summary.json, out/blind_completion.json
Usage: python ref_agents.py [--fresh N] [--seeds K]
"""
import argparse
import json
import os
import math
from multiprocessing import Pool
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import bs_core as B
import analysis_common as A

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MAXS = 40
N_IS_AGENT = 100000


def play(agent, cfg, seed):
    rng = np.random.default_rng(seed)
    L = B.config_lengths(cfg)
    obs = B.Obs(L)
    shots = []
    for t in range(MAXS):
        hidden = [x for x in range(64) if not (obs.revealed >> x) & 1]
        if agent == "random":
            x = int(rng.choice(hidden))
        else:
            post = B.posterior(obs, rng, n_is=N_IS_AGENT)
            tt = B.tile_tables(post, obs)
            p, e = np.nan_to_num(tt["hit"], nan=-1), np.nan_to_num(tt["eig"], nan=-1)
            if agent == "greedy_hit":
                key = np.round(p, 9) * 1e3 + e
            else:
                key = np.round(e, 9) * 1e3 + p
            x = int(np.argmax(key))
        o = B.shot_outcome(cfg, obs.hits, x)
        obs.add_shot(x, o)
        shots.append((x, o))
        if all(obs.sunk):
            break
    return shots


def job(args):
    agent, board_id, cfg, seed = args
    shots = play(agent, tuple(cfg), seed)
    L = B.config_lengths(cfg)
    hits = sum(o > 0 for _, o in shots)
    return {"agent": agent, "board": board_id, "seed": seed, "cfg": list(cfg), "lengths": list(L),
            "shots": [B.tile_name(x) for x, _ in shots], "outcomes": [o for _, o in shots],
            "n_shots": len(shots), "hits": hits, "won": int(hits == sum(L)), "precision": hits / len(shots),
            "s0": A.s0_of(L)}


def blind_completion(L, n=400000, seed=7):
    rng = np.random.default_rng(seed)
    post = B.posterior(B.Obs(L), rng, n_is=n)
    occ = np.zeros(post["cfg"].shape[0], dtype=np.uint64)
    for c in range(4):
        occ |= B.SPAN_MASK[post["cfg"][:, c]]
    w = post["w"]
    T = (1 << 64) - 1
    alive = np.ones(len(w), bool)
    res = {64: 1.0}
    for k in range(63, sum(L) - 1, -1):
        best, bx = -1, None
        for x in range(64):
            if not (T >> x) & 1:
                continue
            keep = alive & ((occ & np.uint64(1 << x)) == 0)
            m = w[keep].sum()
            if m > best:
                best, bx = m, x
        T &= ~(1 << bx)
        alive &= (occ & np.uint64(1 << bx)) == 0
        res[k] = float(best)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, default=300)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--procs", type=int, default=14)
    a = ap.parse_args()
    ctx = json.load(open(HERE.parent / "raw/battleship/experiments/collaborative/contexts/battleship-full-v1-boards.json"))
    hb = {k: B.grid_to_config(np.where(np.array(v) == -1, 0, np.array(v))) for k, v in ctx["boards"].items()}
    fresh = B.sample_generator(90210, a.fresh)   # population boards (NOT the referee's fresh set)
    jobs = []
    for agent in ["greedy_hit", "greedy_eig", "random"]:
        for bid, cfg in hb.items():
            for s in range(a.seeds if agent != "random" else 20):
                jobs.append((agent, bid, cfg, 1000 + s))
        for i, cfg in enumerate(fresh):
            jobs.append((agent, f"pop{i:03d}", cfg, 5000 + i))
    with Pool(a.procs) as p:
        res = p.map(job, jobs, chunksize=2)
    with open(OUT / "ref_games.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    summ = {}
    for agent in ["greedy_hit", "greedy_eig", "random"]:
        for grp, pred in [("human_boards", lambda r: r["board"].startswith("B")), ("population", lambda r: r["board"].startswith("pop"))]:
            rr = [r for r in res if r["agent"] == agent and pred(r)]
            summ[f"{agent}/{grp}"] = {"n": len(rr), "won": float(np.mean([r["won"] for r in rr])),
                                      "mean_shots_won": float(np.mean([r["n_shots"] for r in rr if r["won"]])) if any(r["won"] for r in rr) else None,
                                      "precision": float(np.mean([r["precision"] for r in rr])),
                                      "Gamma_G1": float(np.mean([math.log2(r["precision"] / r["s0"]) for r in rr]))}
        per_board = {}
        for bid in hb:
            rr = [r for r in res if r["agent"] == agent and r["board"] == bid]
            per_board[bid] = {"precision": float(np.mean([r["precision"] for r in rr])), "won": float(np.mean([r["won"] for r in rr])),
                              "n_shots": float(np.mean([r["n_shots"] for r in rr]))}
        summ[f"{agent}/per_board"] = per_board
    json.dump(summ, open(OUT / "ref_summary.json", "w"), indent=1)
    Ls = sorted(set(B.config_lengths(c) for c in hb.values()))
    with Pool(min(a.procs, len(Ls))) as p:
        bc = p.map(blind_completion, Ls)
    json.dump({json.dumps(list(L)): r for L, r in zip(Ls, bc)}, open(OUT / "blind_completion.json", "w"), indent=0)
    print(json.dumps({k: v for k, v in summ.items() if "per_board" not in k}, indent=1))


if __name__ == "__main__":
    main()
