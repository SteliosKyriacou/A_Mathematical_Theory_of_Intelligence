"""Round-2: answer-conditioned human posterior and question-quality measures (humans and AI players).

1. Humans: the 1,033 free-text questions are translated into the referee's formal forms (r2_translate.py; 691 of
   the 1,011 answered questions are expressible, 98.6-99.1 % agreement of the program with the gold answer on the true
   board). The Spotter's actual answer enters the posterior as a noisy likelihood factor (eps = 0.075, the Spotter
   gold error rate; sensitivity eps = 0.15); untranslatable questions are not used. analysis_common.analyze_game then
   gives per shot the board posterior (as before) and the answer-conditioned ("full") posterior -> the same
   decomposition as for the agent: Gamma = Gamma_shots + Gamma_q + luck_full, conversion loss log2(s_pred_full/s_conv_full).
2. Question measures, for every formal question (humans: translated ones; agents: all), computed under the
   posterior just before the question (conditioned on all earlier shots and answers):
     p_yes                       P(true answer = yes)
     EIG_eps                     H2(p_yes(1-eps) + (1-p_yes) eps) - H2(eps)   (Shannon bits about the board; Grand et al.
                                 use eps = 0.1 -> max 0.531)
     PG_eps (probability gain)   sum_a P(a) max_x p(x | a) - max_x p(x)          (Nelson 2005; hit goal G1)
     Linf_eps (order-infinity)   log2( sum_a P(a) max_x p(x | a) / max_x p(x) )  = g-leakage of the answer for the
                                 hit gain function (min-entropy / Renyi-infinity family; the Gamma currency of P1)
     WC_eps (worst case)         maximal leakage of the question channel on the current support:
                                 log2(2(1-eps)) if 0 < p_yes < 1, else 0 (P1 worst-case bits; 1 bit exact)
   eps in {0 (exact), 0.075, 0.1}; the agent's actual channel is exact (H/T/F) or 0.075 (Q).
Outputs: out/r2/human_full_moves.csv, human_full_questions.csv, q_measures_{human,ai}.csv
Usage: python r2_human_full.py [--procs 14] [--eps 0.075] [--part human|qm_human|qm_ai|all]
"""
import argparse
import json
import math
import os
from multiprocessing import Pool
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd
import bs_core as B
import bs_exact as E
import analysis_common as A
import r2_translate as TR

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "r2"
OUT.mkdir(parents=True, exist_ok=True)
EPS_LIST = (0.0, 0.075, 0.1)


def human_steps(eps):
    """per game: steps with translated questions as noisy formal answers (Spotter answer), rest as 'nlq'."""
    Q = TR.load()
    man = json.load(open(HERE / "r2_translations_manual.json"))
    games = [json.loads(l) for l in open(HERE / "data/human_games.jsonl")]
    qi = 0
    out = []
    meta = []
    for g in games:
        steps = []
        for e in g["events"]:
            if e["type"] == "shot":
                steps.append(("shot", B.parse_tile(e["tile"])))
            elif e["type"] == "question":
                q = Q[qi]
                assert q["round_id"] == g["round_id"] and q["text"] == e["text"]
                tr = man.get(str(qi)) or TR.auto(q)[0]
                c = TR.compile_tr(tr, q) if tr else None
                ans = q["answer"] if q["answer"] in ("yes", "no") else None
                info = {"qi": qi, "round_id": g["round_id"], "tr": tr, "answered": ans is not None,
                        "formal": c is not None, "gold_answer": q["gold_answer"], "spotter_answer": q["answer"]}
                if c is not None and ans is not None:
                    fq, neg = c
                    a = (ans == "yes") ^ neg
                    truth = bool(B.question_truth(np.array(g["cfg"]), fq)[0])
                    info.update(kind=fq[0], answer_formal=int(a), truth_formal=int(truth))
                    steps.append(("q", (fq[0], fq[1], fq[2], a, eps)))
                else:
                    steps.append(("nlq", None))
                meta.append(info)
                qi += 1
        out.append({"round_id": g["round_id"], "board": g["board"], "captain": g["captain"], "cfg": tuple(g["cfg"]),
                    "lengths": tuple(g["lengths"]), "steps": steps})
    return out, meta


def _hjob(a):
    i, g = a
    q = []
    rows = A.analyze_game(g["cfg"], g["lengths"], g["steps"], seed=40_000 + i, full=True, qrows=q)
    return rows, q


