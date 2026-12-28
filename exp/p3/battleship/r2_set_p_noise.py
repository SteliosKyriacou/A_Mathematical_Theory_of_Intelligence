"""Realised answer-error rate in set P (persistent noise), per player and overall, from the referee log.

For set P the referee logs the true answer next to the given answer (field "truth"), so the realised error rate
is directly observable. Also reports: repeats (same canonical question asked twice on the same game by the same
player), questions shared across players (same game + canonical question; answers are identical by construction),
exact binomial CIs and two-sided binomial tests against the nominal 0.075, and the salt's population flip rate
on random canonical questions (a check of the HMAC threshold).
Output: out/r2_set_p_noise.json (+ printed table).
"""
import collections
import json
import random
from pathlib import Path

from scipy import stats

import referee

HERE = Path(__file__).resolve().parent
L = [json.loads(l) for l in open(HERE / "data" / "ai_games.jsonl")]
P = [e for e in L if str(e.get("game", "")).startswith("p") and not e["player"].startswith("test")
     and e["kind"] == "question" and e.get("valid")]


def canon(q):
    q = dict(q)
    if q["kind"] == "tiles":
        q["tiles"] = [referee.tname(referee.tparse(t)) if isinstance(t, str) else t for t in q["tiles"]]
    return referee.canonical_question(q)


def binom(k, n):
    ci = stats.binomtest(k, n).proportion_ci(method="exact")
    return {"errors": k, "questions": n, "rate": k / n, "ci95": [ci.low, ci.high],
            "p_two_sided_vs_0.075": stats.binomtest(k, n, 0.075).pvalue}


out = {"per_player": {}, "nominal": 0.075}
seen_by_player = collections.defaultdict(dict)
union = {}
answers_by_key = collections.defaultdict(set)
for e in P:
    k = (e["game"], canon(e["q"]))
    seen_by_player[e["player"]].setdefault(k, []).append(e["answer"] != e["truth"])
    union.setdefault(k, e["answer"] != e["truth"])
    answers_by_key[k].add(e["answer"])
for p in sorted(seen_by_player):
    d = seen_by_player[p]
    asked = sum(len(v) for v in d.values())
    err = sum(sum(v) for v in d.values())
    out["per_player"][p] = dict(binom(err, asked), distinct=len(d), repeats=asked - len(d))
allk = sum(v["errors"] for v in out["per_player"].values())
alln = sum(v["questions"] for v in out["per_player"].values())
out["overall_asked"] = binom(allk, alln)
ak = sum(v["errors"] for p, v in out["per_player"].items() if p.startswith("pA"))
an = sum(v["questions"] for p, v in out["per_player"].items() if p.startswith("pA"))
out["reasoning_only_A"] = binom(ak, an)
out["union_distinct_game_question"] = binom(sum(union.values()), len(union))
out["shared_across_players"] = sum(1 for k in union if sum(k in d for d in seen_by_player.values()) > 1)
out["inconsistent_answers_same_key"] = sum(1 for v in answers_by_key.values() if len(v) > 1)
random.seed(1)
tiles = [r + str(c) for r in "ABCDEFGH" for c in range(1, 9)]
N, cnt = 200000, 0
for _ in range(N):
    g = "p%02d" % random.randint(1, 18)
    c = "tiles|" + random.choice(["red", "green", "purple", "orange"]) + "|" + ",".join(sorted(random.sample(tiles, random.randint(1, 8))))
    cnt += referee.persistent_flip(g, c)
out["salt_population_flip_rate_random_tile_questions"] = {"n": N, "rate": cnt / N}
# set Q (independent noise): repeated canonical questions per player (R2-M7), and their realised errors
Qe = [e for e in L if str(e.get("game", "")).startswith("q") and not e["player"].startswith("test")
      and e["kind"] == "question" and e.get("valid")]
qrep = {}
for p in sorted({e["player"] for e in Qe}):
    seen = collections.Counter()
    rep = 0
    for e in Qe:
        if e["player"] != p:
            continue
        k = (e["game"], canon(e["q"]))
        rep += seen[k] > 0
        seen[k] += 1
    asked = sum(seen.values())
    err = sum(e["answer"] != e["truth"] for e in Qe if e["player"] == p and e.get("truth"))
    qrep[p] = {"questions": asked, "distinct": len(seen), "repeats": rep, "errors": err, "error_rate": err / asked}
out["set_Q_repeats"] = qrep
(HERE / "out" / "r2_set_p_noise.json").write_text(json.dumps(out, indent=1))
print("set Q repeats:", qrep)
for p, v in out["per_player"].items():
    print(p, v["errors"], v["questions"], round(v["rate"], 3), [round(x, 3) for x in v["ci95"]], "p=%.3f" % v["p_two_sided_vs_0.075"], "repeats", v["repeats"])
for k in ("overall_asked", "reasoning_only_A", "union_distinct_game_question"):
    v = out[k]
    print(k, v["errors"], v["questions"], round(v["rate"], 4), [round(x, 3) for x in v["ci95"]], "p=%.3f" % v["p_two_sided_vs_0.075"])
print("shared", out["shared_across_players"], "inconsistent", out["inconsistent_answers_same_key"], "salt", out["salt_population_flip_rate_random_tile_questions"])
