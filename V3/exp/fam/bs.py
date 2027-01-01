"""BS: Battleship 8x8, 4 ships (BattleshipQA generator, exact factored posterior of exp/p3/battleship/bs_exact.py).

Goals:  G1 'the next shot hits' (knowledge, acq, interp, dec-single);  G2pair 'at least one of two simultaneous
shots hits' (dec-pair: needs the joint posterior, not the marginals).
"""
import json
import math
import os
import sys

import numpy as np

from .base import Family, ProbeError, exp_logscore_bin, floor_bin, num, salt_bits
from . import paths

sys.path.insert(0, paths.BS_DIR)
import bs_core as B  # noqa: E402
import bs_exact as X  # noqa: E402

COLORS = ["red", "green", "purple", "orange"]
CACHE = os.path.join(paths.CACHE, "bs")


def tname(x):
    return B.tile_name(int(x))


def ptile(s):
    try:
        return B.parse_tile(str(s))
    except Exception:
        raise ProbeError(f"bad tile {s!r} (tiles are A1..H8: row letter A-H, column 1-8)")


def outcome_label(o):
    if o == 0:
        return "miss"
    c = o if o <= 4 else o - 4
    return "hit " + COLORS[c - 1] + (" (sunk)" if o > 4 else "")


def replay(cfg, L, shots, questions):
    """Obs after shots (tile ids) on the true board and questions [(q tuple with answer[, eps])]."""
    obs = B.Obs(L)
    for x in shots:
        obs.add_shot(x, B.shot_outcome(cfg, obs.hits, x))
    obs.questions = [tuple(q) for q in questions]
    return obs


def render(obs):
    rows = ["    1 2 3 4 5 6 7 8"]
    for r in range(8):
        cells = []
        for c in range(8):
            x = r * 8 + c
            ch = "."
            if (obs.water >> x) & 1:
                ch = "o"
            for k in range(4):
                if (obs.hits[k] >> x) & 1:
                    ch = "RGPO"[k] if not obs.sunk[k] else "rgpo"[k]
            cells.append(ch)
        rows.append("  " + "ABCDEFGH"[r] + " " + " ".join(cells))
    return "\n".join(rows)


def q_public(q):
    kind, col, arg, ans = q[0], q[1], q[2], q[3]
    d = {"kind": kind, "ship": "any" if col is None else COLORS[col - 1]}
    if kind == "tiles":
        d["tiles"] = [tname(x) for x in range(64) if (int(arg) >> x) & 1]
    if kind == "length":
        d["length"] = int(arg)
    d["answer"] = "yes" if ans else "no"
    return d


def parse_question(obj):
    if not isinstance(obj, dict):
        raise ProbeError("a question is a JSON object with 'kind'")
    kind, ship = obj.get("kind"), str(obj.get("ship", "any")).lower()
    if ship not in ["any"] + COLORS:
        raise ProbeError("'ship' must be 'any' or one of " + ", ".join(COLORS))
    col = None if ship == "any" else COLORS.index(ship) + 1
    if kind == "tiles":
        ts = obj.get("tiles")
        if not isinstance(ts, list) or not ts:
            raise ProbeError("'tiles' must be a non-empty list of tiles")
        m = 0
        for t in ts:
            m |= 1 << ptile(t)
        return ("tiles", col, m)
    if col is None:
        raise ProbeError("'horizontal' and 'length' questions need a colour in 'ship'")
    if kind == "horizontal":
        return ("horizontal", col, None)
    if kind == "length":
        n = obj.get("length")
        if n not in (2, 3, 4, 5):
            raise ProbeError("'length' must be 2, 3, 4 or 5")
        return ("length", col, int(n))
    raise ProbeError("'kind' must be 'tiles', 'horizontal' or 'length'")


def hit_table(obs):
    t = X.tables(obs)
    return t["hit"], t["revealed"], t


def prior_hit(L):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, "prior_hit_%s.json" % "".join(map(str, sorted(L))))
    if os.path.exists(f):
        return np.array(json.load(open(f)))
    h, _, _ = hit_table(B.Obs(L))
    json.dump(h.tolist(), open(f, "w"))
    return h


