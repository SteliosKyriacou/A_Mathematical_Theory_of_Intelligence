#!/usr/bin/env python3
"""Cost estimate for P2e AI-subject sessions (no subject has been run; this is a model, not a measurement).

BASE: measured list-price USD per task of the P2d airfoil campaign (exp/p2x/sessions.jsonl, family 'airfoil',
  same harness, same models): tier a (K = 1) for P2e K = 1, tier b (K = 2) scaled by (3 + 3)/(2 + 3) for K = 3;
  multiplied by DIFFICULTY = 1.5 (91-number designs instead of 9; longer reasoning; an assumption).
PAYLOAD INCREMENT per experiment (tokens that enter the context and are cached and re-read):
  fields  ~22k tokens (JSON body measured on a reference experiment: 62 kB, about 2.8 characters per token) in
          condition A; in B the agent can save it to a file and print parts: 30 % assumed;
  images  4 figures x ~1.6k image tokens (vision) = 6.4k; scalar ~0.15k; plus ~1.2k tokens for the 91-number
          request in every mode.
  Cost of X context tokens = X * (cache-write price + R * cache-read price), with R = later API calls that re-read
  them: R = 12 (A: 5 tasks per session) and 25 (B: 10 tasks per session).
Prices (USD / Mtok; input, output, cache read, cache write) from exp/p2x/run.py PRICES.
"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PRICES = {"claude-haiku-5-5": (0.5, 2.5, 0.05, 0.625), "claude-sonnet-5-6": (2.0, 10.0, 0.10, 2.5),
          "claude-opus-5-6": (4.0, 20.0, 0.20, 5.0), "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0)}
MODELS = list(PRICES)
DIFFICULTY = 1.5
PAYLOAD = {"fields": 22000, "images": 6400, "scalar": 150}
REQ = 1200
B_FRACTION = {"fields": 0.3, "images": 1.0, "scalar": 1.0}
R_READS = {"A": 12, "B": 25}
PER_SESSION = {"A": 5, "B": 10}
ARMS = {"A": ("fields", "scalar"), "B": ("fields", "scalar", "images")}
TIERS = {"a": 1, "b": 3}


def base_costs():
    agg = collections.defaultdict(lambda: [0.0, 0])
    for line in open(os.path.join(REPO, "exp", "p2x", "sessions.jsonl")):
        r = json.loads(line)
        c = (r.get("hermes") or {}).get("cost_usd_list")
        if r.get("family") != "airfoil" or c is None:
            continue
        a = agg[(r["tier"], r["cond"], r["model"])]
        a[0] += c
        a[1] += len(r["tasks"])
    return {k: v[0] / v[1] for k, v in agg.items() if v[1]}


def main():
    base = base_costs()
    rows, total = [], 0.0
    out = {}
    for t, K in TIERS.items():
        for cond in "AB":
            for mode in ARMS[cond]:
                cells = {}
                for m in MODELS:
                    p = PRICES[m]
                    if t == "a":
                        b = base[("a", cond, m)]
                    else:
                        b = base[("b", cond, m)] * (3 + 3) / (2 + 3)
                    x = K * (PAYLOAD[mode] * (B_FRACTION[mode] if cond == "B" else 1.0) + REQ)
                    inc = x * (p[3] + R_READS[cond] * p[2]) / 1e6
                    per_task = DIFFICULTY * b + inc
                    per_sess = per_task * PER_SESSION[cond]
                    cells[m] = {"per_task": round(per_task, 3), "per_session": round(per_sess, 2),
                                "per_cell_20": round(20 * per_task, 2)}
                    total += 20 * per_task
                out[f"{t}{cond}{mode[0]}"] = {"K": K, "cond": cond, "mode": mode, "models": cells}
                rows.append(f"| {K} | {cond} | {mode} | " + " | ".join(
                    f"{cells[m]['per_session']:.2f} / {cells[m]['per_cell_20']:.1f}" for m in MODELS)
                    + f" | {sum(c['per_cell_20'] for c in cells.values()):.1f} |")
    hdr = ("| K | cond | mode | " + " | ".join(MODELS) + " | sum |\n|---|---|---|" + "---|" * (len(MODELS) + 1))
    txt = hdr + "\n" + "\n".join(rows) + f"\n\nTotal (4 models x 2 tiers x 5 arms x 20 tasks = 112 sessions): {total:.0f} USD"
    json.dump({"cells": out, "total_usd": round(total, 1), "base_p2d_per_task": {"|".join(k): v for k, v in base.items()},
               "assumptions": {"difficulty": DIFFICULTY, "payload_tokens": PAYLOAD, "request_tokens": REQ,
                               "B_fraction": B_FRACTION, "rereads": R_READS}},
              open(os.path.join(HERE, "cost_estimate.json"), "w"), indent=1)
    print(txt)


if __name__ == "__main__":
    main()
