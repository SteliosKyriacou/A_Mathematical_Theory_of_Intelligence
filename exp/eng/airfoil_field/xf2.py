"""XFOIL 6.99 driver for the 90-coefficient hydrofoil family (P2e): canonical point evaluation WITH full surface,
boundary-layer and wake fields, and polar sweeps for the references.

Same canonical protocol as P2d (exp/eng/airfoil_bez/xf.py), incompressible (water, Mach 0):
  geometry: geom.write_dat (321 cosine-spaced points) -> LOAD -> PPAR N 160; OPER, VISC Re, VPAR N Ncrit (free
  transition, e^N); pass 1 ITER 100: ALFA 0 -> multiples of 0.25 deg towards a -> ALFA a (BL carried);
  pass 2 fresh process ITER 300, 0.125-deg steps; pass 3 = pass 2 with 240 panels; else NOT CONVERGED.
  Deterministic function of (shape, Re, Ncrit, a).
FIELDS (point evaluation with fields=True; written by XFOIL for the converged final point, i.e. the canonical
  solution): CPWR -> Cp at the panel nodes (x, Cp; viscous, upper TE -> LE -> lower TE);
  DUMP -> per node s, x, y, Ue/Vinf, delta*, theta, Cf, H on the foil (same ordering) followed by the wake
  (Cf = 0 there).  Transition locations come from the polar line.
"""
import math
import os
import subprocess
import tempfile
import time

import numpy as np

import geom

HERE = os.path.dirname(os.path.abspath(__file__))
XFOIL = os.environ.get("MTI_XFOIL", os.path.join(os.path.dirname(HERE), "airfoil", "bin", "xfoil"))
TIMEOUT = 300
PASSES = [(160, 100, 0.25), (160, 300, 0.125), (240, 300, 0.125)]
TMP = os.environ.get("TMPDIR")


class XfoilError(RuntimeError):
    pass


def _run(cmds, wd, timeout=TIMEOUT):
    errf = tempfile.TemporaryFile(dir=wd)
    p = subprocess.Popen([XFOIL], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errf, cwd=wd, text=True)
    t0 = time.time()
    try:
        p.stdin.write("\n".join(cmds) + "\n")
        p.stdin.close()
    except BrokenPipeError:
        pass
    while True:
        pid, status, ru = os.wait4(p.pid, os.WNOHANG)
        if pid:
            break
        if time.time() - t0 > timeout:
            p.kill()
            pid, status, ru = os.wait4(p.pid, 0)
            return False, ru.ru_utime + ru.ru_stime
        time.sleep(0.005)
    rc = os.waitstatus_to_exitcode(status)
    if rc != 0:
        errf.seek(0)
        raise XfoilError(f"XFOIL exited with status {rc}: {errf.read()[-300:]!r}")
    return True, ru.ru_utime + ru.ru_stime


def parse_polar(path):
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
        out[round(a, 3)] = (cl, cd, cdp, cm, xt, xb)
    return out


def _header(re, ncrit, npan, iters):
    return ["PLOP", "G F", "", "LOAD af.dat", "PPAR", f"N {npan}", "", "", "OPER", f"VISC {re:.6g}",
            "VPAR", f"N {ncrit:g}", "", f"ITER {iters}"]


def path_to(a, step):
    n = int(math.floor(abs(a) / step + 1e-9))
    sg = 1 if a >= 0 else -1
    pts = [0.0] + [sg * k * step for k in range(1, n + 1)]
    pts = [x for x in pts if abs(x) < abs(a) - 1e-9]
    return pts + [a]


def _cmds_path(pts, pf):
    if len(pts) == 1:
        return ["PACC", pf, "", "ALFA 0", "PACC"]
    c = ["ALFA 0"]
    mid = pts[1:-1]
    if mid:
        c.append(f"ASEQ {mid[0]:.4f} {mid[-1]:.4f} {mid[0]:.4f}")
    return c + ["PACC", pf, "", f"ALFA {pts[-1]:.6f}", "PACC"]


def _table(path):
    rows = []
    for line in open(path):
        if line.lstrip().startswith("#") or not line.strip():
            continue
        try:
            rows.append([float(x) for x in line.split()])
        except ValueError:
            continue
    return rows


def evaluate(v, re, ncrit, a, fields=False):
    """Canonical point evaluation.  Returns dict: converged, cl, cd, cdp, cm, xtr_top, xtr_bot, pass, cpu_s, and with
    fields=True: cp (n,2: x, Cp), bl (n,8: s x y Ue dstar theta Cf H on the foil), wake (m,8), cp_min, x_cp_min."""
    cpu, runs = 0.0, 0
    with tempfile.TemporaryDirectory(dir=TMP) as wd:
        geom.write_dat(v, os.path.join(wd, "af.dat"))
        for k, (npan, iters, step) in enumerate(PASSES):
            pts = path_to(a, step)
            pf = f"p{k}.txt"
            extra = ["CPWR cp.txt", "DUMP bl.txt"] if fields else []
            for f in (pf, "cp.txt", "bl.txt"):
                if os.path.exists(os.path.join(wd, f)):
                    os.remove(os.path.join(wd, f))
            ok, c = _run(_header(re, ncrit, npan, iters) + _cmds_path(pts, pf) + extra + ["", "QUIT"], wd)
            cpu += c
            runs += 1
            r = parse_polar(os.path.join(wd, pf))
            hit = r.get(round(a, 3))
            if hit is None and r:
                kk = min(r, key=lambda z: abs(z - a))
                if abs(kk - a) < 6e-4:
                    hit = r[kk]
            if hit is not None and all(math.isfinite(x) for x in hit):
                cl, cd, cdp, cm, xt, xb = hit
                out = {"converged": True, "cl": cl, "cd": cd, "cdp": cdp, "cm": cm, "xtr_top": xt, "xtr_bot": xb,
                       "pass": k + 1, "cpu_s": cpu, "runs": runs, "npan": npan}
                if fields:
                    cp = np.array(_table(os.path.join(wd, "cp.txt")))[:, :2]
                    bl = np.array([row[:8] for row in _table(os.path.join(wd, "bl.txt"))
                                   if len(row) >= 8] + [row[:6] + [0.0, row[6] if len(row) > 6 else 0.0]
                                                        for row in _table(os.path.join(wd, "bl.txt")) if len(row) < 8])
                    nf = len(cp)
                    out["cp"], out["bl"], out["wake"] = cp, bl[:nf], bl[nf:]
                    out["cp_min"] = float(cp[:, 1].min())
                    out["x_cp_min"] = float(cp[int(np.argmin(cp[:, 1])), 0])
                return out
        return {"converged": False, "pass": None, "cpu_s": cpu, "runs": runs}