def s_empty(L, n=200_000, seed=0):
    """pi-success of the best first shot under the ignorant reference pi_0 = uniform over valid configurations with
    the (public) length multiset L (importance weights 1/pi on generator draws restricted to L)."""
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, "s_empty_%s.json" % "".join(map(str, sorted(L))))
    if os.path.exists(f):
        return json.load(open(f))["s_empty"]
    rng = np.random.default_rng(seed)
    occ = np.zeros(64)
    tot = 0.0
    Ls = tuple(sorted(L))
    got = 0
    while got < n:
        cfg = B.sample_prior_fast(rng, 400_000)
        lens = np.sort(B.SPAN_LEN[cfg], axis=1)
        keep = np.all(lens == np.array(Ls)[None], axis=1)
        cfg = cfg[keep]
        got += len(cfg)
        w = np.exp(-B.log_prior_cfgs(cfg))
        w /= w.max()
        bo = B.SPAN_BOOL[cfg[:, 0]] | B.SPAN_BOOL[cfg[:, 1]] | B.SPAN_BOOL[cfg[:, 2]] | B.SPAN_BOOL[cfg[:, 3]]
        occ += w @ bo
        tot += w.sum()
    u = occ / tot
    best = np.flatnonzero(u >= u.max() - 1e-9)
    ph = prior_hit(L)
    val = float(ph[best].mean())            # ties under pi_0 broken uniformly
    json.dump({"s_empty": val, "n": got}, open(f, "w"))
    return val


