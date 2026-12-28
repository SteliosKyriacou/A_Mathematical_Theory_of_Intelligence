"""Generate hidden instances.  Official tasks c01..c20 -> secrets/tasks.json (chmod 600);
calibration instances (for reference agents only) -> data/calib_instances.json.
Instance i: rng = default_rng(2027 + 300 + i) (official) / (2027 + 300 + 5000 + i) (calibration);
draw base-prior plants until T* <= Tstar_max (= the feasibility-conditioned prior)."""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import taskseed as TS  # noqa: E402
import plant as PL  # noqa: E402
import sim as SM  # noqa: E402


def make_instance(seed, G):
    rng = np.random.default_rng(seed)
    tries = 0
    while True:
        tries += 1
        th = PL.sample_base(rng, 1)
        pl = SM.Plants(th)
        St, ts = SM.settle_matrix(pl, G)
        if ts[0] <= PL.SPEC["Tstar_max"]:
            j = int(np.argmin(St[0]))
            Ts = float(SM.ts_from_tstar(ts)[0])
            n_ok = int(np.sum(St[0] <= Ts + 1e-6))
            t = PL.th_one(th, 0)
            return dict(theta=t, tstar=float(ts[0]), Ts=Ts, seed=seed, draws=tries,
                        oracle_design=dict(zip(["Kp", "Ki", "Kd", "Tf"], map(float, G[j]))),
                        n_grid_designs_ok=n_ok)


def main():
    G = SM.design_grid()
    which = sys.argv[1] if len(sys.argv) > 1 else "official"
    if which == "official":
        tasks = {}
        for i in range(1, PL.N_TASKS + 1):
            tasks[f"c{i:02d}"] = make_instance(TS.task_seed("control", i, PL.SEED_BASE + PL.FAMILY_OFFSET + i), G)
            print(f"c{i:02d}", tasks[f"c{i:02d}"]["tstar"], tasks[f"c{i:02d}"]["n_grid_designs_ok"], flush=True)
        os.makedirs(os.path.join(HERE, "secrets"), exist_ok=True)
        os.chmod(os.path.join(HERE, "secrets"), 0o700)
        fn = TS.tasks_path(HERE)
        d = {"family": "control", "K": PL.K_BUDGET, "tasks": tasks}
        if TS.fresh():
            d["provenance"] = TS.provenance()
        with open(fn, "w") as f:
            json.dump(d, f, indent=1)
        os.chmod(fn, 0o600)
    else:
        n = int(sys.argv[2])
        inst = {}
        for i in range(1, n + 1):
            inst[f"k{i:03d}"] = make_instance(PL.SEED_BASE + PL.FAMILY_OFFSET + 5000 + i, G)
        with open(os.path.join(HERE, "data", "calib_instances.json"), "w") as f:
            json.dump(inst, f, indent=1)
        print("calib", n)


if __name__ == "__main__":
    main()
