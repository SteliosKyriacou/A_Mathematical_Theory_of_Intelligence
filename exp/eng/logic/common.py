"""Shared definitions for the DIGITAL LOGIC hidden-world task family.

Conventions
-----------
n = 6 inputs x0..x5.  Row index r in 0..63 encodes the input vector by x_i = (r >> i) & 1.
A Boolean function f is stored as a 64-bit truth table T (python int / numpy uint64): bit r of T = f(row r).
Query strings are 6 characters "b0b1b2b3b4b5" with b_i = value of x_i (leftmost char = x0).

Gate library (2-input gates take two operand signals, NOT takes one):
  AND, OR, XOR, NAND, NOR (2-input), NOT (1-input).

Netlist (JSON):  {"gates": [["AND","x0","x3"], ["NOT","g1"], ...], "output": "g2"}
  gate k (1-based) is named "g<k>"; its operands must be inputs x0..x5 or earlier gates g1..g<k-1>.
  "output" is optional (default = last gate); it may name any signal.

Prior (generator) — see PRIOR_TEXT.
"""
import json
import random

import numpy as np

N_IN = 6
ROWS = 1 << N_IN
FULL = (1 << ROWS) - 1
GATES = ("AND", "OR", "XOR", "NAND", "NOR", "NOT")
ARITY = {"AND": 2, "OR": 2, "XOR": 2, "NAND": 2, "NOR": 2, "NOT": 1}
G_GEN = (5, 6, 7)          # generating circuit size, uniform
G_MAX = 8                  # submission gate budget
MIN_DEPS = 3
K_QUERIES = 16             # query budget per task (calibrated, see README)
SEED_BASE = 2027
FAMILY_OFFSET = 600        # logic family offset -> task seed = 2027 + 600 + task_number
N_TASKS = 20
PREFIX = "lg"

# input truth tables
XTT = [sum(1 << r for r in range(ROWS) if (r >> i) & 1) for i in range(N_IN)]

PRIOR_TEXT = f"""PRIOR (how the hidden function is generated; this is exact):
  1. Draw the circuit size g uniformly from {{5, 6, 7}}.
  2. For k = 1..g build gate g<k>: let the available signals be x0..x5 and g1..g<k-1> (m = 5 + k signals).
     Draw the gate type uniformly from the 6 types AND, OR, XOR, NAND, NOR, NOT.
     If NOT: its operand is drawn uniformly from the m available signals.
     Otherwise: an ordered pair of DISTINCT operands is drawn uniformly from the m*(m-1) ordered pairs.
     (Gates need not be used later: some gates can be dead, so the effective circuit may be smaller.)
  3. The hidden function is f = the output of the LAST gate g<g>.
  4. Rejection: if f is constant, or f depends on fewer than 3 of the 6 inputs
     (input x_i is a dependency iff flipping x_i changes f on at least one row), the whole circuit is
     discarded and the process restarts from step 1.  The prior over functions is the resulting
     distribution of f (each task's f is an independent draw)."""


def eval_gate(t, a, b=0):
    if t == "AND":
        return a & b
    if t == "OR":
        return a | b
    if t == "XOR":
        return a ^ b
    if t == "NAND":
        return FULL ^ (a & b)
    if t == "NOR":
        return FULL ^ (a | b)
    if t == "NOT":
        return FULL ^ a
    raise ValueError(t)


class NetlistError(ValueError):
    pass


def parse_netlist(obj, max_gates=G_MAX):
    """Validate a netlist (dict or JSON string). Returns (gates, output) with gates = [(type, [operand idx])],
    signal index: 0..5 = x0..x5, 6+k-1 = g<k>. Raises NetlistError with a message."""
    if isinstance(obj, str):
        try:
            obj = json.loads(obj)
        except Exception as e:  # noqa: BLE001
            raise NetlistError(f"netlist is not valid JSON: {e}")
    if not isinstance(obj, dict) or "gates" not in obj:
        raise NetlistError('netlist must be an object {"gates": [...], "output": "<signal>"}')
    gl = obj["gates"]
    if not isinstance(gl, list) or len(gl) == 0:
        raise NetlistError("gates must be a non-empty list")
    if len(gl) > max_gates:
        raise NetlistError(f"too many gates: {len(gl)} > budget {max_gates}")

    def sig(name, k):
        if not isinstance(name, str):
            raise NetlistError(f"gate g{k}: operand {name!r} is not a string")
        s = name.strip().lower()
        if len(s) >= 2 and s[0] == "x" and s[1:].isdigit():
            i = int(s[1:])
            if 0 <= i < N_IN and s[1:] == str(i):
                return i
        if len(s) >= 2 and s[0] == "g" and s[1:].isdigit():
            j = int(s[1:])
            if s[1:] == str(j) and 1 <= j < k:
                return N_IN + j - 1
        allowed = "x0..x5" + (f", g1..g{k - 1}" if k > 1 else "")
        raise NetlistError(f"gate g{k}: invalid operand {name!r} (allowed: {allowed})")

    gates = []
    for k, g in enumerate(gl, start=1):
        if not isinstance(g, list) or len(g) == 0 or not isinstance(g[0], str):
            raise NetlistError(f"gate g{k}: must be a list [TYPE, operand, ...]")
        t = g[0].strip().upper()
        if t not in ARITY:
            raise NetlistError(f"gate g{k}: unknown type {g[0]!r} (allowed: {', '.join(GATES)})")
        if len(g) != 1 + ARITY[t]:
            raise NetlistError(f"gate g{k}: {t} takes exactly {ARITY[t]} operand(s)")
        gates.append((t, [sig(o, k) for o in g[1:]]))
    out = obj.get("output", f"g{len(gates)}")
    out_idx = sig(out, len(gates) + 1) if isinstance(out, str) else None
    if out_idx is None:
        raise NetlistError("output must be a signal name")
    return gates, out_idx


