"""P2b control: reachable outcomes of one experiment under the prior (review round 1, M5 'ceiling').

For every candidate experiment of the reference agents (33 log-spaced frequencies on [0.01, 100] rad/s, 24 step
times on [0.1, 150] s) count the distinct quantized outcomes actually reached by the feasible prior plants of the
family's big prior sample, and their empirical entropy, to compare with log2(1/s0) = 6.07 bits.

usage: .venv/bin/python exp/p2x/control_outcomes.py -> out/analysis/control/outcomes.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "eng", "control"))
import plant as PL  # noqa: E402
import prior_sample as PS  # noqa: E402
import infer as IF  # noqa: E402
import agents as AG  # noqa: E402


def main():
    z = PS.load()
    thm = PL.th_matrix(z["th"])[z["feas"]]
    codes = IF.outcome_codes(thm, AG.CAND)
    rows = []
    for j, q in enumerate(AG.CAND):
        _, cnt = np.unique(codes[:, j], return_counts=True)
        p = cnt / cnt.sum()
        rows.append(dict(query=q, distinct=int(len(cnt)), entropy_bits=float(-(p * np.log2(p)).sum())))
    fr = [r for r in rows if r["query"]["type"] == "freq"]
    st = [r for r in rows if r["query"]["type"] == "step"]
    out = dict(n_plants=int(len(thm)), rows=rows,
               freq=dict(distinct_min=min(r["distinct"] for r in fr), distinct_max=max(r["distinct"] for r in fr),
                         H_min=min(r["entropy_bits"] for r in fr), H_max=max(r["entropy_bits"] for r in fr),
                         argmin=min(fr, key=lambda r: r["distinct"])["query"], argmax=max(fr, key=lambda r: r["distinct"])["query"]),
               step=dict(distinct_min=min(r["distinct"] for r in st), distinct_max=max(r["distinct"] for r in st),
                         H_min=min(r["entropy_bits"] for r in st), H_max=max(r["entropy_bits"] for r in st)))
    json.dump(out, open(os.path.join(HERE, "out", "analysis", "control", "outcomes.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("n_plants", "freq", "step")}, indent=1))


if __name__ == "__main__":
    main()
