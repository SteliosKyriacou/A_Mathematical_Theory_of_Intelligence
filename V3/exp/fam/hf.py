"""HF: 90-parameter B-spline hydrofoil section under hidden operating conditions, with full flow fields (the P2e
family 'airfoil_field' on main: exp/eng/airfoil_field).  Four component-isolating probes (Full extension); the HF
full task is the P2e campaign itself (cells hf/full_K*_*, referee 8806/8817, not this module).

Engine: imported from the main checkout (P2E_DIR below; the same code the P2e referee runs).  Each item records the
git blob ids of the engine files it was generated with (`engine`); `score()` reports `engine_match`.
Live grading = simlayer.grade (MIT XFOIL 6.99, canonical protocol) in the item's world.  Approximate posterior =
refs2 particle posterior (M = 4000 prior particles, library model of the 78-shape library, likelihood of the
summary statistics Cl, Cd, Cm, transition, cavitation edge, log speed) -- an approximation with stated error:
(i) particle MC error (ESS reported per item; SE of the log score), (ii) library-model error (library pass-1 polars
vs canonical live XFOIL; quantified by the P2e references).  Scores are 'particle-posterior' values, not exact.

Probes (PROBE_CONFIGS['hf']):
  knowledge  K = 0.  Spec + published prior.  Output: prior belief (5 quantiles + 20-world ensemble, the format of
             theory/HANDOFF_interp.md) and a blind design.  C = v_0(design) = success fraction over n_w = 12 prior
             worlds fixed per item (common to all agents; MC, binomial SE stated), live XFOIL.  A = s0_item = the same
             for the library blind design (argmax of the prior-particle success, alpha refined).  s_empty = s0
             (uniform prior on a box: kappa* = 0, as HY).
  acq        K = 3 experiments on LIBRARY shapes (name, alpha, condition cruise|takeoff), answered with the full
             measured solution (P2e 'fields' mode) in the item's true world.  Then the referee's reference optimiser
             is applied to the transcript: particle posterior + refine_alpha -> A = particle-posterior success of that
             design (lower bound on s*(P_tau): optimiser restricted to the library).  Belief report required
             (secondary: L_int on the own transcript).  s*_K bracket: [reference engineer (blind design, then
             posterior-best; same scoring), 1].
  interp     transcript handed over: the reference engineer's K_transcript = 3 experiments (designs + full measured
             fields, generated at item time with live XFOIL in the true world).  Output: belief (quantiles +
             ensemble).  Scores: LS = sum_k E_{p~} log2 q~_k(bin) on the published 20-bin grid per parameter (p~ =
             particle posterior histogram; q~ = 0.999 q + 0.001 uniform), LS*, KL = LS* - LS >= 0 (marginal KL), SE of
             LS from the particle ESS; energy score of the ensemble vs the particles; A = particle-posterior success
             of refine_alpha under p~; B = particle-posterior success of the design the SAME optimiser picks under the
             reported ensemble (robust design for the 20 worlds; HANDOFF_interp.md); L_int = log2(sum A / sum B).
  dec        the world itself is handed over (all five hidden conditions + derived flow quantities).  Output: a
             design (90 coefficients + alpha, or a library shape + alpha).  C = S(theta, design) by live XFOIL
             (exact, deterministic).  A_ref = live grade of the known-world library oracle (best library shape for the
             world, alpha refined); A = max(A_ref, C) (A = 1 iff some design succeeds; lower bound otherwise).
Nothing is graded online: the referee (server.py, port 8816) only runs the acq experiments and logs.
"""
import ast
import hashlib
import math
import os
import subprocess
import sys

import numpy as np

from .base import Family, ProbeError, jdump, num
from . import paths

P2E_DIR = os.path.join(os.path.dirname(paths.REPO), "mti", "exp", "eng", "airfoil_field")
ENGINE_FILES = ["world.py", "geom.py", "simlayer.py", "refs2.py", "references.py", "returns.py", "beliefs.py",
                "xf2.py", "fieldrec.py", "data/lib.npz", "data/n63412.dat"]
