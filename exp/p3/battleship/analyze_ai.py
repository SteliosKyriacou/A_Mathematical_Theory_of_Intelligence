"""AI players vs humans vs Bayes references — Battleship information-to-control analysis (exact posterior).

Usage: python analyze_ai.py [--include-test] [--procs 8] [--refresh-refs]
Inputs : data/ai_games.jsonl (referee log), secrets/boards.json, out/human_moves.csv + out/human_games.csv
         (human_metrics.py, same posterior engine), out/ref_nq_games.jsonl (ref_agents_nq.py).
Outputs: out/ai_moves.csv, out/ai_questions.csv, out/ai_games.csv, out/ref_nq_moves.csv, out/ref_nq_questions.csv,
         out/ref_nq_games_metrics.csv, out/ai_summary.json, out/ai_report.md

Posterior: bs_exact.posterior_tables — exact factored enumeration of every configuration consistent with the
shots AND the formal question answers (IS only in broad early states, where it is validated; never when the
answers concentrate the posterior). Two posteriors per AI shot:
  board  pi_L(theta | shots)            (identical to the human analysis)
  full   pi_L(theta | shots, answers)   (noisy answers on set Q enter with likelihood 0.925/0.075)
Shot-pooled (ratio-of-sums) goal-G1 quantities, s0 shot-weighted:
  s, s0, Gamma = log2(s/s0)
  Gamma_shots = log2(s_pred_board/s0)                     control predicted from shot information alone
  Gamma_q     = log2(s_pred_full/s_pred_board)            control attributable to question answers
  luck_full   = log2(s/s_pred_full)                       residual (E = 0 if no outside information)
  identity    Gamma = Gamma_shots + Gamma_q + luck_full
  Gamma*_conv(full) = log2(s_conv_full/s0) (best myopic conversion of everything the player knew),
  conversion loss = log2(s_pred_full/s_conv_full), eps_conv = Gamma/Gamma*_conv;
  Gamma*_ref = log2(s_ref/s0) of the best Bayes reference agent with the same channel on the same boards,
  eps_ref = Gamma/Gamma*_ref.  Acquisition: EIG(chosen)/max EIG per shot; question information = -log2 P(answer)
  under the full posterior just before the question (expected: binary entropy).  Revealable information
  R = -log2 pi_L(theta_true) bits per board = (shot bits + question bits) for every won game with exact answers.
Humans have no formal answers: their question benefit appears in the board-posterior residual
log2(s/s_pred_board) (= Gamma_q + luck).  CIs: 95 % cluster bootstrap (B = 10,000): AI and references by board
instance (game), humans by captain (participant) [and by board].
"""
import argparse
import json
import math
import os
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
import bs_core as B
import analysis_common as A

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
LOG = HERE / "data" / "ai_games.jsonl"
SEC = HERE / "secrets" / "boards.json"
EPS_Q = 0.075
# condition labels for the logged players (A = reasoning only / curl; B = private code scratchpad)
# Sets: H (human boards), F (fresh boards), N (human boards, shots only), Q (human boards, noisy answers p=0.925),
# T (human boards under a grid symmetry). tB1 played T and H alternately in ONE session (same-session
# contamination test); it gets its own condition label so its H games are not pooled with b1's.
CONDITION = {"a1": "AI-A", "a2": "AI-A", "a3": "AI-A", "b1": "AI-B", "b2": "AI-B",
             "nA1": "AI-A", "nA2": "AI-A", "nB1": "AI-B",
             "qA1": "AI-A", "qA2": "AI-A", "qB1": "AI-B",
             "tB1": "AI-Bss",
             # second batch: reasoning-only players on the transformed boards T (same condition A as a1-a3 on H)
             "tA1": "AI-A", "tA2": "AI-A", "tA3": "AI-A", "tA4": "AI-A",
             # second batch: set P (persistent question noise), fresh players
             "pA1": "AI-A", "pA2": "AI-A", "pA3": "AI-A", "pA4": "AI-A", "pB1": "AI-B"}
CACHE = HERE / "out" / "ai_cache"
BOOT = 10000
# Multi-model runs (exp/p3/multimodel, uniform Hermes-CLI harness): player ids m<config><set><cond><k>, e.g. m3pA2.
# They are EXCLUDED from the default run (so the paper outputs in out/ are unchanged) and included with --multimodel,
# which writes to exp/p3/multimodel/out/ instead. Condition label: AI-<cond>[<model label>], e.g. AI-A[sonnet-5.6].
import re as _re
MM_DIR = HERE.parent / "multimodel"
MM_RE = _re.compile(r"^m(\d)([pt])([AB])\d+$")
MM_ANY = _re.compile(r"^m\d[pt][AB]\d+")   # also catches ids a subject invented itself (e.g. m1pB1_v2: never analysed)
MM_LABELS = ({c: v["label"] for c, v in json.load(open(MM_DIR / "models.json"))["configs"].items()}
             if (MM_DIR / "models.json").exists() else {})
OUTW = OUT   # where this run writes its AI outputs (OUT, or MM_DIR/out with --multimodel)


def is_mm(p):
    return bool(MM_RE.match(p))


def condition_of(p):
    m = MM_RE.match(p)
    if m:
        return f"AI-{m.group(3)}[{MM_LABELS.get(m.group(1), 'cfg' + m.group(1))}]"
    return CONDITION.get(p, p)


