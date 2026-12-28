"""Control and hydraulics families on their finite surrogates (cache/<fam>.npz, built by build_<fam>.py):
exact decision-tree evaluation of info-max / goal-directed / random experiment selection, the exact 1-step
optimum, a 2-step optimum (exact for control; for hydraulics restricted to first experiments among the top
TOP2 one-step candidates, a lower bound), the P1 value curve V(L), and the AI players' plan-value curves.
  python run_finite.py control|fluids -> out/<fam>.json
"""
import json
import os
import sys
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402

CFG = {"control": {"KMAX": 5, "NRAND": 100, "TOP2": None, "logO": {"freq": np.log2(83 * 36), "step": np.log2(243)}},
       "fluids": {"KMAX": 5, "NRAND": 100, "TOP2": 30, "logO": 4.0}}


def load(fam):
    z = np.load(os.path.join(HERE, "cache", fam + ".npz"))
    S = np.unpackbits(z["S"], axis=1, count=int(z["nS"])).astype(bool)
    return z, S


def ai_games(fam, z):
    FAM = os.path.join(os.path.dirname(HERE), fam)
    games = defaultdict(list)
    subs = {}
    if fam == "control":
        sys.path.insert(0, FAM)
        import plant as PL
        keys = [json.dumps(json.loads(q), sort_keys=True) for q in z["queries"]]
        lut = {k: i for i, k in enumerate(keys)}
        cond = {"h1": "A", "h2": "A", "h3": "B", "h4": "B"}
    else:
        lut = {}
        for i, c in enumerate(z["cfgs"]):
            cl, sp, tcv = json.loads(c)
            lut[(tuple(cl), float(sp), int(tcv))] = i
        sys.path.insert(0, FAM)
        import world as W
        cond = {"v1": "A", "v2": "A", "v3": "B", "v4": "B"}
    for line in open(os.path.join(FAM, "data", "referee_log.jsonl")):
        r = json.loads(line)
        p = str(r.get("player", ""))
        if p.startswith("test") or p not in cond:
            continue
        if r.get("kind") == "query":
            q = r["query"]
            if fam == "control":
                e = lut[json.dumps(PL.validate_query(q), sort_keys=True)]
            else:
                cl = tuple(sorted(W.PIPE_IDS.index(x) for x in q.get("close", [])))
                e = lut[(cl, float(q["pump_speed"]), int(q.get("tcv", 0)))] * 12 + W.JUNCTIONS.index(q["node"])
            games[(p, r["task"])].append(int(e))
        elif r.get("kind") == "submit":
            subs[(p, r["task"])] = bool(r["grade"]["success"])
    return [{"player": p, "cond": cond[p], "task": t, "exps": e, "success": subs.get((p, t))}
            for (p, t), e in sorted(games.items())]


def main():
    fam = sys.argv[1]
    cf = CFG[fam]
    z, S = load(fam)
    OBS = z["OBS"]
    npool = int(z["n_pool"])
    N = S.shape[1]
    t0 = time.time()
    P = core.Problem(np.ones(N), S, OBS[:npool], name=fam)
    PA = core.Problem(np.ones(N), S, OBS, name=fam + "-all")
    print(fam, "worlds", N, "designs(unique)", P.S.shape[0], "pool", npool, "all exps", OBS.shape[0], flush=True)
    rec = {"fam": fam, "N": N, "n_pool": npool, "s0": P.node_value(np.arange(N)), "s_full": float(S.any(0).mean())}
    for kind in ("info", "goal", "goalp"):
        t1 = time.time()
        succ = np.zeros((cf["KMAX"] + 1, N), bool)
        s, nodes = P.tree(kind, cf["KMAX"], succ=succ)
        rec[kind], rec[kind + "_nodes"] = s.tolist(), nodes.tolist()
        rec[kind + "_succ"] = [np.packbits(r).tobytes().hex() for r in succ]
        print(kind, np.round(s, 4).tolist(), nodes.tolist(), round(time.time() - t1), flush=True)
    rng = np.random.default_rng(12345)
    R, RC, RS = [], [], []
    for _ in range(cf["NRAND"]):
        seq = rng.permutation(npool)[:cf["KMAX"]]
        v, c = P.plan_value(seq)
        R.append(v.tolist()); RC.append(c.tolist()); RS.append(seq.tolist())
    rec["random_runs"], rec["random_cells"], rec["random_seqs"] = R, RC, RS
    print("random", np.round(np.mean(R, 0), 4).tolist(), round(time.time() - t0), flush=True)
    root = np.arange(N)
    look = P.lookahead(root)
    rec["opt1"] = float(look.max())
    first = np.arange(npool) if cf["TOP2"] is None else np.argsort(-look)[:cf["TOP2"]]
    best2 = 0.0
    for e1 in first:
        codes = P.OBS[e1]
        tot = 0.0
        for c in np.unique(codes):
            Cc = root[codes == c]
            tot += float(P.lookahead(Cc).max()) if len(Cc) > 1 else P.node_value(Cc)
        best2 = max(best2, tot)
    rec["opt2"] = best2
    rec["opt2_exact"] = cf["TOP2"] is None
    print("opt1", rec["opt1"], "opt2", best2, round(time.time() - t0), flush=True)
    # AI plan values (experiment sequences of the AI players, evaluated as fixed plans on the surrogate)
    games = ai_games(fam, z)
    for g in games:
        v, c = PA.plan_value(g["exps"])
        g["plan_value"], g["plan_cells"] = v.tolist(), c.tolist()
    rec["ai"] = games
    if fam == "control":
        types = ["freq" if json.loads(q)["type"] == "freq" else "step" for q in z["queries"]]
        rec["exp_logO"] = [float(cf["logO"][t]) for t in types]
    else:
        rec["exp_logO"] = [4.0] * OBS.shape[0]
    # realized revelation factor of each pool experiment on the surrogate (number of distinct outcomes)
    rec["exp_cells"] = [int(len(np.unique(OBS[e]))) for e in range(OBS.shape[0])]
    Ls = {1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 128.0, 256.0, 512.0, 1024.0, 2048.0, float(N)}
    for kind in ("info", "goal", "goalp"):
        Ls |= {float(n) for n in rec[kind + "_nodes"]}
    Ls = sorted(L for L in Ls if L <= N)
    t1 = time.time()
    rec["V"] = dict(zip([str(L) for L in Ls], core.V_coverage(P.w, S, Ls)))
    print("V", {k: round(v, 4) for k, v in rec["V"].items()}, round(time.time() - t1), flush=True)
    rec["seconds"] = time.time() - t0
    json.dump(rec, open(os.path.join(HERE, "out", fam + ".json"), "w"))
    print("done", round(rec["seconds"]))


if __name__ == "__main__":
    main()
