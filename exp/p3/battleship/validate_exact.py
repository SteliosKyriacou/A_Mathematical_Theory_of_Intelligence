"""Validate the exact factored posterior (bs_exact) against
  (1) bs_core's explicit enumeration (materialised configurations) on states where it is feasible;
  (2) exact prior marginals (bs_core.exact_prior_marginals) for 6 length multisets;
  (3) importance sampling (bs_core.posterior, 200k draws) on AI-game states WITH formal question answers, wherever
      IS does not degenerate (ESS >= 2000), and record how often IS fails (no consistent draw / ESS < 2000).
Output: out/posterior_validation_exact.json
"""
import json
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import bs_core as B
import bs_exact as E

HERE = Path(__file__).resolve().parent


def states_from_ai(max_per_game=4):
    import analyze_ai as AI
    att = [a for a in AI.load_attempts(False) if a["complete"]]
    out = []
    rng = np.random.default_rng(1)
    for a in att:
        obs = B.Obs(a["lengths"])
        cand = []
        for k, v in a["steps"]:
            if k == "q":
                obs.questions.append(v)
            else:
                if obs.questions:
                    cand.append(obs.copy())
                obs.add_shot(v, B.shot_outcome(a["cfg"], obs.hits, v))
        for i in rng.permutation(len(cand))[:max_per_game]:
            out.append((a["player"], a["game"], cand[i]))
    return out


def job_is(arg):
    pl, g, obs = arg
    ex = E.tables(obs)
    try:
        post = B.posterior(obs, np.random.default_rng(5), n_is=200_000, exact_cap=0)
        ok = post["ess"] >= E.MIN_ESS
    except ValueError:
        return {"player": pl, "game": g, "n_exact": ex["n"], "is_status": "no_consistent_draw"}
    tt = B.tile_tables(post, obs)
    r = {"player": pl, "game": g, "n_exact": ex["n"], "ess": post["ess"],
         "is_status": "ok" if ok else "low_ess",
         "max_abs_dp": float(np.nanmax(np.abs(ex["hit"] - tt["hit"]))),
         "max_abs_dEIG": float(np.nanmax(np.abs(ex["eig"] - tt["eig"])))}
    return r


def main():
    res = {}
    # (2) prior marginals
    pm = []
    for L in [(2, 3, 4, 5), (2, 2, 3, 3), (3, 3, 4, 4), (2, 2, 2, 2), (5, 5, 4, 4), (2, 3, 3, 5)]:
        t = E.tables(B.Obs(L))
        m, Z, n = B.exact_prior_marginals(L)
        pm.append({"L": L, "max_abs_dmarg": float(np.max(np.abs(t["P"][:, 1:].sum(1) - m))), "rel_dZ": abs(t["Z"] - Z) / Z,
                   "n_match": int(t["n"]) == int(n)})
    res["prior_marginals"] = pm
    # (1) vs explicit enumeration on random mid-game states with random questions (incl. joint 'any' questions)
    rng = np.random.default_rng(3)
    ex = []
    for c in B.sample_generator(777, 10):
        o = B.Obs(B.config_lengths(c))
        for t_ in range(20):
            hid = [x for x in range(64) if not (o.revealed >> x) & 1]
            x = int(rng.choice(hid)); o.add_shot(x, B.shot_outcome(c, o.hits, x))
            if t_ in (6, 10, 14, 19):
                T = int(sum(1 << int(y) for y in rng.choice(64, 6, replace=False)))
                o.questions.append(("tiles", None, T, bool(B.question_truth(np.array(c), ("tiles", None, T))[0])))
                col = int(rng.integers(1, 5))
                o.questions.append(("horizontal", col, None, bool(B.question_truth(np.array(c), ("horizontal", col, None))[0])))
                pe = B.posterior(o, np.random.default_rng(0), exact_cap=2_000_000)
                if not pe["exact"]:
                    continue
                a = B.tile_tables(pe, o); b = E.tables(o)
                ex.append({"n": int(b["n"]), "n_match": int(pe["n"]) == int(b["n"]), "max_abs_dP": float(np.nanmax(np.abs(a["P"] - b["P"])))})
    res["vs_explicit_enumeration"] = {"n_states": len(ex), "all_counts_match": all(e["n_match"] for e in ex),
                                      "max_abs_dP": max(e["max_abs_dP"] for e in ex)}
    # (3) vs IS on AI states with question answers
    st = states_from_ai()
    with Pool(8) as p:
        rr = p.map(job_is, st, chunksize=2)
    ok = [r for r in rr if r["is_status"] == "ok"]
    res["vs_IS_on_AI_question_states"] = {
        "n_states": len(rr), "is_ok": len(ok),
        "is_no_consistent_draw": sum(r["is_status"] == "no_consistent_draw" for r in rr),
        "is_low_ess": sum(r["is_status"] == "low_ess" for r in rr),
        "max_abs_dp_where_ok": max((r["max_abs_dp"] for r in ok), default=None),
        "median_abs_dp_where_ok": float(np.median([r["max_abs_dp"] for r in ok])) if ok else None,
        "max_abs_dEIG_where_ok": max((r["max_abs_dEIG"] for r in ok), default=None),
        "median_n_exact": float(np.median([r["n_exact"] for r in rr]))}
    res["states_IS"] = rr
    json.dump(res, open(HERE / "out/posterior_validation_exact.json", "w"), indent=0, default=float)
    print(json.dumps({k: v for k, v in res.items() if k != "states_IS"}, indent=1, default=float))


if __name__ == "__main__":
    main()
