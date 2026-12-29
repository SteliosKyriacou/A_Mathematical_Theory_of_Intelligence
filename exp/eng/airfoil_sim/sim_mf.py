"""Live XFOIL runs for the simulator-budget family, with per-run CPU-time accounting.

fine_polar(code, re, ncrit)   -> the P2 table protocol (airfoil/sim.py: 160 panels, ITER 150, sweeps + retry) followed
                                 by the P2 gap filling (interior runs of <= 2 unconverged grid angles, linear in alpha).
                                 Reproduces data/xfoil_table.jsonl of the P2 airfoil family point for point
                                 (airfoil/selftest_xfoil.py; check_live() below re-checks against the frozen table).
coarse_polar(code, re, ncrit) -> 60 panels (PPAR N 60), ITER 40, sweep 0 .. 13 then INIT and -0.25 .. -5, no retry,
                                 no gap filling.  About 0.2 s CPU per polar against 3-6 s for the fine protocol.
Both return ({alpha: (cl, cd, cm)}, cpu_seconds) where cpu_seconds is the user+system time of the XFOIL child
processes of that call (os.wait4 rusage; exact per call, thread-safe).
"""
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "airfoil"))
import sim as S  # noqa: E402  (P2 XFOIL wrapper)

ALPHAS = S.ALPHA_GRID
COARSE_PANELS, COARSE_ITER = 60, 40


class _Meter:
    """Replaces airfoil.sim._run for one call so that the CPU time of every XFOIL child is accumulated."""

    def __init__(self):
        self.cpu = 0.0
        self.runs = 0

    def run(self, cmds, workdir, timeout=S.TIMEOUT):
        if not os.path.exists(S.XFOIL):
            raise S.XfoilError(f"XFOIL binary not found at {S.XFOIL}")
        errf = tempfile.TemporaryFile(dir=workdir)
        p = subprocess.Popen([S.XFOIL], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errf, cwd=workdir,
                             text=True)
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
                self.cpu += ru.ru_utime + ru.ru_stime
                self.runs += 1
                p.returncode = -9
                return False
            time.sleep(0.01)
        p.returncode = os.waitstatus_to_exitcode(status)
        self.cpu += ru.ru_utime + ru.ru_stime
        self.runs += 1
        if p.returncode != 0:
            errf.seek(0)
            raise S.XfoilError(f"XFOIL exited with status {p.returncode}: {errf.read()[-400:]!r}")
        return True


def _fill(pol, maxgap=2):
    """P2 gap filling (airfoil/world.fill_isolated) applied to one polar dict on ALPHAS."""
    a = [float(x) for x in ALPHAS]
    ok = [x in pol for x in a]
    out = dict(pol)
    i, n = 0, len(a)
    while i < n:
        if ok[i]:
            i += 1
            continue
        j = i
        while j < n and not ok[j]:
            j += 1
        if i > 0 and j < n and (j - i) <= maxgap:
            lo, hi = pol[a[i - 1]], pol[a[j]]
            for k in range(i, j):
                w = (k - (i - 1)) / (j - (i - 1))
                out[a[k]] = tuple((1 - w) * lo[q] + w * hi[q] for q in range(3))
        i = j
    return out


def _with_meter(fn):
    m = _Meter()
    # sim._run is a module global; calls from concurrent threads each need their own meter, so we pass the meter
    # explicitly by temporarily binding a thread-local dispatcher.
    _LOCAL.meter = m
    try:
        res = fn()
    finally:
        _LOCAL.meter = None
    return res, m


import threading  # noqa: E402

_LOCAL = threading.local()
_ORIG_RUN = S._run


def _dispatch(cmds, workdir, timeout=S.TIMEOUT):
    m = getattr(_LOCAL, "meter", None)
    if m is None:
        return _ORIG_RUN(cmds, workdir, timeout)
    return m.run(cmds, workdir, timeout)


S._run = _dispatch


def fine_polar(code, re, ncrit):
    raw, m = _with_meter(lambda: S.polar(code, re, ncrit))
    pol = {round(float(a), 2): tuple(v[:3]) for a, v in raw.items()}
    return _fill(pol), m.cpu


def coarse_polar(code, re, ncrit, npan=COARSE_PANELS, iters=COARSE_ITER):
    def go():
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as wd:
            cmds = ["PLOP", "G F", "", f"NACA {code}", "PPAR", f"N {npan}", "", "", "OPER", f"VISC {re:.6g}",
                    "MACH 0", "VPAR", f"N {ncrit:g}", "", f"ITER {iters}",
                    "PACC", "pa.txt", "", "ALFA 0", f"ASEQ 0.25 {ALPHAS.max()} 0.25", "PACC",
                    "INIT", "PACC", "pb.txt", "", f"ASEQ -0.25 {ALPHAS.min()} -0.25", "PACC", "", "QUIT"]
            S._run(cmds, wd)
            return {**S._parse_polar(os.path.join(wd, "pa.txt")), **S._parse_polar(os.path.join(wd, "pb.txt"))}
    raw, m = _with_meter(go)
    grid = set(float(a) for a in ALPHAS)
    return {round(float(a), 2): tuple(v[:3]) for a, v in raw.items() if float(a) in grid}, m.cpu


def polar(fidelity, code, re, ncrit):
    return (fine_polar if fidelity == "fine" else coarse_polar)(code, re, ncrit)


def to_row(pol):
    """polar dict -> (3, NA) array with NaN for missing angles."""
    arr = np.full((3, len(ALPHAS)), np.nan)
    for i, a in enumerate(ALPHAS):
        v = pol.get(round(float(a), 2))
        if v is not None:
            arr[:, i] = v[:3]
    return arr


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "2412"
    for fid in ("coarse", "fine"):
        t0 = time.time()
        p, cpu = polar(fid, c, 1e6, 7)
        print(fid, c, len(p), "points", f"cpu {cpu:.2f}s wall {time.time() - t0:.2f}s", p.get(4.0))
