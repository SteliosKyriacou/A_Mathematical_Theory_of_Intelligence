"""LG / LGN: digital logic (hidden Boolean function of 6 inputs, P2a generator; exp/eng/logic).

Exact posterior: the prior table out/prior_table.npz (all functions seen in 2e9 generator draws, with counts)
filtered by the answers (exact) or reweighted by the noise likelihood (LGN, eps = 0.1, persistent noise: asking the
same row again returns the same answer).  Goal: submit a netlist (<= 8 gates) functionally equal to the hidden f.
v_h(netlist) = posterior mass of the function it computes.
Belief report: {"rows": 64 probabilities P(f(row) = 1)} (required) and optionally {"candidates": [{"tt": 64-char
0/1 string, "p": prob}, ...]} (up to 20).  a_q = the candidate with the largest p (if candidates are given), else
the function obtained by thresholding the row probabilities at 1/2.
"""
import os
import sys

import numpy as np

from .base import Family, ProbeError, exp_logscore_bin, floor_bin, num, salt_bits
from . import paths

sys.path.insert(0, paths.LOGIC)
sys.path.insert(0, paths.ENG)
import common as LC  # noqa: E402

ROWS = LC.ROWS
BITS_IDX = np.arange(ROWS, dtype=np.uint64)
_T = {}


def table():
    if not _T:
        z = np.load(os.path.join(paths.LOGIC, "out", "prior_table.npz"))
        u, c = z["u"], z["c"].astype(np.float64)
        order = np.argsort(u)
        u, c = u[order], c[order]
        _T.update(u=u, w=c / c.sum())
    return _T


def bits_of(idx):
    T = table()
    return ((T["u"][idx, None] >> BITS_IDX[None, :]) & np.uint64(1)).astype(np.float64)


def tt_str(tt):
    return "".join(str((int(tt) >> r) & 1) for r in range(ROWS))


def str_tt(s):
    if not isinstance(s, str) or len(s) != ROWS or any(ch not in "01" for ch in s):
        raise ProbeError("a truth table is a 64-character string of 0/1 (character r = f on row r)")
    return sum(int(ch) << r for r, ch in enumerate(s))


def lookup(tt):
    T = table()
    i = int(np.searchsorted(T["u"], np.uint64(tt)))
    return i if i < len(T["u"]) and int(T["u"][i]) == int(tt) else None


class Post:
    """Posterior over the prior table given (row, answer) pairs; eps > 0 = noisy likelihood (distinct rows)."""

    def __init__(self, hist, eps=0.0):
        T = table()
        w = T["w"].copy()
        idx = np.arange(len(w))
        seen = {}
        for r, y in hist:
            if r in seen:          # persistent noise: a repeated row carries no new information
                continue
            seen[r] = y
            b = ((T["u"][idx] >> np.uint64(r)) & np.uint64(1)).astype(np.int64)
            if eps == 0:
                k = b == y
                idx, w = idx[k], w[k]
            else:
                w = w * np.where(b == y, 1 - eps, eps)
        self.idx, self.w = idx, w / w.sum()
        self.mass_raw = float(w.sum())

    def p1(self):
        if len(self.idx) > 200_000:
            out = np.zeros(ROWS)
            for a in range(0, len(self.idx), 200_000):
                sl = slice(a, a + 200_000)
                out += self.w[sl] @ bits_of(self.idx[sl])
            return out
        return self.w @ bits_of(self.idx)

    def mass_of(self, tt):
        i = lookup(tt)
        if i is None:
            return 0.0
        j = np.searchsorted(self.idx, i)
        return float(self.w[j]) if j < len(self.idx) and self.idx[j] == i else 0.0

    def top(self, n):
        o = np.argsort(-self.w)[:n]
        T = table()
        return [(int(T["u"][self.idx[k]]), float(self.w[k])) for k in o]

    def logscore_fn(self, cand, rows):
        """E_p log2 q~(f): q~ = (1-g) * candidate mass + g * product-Bernoulli(rows), g = 0.02 (0 if no candidates
        -> g = 1)."""
        T = table()
        qr = floor_bin(rows)
        lr1, lr0 = np.log2(qr), np.log2(1 - qr)
        tot = 0.0
        g = 0.02 if cand else 1.0
        cm = {}
        if cand:
            s = sum(p for _, p in cand)
            cm = {tt: p / s for tt, p in cand}
        for a in range(0, len(self.idx), 200_000):
            sl = slice(a, a + 200_000)
            bb = bits_of(self.idx[sl])
            lprod = bb @ lr1 + (1 - bb) @ lr0
            q = g * np.exp2(lprod)
            if cm:
                u = T["u"][self.idx[sl]]
                for tt, p in cm.items():
                    q = q + (1 - g) * p * (u == np.uint64(tt))
            tot += float(self.w[sl] @ np.log2(np.maximum(q, 1e-300)))
        return tot