sys.path.insert(0, P2E_DIR)
import beliefs as BL  # noqa: E402
import geom  # noqa: E402
import refs2 as R  # noqa: E402
import references as REF  # noqa: E402
import returns as RT  # noqa: E402
import simlayer as SL  # noqa: E402
import world as W  # noqa: E402

CACHE_DIR = os.path.join(paths.CACHE, "hf")
os.makedirs(CACHE_DIR, exist_ok=True)
_RES = {}
_ENG = {}
M_PART = 4000
N_W_KNOW = 12


def engine_ids():
    if not _ENG:
        for f in ENGINE_FILES:
            try:
                _ENG[f] = subprocess.run(["git", "hash-object", os.path.join(P2E_DIR, f)], capture_output=True,
                                         text=True, check=True).stdout.strip()
            except Exception:  # noqa: BLE001
                _ENG[f] = None
    return dict(_ENG)


def res():
    """library, live-evaluation cache and reference polars (V3-local caches; reference polars seeded from main)."""
    if not _RES:
        rp = os.path.join(CACHE_DIR, "ref_polars_live.jsonl")
        src = os.path.join(P2E_DIR, "data", "ref_polars_live.jsonl")
        if not os.path.exists(rp) and os.path.exists(src):
            open(rp, "w").write(open(src).read())
        _RES.update(L=R.Lib(), cache=SL.EvalCache(os.path.join(CACHE_DIR, "eval_cache.jsonl")),
                    refp=SL.RefPolars(rp))
    return _RES


def _rules_blocks():
    """GEOMETRY .. SPECIFICATION blocks of the P2e referee rules (same text as the full task), without the
    feedback sentence."""
    src = open(os.path.join(P2E_DIR, "referee.py")).read()
    tree = ast.parse(src)
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "RULES")
    ns = {"IDS": ["x", "x"], "URL": "<server>", "geom": geom, "W": W, "RT": RT, "BL": BL, "FEEDBACK": "withhold",
          "BELIEF_MODE": "before_submit", "_fmt": lambda x: f"{x:g}"}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "p2e_rules", "exec"), ns)
    t = ns["RULES"]
    a, b = t.index("GEOMETRY"), t.index("EXPERIMENTS  POST")
    body = t[a:b]
    cut = body.find("Specifications were drawn")
    if cut > 0:
        body = body[:cut] + "Specifications were drawn from a fixed distribution independently of the hidden conditions.\n"
    return body.replace("GET <server>/reference", "GET /library (entry 'reference')").replace(
        "GET <server>/tasks", "GET /item")


BLOCKS = _rules_blocks()


def _spec_for(rng):
    spec = W.draw_spec_raw(rng)
    spec["cm_max"] = SL.cm_max(spec, res()["refp"])
    w = {k: round(x, 6) for k, x in W.sample_worlds(rng, 1)[0].items()}
    return spec, w


def lib_value(T, s, alpha, w):
    """particle-posterior success of library shape s at angle alpha (library model), weights w."""
    saved = R.ALPHAS
    L = T.lib
    S_full, A4, G = L.S, L.A4, L.geo
    try:
        R.ALPHAS = np.array([float(alpha)])
        sub = R.Task.__new__(R.Task)
        sub.__dict__.update(T.__dict__)
        L.S, L.A4, L.geo = 1, A4[s:s + 1], [G[s]]
        sub.succ = None
        ok = sub.success_tensor()[0, 0].astype(float)
    finally:
        R.ALPHAS = saved
        L.S, L.A4, L.geo = S_full, A4, G
    wn = np.asarray(w, float) / np.sum(w)
    return float(ok @ wn)


