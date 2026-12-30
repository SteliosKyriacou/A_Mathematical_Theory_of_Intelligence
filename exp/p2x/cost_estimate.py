#!/usr/bin/env python3
"""Cost estimate for the full P2a-c plan (5 models x 2 conditions x tiers x 20 tasks per family).

Inputs (all measured, same Hermes harness family):
  * P2 historical usage, claude-opus-5-5 medium, 10-task sessions at the OFFICIAL budgets (exp/eng/out/effort_r2.json,
    written by exp/eng/effort_r2.py): tokens per task by family and condition.  Re-priced at the current list price
    (models.dev: opus-5-5 $4 in / $20 out / $0.20 cache read / $5 cache write per Mtok); cache writes were not
    recorded there and are imputed as 1.1% of cache reads (ratio in P3's opus-5-5 medium sessions).
  * Pilot sessions of this campaign (exp/p2x/sessions.jsonl, players test_p2x_*, opus-5-5 LOW, 1 task each, tier a).
  * Per-model multipliers: list-price cost per game of each model relative to opus-5-5 medium in P3's multi-model
    Battleship runs (exp/p3/multimodel/sessions.jsonl, condition A, sets P and T; same harness and profile).
Budget scaling (condition A): per-task cost at a hard tier lies between the historical per-task cost (upper: cost not
driven by the number of experiments) and that cost scaled by the call ratio (K_tier + 3)/(K_official + 3) (lower:
cost proportional to tool calls); the central estimate is their mean.  Condition B is not scaled (its cost is
dominated by code writing, not by experiments).  A sessions hold 5 tasks (historical: 10), which lowers cache reads
per task; this is ignored (conservative).
Output: exp/p2x/out/cost_estimate.json and a markdown table on stdout.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import run as R  # noqa: E402

K_OFF = {"logic": 16, "noisy": 16, "control": 10, "hydraulics": 8}
HIST_FAMILY = {"logic": "logic", "noisy": "logic", "control": "control", "hydraulics": "fluids"}
CW_RATIO = 0.011
OPUS = "claude-opus-5-5"


def hist_per_task():
    d = json.load(open(os.path.join(REPO, "exp", "eng", "out", "effort_r2.json")))["sessions"]
    out = {}
    for fam in ("logic", "control", "fluids"):
        for arm in "AB":
            ss = [v for v in d.values() if v["family"] == fam and v["arm"] == arm]
            tok = {k: sum(v[k] for v in ss) / (10 * len(ss)) for k in ("input_tokens", "output_tokens", "cache_read_tokens")}
            tok["cache_write_tokens"] = CW_RATIO * tok["cache_read_tokens"]
            tok["usd"] = R.list_cost(OPUS, tok["input_tokens"], tok["output_tokens"], tok["cache_read_tokens"],
                                     tok["cache_write_tokens"])
            out[(fam, arm)] = tok
    return out


def model_multipliers():
    recs = [json.loads(l) for l in open(os.path.join(REPO, "exp", "p3", "multimodel", "sessions.jsonl"))]
    cost, games = {}, {}
    for r in recs:
        h = r.get("hermes") or {}
        if not h or r["cond"] != "A":
            continue
        k = (r["model"], r["reasoning_flag"])
        cost[k] = cost.get(k, 0) + R.list_cost(r["model"], h.get("input_tokens"), h.get("output_tokens"),
                                               h.get("cache_read_tokens"), h.get("cache_write_tokens"))
        games[k] = games.get(k, 0) + len(r["games"])
    per = {k: cost[k] / games[k] for k in cost}
    base = per[(OPUS, "medium")]
    return {m: per[(m, "medium")] / base for m in {k[0] for k in per} if (m, "medium") in per}, per


def pilots():
    p = os.path.join(HERE, "sessions.jsonl")
    out = {}
    for l in open(p) if os.path.exists(p) else []:
        r = json.loads(l)
        if r["player"].startswith("test_p2x") and r.get("hermes"):
            h = r["hermes"]
            out[r["family"]] = dict(K=r["K"], results=r["results"], wall_s=r["wall_s"], session_id=r["session_id"],
                                    api_calls=h.get("api_call_count"), tool_calls=h.get("tool_call_count"),
                                    output_tokens=h.get("output_tokens"), cache_read_tokens=h.get("cache_read_tokens"),
                                    cache_write_tokens=h.get("cache_write_tokens"), input_tokens=h.get("input_tokens"),
                                    usd=R.list_cost(OPUS, h.get("input_tokens"), h.get("output_tokens"),
                                                    h.get("cache_read_tokens"), h.get("cache_write_tokens")))
    return out


def main():
    H = hist_per_task()
    mult, per_game = model_multipliers()
    P = pilots()
    rows, total, total_primary = [], 0.0, 0.0
    for fam, F in R.FAMILIES.items():
        for tier, K in F["tiers"].items():
            for cond in "AB":
                h = H[(HIST_FAMILY[fam], cond)]
                if cond == "A":
                    lo = h["usd"] * (K + 3) / (K_OFF[fam] + 3)
                    base = (lo + h["usd"]) / 2
                else:
                    base = h["usd"]
                n_sess = 20 // R.PER_SESSION[cond]
                for c in "12345":
                    m = R.CONFIGS[c][0]
                    usd_task = base * mult[m]
                    cell = usd_task * 20
                    rows.append(dict(family=fam, tier=tier, K=K, cond=cond, config=c, model=m, sessions=n_sess,
                                     usd_per_task=round(usd_task, 4), usd_per_session=round(cell / n_sess, 3),
                                     usd_cell=round(cell, 2)))
                    total += cell
                    total_primary += cell if tier == "a" else 0
    out = dict(historical_opus_medium_per_task={"%s/%s" % k: v for k, v in H.items()},
               model_multipliers=mult, p3_usd_per_game={"%s/%s" % k: v for k, v in per_game.items()},
               pilots=P, rows=rows, total_usd=round(total, 1), total_usd_primary_tiers=round(total_primary, 1))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "out", "cost_estimate.json"), "w"), indent=1)
    print("model multipliers vs opus-5-5 medium (P3, condition A):", {k: round(v, 3) for k, v in mult.items()})
    print("historical opus-5-5 medium USD/task:", {"%s/%s" % k: round(v["usd"], 3) for k, v in H.items()})
    print("pilots:", {k: (v["K"], round(v["usd"], 3), v["output_tokens"], v["cache_read_tokens"]) for k, v in P.items()})
    print()
    print("| family | tier (K) | cond | " + " | ".join(R.CONFIGS[c][0].replace("claude-", "") for c in "12345") + " | cell sum |")
    print("|---|---|---|" + "---|" * 6)
    for fam, F in R.FAMILIES.items():
        for tier, K in F["tiers"].items():
            for cond in "AB":
                rr = [r for r in rows if r["family"] == fam and r["tier"] == tier and r["cond"] == cond]
                print("| %s | %s (%d) | %s | %s | %.0f |" % (fam, tier, K, cond, " | ".join(
                    "%.2f / %.1f" % (r["usd_per_session"], r["usd_cell"]) for r in rr), sum(r["usd_cell"] for r in rr)))
    print()
    print("total (all tiers): %.0f USD; primary tiers (a) only: %.0f USD" % (total, total_primary))


if __name__ == "__main__":
    main()
