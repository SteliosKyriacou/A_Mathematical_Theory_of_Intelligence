#!/usr/bin/env python3
"""Per-session cost estimate for AI-subject runs on the Bezier airfoil family, with the method of
exp/p2x/cost_estimate.py (same inputs and assumptions):
  * historical P2 AIRFOIL usage (claude-opus-5-5 medium, 10-task sessions, official K = 6; exp/eng/out/effort_r2.json),
    re-priced at current list prices (cache writes imputed as 1.1 % of cache reads);
  * per-model multipliers = list-price cost per game relative to opus-5-5 medium in P3's multi-model runs;
  * condition A (reasoning only): per-task cost = mean of the historical cost and that cost scaled by the call ratio
    (K_tier + 3)/(K_official + 3); condition B (scratchpad) unscaled;
  * 20 tasks per tier and condition; sessions of 5 (A) / 10 (B) tasks (exp/p2x/run.py PER_SESSION).
Caveat (not modelled): the continuous 9-float design and the richer spec may raise reasoning tokens per task relative
to P2's discrete NACA designs; the estimate is therefore a lower-to-central figure.
Output: out/cost_estimate.json + markdown table on stdout.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "exp", "p2x"))
import cost_estimate as CE  # noqa: E402
import run as R  # noqa: E402

sys.path.insert(0, HERE)
import world as W  # noqa: E402

K_OFF = 6


def hist_airfoil():
    d = json.load(open(os.path.join(REPO, "exp", "eng", "out", "effort_r2.json")))["sessions"]
    out = {}
    for arm in "AB":
        ss = [v for v in d.values() if v["family"] == "airfoil" and v["arm"] == arm]
        tok = {k: sum(v[k] for v in ss) / (10 * len(ss)) for k in ("input_tokens", "output_tokens", "cache_read_tokens")}
        tok["cache_write_tokens"] = CE.CW_RATIO * tok["cache_read_tokens"]
        tok["usd"] = R.list_cost(CE.OPUS, tok["input_tokens"], tok["output_tokens"], tok["cache_read_tokens"],
                                 tok["cache_write_tokens"])
        out[arm] = tok
    return out


def main():
    H = hist_airfoil()
    mult, _ = CE.model_multipliers()
    rows, total = [], 0.0
    for tier, T in W.TIERS.items():
        K = T["K"]
        for cond in "AB":
            h = H[cond]["usd"]
            base = (h * (K + 3) / (K_OFF + 3) + h) / 2 if cond == "A" else h
            n_sess = 20 // R.PER_SESSION[cond]
            for c in "12345":
                m = R.CONFIGS[c][0]
                cell = base * mult[m] * 20
                rows.append(dict(tier=tier, K=K, cond=cond, model=m, effort=R.CONFIGS[c][1], sessions=n_sess,
                                 usd_per_task=round(base * mult[m], 4), usd_per_session=round(cell / n_sess, 3),
                                 usd_cell=round(cell, 2)))
                total += cell
    out = dict(historical_opus_medium_per_task=H, model_multipliers=mult, rows=rows, total_usd=round(total, 1))
    W.save_json(out, os.path.join(W.OUT, "cost_estimate.json"))
    print("historical airfoil opus-5-5 medium USD/task:", {k: round(v["usd"], 3) for k, v in H.items()})
    print("| tier (K) | cond | " + " | ".join(R.CONFIGS[c][0].replace("claude-", "") for c in "12345") + " | sum |")
    print("|---|---|" + "---|" * 6)
    for tier, T in W.TIERS.items():
        for cond in "AB":
            rr = [r for r in rows if r["tier"] == tier and r["cond"] == cond]
            print("| %s (%d) | %s | %s | %.0f |" % (tier, T["K"], cond, " | ".join(
                "%.2f / %.1f" % (r["usd_per_session"], r["usd_cell"]) for r in rr), sum(r["usd_cell"] for r in rr)))
    print("total: %.0f USD (cells: USD per session / USD per 20-task cell)" % total)


if __name__ == "__main__":
    main()
