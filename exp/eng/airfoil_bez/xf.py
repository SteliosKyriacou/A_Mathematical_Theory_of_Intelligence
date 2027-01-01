"""XFOIL 6.99 driver for Bezier airfoils (binary of the P2 build, ../airfoil/bin/xfoil; build_xfoil.sh there).

THE SIMULATOR (canonical point evaluation; defines every number the referee returns or grades):
  evaluate(shape, Re, Ncrit, Mach, a) with a = the true angle of attack (deg):
    geometry  : bez.write_dat (241 cosine-spaced points) -> LOAD -> PPAR N 160 (XFOIL's default paneling) ;
    flow      : OPER, VISC Re, MACH M (Karman-Tsien compressibility correction), VPAR N Ncrit, free transition;
    pass 1    : ITER 100; ALFA 0, then ASEQ through the multiples of 0.25 deg strictly between 0 and a (sign of a),
                then ALFA a  (boundary layer carried from point to point; for a on the 0.25 grid this is the ASEQ
                0.25 .. a sweep);
    pass 2    : if a is not converged: fresh XFOIL process, ITER 300, the same path with 0.125-deg steps;
    pass 3    : if still not converged: as pass 2 with 240 panels (panel refinement);
    otherwise : NOT CONVERGED (a design graded there fails; an experiment returns the symbol NC).
  Returns cl, cd, cdp, cm (c/4), xtr_top, xtr_bot (transition x/c; 1 = laminar to the TE), pass index, CPU seconds.
  The path from 0 makes the result a deterministic function of (shape, flow, a), independent of call history.
polar_grid(shape, flow, grid) computes the SAME numbers for all grid angles (multiples of 0.25) with one process per
  sweep direction (+ pass-2/3 sweeps only when needed); live_check.py verifies identity with evaluate().
CPU accounting: user+system seconds of the XFOIL children (os.wait4 rusage), exact per call and thread-safe.
"""
import math
import os
import subprocess
import tempfile
import time

import numpy as np

import bez

HERE = os.path.dirname(os.path.abspath(__file__))
XFOIL = os.environ.get("MTI_XFOIL", os.path.join(os.path.dirname(HERE), "airfoil", "bin", "xfoil"))
TIMEOUT = float(os.environ.get("MTI_XFOIL_TIMEOUT", "300"))   # wall-clock s per XFOIL run; raise on an overloaded host
PASSES = [(160, 100, 0.25), (160, 300, 0.125), (240, 300, 0.125)]   # (panels, ITER, step)
TMP = os.environ.get("TMPDIR")


class XfoilError(RuntimeError):
    pass


def _run(cmds, wd, timeout=TIMEOUT):
    """Run XFOIL with the command list; returns (ok, cpu_s)."""
    if not os.path.exists(XFOIL):
        raise XfoilError(f"XFOIL binary not found at {XFOIL}")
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
    cpu = ru.ru_utime + ru.ru_stime
    rc = os.waitstatus_to_exitcode(status)
    if rc != 0:
        errf.seek(0)
        raise XfoilError(f"XFOIL exited with status {rc}: {errf.read()[-300:]!r}")
    return True, cpu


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


def _header(datfile, re, ncrit, mach, npan, iters):
    return ["PLOP", "G F", "", f"LOAD {datfile}", "PPAR", f"N {npan}", "", "", "OPER", f"VISC {re:.6g}",
            f"MACH {mach:g}", "VPAR", f"N {ncrit:g}", "", f"ITER {iters}"]


def path_to(a, step):
    """Angles visited before a: multiples of step strictly between 0 and a (in order), starting at 0."""
    n = int(math.floor(abs(a) / step + 1e-9))
    sg = 1 if a >= 0 else -1
    pts = [0.0] + [sg * k * step for k in range(1, n + 1)]
    pts = [x for x in pts if abs(x) < abs(a) - 1e-9]
    return pts + [a]


def _cmds_path(pts, pf):
    """XFOIL commands visiting pts (pts[0] = 0, pts[-1] = target); only the target is accumulated in polar file pf."""
    if len(pts) == 1:
        return ["PACC", pf, "", "ALFA 0", "PACC"]
    c = ["ALFA 0"]
    mid = pts[1:-1]
    if mid:
        st = mid[0]
        c.append(f"ASEQ {mid[0]:.4f} {mid[-1]:.4f} {st:.4f}")
    return c + ["PACC", pf, "", f"ALFA {pts[-1]:.6f}", "PACC"]


