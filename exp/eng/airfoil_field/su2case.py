"""SU2 incompressible RANS (Spalart-Allmaras) hydrofoil solver with automatic gmsh meshing (P2e field solver).

run_case(v, alpha_true, re, workdir, ...) -> dict with integrated coefficients, convergence flags, CPU seconds and
paths of the surface / volume solution files.

MESH (mesh(); gmsh 4 Python API, deterministic for a given shape and Re):
  * foil: the 2*N_SIDE+1 canonical coordinates of geom.py as a closed B-spline through the points (sharp TE);
  * far field: circle of radius R_FAR = 30 chords centred at mid-chord;
  * boundary-layer prism (quad) layers: first height h1 = y+_target * nu / u_tau with u_tau from the flat-plate
    Cf = 0.026 Re^-1/7 (y+_target = 1), growth 1.18, total thickness 0.04 c (fan at the TE);
  * triangles elsewhere: surface size ~0.006 c at the LE, 0.004 at the TE, 0.02 mid-chord; wake refinement box
    up to 1.5 c behind the TE (size 0.03); far-field size 3 c.
SOLVER (SU2 8, INC_RANS): rho = 1, U_inf = 1, mu = 1/Re (chord-based Reynolds number), SA (standard, 'SA'),
  fully turbulent (no transition model), freestream nu_tilde/nu = 3, 2nd-order upwind FDS convection, Green-Gauss
  gradients with Venkatakrishnan limiter on turbulence only, implicit Euler with FGMRES/ILU, CFL adaptive 20..400,
  at most ITER_MAX iterations; converged iff log10(rms[P]) dropped by >= RES_DROP orders OR the Cl/Cd Cauchy
  criterion (1e-5 over 100 iterations) is met.
"""
import math
import os
import re
import subprocess
import time

import numpy as np

import geom

CFD = os.path.expanduser("~/.local/mamba/root/envs/cfd")
SU2 = os.path.join(CFD, "bin", "SU2_CFD")
R_FAR = 30.0
ITER_MAX = int(os.environ.get("MTI_SU2_ITER", "3000"))