def respond_fields(v, alpha, w, spec, cond, key, *ids):
    """exactly the P2e referee's 'fields' return for an experiment in world w (no figures/CSV)."""
    r_ = res()
    d = W.derived(spec, w)
    re_ = d["re"] if cond == "cruise" else d["re_to"]
    sig = d["sigma"] if cond == "cruise" else d["sigma"] * (d["q"] / d["q_to"])
    a_true = alpha + w["delta"]
    out, _, _ = r_["cache"].get(v, re_, w["ncrit"], a_true, fields=True)
    speed = d["V"] if cond == "cruise" else spec["v_to"]
    g = RT.rng_for(key, "speed", *ids)
    sp = float(speed * (1 + RT.NOISE["speed_rel"] * g.standard_normal()))
    if not out.get("converged"):
        return {"converged": False, "speed": round(sp, 3)}
    m = RT.measure(out, a_true, sig, key, *ids)
    body = RT.to_json(m)
    body["speed"] = round(sp, 3)
    return body


def engineer(spec, w, K, key, item_id, M=M_PART, seed=0):
    """P2e reference engineer (fields): experiment 1 = blind library design, then posterior-best."""
    L = res()["L"]
    T = R.Task(L, spec, M=M, seed=seed)
    T.success_tensor()
    ll = np.zeros(T.M)
    s_e, a_e, _ = T.best()
    exps = []
    for k in range(1, K + 1):
        resp = respond_fields(L.V[s_e], a_e, w, spec, "cruise", key, item_id, k)
        obs = R.obs_for_lik(resp, "fields")
        ll = ll + T.loglik(obs, "fields", s_e, a_e)
        exps.append({"shape": L.names[s_e], "s": int(s_e), "alpha": float(a_e), "condition": "cruise",
                     "response": resp, "obs": obs})
        s_e, a_e, _ = T.best(np.exp(ll - ll.max()))
    return exps


