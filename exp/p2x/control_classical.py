"""P2b control: classical model-fit tuning rules at the hard budgets K = 2 and 3 (review round 1, M5).

A textbook engineer with two or three frequency tests: locate the phase-crossover region, fit a first-order-plus-dead-time
(FOPDT) model G(s) = k exp(-theta s)/(T s + 1) to the rounded gain/phase readings, then apply a tuning rule.

Experiment plan (adaptive, frequency tests only; phase read as unwrapped in (-360, 0]):
  q1: w = 0.5 rad/s.
  q2: if the phase is above -150 deg, move up by r = clip(180/|phase|, 1.5, 8); if below -210 deg, move down by
      r = clip(|phase|/180, 1.5, 8); otherwise (near -180) a point 3x lower for the fit.
  q3 (K = 3): the fitted model's phase-crossover frequency w180, unless within 25% of a tested frequency, in which
      case a point 5x below the lowest tested frequency (low-frequency gain).
FOPDT fit: least squares in quantization-cell units (gain 1 dB, phase 10 deg, phase residual wrapped mod 360) over a
400 x 400 log grid of (T, theta), k in closed form; clipped gain readings enter as one-sided residuals.
Rules (Td filter Tf = max(Td/10, 0.02); designs clamped to the published bounds as the reference agents do):
  simc_pi        SIMC PI, tau_c = theta (Skogestad 2003)
  amigo_pi       AMIGO PI (Astrom & Hagglund 2004)
  amigo_pid      AMIGO PID (Astrom & Hagglund 2004; Astrom & Hagglund 2006)
  zn_pid         Ziegler-Nichols PID from the fitted model's Ku, Pu (0.6 Ku, Pu/2, Pu/8)
  zn_noos        Ziegler-Nichols "no overshoot" PID (0.2 Ku, Pu/2, Pu/3) as in the companion paper
  tl_pid         Tyreus-Luyben PID (0.45 Ku, 2.2 Pu, Pu/6.3)
  simc_pi_tuned  SIMC PI with the smallest tau_c = theta 2^(j/4), j = -8..12, whose loop on the FITTED model meets
                 GM >= 6 dB and PM >= 45 deg (speed traded against the margin specification)
  imc_pid_tuned  IMC PID for FOPDT (Rivera et al. 1986) with the smallest lambda = theta 2^(j/4) meeting the same
                 margins on the fitted model
Deterministic; graded with the family's grader on the 20 revealed plants.

usage: .venv/bin/python exp/p2x/control_classical.py  -> exp/p2x/out/analysis/control/classical.json
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "eng", "control"))
import plant as PL  # noqa: E402
import sim as SM  # noqa: E402
import agents as AG  # noqa: E402

OUT = os.path.join(HERE, "out", "analysis", "control", "classical.json")
RULES = ["simc_pi", "amigo_pi", "amigo_pid", "zn_pid", "zn_noos", "tl_pid", "simc_pi_tuned", "imc_pid_tuned"]
TG = np.geomspace(0.05, 60, 400)
THG = np.geomspace(0.005, 20, 400)


def unwrap_read(ph):
    return ph if ph < 0 else ph - 360.0


def fit_fopdt(readings):
    """readings: list of (w, gain_db or 'below'/'above', phase_deg wrapped) -> (k, T, theta)"""
    T = TG[:, None]; th = THG[None, :]
    res_ph = np.zeros((len(TG), len(THG)))
    lg = []            # per reading: model gain dB without k  (array over T)
    for w, g, ph in readings:
        pm = -np.degrees(np.arctan(w * T) + w * th)
        d = ((pm - ph + 180) % 360) - 180
        res_ph += (d / PL.PHASE_STEP) ** 2
        lg.append((g, -10 * np.log10(1 + (w * TG) ** 2)))
    num = [x for x in lg if not isinstance(x[0], str)]
    if num:
        kdb = np.mean([g - m for g, m in num], axis=0)          # closed-form k (dB) per T
    else:
        kdb = np.zeros(len(TG))
    res_g = np.zeros(len(TG))
    for g, m in lg:
        pred = kdb + m
        if g == "below":
            res_g += np.maximum(0, pred - PL.GAIN_DB[0]) ** 2
        elif g == "above":
            res_g += np.maximum(0, PL.GAIN_DB[1] - pred) ** 2
        else:
            res_g += (pred - g) ** 2
    tot = res_ph + res_g[:, None]
    i, j = np.unravel_index(np.argmin(tot), tot.shape)
    return 10 ** (kdb[i] / 20), float(TG[i]), float(THG[j])


def w180(T, th):
    lo, hi = 1e-4, 1e4
    for _ in range(200):
        m = math.sqrt(lo * hi)
        if math.atan(m * T) + m * th < math.pi:
            lo = m
        else:
            hi = m
    return math.sqrt(lo * hi)


def margins_model(k, T, th, Kp, Ki, Kd, Tf):
    w = SM.WGRID
    C = Kp + Ki / (1j * w) + Kd * 1j * w / (Tf * 1j * w + 1)
    L = C * k / (1 + 1j * w * T)
    mag = np.abs(L)
    ph = np.degrees(np.unwrap(np.angle(L)) - w * th)
    lm = np.log10(mag)
    gm, pm = 1e9, 1e9
    for a in np.flatnonzero(np.diff(np.sign(lm)) != 0):
        f = lm[a] / (lm[a] - lm[a + 1]); phc = ph[a] + f * (ph[a + 1] - ph[a])
        pm = min(pm, ((phc + 180) % 360) - (360 if ((phc + 180) % 360) > 180 else 0))
    m = np.floor((ph + 180) / 360)
    for a in np.flatnonzero(np.diff(m) != 0):
        for mm in range(int(min(m[a], m[a + 1])) + 1, int(max(m[a], m[a + 1])) + 1):
            lev = 360 * mm - 180
            f = (lev - ph[a]) / (ph[a + 1] - ph[a]); lmc = lm[a] + f * (lm[a + 1] - lm[a])
            gm = min(gm, -20 * lmc)
    return gm, pm


def pid(Kp, Ti, Td):
    return AG.clamp_design(Kp, Kp / Ti, Kp * Td, max(Td / 10, 0.02) if Td > 0 else 1.0)


def designs_from_fit(k, T, th):
    out = {}
    tc = th
    out["simc_pi"] = pid(T / (k * (tc + th)), min(T, 4 * (tc + th)), 0.0)
    Kp = 0.15 / k + (0.35 - th * T / (th + T) ** 2) * T / (k * th)
    Ti = 0.35 * th + 13 * th * T ** 2 / (T ** 2 + 12 * th * T + 7 * th ** 2)
    out["amigo_pi"] = pid(Kp, Ti, 0.0)
    out["amigo_pid"] = pid((0.2 + 0.45 * T / th) / k, (0.4 * th + 0.8 * T) / (th + 0.1 * T) * th,
                           0.5 * th * T / (0.3 * th + T))
    wu = w180(T, th); Ku = math.sqrt(1 + (wu * T) ** 2) / k; Pu = 2 * math.pi / wu
    out["zn_pid"] = pid(0.6 * Ku, Pu / 2, Pu / 8)
    out["zn_noos"] = pid(0.2 * Ku, Pu / 2, Pu / 3)
    out["tl_pid"] = pid(0.45 * Ku, 2.2 * Pu, Pu / 6.3)
    for name, mk in (("simc_pi_tuned", lambda lam: pid(T / (k * (lam + th)), min(T, 4 * (lam + th)), 0.0)),
                     ("imc_pid_tuned", lambda lam: pid((2 * T + th) / (k * (2 * lam + th)), T + th / 2,
                                                       T * th / (2 * T + th)))):
        best = None
        for j in range(-8, 13):
            d = mk(th * 2 ** (j / 4))
            gm, pm = margins_model(k, T, th, d["Kp"], d["Ki"], d["Kd"], d["Tf"])
            if gm >= PL.SPEC["GM_dB"] and pm >= PL.SPEC["PM_deg"]:
                best = d
                break
        out[name] = best if best is not None else mk(th * 2 ** 3)
    return out


def engineer(theta, K):
    env = AG.Env(theta, K)
    rd = []

    def ask(w):
        o = env.query({"type": "freq", "w": float(w)})
        rd.append((env.queries[-1]["w"], o["gain_db"], o["phase_deg"]))

    w1 = 0.5
    ask(w1)
    ph = unwrap_read(rd[0][2])
    if ph > -150:
        w2 = w1 * min(max(180 / max(abs(ph), 1e-3), 1.5), 8)
    elif ph < -210:
        w2 = w1 / min(max(abs(ph) / 180, 1.5), 8)
    else:
        w2 = w1 / 3
    ask(min(max(w2, PL.FREQ_W[0]), PL.FREQ_W[1]))
    if K >= 3:
        k, T, th = fit_fopdt(rd)
        wc = w180(T, th)
        tested = [r[0] for r in rd]
        if min(abs(math.log(wc / t)) for t in tested) < math.log(1.25):
            wc = min(tested) / 5
        ask(min(max(wc, PL.FREQ_W[0]), PL.FREQ_W[1]))
    k, T, th = fit_fopdt(rd)
    return dict(readings=rd, fit=dict(k=k, T=T, theta=th), designs=designs_from_fit(k, T, th))


def selfcheck():
    """margins_model against the family's margin routine on FOPDT-like plants (T2 -> 0)"""
    rng = np.random.default_rng(0)
    worst = 0.0
    for _ in range(5):
        k, T, th = 10 ** rng.uniform(-1, 1), 10 ** rng.uniform(-0.3, 1.3), 10 ** rng.uniform(-1.3, 0.3)
        d = designs_from_fit(k, T, th)["simc_pi"]
        a = margins_model(k, T, th, d["Kp"], d["Ki"], d["Kd"], d["Tf"])
        tv = np.array([k, T, 1e-6, th, 0, 0, 0, 0, 0], float)
        b = SM._margins(tv, d["Kp"], d["Ki"], d["Kd"], d["Tf"], SM.WGRID)
        worst = max(worst, abs(a[0] - b[0]) if abs(b[0]) < 1e8 else 0, abs(a[1] - b[1]) if abs(b[1]) < 1e8 else 0)
    return worst


