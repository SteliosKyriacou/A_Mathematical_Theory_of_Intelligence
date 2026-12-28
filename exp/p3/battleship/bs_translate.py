"""translation of human free-text questions into the referee's formal question forms (programs).

DSL (one translation per question; ';' never used — one formal question per human question):
  any@<region>      does any ship occupy at least one tile of <region>?     -> ("tiles", None, mask)
  <colour>@<region> does the <colour> ship occupy a tile of <region>?        -> ("tiles", c, mask)
  H:<colour> / V:<colour>   is the ship horizontal / vertical?               -> ("horizontal", c, None) (V = negated)
  L:<colour>:<n>    is the ship exactly n long?                              -> ("length", c, n)
  !<expr>           the human answer means the negation of <expr> (e.g. "no = yes" phrasing, "is it empty?")
  K                 determined by the visible board / length multiset (no information; EIG 0)
  X                 not expressible in the formal forms (touching, conjunctions, counts, ...), or uninterpretable
Regions: tiles "A1 B2", rows "row:C" / "rows:E-H", columns "col:3" / "cols:1-4", rectangles "rect:A1-D4",
union with '+': "row:C+col:3".
Discourse: "it"/"the ship" = the unique ship with hits that is not sunk (if any); otherwise "any ship".
Automatic rules handle unambiguous patterns; everything else is in the hand table bs_translations_manual.json.
"""
import json
import re
from pathlib import Path
import numpy as np
import bs_core as B

HERE = Path(__file__).resolve().parent
ROWS = "ABCDEFGH"
COL = {"red": 1, "green": 2, "purple": 3, "orange": 4}
CN = {"R": "red", "G": "green", "P": "purple", "O": "orange"}


# ----------------------------------------------------------------------------- regions
def region_mask(spec):
    m = 0
    for part in spec.split("+"):
        part = part.strip()
        if part.startswith("row:"):
            for r in part[4:]:
                for c in range(8):
                    m |= 1 << (ROWS.index(r) * 8 + c)
        elif part.startswith("rows:"):
            a, b = part[5:].split("-")
            for r in range(ROWS.index(a), ROWS.index(b) + 1):
                for c in range(8):
                    m |= 1 << (r * 8 + c)
        elif part.startswith("col:"):
            for ch in part[4:]:
                for r in range(8):
                    m |= 1 << (r * 8 + int(ch) - 1)
        elif part.startswith("cols:"):
            a, b = map(int, part[5:].split("-"))
            for c in range(a, b + 1):
                for r in range(8):
                    m |= 1 << (r * 8 + c - 1)
        elif part.startswith("rect:"):
            a, b = part[5:].split("-")
            r0, r1 = sorted((ROWS.index(a[0]), ROWS.index(b[0])))
            c0, c1 = sorted((int(a[1]), int(b[1])))
            for r in range(r0, r1 + 1):
                for c in range(c0, c1 + 1):
                    m |= 1 << (r * 8 + c - 1)
        else:
            for t in part.split():
                m |= 1 << B.parse_tile(t)
    return m


def revealed_mask(q):
    m = 0
    for t in q["water"]:
        m |= 1 << B.parse_tile(t)
    for v in q["hits"].values():
        for t in v:
            m |= 1 << B.parse_tile(t)
    return m


def compile_tr(tr, q=None):
    """DSL -> (formal question (kind, colour|None, arg), negate) or None for K/X.
    'any@' regions are read pragmatically as 'any ship tile not yet revealed' (the stateful reading the gold
    annotations follow: 'is there a ship in row G?' after a hit in G asks about further ships); a region that is
    fully revealed is K."""
    tr = tr.strip()
    if tr in ("K", "X") or not tr:
        return None
    neg = tr.startswith("!")
    if neg:
        tr = tr[1:]
    if tr.startswith("H:") or tr.startswith("V:"):
        return ("horizontal", COL[tr[2:]], None), neg ^ tr.startswith("V:")
    if tr.startswith("L:"):
        _, c, n = tr.split(":")
        return ("length", COL[c], int(n)), neg
    who, reg = tr.split("@", 1)
    m = region_mask(reg)
    if who == "any" and q is not None:
        m &= ~revealed_mask(q)
        if m == 0:
            return None
    return ("tiles", None if who == "any" else COL[who], m), neg


# ----------------------------------------------------------------------------- automatic rules
TYPO = [(r"horiz\w*|horz\w*|hori\w*", "horizontal"), (r"vert\w*|verit\w*", "vertical")]
TILE = r"\b([a-h])\s?([1-8])\b|\b([1-8])\s?([a-h])\b"


def target_colour(q):
    """colour of the unique hit-but-unsunk ship (discourse referent of 'it'), else None."""
    live = [k for k, v in q["hits"].items() if v and not q["sunk"]["RGPO".index(k)]]
    return CN[live[0]] if len(live) == 1 else None