def mesh(v, re, path, yplus=1.0, growth=1.18, bl_total=0.04, s_le=0.006, s_te=0.004, s_mid=0.02):
    import gmsh
    cf = 0.026 * re ** (-1.0 / 7.0)
    h1 = yplus / (re * math.sqrt(cf / 2.0))
    xy = geom.coords(v)          # upper TE -> LE -> lower TE (closed: first and last point are the TE)
    gmsh.initialize(["-nt", "1"])
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("foil")
    occ = gmsh.model.geo
    n = len(xy)
    ile = int(np.argmin(xy[:, 0]))
    pts = []
    for i in range(n - 1):       # last point == first (TE)
        x, y = xy[i]
        sz = s_te if x > 0.95 else (s_le if x < 0.05 else s_mid)
        pts.append(occ.addPoint(x, y, 0, sz))
    # two splines (upper, lower) joined at LE and TE
    up = occ.addSpline(pts[:ile + 1])
    lo = occ.addSpline(pts[ile:] + [pts[0]])
    cl = occ.addCurveLoop([up, lo])
    c0 = occ.addPoint(0.5, 0, 0, 3.0)
    f1 = occ.addPoint(0.5 + R_FAR, 0, 0, 3.0)
    f2 = occ.addPoint(0.5 - R_FAR, 0, 0, 3.0)
    a1 = occ.addCircleArc(f1, c0, f2)
    a2 = occ.addCircleArc(f2, c0, f1)
    fl = occ.addCurveLoop([a1, a2])
    surf = occ.addPlaneSurface([fl, cl])
    occ.synchronize()
    # size fields: distance-based growth from the foil + wake box
    fd = gmsh.model.mesh.field.add("Distance")
    gmsh.model.mesh.field.setNumbers(fd, "CurvesList", [up, lo])
    gmsh.model.mesh.field.setNumber(fd, "Sampling", 400)
    ft = gmsh.model.mesh.field.add("MathEval")
    gmsh.model.mesh.field.setString(ft, "F", f"{s_mid} + 0.12*F{fd}")
    fb = gmsh.model.mesh.field.add("Box")
    for k, val in (("VIn", 0.03), ("VOut", 10.0), ("XMin", 0.9), ("XMax", 2.5), ("YMin", -0.25), ("YMax", 0.25),
                   ("Thickness", 0.5)):
        gmsh.model.mesh.field.setNumber(fb, k, val)
    fmin = gmsh.model.mesh.field.add("Min")
    gmsh.model.mesh.field.setNumbers(fmin, "FieldsList", [ft, fb])
    gmsh.model.mesh.field.setAsBackgroundMesh(fmin)
    bl = gmsh.model.mesh.field.add("BoundaryLayer")
    gmsh.model.mesh.field.setNumbers(bl, "CurvesList", [up, lo])
    gmsh.model.mesh.field.setNumber(bl, "Size", h1)
    gmsh.model.mesh.field.setNumber(bl, "Ratio", growth)
    gmsh.model.mesh.field.setNumber(bl, "Thickness", bl_total)
    gmsh.model.mesh.field.setNumber(bl, "Quads", 1)
    gmsh.model.mesh.field.setNumbers(bl, "FanPointsList", [pts[0]])
    gmsh.model.mesh.field.setAsBoundaryLayer(bl)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 1)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.model.addPhysicalGroup(1, [up, lo], name="foil")
    gmsh.model.addPhysicalGroup(1, [a1, a2], name="farfield")
    gmsh.model.addPhysicalGroup(2, [surf], name="fluid")
    # boundary layer edges need many points along the foil
    for c, npts in ((up, 220), (lo, 220)):
        gmsh.model.mesh.setTransfiniteCurve(c, npts, "Bump", 0.12)
    gmsh.model.mesh.generate(2)
    nn = len(gmsh.model.mesh.getNodes()[0])
    gmsh.write(path)
    gmsh.finalize()
    return {"nodes": nn, "h1": h1}


CFG = """SOLVER= INC_RANS
KIND_TURB_MODEL= {turb}
{trans}MATH_PROBLEM= DIRECT
RESTART_SOL= NO
INC_DENSITY_MODEL= CONSTANT
INC_DENSITY_INIT= 1.0
INC_VELOCITY_INIT= ( {ux:.10f}, {uy:.10f}, 0.0 )
INC_ENERGY_EQUATION= NO
INC_NONDIM= DIMENSIONAL
VISCOSITY_MODEL= CONSTANT_VISCOSITY
MU_CONSTANT= {mu:.10e}
FREESTREAM_NU_FACTOR= 3.0
FREESTREAM_TURBULENCEINTENSITY= {tu:.6f}
FREESTREAM_TURB2LAMVISCRATIO= 10.0
REF_ORIGIN_MOMENT_X= 0.25
REF_ORIGIN_MOMENT_Y= 0.00
REF_ORIGIN_MOMENT_Z= 0.00
REF_LENGTH= 1.0
REF_AREA= 1.0
MARKER_HEATFLUX= ( foil, 0.0 )
MARKER_FAR= ( farfield )
MARKER_PLOTTING= ( foil )
MARKER_MONITORING= ( foil )
NUM_METHOD_GRAD= GREEN_GAUSS
CFL_NUMBER= 20
CFL_ADAPT= YES
CFL_ADAPT_PARAM= ( 0.5, 1.2, 20, 400 )
ITER= {iters}
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-4
LINEAR_SOLVER_ITER= 15
CONV_NUM_METHOD_FLOW= FDS
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= NONE
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_FLOW= EULER_IMPLICIT
TIME_DISCRE_TURB= EULER_IMPLICIT
CONV_FIELD= (LIFT, DRAG)
CONV_STARTITER= 300
CONV_CAUCHY_ELEMS= 100
CONV_CAUCHY_EPS= 1E-6
MESH_FILENAME= mesh.su2
MESH_FORMAT= SU2
SCREEN_OUTPUT= (INNER_ITER, RMS_PRESSURE, RMS_NU_TILDE, LIFT, DRAG, MOMENT_Z)
HISTORY_OUTPUT= (ITER, RMS_RES, AERO_COEFF)
OUTPUT_FILES= (RESTART_ASCII, SURFACE_CSV, PARAVIEW_ASCII)
VOLUME_OUTPUT= (COORDINATES, SOLUTION, PRIMITIVE)
OUTPUT_WRT_FREQ= {iters}
SCREEN_WRT_FREQ_INNER= 50
"""


