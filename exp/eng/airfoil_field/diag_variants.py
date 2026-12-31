import sys
sys.path.insert(0, ".")
import numpy as np, refs2 as R, references as REF, world as W
L = REF.lib()
T = REF.prior_tasks(12)
variants = {"N1 rho1.0 vto.70 da6 st1.5": (1.0, 0.70, 6.0), "N2 rho.95 vto.70 da6 st1.5": (0.95, 0.70, 6.0), "X0 rho.95 vto.65 da4": (0.95, 0.65, 4.0), "V1 rho1.0 vto.65 da4": (1.0, 0.65, 4.0),
            "V2 rho1.0 vto.70 da4": (1.0, 0.70, 4.0), "V3 rho.95 vto.70 da5": (0.95, 0.70, 5.0),
            "V4 rho1.0 vto.70 da5": (1.0, 0.70, 5.0), "V5 rho1.0 vto.75 da4": (1.0, 0.75, 4.0)}
for name, (rho, fr, da) in list(variants.items())[:2]:
    s0s, feas = [], []
    for k, v in T.items():
        sp = dict(v["spec"], rho_d=rho, v_to=round(fr * v["spec"]["v_nom"], 3), da_to=da, da_stall=1.5)
        TT = R.Task(L, sp, M=1000, seed=2)
        s = TT.success_tensor()
        s0s.append(TT.best()[2])
        feas.append(s.any((0, 1)).mean())
    print(name, "s0 mean %.3f" % np.mean(s0s), "max %.3f" % np.max(s0s), "known-world lib-feasible %.3f" % np.mean(feas),
          flush=True)