def polar(v, re, ncrit, grid):
    """Canonical values at all grid angles (multiples of 0.25 deg), one process per sweep direction + retries.
    Returns ({angle: (cl, cd, cdp, cm, xt, xb, pass, cp_min)}, cpu_s).  cp_min from CPMN after each point."""
    grid = sorted(set(round(float(g), 3) for g in grid))
    res, cpu = {}, 0.0
    with tempfile.TemporaryDirectory(dir=TMP) as wd:
        geom.write_dat(v, os.path.join(wd, "af.dat"))
        for sign in (1, -1):
            side = [g for g in grid if (g > 0 if sign > 0 else g < 0)] + ([0.0] if sign > 0 and 0.0 in grid else [])
            if not side:
                continue
            todo = set(side)
            for k, (npan, iters, step) in enumerate(PASSES):
                if not todo:
                    break
                amax = max(abs(g) for g in todo)
                fn = f"s{sign}_{k}.txt"
                cm = _header(re, ncrit, npan, iters) + ["PACC", fn, "", "ALFA 0"]
                if amax > 0:
                    cm.append(f"ASEQ {sign * step:.4f} {sign * amax:.4f} {sign * step:.4f}")
                ok, c = _run(cm + ["PACC", "", "QUIT"], wd)
                cpu += c
                r = parse_polar(os.path.join(wd, fn))
                for g in list(todo):
                    val = r.get(round(g, 3))
                    if val is not None:
                        res[g] = tuple(val) + (k + 1,)
                        todo.discard(g)
    return res, cpu


def polar_cp(v, re, ncrit, grid, retry_max=None):
    """As polar() but each point is visited with ALFA and followed by CPWR, giving Cp_min per angle.
    Returns ({angle: (cl, cd, cdp, cm, xt, xb, pass, cp_min)}, cpu_s)."""
    grid = sorted(set(round(float(g), 3) for g in grid))
    res, cpu = {}, 0.0
    with tempfile.TemporaryDirectory(dir=TMP) as wd:
        geom.write_dat(v, os.path.join(wd, "af.dat"))
        for sign in (1, -1):
            side = [g for g in grid if (g > 0 if sign > 0 else g < 0)] + ([0.0] if sign > 0 and 0.0 in grid else [])
            if not side:
                continue
            todo = set(side)
            for k, (npan, iters, step) in enumerate(PASSES):
                if k > 0 and retry_max is not None:
                    todo = {g for g in todo if abs(g) <= retry_max}
                if not todo:
                    break
                amax = max(abs(g) for g in todo)
                fn = f"s{sign}_{k}.txt"
                nst = int(round(amax / step))
                angs = [0.0] + [sign * step * i for i in range(1, nst + 1)]
                cm = _header(re, ncrit, npan, iters) + ["PACC", fn, ""]
                for i, a in enumerate(angs):
                    cm += [f"ALFA {a:.4f}"]
                    if round(a, 3) in todo:
                        cm += [f"CPWR c{sign}_{k}_{i}.txt"]
                ok, c = _run(cm + ["PACC", "", "QUIT"], wd)
                cpu += c
                r = parse_polar(os.path.join(wd, fn))
                for i, a in enumerate(angs):
                    g = round(a, 3)
                    if g in todo and r.get(g) is not None:
                        f = os.path.join(wd, f"c{sign}_{k}_{i}.txt")
                        cpm = float(np.array(_table(f))[:, 1].min()) if os.path.exists(f) else float("nan")
                        res[g] = tuple(r[g]) + (k + 1, cpm)
                        todo.discard(g)
    return res, cpu


GRID = np.round(np.arange(-3.0, 14.0 + 1e-9, 0.25), 2)


def polar_array(v, re, ncrit, grid=GRID, retry_max=None):
    r, cpu = polar_cp(v, re, ncrit, grid, retry_max)
    arr = np.full((8, len(grid)), np.nan)
    for i, g in enumerate(grid):
        val = r.get(round(float(g), 3))
        if val is not None:
            arr[:, i] = val
    return arr, cpu


if __name__ == "__main__":
    v = geom.REFERENCE
    for a in (0.0, 2.0, 4.3):
        t0 = time.time()
        r = evaluate(v, 2e6, 6, a, fields=True)
        print(a, {k: (round(x, 5) if isinstance(x, float) else x) for k, x in r.items() if not hasattr(x, "shape")},
              r["cp"].shape, r["bl"].shape, r["wake"].shape, f"wall {time.time() - t0:.2f}")