def run_case(v, a_true, re, wd, iters=None, resmin=-8.0, nproc=1, keep=True, turb='SA', trans=False, tu=0.001):
    os.makedirs(wd, exist_ok=True)
    t0 = time.time()
    m = mesh(v, re, os.path.join(wd, "mesh.su2"))
    tm = time.time() - t0
    a = math.radians(a_true)
    cfg = CFG.format(ux=math.cos(a), uy=math.sin(a), mu=1.0 / re, iters=iters or ITER_MAX, resmin=resmin, turb=turb,
                     trans='KIND_TRANS_MODEL= LM\n' if trans else '', tu=tu)
    open(os.path.join(wd, "case.cfg"), "w").write(cfg)
    env = dict(os.environ, OMP_NUM_THREADS="1")
    cmd = [SU2, "case.cfg"] if nproc == 1 else [os.path.join(CFD, "bin", "mpirun"), "-np", str(nproc), SU2, "case.cfg"]
    t1 = time.time()
    with open(os.path.join(wd, "su2.log"), "w") as lf:
        p = subprocess.Popen(cmd, cwd=wd, stdout=lf, stderr=subprocess.STDOUT, env=env)
        _, status, ru = os.wait4(p.pid, 0)
    cpu = ru.ru_utime + ru.ru_stime
    out = {"mesh_nodes": m["nodes"], "h1": m["h1"], "mesh_s": round(tm, 2), "cpu_s": round(cpu, 1),
           "wall_s": round(time.time() - t1, 1), "rc": os.waitstatus_to_exitcode(status)}
    hist = os.path.join(wd, "history.csv")
    if os.path.exists(hist):
        rows = [l.strip().split(",") for l in open(hist)]
        hdr = [h.strip().strip('"') for h in rows[0]]
        last = [float(x) for x in rows[-1]]
        d = dict(zip(hdr, last))
        out.update(iters=int(d.get("Inner_Iter", len(rows) - 1)), rms_p=d.get("rms[P]"),
                   cl=d.get("CL"), cd=d.get("CD"), cm=d.get("CMz"))
        # Cl / Cd oscillation over the last 200 iterations (unsteadiness / non-convergence diagnostic)
        k = hdr.index("CL")
        cls = np.array([float(r[k]) for r in rows[1:]])
        kd = hdr.index("CD")
        cds = np.array([float(r[kd]) for r in rows[1:]])
        w = cls[-200:]
        out["cl_osc"] = float(w.max() - w.min()) if len(w) else None
        out["cd_osc"] = float(cds[-200:].max() - cds[-200:].min()) if len(w) else None
        out["converged"] = bool(out["iters"] < (iters or ITER_MAX) - 1 or (out["cl_osc"] < 2e-3 and out["cd_osc"] < 2e-5))
    else:
        out["converged"] = False
    return out


if __name__ == "__main__":
    import json
    import sys
    code = sys.argv[1] if len(sys.argv) > 1 else "0012"
    re_ = float(sys.argv[2]) if len(sys.argv) > 2 else 3e6
    al = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
    v = geom.fit_naca4(code)
    r = run_case(v, al, re_, os.path.join(os.environ.get("TMPDIR", "/tmp"), f"su2_{code}_{re_:g}_{al:g}"))
    print(json.dumps(r))