# ------------------------------------------------------------------------------------------------ loading
def load_attempts(include_test=False, multimodel=False):
    S = json.load(open(SEC))
    att = defaultdict(list)
    for line in open(LOG):
        e = json.loads(line)
        if not e.get("valid"):
            continue
        if not include_test and e["player"].lower().startswith("test"):
            continue
        if MM_ANY.match(e["player"]) and not (multimodel and is_mm(e["player"])):
            continue
        att[(e["player"], e["game"])].append(e)
    out = []
    for (p, g), evs in att.items():
        v = S[g]
        cfg = tuple(v["cfg"])
        steps = []
        seen_q = set()   # set P: persistent noise -> a repeated (canonical) question carries no new information
        for e in evs:
            if e["kind"] == "shot":
                steps.append(("shot", B.parse_tile(e["tile"])))
            else:
                q = e["q"]
                ship = str(q.get("ship", "")).lower()
                col = None if ship == "any" else B.NAME_TO_COLOR[ship]
                if q["kind"] == "tiles":
                    arg = sum(1 << B.parse_tile(t) for t in q["tiles"])
                elif q["kind"] == "length":
                    arg = int(q["length"])
                else:
                    arg = None
                ans = e["answer"] == "yes"
                truth = bool(B.question_truth(np.array(cfg), (q["kind"], col, arg))[0])
                if v["set"] == "Q":
                    assert e.get("truth") is None or (e["truth"] == "yes") == truth
                    steps.append(("q", (q["kind"], col, arg, ans, EPS_Q)))
                elif v["set"] == "P":
                    assert e.get("truth") is None or (e["truth"] == "yes") == truth
                    ck = (q["kind"], col, arg)
                    if ck in seen_q:
                        steps.append(("nlq", None))     # repeat: same answer by construction, no likelihood factor
                    else:
                        seen_q.add(ck)
                        steps.append(("q", (q["kind"], col, arg, ans, EPS_Q)))
                else:
                    assert truth == ans
                    steps.append(("q", (q["kind"], col, arg, ans)))
        obs = B.Obs(B.config_lengths(cfg))
        n_sh = 0
        for k, x in steps:
            if k == "shot":
                obs.add_shot(x, B.shot_outcome(cfg, obs.hits, x)); n_sh += 1
        out.append({"player": p, "game": g, "set": v["set"], "source": v["source"], "cfg": cfg,
                    "lengths": B.config_lengths(cfg), "steps": steps, "complete": all(obs.sunk) or n_sh >= 40,
                    "condition": condition_of(p), "t0": evs[0]["ts"], "t1": evs[-1]["ts"]})
    return out


def load_refs():
    p = OUT / "ref_nq_games.jsonl"
    if not p.exists():
        return []
    S = json.load(open(SEC))
    fsrc = {g: v["source"] for g, v in S.items() if v["set"] == "F"}
    out = []
    for line in open(p):
        r = json.loads(line)
        steps = []
        for s in r["steps"]:
            if s["type"] == "shot":
                steps.append(("shot", B.parse_tile(s["tile"])))
            else:
                q = (s["kind"], s["color"], s["arg"], bool(s["answer"]))
                steps.append(("q", q + ((s["eps"],) if s["eps"] > 0 else ())))
        bset = "H" if r["set"] == "HB" else "F"
        out.append({"player": f"{r['agent']}#{r['seed']}", "agent": r["agent"], "game": f"{r['board']}#{r['seed']}",
                    "board": r["board"], "set": bset, "source": r["board"], "cfg": tuple(r["cfg"]),
                    "lengths": tuple(r["lengths"]), "steps": steps, "complete": True,
                    "condition": "REF-" + r["agent"]})
    return out


def _job(a):
    i, at = a
    q = []
    rows = A.analyze_game(at["cfg"], at["lengths"], at["steps"], seed=20_000 + i, full=True, qrows=q)
    return rows, q


def _ckey(at):
    import hashlib
    h = hashlib.sha256(json.dumps([list(at["cfg"]), [[k, list(v) if isinstance(v, tuple) else v] for k, v in at["steps"]]],
                                  default=str).encode()).hexdigest()[:16]
    return CACHE / f"{at['player'].replace('#', '_')}__{at['game'].replace('#', '_')}__{h}.json"


def analyse(atts, procs, cache=False):
    """cache=True: per-attempt results are cached in out/ai_cache/ keyed by player, game and a hash of the steps
    (the posterior engine is deterministic given the seed; index-dependent seeds only affect IS states)."""
    res = [None] * len(atts)
    todo = []
    if cache:
        CACHE.mkdir(exist_ok=True)
        for i, at in enumerate(atts):
            c = _ckey(at)
            if c.exists():
                d = json.load(open(c)); res[i] = (d["rows"], d["q"])
            else:
                todo.append(i)
    else:
        todo = list(range(len(atts)))
    if todo:
        with Pool(procs) as p:
            out = p.map(_job, [(i, atts[i]) for i in todo], chunksize=1)
        for i, r in zip(todo, out):
            res[i] = r
            if cache:
                json.dump({"rows": r[0], "q": r[1]}, open(_ckey(atts[i]), "w"), default=float)
    mv, qs, gs = [], [], []
    for at, (rows, q) in zip(atts, res):
        key = {"player": at["player"], "game": at["game"], "set": at["set"], "source": at["source"],
               "condition": at["condition"]}
        for r in rows:
            mv.append(dict(r, **key))
        for x in q:
            qs.append(dict(x, **key))
        gs.append(game_metrics(at, rows, q))
    return pd.DataFrame(mv), pd.DataFrame(qs), pd.DataFrame(gs)


def revealable_bits(cfg, L):
    """R = -log2 pi_L(theta) (bits needed to identify the board given the length multiset)."""
    lp = float(B.log_prior_cfgs(np.array(cfg))[0])
    piL = A.s0_table()[tuple(sorted(L))]["pi_L"]
    return -(lp - math.log(piL)) / math.log(2)


