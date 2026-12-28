"""Differential test: Python grader (common.parse_netlist + eval_netlist, the exact referee code path) vs the
Lean-verified evaluator/equivalence checker (lean/MTI .lake/build/bin/circuit_eval).

  python difftest.py [--n 100000]  -> out/difftest.json

TT test: N random circuits (1..8 gates, random types incl. NOT, operands uniform over earlier signals, output any
signal) — the 64-row truth table from the referee path must equal Lean's `truthTable`.
EQ test: N pairs (c1, c2): 1/3 equivalence-preserving rewrites of c1 (operand swap, De Morgan, double NOT,
appended dead gate), 1/3 single-gate mutations, 1/3 independent random — referee success criterion
(mismatching_rows == 0) must equal Lean's `equiv 6 c1 c2`.
"""
import argparse
import json
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import GATES, N_IN, eval_netlist, parse_netlist, to_json  # noqa: E402

EXE = os.path.join(HERE, "..", "..", "..", "lean", "MTI", ".lake", "build", "bin", "circuit_eval")


def rand_circ(rng, gmax=8):
    g = rng.randint(1, gmax)
    gates = []
    for k in range(g):
        m = N_IN + k
        t = rng.choice(GATES)
        gates.append((t, [rng.randrange(m)] if t == "NOT" else [rng.randrange(m), rng.randrange(m)]))
    out = N_IN + g - 1 if rng.random() < 0.8 else rng.randrange(N_IN + g)
    return gates, out


def lean_line(gates, out):
    toks = [str(out)]
    for t, ops in gates:
        a = ops[0]
        b = ops[1] if len(ops) > 1 else 0
        toks.append(f"{t}:{a}:{b}")
    return " ".join(toks)


def py_tt(gates, out):
    g, o = parse_netlist(json.dumps(to_json(gates, out)), max_gates=10 ** 6)
    return eval_netlist(g, o)


def rewrite(rng, gates, out):
    """equivalence-preserving rewrite of one gate (returns new gates, out)."""
    k = rng.randrange(len(gates))
    t, ops = gates[k]
    kind = rng.choice(["swap", "demorgan", "dneg", "dead"])
    if kind == "swap" and len(ops) == 2:
        new = gates[:k] + [(t, [ops[1], ops[0]])] + gates[k + 1:]
        return new, out
    if kind == "dead" or len(gates) >= 8:
        m = N_IN + len(gates)
        return gates + [("XOR", [rng.randrange(m), rng.randrange(m)])], out
    # insert gates before k and replace gate k by an equivalent sub-circuit; indices shift
    def shift(i, d):
        return i if i < N_IN + k else i + d
    if kind == "dneg":
        # g_k := NOT(NOT(g_k'))  where g_k' is the original gate
        base = N_IN + k
        sub = [(t, ops), ("NOT", [base]), ("NOT", [base + 1])]
    elif t in ("AND", "OR", "NAND", "NOR") and len(ops) == 2:
        a, b = ops
        base = N_IN + k
        # De Morgan: AND(a,b)=NOR(NOT a,NOT b); OR=NAND(NOT a, NOT b); NAND=OR(NOT a,NOT b); NOR=AND(NOT a,NOT b)
        dual = {"AND": "NOR", "OR": "NAND", "NAND": "OR", "NOR": "AND"}[t]
        sub = [("NOT", [a]), ("NOT", [b]), (dual, [base, base + 1])]
    else:
        base = N_IN + k
        sub = [(t, ops), ("NOT", [base]), ("NOT", [base + 1])]
    d = len(sub) - 1
    rest = [(tt, [shift(o, d) for o in oo]) for tt, oo in gates[k + 1:]]
    return gates[:k] + sub + rest, shift(out, d) if out != N_IN + k else N_IN + k + d


def mutate(rng, gates, out):
    k = rng.randrange(len(gates))
    t, ops = gates[k]
    t2 = rng.choice([x for x in GATES if x != t])
    ops2 = [ops[0]] if t2 == "NOT" else [ops[0], ops[1] if len(ops) > 1 else rng.randrange(N_IN + k)]
    return gates[:k] + [(t2, ops2)] + gates[k + 1:], out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100_000)
    a = ap.parse_args()
    rng = random.Random(2027_0606)
    t0 = time.time()
    lines, expect, kinds = [], [], []
    for _ in range(a.n):
        g, o = rand_circ(rng)
        lines.append(f"TT 6 {lean_line(g, o)}")
        tt = py_tt(g, o)
        expect.append("".join(str((tt >> r) & 1) for r in range(64)))
        kinds.append("TT")
    for i in range(a.n):
        g1, o1 = rand_circ(rng)
        j = i % 3
        if j == 0:
            g2, o2 = g1, o1
            for _ in range(rng.randint(1, 3)):
                g2, o2 = rewrite(rng, g2, o2)
            kinds.append("EQ-rewrite")
        elif j == 1:
            g2, o2 = mutate(rng, g1, o1)
            kinds.append("EQ-mutate")
        else:
            g2, o2 = rand_circ(rng)
            kinds.append("EQ-random")
        lines.append(f"EQ 6 {lean_line(g1, o1)} | {lean_line(g2, o2)}")
        expect.append("1" if py_tt(g1, o1) == py_tt(g2, o2) else "0")
    p = subprocess.run([EXE], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
    got = p.stdout.split("\n")[:len(lines)]
    mism = [(lines[i], expect[i], got[i]) for i in range(len(lines)) if got[i] != expect[i]]
    stats = {}
    for k, e, g in zip(kinds, expect, got):
        s = stats.setdefault(k, {"n": 0, "agree": 0, "equal_pairs": 0})
        s["n"] += 1
        s["agree"] += e == g
        s["equal_pairs"] += (e == "1")
    res = dict(n_tt=a.n, n_eq=a.n, mismatches=len(mism), first_mismatches=mism[:5], by_kind=stats,
               exe=os.path.normpath(EXE), seconds=time.time() - t0)
    json.dump(res, open(os.path.join(HERE, "out", "difftest.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))
    sys.exit(1 if mism else 0)
