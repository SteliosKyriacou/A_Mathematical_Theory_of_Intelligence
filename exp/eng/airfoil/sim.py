"""XFOIL 6.99 wrapper (headless) for the airfoil hidden-world family.

Simulator: MIT XFOIL 6.99 (M. Drela), built from the official source tarball with gfortran
(double precision, -fdefault-real-8), binary at bin/xfoil. Viscous mode, Mach 0, e^N transition
with amplification ratio Ncrit, free transition, NACA 4-digit geometry generated internally by XFOIL
("NACA mptt"), repanelled with XFOIL defaults (PANE, 160 panels), ITER 150.

Polar protocol for one (shape, Re, Ncrit) — fully deterministic, fixed command sequence:
  sweep A: alpha = 0, +0.25, ..., +13   (boundary layer carried point to point), ITER 150
  sweep B: INIT (fresh BL), alpha = -0.25, -0.5, ..., -5
  fallback: a grid alpha still unconverged gets ONE retry if a converged grid alpha lies within 0.5 deg of it
            on the side nearer zero: fresh XFOIL process, start at that converged alpha, approach in
            0.05 deg steps, ITER 300.
  Points still unconverged are recorded as NaN = "no convergence" (treated as FAILURE for designs and
  reported as the NC symbol for experiments).
"""
import os
import subprocess
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
XFOIL = os.path.join(HERE, "bin", "xfoil")
ALPHA_GRID = np.round(np.arange(-5.0, 13.0 + 1e-9, 0.25), 2)  # true angle grid (deg), 73 points
TIMEOUT = 600


def naca_code(m, p, t):
    """m: max camber % (int 0..9), p: position in tenths (int), t: thickness % (int)."""
    if m == 0:
        p = 0
    return f"{m:d}{p:d}{t:02d}"


class XfoilError(RuntimeError):
    """XFOIL terminated abnormally (e.g. a binary built without -std=legacy aborts when it appends to a
    PACC polar file: 'Sequential READ or WRITE not allowed after EOF marker').  Raised instead of silently
    reporting 'not converged' (round-2 review R2 M1)."""


def _run(cmds, workdir, timeout=TIMEOUT):
    if not os.path.exists(XFOIL):
        raise XfoilError(f"XFOIL binary not found at {XFOIL}; run build_xfoil.sh")
    try:
        p = subprocess.run([XFOIL], input="\n".join(cmds) + "\n", text=True, cwd=workdir,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False
    if p.returncode != 0:
        raise XfoilError(f"XFOIL exited with status {p.returncode}: {p.stderr.strip()[-400:]}")
    return True


def _parse_polar(path):
    out = {}
    if not os.path.exists(path):
        return out
    started = False
    for line in open(path):
        if line.strip().startswith("------"):
            started = True
            continue
        if not started:
            continue
        f = line.split()
        if len(f) < 7:
            continue
        try:
            a, cl, cd, cdp, cm, xt, xb = map(float, f[:7])
        except ValueError:
            continue
        out[round(round(a / 0.05) * 0.05, 2)] = (cl, cd, cm, xt, xb)
    return out


def _header(code, re, ncrit, iters):
    return ["PLOP", "G F", "", f"NACA {code}", "PANE", "OPER", f"VISC {re:.6g}", "MACH 0",
            "VPAR", f"N {ncrit:g}", "", f"ITER {iters}"]


def polar(code, re, ncrit, inviscid=False, alphas=ALPHA_GRID, retry=True):
    """Returns dict alpha -> (cl, cd, cm, xtr_top, xtr_bot) on the given alpha grid (missing = no conv)."""
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as wd:
        if inviscid:
            cmds = ["PLOP", "G F", "", f"NACA {code}", "PANE", "OPER", "PACC", "p.txt", "",
                    f"ASEQ {alphas.min()} {alphas.max()} 0.25", "PACC", "", "QUIT"]
            _run(cmds, wd)
            return _parse_polar(os.path.join(wd, "p.txt"))
        amax, amin = float(alphas.max()), float(alphas.min())
        cmds = _header(code, re, ncrit, 150) + [
            "PACC", "pa.txt", "", "ALFA 0", f"ASEQ 0.25 {amax} 0.25", "PACC",
            "INIT", "PACC", "pb.txt", "", f"ASEQ -0.25 {amin} -0.25", "PACC", "", "QUIT"]
        _run(cmds, wd)
        res = {**_parse_polar(os.path.join(wd, "pa.txt")), **_parse_polar(os.path.join(wd, "pb.txt"))}
        res = {a: v for a, v in res.items() if a in set(alphas.tolist())}
        if retry:
            missing = [float(a) for a in alphas if float(a) not in res]
            conv = sorted(res)
            for a in missing:
                # nearest converged grid alpha on the side nearer zero (else nearest overall)
                side = [c for c in conv if abs(c) < abs(a) and c * a >= 0 and abs(c - a) <= 0.5 + 1e-9]
                if not side:
                    continue
                start = min(side, key=lambda c: (abs(c - a), c))
                step = 0.05 if a > start else -0.05
                fn = f"r{len(res)}.txt"
                cmds = _header(code, re, ncrit, 300) + [
                    f"ALFA {start}", "PACC", fn, "", f"ASEQ {start + step:.2f} {a:.2f} {step:.2f}",
                    "PACC", "", "QUIT"]
                _run(cmds, wd)
                r = _parse_polar(os.path.join(wd, fn))
                if round(a, 2) in r:
                    res[round(a, 2)] = r[round(a, 2)]
        return res


if __name__ == "__main__":
    import sys
    import time
    t0 = time.time()
    code = sys.argv[1] if len(sys.argv) > 1 else "2412"
    re = float(sys.argv[2]) if len(sys.argv) > 2 else 1e6
    nc = float(sys.argv[3]) if len(sys.argv) > 3 else 9
    r = polar(code, re, nc)
    print(f"{code} Re={re:g} N={nc}: {len(r)}/{len(ALPHA_GRID)} converged in {time.time() - t0:.1f}s")
    for a in sorted(r)[::8]:
        print(a, r[a])
