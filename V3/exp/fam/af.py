"""AF: Bezier camber+thickness airfoil (P2d 'airfoil_bez'; exp/eng/airfoil_bez).  108 equiprobable worlds
(Re, Ncrit, Mach, delta); per-item public spec drawn from the tier's spec prior with all-world feasibility.
Designs are restricted to the published library (325 shapes x alpha grid -1.5..9.5 step 0.25), whose XFOIL polars
are the referee's own numbers (live_check 60/60 identical): every success value is exact.
Probes: knowledge (blind library design + prior belief), dec (posterior over worlds handed over; optional simulator
budget k: POST /sim returns the exact polar/checks of a library design in a chosen world), full (experiments =
one quantised quantity of a library design at an angle, as P2d; design; belief).
"""
import os
import sys

import numpy as np

from .base import Family, ProbeError, exp_logscore_cat, num, prob_vector
from . import paths

sys.path.insert(0, paths.AIRFOIL_BEZ)
import world as W  # noqa: E402
import refs as R  # noqa: E402

_LIB = {}
FACT = {"re": [f"{x:g}" for x in W.RES], "ncrit": [f"{x:g}" for x in W.NCRITS], "mach": [f"{x:g}" for x in W.MACHS],
        "delta": [f"{x:g}" for x in W.DELTAS]}
W_RE = np.array([W.FLOWS[f][0] for f in W.W_FI])


def lib():
    if not _LIB:
        _LIB["L"] = R.Lib()
    return _LIB["L"]


def world_idx_of(d):
    try:
        re, nc, m, de = float(d["re"]), float(d["ncrit"]), float(d["mach"]), float(d["delta"])
    except (KeyError, TypeError, ValueError):
        raise ProbeError("world must be {\"re\": .., \"ncrit\": .., \"mach\": .., \"delta\": ..} with published values")
    for wi in range(W.NW):
        wd = W.world_dict(wi)
        if abs(wd["re"] - re) < 1 and wd["ncrit"] == nc and wd["mach"] == m and wd["delta"] == de:
            return wi
    raise ProbeError("no such world (values must be on the published grid)")


def factor_codes():
    fi, di = W.W_FI, W.W_DI
    re = np.array([W.RES.index(W.FLOWS[f][0]) for f in fi])
    nc = np.array([W.NCRITS.index(W.FLOWS[f][1]) for f in fi])
    ma = np.array([W.MACHS.index(W.FLOWS[f][2]) for f in fi])
    return {"re": re, "ncrit": nc, "mach": ma, "delta": di}


CODES = factor_codes()


def marginals(post):
    return {k: np.bincount(CODES[k], weights=post, minlength=len(FACT[k])) for k in FACT}