def eval_netlist(gates, out_idx):
    """Truth table (int, 64 bits) of a parsed netlist."""
    vals = list(XTT)
    for t, ops in gates:
        vals.append(eval_gate(t, *[vals[o] for o in ops]))
    return vals[out_idx]


def to_json(gates, out_idx=None):
    def nm(i):
        return f"x{i}" if i < N_IN else f"g{i - N_IN + 1}"
    d = {"gates": [[t] + [nm(o) for o in ops] for t, ops in gates]}
    d["output"] = nm(out_idx if out_idx is not None else N_IN + len(gates) - 1)
    return d


def deps(tt):
    return [i for i in range(N_IN) if ((tt & ~XTT[i] & FULL) << (1 << i)) != (tt & XTT[i])]


def accepted(tt):
    return tt != 0 and tt != FULL and len(deps(tt)) >= MIN_DEPS


def sample_circuit(rng: random.Random):
    """One prior draw (scalar). Returns (gates, truth_table, tries)."""
    tries = 0
    while True:
        tries += 1
        g = rng.choice(G_GEN)
        gates = []
        vals = list(XTT)
        for k in range(1, g + 1):
            m = N_IN + k - 1
            t = rng.choice(GATES)
            if t == "NOT":
                ops = [rng.randrange(m)]
            else:
                a = rng.randrange(m)
                b = rng.randrange(m - 1)
                b += b >= a
                ops = [a, b]
            gates.append((t, ops))
            vals.append(eval_gate(t, *[vals[o] for o in ops]))
        tt = vals[-1]
        if accepted(tt):
            return gates, tt, tries


def row_str(r):
    return "".join(str((r >> i) & 1) for i in range(N_IN))


def parse_row(s):
    if isinstance(s, int) and not isinstance(s, bool):
        if 0 <= s < ROWS:
            return s
        return None
    if not isinstance(s, str):
        return None
    s = s.strip()
    if len(s) != N_IN or any(c not in "01" for c in s):
        return None
    return sum(int(c) << i for i, c in enumerate(s))


# ---------------------------------------------------------------- vectorised prior sampler (numpy)
NP_FULL = np.uint64(FULL)
NP_X = np.array(XTT, dtype=np.uint64)


def np_sample(rng: np.random.Generator, n):
    """n raw (pre-rejection) prior draws -> uint64 truth tables (rejection NOT applied)."""
    gmax = max(G_GEN)
    S = np.empty((n, N_IN + gmax), dtype=np.uint64)
    S[:, :N_IN] = NP_X
    g = rng.choice(np.array(G_GEN), size=n)
    idx = np.arange(n)
    for k in range(1, gmax + 1):
        m = N_IN + k - 1
        t = rng.integers(0, 6, size=n)
        a = rng.integers(0, m, size=n)
        b = rng.integers(0, m - 1, size=n)
        b = b + (b >= a)
        va = S[idx, a]
        vb = S[idx, b]
        out = np.where(t == 0, va & vb,
              np.where(t == 1, va | vb,
              np.where(t == 2, va ^ vb,
              np.where(t == 3, ~(va & vb),
              np.where(t == 4, ~(va | vb), ~va)))))
        S[:, N_IN + k - 1] = out
    return S[idx, N_IN + g - 1]


def np_accept(tt):
    ok = (tt != 0) & (tt != NP_FULL)
    nd = np.zeros(tt.shape, dtype=np.int64)
    for i in range(N_IN):
        x = NP_X[i]
        c0 = (tt & ~x) << np.uint64(1 << i)
        c1 = tt & x
        nd += (c0 != c1)
    return ok & (nd >= MIN_DEPS)


def popcount64(a):
    a = a.astype(np.uint64)
    return np.bitwise_count(a) if hasattr(np, "bitwise_count") else np.array([bin(int(v)).count("1") for v in a])
