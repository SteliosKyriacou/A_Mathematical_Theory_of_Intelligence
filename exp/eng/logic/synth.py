"""Exact circuit synthesis over the task gate library via SAT (pysat / CaDiCaL).

synthesize(spec, max_gates) -> minimal-size netlist (list of (type, ops)) whose output (= last gate) matches
spec on every specified row; spec = dict row -> bit (a full truth table = all 64 rows).
Encoding (Knuth TAOCP 7.1.2 / Kojevnikov-Kulikov style): per gate one selection literal among
{unordered operand pair (j<k)} U {single operand j for NOT}; 2-input gates carry 4 function bits
c[ab] restricted to the 5 library tables by one-hot type literals; simulation variables per (gate,row).
"""
import itertools
import sys
import os

from pysat.card import CardEnc, EncType
from pysat.formula import IDPool
from pysat.solvers import Solver

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import N_IN, eval_netlist  # noqa: E402

# truth tables over (a,b) in order 00,01,10,11
TYPES2 = {"AND": (0, 0, 0, 1), "OR": (0, 1, 1, 1), "XOR": (0, 1, 1, 0), "NAND": (1, 1, 1, 0), "NOR": (1, 0, 0, 0)}


def _solve_r(spec, r, solver_name="cadical153", time_budget=None):
    pool = IDPool()
    V = lambda *k: pool.id(k)  # noqa: E731
    cl = []
    rows = sorted(spec)

    def val(sig, t):
        """returns (const, None) for inputs, (None, var) for gates"""
        if sig < N_IN:
            return (t >> sig) & 1, None
        return None, V("x", sig - N_IN, t)

    for i in range(r):
        m = N_IN + i
        sels = []
        for j, k in itertools.combinations(range(m), 2):
            s = V("s2", i, j, k)
            sels.append(s)
            for t in rows:
                for a, b in itertools.product((0, 1), repeat=2):
                    pre = [-s]
                    cj, vj = val(j, t)
                    ck, vk = val(k, t)
                    if vj is None:
                        if cj != a:
                            continue
                    else:
                        pre.append(-vj if a else vj)
                    if vk is None:
                        if ck != b:
                            continue
                    else:
                        pre.append(-vk if b else vk)
                    c = V("c", i, 2 * a + b)
                    x = V("x", i, t)
                    cl.append(pre + [-c, x])
                    cl.append(pre + [c, -x])
        for j in range(m):
            s = V("s1", i, j)
            sels.append(s)
            for t in rows:
                cj, vj = val(j, t)
                x = V("x", i, t)
                if vj is None:
                    cl.append([-s, x] if cj == 0 else [-s, -x])
                else:
                    cl.append([-s, vj, x])
                    cl.append([-s, -vj, -x])
        cl.extend(CardEnc.equals(lits=sels, bound=1, vpool=pool, encoding=EncType.seqcounter).clauses)
        # type one-hot for 2-input gates
        tl = [V("ty", i, n) for n in TYPES2]
        is2 = [V("s2", i, j, k) for j, k in itertools.combinations(range(m), 2)]
        # if a 2-input selection is active, exactly one type
        for s in is2:
            cl.append([-s] + tl)
        cl.extend(CardEnc.atmost(lits=tl, bound=1, vpool=pool, encoding=EncType.pairwise).clauses)
        for n, tab in TYPES2.items():
            ty = V("ty", i, n)
            for ab in range(4):
                c = V("c", i, ab)
                cl.append([-ty, c] if tab[ab] else [-ty, -c])
        # every gate except the last must be used (minimality => harmless, prunes search)
    for i in range(r - 1):
        users = []
        for i2 in range(i + 1, r):
            m2 = N_IN + i2
            g = N_IN + i
            users += [V("s2", i2, j, k) for j, k in itertools.combinations(range(m2), 2) if g in (j, k)]
            users.append(V("s1", i2, g))
        cl.append(users)
    # output = last gate
    for t in rows:
        x = V("x", r - 1, t)
        cl.append([x] if spec[t] else [-x])
    with Solver(name=solver_name, bootstrap_with=cl) as S:
        if not S.solve():
            return None
        model = set(l for l in S.get_model() if l > 0)
    gates = []
    for i in range(r):
        m = N_IN + i
        done = False
        for j, k in itertools.combinations(range(m), 2):
            if V("s2", i, j, k) in model:
                ty = [n for n in TYPES2 if V("ty", i, n) in model][0]
                gates.append((ty, [j, k]))
                done = True
                break
        if not done:
            for j in range(m):
                if V("s1", i, j) in model:
                    gates.append(("NOT", [j]))
                    break
    return gates


def synthesize(spec, max_gates=8, min_gates=1):
    """Minimal-gate circuit (output = last gate) consistent with spec (row->bit). None if none <= max_gates."""
    for r in range(min_gates, max_gates + 1):
        g = _solve_r(spec, r)
        if g is not None:
            tt = eval_netlist(g, N_IN + r - 1)
            assert all(((tt >> t) & 1) == v for t, v in spec.items()), "synthesis bug"
            return g
    return None


def synth_tt(tt, max_gates=8):
    return synthesize({t: (tt >> t) & 1 for t in range(64)}, max_gates)


if __name__ == "__main__":
    import random
    import time
    from common import sample_circuit
    rng = random.Random(1)
    for _ in range(10):
        gates, tt, _ = sample_circuit(rng)
        t0 = time.time()
        g = synth_tt(tt)
        print(len(gates), "->", len(g), f"{time.time() - t0:.2f}s", hex(tt))
