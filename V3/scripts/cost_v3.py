#!/usr/bin/env python3
"""Cost and time estimate for every new AI-subject run of Paper A (V3).  A model, not a measurement: no subject
has been run for V3.

BASES (all measured in the same Hermes harness family, list prices of exp/p2x/run.py PRICES):
  * engineering full tasks: USD and subject wall seconds per task by (family, condition, model) from the P2a-d
    campaign records exp/p2x/sessions.jsonl (field hermes.cost_usd_list; pilots excluded; resumed sessions
    included, which slightly overstates the per-task cost - conservative);
  * Battleship full games: USD and wall per game by (model, condition) from exp/p3/multimodel/sessions.jsonl
    (set P, the noisy human channel);
  * hydrofoil (HF): the P2e model estimate exp/p2e/cost_estimate.json (fields mode; K = 3 tier), copied below
    because that file lives on main;
  * single-turn PROXY for probe items: the P2d airfoil K = 1 task (one experiment, one design) per model and
    condition - the closest measured analogue of "read a payload, think, emit one answer".
MULTIPLIERS (assumptions, stated per row): belief elicitation +20 % on full tasks; probe items are priced as a
multiple of the proxy (knowledge 0.6, interpretation 1.5 in A / 1.0 in B, decision 1.2 in A / family B cost in B),
acquisition probes as 0.9 of the family's full task (Battleship: 0.3 of a full game, K <= 8 questions and no shots).
Effort: low 0.6x, high 2.0x of medium.  Simulator-budget cells: (1 + 0.1 k) x the airfoil B task.
TIME: subject wall = sum over items of the measured wall per task (probes: the proxy wall times the multiplier);
elapsed = subject hours / CONCURRENCY + 10 % overhead (P2a-d: 143 subject-h in about 24 h elapsed).
Output: out/cost_v3.json and markdown on stdout.
"""
import collections
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
CONCURRENCY = 6
H5, S6, O6, O5 = "claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6", "claude-opus-5-5"
FULL_MODELS = [H5, S6, O6, O5]
CORE_MODELS = [H5, S6, O6]
# P2e estimate (exp/p2e/cost_estimate.json on main, cells bAf / bBf): USD per task
HF_COST = {"A": {H5: 0.136, S6: 0.325, O6: 0.668, O5: 0.758}, "B": {H5: 0.21, S6: 0.241, O6: 1.03, O5: 0.718}}
HF_WALL = {"A": 1.5 * 52, "B": 1.5 * 506}     # assumption: 1.5x the airfoil wall per task (P2e DIFFICULTY)
BELIEF = 1.2


def p2x_base():
    agg = collections.defaultdict(lambda: [0.0, 0, 0.0])
    for line in open(os.path.join(REPO, "exp", "p2x", "sessions.jsonl")):
        r = json.loads(line)
        c = (r.get("hermes") or {}).get("cost_usd_list")
        if c is None or r["player"].startswith("test"):
            continue
        a = agg[(r["family"], r["cond"], r["model"])]
        a[0] += c
        a[1] += len(r["tasks"])
        a[2] += r.get("wall_s") or 0
    return {k: dict(usd=v[0] / v[1], wall=v[2] / v[1]) for k, v in agg.items()}


