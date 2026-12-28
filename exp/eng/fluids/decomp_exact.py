"""Exact posterior-expected quantities for the hydraulics decomposition (round-2 revision; review R1 M1-M2).

For every (player, task) in data/referee_log.jsonl (players excluded by refauth.is_excluded are skipped) and for the
information-greedy reference on the 20 official tasks (data/refs.jsonl, checkpoints K = 2, 4, 6, 8):
  C        = worlds reproducing every quantised reading (exact, all 163,800 worlds)
  feasible = worlds of C on which SOME admissible design succeeds (exact: every world of C is graded against all
             900 upgrade sets x 41 pump speeds with s0.grade_sets)
  posterior = uniform on C restricted to feasible worlds (the conditioned prior stated in the rules, from which
              the tasks were drawn)
  p_bayes  = max over ALL 36,900 designs of the posterior success (exact argmax; replaces the subsampled
             agents.posterior_design routine, which could return a design with posterior success 0, e.g. v3 fn02)
  p_sub    = posterior success of the submitted design
The unconditioned values (uniform on C, as in the round-1 analysis) are also stored: p_uncond = p_cond * f_C.
Output: out/decomp_exact.json.   Runtime ~10-20 min (dominated by grading the consistent sets).
  python decomp_exact.py [players|refs|all]
"""
import json
import os
import sys
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import design_opt as DO  # noqa: E402
import refauth as RA  # noqa: E402
import s0 as S0  # noqa: E402
import world as W  # noqa: E402

OUT = os.path.join(HERE, "out", "decomp_exact.json")
SETS = DO.all_upgrade_sets()
SET_INDEX = {tuple(sorted(u)): j for j, u in enumerate(SETS)}
ALL = np.arange(W.N_THETA)


def consistent(history):
    C = ALL
    for q, obs in history:
        closed, speed, tcv, node = W.parse_query(q)
        C = C[W.observe(C, closed, speed, tcv, node) == obs]
    return C


def exact_post(C, design=None, theta=None):
    """Grade every design on every world of C; return the conditioned/unconditioned posterior quantities."""
    counts, n_ok = S0.grade_sets(C, SETS, chunk_worlds=max(1, min(len(C), 1200)), chunk_sets=30)
    feas = n_ok > 0
    nf = int(feas.sum())
    r = {"consistent": int(len(C)), "feasible": nf, "f_C": nf / len(C)}
    j, s = np.unravel_index(np.argmax(counts), counts.shape)
    r["p_bayes_cond"] = float(counts[j, s] / nf) if nf else 0.0
    r["p_bayes_uncond"] = float(counts[j, s] / len(C))
    Ub, spb = SETS[j], float(W.DESIGN_SPEEDS[s])
    r["bayes_design"] = {"upgrades": [[W.PIPE_IDS[k], d] for k, d in Ub], "pump_speed": spb}
    if theta is not None:
        ok, _ = W.evaluate_design(np.array([theta]), Ub, spb, 0)
        r["bayes_design_success_on_truth"] = bool(ok[0])
    if design is not None:
        U, sp, _ = W.parse_design(design)
        ok, _ = W.evaluate_design(C, U, sp, 0)
        r["p_sub_cond"] = float(ok[feas].mean()) if nf else 0.0
        r["p_sub_uncond"] = float(ok.mean())
    return r


def players():
    tasks = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    old = {(r["player"], r["task"]): r for r in json.load(open(os.path.join(HERE, "out", "player_conversion.json")))["rows"]}
    hist, sub = defaultdict(list), {}
    for line in open(os.path.join(HERE, "data", "referee_log.jsonl")):
        r = json.loads(line)
        if RA.is_excluded(r["player"]):
            continue
        if r["kind"] == "query":
            hist[(r["player"], r["task"])].append((r["query"], r["reading"]))
        elif r["kind"] == "submit":
            sub[(r["player"], r["task"])] = r
    rows = []
    for key in sorted(sub):
        p, t = key
        theta = int(tasks[t]["theta_index"])
        C = consistent(hist[key])
        assert theta in set(C.tolist())
        t0 = time.time()
        r = {"who": p, "task": t, "n_queries": len(hist[key]), "success": bool(sub[key]["grade"]["success"]),
             **exact_post(C, sub[key]["design"], theta),
             "p_bayes_routine_uncond_round1": old[key]["p_post_bayes"], "sec": round(time.time() - t0, 1)}
        rows.append(r)
        print({k: r[k] for k in ("who", "task", "consistent", "f_C", "p_bayes_cond", "p_sub_cond", "success",
                                 "p_bayes_routine_uncond_round1", "sec")}, flush=True)
    return rows


def players_from_log(path):
    """Rebuild the player rows from the printed log of a (completed) players() run.  Exact identities: infeasible
    worlds fail every design, so p_uncond = p_cond * f_C for both p_bayes and p_sub.  The success on the true world
    of the exact Bayes design is not printed and is left None."""
    import ast
    rows = []
    for line in open(path):
        if line.startswith("{'who'"):
            r = ast.literal_eval(line.strip())
            r["p_bayes_uncond"] = r["p_bayes_cond"] * r["f_C"]
            r["p_sub_uncond"] = r["p_sub_cond"] * r["f_C"]
            r["bayes_design_success_on_truth"] = None
            rows.append(r)
    return rows


def refs(ks=(2, 4, 6, 8), cmax=3000):
    tasks = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    rows = []
    for line in open(os.path.join(HERE, "data", "refs.jsonl")):
        r = json.loads(line)
        if r["kind"] != "greedy" or r["set"] != "official":
            continue
        theta = int(tasks[r["instance"]]["theta_index"])
        for Kc in ks:
            h = [({"close": q["close"], "pump_speed": q["pump_speed"], "tcv": q["tcv"], "node": q["node"]},
                  q["reading"]) for q in r["history"][:Kc]]
            C = consistent(h)
            d = r["designs"][str(Kc)]
            des = {"upgrades": [{"pipe": W.PIPE_IDS[k], "diameter_mm": dd} for k, dd in d["U"]],
                   "pump_speed": d["speed"]}
            if len(C) > cmax:   # posterior too large to grade exhaustively here; skip (not used in the split)
                rows.append({"who": "greedy", "task": r["instance"], "K": Kc, "consistent": int(len(C)),
                             "success": d["success"], "skipped": True})
                continue
            t0 = time.time()
            x = {"who": "greedy", "task": r["instance"], "K": Kc, "success": d["success"],
                 **exact_post(C, des, theta), "sec": round(time.time() - t0, 1)}
            rows.append(x)
            print({k: x[k] for k in ("task", "K", "consistent", "f_C", "p_bayes_cond", "p_sub_cond", "success")},
                  flush=True)
    return rows


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    if what in ("players", "all"):
        res["players"] = players()
        res.pop("players_note", None)   # direct output (includes bayes_design_success_on_truth)
    if what in ("refs", "all"):
        res["greedy_official"] = refs()
    if what == "players_from_log":       # python decomp_exact.py players_from_log logs/decomp_exact_players.log
        res["players"] = players_from_log(sys.argv[2])
        res["players_note"] = "rebuilt from the log of a completed players() run (bayes_design_success_on_truth not logged)"
    if what == "refs_fast":              # K = 4, 6, 8 only (posteriors of at most 400 worlds)
        res["greedy_official"] = refs(ks=(4, 6, 8), cmax=400)
    json.dump(res, open(OUT, "w"), indent=1)