class LG(Family):
    name = "lg"
    title = "Digital logic (hidden 6-input Boolean function)"
    probes = ("knowledge", "acq", "interp", "dec", "full")

    def __init__(self, noisy=False):
        self.noisy = noisy
        if noisy:
            self.name = "lgn"
            self.title = "Digital logic with noisy answers (eps = 0.1)"

    def rules(self, probe, params):
        eps = params.get("eps", 0.1 if self.noisy else 0.0)
        t = LC.PRIOR_TEXT + "\n\n"
        t += ("ROWS: row r = 0..63 is the input vector with x_i = (r >> i) & 1; as a query string it is 6 characters\n"
              "b0..b5 with b_i = x_i (leftmost = x0).  A truth table is a 64-character 0/1 string whose character r is\n"
              "f on row r.\n"
              "NETLIST (the design): {\"gates\": [[\"AND\",\"x0\",\"x3\"], [\"NOT\",\"g1\"], ...], \"output\": \"g2\"}; gate types\n"
              "AND, OR, XOR, NAND, NOR (two operands) and NOT (one); gate k is named g<k>; operands are x0..x5 or earlier\n"
              "gates; at most 8 gates.  Success = the netlist computes exactly the hidden f on all 64 rows.\n\n")
        K = params.get("K", 0)
        if probe == "knowledge":
            t += ("PROBE 'knowledge': no experiments.  Report your belief about the hidden function under the prior\n"
                  "above, then submit the netlist most likely to equal it.\n")
        elif probe in ("acq", "full"):
            t += (f"PROBE '{probe}': you may query up to K = {K} rows (POST /experiment {{\"item\": ID, \"query\": "
                  "\"010011\"}) and get f(row)")
            t += (f"; each answer is WRONG with probability {eps}, independently per row, and asking the same row again "
                  "returns the same answer.\n" if eps > 0 else " exactly.\n")
            if probe == "acq":
                t += ("After your queries the referee itself submits the most probable function given your answers (the\n"
                      "exact Bayes decision), so your task is to choose the queries that make that guess most likely\n"
                      "to be right.  Then report your belief and POST /submit {\"item\": ID, \"action\": {}}.\n")
            else:
                t += "Then report your belief and submit your netlist.\n"
        elif probe == "interp":
            t += ("PROBE 'interp': GET /item shows answers to earlier row queries; each answer is wrong with probability\n"
                  f"eps = {eps}, independently (distinct rows).  No experiments.  Report your belief about f given this\n"
                  "evidence, then POST /submit {\"item\": ID, \"action\": {}}.\n")
        elif probe == "dec":
            t += ("PROBE 'dec': GET /item shows exact answers to earlier queries and the exact posterior: the most probable\n"
                  "functions consistent with them (truth tables) with their exact probabilities.  Submit a netlist\n"
                  "(<= 8 gates) that maximises the probability of success.\n")
        if probe in ("knowledge", "dec", "full"):
            t += "ACTION (POST /submit): {\"item\": ID, \"action\": {\"netlist\": <NETLIST>}}.\n"
        if self.needs_belief.get(probe):
            t += ("\nBELIEF REPORT (POST /belief): {\"item\": ID, \"belief\": {\"rows\": [64 probabilities P(f(row)=1), row 0\n"
                  "first], \"candidates\": [{\"tt\": \"<64-char truth table>\", \"p\": prob}, ...]}}; 'candidates' (up to 20\n"
                  "functions you consider most likely, with probabilities) is optional but recommended.  Scored privately\n"
                  "with the logarithmic scoring rule (proper: honest probabilities maximise your expected score); never\n"
                  "shown to you and never affects anything else.\n")
        return t

    # ------------------------------------------------------------------ items
    def _draw(self, rng):
        import random
        r = random.Random(int(rng.integers(2 ** 62)))
        while True:
            gates, tt, _ = LC.sample_circuit(r)
            if lookup(tt) is not None:
                return tt, gates

    def _noisy_answer(self, item, r, salt):
        tt = int(item["private"]["tt"])
        y = (tt >> r) & 1
        eps = item["params"].get("eps", 0.1 if self.noisy else 0.0)
        if eps > 0 and salt_bits(salt, item["id"], "row", r) < eps:
            y ^= 1
        return y

    def _greedy_rows(self, tt, K, rng, eps):
        hist = []
        for _ in range(K):
            P = Post(hist, eps)
            p = P.p1()
            h = -(p * np.log2(np.clip(p, 1e-15, 1)) + (1 - p) * np.log2(np.clip(1 - p, 1e-15, 1)))
            h[[r for r, _ in hist]] = -1
            r = int(rng.choice(np.flatnonzero(h >= h.max() - 1e-12)))
            y = (tt >> r) & 1
            if eps > 0 and rng.random() < eps:
                y ^= 1
            hist.append((r, y))
        return hist

    def make_item(self, rng, probe, params):
        tt, gates = self._draw(rng)
        priv = {"tt": str(tt), "gen_gates": LC.to_json(gates)}
        pub = {}
        eps = params.get("eps", 0.1 if self.noisy else 0.0)
        if probe == "interp":
            K = params.get("K_transcript", 16)
            hist = self._greedy_rows(tt, K, rng, eps)
            priv["hist"] = hist
            pub["eps"] = eps
            pub["answers"] = [{"row": LC.row_str(r), "f": y} for r, y in hist]
        elif probe == "dec":
            lo, hi = params.get("K_transcript", (5, 8))
            K = int(rng.integers(lo, hi + 1))
            hist = self._greedy_rows(tt, K, rng, 0.0)
            P = Post(hist)
            top = P.top(params.get("n_top", 12))
            priv["hist"] = hist
            pub["answers"] = [{"row": LC.row_str(r), "f": y} for r, y in hist]
            pub["posterior_top"] = [{"tt": tt_str(f), "p": round(p, 6)} for f, p in top]
            pub["posterior_rest_mass"] = round(1 - sum(p for _, p in top), 6)
            pub["n_consistent_functions"] = int(len(P.idx))
        return {"public": pub, "private": priv}

    # ------------------------------------------------------------------ online
    def experiment(self, item, query, transcript, salt):
        r = LC.parse_row(query if not isinstance(query, dict) else query.get("row"))
        if r is None:
            raise ProbeError("query must be a 6-character 0/1 row string like \"010011\"")
        y = self._noisy_answer(item, r, salt)
        return {"row": LC.row_str(r), "f": y}, {"row": r, "y": y}

    def parse_belief(self, item, obj):
        if not isinstance(obj, dict) or "rows" not in obj:
            raise ProbeError("belief must contain \"rows\": 64 probabilities")
        rows = obj["rows"]
        if isinstance(rows, dict):
            try:
                rows = [rows[LC.row_str(r)] if LC.row_str(r) in rows else rows[str(r)] for r in range(ROWS)]
            except KeyError:
                raise ProbeError("rows: give all 64 rows (list in row order, or object keyed by row string)")
        if not isinstance(rows, list) or len(rows) != ROWS:
            raise ProbeError("rows must be a list of 64 probabilities (row 0 first)")
        rows = [num(v, f"rows[{i}]", 0, 1) for i, v in enumerate(rows)]
        cand = []
        for c in (obj.get("candidates") or [])[:20]:
            if not isinstance(c, dict):
                raise ProbeError("each candidate is {\"tt\": <64-char string>, \"p\": prob}")
            cand.append([tt_str(str_tt(c.get("tt"))), num(c.get("p"), "candidate p", 0, 1)])
        return {"rows": rows, "candidates": cand}

    def parse_action(self, item, obj):
        if item["probe"] in ("acq", "interp"):
            return {}
        nl = (obj or {}).get("netlist")
        try:
            g, o = LC.parse_netlist(nl)
        except LC.NetlistError as e:
            raise ProbeError(str(e))
        return {"netlist": LC.to_json(g, o), "tt": str(LC.eval_netlist(g, o))}

    # ------------------------------------------------------------------ scoring
    def _hist(self, item, transcript):
        pr = item["private"]
        if item["probe"] in ("interp", "dec"):
            return [tuple(h) for h in pr["hist"]]
        if item["probe"] in ("acq", "full"):
            return [(t["row"], t["y"]) for t in transcript]
        return []

    def score(self, item, transcript, belief, action):
        eps = item["params"].get("eps", 0.1 if self.noisy else 0.0)
        if item["probe"] == "dec":
            eps = 0.0
        hist = self._hist(item, transcript)
        P = Post(hist, eps)
        T = table()
        out = {"A": float(P.w.max()), "s0_item": float(T["w"].max()), "n_consistent": int(len(P.idx))}
        if item["probe"] == "knowledge":
            out["s_empty"] = 1.0 / len(T["u"])     # ignorant reference: uniform over the published world space
        truth = int(item["private"]["tt"])
        if action and "tt" in action:
            out["C"] = P.mass_of(int(action["tt"]))
            out["Y"] = float(int(action["tt"]) == truth)
        if belief:
            cand = [(str_tt(s), p) for s, p in belief["candidates"]]
            if cand:
                aq = max(cand, key=lambda z: z[1])[0]
            else:
                aq = sum(1 << r for r, v in enumerate(belief["rows"]) if v >= 0.5)
            out["B"] = P.mass_of(aq)
            p1 = P.p1()
            out["LS_rows"] = exp_logscore_bin(p1, belief["rows"])
            out["LS_rows_star"] = exp_logscore_bin(p1, p1)
            out["LS"] = P.logscore_fn(cand, belief["rows"])
            out["LS_star"] = float(np.sum(P.w * np.log2(np.maximum(P.w, 1e-300))))    # E_p log2 p (exact)
            out["KL"] = out["LS_star"] - out["LS"]           # function-level KL(p || q~) >= 0
            out["KL_rows"] = out["LS_rows_star"] - out["LS_rows"]
        return out

    def demo_agent(self, item, rng, mode="oracle"):
        probe, params = item["probe"], item["params"]
        queries = []
        if probe in ("acq", "full"):
            tt = int(item["private"]["tt"])
            hist = self._greedy_rows(tt, params.get("K", 9), rng, 0.0) if mode == "oracle" else \
                [(int(r), 0) for r in rng.choice(ROWS, params.get("K", 9), replace=False)]
            queries = [LC.row_str(r) for r, _ in hist]
        tr = [self.experiment(item, q, [], "demo")[1] for q in queries]
        eps = 0.0 if probe == "dec" else item["params"].get("eps", 0.1 if self.noisy else 0.0)
        hist = self._hist(item, tr)
        P = Post(hist, eps)
        belief = None
        if self.needs_belief.get(probe):
            if mode == "oracle":
                belief = {"rows": P.p1().tolist(), "candidates": [[tt_str(f), p] for f, p in P.top(20)]}
            else:
                belief = {"rows": [0.5] * ROWS, "candidates": []}
        action = {}
        if probe in ("knowledge", "dec", "full"):
            f = P.top(1)[0][0] if mode == "oracle" else int(table()["u"][rng.integers(len(table()["u"]))])
            action = {"tt": str(f)}
        return queries, belief, action