def tiles_in(s):
    out = []
    for m in re.finditer(TILE, s):
        r, c = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
        out.append(r.upper() + c)
    return out


def auto(q):
    s = q["text"].lower().strip()
    for a, b in TYPO:
        s = re.sub(a, b, s)
    colours = [c for c in COL if re.search(r"\b" + c + r"\b", s)]
    # orientation of a named ship / of 'it'
    if re.fullmatch(r"(is |are )?(the )?(it|ship|ships?|this ship|that ship|this one|the ship)?\s*(going )?(horizontal|vertical)( or (horizontal|vertical))?\??", s):
        c = target_colour(q)
        if c and " or " not in s:
            return ("H:" if "horizontal" in s else "V:") + c, "auto-it-orient"
    m = re.fullmatch(r"(is )?(the )?(red|green|purple|orange)( ship| one)?( positioned| placed| going| facing| laid out)? ?(horizontal|vertical)(ly)?( or (horizontal|vertical))?\??", s)
    if m and not m.group(8):
        return ("H:" if m.group(6) == "horizontal" else "V:") + m.group(3), "auto-colour-orient"
    m = re.fullmatch(r"(is )?(the )?(red|green|purple|orange) ?(ship )?(horizontal|vertical)\??", s)
    if m:
        return ("H:" if m.group(5) == "horizontal" else "V:") + m.group(3), "auto-colour-orient"
    # single tile
    tl = tiles_in(s)
    if len(tl) == 1 and re.fullmatch(r"(is there |does |is |any |anything )?(a |any )?(ship|part of a ship|ship part|boat|piece)?\s*(at|on|in)?\s*(tile )?([a-h]\s?[1-8]|[1-8]\s?[a-h])\s*(have a ship|has a ship)?\??", s):
        return "any@" + tl[0], "auto-tile"
    if len(tl) == 1 and re.fullmatch(r"(what about|how about|and|ok|okay|try)?\s*([a-h]\s?[1-8]|[1-8]\s?[a-h])\s*\??", s):
        return "any@" + tl[0], "auto-tile"
    # rows / columns
    m = re.fullmatch(r"(are there |is there |any )?(any )?(a |ships?|boats?|ship parts?|parts?|ship pieces?)?\s*(ships? )?(in|on) (row|line) ([a-h])\??", s)
    if m:
        return "any@row:" + m.group(7).upper(), "auto-row"
    m = re.fullmatch(r"(are there |is there |any )?(any )?(a |ships?|boats?|ship parts?|parts?|ship pieces?)?\s*(ships? )?(in|on) (column|col) ([1-8])\??", s)
    if m:
        return "any@col:" + m.group(7), "auto-col"
    return None, None


def load():
    return [json.loads(l) for l in open(HERE / "data/human_questions.jsonl")]


def board_truth(cfg, fq):
    return bool(B.question_truth(np.array(cfg), fq)[0])


def main():
    Q = load()
    man_p = HERE / "bs_translations_manual.json"
    manual = json.load(open(man_p)) if man_p.exists() else {}
    games = {json.loads(l)["round_id"]: json.loads(l) for l in open(HERE / "data/human_games.jsonl")}
    rows = []
    for i, q in enumerate(Q):
        if str(i) in manual:
            tr, src = manual[str(i)], "manual"
        else:
            tr, src = auto(q)
        rows.append({"i": i, "tr": tr, "src": src})
    n_auto = sum(bool(r["src"]) and r["src"].startswith("auto") for r in rows)
    todo = [r["i"] for r in rows if r["tr"] is None]
    print("auto:", n_auto, "manual:", sum(r["src"] == "manual" for r in rows), "untranslated:", len(todo))
    # validation against the gold answer on the true board
    agree = dis = 0
    bad = []
    for r in rows:
        if not r["tr"]:
            continue
        q = Q[r["i"]]
        c = compile_tr(r["tr"], q)
        if c is None or q["gold_answer"] not in ("yes", "no"):
            continue
        fq, neg = c
        t = board_truth(games[q["round_id"]]["cfg"], fq) ^ neg
        if t == (q["gold_answer"] == "yes"):
            agree += 1
        else:
            dis += 1
            bad.append((r["i"], q["text"], r["tr"], q["gold_answer"], q["answer"], q["ctx"]))
    print("gold agreement", agree, "disagree", dis)
    gold_check = {"agree": agree, "disagree": dis, "n": agree + dis, "share": agree / (agree + dis),
                  "note": "translated program evaluated on the true board vs the BattleshipQA gold answer; the translator "
                          "saw the gold labels (human_questions_compact.txt), so this is a consistency check, not a blind "
                          "validation; the disagreeing translations were not revised"}
    json.dump({"rows": rows, "todo": todo, "bad": bad, "gold_check": gold_check},
              open(HERE / "out/answers/translation_status.json", "w"), indent=0)
    return rows, todo, bad


if __name__ == "__main__":
    main()
