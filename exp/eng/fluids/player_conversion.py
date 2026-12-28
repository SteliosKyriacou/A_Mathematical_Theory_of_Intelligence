"""Acquisition/conversion decomposition for AI players of the FLUIDS family.

For every (player, task) in data/referee_log.jsonl (test* excluded): the consistent set C of worlds that
reproduce the player's quantised readings (exact, uniform prior over all 163,800 worlds), the information
acquired I = log2(N/|C|), whether the player's submitted design succeeds, the posterior success probability of
the submitted design over C (p_post), and the success of the posterior-optimal design computed from the
player's OWN data (agents.posterior_design; the same routine the reference agents use) on the true world.
A player who acquired the information but did not convert it has a posterior design that would have succeeded
while its own design failed.  Output: out/player_conversion.json
"""
import json
import math
import os
from collections import defaultdict

import numpy as np

import agents as AG
import world as W
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import refauth as _RA  # noqa: E402  (MTI_EXCLUDE_PREFIXES; default "test" = pilot behaviour)

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    tasks = json.load(open(os.path.join(HERE, "secrets", "tasks.json")))["tasks"]
    hist = defaultdict(list)
    sub = {}
    for line in open(os.path.join(HERE, "data", "referee_log.jsonl")):
        r = json.loads(line)
        if _RA.is_excluded(r["player"]):
            continue
        if r["kind"] == "query":
            hist[(r["player"], r["task"])].append((r["query"], r["reading"]))
        elif r["kind"] == "submit":
            sub[(r["player"], r["task"])] = r
    rows = []
    for key in sorted(sub):
        p, t = key
        tv = tasks[t]
        theta = int(tv["theta_index"])
        C = AG.ALL_THETA
        for q, obs in hist[key]:
            closed, speed, tcv, node = W.parse_query(q)
            C = C[W.observe(C, closed, speed, tcv, node) == obs]
        assert theta in set(C.tolist())
        U, sp, _ = W.parse_design(sub[key]["design"])
        ok_post, _ = W.evaluate_design(C, U, sp, 0)
        rng = np.random.default_rng(12345)
        Ub, spb, val = AG.posterior_design(C, rng)
        okb, _ = W.evaluate_design(np.array([theta]), Ub, spb, 0)
        rows.append({"player": p, "task": t, "n_queries": len(hist[key]), "consistent": int(len(C)),
                     "I_acq": math.log2(W.N_THETA / len(C)), "success": bool(sub[key]["grade"]["success"]),
                     "p_post_submitted": float(ok_post.mean()), "p_post_bayes": float(val),
                     "bayes_design_success_on_truth": bool(okb[0])})
        print(rows[-1], flush=True)
    summ = {}
    for p in sorted({r["player"] for r in rows}):
        rs = [r for r in rows if r["player"] == p]
        summ[p] = {"n": len(rs), "successes": sum(r["success"] for r in rs),
                   "bayes_from_own_data_successes": sum(r["bayes_design_success_on_truth"] for r in rs),
                   "median_consistent": float(np.median([r["consistent"] for r in rs])),
                   "mean_I_acq": float(np.mean([r["I_acq"] for r in rs])),
                   "mean_p_post_submitted": float(np.mean([r["p_post_submitted"] for r in rs])),
                   "mean_p_post_bayes": float(np.mean([r["p_post_bayes"] for r in rs]))}
    json.dump({"rows": rows, "players": summ}, open(os.path.join(HERE, "out", "player_conversion.json"), "w"),
              indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
