"""Finite surrogate of the CONTROL family for the prediction tests (offline simulator only).
Worlds: a uniform random subsample of the feasible plants of the large prior sample (control/data/prior, the
sample used for s0 and the reference agents; success of every reference-grid design precomputed there).
Designs: the 6,364-design reference grid.  Experiments: frequency tests at 49 log-spaced w in [0.01, 100] rad/s
and step samples at 36 log-spaced t in [0.1, 150] s plus t = 200 s, quantized exactly as by the referee, plus every
query used by an AI player (for the AI plan-value curves).
  python build_control.py [n_sample] -> cache/control.npz
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FAM = os.path.join(os.path.dirname(HERE), "control")
sys.path.insert(0, FAM)
import plant as PL  # noqa: E402
import prior_sample as PS  # noqa: E402

SEED = 2027 + 300 + 55_000


def codes(th, queries):
    """(Q, P) integer outcome codes, identical to the referee's quantization (checked in main)."""
    out = []
    fw = [q["w"] for q in queries if q["type"] == "freq"]
    st = [q["t"] for q in queries if q["type"] == "step"]
    if fw:
        mag, ph = PL.freq_resp(th, fw)
        G, Ph = PL.q_gain(mag), PL.q_phase(ph)
    if st:
        Y = PL.q_step(PL.step_resp_many(th, st))
    i = j = 0
    for q in queries:
        if q["type"] == "freq":
            out.append(G[:, i].astype(np.int64) * 1000 + Ph[:, i]); i += 1
        else:
            out.append(np.rint(Y[:, j] * 100).astype(np.int64) + 10**6); j += 1
    return np.array(out)


def ai_queries():
    qs = []
    for line in open(os.path.join(FAM, "data", "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("kind") != "query" or str(r.get("player", "")).startswith("test"):
            continue
        q = PL.validate_query(r["query"])
        qs.append(json.dumps(q, sort_keys=True))
    return [json.loads(s) for s in sorted(set(qs))]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    z = PS.load()
    feas = np.flatnonzero(z["feas"])
    rng = np.random.default_rng(SEED)
    pick = np.sort(rng.choice(feas, n, replace=False))
    th = {k: v[pick] for k, v in z["th"].items()}
    S = z["S"][pick].T                                       # (D, N)
    pool = [PL.validate_query({"type": "freq", "w": float(w)}) for w in np.geomspace(0.01, 100, 49)] + \
           [PL.validate_query({"type": "step", "t": float(t)}) for t in np.geomspace(0.1, 150, 36)] + \
           [PL.validate_query({"type": "step", "t": 200.0})]
    aiq = ai_queries()
    allq = pool + [q for q in aiq if q not in pool]
    O = codes(th, allq)
    # check against the referee's experiment() on a few plants
    bad = 0
    for i in range(20):
        t = {k: (bool(v[i]) if k in ("res", "rhp") else float(v[i])) for k, v in th.items()}
        for qi in (0, 20, 48, 50, 70, 85):
            o = PL.experiment(t, allq[qi])
            c = codes(PL.th_arr([t]), [allq[qi]])[0, 0]
            if "y" in o:
                y = -999.0 if o["y"] == "below" else 999.0 if o["y"] == "above" else o["y"]
                ref = int(np.rint(y * 100)) + 10**6
            else:
                g = -999 if o["gain_db"] == "below" else 999 if o["gain_db"] == "above" else o["gain_db"]
                ref = g * 1000 + o["phase_deg"]
            bad += int(ref != c)
    print("code mismatches vs referee experiment():", bad, "of 120")
    os.makedirs(os.path.join(HERE, "cache"), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, "cache", "control.npz"), pick=pick, S=np.packbits(S, axis=1),
                        nS=S.shape[1], OBS=O, n_pool=len(pool), queries=np.array([json.dumps(q) for q in allq]))
    print("saved", S.shape, O.shape, "s0(sample)", S.mean(1).max(), "s_full", S.any(0).mean())


if __name__ == "__main__":
    main()
