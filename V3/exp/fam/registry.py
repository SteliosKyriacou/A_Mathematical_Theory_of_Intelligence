"""Family registry and named probe configurations (the cells of PLAN.md §2.3).

IMPORTANT: families import engines whose module names collide (world.py exists in fluids, airfoil_bez and
airfoil_field; agents.py in logic/fluids/control).  Use ONE family per process: the referee runs one unit per family
and score.py scores one family per subprocess.
"""
import importlib

import numpy as np

FAMILIES = {"bs": ("fam.bs", "BS", {}), "lg": ("fam.lg", "LG", {}), "lgn": ("fam.lg", "LG", {"noisy": True}),
            "hy": ("fam.hy", "HY", {}), "af": ("fam.af", "AF", {}), "ct": ("fam.ct", "CT", {}),
            "hf": ("fam.hf", "HF", {})}

# referee ports (systemd user units mti-v3-<family>; range 8810-8829 reserved for V3)
PORTS = {"bs": 8810, "lg": 8811, "lgn": 8812, "hy": 8813, "af": 8814, "ct": 8815, "hf": 8816}
HF_P2E_PORTS = {"p2e2": 8806, "p2e-pilot": 8817}     # P2e referee instances (HF full task)

PROBE_CONFIGS = {
    "bs": {
        "knowledge": {"probe": "knowledge"},
        "acq": {"probe": "acq", "K": 2, "shots": [6, 14]},
        **{f"acq_q{q}": {"probe": "acq", "K": q, "shots": [6, 14]} for q in (0, 1, 4, 8)},
        "interp_noisy": {"probe": "interp", "eps": 0.075, "n_questions": 4, "shots": [6, 14]},
        "interp_exact": {"probe": "interp", "eps": 0.0, "n_questions": 4, "shots": [6, 14]},
        "dec_pair": {"probe": "dec", "goal": "pair", "max_boards": 120},
        "dec_single": {"probe": "dec", "goal": "single", "shots": [6, 14]},
        # H6 outside-knowledge arm: named public BattleshipQA boards (vs 'knowledge' on fresh boards)
        "knowledge_public": {"probe": "knowledge", "boards": "public"},
        # H4 full games: fresh boards / transformed human boards, human channel (noisy answers, eps = 0.075,
        # persistent per distinct question, per-session salt), beliefs at shots 5, 15, 25 and at the end
        **{f"full_{b}": {"probe": "full", "boards": bb, "eps": 0.075, "max_shots": 40, "max_questions": 15,
                         "K": 55, "belief_at": [5, 15, 25]}
           for b, bb in (("fresh", "fresh"), ("human", "human_transformed"))},
    },
    "lg": {
        "knowledge": {"probe": "knowledge"},
        "acq": {"probe": "acq", "K": 9},
        "dec": {"probe": "dec", "K_transcript": [5, 8], "n_top": 12},
        "full": {"probe": "full", "K": 9},
    },
    "lgn": {
        "interp": {"probe": "interp", "eps": 0.1, "K_transcript": 16},
        "full": {"probe": "full", "K": 24, "eps": 0.1},
    },
    "hy": {
        "knowledge": {"probe": "knowledge"},
        "acq": {"probe": "acq", "K": 3},
        "interp": {"probe": "interp", "K_transcript": 3},
        "dec": {"probe": "dec", "C_range": [4, 40]},
        "full": {"probe": "full", "K": 4},
    },
    "af": {
        "knowledge": {"probe": "knowledge", "tier": "hard"},
        **{f"dec_k{k}": {"probe": "dec", "tier": "hard", "sim_k": k, "support": [3, 30]} for k in (0, 1, 4, 16)},
        "full": {"probe": "full", "tier": "hard", "K": 1},
    },
    "ct": {
        "knowledge": {"probe": "knowledge"},
        "dec": {"probe": "dec", "n_particles": 24},
        "full": {"probe": "full", "K": 3},
    },
    "hf": {
        # full task = the P2e campaign, run inside the V3 sandbox on its own referee (8806 eval p2e2 / 8817 pilot)
        **{f"full_K{K}_{m}": {"probe": "full", "K": K, "mode": m, "external": "p2e"}
           for K in (1, 3) for m in ("fields", "scalar", "images")},
        # probes: adapter pending (fam/hf.py)
        "knowledge": {"probe": "knowledge"},
        "acq": {"probe": "acq", "K": 3},
        "interp": {"probe": "interp", "K_transcript": 3},
        "dec": {"probe": "dec"},
    },
}

_INST = {}


def get(name):
    if name not in _INST:
        mod, cls, kw = FAMILIES[name]
        _INST[name] = getattr(importlib.import_module(mod), cls)(**kw)
    return _INST[name]


def oracle_run(F, item, mode="oracle", seed=0):
    """Play an item with a demo agent (no referee) and score it."""
    rng = np.random.default_rng(seed)
    queries, belief, action = F.demo_agent(item, rng, mode)
    tr = []
    for q in queries:
        tr.append(F.experiment(item, q, tr, "demo-salt")[1])
    return F.score(item, tr, belief, action)
