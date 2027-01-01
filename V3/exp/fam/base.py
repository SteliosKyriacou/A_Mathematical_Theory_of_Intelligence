"""Shared definitions for the V3 component probes (Paper A).

Every family module exposes a `Family` subclass with the interface below.  The referee (V3/exp/referee/server.py)
only validates and logs; all scores are computed offline by `score()` from the logged transcript, the private item
key and the family's exact (or stated-error) posterior engine, following V3/theory/THEOREMS.md §12:

  per item i (h_i = the history the decision is taken from):
    A_i = max_a v_{h_i}(a)          Bayes value of the history   (estimates s*(P_tau); knowledge: s0)
    B_i = v_{h_i}(a_q)              posterior value of the action optimal under the REPORTED belief q  (s_q)
    C_i = v_{h_i}(a_i)              posterior value of the agent's own action                          (s)
    Y_i = S(theta_i, a_i)           realised success (kept for the fixed-set / luck analyses)
    LS_i = E_{p_h} log2 q~          posterior-expected log score of the report on the published discretisation
    LS*_i = E_{p_h} log2 p~         same for the exact posterior (so KL_i = LS*_i - LS_i >= 0)
  v_h(a) = E[S(theta, a) | h] under the generator prior (exact posterior).

Probe modes (PLAN.md §2.6):
  knowledge  K = 0: blind action + prior belief report            -> C = s_rho item score, B, LS vs the prior
  acq        agent chooses experiments (exact answers); the referee applies the Bayes decision -> A = s*(P_tau)
  interp     transcript handed over, belief required, no experiments -> A, B, LS (L_int = log sum A / sum B)
  dec        exact posterior (or world) handed over, action required -> A, C (L_dec = log sum A / sum C)
  full       experiments + action + belief (whole loop)
"""
import hashlib
import hmac
import json
import math

import numpy as np

PROBES = ("knowledge", "acq", "interp", "dec", "full")
FLOOR = 1e-3        # belief floor: q~ = (1 - FLOOR*m) q + FLOOR  (m = number of categories); proper, bounded


class ProbeError(ValueError):
    """Invalid request (message is returned to the agent)."""


def salt_bits(salt: str, *parts) -> float:
    """Deterministic U(0,1) from a per-session salt and a label (persistent noise: same label -> same value)."""
    msg = "|".join(str(p) for p in parts).encode()
    h = hmac.new(salt.encode(), msg, hashlib.sha256).digest()
    return int.from_bytes(h[:8], "big") / 2.0 ** 64


def floor_cat(q):
    q = np.asarray(q, float)
    q = np.clip(q, 0, None)
    s = q.sum()
    q = q / s if s > 0 else np.full(len(q), 1.0 / len(q))
    return (1 - FLOOR * len(q)) * q + FLOOR


def floor_bin(q):
    q = np.clip(np.asarray(q, float), 0, 1)
    return (1 - 2 * FLOOR) * q + FLOOR


def exp_logscore_cat(p, q):
    """E_p log2 q~ for categorical p (exact) and report q."""
    p = np.asarray(p, float)
    return float(np.sum(p * np.log2(floor_cat(q))))


def exp_logscore_bin(p, q):
    """sum_x E log2 q~(Y_x) for independent-report binary events with exact marginals p_x."""
    p = np.asarray(p, float)
    qt = floor_bin(q)
    return float(np.sum(p * np.log2(qt) + (1 - p) * np.log2(1 - qt)))


def prob_vector(obj, labels, what):
    """Parse a categorical report given as a list (in the published order) or a dict label -> prob."""
    if isinstance(obj, dict):
        bad = [k for k in obj if str(k) not in labels]
        if bad:
            raise ProbeError(f"{what}: unknown labels {bad[:5]} (allowed: {labels})")
        v = [obj.get(l, obj.get(_num_or(l), 0.0)) for l in labels]
    elif isinstance(obj, list):
        if len(obj) != len(labels):
            raise ProbeError(f"{what}: need {len(labels)} probabilities in the order {labels}")
        v = obj
    else:
        raise ProbeError(f"{what}: must be a list or an object label -> probability")
    try:
        v = np.array([float(x) for x in v])
    except (TypeError, ValueError):
        raise ProbeError(f"{what}: probabilities must be numbers")
    if not np.all(np.isfinite(v)) or np.any(v < 0):
        raise ProbeError(f"{what}: probabilities must be finite and >= 0")
    if v.sum() <= 0:
        raise ProbeError(f"{what}: probabilities sum to 0")
    return v / v.sum()


def _num_or(s):
    try:
        return float(s)
    except ValueError:
        return s


def num(x, what, lo=None, hi=None):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):
        raise ProbeError(f"{what} must be a finite number")
    x = float(x)
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        raise ProbeError(f"{what} must be in [{lo}, {hi}]")
    return x


def jdump(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), default=_js)


def _js(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


class Family:
    name = "?"
    title = "?"
    probes = ()
    needs_belief = {"knowledge": True, "acq": True, "interp": True, "dec": False, "full": True}
    belief_text = ""
    action_text = ""
    experiment_text = ""

    # ---- item generation (fresh prior draws) ----
    def make_item(self, rng, probe, params):
        raise NotImplementedError

    # ---- served text ----
    def rules(self, probe, params):
        raise NotImplementedError

    # ---- online (referee) ----
    def experiment(self, item, query, transcript, salt):
        raise ProbeError("experiments are not available in this probe")

    def sim(self, item, req):
        raise ProbeError("simulator calls are not available in this probe")

    def parse_belief(self, item, obj):
        raise NotImplementedError

    def parse_action(self, item, obj):
        raise NotImplementedError

    # ---- offline scoring ----
    def score(self, item, transcript, belief, action):
        raise NotImplementedError