def p3_base():
    PR = {H5: (0.5, 2.5, 0.05, 0.625), S6: (2.0, 10.0, 0.10, 2.5), O6: (4, 20, .2, 5), O5: (4, 20, .2, 5)}
    agg = collections.defaultdict(lambda: [0.0, 0, 0.0])
    for line in open(os.path.join(REPO, "exp", "p3", "multimodel", "sessions.jsonl")):
        r = json.loads(line)
        h = r.get("hermes") or {}
        if not h or r.get("set") != "P" or r["model"] not in PR or r.get("reasoning_flag") != "medium":
            continue
        p = PR[r["model"]]
        c = ((h.get("input_tokens") or 0) * p[0] + (h.get("output_tokens") or 0) * p[1]
             + (h.get("cache_read_tokens") or 0) * p[2] + (h.get("cache_write_tokens") or 0) * p[3]) / 1e6
        a = agg[(r["cond"], r["model"])]
        a[0] += c
        a[1] += len(r["games"])
        a[2] += r.get("wall_s") or 0
    out = {k: dict(usd=v[0] / v[1], wall=v[2] / v[1]) for k, v in agg.items()}
    # opus-5-5 medium B and S6/H5 B exist; opus-5-5 medium B game (no P3 record): use opus-5-6 B
    out.setdefault(("B", O5), out[("B", O6)])
    # a B program plays a whole set in one session; for per-session-variance designs we run 1 board per
    # program session, so price a B game as the A game (conservative) when the measured B game is cheaper
    for m in FULL_MODELS:
        out[("Bsess", m)] = dict(usd=max(out[("B", m)]["usd"], out[("A", m)]["usd"]), wall=out[("A", m)]["wall"])
    return out


def build(models, core):
    E, B = p2x_base(), p3_base()

    def eng(fam, cond, m):
        if fam == "hf":
            return dict(usd=HF_COST[cond][m], wall=HF_WALL[cond])
        return E[({"lg": "logic", "lgn": "noisy", "ct": "control", "hy": "hydraulics", "af": "airfoil"}[fam], cond, m)]

    def proxy(cond, m):
        return E[("airfoil", cond, m)]

    def bs(cond, m):
        return B[("A", m)] if cond == "A" else B[("Bsess", m)]

    rows = []

    def add(block, cell, fam, cond, m, n, unit, mult, note=""):
        rows.append(dict(block=block, cell=cell, family=fam, cond=cond, model=m, n=n,
                         usd=n * unit["usd"] * mult, subject_h=n * unit["wall"] * mult / 3600, note=note))

    n_probe = 100 if core else 120
    probe_fams = ["bs", "lg", "hy"] if core else ["bs", "lg", "hy", "hf"]
    # ---- knowledge probes (K = 0): blind action + prior belief; A only
    for fam in (["bs", "lg", "hy", "af"] if core else ["bs", "lg", "ct", "hy", "af", "hf"]):
        for m in models:
            add("probe", "PK", fam, "A", m, 100, proxy("A", m), 0.6)
    # ---- acquisition probes: exact answers, referee takes the Bayes decision
    for fam in probe_fams:
        for cond in "AB":
            for m in models:
                unit = bs(cond, m) if fam == "bs" else eng(fam, cond, m)
                add("probe", "PACQ", fam, cond, m, n_probe, unit, 0.3 if fam == "bs" else 0.9)
    # ladder for diminishing returns (Battleship, q in {0,1,2,4,8} exact questions then referee shot)
    for q in (0, 1, 2, 4, 8):
        for m in ([S6, O6] if not core else [O6]):
            add("probe", "PACQ-ladder q=%d" % q, "bs", "A", m, 60, bs("A", m), 0.05 + 0.04 * q)
    # ---- interpretation probes: evidence handed over, belief scored against the exact posterior
    for fam in (["bs", "lgn", "hy"] if core else ["bs", "lgn", "hy", "hf"]):
        for cond in "AB":
            for m in models:
                add("probe", "PINT", fam, cond, m, n_probe, proxy(cond, m), 1.5 if cond == "A" else 1.0)
    # ---- decision probes: exact posterior (or the world) handed over, output = action
    for fam in (["bs", "lg", "hy", "af"] if core else ["bs", "lg", "ct", "hy", "af", "hf"]):
        for cond in "AB":
            for m in models:
                n = 40 if fam == "bs" else (80 if core else 100)
                unit = proxy("A", m) if cond == "A" else (bs("B", m) if fam == "bs" else eng(fam, "B", m))
                add("probe", "PDEC", fam, cond, m, n, unit, 1.2 if cond == "A" else 1.0)
    # ---- computation slice: reasoning effort (randomised, interleaved order) on two probes
    for m in ([O6] if core else [S6, O6]):
        for lvl, mult in (("low", 0.6), ("high", 2.0)):
            add("compute", "effort-%s PINT" % lvl, "bs", "A", m, n_probe, proxy("A", m), 1.5 * mult)
            add("compute", "effort-%s PDEC" % lvl, "hy", "A", m, n_probe, proxy("A", m), 1.2 * mult)
        for k in ((0, 4) if core else (0, 1, 4, 16)):
            add("compute", "sim-calls k=%d PDEC" % k, "af", "B", m, 60, eng("af", "B", m), 1 + 0.1 * k)
    # ---- full tasks with belief reports
    n_full = 40 if core else 60
    for cond in "AB":
        for m in models:
            add("full", "BS fresh, human channel", "bs", cond, m, 48 if not core else 36, bs(cond, m), BELIEF)
    for m in models:
        add("full", "BS human boards (transformed)", "bs", "A", m, 54, bs("A", m), BELIEF)
    for fam in (["lgn", "hy", "af"] if core else ["lg", "lgn", "ct", "hy", "af"]):
        for cond in "AB":
            for m in models:
                add("full", "ENG", fam, cond, m, n_full, eng(fam, cond, m), BELIEF)
    # hydrofoil full tasks: the P2e campaign (fields mode, both tiers) if run with belief reports; priced
    # here only for the K = 3 tier in fields mode (the P2e plan prices all its arms itself: 365 USD)
    for cond in "AB":
        for m in models:
            add("full", "HF (P2e K=3 fields)", "hf", cond, m, n_full, eng("hf", cond, m), 1.0,
                note="covered by the P2e budget if P2e runs first")
    return rows