def evaluate(p, re, ncrit, mach, a, extra=None, wd=None):
    """Canonical point evaluation.  Returns dict (converged, cl, cd, cdp, cm, xtr_top, xtr_bot, pass, cpu_s, runs).
    extra: list of XFOIL OPER commands executed after the final point of the successful pass (e.g. CPWR / DUMP);
    files are written in wd (required if extra)."""
    cpu, runs = 0.0, 0
    own = wd is None
    tmp = tempfile.TemporaryDirectory(dir=TMP) if own else None
    wd = tmp.name if own else wd
    try:
        bez.write_dat(p, os.path.join(wd, "af.dat"))
        for k, (npan, iters, step) in enumerate(PASSES):
            pts = path_to(a, step)
            pf = f"p{k}.txt"
            if os.path.exists(os.path.join(wd, pf)):
                os.remove(os.path.join(wd, pf))
            cm = _header("af.dat", re, ncrit, mach, npan, iters) + _cmds_path(pts, pf) + list(extra or [])
            ok, c = _run(cm + ["", "QUIT"], wd)
            cpu += c
            runs += 1
            r = parse_polar(os.path.join(wd, pf))
            key = round(a, 3)
            hit = r.get(key)
            if hit is None and r:   # XFOIL prints alpha with 3 decimals
                kk = min(r, key=lambda z: abs(z - a))
                if abs(kk - a) < 6e-4:
                    hit = r[kk]
            if hit is not None and all(math.isfinite(v) for v in hit):
                cl, cd, cdp, cmm, xt, xb = hit
                return {"converged": True, "cl": cl, "cd": cd, "cdp": cdp, "cm": cmm, "xtr_top": xt, "xtr_bot": xb,
                        "pass": k + 1, "cpu_s": cpu, "runs": runs}
        return {"converged": False, "pass": None, "cpu_s": cpu, "runs": runs}
    finally:
        if own:
            tmp.cleanup()


def _sweep(wd, p, re, ncrit, mach, npan, iters, step, amax, sign, fn):
    """One process: ALFA 0 then ASEQ sign*step .. sign*amax.  Returns (dict angle->tuple, cpu)."""
    cm = _header("af.dat", re, ncrit, mach, npan, iters) + ["PACC", fn, "", "ALFA 0"]
    if amax > 0:
        cm.append(f"ASEQ {sign * step:.4f} {sign * amax:.4f} {sign * step:.4f}")
    ok, cpu = _run(cm + ["PACC", "", "QUIT"], wd)
    return parse_polar(os.path.join(wd, fn)), cpu


def polar_grid(p, re, ncrit, mach, grid):
    """All grid angles (multiples of 0.25, may include negatives) with the canonical protocol.
    Returns ({angle: (cl, cd, cdp, cm, xt, xb, pass)}, cpu_s)."""
    grid = sorted(set(round(float(g), 3) for g in grid))
    res, cpu = {}, 0.0
    with tempfile.TemporaryDirectory(dir=TMP) as wd:
        bez.write_dat(p, os.path.join(wd, "af.dat"))
        for sign in (1, -1):
            side = [g for g in grid if (g > 0 if sign > 0 else g < 0)] + ([0.0] if sign > 0 and 0.0 in grid else [])
            if not side:
                continue
            todo = set(side)
            for k, (npan, iters, step) in enumerate(PASSES):
                if not todo:
                    break
                amax = max(abs(g) for g in todo)
                r, c = _sweep(wd, p, re, ncrit, mach, npan, iters, step, amax, sign, f"s{sign}_{k}.txt")
                cpu += c
                for g in list(todo):
                    v = r.get(round(g, 3))
                    if v is not None:
                        res[g] = tuple(v) + (k + 1,)
                        todo.discard(g)
    return res, cpu


GRID = np.round(np.arange(-3.5, 14.5 + 1e-9, 0.25), 2)


def polar_array(p, re, ncrit, mach, grid=GRID):
    r, cpu = polar_grid(p, re, ncrit, mach, grid)
    arr = np.full((7, len(grid)), np.nan)
    for i, g in enumerate(grid):
        v = r.get(round(float(g), 3))
        if v is not None:
            arr[:, i] = v
    return arr, cpu


if __name__ == "__main__":
    ref = bez.REFERENCE
    t0 = time.time()
    arr, cpu = polar_array(ref, 1e6, 7, 0.0)
    print("polar", np.isfinite(arr[0]).sum(), "/", arr.shape[1], f"cpu {cpu:.2f} wall {time.time() - t0:.2f}")
    for a in (0.0, 2.0, 4.0, 4.1, -1.25, 10.0, 13.0):
        t0 = time.time()
        r = evaluate(ref, 1e6, 7, 0.0, a)
        i = np.where(np.isclose(GRID, a))[0]
        print(a, {k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()},
              "grid:", arr[:4, i[0]].round(5).tolist() if len(i) else None, f"wall {time.time() - t0:.2f}")
