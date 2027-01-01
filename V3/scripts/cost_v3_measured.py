#!/usr/bin/env python3
"""Cost estimate of the V3 Paper A campaign from MEASURED probe costs (replaces the probe cost model of cost_v3.py).

Bases:
  * per-item cost of every piloted probe cell, measured on claude-opus-5-5 (O5) in the V3 harness
    (V3/exp/analysis/out/pilot_costs.json; reasoning low, and medium for three cells);
  * effort factor medium/low: measured on the cells piloted at both levels (geometric mean of the per-item ratios);
    high/medium = 2.0 (assumption of cost_v3.py, not measured);
  * condition factor B/A: measured on the cells piloted in both conditions (geometric mean, 0.41 on 3 cells at low
    effort); applied to unpiloted B cells floored at 1.0 (conservative: P2a-d B tasks cost as much as A or more);
  * model factors relative to O5 at medium: P2a-d per-task costs (exp/p2x/sessions.jsonl, same harness family),
    pooled over the families every model played, by condition;
  * cells without their own pilot use the piloted cell of the same family and probe type (mapping below);
  * HF probe cells (Full extension): measured HF probe pilots (2027-01-01) where piloted; otherwise the P2e per-task
    estimate (cost_v3.HF_COST) x 0.8 (knowledge x 0.5);
  * BS full games and the public-board arm: measured pilots (per game / per item);
  * elapsed time: subject wall per item measured on the pilots, x model wall factors from P2a-d, / 6 concurrent, +10%.
-> V3/scripts/out/cost_v3_measured.json and a markdown table on stdout.
"""
import collections
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.dirname(HERE)
REPO = os.path.dirname(V3)
sys.path.insert(0, os.path.join(V3, "exp"))
sys.path.insert(0, HERE)
import campaigns as CA  # noqa: E402
import cost_v3 as CV  # noqa: E402
from fam.registry import PROBE_CONFIGS  # noqa: E402

PILOT = json.load(open(os.path.join(V3, "exp", "analysis", "out", "pilot_costs.json")))
NEAREST = {  # unpiloted cfg -> piloted cfg of the same family and probe type
    ("bs", "interp_exact"): ("bs", "interp_noisy"), ("bs", "dec_single"): ("bs", "dec_pair"),
    **{("bs", "acq_q%d" % q): ("bs", "acq") for q in (0, 1, 4, 8)},
    ("af", "dec_k0"): ("af", "dec_k4"), ("af", "dec_k1"): ("af", "dec_k4"), ("af", "dec_k16"): ("af", "dec_k4"),
    ("lg", "full"): ("lgn", "full"), ("ct", "full"): ("lgn", "full"),
}
HIGH_OVER_MEDIUM = 2.0


def gmean(v):
    return math.exp(sum(math.log(x) for x in v) / len(v)) if v else float("nan")


def pilot(fam, cfg, cond, effort):
    k = "%s|%s|%s|%s" % (fam, cfg, cond, effort)
    return PILOT.get(k)


def factors():
    eff = [pilot(*k.split("|")[:3], "medium")["usd_per_item"] / v["usd_per_item"]
           for k, v in PILOT.items() if k.endswith("|low") and pilot(*k.split("|")[:3], "medium")]
    bva = [v["usd_per_item"] / PILOT["%s|%s|A|%s" % (k.split("|")[0], k.split("|")[1], k.split("|")[3])]["usd_per_item"]
           for k, v in PILOT.items() if k.split("|")[2] == "B" and
           "%s|%s|A|%s" % (k.split("|")[0], k.split("|")[1], k.split("|")[3]) in PILOT]
    wall_eff = [pilot(*k.split("|")[:3], "medium")["wall_per_item"] / v["wall_per_item"]
                for k, v in PILOT.items() if k.endswith("|low") and pilot(*k.split("|")[:3], "medium")]
    base = CV.p2x_base()
    fams = {f for (f, c, m) in base}
    mf, wf = {}, {}
    for cond in "AB":
        common = [f for f in fams if all((f, cond, m) in base for m in CV.FULL_MODELS)]
        o5 = sum(base[(f, cond, CV.O5)]["usd"] for f in common)
        o5w = sum(base[(f, cond, CV.O5)]["wall"] for f in common)
        for m in CV.FULL_MODELS:
            mf[(m, cond)] = sum(base[(f, cond, m)]["usd"] for f in common) / o5
            wf[(m, cond)] = sum(base[(f, cond, m)]["wall"] for f in common) / o5w
    return dict(effort_med_over_low=gmean(eff), n_eff=len(eff), wall_med_over_low=gmean(wall_eff),
                B_over_A_measured=gmean(bva), B_over_A=max(1.0, gmean(bva)), n_bva=len(bva), model=mf, model_wall=wf)