def summarise(rows):
    tot = dict(usd=sum(r["usd"] for r in rows), subject_h=sum(r["subject_h"] for r in rows),
               items=sum(r["n"] for r in rows))
    tot["elapsed_h"] = tot["subject_h"] / CONCURRENCY * 1.1
    by_block = collections.defaultdict(lambda: [0.0, 0.0, 0])
    by_cell = collections.defaultdict(lambda: [0.0, 0.0, 0])
    by_model = collections.defaultdict(float)
    for r in rows:
        for d, k in ((by_block, r["block"]), (by_cell, r["cell"].split(" k=")[0].split(" q=")[0])):
            d[k][0] += r["usd"]
            d[k][1] += r["subject_h"]
            d[k][2] += r["n"]
        by_model[r["model"]] += r["usd"]
    hf = sum(r["usd"] for r in rows if r["family"] == "hf" and r["block"] == "full")
    return dict(total=tot, hf_full_usd=hf, by_block=dict(by_block), by_cell=dict(by_cell), by_model=dict(by_model))


def main():
    res = {}
    for name, models, core in (("full", FULL_MODELS, False), ("core", CORE_MODELS, True)):
        rows = build(models, core)
        res[name] = dict(rows=rows, summary=summarise(rows))
    res["bases"] = dict(p2x={"|".join(k): v for k, v in p2x_base().items()},
                        p3={"|".join(k): v for k, v in p3_base().items()}, hf=HF_COST)
    json.dump(res, open(os.path.join(OUT, "cost_v3.json"), "w"), indent=1)
    for name in ("full", "core"):
        s = res[name]["summary"]
        print("\n## %s option\n" % name)
        print("| block / cell | items | USD | subject h |")
        print("|---|---|---|---|")
        for k, v in sorted(s["by_cell"].items()):
            print("| %s | %d | %.0f | %.1f |" % (k, v[2], v[0], v[1]))
        for k, v in sorted(s["by_block"].items()):
            print("| **%s** | %d | **%.0f** | %.1f |" % (k, v[2], v[0], v[1]))
        t = s["total"]
        print("| **total** | %d | **%.0f** | %.0f (elapsed about %.0f h at concurrency %d) |" % (
            t["items"], t["usd"], t["subject_h"], t["elapsed_h"], CONCURRENCY))
        print("of which hydrofoil full tasks (P2e budget if P2e runs first): %.0f USD" % s["hf_full_usd"])
        print("by model:", {k.replace("claude-", ""): round(v) for k, v in s["by_model"].items()})


if __name__ == "__main__":
    main()
