"""Validation of the XFOIL 6.99 build/protocol against published data. Writes validation/VALIDATION.md + json.

References (transcribed by hand; see validation/refs/):
 [L] C.L. Ladson, NASA TM-4074 (1988), NACA 0012, Langley LTPT, M = 0.15, FREE transition, Table I
     (R = 2.00e6 and R = 3.94e6 blocks).
 [A] Abbott & von Doenhoff, Theory of Wing Sections (1959) summary data for NACA 2412, smooth, R = 9e6,
     as tabulated in Roskam/"Table 3.1 Experimental low speed NACA airfoil data" (alpha_L0 = -2.0 deg,
     cm_c/4 = -0.047, a0 = 0.105 /deg, clmax = 1.68); Anderson, Aircraft Performance & Design, sec 2.6:
     NACA 2412 cd_min = 0.006 at R = 8.9e6.
 [T] Thin-airfoil theory (exact for the NACA 4-digit mean line): a0 = 2*pi /rad = 0.1097 /deg;
     alpha_L0 and cm_c/4 by quadrature of the camber-line slope.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim  # noqa: E402

VDIR = os.path.join(HERE, "validation")

LADSON = {  # R: [(alpha, cl, cd)]
    2.00e6: [(-4.25, -0.4300, 0.00730), (1.85, 0.1940, 0.00620), (4.25, 0.4450, 0.00670),
             (6.05, 0.6250, 0.00870), (8.15, 0.8550, 0.01270), (10.15, 1.0450, 0.01350),
             (12.10, 1.2180, 0.01640)],
    3.94e6: [(-4.06, -0.4019, 0.00701), (-0.04, -0.0033, 0.00659), (3.96, 0.4203, 0.00631),
             (6.00, 0.6360, 0.00712), (8.17, 0.8657, 0.00985), (10.02, 1.0629, 0.00934),
             (11.07, 1.1622, 0.01069), (12.08, 1.2489, 0.01289)],
}


def thin_airfoil(m, p):
    """alpha_L0 (deg) and cm_c/4 from thin-airfoil theory for NACA 4-digit mean line."""
    th = np.linspace(0, np.pi, 200001)
    x = 0.5 * (1 - np.cos(th))
    dz = np.where(x < p, 2 * m / p ** 2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x))
    a0 = -np.trapezoid(dz * (np.cos(th) - 1), th) / np.pi  # alpha_L0 (rad)
    A1 = 2 / np.pi * np.trapezoid(dz * np.cos(th), th)
    A2 = 2 / np.pi * np.trapezoid(dz * np.cos(2 * th), th)
    return np.degrees(a0), np.pi / 4 * (A2 - A1)


def run_polar(code, re, nc, mach, alphas):
    """Ad-hoc polar at arbitrary alphas (same XFOIL settings, given Mach)."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as wd:
        cmds = ["PLOP", "G F", "", f"NACA {code}", "PANE", "OPER", f"VISC {re:.6g}", f"MACH {mach}",
                "VPAR", f"N {nc}", "", "ITER 200", "PACC", "p.txt", ""]
        pos = sorted(a for a in alphas if a >= 0)
        neg = sorted((a for a in alphas if a < 0), reverse=True)
        for a in pos:
            cmds.append(f"ALFA {a}")
        cmds.append("INIT")
        for a in neg:
            cmds.append(f"ALFA {a}")
        cmds += ["PACC", "", "QUIT"]
        subprocess.run([sim.XFOIL], input="\n".join(cmds) + "\n", text=True, cwd=wd,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
        out = {}
        started = False
        for line in open(os.path.join(wd, "p.txt")):
            if line.strip().startswith("---"):
                started = True
                continue
            f = line.split()
            if started and len(f) >= 5:
                out[round(float(f[0]), 2)] = tuple(map(float, f[1:5]))
        return out  # alpha -> (cl, cd, cdp, cm)


def linfit(pol, lo, hi):
    a = np.array([k for k in sorted(pol) if lo <= k <= hi])
    cl = np.array([pol[k][0] for k in a])
    cm = np.array([pol[k][3] for k in a])
    s, i = np.polyfit(a, cl, 1)
    return s, -i / s, float(np.mean(cm))


def main():
    os.makedirs(VDIR, exist_ok=True)
    res = {"ladson_0012": {}, "naca2412": {}, "thin_airfoil": {}}
    lines = ["# Validation of the simulator (XFOIL 6.99, this build) against published data\n"]
    # --- NACA 0012 vs Ladson (M = 0.15, free transition, low-turbulence tunnel -> Ncrit 9) ---
    lines.append("## NACA 0012 vs Ladson NASA TM-4074 (M = 0.15, free transition), XFOIL Ncrit = 9, Mach 0.15\n")
    lines.append("| R | alpha | Cl exp | Cl XFOIL | dCl | Cd exp | Cd XFOIL | dCd/Cd |\n|---|---|---|---|---|---|---|---|")
    allcl, allcd = [], []
    for R, pts in LADSON.items():
        pol = run_polar("0012", R, 9, 0.15, [a for a, _, _ in pts])
        rows = []
        for a, cl, cd in pts:
            v = pol.get(round(a, 2))
            if v is None:
                lines.append(f"| {R:.2e} | {a} | {cl} | NC | | {cd} | NC | |")
                continue
            dcl, rcd = v[0] - cl, (v[1] - cd) / cd
            allcl.append(dcl)
            allcd.append(rcd)
            rows.append({"alpha": a, "cl_exp": cl, "cl_xf": v[0], "cd_exp": cd, "cd_xf": v[1]})
            lines.append(f"| {R:.2e} | {a:.2f} | {cl:.4f} | {v[0]:.4f} | {dcl:+.4f} | {cd:.5f} | {v[1]:.5f} | {100 * rcd:+.1f}% |")
        res["ladson_0012"][f"{R:.3g}"] = rows
        # lift slope from points with |alpha| <= 8.2
        a = np.array([r["alpha"] for r in rows if abs(r["alpha"]) <= 8.2])
        ce = np.array([r["cl_exp"] for r in rows if abs(r["alpha"]) <= 8.2])
        cx = np.array([r["cl_xf"] for r in rows if abs(r["alpha"]) <= 8.2])
        se, sx = np.polyfit(a, ce, 1)[0], np.polyfit(a, cx, 1)[0]
        res["ladson_0012"][f"slope_{R:.3g}"] = {"exp": se, "xfoil": sx}
        lines.append(f"| {R:.2e} | slope (|a|<=8.2) | {se:.4f}/deg | {sx:.4f}/deg | {sx - se:+.4f} ({100 * (sx - se) / se:+.1f}%) | | | |")
    s = {"rms_dCl": float(np.sqrt(np.mean(np.square(allcl)))), "max_abs_dCl": float(np.max(np.abs(allcl))),
         "mean_abs_rel_dCd": float(np.mean(np.abs(allcd))), "max_abs_rel_dCd": float(np.max(np.abs(allcd)))}
    res["ladson_0012"]["summary"] = s
    lines.append(f"\nSummary 0012: RMS dCl = {s['rms_dCl']:.3f}, max |dCl| = {s['max_abs_dCl']:.3f}; "
                 f"mean |dCd|/Cd = {100 * s['mean_abs_rel_dCd']:.1f}%, max = {100 * s['max_abs_rel_dCd']:.1f}%\n")
    # --- NACA 2412 vs Abbott & von Doenhoff summary (R = 9e6) ---
    lines.append("## NACA 2412 vs Abbott & von Doenhoff summary (smooth, R = 9e6), XFOIL Ncrit 9, Mach 0\n")
    al = [round(x, 2) for x in np.arange(-4, 8.01, 0.5)]
    pol = run_polar("2412", 9e6, 9, 0.0, al)
    sl, a0, cm = linfit(pol, -4, 6)
    cdmin = min(v[1] for v in pol.values())
    ref = {"alpha_L0": -2.0, "cm": -0.047, "slope": 0.105, "cdmin": 0.006}
    xf = {"alpha_L0": a0, "cm": cm, "slope": sl, "cdmin": cdmin}
    res["naca2412"] = {"ref": ref, "xfoil": xf}
    lines.append("| quantity | published | XFOIL | error |\n|---|---|---|---|")
    lines.append(f"| alpha_L0 (deg) | -2.0 | {a0:.2f} | {a0 + 2.0:+.2f} deg |")
    lines.append(f"| cm_c/4 (mean, -4..6 deg) | -0.047 | {cm:.4f} | {cm + 0.047:+.4f} |")
    lines.append(f"| lift slope (/deg, -4..6) | 0.105 | {sl:.4f} | {100 * (sl - 0.105) / 0.105:+.1f}% |")
    lines.append(f"| cd_min | 0.006 | {cdmin:.5f} | {100 * (cdmin - 0.006) / 0.006:+.1f}% |\n")
    # Re = 1e6 (centre of the game's Re range) for context
    for code in ("0012", "2412", "4412"):
        pol = run_polar(code, 1e6, 9, 0.0, [round(x, 2) for x in np.arange(-4, 8.01, 0.5)])
        sl, a0, cm = linfit(pol, -4, 6)
        m, p = int(code[0]) / 100, int(code[1]) / 10
        ta, tc = thin_airfoil(m, p) if m else (0.0, 0.0)
        cdmin = min(v[1] for v in pol.values())
        res["thin_airfoil"][code] = {"xfoil_Re1e6": {"slope": sl, "alpha_L0": a0, "cm": cm, "cdmin": cdmin},
                                     "theory": {"slope": 0.1097, "alpha_L0": ta, "cm": tc}}
    lines.append("## Re = 1e6, Ncrit 9, Mach 0 (game conditions) vs thin-airfoil theory [T]\n")
    lines.append("| airfoil | slope XFOIL | slope TAT | alpha_L0 XFOIL | alpha_L0 TAT | cm XFOIL | cm TAT | cd_min XFOIL |\n|---|---|---|---|---|---|---|---|")
    for code, d in res["thin_airfoil"].items():
        x, t = d["xfoil_Re1e6"], d["theory"]
        lines.append(f"| {code} | {x['slope']:.4f} | {t['slope']:.4f} | {x['alpha_L0']:.2f} | {t['alpha_L0']:.2f} | "
                     f"{x['cm']:.4f} | {t['cm']:.4f} | {x['cdmin']:.5f} |")
    lines.append("\n(Viscous decambering lowers |alpha_L0| and |cm| below thin-airfoil values; thickness raises the "
                 "inviscid slope above 2*pi while the boundary layer lowers it — expected behaviour.)\n")
    json.dump(res, open(os.path.join(VDIR, "validation.json"), "w"), indent=1)
    open(os.path.join(VDIR, "VALIDATION_TABLES.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