def unit(fam, cfg, cond, F):
    """(usd, wall) per item for O5 at medium, condition cond."""
    src = NEAREST.get((fam, cfg), (fam, cfg))
    for eff, scale, wscale in (("medium", 1.0, 1.0), ("low", F["effort_med_over_low"], F["wall_med_over_low"])):
        p = pilot(src[0], src[1], cond, eff)
        if p:
            return p["usd_per_item"] * scale, p["wall_per_item"] * wscale, "pilot %s/%s %s %s" % (src + (cond, eff))
        p = pilot(src[0], src[1], "A", eff)
        if p and cond == "B":
            return (p["usd_per_item"] * scale * F["B_over_A"], p["wall_per_item"] * wscale * 2.0,
                    "pilot %s/%s A %s x B/A" % (src + (eff,)))
    return None


def build(stage, F, cells=None):
    rows = []
    for c in (cells if cells is not None else CA.CAMPAIGNS[stage]["cells"]):
        fam, cfg = c["family"], c["cfg"]
        probe = PROBE_CONFIGS[fam][cfg]["probe"]
        for cond in c["conds"]:
            for m in c["models"]:
                model = CA.MODELS[m]
                for eff in c["efforts"]:
                    ef = {"medium": 1.0, "low": 1 / F["effort_med_over_low"], "high": HIGH_OVER_MEDIUM}[eff]
                    if fam == "hf" and probe == "full":      # P2e campaign inside the V3 sandbox
                        hp = [v for k, v in PILOT.items() if k.startswith("hf|")]
                        meas = sum(v["usd_per_item"] for v in hp) / len(hp) * F["effort_med_over_low"] * \
                            F["model"][(model, cond)]
                        p2e = CV.HF_COST[cond][model] * (1.0 if "K1" in cfg else 1.5)
                        usd = max(meas, p2e) * ef
                        wall = sum(v["wall_per_item"] for v in hp) / len(hp) * F["wall_med_over_low"] * \
                            F["model_wall"][(model, cond)] * ef
                        src = "max(measured HF pilots scaled %.3f, P2e estimate %.3f)" % (meas, p2e)
                    elif fam == "hf" and unit(fam, cfg, cond, F) is None:
                        usd = CV.HF_COST[cond][model] * (0.5 if probe == "knowledge" else 0.8) * ef
                        wall, src = CV.HF_WALL[cond] * 0.8 * ef, "P2e estimate x probe factor"
                    else:
                        u = unit(fam, cfg, cond, F)
                        if u is None:
                            raise SystemExit("no pilot basis for %s/%s %s" % (fam, cfg, cond))
                        usd = u[0] * F["model"][(model, cond)] * ef
                        wall = u[1] * F["model_wall"][(model, cond)] * ef
                        src = u[2]
                    rows.append(dict(family=fam, cfg=cfg, probe=probe, cond=cond, model=m, effort=eff, n=c["n"],
                                     usd=usd * c["n"], wall_h=wall * c["n"] / 3600, basis=src))
    return rows


def summarise(rows):
    tot = sum(r["usd"] for r in rows)
    wall = sum(r["wall_h"] for r in rows)
    by = lambda k: {v: round(sum(r["usd"] for r in rows if r[k] == v), 1) for v in sorted({r[k] for r in rows})}  # noqa
    return dict(usd=round(tot, 1), subject_h=round(wall, 1), elapsed_h=round(wall / CV.CONCURRENCY * 1.1, 1),
                items=sum(r["n"] for r in rows), by_probe=by("probe"), by_model=by("model"), by_family=by("family"))


def main():
    F = factors()
    out = {"factors": {k: (v if not isinstance(v, dict) else {"%s|%s" % kk: round(vv, 3) for kk, vv in v.items()})
                       for k, v in F.items()}, "pilot_costs": PILOT}
    for st in CA.CAMPAIGNS:
        rows = build(st, F)
        out[st] = summarise(rows)
        out[st + "_rows"] = rows
    ext_rows = out["full-extension_rows"]
    is_hfp = lambda r: r["family"] == "hf" and r["probe"] != "full"  # noqa: E731
    is_bsg = lambda r: r["family"] == "bs" and r["cfg"] in ("full_fresh", "full_human", "knowledge_public")  # noqa
    out["hf_probes"] = summarise([r for r in ext_rows if is_hfp(r)])
    out["bs_games_public"] = summarise([r for r in ext_rows if is_bsg(r)])
    out["full_extension_excl_hf_probes_bs_games"] = summarise([r for r in ext_rows if not is_hfp(r) and not is_bsg(r)])
    out["caps"] = {"core_stage": CA.STAGE_CAP_USD["core"], "total": CA.TOTAL_CAP_USD}
    core, ext = out["core"], out["full-extension"]
    out["full_total"] = {"usd": round(core["usd"] + ext["usd"], 1), "subject_h": round(core["subject_h"] + ext["subject_h"], 1),
                         "elapsed_h": round(core["elapsed_h"] + ext["elapsed_h"], 1), "items": core["items"] + ext["items"]}
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "out", "cost_v3_measured.json"), "w"), indent=1)
    print("factors:", json.dumps(out["factors"], indent=0)[:800])
    json.dump(out, open(os.path.join(HERE, "out", "cost_v3_measured.json"), "w"), indent=1)
    for k in ("core", "full_extension_excl_hf_probes_bs_games", "hf_probes", "bs_games_public", "full-extension",
              "full_total", "caps"):
        print(k, json.dumps(out[k]))


if __name__ == "__main__":
    main()
