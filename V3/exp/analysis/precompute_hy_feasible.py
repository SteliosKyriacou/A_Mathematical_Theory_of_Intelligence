#!/usr/bin/env python3
"""Precompute the HY feasibility mask for all 163,800 worlds (cache/hy/feasible.npy; resumable, chunked).
Run detached:  systemd-run --user --unit mti-v3-hy-feasible --nice=19 <venv python> precompute_hy_feasible.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fam import hy  # noqa: E402

CH = 3000
for a in range(0, hy.W.N_THETA, CH):
    idx = np.arange(a, min(a + CH, hy.W.N_THETA))
    m = hy.feasible_mask(idx)
    print(a, int(m.sum()), flush=True)
print("done")
