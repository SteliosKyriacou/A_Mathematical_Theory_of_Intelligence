#!/usr/bin/env python3
"""Stage-2 seed shapes: library shapes that matter most for the task prior (blind argmax, or the only successful
designs in some world).  Writes out/lib_top_shapes.json (consumed by build_lib.py add-local)."""
import collections
import json
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

import refs as R  # noqa: E402
import world as W  # noqa: E402

L = R.Lib()
cnt = collections.Counter()
for tier, seed in (("hard", 501), ("medium", 502)):
    rng = np.random.default_rng(seed)
    for i in range(120):
        spec, S, _ = R.draw_spec(rng, tier, L, max_tries=5000)
        s0, si, ai = R.blind(S)
        cnt[L.names[si]] += 3
        per_w = S.any(1)                                  # (NS, NW): shape succeeds (some alpha) in world w
        scarcity = 1.0 / np.maximum(per_w.sum(0), 1)      # rare worlds weigh more
        sc = (per_w * scarcity).sum(1)
        for j in np.argsort(-sc)[:3]:
            cnt[L.names[j]] += 1
top = [n for n, _ in cnt.most_common(16)]
W.save_json(top, os.path.join(W.OUT, "lib_top_shapes.json"))
print(json.dumps(cnt.most_common(16)))
