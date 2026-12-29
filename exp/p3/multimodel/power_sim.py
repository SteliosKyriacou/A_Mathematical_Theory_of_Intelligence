#!/usr/bin/env python3
"""Positive control / power analysis for the residual contamination test (P3 Section 5, round-4 R2-M1 / R1-M6).

A planted-knowledge reference agent plays the 18 BattleshipQA boards through the same exact-posterior engine as the
reference agents (../battleship/ref_agents_nq.py, agent 'greedy'): before each shot, with probability beta it uses
board knowledge (shoots a uniformly chosen still-hidden ship tile: a guaranteed hit), otherwise it shoots the
posterior argmax. Every shot is scored as in the paper: p_chosen = posterior hit probability of the chosen tile given
everything observed (no questions here, so 'board' = 'full' posterior); residual = log2(sum hits / sum p_chosen).

Output: out/power_sim_games.jsonl (one line per game) and out/power_sim.json:
  * mean residual shift delta(beta) (beta = 0 is the no-knowledge control) on the 18 boards;
  * detection rate of the paper's test (paired board bootstrap 95% CI of residual(knowledge) - residual(control)
    excludes 0) over replicate pairs of games, per beta;
  * minimal detectable shift at 80% power for the CI half-widths observed in Table mm-contam.
Usage: $REPO/.venv/bin/python power_sim.py [--seeds 8] [--procs 12]
"""
import argparse, json, math, os, sys, time
from multiprocessing import Pool
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np

HERE = Path(__file__).resolve().parent
BS = HERE.parent / "battleship"
sys.path.insert(0, str(BS))
os.chdir(BS)
import bs_core as B      # noqa: E402
import bs_exact as E     # noqa: E402

OUT = HERE / "out"
BETAS = [0.0, 0.05, 0.10, 0.20, 0.30]
MAXS = 40


def play(cfg, beta, seed):
    rng = np.random.default_rng(seed)
    cfg_arr = np.array(cfg)
    ship = B.config_to_grid(cfg).ravel() > 0          # ship tiles
    obs = B.Obs(B.config_lengths(cfg))
    rows = []
    while len(rows) < MAXS and not all(obs.sunk):
        tt = E.posterior_tables(obs, rng)
        p = np.nan_to_num(tt["hit"], nan=-1)
        oracle = rng.random() < beta
        if oracle:   # planted knowledge: a still-hidden ship tile, chosen uniformly
            rev = obs.revealed
            hidden = [x for x in range(64) if ship[x] and not (rev >> x) & 1]
            x = int(rng.choice(hidden))
        else:        # posterior argmax (ties: higher EIG, then random), as the 'greedy' reference agent
            key = np.round(p, 9) * 1e3 + np.nan_to_num(tt["eig"], nan=-1) + 1e-7 * rng.random(64)
            x = int(np.argmax(key))
        o = B.shot_outcome(cfg_arr, obs.hits, x)
        rows.append({"p": float(tt["hit"][x]), "hit": int(o > 0), "oracle": int(oracle)})
        obs.add_shot(x, o)
    return rows


def job(a):
    board, cfg, beta, seed = a
    t0 = time.time()
    rows = play(tuple(cfg), beta, seed)
    r = {"board": board, "beta": beta, "seed": seed, "n_shots": len(rows), "hits": sum(x["hit"] for x in rows),
         "sum_p": sum(x["p"] for x in rows), "n_oracle": sum(x["oracle"] for x in rows), "sec": round(time.time() - t0, 1)}
    with open(OUT / "power_sim_games.jsonl", "a") as f:
        f.write(json.dumps(r) + "\n")
    return r


def boards():
    S = json.load(open(BS / "secrets" / "boards.json"))
    return {v["source"]: v["cfg"] for gid, v in S.items() if v["set"] == "H"}


def analyse(seeds):
    R = [json.loads(l) for l in open(OUT / "power_sim_games.jsonl")]
    bd = sorted({r["board"] for r in R})
    idx = {(r["board"], r["beta"], r["seed"]): r for r in R}
    rng = np.random.default_rng(2027)
    NB, NREP = 2000, 400
    VB = rng.multinomial(len(bd), np.ones(len(bd)) / len(bd), size=NB).astype(float)
    out = {"betas": BETAS, "boards": len(bd), "seeds_per_board": seeds, "agent": "greedy (shots only) + planted knowledge",
           "per_beta": {}}

    def arr(beta, seed_of_board):
        H = np.array([idx[(b, beta, seed_of_board[i])]["hits"] for i, b in enumerate(bd)], float)
        P = np.array([idx[(b, beta, seed_of_board[i])]["sum_p"] for i, b in enumerate(bd)], float)
        return H, P

    for beta in BETAS:
        sub = [r for r in R if r["beta"] == beta]
        H = sum(r["hits"] for r in sub); P = sum(r["sum_p"] for r in sub); N = sum(r["n_shots"] for r in sub)
        d = {"games": len(sub), "shots_per_game": N / len(sub), "oracle_share": sum(r["n_oracle"] for r in sub) / N,
             "residual_pooled": math.log2(H / P)}
        if beta > 0:
            det, diffs = 0, []
            for _ in range(NREP):
                s1 = rng.integers(0, seeds, len(bd)); s0 = rng.integers(0, seeds, len(bd))
                H1, P1 = arr(beta, s1)
                H0, P0 = arr(0.0, s0)
                est = math.log2(H1.sum() / P1.sum()) - math.log2(H0.sum() / P0.sum())
                bs = np.log2((VB @ H1) / (VB @ P1)) - np.log2((VB @ H0) / (VB @ P0))
                lo, hi = np.percentile(bs, [2.5, 97.5])
                det += (lo > 0) or (hi < 0)
                diffs.append(est)
            d["detection_rate_95"] = det / NREP
            d["mean_shift"] = float(np.mean(diffs))
            d["sd_shift_between_replicates"] = float(np.std(diffs))
        out["per_beta"][str(beta)] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--procs", type=int, default=12)
    ap.add_argument("--analyse-only", action="store_true")
    a = ap.parse_args()
    if not a.analyse_only:
        done = set()
        if (OUT / "power_sim_games.jsonl").exists():
            done = {(r["board"], r["beta"], r["seed"]) for r in map(json.loads, open(OUT / "power_sim_games.jsonl"))}
        jobs = [(b, cfg, beta, s) for b, cfg in sorted(boards().items()) for beta in BETAS for s in range(a.seeds)
                if (b, beta, s) not in done]
        print(len(jobs), "games to play", flush=True)
        with Pool(a.procs) as pool:
            for i, r in enumerate(pool.imap_unordered(job, jobs)):
                if i % 50 == 0:
                    print(i, r, flush=True)
    res = analyse(a.seeds)
    json.dump(res, open(OUT / "power_sim.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
