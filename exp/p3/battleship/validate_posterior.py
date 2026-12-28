"""Validate the importance-sampling posterior (n_is=200k, as used for human/AI analysis) against exact enumeration
on random mid-game states (states where exact enumeration with product cap 4e5 is feasible). Output: out/posterior_validation.json"""
import json, os
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import bs_core as B

rng = np.random.default_rng(3); res = []
for c in B.sample_generator(777, 12):
    o = B.Obs(B.config_lengths(c))
    for t in range(22):
        hid = [x for x in range(64) if not (o.revealed >> x) & 1]
        x = int(rng.choice(hid)); o.add_shot(x, B.shot_outcome(c, o.hits, x))
        if t in (13, 17, 21):
            pe = B.posterior(o, np.random.default_rng(0), exact_cap=400000)
            if not pe["exact"]:
                continue
            pi = B.posterior(o, np.random.default_rng(1), n_is=200000, exact_cap=0)
            a = B.tile_tables(pe, o); b = B.tile_tables(pi, o)
            res.append({"n_exact": pe["n"], "ess_is": pi["ess"], "max_abs_dp": float(np.nanmax(np.abs(a["hit"] - b["hit"]))),
                        "max_abs_dEIG": float(np.nanmax(np.abs(a["eig"] - b["eig"])))})
out = {"n_states": len(res), "max_abs_dp": max(r["max_abs_dp"] for r in res), "max_abs_dEIG": max(r["max_abs_dEIG"] for r in res), "states": res}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out/posterior_validation.json"), "w"), indent=0)
print({k: v for k, v in out.items() if k != "states"})
