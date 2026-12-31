import sys, time
sys.path.insert(0, ".")
import numpy as np, refs2 as R, references as REF, world as W
L = REF.lib()
T = REF.prior_tasks(6)
names = ["lift", "drag", "cav", "trim", "to_lift", "no_stall", "geom"]
for k, v in T.items():
    sp = v["spec"]
    TT = R.Task(L, sp, M=1500, seed=1)
    d = TT.d
    a_true = R.ALPHAS[:, None] + d["delta"][None, :]
    best_all_but = np.zeros(len(names))
    pass_rate = np.zeros(len(names))
    geo_ok_n = 0
    for s in range(L.S):
        g = L.geo[s]
        geo = g["t35"] >= sp["t_spar"] and g["t95"] >= sp["te_min"] and g["r_le"] >= sp["r_le_min"]
        geo_ok_n += geo
        cl, cd, cm, cpm = L.pred(s, TT.logre[None, :], d["ncrit"][None, :], a_true, cols=(0, 1, 3, 7))
        clt, = L.pred(s, TT.logre_to[None, :], d["ncrit"][None, :], a_true + 4, cols=(0,))
        cls, = L.pred(s, TT.logre_to[None, :], d["ncrit"][None, :], a_true + 6, cols=(0,))
        with np.errstate(invalid="ignore"):
            C = [np.abs(cl - d["cl_req"]) <= sp["lift_tol"] * d["cl_req"], cd <= sp["rho_d"] * TT.cd_ref,
                 cpm >= -d["sigma"] / sp["cav_margin"], np.abs(cm) <= sp["cm_max"], clt >= d["cl_req_to"], cls > clt,
                 np.full(cl.shape, geo)]
        C = np.array(C)
        for i in range(len(names)):
            others = np.all(np.delete(C, i, 0), 0)
            best_all_but[i] = max(best_all_but[i], others.mean(1).max())
            pass_rate[i] = max(pass_rate[i], C[i].mean(1).max())
    print(k, {kk: sp[kk] for kk in ("chord", "v_nom", "cl_nom", "t_spar", "cm_max")}, "geo-ok shapes", geo_ok_n)
    print("   best single-criterion pass:", dict(zip(names, pass_rate.round(2))))
    print("   best all-but-one       :", dict(zip(names, best_all_but.round(3))))