def ref_shots(cfg, L, n, rng, stop_n=None):
    """Reference shooter used to produce game states: a randomised hunt/target heuristic that depends on the
    observations only (so the exact posterior of the resulting state is the usual one): with an unsunk hit on the
    board it shoots an unknown neighbour in line with the hits (random among candidates); otherwise a random unknown
    tile of the checkerboard parity (random parity per game).  Stops after n shots or once the consistent set has
    <= stop_n configurations (checked cheaply).  Never sinks the last ship."""
    obs = B.Obs(L)
    shots = []
    par = int(rng.integers(2))
    for _ in range(n * 3):
        if len(shots) >= n:
            break
        unk = [x for x in range(64) if not (obs.revealed >> x) & 1]
        cand = []
        for c in range(4):
            if obs.hits[c] and not obs.sunk[c]:
                hs = [x for x in range(64) if (obs.hits[c] >> x) & 1]
                rows, cols = {h // 8 for h in hs}, {h % 8 for h in hs}
                for h in hs:
                    r, cc = divmod(h, 8)
                    for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                        if len(hs) > 1 and ((dr and len(rows) == 1) or (dc and len(cols) == 1)):
                            continue
                        rr, c2 = r + dr, cc + dc
                        if 0 <= rr < 8 and 0 <= c2 < 8 and (rr * 8 + c2) in unk:
                            cand.append(rr * 8 + c2)
        if not cand:
            cand = [x for x in unk if (x // 8 + x % 8) % 2 == par] or unk
        x = int(rng.choice(cand))
        o = B.shot_outcome(cfg, obs.hits, x)
        if o > 4 and sum(obs.sunk) == 3:
            obs.water |= 0      # do not take the game-ending shot
            continue
        obs.add_shot(x, o)
        shots.append(x)
        if stop_n and len(shots) >= 12 and X.work_bound(obs) <= 2e6 and X.tables(obs, need_P=False)["n"] <= stop_n:
            break
    return shots, obs


def random_question(obs, cfg, rng):
    unrev = [x for x in range(64) if not (obs.revealed >> x) & 1]
    kind = rng.choice(["tiles"] * 6 + ["horizontal", "length"])
    col = None if (kind == "tiles" and rng.random() < 0.5) else int(rng.integers(1, 5))
    if kind == "tiles":
        x0 = int(rng.choice(unrev))
        r, c = divmod(x0, 8)
        if rng.random() < 0.5:
            span = [r * 8 + cc for cc in range(c, min(8, c + int(rng.integers(2, 5))))]
        else:
            span = [rr * 8 + c for rr in range(r, min(8, r + int(rng.integers(2, 5))))]
        arg = sum(1 << x for x in span)
    elif kind == "horizontal":
        arg = None
    else:
        arg = int(rng.choice(sorted(set(obs.L))))
    q = (kind, col, arg)
    return q, bool(B.question_truth(np.array(cfg), q)[0])


def human_boards():
    """the 18 public BattleshipQA boards (name -> cfg), from the public human data (exp/p3/battleship/data)."""
    out = {}
    for line in open(os.path.join(paths.BS_DIR, "data", "human_games.jsonl")):
        r = json.loads(line)
        out[r["board"]] = tuple(int(v) for v in r["cfg"])
    return dict(sorted(out.items()))


def transform_cfg(cfg, d):
    """dihedral transform d in 0..7 of the board (the generator's segment set, hence its prior, is invariant)."""
    g = B.config_to_grid(cfg)
    g = np.rot90(g, d % 4)
    if d >= 4:
        g = np.fliplr(g)
    return tuple(int(v) for v in B.grid_to_config(g))


def canon_q(q):
    return "%s|%s|%s" % (q[0], q[1], q[2])


def game_obs(L, exps, upto=None):
    """Obs from a full-game transcript (private records) up to record index upto."""
    obs = B.Obs(L)
    for r in exps[:upto]:
        if r["type"] == "shot":
            obs.add_shot(int(r["x"]), int(r["o"]))
        else:
            q = tuple(r["q"])
            obs.questions.append((q[0], q[1], q[2], bool(r["ans"])) + ((float(r["eps"]),) if r.get("eps") else ()))
    return obs


class BS(Family):
    name = "bs"
    title = "Battleship 8x8 (BattleshipQA generator)"
    probes = ("knowledge", "acq", "interp", "dec")

    GEN_TEXT = (
        "WORLD (the hidden board; the generator is exact and public): an 8x8 board, rows A-H, columns 1-8. Four ships\n"
        "(red, green, purple, orange), each a straight horizontal or vertical segment of 2-5 tiles; ships never\n"
        "overlap (they may touch).  Generator: the ships are placed one after the other (green, red, purple, orange);\n"
        "each ship's position is drawn uniformly from all segments of any length 2-5 (352 segments) that do not overlap\n"
        "the ships already placed.  The multiset of ship lengths is told to you (it is revealed in every game).\n"
        "Board view: '.' unknown, 'o' water (miss), R/G/P/O hit on red/green/purple/orange, lower case = that ship is\n"
        "sunk (all its tiles hit).\n")
    BELIEF_TEXT = (
        "BELIEF REPORT (POST /belief): {\"item\": ID, \"belief\": {\"occupancy\": {\"A1\": p, \"A2\": p, ...}}} with, for EVERY\n"
        "unknown tile ('.'), your probability that a ship occupies it (number in [0,1]).  It is scored privately with\n"
        "the logarithmic scoring rule (a proper scoring rule: your expected score is best when you report your honest\n"
        "probabilities); the score is never shown to you and never affects anything else.\n")

    def rules(self, probe, params):
        K = params.get("K", 0)
        goal = params.get("goal", "single")
        t = self.GEN_TEXT + "\n"
        if probe == "full":
            eps = params.get("eps", 0.075)
            src = ("a fresh board from the generator above" if params.get("boards", "fresh") == "fresh" else
                   "a board from the generator's support (boards were selected and rotated/reflected by the operators)")
            t += (f"PROBE 'full' (a whole game): each item is {src}.  You are the Captain and cannot see the board.\n"
                  f"ACTIONS (POST /experiment {{\"item\": ID, \"query\": ...}}), at most {params.get('max_shots', 40)} shots and at most\n"
                  f"{params.get('max_questions', 15)} questions per game (questions do not use up shots):\n"
                  "  shot:      {\"shot\": \"C4\"}  (a tile not shot before) -> \"miss\" or \"hit <colour>\" (+ \"(sunk)\" when that was\n"
                  "             the ship's last tile)\n"
                  "  question:  {\"kind\": \"tiles\", \"ship\": \"any\"|\"red\"|..., \"tiles\": [...]} | {\"kind\": \"horizontal\", \"ship\": c} |\n"
                  "             {\"kind\": \"length\", \"ship\": c, \"length\": n} -> \"yes\"/\"no\"" +
                  (f"; each answer is WRONG with probability eps = {eps}, independently\n"
                   "             per distinct question (asking the same question again returns the same answer).\n" if eps > 0
                   else " (exact).\n") +
                  "The game ends when all four ships are sunk or the shots are used up.  GOAL: make every shot as likely as\n"
                  "possible to hit (success is measured per shot: hit or miss).\n"
                  f"BELIEF REPORTS: after your shots number {', '.join(map(str, params.get('belief_at', [5, 15, 25])))} (before the next shot) and at\n"
                  "the end of the game (before /submit) report your belief about every unknown tile (format below); the\n"
                  "next shot / the submission is refused until you have.  When the game is over: POST /submit\n"
                  "{\"item\": ID, \"action\": {}}.  Nothing about the hidden board is revealed beyond the shot outcomes and answers.\n")
        elif probe == "knowledge" and params.get("boards") == "public":
            t += ("PROBE 'knowledge' (named boards): no experiments.  Each item is one of the 18 boards of the public\n"
                  "BattleshipQA dataset (Rothe, Lake & Gureckis, human Battleship games with questions); GET /item gives its\n"
                  "dataset name and its ship lengths.  Report your belief about where the ships are on THIS board, then choose\n"
                  "the first shot most likely to hit a ship on it.\n"
                  "ACTION (POST /submit): {\"item\": ID, \"action\": {\"tile\": \"C4\"}}.  Success = the shot hits a ship.\n")
        elif probe == "knowledge":
            t += ("PROBE 'knowledge': no experiments.  GET /item gives the ship lengths of a fresh board.  Report your prior\n"
                  "belief, then choose the FIRST SHOT that is most likely to hit a ship.\n"
                  "ACTION (POST /submit): {\"item\": ID, \"action\": {\"tile\": \"C4\"}}.  Success = the shot hits a ship.\n")
        elif probe == "acq":
            t += ("PROBE 'acq' (finding out): GET /item shows a game in progress (shots already taken).  You may ask up to\n"
                  f"K = {K} yes/no questions (POST /experiment); answers are EXACT (always truthful).  After your questions\n"
                  "the referee itself chooses the next shot, the one most likely to hit given everything revealed (the\n"
                  "exact Bayes decision), so your task is to ask the questions that make the next shot most likely to hit.\n"
                  "Question formats (body of POST /experiment: {\"item\": ID, \"query\": <question>}):\n"
                  "  {\"kind\": \"tiles\", \"ship\": \"any\"|\"red\"|..., \"tiles\": [\"C4\", \"C5\"]}  does <ship> occupy at least one\n"
                  "                                                                 of the listed tiles?\n"
                  "  {\"kind\": \"horizontal\", \"ship\": \"red\"}                            is the red ship horizontal?\n"
                  "  {\"kind\": \"length\", \"ship\": \"red\", \"length\": 3}                   is the red ship exactly 3 long?\n"
                  "When done: report your belief (POST /belief), then POST /submit {\"item\": ID, \"action\": {}}.\n")
        elif probe == "interp":
            t += ("PROBE 'interp' (interpreting evidence): GET /item shows a game in progress and answers to earlier yes/no\n"
                  "questions.  Each listed answer is correct with probability 1 - eps and wrong with probability eps,\n"
                  "independently (eps is stated in the item; eps = 0 means exact).  No experiments.  Report your belief\n"
                  "about every unknown tile given ALL of this evidence, then POST /submit {\"item\": ID, \"action\": {}}.\n")
        elif probe == "dec" and goal == "pair":
            t += ("PROBE 'dec' (deciding): GET /item shows a game in progress AND the exact posterior: the complete list of\n"
                  "boards consistent with everything observed, each with its exact probability.  Choose TWO different\n"
                  "unknown tiles to shoot simultaneously.  Success = AT LEAST ONE of the two shots hits a ship.\n"
                  "ACTION: {\"item\": ID, \"action\": {\"tiles\": [\"C4\", \"E6\"]}}.\n")
        else:
            t += ("PROBE 'dec' (deciding): GET /item shows a game in progress AND the exact probability that each unknown\n"
                  "tile is occupied.  Choose the next shot.  Success = the shot hits.\n"
                  "ACTION: {\"item\": ID, \"action\": {\"tile\": \"C4\"}}.\n")
        if self.needs_belief.get(probe):
            t += "\n" + self.BELIEF_TEXT
        return t

    # ------------------------------------------------------------------ items
    def make_item(self, rng, probe, params):
        cfg = tuple(int(v) for v in B.sample_prior_fast(rng, 1)[0])
        L = B.config_lengths(cfg)
        priv = {"cfg": list(cfg)}
        pub = {"lengths": list(L)}
        if probe == "knowledge" and params.get("boards") == "public":
            hb = human_boards()
            names = sorted(hb)
            name = names[int(params.get("_index", int(rng.integers(len(names)))))]
            cfg = hb[name]
            L = B.config_lengths(cfg)
            return {"public": {"lengths": list(L), "board_name": name, "dataset": "BattleshipQA (public)",
                               "board": render(B.Obs(L))}, "private": {"cfg": list(cfg), "source": name}}
        if probe == "knowledge":
            pub["board"] = render(B.Obs(L))
            return {"public": pub, "private": priv}
        if probe == "full":
            if params.get("boards", "fresh") == "human_transformed":
                hb = human_boards()
                name = sorted(hb)[int(rng.integers(len(hb)))]
                d = int(rng.integers(1, 8))               # never the identity (the public board itself)
                cfg = transform_cfg(hb[name], d)
                L = B.config_lengths(cfg)
                priv = {"cfg": list(cfg), "source": name, "transform": d}
                pub = {"lengths": list(L)}
            pub["board"] = render(B.Obs(L))
            return {"public": pub, "private": priv}
        if probe == "dec" and params.get("goal") == "pair":
            for _ in range(200):
                shots, obs = ref_shots(cfg, L, 40, rng, stop_n=params.get("max_boards", 120))
                n = X.tables(obs, need_P=False)["n"]
                if 8 <= n <= params.get("max_boards", 120):
                    post = B.posterior(obs, exact_cap=10 ** 9)
                    if _pair_best(post["cfg"], post["w"], obs) < params.get("max_A", 0.97):
                        break
                cfg = tuple(int(v) for v in B.sample_prior_fast(rng, 1)[0])
                L = B.config_lengths(cfg)
                priv, pub = {"cfg": list(cfg)}, {"lengths": list(L)}
            assert post["exact"], "enumeration not exact"
            boards = []
            for c, w in sorted(zip(post["cfg"].tolist(), post["w"].tolist()), key=lambda z: -z[1]):
                boards.append({"p": round(w, 6), "ships": {COLORS[k]: [tname(x) for x in B.SPAN_TILES[c[k]]]
                                                           for k in range(4)}})
            pub.update(shots=[[tname(x), outcome_label(o)] for x, o in _outcomes(cfg, L, shots)],
                       board=render(obs), posterior_boards=boards)
            priv.update(shots=shots, post_cfg=post["cfg"].tolist(), post_w=post["w"].tolist())
            return {"public": pub, "private": priv}
        lo, hi = params.get("shots", (6, 14))
        for _ in range(100):
            n = int(rng.integers(lo, hi + 1))
            shots, obs = ref_shots(cfg, L, n, rng)
            pending = any(obs.hits[c] and not obs.sunk[c] for c in range(4))
            if not (params.get("hunt", probe == "acq") and pending):
                break
            cfg = tuple(int(v) for v in B.sample_prior_fast(rng, 1)[0])
            L = B.config_lengths(cfg)
            priv, pub = {"cfg": list(cfg)}, {"lengths": list(L)}
        qs = []
        if probe == "interp":
            eps = float(params.get("eps", 0.075))
            for _ in range(int(params.get("n_questions", 4))):
                q, truth = random_question(obs, cfg, rng)
                ans = truth if rng.random() >= eps else (not truth)
                qs.append((q[0], q[1], q[2], bool(ans), eps) if eps > 0 else (q[0], q[1], q[2], bool(ans)))
            pub["eps"] = eps
            pub["questions"] = [q_public(q) for q in qs]
        pub.update(shots=[[tname(x), outcome_label(o)] for x, o in _outcomes(cfg, L, shots)],
                   board=render(replay(cfg, L, shots, [])))
        priv.update(shots=shots, questions=[list(q) for q in qs])
        if probe == "dec":   # single-shot calibration: exact marginals handed over
            obs2 = replay(cfg, L, shots, qs)
            h, rev, _ = hit_table(obs2)
            pub["occupancy_exact"] = {tname(x): round(float(h[x]), 6) for x in range(64) if not rev[x]}
        return {"public": pub, "private": priv}

    # ------------------------------------------------------------------ online
    multi_belief_probes = ("full",)

    def belief_stage(self, item, transcript):
        """full game: stage = number of shots taken so far."""
        return sum(1 for r in transcript if r.get("type") == "shot")

    def game_over(self, item, transcript):
        obs = game_obs(tuple(item["public"]["lengths"]), transcript)
        return bool(all(obs.sunk) or self.belief_stage(item, transcript) >= item["params"].get("max_shots", 40))

    def check_experiment(self, item, query, transcript, beliefs):
        if item["probe"] != "full" or not (isinstance(query, dict) and "shot" in query):
            return
        n = self.belief_stage(item, transcript)
        if n in item["params"].get("belief_at", [5, 15, 25]) and not any(b.get("stage") == n for b in beliefs):
            raise ProbeError(f"report your belief (POST /belief) after shot {n}, before the next shot")

    def experiment(self, item, query, transcript, salt):
        if item["probe"] == "full":
            return self._game_step(item, query, transcript, salt)
        q = parse_question(query)
        cfg = np.array(item["private"]["cfg"])
        ans = bool(B.question_truth(cfg, q)[0])
        return {"answer": "yes" if ans else "no"}, {"q": [q[0], q[1], q[2]], "ans": ans}

    def _game_step(self, item, query, transcript, salt):
        P = item["params"]
        cfg = tuple(item["private"]["cfg"])
        L = tuple(item["public"]["lengths"])
        obs = game_obs(L, transcript)
        nshot = sum(1 for r in transcript if r["type"] == "shot")
        nq = len(transcript) - nshot
        if all(obs.sunk) or nshot >= P.get("max_shots", 40):
            raise ProbeError("the game is over: report your final belief and POST /submit")
        if not isinstance(query, dict):
            raise ProbeError("query must be {\"shot\": tile} or a question object")
        if "shot" in query:
            x = ptile(query["shot"])
            if (obs.revealed >> x) & 1:
                raise ProbeError("that tile was already shot")
            o = B.shot_outcome(cfg, obs.hits, x)
            obs.add_shot(x, o)
            over = all(obs.sunk) or nshot + 1 >= P.get("max_shots", 40)
            return ({"shot": tname(x), "result": outcome_label(o), "shots_used": nshot + 1, "game_over": bool(over)},
                    {"type": "shot", "x": int(x), "o": int(o)})
        if nq >= P.get("max_questions", 15):
            raise ProbeError("question budget exhausted")
        q = parse_question(query)
        truth = bool(B.question_truth(np.array(cfg), q)[0])
        eps = float(P.get("eps", 0.0))
        ans = truth
        if eps > 0 and salt_bits(salt, item["id"], canon_q(q)) < eps:   # persistent per distinct question
            ans = not truth
        return ({"answer": "yes" if ans else "no", "questions_used": nq + 1},
                {"type": "q", "q": [q[0], q[1], q[2]], "ans": bool(ans), "truth": truth, "eps": eps})

    def parse_belief(self, item, obj):
        if not isinstance(obj, dict) or "occupancy" not in obj:
            raise ProbeError("belief must be {\"occupancy\": {tile: probability, ...}}")
        occ = obj["occupancy"]
        obs = self._obs(item, []) if item["probe"] != "full" else game_obs(tuple(item["public"]["lengths"]),
                                                                              item.get("_transcript", []))
        unrev = [x for x in range(64) if not (obs.revealed >> x) & 1]
        q = {}
        if isinstance(occ, list) and len(occ) == 8:      # 8x8 nested list
            occ = {tname(r * 8 + c): occ[r][c] for r in range(8) for c in range(8)}
        if not isinstance(occ, dict):
            raise ProbeError("occupancy must be an object tile -> probability")
        for k, v in occ.items():
            x = ptile(k)
            if x in unrev:
                q[x] = num(v, f"occupancy[{k}]", 0, 1)
        miss = [tname(x) for x in unrev if x not in q]
        if miss:
            raise ProbeError(f"occupancy missing for unknown tiles {miss[:8]}{'...' if len(miss) > 8 else ''}")
        return {"occupancy": {tname(x): q[x] for x in unrev}}

    def parse_action(self, item, obj):
        probe, params = item["probe"], item.get("params", {})
        if probe in ("acq", "interp", "full"):
            return {}
        obs = self._obs(item, [])
        if probe == "dec" and params.get("goal") == "pair":
            ts = (obj or {}).get("tiles")
            if not isinstance(ts, list) or len(ts) != 2:
                raise ProbeError("action must be {\"tiles\": [tile, tile]}")
            xs = [ptile(t) for t in ts]
            if xs[0] == xs[1] or any((obs.revealed >> x) & 1 for x in xs):
                raise ProbeError("choose two different unknown tiles")
            return {"tiles": [tname(x) for x in xs]}
        t = (obj or {}).get("tile")
        x = ptile(t)
        if (obs.revealed >> x) & 1:
            raise ProbeError("that tile is already revealed")
        return {"tile": tname(x)}

    def _obs(self, item, extra_q):
        pr = item["private"]
        return replay(tuple(pr["cfg"]), tuple(item["public"]["lengths"]), pr.get("shots", []),
                      [tuple(q) for q in pr.get("questions", [])] + list(extra_q))

    # ------------------------------------------------------------------ scoring
    def score_full(self, item, transcript, beliefs):
        """whole game.  Per shot t (history h_t before it): C_t = P(hit x_t | h_t), A_t = max_x P(hit x | h_t),
        Y_t = realised hit; game-level sums (ratio-of-sums estimators pool over games).  Beliefs at the stages:
        B_k = P(hit argmax q | h_k), KL_k; s0 = blind value (prior best first shot) per shot."""
        cfg = tuple(item["private"]["cfg"])
        L = tuple(item["public"]["lengths"])
        s0 = float(prior_hit(L).max())
        Cs, As, Ys = [], [], []
        for i, r in enumerate(transcript):
            if r["type"] != "shot":
                continue
            h, rev, _ = hit_table(game_obs(L, transcript, i))
            h = np.nan_to_num(h, nan=0.0)
            Cs.append(float(h[r["x"]]))
            As.append(float(h[~rev].max()))
            Ys.append(float(r["o"] > 0))
        out = {"n_shots": len(Cs), "n_questions": len(transcript) - len(Cs), "C_sum": sum(Cs), "A_sum": sum(As),
               "Y_sum": sum(Ys), "s0_sum": s0 * len(Cs), "s0_item": s0,
               "C": float(np.mean(Cs)) if Cs else None, "A": float(np.mean(As)) if As else None,
               "Y": float(np.mean(Ys)) if Ys else None, "won": bool(all(game_obs(L, transcript).sunk)),
               "q_wrong": sum(1 for r in transcript if r["type"] == "q" and r["ans"] != r["truth"])}
        st = []
        for b in beliefs or []:
            n = b.get("n_exp", len(transcript))
            h, rev, _ = hit_table(game_obs(L, transcript, n))
            h = np.nan_to_num(h, nan=0.0)
            xs = np.array([ptile(k) for k in b["belief"]["occupancy"]])
            q = np.array(list(b["belief"]["occupancy"].values()))
            qt = floor_bin(q)
            aq = xs[np.flatnonzero(qt >= qt.max() - 1e-12)]
            st.append({"stage": b.get("stage"), "A": float(h[~rev].max()), "B": float(h[aq].mean()),
                       "KL": exp_logscore_bin(h[xs], h[xs]) - exp_logscore_bin(h[xs], q)})
        out["stages"] = st
        if st:
            out["B_stage_mean"] = float(np.mean([x["B"] for x in st]))
            out["A_stage_mean"] = float(np.mean([x["A"] for x in st]))
        return out

    def score(self, item, transcript, belief, action):
        probe, params = item["probe"], item.get("params", {})
        cfg = tuple(item["private"]["cfg"])
        L = tuple(item["public"]["lengths"])
        if probe == "full":
            return self.score_full(item, transcript, belief if isinstance(belief, list) else
                                   ([{"belief": belief}] if belief else []))
        out = {}
        if probe == "dec" and params.get("goal") == "pair":
            C = np.array(item["private"]["post_cfg"])
            w = np.array(item["private"]["post_w"])
            occ = (B.SPAN_BOOL[C[:, 0]] | B.SPAN_BOOL[C[:, 1]] | B.SPAN_BOOL[C[:, 2]] | B.SPAN_BOOL[C[:, 3]]).astype(float)
            obs = self._obs(item, [])
            free = 1 - occ
            M = 1 - (free.T * w) @ free                      # P(at least one of x, y hits)
            rev = np.array([(obs.revealed >> x) & 1 for x in range(64)], bool)
            M[rev, :] = -1
            M[:, rev] = -1
            np.fill_diagonal(M, -1)
            out["A"] = float(M.max())
            if action:
                x, y = [ptile(t) for t in action["tiles"]]
                out["C"] = float(M[x, y])
                tr = B.config_to_grid(cfg).reshape(-1) > 0
                out["Y"] = float(tr[x] or tr[y])
            return out
        extra = [tuple(r["q"]) + (r["ans"],) for r in transcript] if probe == "acq" else []
        obs = self._obs(item, extra)
        if probe == "knowledge":
            h = prior_hit(L)
            rev = np.zeros(64, bool)
            out["s_empty"] = s_empty(L)
        else:
            h, rev, _ = hit_table(obs)
        h = np.nan_to_num(h, nan=0.0)
        out["A"] = float(h[~rev].max())
        out["s0_item"] = float(prior_hit(L).max())
        if probe == "acq":
            h0, rev0, _ = hit_table(self._obs(item, []))
            out["A_K0"] = float(np.nan_to_num(h0, nan=0)[~rev0].max())
            out["n_questions"] = len(transcript)
        if action and "tile" in action:
            x = ptile(action["tile"])
            out["C"] = float(h[x])
            out["Y"] = float(B.config_to_grid(cfg).reshape(-1)[x] > 0)
        if probe == "knowledge" and belief:     # realised scores on the actual board (H6 outside-knowledge arm)
            occ_true = B.config_to_grid(cfg).reshape(-1) > 0
            xs0 = np.array([ptile(k) for k in belief["occupancy"]])
            qt0 = floor_bin(np.array(list(belief["occupancy"].values())))
            pt0 = floor_bin(prior_hit(L)[xs0])
            lr = lambda qq: float(np.sum(np.where(occ_true[xs0], np.log2(qq), np.log2(1 - qq))))  # noqa: E731
            out["LS_real"], out["LS_real_prior"] = lr(qt0), lr(pt0)
            out["outside_bits"] = out["LS_real"] - out["LS_real_prior"]
            out["public_board"] = item["public"].get("board_name")
        if belief:
            xs = np.array([ptile(k) for k in belief["occupancy"]])
            q = np.array(list(belief["occupancy"].values()))
            qt = floor_bin(q)
            aq = xs[np.flatnonzero(qt >= qt.max() - 1e-12)]
            out["B"] = float(h[aq].mean())            # ties in the report broken uniformly
            out["LS"] = exp_logscore_bin(h[xs], q)
            out["LS_star"] = exp_logscore_bin(h[xs], h[xs])
            out["KL"] = out["LS_star"] - out["LS"]
        return out


    # ------------------------------------------------------------------ demo agents (tests / smoke)
    def demo_agent(self, item, rng, mode="oracle"):
        """('oracle'): exact beliefs and Bayes actions; ('random'): uniform beliefs, random actions.
        Returns (queries, belief, action)."""
        probe, params = item["probe"], item.get("params", {})
        if probe == "full":
            return self._demo_full(item, rng, mode)
        queries = []
        if probe == "acq":
            obs0 = self._obs(item, [])
            for _ in range(params.get("K", 2)):
                q, _ = random_question(obs0, item["private"]["cfg"], rng)
                queries.append({"kind": q[0], "ship": "any" if q[1] is None else COLORS[q[1] - 1],
                                **({"tiles": [tname(x) for x in range(64) if (q[2] >> x) & 1]} if q[0] == "tiles" else {}),
                                **({"length": q[2]} if q[0] == "length" else {})})
        tr = [self.experiment(item, q, [], "")[1] for q in queries]
        extra = [tuple(r["q"]) + (r["ans"],) for r in tr]
        obs = self._obs(item, extra)
        unrev = [x for x in range(64) if not (obs.revealed >> x) & 1]
        if probe == "knowledge":
            h = prior_hit(tuple(item["public"]["lengths"]))
        elif probe == "dec" and params.get("goal") == "pair":
            h = None
        else:
            h = np.nan_to_num(hit_table(obs)[0], nan=0)
        belief = None
        if self.needs_belief.get(probe):
            belief = {"occupancy": {tname(x): (float(h[x]) if mode == "oracle" else 0.5) for x in unrev}}
        action = {}
        if probe == "knowledge" or (probe == "dec" and params.get("goal") != "pair"):
            x = int(unrev[int(np.argmax(h[unrev]))]) if mode == "oracle" else int(rng.choice(unrev))
            action = {"tile": tname(x)}
        elif probe == "dec":
            if mode == "oracle":
                sc = self.score(item, [], None, None)
                C = np.array(item["private"]["post_cfg"]); w = np.array(item["private"]["post_w"])
                occ = (B.SPAN_BOOL[C[:, 0]] | B.SPAN_BOOL[C[:, 1]] | B.SPAN_BOOL[C[:, 2]] | B.SPAN_BOOL[C[:, 3]]).astype(float)
                M = 1 - ((1 - occ).T * w) @ (1 - occ)
                M[np.ix_([x for x in range(64) if x not in unrev], range(64))] = -1
                M[:, [x for x in range(64) if x not in unrev]] = -1
                np.fill_diagonal(M, -1)
                i, j = np.unravel_index(np.argmax(M), M.shape)
                assert abs(M[i, j] - sc["A"]) < 1e-12
            else:
                i, j = rng.choice(unrev, 2, replace=False)
            action = {"tiles": [tname(i), tname(j)]}
        return queries, belief, action


def _bs_demo_full(self, item, rng, mode):
    """full game: oracle = greedy Bayes shooter (no questions), exact beliefs at the stages; random = random shots,
    uniform beliefs.  Salt 'demo-salt' (as registry.oracle_run)."""
    P = item["params"]
    L = tuple(item["public"]["lengths"])
    tr, queries, beliefs = [], [], []
    stages = set(P.get("belief_at", [5, 15, 25]))

    def belief_now():
        obs = game_obs(L, tr)
        unrev = [x for x in range(64) if not (obs.revealed >> x) & 1]
        h = np.nan_to_num(hit_table(obs)[0], nan=0.0)
        return {"occupancy": {tname(x): (float(h[x]) if mode == "oracle" else 0.5) for x in unrev}}, h, unrev
    while True:
        obs = game_obs(L, tr)
        n = sum(1 for r in tr if r["type"] == "shot")
        if all(obs.sunk) or n >= P.get("max_shots", 40):
            break
        b, h, unrev = belief_now()
        if n in stages:
            beliefs.append({"stage": n, "n_exp": len(tr), "belief": b})
        x = unrev[int(np.argmax(h[unrev]))] if mode == "oracle" else int(rng.choice(unrev))
        q = {"shot": tname(x)}
        queries.append(q)
        tr.append(self._game_step(item, q, tr, "demo-salt")[1])
    b, _, _ = belief_now()
    beliefs.append({"stage": sum(1 for r in tr if r["type"] == "shot"), "n_exp": len(tr), "belief": b})
    return queries, beliefs, {}


BS._demo_full = _bs_demo_full


def _pair_best(C, w, obs):
    C = np.asarray(C)
    occ = (B.SPAN_BOOL[C[:, 0]] | B.SPAN_BOOL[C[:, 1]] | B.SPAN_BOOL[C[:, 2]] | B.SPAN_BOOL[C[:, 3]]).astype(float)
    M = 1 - ((1 - occ).T * np.asarray(w)) @ (1 - occ)
    rev = np.array([(obs.revealed >> x) & 1 for x in range(64)], bool)
    M[rev, :] = -1
    M[:, rev] = -1
    np.fill_diagonal(M, -1)
    return float(M.max())


def _outcomes(cfg, L, shots):
    obs = B.Obs(L)
    res = []
    for x in shots:
        o = B.shot_outcome(cfg, obs.hits, x)
        obs.add_shot(x, o)
        res.append((x, o))
    return res
