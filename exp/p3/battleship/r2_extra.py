"""Round-2 supplementary analyses for P3 Battleship (written after set P). Output: out/r2_extra.json (+ printed table).

(1) Game-phase composition (R3-M1): pooled Gamma by shot-index bin for humans and every agent group, and the agent's
    Gamma re-weighted to the humans' distribution of shot indices (bins the agent never reached are dropped and the
    weights renormalised; the share of human shots covered is reported). Agent CIs: board bootstrap.
(2) Parallel shot requests (R1 minor 6): reasoning-only players sometimes sent 2-3 shot requests in one assistant turn,
    so the later shots were chosen without the earlier outcomes. These shots are identified from the transcripts
    (exp/p3/transcripts/*.jsonl) and the A groups are re-pooled with them excluded.
(3) Per-game precision, F1 (Grand et al.'s targeting metrics) and win rate for every group (R3-M6a, R2-M5).
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import analyze_ai as AI

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
TR = HERE.parent / "transcripts"
BINS = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 25), (26, 40)]
NB = 10000


def load():
    M = pd.read_csv(OUT / "ai_moves.csv")
    G = pd.read_csv(OUT / "ai_games.csv")
    M = M.merge(G[["player", "game", "s0"]], on=["player", "game"], how="left")
    M["_s0"], M["_n"] = M["s0"], 1
    M["grp"] = M.condition + "/" + M.set
    G["grp"] = G.condition + "/" + G.set
    H = pd.read_csv(OUT / "r2" / "human_full_moves_eps0.075.csv")
    Hg = pd.read_csv(OUT / "human_games.csv")
    H = H.merge(Hg[["round_id", "s0"]], on="round_id", how="left")
    H["_s0"], H["_n"] = H["s0"], 1
    return M, G, H, Hg


def bin_of(t):
    for i, (a, b) in enumerate(BINS):
        if a <= t <= b:
            return i
    return len(BINS) - 1


def phase(M, H):
    H = H.assign(b=H.t.map(bin_of))
    hb = H.groupby("b")[["_n", "is_hit", "_s0"]].sum()
    w = (hb["_n"] / hb["_n"].sum()).reindex(range(len(BINS)), fill_value=0.0)
    out = {"bins": BINS, "human_share_of_shots": w.tolist(),
           "human_Gamma_by_bin": [float(np.log2((hb.loc[i, "is_hit"] / hb.loc[i, "_n"]) / (hb.loc[i, "_s0"] / hb.loc[i, "_n"])))
                                  if i in hb.index else None for i in range(len(BINS))],
           "human_Gamma": float(np.log2(H.is_hit.sum() / H._s0.sum())), "groups": {}}
    rng = np.random.default_rng(2027)
    for g, sub in M.groupby("grp"):
        sub = sub.assign(b=sub.t.map(bin_of))
        boards = sorted(sub.source.unique())
        A = np.zeros((len(boards), len(BINS), 3))
        for (src, b), r in sub.groupby(["source", "b"])[["_n", "is_hit", "_s0"]].sum().iterrows():
            A[boards.index(src), b] = r.values

        def rew(T):     # T: (..., bins, 3)
            n, h, s0 = T[..., 0], T[..., 1], T[..., 2]
            with np.errstate(divide="ignore", invalid="ignore"):
                sb, s0b = h / n, s0 / n
                ok = n > 0
                ww = np.where(ok, w.values, 0.0)
                ww = ww / ww.sum(-1, keepdims=True)
                return np.log2(np.nansum(ww * np.nan_to_num(sb), -1) / np.nansum(ww * np.nan_to_num(s0b), -1)), (w.values * ok).sum(-1)
        tot = A.sum(0)
        est, cov = rew(tot)
        W = rng.multinomial(len(boards), np.ones(len(boards)) / len(boards), size=NB).astype(float)
        bs, _ = rew(np.einsum("rb,bkc->rkc", W, A))
        bs = bs[np.isfinite(bs)]
        out["groups"][g] = {
            "Gamma_pooled": float(np.log2(tot[:, 1].sum() / tot[:, 2].sum())),
            "Gamma_by_bin": [float(np.log2((tot[i, 1] / tot[i, 0]) / (tot[i, 2] / tot[i, 0]))) if tot[i, 0] > 0 and tot[i, 1] > 0 else None
                             for i in range(len(BINS))],
            "shots_by_bin": tot[:, 0].astype(int).tolist(),
            "Gamma_human_phase_weighted": {"est": float(est), "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5))},
            "human_shot_share_covered": float(cov)}
    return out


SHOT_RE = re.compile(r'\\*"game\\*"\s*:\s*\\*"([a-z]\d\d)\\*"\s*,\s*\\*"tile\\*"\s*:\s*\\*"([A-Ha-h][1-8])')


def parallel_shots():
    meta = json.load(open(TR / "sessions.json"))["sessions"]
    par = []
    for lab, m in meta.items():
        if m["condition"] != "A":
            continue
        for line in open(TR / f"{lab}.jsonl"):
            r = json.loads(line)
            shots = []
            for tc in r.get("tool_calls", []):
                if "/shot" not in tc["arguments"]:
                    continue
                shots += [(g, t.upper()) for g, t in SHOT_RE.findall(tc["arguments"])]
            if len(shots) >= 2:
                for g, t in shots[1:]:
                    par.append({"player": m["player"], "game": g, "tile": t, "session": lab})
    return par


def parallel_rescore(M, par):
    key = {(p["player"], p["game"], p["tile"]) for p in par}
    M = M.copy()
    M["_par"] = [(a, b, c) in key for a, b, c in zip(M.player, M.game, M.tile)]
    out = {"n_parallel_shots_identified": len(key), "matched_in_log": int(M._par.sum()), "groups": {}}
    for g, sub in M[M.condition == "AI-A"].groupby("grp"):
        full = AI.pooled(sub, "source")
        ex = AI.pooled(sub[~sub._par], "source")
        out["groups"][g] = {"n_shots": int(len(sub)), "n_parallel": int(sub._par.sum()),
                            "Gamma_all": full["Gamma"], "Gamma_excl_parallel": ex["Gamma"],
                            "conv_loss_all": full["conv_loss_full"]["est"], "conv_loss_excl_parallel": ex["conv_loss_full"]["est"],
                            "residual_all": full["luck_full"]["est"], "residual_excl_parallel": ex["luck_full"]["est"]}
    return out


def grand_metrics(G, Hg):
    out = {"humans": {"games": int(len(Hg)), "win": float(Hg.won.mean()), "precision_per_game": float(Hg.precision.mean()),
                      "f1_per_game": float(Hg.f1.mean())}}
    for g, sub in G.groupby("grp"):
        out[g] = {"games": int(len(sub)), "win": float(sub.won.mean()), "precision_per_game": float(sub.precision.mean()),
                  "f1_per_game": float(sub.f1.mean()), "Gamma_per_game_mean": float(sub.Gamma.mean())}
    return out


def main():
    M, G, H, Hg = load()
    par = parallel_shots()
    res = {"phase": phase(M, H), "parallel": parallel_rescore(M, par), "grand_metrics": grand_metrics(G, Hg),
           "parallel_shot_list": par}
    json.dump(res, open(OUT / "r2_extra.json", "w"), indent=1, default=float)
    ph = res["phase"]
    print("human share by bin", [round(x, 3) for x in ph["human_share_of_shots"]], "human Gamma by bin",
          [None if x is None else round(x, 2) for x in ph["human_Gamma_by_bin"]])
    for g, v in ph["groups"].items():
        print(g, "pooled", round(v["Gamma_pooled"], 3), "phase-weighted", {k: round(x, 3) for k, x in v["Gamma_human_phase_weighted"].items()},
              "covered", round(v["human_shot_share_covered"], 2), "by bin", [None if x is None else round(x, 2) for x in v["Gamma_by_bin"]], v["shots_by_bin"])
    pr = res["parallel"]
    print("parallel shots", pr["n_parallel_shots_identified"], "matched", pr["matched_in_log"])
    for g, v in pr["groups"].items():
        print(g, v["n_shots"], v["n_parallel"], round(v["Gamma_all"]["est"], 3), round(v["Gamma_excl_parallel"]["est"], 3),
              round(v["conv_loss_all"], 3), round(v["conv_loss_excl_parallel"], 3), round(v["residual_all"], 3), round(v["residual_excl_parallel"], 3))
    for g, v in res["grand_metrics"].items():
        print(g, v)


if __name__ == "__main__":
    main()