def game_metrics(at, rows, q):
    L = at["lengths"]
    s = A.game_summary(rows, L)
    n = len(rows)
    s.update({k: at[k] for k in ("player", "game", "set", "source", "condition")})
    s["misses"] = n - s["hits"]
    s["n_questions"] = len(q)
    s["q_bits_realized"] = float(sum(x["bits_realized"] for x in q))
    s["q_bits_expected"] = float(sum(x["bits_expected"] for x in q))
    s["q_redundant"] = int(sum(x["redundant"] for x in q))
    s["shot_bits_full"] = float(sum(r["surprisal_full"] for r in rows))
    s["shot_bits_board"] = float(sum(r["surprisal"] for r in rows))
    s["R_bits"] = revealable_bits(at["cfg"], L)
    s["s_pred_full"] = float(np.mean([r["p_chosen_full"] for r in rows]))
    s["s_conv_full"] = float(np.mean([r["p_max_full"] for r in rows]))
    s["first_shot_hit"] = rows[0]["is_hit"]
    s["frac_exact_board"] = float(np.mean([r["method"] != "IS" for r in rows]))
    s["frac_exact_full"] = float(np.mean([r["method_full"] != "IS" for r in rows]))
    return s


# ------------------------------------------------------------------------------------------------ statistics
POOL_COLS = ["_n", "is_hit", "p_chosen", "p_max", "p_chosen_full", "p_max_full", "eig_chosen", "eig_max",
             "eig_chosen_full", "eig_max_full", "_s0"]


def _pooled_from_sums(T):
    n, h, pc, pm, pcf, pmf, ec, em, ecf, emf, s0 = [T[..., i] for i in range(T.shape[-1])]
    with np.errstate(divide="ignore", invalid="ignore"):
        s, s0m = h / n, s0 / n
        spb, scb, spf, scf = pc / n, pm / n, pcf / n, pmf / n
        d = {"s": s, "s0": s0m, "Gamma": np.log2(s / s0m),
             "Gamma_shots": np.log2(spb / s0m), "Gamma_q": np.log2(spf / spb), "luck_full": np.log2(s / spf),
             "Gamma_conv_star_board": np.log2(scb / s0m), "extra_info_board": np.log2(s / spb),
             "conv_loss_board": np.log2(spb / scb),
             "Gamma_conv_star_full": np.log2(scf / s0m), "conv_loss_full": np.log2(spf / scf),
             "acq_ratio_board": ec / em, "acq_ratio_full": ecf / emf,
             "s_pred_board": spb, "s_conv_board": scb, "s_pred_full": spf, "s_conv_full": scf,
             "excess_hit_full": s - spf, "excess_hit_board": s - spb}
        d["eps_conv_board"] = d["Gamma"] / d["Gamma_conv_star_board"]
        d["eps_conv_full"] = d["Gamma"] / d["Gamma_conv_star_full"]
    return d


def pooled(moves, cluster_col, seed=2027, return_boot=False):
    m = moves.assign(_n=1)
    agg = m.groupby(cluster_col)[POOL_COLS].sum().values.astype(float)
    est = _pooled_from_sums(agg.sum(0))
    rng = np.random.default_rng(seed)
    C = agg.shape[0]
    W = rng.multinomial(C, np.ones(C) / C, size=BOOT)
    bs = _pooled_from_sums(W @ agg)
    out = {}
    for k in est:
        v = bs[k][np.isfinite(bs[k])]
        out[k] = {"est": float(est[k]), "lo": float(np.percentile(v, 2.5)) if len(v) else float("nan"),
                  "hi": float(np.percentile(v, 97.5)) if len(v) else float("nan")}
    out["n_shots"] = int(len(moves)); out["n_clusters"] = int(C)
    if return_boot:
        return out, est, bs
    return out


def boot_mean(values, clusters, seed=2027):
    return A.cluster_bootstrap(np.asarray(values, float), np.asarray(clusters), B_=BOOT, seed=seed)


