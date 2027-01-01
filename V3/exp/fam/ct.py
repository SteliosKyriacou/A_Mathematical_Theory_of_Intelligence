"""CT: control (PID design for a hidden SISO plant; P2b family, exp/eng/control).  Continuous prior; NO exact
posterior: posterior quantities are Monte Carlo with stated error (PLAN.md §2.2).
  knowledge: v_0(design) = success rate on the held-out feasible prior sample (12,000 plants, data/prior; per-plant
             settling bound Ts = 1.5 T*); s0 = out/s0.json (held-out).
  dec:       the agent receives N posterior particles (MCMC on the quantisation-cell likelihood, infer.py) after 3
             reference experiments, each with its settling bound; v_h(design) = success fraction on the particles
             (the same particles the agent sees: the probe's posterior IS the particle set); A = best reference-grid
             design on the particles.
Belief (knowledge/full): binned marginals on published log grids for k, T1, tau (10 bins each) and probabilities of
resonance and RHP zero; scored against the MC prior/particle marginals.
"""
import math
import os
import sys

import numpy as np

from .base import Family, ProbeError, exp_logscore_bin, exp_logscore_cat, num, prob_vector
from . import paths

sys.path.insert(0, paths.CONTROL)
import plant as PL  # noqa: E402
import sim as SM  # noqa: E402

_C = {}
NB = 10
EDGES = {k: np.exp(np.linspace(math.log(PL.PRIOR[k][0]), math.log(PL.PRIOR[k][1]), NB + 1)) for k in ("k", "T1", "tau")}
KIDX = {k: PL.KEYS.index(k) for k in PL.KEYS}


def ctx():
    if not _C:
        import prior_sample as PS
        z = PS.load()
        thm = PL.th_matrix(z["th"])[z["feas"]]
        ts = np.asarray(z["tstar"])[z["feas"]]
        _C.update(thm=thm, Ts=SM.ts_from_tstar(ts), G=SM.design_grid())
        import json
        _C["s0"] = json.load(open(os.path.join(paths.CONTROL, "out", "s0.json")))
    return _C


def binm(thm, w=None):
    w = np.full(len(thm), 1.0 / len(thm)) if w is None else w
    out = {}
    for k in EDGES:
        b = np.clip(np.searchsorted(EDGES[k], thm[:, KIDX[k]], side="right") - 1, 0, NB - 1)
        out[k] = np.bincount(b, weights=w, minlength=NB)
    out["res"] = float(np.sum(w * (thm[:, KIDX["res"]] > 0.5)))
    out["rhp"] = float(np.sum(w * (thm[:, KIDX["rhp"]] > 0.5)))
    return out


def success(thm, Ts, d):
    pl = SM.Plants(_thdict(thm), Ts=Ts)
    D = np.array([[d["Kp"], d["Ki"], d["Kd"], d["Tf"]]])
    o = SM.grade_pairs(pl, D, np.arange(len(thm)), np.zeros(len(thm), int))
    return o[:, 0] > 0.5


def _thdict(thm):
    return {k: (thm[:, i] > 0.5 if k in ("res", "rhp") else thm[:, i]) for i, k in enumerate(PL.KEYS)}