def main():
    print("margin self-check, max |diff| (dB or deg):", selfcheck(), flush=True)
    tasks = json.load(open(os.path.join(HERE, "revealed", "p2b", "tasks.json")))["tasks"]
    tasks = dict(tasks) if isinstance(tasks, list) else tasks
    recs = []
    for K in (3, 2):
        for iid, inst in sorted(tasks.items()):
            e = engineer(inst["theta"], K)
            for rule, d in e["designs"].items():
                g = SM.grade_one(inst["theta"], d, inst["Ts"])
                recs.append(dict(task=iid, K=K, rule=rule, design=d, success=g["success"], meets=g["meets"],
                                 settling_ratio=(None if g["settling_time"] is None else g["settling_time"] / inst["Ts"]),
                                 fit=e["fit"], readings=e["readings"]))
    summ = {}
    for K in (3, 2):
        for rule in RULES:
            rr = [r for r in recs if r["K"] == K and r["rule"] == rule]
            summ[f"{rule}_K{K}"] = dict(k=sum(r["success"] for r in rr), n=len(rr),
                                       margins_met=sum(r["meets"]["gain_margin"] and r["meets"]["phase_margin"] for r in rr),
                                       settling_met=sum(r["meets"]["settling"] for r in rr),
                                       overshoot_met=sum(r["meets"]["overshoot"] for r in rr))
    json.dump(dict(summary=summ, records=recs, margin_selfcheck=selfcheck()), open(OUT, "w"), indent=1)
    for k, v in summ.items():
        print(k, v)


if __name__ == "__main__":
    main()