def group_summary(M, G, Q, cluster_col):
    d = {"n_games": int(len(G)), "players": sorted(G.player.unique().tolist())}
    d["pooled"] = pooled(M, cluster_col)
    for k in ["won", "n_shots", "misses", "n_questions", "q_bits_realized", "q_bits_expected", "q_redundant",
              "shot_bits_full", "R_bits", "frac_argmax_p", "first_shot_hit"]:
        if k in G:
            d[k] = boot_mean(G[k].values, G[cluster_col].values)
    if Q is not None and len(Q):
        d["bits_per_question"] = boot_mean(Q.bits_realized.values, Q[cluster_col].values)
        d["exp_bits_per_question"] = boot_mean(Q.bits_expected.values, Q[cluster_col].values)
        d["q_kinds"] = Q.groupby(["kind", "ship"]).size().to_dict() if "ship" in Q else {}
        d["q_kinds"] = {f"{k[0]}:{k[1]}": int(v) for k, v in d["q_kinds"].items()}
        d["q_single_tile_frac"] = float(((Q.kind == "tiles") & (Q.n_tiles == 1)).mean())
    won = G[G.won == 1]
    if len(won):
        d["info_split_won"] = {"R_bits": float(won.R_bits.mean()), "shot_bits": float(won.shot_bits_full.mean()),
                               "question_bits": float(won.q_bits_realized.mean()),
                               "max_abs_identity_error": float(np.max(np.abs(won.R_bits - won.shot_bits_full - won.q_bits_realized)))}
    return d


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-test", action="store_true")
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument("--refresh-refs", action="store_true")
    ap.add_argument("--reuse-ai", action="store_true", help="reuse out/ai_*.csv instead of re-analysing AI games")
    ap.add_argument("--multimodel", action="store_true",
                    help="include the multi-model players m<c><set><cond><k>; write AI outputs to exp/p3/multimodel/out/")
    a = ap.parse_args()
    global OUTW
    if a.multimodel:
        OUTW = MM_DIR / "out"
        OUTW.mkdir(exist_ok=True)
    att = load_attempts(a.include_test, a.multimodel)
    inc = [x for x in att if not x["complete"]]
    att = [x for x in att if x["complete"]]
    if a.reuse_ai and (OUTW / "ai_games.csv").exists():
        M = pd.read_csv(OUTW / "ai_moves.csv"); Q = pd.read_csv(OUTW / "ai_questions.csv"); G = pd.read_csv(OUTW / "ai_games.csv")
    else:
        M, Q, G = analyse(att, a.procs, cache=True)
        M.to_csv(OUTW / "ai_moves.csv", index=False); Q.to_csv(OUTW / "ai_questions.csv", index=False)
        G.to_csv(OUTW / "ai_games.csv", index=False)
    # reference agents (cached)
    rp = OUT / "ref_nq_moves.csv"
    refs = sorted(load_refs(), key=lambda r: (r["agent"] != "qa_noisy_info", r["agent"] != "qa_noisy"))  # slow first
    if refs and (a.refresh_refs or not rp.exists()):
        RM, RQ, RG = analyse(refs, a.procs)
        RM.to_csv(rp, index=False); RQ.to_csv(OUT / "ref_nq_questions.csv", index=False)
        RG.to_csv(OUT / "ref_nq_games_metrics.csv", index=False)
    if rp.exists():
        RM = pd.read_csv(rp); RQ = pd.read_csv(OUT / "ref_nq_questions.csv"); RG = pd.read_csv(OUT / "ref_nq_games_metrics.csv")
    else:
        RM = RQ = RG = None
    # humans (board posterior only)
    HM = pd.read_csv(OUT / "human_moves.csv"); HG = pd.read_csv(OUT / "human_games.csv")
    s0r = dict(zip(HG.round_id, HG.s0))
    HM = HM.assign(_s0=HM.round_id.map(s0r), p_chosen_full=HM.p_chosen, p_max_full=HM.p_max,
                   eig_chosen_full=HM.eig_chosen, eig_max_full=HM.eig_max)
    S = json.load(open(SEC))
    src2cfg = {v["source"]: v["cfg"] for v in S.values() if v["set"] == "H"}
    HG = HG.assign(misses=HG.n_shots - HG.hits, player=HG.captain, game=HG.round_id, condition="Human",
                   R_bits=[revealable_bits(src2cfg[b], json.loads(L)) for b, L in zip(HG.board, HG.lengths)])
    HG["shot_bits_full"] = HG.realized_bits
    HG["first_shot_hit"] = HM.groupby("round_id").is_hit.first().reindex(HG.round_id).values
    HG["q_bits_realized"] = np.nan
    s0g = dict(zip(G.game, G.s0))
    M = M.assign(_s0=M.game.map(s0g))
    if RM is not None:
        RM = RM.assign(_s0=RM.game.map(dict(zip(RG.game, RG.s0))))

    summ = {"n_ai_games": int(len(G)), "incomplete_excluded": len(inc), "groups": {}}
    groups = []
    hum = group_summary(HM.assign(captain=HM.captain), HG.assign(captain=HG.captain), None, "captain")
    hum_b = group_summary(HM, HG.assign(board=HG.board), None, "board")
    hum["pooled_boardCI"] = hum_b["pooled"]
    summ["groups"]["Human/H(free-text, 92.5%)"] = hum
    for (cond, st), sub in G.groupby(["condition", "set"]):
        msub = M[(M.condition == cond) & (M.set == st)]
        qsub = Q[(Q.condition == cond) & (Q.set == st)] if len(Q) else None
        # cluster: board instance (source board)
        summ["groups"][f"{cond}/{st}"] = group_summary(msub, sub, qsub, "source")
        groups.append(f"{cond}/{st}")
    if RG is not None:
        for (cond, st), sub in RG.groupby(["condition", "set"]):
            msub = RM[(RM.condition == cond) & (RM.set == st)]
            qsub = RQ[(RQ.condition == cond) & (RQ.set == st)] if len(RQ) else None
            summ["groups"][f"{cond}/{st}"] = group_summary(msub, sub, qsub, "source")
    # attainable Gamma* per channel and board set (best reference by pooled Gamma)
    def ref_gamma(agents, st):
        best = None
        for ag in agents:
            k = f"REF-{ag}/{st}"
            if k in summ["groups"]:
                g = summ["groups"][k]["pooled"]["Gamma"]["est"]
                if best is None or g > best[1]:
                    best = (ag, g)
        return best
    star = {}
    for st in ("H", "F"):
        star[f"exact_q/{st}"] = ref_gamma(["qa_exact", "qa_exact_info"], st)
        star[f"shots_only/{st}"] = ref_gamma(["greedy"], st)
        star[f"noisy_q/{st}"] = ref_gamma(["qa_noisy", "qa_noisy_info"], st)
    summ["Gamma_star_ref"] = star
    chan = {"AI-A/H": "exact_q/H", "AI-B/H": "exact_q/H", "AI-B/F": "exact_q/F", "Human/H(free-text, 92.5%)": "noisy_q/H",
            "AI-Bss/H": "exact_q/H", "AI-Bss/T": "exact_q/H"}
    for k, g in summ["groups"].items():
        st = "H" if ("/H" in k or "/N" in k or "/Q" in k or "/T" in k or "/P" in k) else "F"
        cand = chan.get(k)
        if cand is None and "/N" in k:
            cand = f"shots_only/{st}"
        if cand is None and ("/Q" in k or "/P" in k):
            cand = f"noisy_q/{st}"
        if cand is None:
            cand = f"exact_q/{st}"
        gs = {}
        for lab, ck in (("own_channel", cand), ("shots_only", f"shots_only/{st}"), ("exact_q", f"exact_q/{st}")):
            if star.get(ck):
                gs[lab] = {"ref": star[ck][0], "Gamma_star": star[ck][1],
                           "eps": {kk: g["pooled"]["Gamma"][kk] / star[ck][1] for kk in ("est", "lo", "hi")}}
        g["eps_ref"] = gs
        g["Gamma_ceiling"] = float(math.log2(1 / g["pooled"]["s0"]["est"]))
        g["eps_ceiling"] = {kk: g["pooled"]["Gamma"][kk] / g["Gamma_ceiling"] for kk in ("est", "lo", "hi")}
    # paired per-board comparisons on the human boards: log2(s_X / s_human) per board, board bootstrap
    hb = HM.groupby("board").is_hit.agg(["sum", "count"])
    paired = {}
    for k in groups + ([f"REF-{x}/H" for x in ("greedy", "qa_exact", "qa_exact_info", "qa_noisy", "qa_noisy_info")] if RM is not None else []):
        cond, st = k.split("/")
        if st not in ("H", "N", "Q", "T", "P"):
            continue
        src = (RM if cond.startswith("REF-") else M)
        sub = src[(src.condition == cond) & (src.set == st)]
        if not len(sub):
            continue
        ab = sub.groupby("source").is_hit.agg(["sum", "count"])
        common = ab.index.intersection(hb.index)
        d = np.array([math.log2((ab.loc[b, "sum"] / ab.loc[b, "count"]) / (hb.loc[b, "sum"] / hb.loc[b, "count"])) for b in common])
        paired[k] = boot_mean(d, np.array(common))
        paired[k]["n_boards"] = int(len(common))
    summ["paired_vs_humans_log2_s_ratio"] = paired
    # condition differences with independent cluster bootstraps (contamination check H vs F, A vs B)
    def _boot(cond, st, seed):
        src = RM if cond.startswith("REF-") else M
        sub = src[(src.condition == cond) & (src.set == st)]
        return pooled(sub, "source", seed=seed, return_boot=True)
    diffs = {}
    pairs = [("AI-B", "H", "AI-B", "F"), ("AI-B", "H", "AI-A", "H"), ("AI-B", "N", "AI-A", "N"),
             ("AI-B", "Q", "AI-A", "Q"), ("AI-B", "H", "AI-B", "Q"), ("AI-A", "H", "AI-A", "Q"),
             ("AI-B", "Q", "AI-B", "N"), ("AI-A", "Q", "AI-A", "N"), ("AI-Bss", "H", "AI-B", "H"),
             ("AI-Bss", "T", "AI-B", "F"), ("AI-Bss", "H", "AI-A", "H"),
             ("AI-A", "P", "AI-A", "Q"), ("AI-B", "P", "AI-B", "Q"), ("AI-A", "H", "AI-A", "P"),
             ("AI-B", "H", "AI-B", "P"), ("AI-B", "P", "AI-A", "P"), ("AI-A", "T", "AI-A", "H")]
    if a.multimodel:   # per model: B vs A on P, T vs P (contamination, channel-confounded), each vs the opus-5-5 subagent runs
        for lab in sorted(set(MM_LABELS.values())):
            pairs += [(f"AI-B[{lab}]", "P", f"AI-A[{lab}]", "P"), (f"AI-A[{lab}]", "T", f"AI-A[{lab}]", "P"),
                      (f"AI-A[{lab}]", "P", "AI-A", "P"), (f"AI-B[{lab}]", "P", "AI-B", "P"), (f"AI-A[{lab}]", "T", "AI-A", "T"),
                      (f"AI-A[{lab}]", "T", "AI-A", "H")]
    for c1, s1, c2, s2 in pairs:
        if f"{c1}/{s1}" not in summ["groups"] or f"{c2}/{s2}" not in summ["groups"]:
            continue
        _, e1, b1 = _boot(c1, s1, 11); _, e2, b2 = _boot(c2, s2, 12)
        _cs = {"N": "shots_only/H", "Q": "noisy_q/H", "P": "noisy_q/H", "T": "exact_q/H", "H": "exact_q/H", "F": "exact_q/F"}
        g1 = star.get(_cs[s1]); g2 = star.get(_cs[s2])
        d = {}
        for k in ("Gamma", "luck_full", "Gamma_q", "Gamma_shots", "s"):
            v = b1[k] - b2[k]
            d[k] = {"est": float(e1[k] - e2[k]), "lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5))}
        if g1 and g2:
            v = b1["Gamma"] / g1[1] - b2["Gamma"] / g2[1]
            d["eps_vs_channel_ref"] = {"est": float(e1["Gamma"] / g1[1] - e2["Gamma"] / g2[1]),
                                       "lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5))}
        diffs[f"{c1}/{s1} - {c2}/{s2}"] = d
    summ["condition_differences"] = diffs
    # ---- same-session contamination test (tB1: T = rotated/reflected human boards vs H = the same boards as
    # published, alternating t01,h01,t02,h02,... in one session). Paired by source board; board bootstrap.
    tt = M[(M.condition == "AI-Bss") & (M.set == "T")]; th = M[(M.condition == "AI-Bss") & (M.set == "H")]
    if len(tt) and len(th):
        aT = tt.assign(_n=1).groupby("source")[POOL_COLS].sum(); aH = th.assign(_n=1).groupby("source")[POOL_COLS].sum()
        common = aT.index.intersection(aH.index)
        XT, XH = aT.loc[common].values.astype(float), aH.loc[common].values.astype(float)
        eT, eH = _pooled_from_sums(XT.sum(0)), _pooled_from_sums(XH.sum(0))
        rng = np.random.default_rng(31)
        W = rng.multinomial(len(common), np.ones(len(common)) / len(common), size=BOOT)
        bT, bH = _pooled_from_sums(W @ XT), _pooled_from_sums(W @ XH)
        th_test = {"n_boards": int(len(common)), "shots_T": int(XT[:, 0].sum()), "shots_H": int(XH[:, 0].sum())}
        for k in ("s", "Gamma", "luck_full", "Gamma_q", "Gamma_shots", "s_pred_full"):
            v = bH[k] - bT[k]
            th_test[k] = {"H": float(eH[k]), "T": float(eT[k]), "diff_H_minus_T": {
                "est": float(eH[k] - eT[k]), "lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5))},
                "p_boot_two_sided": float(min(1.0, 2 * min((v <= 0).mean(), (v >= 0).mean())))}
        # per-board shots and misses
        gT = G[(G.condition == "AI-Bss") & (G.set == "T")].set_index("source"); gH = G[(G.condition == "AI-Bss") & (G.set == "H")].set_index("source")
        for k in ("n_shots", "misses", "n_questions"):
            d = (gH.loc[common, k] - gT.loc[common, k]).values.astype(float)
            th_test[f"per_board_diff_{k}_H_minus_T"] = boot_mean(d, np.array(common))
            th_test[f"total_{k}"] = {"H": int(gH.loc[common, k].sum()), "T": int(gT.loc[common, k].sum())}
        # exact sign-flip permutation test on per-board shots difference
        d = (gH.loc[common, "n_shots"] - gT.loc[common, "n_shots"]).values.astype(float)
        import itertools
        obs_ = abs(d.sum()); cnt = 0; tot = 0
        for signs in itertools.product((1, -1), repeat=len(d)):
            tot += 1; cnt += abs((np.array(signs) * d).sum()) >= obs_ - 1e-9
        th_test["signflip_p_shots"] = cnt / tot
        th_test["order_note"] = ("game ids alternate t01,h01,t02,h02,... but H and T ids were permuted independently: the T copy "
                                 "preceded its H twin for 9 of 18 source boards (counterbalanced, not T-first); see bs_analysis.py")
        summ["same_session_TH_test"] = th_test
    # ---- humans vs AI on the SAME boards: board-cluster bootstrap of pooled Gamma (both groups resampled by board)
    hsum = HM.assign(_n=1).groupby("board")[POOL_COLS].sum()
    pb = {}
    for k in groups:
        cond, st = k.split("/")
        if st not in ("H", "N", "Q", "T", "P"):
            continue
        sub = M[(M.condition == cond) & (M.set == st)]
        a_ = sub.assign(_n=1).groupby("source")[POOL_COLS].sum()
        common = a_.index.intersection(hsum.index)
        XA, XHm = a_.loc[common].values.astype(float), hsum.loc[common].values.astype(float)
        eA, eHm = _pooled_from_sums(XA.sum(0)), _pooled_from_sums(XHm.sum(0))
        rng = np.random.default_rng(41)
        W = rng.multinomial(len(common), np.ones(len(common)) / len(common), size=BOOT)
        bA, bHm = _pooled_from_sums(W @ XA), _pooled_from_sums(W @ XHm)
        d = {}
        for kk, (ka, kh) in {"Gamma": ("Gamma", "Gamma"), "Gamma_shots": ("Gamma_shots", "Gamma_shots"),
                             "conv_loss_board": ("conv_loss_board", "conv_loss_board"),
                             "acq_ratio_board": ("acq_ratio_board", "acq_ratio_board")}.items():
            v = bA[ka] - bHm[kh]
            d[kk] = {"AI": float(eA[ka]), "human": float(eHm[kh]), "diff": {"est": float(eA[ka] - eHm[kh]),
                     "lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5))}}
        v = bA["Gamma"] / bHm["Gamma"]
        d["Gamma_ratio_AI_over_human"] = {"est": float(eA["Gamma"] / eHm["Gamma"]), "lo": float(np.percentile(v, 2.5)),
                                          "hi": float(np.percentile(v, 97.5))}
        # humans' board-predicted (shots-only proxy) control vs AI on N
        v = bA["Gamma"] - bHm["Gamma_shots"]
        d["Gamma_minus_human_Gamma_shots"] = {"est": float(eA["Gamma"] - eHm["Gamma_shots"]),
                                              "lo": float(np.percentile(v, 2.5)), "hi": float(np.percentile(v, 97.5))}
        d["n_boards"] = int(len(common))
        pb[k] = d
    summ["paired_board_bootstrap_vs_humans"] = pb
    # ---- per-player breakdown
    pp = {}
    for (pl, st), sub in G.groupby(["player", "set"]):
        msub = M[(M.player == pl) & (M.set == st)]
        qsub = Q[(Q.player == pl) & (Q.set == st)] if len(Q) else Q
        P = pooled(msub, "source")
        pp[f"{pl}/{st}"] = {"condition": sub.condition.iloc[0], "games": int(len(sub)), "won": int(sub.won.sum()),
                            "shots": int(sub.n_shots.sum()), "misses": int(sub.misses.sum()),
                            "questions": int(sub.n_questions.sum()),
                            "bits_per_question": float(qsub.bits_realized.mean()) if len(qsub) else None,
                            "s": P["s"]["est"], "Gamma": P["Gamma"], "luck_full": P["luck_full"]["est"],
                            "conv_loss_full": P["conv_loss_full"]["est"]}
    summ["per_player"] = pp
    # human shots-only baseline (for set N): board-predicted control, and board-luck-adjusted by the
    # question-free reference's residual on the same boards
    hp = hum["pooled"]
    gref = summ["groups"].get("REF-greedy/H", {}).get("pooled")
    summ["human_shots_only_baseline"] = {
        "Gamma_shots(board-predicted)": hp["Gamma_shots"],
        "residual_humans(questions+luck)": hp["extra_info_board"],
        "null_residual_greedy_same_boards": gref["extra_info_board"] if gref else None,
        "Gamma_shots_luck_adjusted_est": (hp["Gamma_shots"]["est"] + gref["extra_info_board"]["est"]) if gref else None,
        "note": "humans' shots were partly steered by question answers, so their board-predicted control is a "
                "lower-bound-type proxy for what they would achieve without questions; the AI set N measures the AI "
                "analogue directly."}
    summ["posterior_methods"] = {"ai_board": M.method.value_counts().to_dict(), "ai_full": M.method_full.value_counts().to_dict(),
                                 "human": HM.method.value_counts().to_dict() if "method" in HM else None}
    json.dump(summ, open(OUTW / "ai_summary.json", "w"), indent=1, default=float)
    write_tables(summ)
    print(open(OUTW / "ai_tables.md").read())


def f(d, p=3):
    if d is None:
        return "–"
    return f"{d['est']:.{p}f} [{d['lo']:.{p}f}, {d['hi']:.{p}f}]"


def write_tables(S):
    order = ["Human/H(free-text, 92.5%)"] + sorted(k for k in S["groups"] if k.startswith("AI")) + \
            sorted(k for k in S["groups"] if k.startswith("REF")) + \
            sorted(k for k in S["groups"] if not (k.startswith("AI") or k.startswith("REF") or k.startswith("Human")))
    L = ["## Table 1 — outcomes per game (means; 95% cluster-bootstrap CI: humans by captain, others by board)", "",
         "| group | games | win | shots | misses | questions | question bits (realised) | bits/question | single-tile q | R bits/board |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k in order:
        g = S["groups"][k]
        L.append(f"| {k} | {g['n_games']} | {f(g['won'], 2)} | {f(g['n_shots'], 1)} | {f(g['misses'], 1)} | "
                 f"{f(g.get('n_questions'), 1) if 'n_questions' in g else '–'} | "
                 f"{f(g.get('q_bits_realized'), 1) if g.get('q_bits_realized') and np.isfinite(g['q_bits_realized']['est']) else '–'} | "
                 f"{f(g.get('bits_per_question'), 2) if 'bits_per_question' in g else '–'} | "
                 f"{(format(g['q_single_tile_frac'], '.2f') if 'q_single_tile_frac' in g else '–')} | {g['R_bits']['est']:.1f} |")
    L += ["", "## Table 2 — goal G1 control, shot-pooled (bits per shot)", "",
          "Gamma = Gamma_shots + Gamma_q + residual (exact identity). Humans: Gamma_q is not observable "
          "(free-text answers); their residual = question benefit + luck.", "",
          "| group | shots | s | s0 | Gamma | Gamma_shots | Gamma_q | residual log2(s/s_pred,full) | Gamma*_conv (full) | eps_conv | conv. loss | acq. ratio |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in order:
        P = S["groups"][k]["pooled"]
        hum = k.startswith("Human")
        L.append(f"| {k} | {P['n_shots']} | {f(P['s'])} | {P['s0']['est']:.3f} | **{f(P['Gamma'])}** | {f(P['Gamma_shots'])} | "
                 f"{'–' if hum else f(P['Gamma_q'])} | {f(P['luck_full'])} | {f(P['Gamma_conv_star_full'])} | {f(P['eps_conv_full'])} | "
                 f"{f(P['conv_loss_full'])} | {f(P['acq_ratio_full'])} |")
    L += ["", "## Table 3 — identical-to-human definitions (board posterior: shots only), shot-pooled", "",
          "| group | Gamma*_conv (board) | eps_conv (board) | extra-info term log2(s/s_pred) | conversion loss | acq. ratio | frac. shots at argmax p |",
          "|---|---|---|---|---|---|---|"]
    for k in order:
        g = S["groups"][k]; P = g["pooled"]
        L.append(f"| {k} | {f(P['Gamma_conv_star_board'])} | {f(P['eps_conv_board'])} | {f(P['extra_info_board'])} | "
                 f"{f(P['conv_loss_board'])} | {f(P['acq_ratio_board'])} | {g['frac_argmax_p']['est']:.2f} |")
    L += ["", "## Table 4 — efficiency against attainable references (Gamma / Gamma*_ref; reference = best Bayes agent on the same boards)", "",
          "References are myopic Bayes agents, i.e. LOWER bounds on the attainable Gamma*; eps > 1 means the group beats them. "
          "The hard per-shot ceiling is Gamma_max = log2(1/s0) (every shot a hit).", "",
          "| group | own channel: ref, Gamma* | eps | shots-only greedy Gamma* | eps vs shots-only | exact-question Gamma* | eps vs exact-q | Gamma_max | Gamma/Gamma_max |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k in order:
        e = S["groups"][k].get("eps_ref", {})
        def cell(lab):
            if lab not in e:
                return "– | –"
            return f"{e[lab]['ref']} {e[lab]['Gamma_star']:.3f} | {f(e[lab]['eps'], 2)}"
        g = S["groups"][k]
        L.append(f"| {k} | {cell('own_channel')} | {cell('shots_only')} | {cell('exact_q')} | {g['Gamma_ceiling']:.3f} | {f(g['eps_ceiling'], 2)} |")
    L += ["", "## Table 5 — paired per-board comparison with humans (same 18 boards): mean over boards of log2(s_group/s_humans)", "",
          "| group | boards | log2 ratio [95% CI, board bootstrap] |", "|---|---|---|"]
    for k, v in S["paired_vs_humans_log2_s_ratio"].items():
        L.append(f"| {k} | {v['n_boards']} | {f(v)} |")
    L += ["", "## Table 6 — information split for won games (bits per board; exact identity R = shot bits + question bits)", "",
          "| group | R | shot bits | question bits | max identity error |", "|---|---|---|---|---|"]
    for k in order:
        i = S["groups"][k].get("info_split_won")
        if i and not k.startswith("Human") and "noisy" not in k and not k.endswith("/Q"):
            L.append(f"| {k} | {i['R_bits']:.2f} | {i['shot_bits']:.2f} | {i['question_bits']:.2f} | {i['max_abs_identity_error']:.3f} |")
    L += ["", "## Table 7 — condition differences (independent board-cluster bootstraps)", "",
          "| difference | Gamma | residual (luck_full) | Gamma_q | Gamma_shots | eps vs own-channel ref |", "|---|---|---|---|---|---|"]
    for k, d in S.get("condition_differences", {}).items():
        L.append(f"| {k} | {f(d['Gamma'])} | {f(d['luck_full'])} | {f(d['Gamma_q'])} | {f(d['Gamma_shots'])} | {f(d.get('eps_vs_channel_ref'), 2)} |")
    if "same_session_TH_test" in S:
        t = S["same_session_TH_test"]
        L += ["", "## Table 8 — same-session contamination test (tB1; T = symmetry-transformed vs H = published boards; paired by board, board bootstrap)", "",
              f"boards {t['n_boards']}; shots T {t['shots_T']}, H {t['shots_H']}; sign-flip p (per-board shots) = {t['signflip_p_shots']:.3f}", "",
              "| quantity | T | H | H − T [95% CI] | p (boot) |", "|---|---|---|---|---|"]
        for k in ("s", "Gamma", "Gamma_shots", "Gamma_q", "luck_full"):
            L.append(f"| {k} | {t[k]['T']:.3f} | {t[k]['H']:.3f} | {f(t[k]['diff_H_minus_T'])} | {t[k]['p_boot_two_sided']:.3f} |")
        for k in ("n_shots", "misses", "n_questions"):
            L.append(f"| per-board {k} | {t['total_'+k]['T']} (total) | {t['total_'+k]['H']} (total) | {f(t['per_board_diff_'+k+'_H_minus_T'], 2)} (mean per board) | |")
    L += ["", "## Table 9 — humans vs AI on the same boards (both resampled by board; pooled)", "",
          "| AI group | boards | Gamma AI | Gamma humans | diff [95% CI] | ratio AI/human [95% CI] | AI Gamma − human Gamma_shots (shots-only proxy) |",
          "|---|---|---|---|---|---|---|"]
    for k, d in S.get("paired_board_bootstrap_vs_humans", {}).items():
        L.append(f"| {k} | {d['n_boards']} | {d['Gamma']['AI']:.3f} | {d['Gamma']['human']:.3f} | {f(d['Gamma']['diff'])} | "
                 f"{f(d['Gamma_ratio_AI_over_human'], 2)} | {f(d['Gamma_minus_human_Gamma_shots'])} |")
    L += ["", "## Table 10 — per player", "", "| player/set | condition | games | won | shots | misses | questions | bits/q | s | Gamma [CI] | residual | conv. loss |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, d in S.get("per_player", {}).items():
        bq = "–" if d["bits_per_question"] is None or not np.isfinite(d["bits_per_question"]) else f"{d['bits_per_question']:.2f}"
        L.append(f"| {k} | {d['condition']} | {d['games']} | {d['won']} | {d['shots']} | {d['misses']} | {d['questions']} | {bq} | "
                 f"{d['s']:.3f} | {f(d['Gamma'])} | {d['luck_full']:.3f} | {d['conv_loss_full']:.3f} |")
    hb = S["human_shots_only_baseline"]
    L += ["", "## Human shots-only baseline (comparator for set N)", "",
          f"* board-predicted human control Gamma_shots = {f(hb['Gamma_shots(board-predicted)'])} bits/shot",
          f"* human residual (questions + luck) = {f(hb['residual_humans(questions+luck)'])}; "
          f"question-free greedy residual on the same boards = {f(hb['null_residual_greedy_same_boards'])}",
          f"* luck-adjusted human shots-only estimate = {hb['Gamma_shots_luck_adjusted_est']:.3f}" if hb["Gamma_shots_luck_adjusted_est"] is not None else "",
          "", f"Gamma*_ref (best reference per channel/board set): {json.dumps(S['Gamma_star_ref'])}",
          f"Posterior methods (shots): {json.dumps(S['posterior_methods'])}"]
    open(OUTW / "ai_tables.md", "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