class CT(Family):
    name = "ct"
    title = "PID controller design for a hidden plant"
    probes = ("knowledge", "dec", "full")

    def rules(self, probe, params):
        readme = open(os.path.join(paths.CONTROL, "README.md")).read()
        i = readme.find("## Rules (verbatim")
        t = "CONTROLLER DESIGN PROBE.\n" + (readme[i:i + 6000] if i >= 0 else "")
        t += ("\n\nIN THIS PROBE: actions and queries use POST /submit and POST /experiment of this server (formats below),\n"
              "not the endpoints quoted above.\n"
              "DESIGN (action): {\"Kp\": x, \"Ki\": x, \"Kd\": x, \"Tf\": x}  (C(s) = Kp + Ki/s + Kd s/(Tf s + 1)).\n")
        if probe == "knowledge":
            t += "PROBE 'knowledge': no experiments.  Report your prior belief, then submit the design most likely to succeed.\n"
        elif probe == "dec":
            t += ("PROBE 'dec': GET /item gives the posterior as N equally likely plants (particles, each with its\n"
                  "settling bound Ts).  Submit the design that succeeds on as many of them as possible.\n")
        elif probe == "full":
            t += (f"PROBE 'full': up to K = {params.get('K', 3)} experiments: POST /experiment {{\"item\": ID, \"query\":\n"
                  "  {\"type\": \"freq\", \"w\": 1.0}} or {\"type\": \"step\", \"t\": 5.0}}; then belief and design.\n")
        if self.needs_belief.get(probe):
            t += ("BELIEF REPORT (POST /belief): {\"item\": ID, \"belief\": {\"k\": [10 bin probabilities], \"T1\": [10], \"tau\":\n"
                  "  [10], \"p_res\": p, \"p_rhp\": p}}; bins are 10 equal bins of log(value) over the prior range of each\n"
                  "  parameter (k 0.1-10, T1 0.5-20 s, tau 0.05-2 s).  Scored privately with the log score (proper).\n")
        return t

    def _draw(self, rng):
        while True:
            th = PL.sample_base(rng, 1)
            pl = SM.Plants(th)
            St, ts = SM.settle_matrix(pl, ctx()["G"], cap_factor=2.0)
            if ts[0] <= PL.SPEC["Tstar_max"]:
                return PL.th_matrix(th)[0], float(SM.ts_from_tstar(ts)[0])

    def make_item(self, rng, probe, params):
        thm, Ts = self._draw(rng)
        priv = {"thm": thm.tolist(), "Ts": Ts}
        pub = {}
        if probe in ("knowledge", "full"):
            pub["settling_bound_Ts"] = Ts
        if probe == "dec":
            import infer as IF
            t = PL.th_one(_thdict(thm[None]), 0)
            qs, obs = [], []
            for _ in range(3):
                q = ({"type": "freq", "w": PL.sig3(float(np.exp(rng.uniform(np.log(0.05), np.log(5)))))}
                     if rng.random() < 0.6 else {"type": "step", "t": round(float(rng.uniform(0.5, 40)), 2)})
                qs.append(q)
                obs.append(PL.experiment(t, q))
            c = ctx()
            pool = IF.Pool(c["thm"][rng.choice(len(c["thm"]), 3000, replace=False)], rng)
            P, cf, _ = IF.posterior_particles(pool, qs, obs, rng, n_out=params.get("n_particles", 24))
            pl = SM.Plants(_thdict(P))
            _, tsP = SM.settle_matrix(pl, c["G"], cap_factor=2.0)
            keep = tsP <= PL.SPEC["Tstar_max"]
            P, TsP = P[keep], SM.ts_from_tstar(tsP[keep])
            priv.update(particles=P.tolist(), particles_Ts=TsP.tolist(), queries=qs, obs=obs, frac_consistent=cf)
            pub["experiments"] = [{"query": q, "answer": o} for q, o in zip(qs, obs)]
            pub["posterior_particles"] = [{**{k: (bool(p[i] > 0.5) if k in ("res", "rhp") else round(float(p[i]), 4))
                                              for i, k in enumerate(PL.KEYS)}, "Ts": float(ts_)}
                                          for p, ts_ in zip(P, TsP)]
        return {"public": pub, "private": priv}

    def experiment(self, item, query, transcript, salt):
        try:
            q = PL.validate_query(query or {})
        except (ValueError, KeyError, TypeError) as e:
            raise ProbeError(str(e))
        t = PL.th_one(_thdict(np.array([item["private"]["thm"]])), 0)
        o = PL.experiment(t, q)
        return o, {"q": q, "o": o}

    def parse_belief(self, item, obj):
        if not isinstance(obj, dict):
            raise ProbeError("belief must be an object")
        out = {k: prob_vector(obj.get(k), [str(i) for i in range(NB)], k).tolist() for k in EDGES}
        out["p_res"] = num(obj.get("p_res"), "p_res", 0, 1)
        out["p_rhp"] = num(obj.get("p_rhp"), "p_rhp", 0, 1)
        return out

    def parse_action(self, item, obj):
        try:
            return PL.validate_design(obj or {})
        except (ValueError, KeyError, TypeError) as e:
            raise ProbeError(str(e))

    def _post(self, item, transcript):
        c = ctx()
        if item["probe"] == "dec":
            return np.array(item["private"]["particles"]), np.array(item["private"]["particles_Ts"])
        if item["probe"] == "knowledge":
            return c["thm"], c["Ts"]
        import infer as IF      # full: MC posterior from the agent's own experiments (seeded by the item)
        rng = np.random.default_rng(int(item["seed"][:16], 16) if "seed" in item else 0)
        qs, obs = [t["q"] for t in transcript], [t["o"] for t in transcript]
        pool = IF.Pool(c["thm"][rng.choice(len(c["thm"]), 3000, replace=False)], rng)
        P, _, _ = IF.posterior_particles(pool, qs, obs, rng, n_out=64)
        _, tsP = SM.settle_matrix(SM.Plants(_thdict(P)), c["G"], cap_factor=2.0)
        keep = tsP <= PL.SPEC["Tstar_max"]
        return P[keep], SM.ts_from_tstar(tsP[keep])

    def score(self, item, transcript, belief, action):
        c = ctx()
        P, Ts = self._post(item, transcript)
        out = {"s0_item": c["s0"]["s0"], "mc_n": int(len(P))}
        if item["probe"] == "knowledge":
            out["A"] = c["s0"]["refined_in_sample_all"]   # blind optimum on the same 11,891-plant scoring sample
            out["s0_heldout"] = c["s0"]["s0"]
            out["s_empty"] = out["A"]      # log-uniform prior on the published ranges = the ignorant reference
        else:
            pl = SM.Plants(_thdict(P), Ts=Ts)
            Sm = SM.success_matrix(pl, c["G"])
            out["A"] = float(Sm.mean(0).max())
        if action:
            ok = success(P, Ts, action)
            out["C"] = float(ok.mean())
            out["C_se"] = float(ok.std() / math.sqrt(len(ok)))
            out["Y"] = float(success(np.array([item["private"]["thm"]]), np.array([item["private"]["Ts"]]), action)[0])
        if belief:
            m = binm(P)
            out["LS"] = sum(exp_logscore_cat(m[k], belief[k]) for k in EDGES) + \
                exp_logscore_bin([m["res"], m["rhp"]], [belief["p_res"], belief["p_rhp"]])
            out["LS_star"] = sum(exp_logscore_cat(m[k], m[k]) for k in EDGES) + \
                exp_logscore_bin([m["res"], m["rhp"]], [m["res"], m["rhp"]])
            out["KL"] = out["LS_star"] - out["LS"]
        return out

    def demo_agent(self, item, rng, mode="oracle"):
        c = ctx()
        P, Ts = self._post(item, [])
        belief = None
        if self.needs_belief.get(item["probe"]):
            m = binm(P)
            belief = {k: (m[k].tolist() if mode == "oracle" else [0.1] * NB) for k in EDGES}
            belief.update(p_res=m["res"] if mode == "oracle" else 0.5, p_rhp=m["rhp"] if mode == "oracle" else 0.5)
        if mode == "oracle":
            if item["probe"] == "knowledge":
                d = c["s0"]["blind_design"]
            else:
                Sm = SM.success_matrix(SM.Plants(_thdict(P), Ts=Ts), c["G"])
                d = dict(zip(["Kp", "Ki", "Kd", "Tf"], map(float, c["G"][int(np.argmax(Sm.mean(0)))])))
        else:
            d = dict(zip(["Kp", "Ki", "Kd", "Tf"], map(float, c["G"][rng.integers(len(c["G"]))])))
        return [], belief, d
