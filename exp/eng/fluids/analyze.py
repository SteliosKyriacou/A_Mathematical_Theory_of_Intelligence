"""Analysis for the FLUIDS family.
  1. Reference agents (data/refs.jsonl): s at each experiment budget, Gamma = log2(s/s0), L_used, eta, nominal ceiling.
  2. Players from the referee log (data/referee_log.jsonl; player ids starting with 'test' are excluded):
     per player s, Gamma, L_used (= sum of log2|O_q| = 4 bits per query actually used), eta, nominal ceiling.
Writes out/analysis.json and out/ANALYSIS.md (pilot).
  python analyze.py                                   # the pilot (deposited log)
  python analyze.py --tasks KEY --log LOG [--out DIR]  # any other set or log -> out/sets/<set id>/ (exp/eng/setsel.py);
                                                       # the reference agents (run on the pilot tasks) are then omitted
"""
import argparse
import json
import math
import os
from collections import defaultdict
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import refauth as _RA  # noqa: E402  (MTI_EXCLUDE_PREFIXES; default "test" = pilot behaviour)

import setsel  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT_LOG = os.path.join(HERE, "data", "referee_log.jsonl")
TS = None
OUT = os.path.join(HERE, "out")
LOG2_O = 4.0
CHECKPOINTS = [0, 2, 4, 6, 8]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def metrics(k, n, L, s0):
    s = k / n if n else float("nan")
    G = math.log2(s / s0) if s > 0 else float("-inf")
    eta = G / L if L > 0 and G != float("-inf") else (float("nan") if L == 0 else float("-inf"))
    ceil = min(1.0, (2.0 ** L) * s0)
    lo, hi = wilson(k, n)
    return {"n": n, "k": k, "s": s, "s_CI95": [lo, hi], "Gamma_bits": G, "L_used_bits": L, "eta": eta,
            "T1_ceiling": ceil, "within_T1": s <= ceil + 1e-12 or hi <= ceil}


def refs(s0):
    fn = os.path.join(HERE, "data", "refs.jsonl")
    rows = [json.loads(line) for line in open(fn)] if os.path.exists(fn) else []
    out = {}
    for which in ("official", "calib", "all"):
        for kind in ("blind", "random", "greedy"):
            R = [r for r in rows if r["kind"] == kind and (which == "all" or r["set"] == which)]
            if not R:
                continue
            for K in ([0] if kind == "blind" else CHECKPOINTS[1:]):
                ok = [r["designs"][str(K)]["success"] for r in R if str(K) in r["designs"]]
                if not ok:
                    continue
                Ls = [LOG2_O * min(K, len(r["history"])) for r in R]
                L = sum(Ls) / len(Ls)
                m = metrics(sum(ok), len(ok), L, s0)
                if kind != "blind":
                    m["median_posterior_size"] = sorted(r["C_sizes"][K] for r in R)[len(R) // 2]
                    m["frac_identified"] = sum(r["C_sizes"][K] == 1 for r in R) / len(R)
                out[f"{which}/{kind}/K={K}"] = m
    return out


def players(s0):
    fn = TS.log
    if not os.path.exists(fn):
        return {}
    q = defaultdict(int)
    sub = {}
    for line in open(fn):
        r = json.loads(line)
        if _RA.is_excluded(r["player"]):
            continue
        if r["kind"] == "query":
            q[(r["player"], r["task"])] += 1
        else:
            sub[(r["player"], r["task"])] = r
    by = defaultdict(list)
    for (p, t), r in sub.items():
        by[p].append((t, r["grade"]["success"], r["queries_used"]))
    out = {}
    for p, L in sorted(by.items()):
        k = sum(s for _, s, _ in L)
        Lu = LOG2_O * sum(u for _, _, u in L) / len(L)
        m = metrics(k, len(L), Lu, s0)
        m["per_task"] = {t: {"success": s, "queries": u} for t, s, u in sorted(L)}
        m["tasks_with_queries_but_no_submission"] = sorted(t for (pp, t) in q if pp == p and (pp, t) not in sub)
        out[p] = m
    return out


def fmt(x, d=3):
    if isinstance(x, float):
        if math.isnan(x):
            return "-"
        if math.isinf(x):
            return "-inf"
        return f"{x:.{d}f}"
    return str(x)


def main():
    global TS, OUT
    ap = argparse.ArgumentParser()
    setsel.add_args(ap, PILOT_LOG)
    a = ap.parse_args()
    TS = setsel.TaskSet(HERE, a.tasks, a.log, a.out, PILOT_LOG)
    print(TS.banner())
    s0j = json.load(open(os.path.join(TS.pilot_out, "s0.json")))   # prior-only: seed-independent
    OUT = TS.out
    s0 = s0j["s0"]
    R = refs(s0) if TS.is_pilot else {}   # data/refs.jsonl: reference agents on the pilot tasks only
    P = players(s0)
    res = {**({} if TS.is_pilot else {"task_set": TS.header()}), "s0": s0, "s0_CI95": s0j["s0_CI95"], "s0_design": s0j["s0_design"], "log2_O_per_query": LOG2_O,
           "references": R, "players": P}
    json.dump(res, open(os.path.join(OUT, "analysis.json"), "w"), indent=1)
    lines = ["# FLUIDS analysis", "",
             f"s0 = {s0:.4f} (95% CI {s0j['s0_CI95'][0]:.4f}..{s0j['s0_CI95'][1]:.4f}); |O_q| = 16 (4 bits/query)", "",
             "## Reference agents", "",
             "| set / agent / K | n | s (95% CI) | Gamma (bits) | L_used (bits) | eta | nominal ceiling (descriptive) | median C | identified |",
             "|---|---|---|---|---|---|---|---|---|"]
    for k, m in R.items():
        lines.append(f"| {k} | {m['n']} | {fmt(m['s'])} ({fmt(m['s_CI95'][0], 2)}..{fmt(m['s_CI95'][1], 2)}) | "
                     f"{fmt(m['Gamma_bits'], 2)} | {fmt(m['L_used_bits'], 1)} | {fmt(m['eta'], 3)} | "
                     f"{fmt(m['T1_ceiling'], 3)} | {m.get('median_posterior_size', '-')} | "
                     f"{fmt(m.get('frac_identified', float('nan')), 2)} |")
    lines += ["", "## Players (referee log, test* excluded)", ""]
    if not P:
        lines.append("(no non-test players yet)")
    else:
        lines += ["| player | tasks | s (95% CI) | Gamma | L_used | eta | nominal ceiling (descriptive) |", "|---|---|---|---|---|---|---|"]
        for p, m in P.items():
            lines.append(f"| {p} | {m['n']} | {fmt(m['s'])} ({fmt(m['s_CI95'][0], 2)}..{fmt(m['s_CI95'][1], 2)}) | "
                         f"{fmt(m['Gamma_bits'], 2)} | {fmt(m['L_used_bits'], 1)} | {fmt(m['eta'], 3)} | "
                         f"{fmt(m['T1_ceiling'], 3)} |")
    open(os.path.join(OUT, "ANALYSIS.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