def run_human(procs, eps):
    games, meta = human_steps(eps)
    with Pool(procs) as p:
        res = p.map(_hjob, list(enumerate(games)), chunksize=1)
    mv, qs = [], []
    for g, (rows, q) in zip(games, res):
        k = {"round_id": g["round_id"], "board": g["board"], "captain": g["captain"]}
        mv += [dict(r, **k) for r in rows]
        qs += [dict(x, **k) for x in q]
    tag = f"_eps{eps}"
    pd.DataFrame(mv).to_csv(OUT / f"human_full_moves{tag}.csv", index=False)
    pd.DataFrame(qs).to_csv(OUT / f"human_full_questions{tag}.csv", index=False)
    pd.DataFrame(meta).to_csv(OUT / "human_question_translation.csv", index=False)
    print("human full posterior done", len(mv), "shots", len(qs), "formal questions")


# ------------------------------------------------------------------------------------------- question measures
def _maxp(obs, rng):
    try:
        t = E.posterior_tables(obs, rng, n_is=200_000)
    except ValueError:
        return None
    return float(np.nanmax(t["hit"]))


def q_measures_game(args):
    gid, cfg, lengths, steps, seed = args
    rng = np.random.default_rng(seed)
    obs = B.Obs(lengths)
    out = []
    nq = 0
    for kind, val in steps:
        if kind == "shot":
            obs.add_shot(val, B.shot_outcome(cfg, obs.hits, val))
            continue
        if kind != "q":
            continue
        nq += 1
        py = A._question_prob(obs, val, rng, 200_000)
        m0 = _maxp(obs, rng)
        r = {"id": gid, "q_index": nq, "kind": val[0], "p_yes": py, "maxp0": m0,
             "eps_actual": E._qeps(val), "n_revealed": bin(obs.revealed).count("1")}
        for eps in EPS_LIST:
            pa = py * (1 - eps) + (1 - py) * eps          # P(observed answer = yes)
            r[f"EIG_{eps}"] = A.h2(pa) - A.h2(eps)
            r[f"WC_{eps}"] = (math.log2(2 * (1 - eps)) if 1e-12 < py < 1 - 1e-12 else 0.0)
            exp_max = 0.0
            for ans, pr in ((True, pa), (False, 1 - pa)):
                if pr < 1e-12:
                    continue
                o2 = obs.copy()
                o2.questions = list(obs.questions) + [(val[0], val[1], val[2], ans) + ((eps,) if eps > 0 else ())]
                m = _maxp(o2, rng)
                if m is None:      # exact answer impossible under the posterior (pr would be 0)
                    continue
                exp_max += pr * m
            r[f"PG_{eps}"] = exp_max - m0
            r[f"Linf_{eps}"] = math.log2(exp_max / m0) if exp_max > 0 else float("nan")
        out.append(r)
        obs.questions.append(val)
    return out


def run_qm(items, procs, name):
    with Pool(procs) as p:
        res = p.map(q_measures_game, items, chunksize=1)
    df = pd.DataFrame([r for x in res for r in x])
    df.to_csv(OUT / f"q_measures_{name}.csv", index=False)
    print(name, "question measures:", len(df))
    return df


def qm_items_human(eps):
    games, _ = human_steps(eps)
    return [(g["round_id"], g["cfg"], g["lengths"], g["steps"], 50_000 + i) for i, g in enumerate(games)]


def qm_items_ai(players=None):
    import analyze_ai as AI
    att = [a for a in AI.load_attempts() if a["complete"] and any(k == "q" for k, _ in a["steps"])
           and (players is None or a["player"] in players)]
    return [(f"{a['player']}|{a['game']}", a["cfg"], a["lengths"], a["steps"], 60_000 + i) for i, a in enumerate(att)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=14)
    ap.add_argument("--eps", type=float, default=0.075)
    ap.add_argument("--part", default="all")
    a = ap.parse_args()
    if a.part in ("human", "all"):
        run_human(a.procs, a.eps)
    if a.part in ("qm_human", "all"):
        run_qm(qm_items_human(a.eps), a.procs, "human")
    if a.part in ("qm_ai", "all"):
        run_qm(qm_items_ai(), a.procs, "ai")
    if a.part == "qm_tA":      # round-2 reasoning-only T players (run after their games end)
        run_qm(qm_items_ai({"tA1", "tA2", "tA3", "tA4"}), a.procs, "ai_tA")
    if a.part == "qm_P":       # round-2 set P (persistent noise) players
        run_qm(qm_items_ai({"pA1", "pA2", "pA3", "pA4", "pB1"}), a.procs, "ai_P")


if __name__ == "__main__":
    main()