class AF(Family):
    name = "af"
    title = "Bezier airfoil design (library designs, XFOIL polars)"
    probes = ("knowledge", "dec", "full")

    def rules(self, probe, params):
        t = W.__doc__.split("DESIGN:")[0].replace("-> 3 * 2 * 2 * 9 = 108", "-> 3 * 2 * 2 * 9 = 108")
        t = "AIRFOIL DESIGN PROBE.\n" + t
        t += ("DESIGNS: only designs from the published LIBRARY are accepted: GET /library lists the 325 Bezier shapes\n"
              "(name, the 8 shape parameters of the P2d Bezier parametrisation, t_max, x_tmax, r_le).  A design is\n"
              "{\"shape\": <name>, \"alpha\": a} with a in -1.5 .. 9.5 in steps of 0.25 deg (geometric angle; the airfoil\n"
              "sees alpha + delta).\n"
              "SPEC (per item, in GET /item): design point (true incidence alpha + delta): converged, |Cl - cl_target| <=\n"
              "cl_tol, Cd <= rho * Cd_ref, |Cm| <= cm_max; off-design (alpha + delta + 3 deg): converged and Cl >= cl_target\n"
              "+ dcl_off; geometry t_max >= t_min, x_tmax in [0.20, 0.50], r_le >= r_le_min.  Cd_ref = drag of the public\n"
              "reference airfoil (Bezier fit of NACA 2412) at Cl = cl_target in the TRUE flow.  Success = all checks pass.\n")
        k = params.get("sim_k", 0)
        if probe == "knowledge":
            t += ("\nPROBE 'knowledge': no experiments, no simulator.  Report your prior belief about the flow, then submit the\n"
                  "library design most likely to meet the spec.\n")
        elif probe == "dec":
            t += ("\nPROBE 'dec': GET /item gives the spec and the exact posterior over the worlds (list of worlds with\n"
                  "probabilities).  Submit the library design with the highest probability of meeting the spec.\n")
            if k:
                t += (f"SIMULATOR: you may make up to {k} simulator calls for this item: POST /sim {{\"item\": ID, \"shape\": name,\n"
                      "  \"alpha\": a, \"world\": {\"re\": 1e6, \"ncrit\": 9, \"mach\": 0, \"delta\": 0.5}} returns that design's exact\n"
                      "  values in that world (cl, cd, cm at alpha + delta; cl at alpha + delta + 3; Cd_ref; every spec check).\n")
            else:
                t += "No simulator calls are available for this item.\n"
        elif probe == "full":
            K = params.get("K", 1)
            t += (f"\nPROBE 'full': up to K = {K} experiments (POST /experiment {{\"item\": ID, \"query\": {{\"shape\": name, \"alpha\": a,\n"
                  "  \"quantity\": \"cl\"|\"cd\"|\"cm\"|\"xtr_top\"}}}}) each return ONE quantity of a library design at true\n"
                  "  incidence alpha + delta, quantised to 4 bins or NC (not converged): edges cl [0.45, 0.65, 0.85], cd [0.007,\n"
                  "  0.009, 0.012], cm [-0.09, -0.06, -0.03], xtr_top [0.15, 0.35, 0.55].  Then report your belief and submit.\n")
        if probe in ("knowledge", "dec", "full"):
            t += "ACTION (POST /submit): {\"item\": ID, \"action\": {\"shape\": <name>, \"alpha\": a}}.\n"
        if self.needs_belief.get(probe):
            t += ("\nBELIEF REPORT (POST /belief): {\"item\": ID, \"belief\": {\"re\": [p(3e5), p(1e6), p(3e6)], \"ncrit\": [p(4),\n"
                  "  p(9)], \"mach\": [p(0), p(0.25)], \"delta\": [9 probabilities for -2, -1.5, ..., 2]}, optionally \"worlds\":\n"
                  "  [{\"re\": 1e6, \"ncrit\": 9, \"mach\": 0, \"delta\": 0.5, \"p\": 0.2}, ...] (joint probabilities; used when given)}.\n"
                  "  Scored privately with the logarithmic scoring rule (proper); never shown; never affects anything else.\n")
        return t

    def library(self):
        L = lib()
        return [{"name": L.names[i], "params": [round(float(v), 5) for v in L.X[i]],
                 "t_max": round(float(L.TMAX[i]), 4), "x_tmax": round(float(L.XTMAX[i]), 3),
                 "r_le": round(float(L.RLE[i]), 4)} for i in range(L.NS)]

    def make_item(self, rng, probe, params):
        L = lib()
        spec, S, _ = R.draw_spec(rng, params.get("tier", "hard"), L)
        w = int(rng.integers(W.NW))
        pub = {"spec": W.public_spec(spec)}
        priv = {"world": w, "spec": spec}
        if probe == "dec":
            lo, hi = params.get("support", (3, 30))
            for _ in range(200):
                ag = R.Bayes(L, S, "info", rng)
                for _ in range(int(rng.integers(1, 3))):
                    e = ag.choose()
                    ag.observe(e, int(ag.E[e, w]))
                n = int((ag.post > 0).sum())
                if lo <= n <= hi:
                    break
                spec, S, _ = R.draw_spec(rng, params.get("tier", "hard"), L)
                w = int(rng.integers(W.NW))
            priv.update(world=w, spec=spec, post=ag.post.tolist())
            pub["spec"] = W.public_spec(spec)
            pub["posterior_worlds"] = [{**{k: v for k, v in W.world_dict(i).items() if k != "world_index"},
                                        "p": round(float(ag.post[i]), 6)} for i in np.flatnonzero(ag.post > 0)]
        return {"public": pub, "private": priv}

    _SC = {}

    def _S(self, item):
        key = (item.get("set"), item.get("id"), item["private"]["spec"]["cl_target"], item["private"]["spec"]["rho"])
        if key not in self._SC:
            if len(self._SC) > 64:
                self._SC.clear()
            self._SC[key] = lib().success(item["private"]["spec"])
        return self._SC[key]

    def _design(self, obj):
        L = lib()
        if not isinstance(obj, dict) or obj.get("shape") not in L.names:
            raise ProbeError("design must be {\"shape\": <library name>, \"alpha\": a}")
        a = num(obj.get("alpha"), "alpha", -1.5, 9.5)
        ai = int(round((a + 1.5) / 0.25))
        if abs(W.ALPHA_LIB[ai] - a) > 1e-9:
            raise ProbeError("alpha must be a multiple of 0.25 between -1.5 and 9.5")
        return L.names.index(obj["shape"]), ai

    def experiment(self, item, query, transcript, salt):
        si, ai = self._design(query)
        q = query.get("quantity")
        if q not in W.QUANTITIES:
            raise ProbeError("quantity must be one of " + ", ".join(W.QUANTITIES))
        sym = int(lib().SYM[q][si, ai, item["private"]["world"]])
        return {"bin": sym, "label": W.bin_label(q, sym)}, {"q": [q, si, ai], "sym": sym}

    def sim(self, item, req):
        L = lib()
        si, ai = self._design(req)
        wi = world_idx_of(req.get("world") or {})
        spec = item["private"]["spec"]
        cdref = float(L.cdref_w(spec["cl_target"])[wi])
        f = lambda v: None if not np.isfinite(v) else round(float(v), 5)  # noqa: E731
        vals = {"cl": f(L.CL[si, ai, wi]), "cd": f(L.CD[si, ai, wi]), "cm": f(L.CM[si, ai, wi]),
                "xtr_top": f(L.XT[si, ai, wi]), "cl_offdesign": f(L.OFFCL[si, ai, wi]), "cd_ref": round(cdref, 6),
                "success": bool(self._S(item)[si, ai, wi])}
        return vals, {"sim": [si, ai, wi]}

    def parse_belief(self, item, obj):
        if not isinstance(obj, dict):
            raise ProbeError("belief must be an object")
        out = {k: prob_vector(obj.get(k), labels, k).tolist() for k, labels in FACT.items()}
        if obj.get("worlds"):       # optional joint report: [{"re", "ncrit", "mach", "delta", "p"}, ...]
            q = np.zeros(W.NW)
            for wd in obj["worlds"]:
                q[world_idx_of(wd)] += num(wd.get("p"), "worlds[].p", 0, 1)
            if q.sum() <= 0:
                raise ProbeError("worlds: probabilities sum to 0")
            out["joint"] = (q / q.sum()).tolist()
        return out

    def parse_action(self, item, obj):
        si, ai = self._design(obj)
        return {"shape": lib().names[si], "alpha": float(W.ALPHA_LIB[ai])}

    def _post(self, item, transcript):
        if item["probe"] == "dec":
            return np.array(item["private"]["post"])
        post = np.ones(W.NW) / W.NW
        for t in transcript:
            q, si, ai = t["q"]
            post = post * (lib().SYM[q][si, ai, :] == t["sym"])
        return post / post.sum()

    def score(self, item, transcript, belief, action):
        S = self._S(item).reshape(-1, W.NW).astype(float)
        post = self._post(item, transcript)
        v = S @ post
        out = {"A": float(v.max()), "s0_item": float(S.mean(1).max())}
        if item["probe"] == "knowledge":
            out["s_empty"] = out["s0_item"]       # the prior is uniform on the published grid: kappa* = 0
        if item["probe"] == "dec":
            out["sim_calls"] = sum(1 for t in transcript if "sim" in t)
        if action:
            si, ai = self._design(action)
            j = si * lib().NA + ai
            out["C"] = float(v[j])
            out["Y"] = float(S[j, item["private"]["world"]])
        if belief:
            m = marginals(post)
            out["LS"] = sum(exp_logscore_cat(m[k], belief[k]) for k in FACT)
            out["LS_star"] = sum(exp_logscore_cat(m[k], m[k]) for k in FACT)
            out["KL"] = out["LS_star"] - out["LS"]
            def aq_val(marg, joint=None):
                if joint is not None:
                    q = np.array(joint)
                else:
                    q = np.ones(W.NW)
                    for k in FACT:
                        q = q * np.array(marg[k])[CODES[k]]
                vq = S @ (q / q.sum())
                return float(v[np.flatnonzero(vq >= vq.max() - 1e-12)].mean())
            out["B"] = aq_val(belief, belief.get("joint"))
            # format floor: value of the action optimal under the exact posterior's MARGINALS (what a perfect
            # marginal-only reporter gets); L_int relative to the format = log(B_format / B)
            out["B_format"] = aq_val({k: m[k] for k in FACT})
            if belief.get("joint"):
                out["LS_joint"] = float(post @ np.log2(0.99 * np.array(belief["joint"]) + 0.01 / W.NW))
        return out

    def demo_agent(self, item, rng, mode="oracle"):
        S = self._S(item).reshape(-1, W.NW).astype(float)
        queries = []
        tr = []
        if item["probe"] == "full":
            ag = R.Bayes(lib(), self._S(item), "info", rng)
            for _ in range(item["params"].get("K", 1)):
                e = ag.choose()
                q, si, ai = ag.Emeta[e]
                qq = {"shape": lib().names[si], "alpha": float(W.ALPHA_LIB[ai]), "quantity": q}
                queries.append(qq)
                tr.append(self.experiment(item, qq, [], "")[1])
                ag.observe(e, tr[-1]["sym"])
        post = self._post(item, tr)
        m = marginals(post)
        belief = {k: (m[k].tolist() if mode == "oracle" else [1 / len(FACT[k])] * len(FACT[k])) for k in FACT} \
            if self.needs_belief.get(item["probe"]) else None
        v = S @ post
        j = int(np.argmax(v)) if mode == "oracle" else int(rng.integers(len(v)))
        si, ai = divmod(j, lib().NA)
        return queries, belief, {"shape": lib().names[si], "alpha": float(W.ALPHA_LIB[ai])}