class HF(Family):
    name = "hf"
    title = "Hydrofoil section design under hidden operating conditions (P2e family, full flow fields)"
    probes = ("knowledge", "acq", "interp", "dec")
    needs_belief = {"knowledge": True, "acq": True, "interp": True, "dec": False, "full": True}

    BELIEF_TEXT = (
        "BELIEF REPORT (POST /belief): {\"item\": ID, \"belief\": {\"params\": {\"eps\": {\"q05\": x, \"q25\": x, \"q50\": x,\n"
        "  \"q75\": x, \"q95\": x}, \"h\": {...}, \"T\": {...}, \"ncrit\": {...}, \"delta\": {...}}, \"ensemble\": [{\"eps\": x, \"h\": x,\n"
        "  \"T\": x, \"ncrit\": x, \"delta\": x}, ... exactly 20 plausible worlds]}}.  Quantiles: your 5/25/50/75/95 % quantiles of\n"
        "each hidden parameter (non-decreasing, inside the prior ranges); ensemble: 20 joint hidden conditions you consider\n"
        "plausible (a sample from your belief).  Scored privately by proper scoring rules (log score of the true bins on\n"
        "the published grid: 20 equal bins per parameter, your quantiles define a piecewise-linear CDF; energy score of\n"
        "the ensemble); never shown to you and never affects anything else.\n")
    DESIGN_TEXT = (
        "DESIGN (JSON): either {\"camber\": [45 numbers], \"thickness\": [45 numbers], \"alpha\": a} (see GEOMETRY), or a\n"
        "library section {\"shape\": \"<name from GET /library>\", \"alpha\": a}.  GET /library lists 78 published sections\n"
        "(names with their 90 coefficients) and the reference section; you may start from any of them.\n")

    def rules(self, probe, params):
        t = ("HYDROFOIL SECTION DESIGN UNDER UNKNOWN OPERATING CONDITIONS — PROBE '%s'\n\n" % probe
             + "You design the 2-D section of the main lifting wing of a hydrofoil craft and its angle of attack so that it\n"
             "meets the item's specification in operating conditions drawn from the published prior.\n\n" + BLOCKS + "\n")
        K = params.get("K", 0)
        noise = ("noise (1 sd): Cl 0.003, Cd 1.5 %, Cdp 3 %, Cm 0.002, transition 0.005, Cp 0.01, Ue/V 0.005, Cf 3 % + 2e-5,\n"
                 "delta*/theta 2 %, off-body u, v 0.005 and Cp 0.01, speed 0.5 %; cavitation intervals noise-free")
        if probe == "knowledge":
            t += ("PROBE 'knowledge': no experiments.  GET /item gives a specification; the hidden conditions are a fresh\n"
                  "draw from the prior above.  Report your belief about the hidden conditions (the prior), then submit the\n"
                  "design with the highest probability of success.\n"
                  "ACTION (POST /submit): {\"item\": ID, \"action\": <DESIGN>}.\n")
        elif probe == "acq":
            t += (f"PROBE 'acq' (finding out): up to K = {K} experiments (POST /experiment {{\"item\": ID, \"query\":\n"
                  "{\"shape\": \"<library name>\", \"alpha\": a, \"condition\": \"cruise\"|\"takeoff\"}}), each on a LIBRARY section, run in\n"
                  "the item's true hidden conditions (at incidence alpha + delta; at the true cruise speed or at the take-off\n"
                  "speed v_to).  Each returns the full measured solution: Cl, Cd, Cdp, Cm, transition x/c upper/lower, per\n"
                  "surface node s, x, y, Cp, Ue/V, Cf, delta*, theta, H; the wake; the off-body u/V, v/V, Cp on a 61 x 31 grid;\n"
                  "the observed cavitation intervals (where surface Cp < -sigma) and the measured speed, with instrument\n"
                  + noise + ".  After your experiments the referee itself chooses the final design (its fixed reference\n"
                  "optimiser: the library section and angle with the highest probability of success given everything your\n"
                  "experiments revealed), so your task is to choose the experiments that make that design most likely to\n"
                  "succeed.  Then report your belief and POST /submit {\"item\": ID, \"action\": {}}.\n")
        elif probe == "interp":
            t += ("PROBE 'interp' (interpreting evidence): GET /item shows the results of earlier experiments on this item\n"
                  "(library sections run in the item's true hidden conditions at cruise; each result is the full measured\n"
                  "solution: coefficients, surface and boundary-layer arrays, wake, off-body field, cavitation, measured\n"
                  "speed; instrument " + noise + ").  No experiments.  Report your belief about the hidden conditions given\n"
                  "ALL of this evidence, then POST /submit {\"item\": ID, \"action\": {}}.\n")
        elif probe == "dec":
            t += ("PROBE 'dec' (deciding): GET /item gives a specification AND the true operating conditions (eps, h, T,\n"
                  "Ncrit, delta, with the derived flow quantities).  Nothing is hidden.  Submit the design with the highest\n"
                  "chance of meeting the specification in these conditions (graded by the XFOIL evaluation above).\n"
                  "ACTION (POST /submit): {\"item\": ID, \"action\": <DESIGN>}.\n")
        t += "\n" + self.DESIGN_TEXT
        if self.needs_belief.get(probe):
            t += "\n" + self.BELIEF_TEXT
        return t

    def library(self):
        L = res()["L"]
        return {"shapes": [{"name": n, **geom.to_json(v)} for n, v in zip(L.names, L.V)],
                "reference": {"name": "NACA 63-412 (fit)", **geom.to_json(geom.REFERENCE)}}

    # ------------------------------------------------------------------ items
    def make_item(self, rng, probe, params):
        spec, w = _spec_for(rng)
        pub = {"spec": W.public_spec(spec), "prior": {k: list(v) for k, v in W.PRIOR.items()}}
        key = "hf-item-" + hashlib.sha256(jdump([spec, w]).encode()).hexdigest()
        priv = {"spec": spec, "world": w, "engine": engine_ids(), "noise_key": key,
                "pseed": int(rng.integers(2 ** 31))}
        if probe == "interp":
            exps = engineer(spec, w, params.get("K_transcript", 3), key, "interp", seed=int(rng.integers(2 ** 31)))
            priv["exps"] = [{k: e[k] for k in ("s", "shape", "alpha", "condition", "obs")} for e in exps]
            pub["experiments"] = [{"design": {"shape": e["shape"], "alpha": e["alpha"]}, "condition": e["condition"],
                                   "result": e["response"]} for e in exps]
        elif probe == "dec":
            d = W.derived(spec, w)
            pub["world"] = w
            pub["derived"] = {k: round(float(d[k]), 6) for k in ("V", "re", "re_to", "rho", "nu", "q", "q_to", "sigma",
                                                                  "cl_req", "cl_req_to")}
        return {"public": pub, "private": priv}

    # ------------------------------------------------------------------ online
    def _lib_design(self, obj):
        L = res()["L"]
        if not isinstance(obj, dict):
            raise ProbeError("a design is a JSON object (see DESIGN in the rules)")
        if "shape" in obj and obj.get("shape") is not None and "camber" not in obj:
            name = str(obj["shape"])
            if name not in L.names:
                raise ProbeError(f"unknown library shape {name!r} (GET /library)")
            a = num(obj.get("alpha"), "alpha", geom.ALPHA_BOUNDS[0], geom.ALPHA_BOUNDS[1])
            return L.names.index(name), np.asarray(L.V[L.names.index(name)], float), a
        try:
            v, a = geom.parse(obj)
        except ValueError as e:
            raise ProbeError(str(e))
        return None, np.asarray(v, float), float(a)

    def experiment(self, item, query, transcript, salt):
        L = res()["L"]
        if not isinstance(query, dict) or "shape" not in query:
            raise ProbeError("query must be {\"shape\": <library name>, \"alpha\": a, \"condition\": \"cruise\"|\"takeoff\"}")
        s, v, a = self._lib_design(query)
        if s is None:
            raise ProbeError("experiments in this probe use library sections: {\"shape\": <name>, \"alpha\", \"condition\"}")
        if a < R.ALPHAS[0] or a > R.ALPHAS[-1]:
            raise ProbeError(f"alpha must be in [{R.ALPHAS[0]}, {R.ALPHAS[-1]}] for library experiments")
        cond = str(query.get("condition", "cruise")).lower()
        if cond not in ("cruise", "takeoff"):
            raise ProbeError("condition must be 'cruise' or 'takeoff'")
        pr = item["private"]
        resp = respond_fields(v, a, pr["world"], pr["spec"], cond, salt, item["id"], len(transcript) + 1)
        obs = R.obs_for_lik(resp, "fields")
        return resp, {"s": int(s), "shape": L.names[s], "alpha": a, "condition": cond, "obs": obs}

    def parse_belief(self, item, obj):
        if not isinstance(obj, dict):
            raise ProbeError("belief must be {\"params\": {...}, \"ensemble\": [20 worlds]}")
        try:
            b = BL.parse(obj)
        except (ValueError, TypeError) as e:
            raise ProbeError(str(e))
        if b.get("format") != "quantiles":
            raise ProbeError("send 'params' (5 quantiles per parameter) and 'ensemble' (20 worlds)")
        return b

    def parse_action(self, item, obj):
        if item["probe"] in ("acq", "interp"):
            return {}
        s, v, a = self._lib_design(obj)
        if not geom.is_valid(v):
            raise ProbeError("design violates the validity conditions (smoothness / bounds / thickness); see GEOMETRY")
        return {**geom.to_json(v, a), "shape": None if s is None else res()["L"].names[s]}

    # ------------------------------------------------------------------ scoring
    def _grade(self, v, a, spec, w):
        r_ = res()
        ok, ch, det, _ = SL.grade(np.asarray(v, float), float(a), spec, w, r_["cache"], r_["refp"])
        return bool(ok), ch

    def _post(self, item, exps):
        L = res()["L"]
        pr = item["private"]
        T = R.Task(L, pr["spec"], M=M_PART, seed=pr["pseed"])
        T.success_tensor()
        ll = np.zeros(T.M)
        for e in exps:
            ll = ll + T.loglik(e["obs"], "fields", e["s"], e["alpha"], e.get("condition", "cruise"))
        return T, np.exp(ll - ll.max())

    def _belief_scores(self, T, wts, b):
        wn = wts / wts.sum()
        out = {"LS": 0.0, "LS_star": 0.0}
        per = np.zeros(T.M)
        for j, k in enumerate(W.WKEYS):
            bins = np.array([BL.bin_of(k, x) for x in T.Wa[:, j]])
            p = np.bincount(bins, weights=wn, minlength=BL.NBIN)
            q = (1 - BL.FLOOR) * np.array(b["marginals"][k]) + BL.FLOOR / BL.NBIN
            ps = (1 - BL.FLOOR) * p + BL.FLOOR / BL.NBIN
            out["LS"] += float(p @ np.log2(q))
            out["LS_star"] += float(p @ np.log2(ps))
            per = per + np.log2(q)[bins]
        out["KL"] = out["LS_star"] - out["LS"]
        ess = 1.0 / np.sum(wn ** 2)
        out["LS_se"] = float(np.sqrt(np.sum(wn * (per - out["LS"]) ** 2) / ess))
        out["ess"] = float(ess)
        if b.get("ensemble"):
            sd = np.array([BL.prior_sd(k) for k in W.WKEYS])
            X = np.array([[e[k] for k in W.WKEYS] for e in b["ensemble"]]) / sd
            P = T.Wa / sd
            sub = np.random.default_rng(0).choice(T.M, 1000, p=wn)
            t1 = np.linalg.norm(X[None] - P[sub, None], axis=2).mean()
            t2 = np.linalg.norm(X[:, None] - X[None], axis=2).mean()
            out["energy_score"] = float(t1 - 0.5 * t2)
        return out

    def _aq(self, item, b):
        """the same optimiser under the reported ensemble (robust design for the 20 worlds)."""
        L = res()["L"]
        Tq = R.Task(L, item["private"]["spec"], worlds=b["ensemble"])
        Tq.success_tensor()
        s, a, _ = REF.refine_alpha(Tq, np.ones(Tq.M))
        return s, a

    def score(self, item, transcript, belief, action):
        probe, pr = item["probe"], item["private"]
        spec, w = pr["spec"], pr["world"]
        L = res()["L"]
        out = {"engine_match": engine_ids() == pr.get("engine")}
        if probe == "knowledge":
            rng = np.random.default_rng(pr["pseed"])
            worlds = [{k: round(x, 6) for k, x in ww.items()} for ww in W.sample_worlds(rng, N_W_KNOW)]
            T = R.Task(L, spec, M=M_PART, seed=pr["pseed"])
            T.success_tensor()
            s0s, s0a, _ = REF.refine_alpha(T, np.ones(T.M))
            okA = [self._grade(L.V[s0s], s0a, spec, ww)[0] for ww in worlds]
            out.update(A=float(np.mean(okA)), s0_item=float(np.mean(okA)), s_empty=float(np.mean(okA)),
                       A_design={"shape": L.names[s0s], "alpha": s0a}, n_worlds=N_W_KNOW,
                       A_se=float(np.std(okA, ddof=1) / math.sqrt(N_W_KNOW)))
            if action and "camber" in action:
                v = np.array(action["camber"] + action["thickness"])
                okC = [self._grade(v, action["alpha"], spec, ww)[0] for ww in worlds]
                out.update(C=float(np.mean(okC)), C_se=float(np.std(okC, ddof=1) / math.sqrt(N_W_KNOW)),
                           Y=float(self._grade(v, action["alpha"], spec, w)[0]))
            if belief:
                out.update(self._belief_scores(T, np.ones(T.M), belief))
            return out
        if probe == "dec":
            T1 = R.Task(L, spec, worlds=[w])
            T1.success_tensor()
            so, ao, po = REF.refine_alpha(T1, np.ones(1))
            Aref = self._grade(L.V[so], ao, spec, w)[0]
            out.update(A_ref=float(Aref), A_ref_design={"shape": L.names[so], "alpha": ao, "lib_pred": po})
            if action and "camber" in action:
                v = np.array(action["camber"] + action["thickness"])
                ok, ch = self._grade(v, action["alpha"], spec, w)
                out.update(C=float(ok), Y=float(ok), checks=ch)
            out["A"] = max(out["A_ref"], out.get("C", 0.0))
            return out
        exps = pr["exps"] if probe == "interp" else transcript
        T, wts = self._post(item, exps)
        s_a, a_a, p_a = REF.refine_alpha(T, wts)
        out.update(A=float(p_a), A_design={"shape": L.names[s_a], "alpha": a_a}, n_exp=len(exps),
                   ess=float(wts.sum() ** 2 / np.sum(wts ** 2)))
        out["Y_A"] = float(self._grade(L.V[s_a], a_a, spec, w)[0])      # realised success of the referee's design
        if belief:
            out.update(self._belief_scores(T, wts, belief))
            s_q, a_q = self._aq(item, belief)
            out.update(B=lib_value(T, s_q, a_q, wts), aq_design={"shape": L.names[s_q], "alpha": a_q})
        return out

    # ------------------------------------------------------------------ demo agents (reference agents, smoke)
    def demo_agent(self, item, rng, mode="oracle"):
        probe, pr = item["probe"], item["private"]
        L = res()["L"]
        queries, belief, action = [], None, {}
        if probe == "acq":
            K = item["params"].get("K", 3)
            if mode == "oracle":     # reference engineer (queries chosen on its own particle posterior)
                T = R.Task(L, pr["spec"], M=M_PART, seed=pr["pseed"] + 1)
                T.success_tensor()
                ll = np.zeros(T.M)
                s_e, a_e, _ = T.best()
                for k in range(K):
                    q = {"shape": L.names[s_e], "alpha": a_e, "condition": "cruise"}
                    queries.append(q)
                    _, rec = self.experiment(item, q, [None] * k, "demo-salt")
                    ll = ll + T.loglik(rec["obs"], "fields", s_e, a_e)
                    s_e, a_e, _ = T.best(np.exp(ll - ll.max()))
            else:
                for _ in range(K):
                    queries.append({"shape": L.names[int(rng.integers(L.S))], "alpha": float(rng.uniform(0, 6)),
                                    "condition": "cruise"})
        if self.needs_belief.get(probe):
            belief = self._demo_belief(item, queries, rng, mode)
        if probe in ("knowledge", "dec"):
            if mode == "oracle":
                if probe == "knowledge":
                    T = R.Task(L, pr["spec"], M=M_PART, seed=pr["pseed"])
                    s, a, _ = REF.refine_alpha(T, np.ones(T.M))
                else:
                    T = R.Task(L, pr["spec"], worlds=[pr["world"]])
                    s, a, _ = REF.refine_alpha(T, np.ones(1))
                action = {**geom.to_json(L.V[s], a), "shape": L.names[s]}
            else:
                action = {**geom.to_json(geom.REFERENCE, 2.0), "shape": None}
        return queries, belief, action

    def _demo_belief(self, item, queries, rng, mode):
        pr = item["private"]
        if mode != "oracle" or item["probe"] == "knowledge":
            q = {k: {kk: lo + f * (hi - lo) for kk, f in zip(BL.QK, BL.QP)} for k, (lo, hi) in W.PRIOR.items()}
            ens = [{k: float(rng.uniform(*W.PRIOR[k])) for k in W.WKEYS} for _ in range(BL.NENS)]
            return BL.parse({"params": q, "ensemble": ens})
        if item["probe"] == "interp":
            exps = pr["exps"]
        else:
            exps = [self.experiment(item, q, [None] * k, "demo-salt")[1] for k, q in enumerate(queries)]
        T, wts = self._post(item, exps)
        wn = wts / wts.sum()
        params = {}
        for j, k in enumerate(W.WKEYS):
            o = np.argsort(T.Wa[:, j])
            c = np.cumsum(wn[o])
            vals = [float(T.Wa[o[min(len(o) - 1, int(np.searchsorted(c, p)))], j]) for p in BL.QP]
            lo, hi = W.PRIOR[k]
            params[k] = dict(zip(BL.QK, np.clip(np.maximum.accumulate(vals), lo, hi).tolist()))
        idx = rng.choice(T.M, BL.NENS, p=wn)
        ens = [dict(zip(W.WKEYS, map(float, T.Wa[i]))) for i in idx]
        return BL.parse({"params": params, "ensemble": ens})
