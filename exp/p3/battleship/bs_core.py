"""Core of the Battleship (BattleshipQA) decision problem for the MTI framework.

World theta = placement of 4 labelled ships (R,G,P,O = colours 1..4) on an 8x8 grid, each ship a straight
horizontal/vertical span of length 2..5, ships non-overlapping (adjacency allowed).

Board-generating prior (exactly the authors' FastSampler, verified by verify_generator.py):
ships are placed sequentially; in the colour codes of the released boards/human data (1 red, 2 green, 3 purple,
4 orange, as displayed to participants) the placement order is green, red, purple, orange (the authors' sampler
places its label "R" first, and that ship carries code 2 in the released boards — verified on all 18 boards); each ship's span is drawn uniformly from all spans (any length 2..5)
that do not intersect the tiles of already placed ships. Hence
    pi(s_R,s_G,s_P,s_O) = 1/n0 * 1/n1 * 1/n2 * 1/n3,
n0 = 352 (all spans), n_k = #spans disjoint from the union of the first k ships.
The human interface displays the multiset of ship lengths L from the start (ship tracker), so the
decision-relevant prior is pi_L = pi( . | multiset of lengths = L).

Experience per shot: outcome o in {water, colour c not sunk, colour c sunk} (|O| <= 9).
Coordinates: tile index = 8*row + col; row letters A..H, column numbers 1..8 (e.g. "D3" = row 3, col 2).
"""
from __future__ import annotations
import itertools
import math
import numpy as np

SIZE = 8
NT = 64
LABELS = ["R", "G", "P", "O"]           # generator-internal labels (placement order)
PLACE_ORDER = [1, 0, 2, 3]               # column (colour-1) of the k-th placed ship: green, red, purple, orange
COLOR_NAMES = {1: "red", 2: "green", 3: "purple", 4: "orange"}
NAME_TO_COLOR = {"red": 1, "green": 2, "purple": 3, "orange": 4, "r": 1, "g": 2, "p": 3, "o": 4}


# ---------------------------------------------------------------- spans (same enumeration order as authors)
def _build_spans():
    spans = []  # list of (length, tiles)
    for L in range(2, 6):
        for i in range(SIZE - L + 1):          # vertical
            for j in range(SIZE):
                spans.append((L, [(i + k) * SIZE + j for k in range(L)]))
        for i in range(SIZE):                  # horizontal
            for j in range(SIZE - L + 1):
                spans.append((L, [i * SIZE + j + k for k in range(L)]))
    return spans


_SP = _build_spans()
NS = len(_SP)  # 352
SPAN_LEN = np.array([L for L, _ in _SP], dtype=np.int64)
SPAN_TILES = [t for _, t in _SP]
SPAN_BOOL = np.zeros((NS, NT), dtype=bool)
for s, (_, t) in enumerate(_SP):
    SPAN_BOOL[s, t] = True
SPAN_MASK = np.array([sum(1 << x for x in t) for t in SPAN_TILES], dtype=np.uint64)
# overlap bitsets over spans: OVL[s] = 352-bit set of spans intersecting s (stored as 6 uint64 words)
_NW = (NS + 63) // 64
OVL = np.zeros((NS, _NW), dtype=np.uint64)
_inter = (SPAN_BOOL.astype(np.int32) @ SPAN_BOOL.T.astype(np.int32)) > 0
for s in range(NS):
    idx = np.nonzero(_inter[s])[0]
    for j in idx:
        OVL[s, j // 64] |= np.uint64(1) << np.uint64(j % 64)
SPANS_BY_TILE = [set(np.nonzero(SPAN_BOOL[:, x])[0].tolist()) for x in range(NT)]


def popcount64(a):
    return np.bitwise_count(np.asarray(a, dtype=np.uint64)).astype(np.int64)


def tile_name(x: int) -> str:
    return "ABCDEFGH"[x // 8] + str(x % 8 + 1)


def parse_tile(s: str) -> int:
    s = s.strip().upper()
    if len(s) != 2 or s[0] not in "ABCDEFGH" or s[1] not in "12345678":
        raise ValueError(f"bad tile {s!r}")
    return "ABCDEFGH".index(s[0]) * 8 + int(s[1]) - 1


# ---------------------------------------------------------------- generator (exact re-implementation)
def sample_generator(seed: int, n: int):
    """Replicates FastSampler.populate_board on an empty board (same python-set operations and rng calls).
    Returns list of configs (tuple of 4 span ids in order R,G,P,O)."""
    rng = np.random.default_rng(seed)
    spans_by_id = list(range(NS))
    out = []
    for _ in range(n):
        glob = set(spans_by_id)
        avail_by_ship = {lab: glob.copy() for lab in LABELS}
        remaining = glob.copy()
        cfg = {}
        for lab in sorted(LABELS, key=lambda lb: len(avail_by_ship[lb])):
            av = avail_by_ship[lab].intersection(remaining)
            sid = rng.choice(list(av))
            cfg[lab] = int(sid)
            for t in SPAN_TILES[sid]:
                for s2 in SPANS_BY_TILE[t]:
                    remaining.discard(s2)
        g = [cfg[lab] for lab in LABELS]       # placement order
        file_cfg = [0, 0, 0, 0]
        for k, col in enumerate(PLACE_ORDER):
            file_cfg[col] = g[k]
        out.append(tuple(file_cfg))
    return out


def sample_prior_fast(rng, n):
    """Vectorised exact sampler from the generator prior (uniform over free spans = rejection). (n,4) array,
    columns = colours 1..4."""
    cfg = np.zeros((n, 4), dtype=np.int64)
    occ = np.zeros(n, dtype=np.uint64)
    for k in range(4):
        col = PLACE_ORDER[k]
        todo = np.arange(n)
        while todo.size:
            cand = rng.integers(0, NS, todo.size)
            ok = (SPAN_MASK[cand] & occ[todo]) == 0
            cfg[todo[ok], col] = cand[ok]
            occ[todo[ok]] |= SPAN_MASK[cand[ok]]
            todo = todo[~ok]
    return cfg


def config_to_grid(cfg) -> np.ndarray:
    g = np.zeros((SIZE, SIZE), dtype=np.int64)
    for c, s in enumerate(cfg):
        for t in SPAN_TILES[s]:
            g[t // 8, t % 8] = c + 1
    return g


def grid_to_config(grid) -> tuple:
    g = np.asarray(grid).reshape(-1)
    cfg = []
    for c in range(1, 5):
        tiles = sorted(np.nonzero(g == c)[0].tolist())
        m = sum(1 << t for t in tiles)
        s = np.nonzero(SPAN_MASK == np.uint64(m))[0]
        assert len(s) == 1, (c, tiles)
        cfg.append(int(s[0]))
    return tuple(cfg)


def config_lengths(cfg):
    return tuple(sorted(int(SPAN_LEN[s]) for s in cfg))


def log_prior_cfgs(cfg: np.ndarray) -> np.ndarray:
    """log pi for an (N,4) array of valid (non-overlapping) configs, under the generator prior."""
    cfg = np.asarray(cfg).reshape(-1, 4)
    u = np.zeros((cfg.shape[0], _NW), dtype=np.uint64)
    lp = np.full(cfg.shape[0], -math.log(NS))
    for k in range(3):
        u |= OVL[cfg[:, PLACE_ORDER[k]]]
        nk = NS - np.bitwise_count(u).sum(axis=1).astype(np.int64)
        lp -= np.log(nk)
    return lp


# ---------------------------------------------------------------- observations / posterior
class Obs:
    """Public experience: lengths multiset, water tiles, hit tiles per colour, sunk flags, formal questions."""

    def __init__(self, lengths):
        self.L = tuple(sorted(lengths))
        self.water = 0
        self.hits = [0, 0, 0, 0]
        self.sunk = [False] * 4
        self.questions = []  # (kind, color:int|None (1..4), arg, answer:bool); kind in {"tiles","horizontal","length"}

    def copy(self):
        o = Obs(self.L)
        o.water, o.hits, o.sunk, o.questions = self.water, list(self.hits), list(self.sunk), list(self.questions)
        return o

    @property
    def revealed(self):
        return self.water | self.hits[0] | self.hits[1] | self.hits[2] | self.hits[3]

    def add_shot(self, x, outcome):
        """outcome: 0 water, 1..4 colour not sunk, 5..8 colour sunk (colour = outcome-4)."""
        b = 1 << x
        if outcome == 0:
            self.water |= b
        else:
            c = outcome if outcome <= 4 else outcome - 4
            self.hits[c - 1] |= b
            if outcome > 4:
                self.sunk[c - 1] = True

    def key(self):
        return (self.L, self.water, tuple(self.hits), tuple(self.sunk), tuple(self.questions))


def shot_outcome(cfg, hits_before, x):
    """True outcome of shooting tile x on board cfg given previous hit masks."""
    for c in range(4):
        m = int(SPAN_MASK[cfg[c]])
        if (m >> x) & 1:
            newh = hits_before[c] | (1 << x)
            return c + 5 if (m & ~newh) == 0 else c + 1
    return 0


def _candidates(obs: Obs, c: int):
    W = np.uint64(obs.water)
    H = np.uint64(obs.hits[c])
    Hother = np.uint64(obs.hits[(c + 1) % 4] | obs.hits[(c + 2) % 4] | obs.hits[(c + 3) % 4])
    nh = bin(obs.hits[c]).count("1")
    ok = ((SPAN_MASK & W) == 0) & ((SPAN_MASK & H) == H) & ((SPAN_MASK & Hother) == 0)
    ok &= np.isin(SPAN_LEN, list(set(obs.L)))
    if obs.sunk[c]:
        ok &= SPAN_LEN == nh
    else:
        ok &= SPAN_LEN > nh
    return np.nonzero(ok)[0]


def question_truth(cfg, q):
    """Exact answer of a formal question q=(kind, color, arg) on config(s) cfg ((N,4) or (4,)). Returns bool array."""
    cfg = np.asarray(cfg).reshape(-1, 4)
    kind, col, arg = q[0], q[1], q[2]
    if kind == "tiles":
        T = np.uint64(arg)
        if col is None:
            occ = SPAN_MASK[cfg[:, 0]] | SPAN_MASK[cfg[:, 1]] | SPAN_MASK[cfg[:, 2]] | SPAN_MASK[cfg[:, 3]]
        else:
            occ = SPAN_MASK[cfg[:, col - 1]]
        return (occ & T) != 0
    if kind == "horizontal":
        s = cfg[:, col - 1]
        first = np.array([SPAN_TILES[i][0] for i in range(NS)])
        second = np.array([SPAN_TILES[i][1] for i in range(NS)])
        return (second[s] - first[s]) == 1
    if kind == "length":
        return SPAN_LEN[cfg[:, col - 1]] == int(arg)
    raise ValueError(kind)


def _q_filter(cfg, questions):
    keep = np.ones(cfg.shape[0], dtype=bool)
    for q in questions:
        keep &= question_truth(cfg, q[:3]) == q[3]
    return keep


def posterior(obs: Obs, rng=None, n_is=60000, exact_cap=40_000):
    """Weighted sample/enumeration of the posterior pi_L(theta | obs).
    Returns dict(cfg=(N,4) ints, w=(N,) normalised weights, exact=bool, ess=float).
    Per distinct length assignment (lengths -> colours): exact enumeration if the product of the four candidate
    list sizes is <= exact_cap, else importance sampling with a uniform proposal over each ship's candidate spans
    (weight = prior / proposal; unbiased for each assignment's mass)."""
    rng = rng or np.random.default_rng(0)
    cands = [_candidates(obs, c) for c in range(4)]
    assigns = sorted(set(itertools.permutations(obs.L)))
    cfgs, logws, all_exact = [], [], True
    plans = []
    for a in assigns:
        lists = [cands[c][SPAN_LEN[cands[c]] == a[c]] for c in range(4)]
        if any(len(l) == 0 for l in lists):
            continue
        plans.append(lists)
    if not plans:
        raise ValueError("no consistent board")
    n_per = max(3000, n_is // len(plans))
    for lists in plans:
        # exact enumeration (progressive join, smallest list first) when the candidate product is small
        sizes_i = [len(l) for l in lists]
        exact = math.prod(sizes_i) <= exact_cap
        if exact:
            order = np.argsort(sizes_i)
            cur = lists[order[0]][:, None]
            occ = SPAN_MASK[cur[:, 0]]
            for k in order[1:]:
                nxt = lists[k]
                ii = np.repeat(np.arange(cur.shape[0]), len(nxt))
                jj = np.tile(np.arange(len(nxt)), cur.shape[0])
                ok = (occ[ii] & SPAN_MASK[nxt[jj]]) == 0
                ii, jj = ii[ok], jj[ok]
                cur = np.concatenate([cur[ii], nxt[jj][:, None]], axis=1)
                occ = occ[ii] | SPAN_MASK[nxt[jj]]
        if exact:
            cfg = np.empty_like(cur)
            cfg[:, order] = cur
            keep = _q_filter(cfg, obs.questions)
            cfg = cfg[keep]
            if cfg.shape[0]:
                cfgs.append(cfg)
                logws.append(log_prior_cfgs(cfg))
            continue
        all_exact = False
        sizes = np.array([len(l) for l in lists], dtype=float)
        logq = -np.log(sizes).sum()
        draw = np.stack([l[rng.integers(0, len(l), n_per)] for l in lists], axis=1)
        m = SPAN_MASK[draw]
        ok = ((m[:, 0] & m[:, 1]) == 0) & ((m[:, 0] & m[:, 2]) == 0) & ((m[:, 0] & m[:, 3]) == 0) & \
             ((m[:, 1] & m[:, 2]) == 0) & ((m[:, 1] & m[:, 3]) == 0) & ((m[:, 2] & m[:, 3]) == 0)
        ok &= _q_filter(draw, obs.questions)
        draw = draw[ok]
        if draw.shape[0]:
            cfgs.append(draw)
            logws.append(log_prior_cfgs(draw) - logq - math.log(n_per))
    if not cfgs:   # IS found no configuration consistent with (concentrating) question answers
        raise ValueError("no consistent draw; use bs_exact.tables (exact factored posterior)")
    cfg = np.concatenate(cfgs)
    lw = np.concatenate(logws)
    w = np.exp(lw - lw.max())
    w /= w.sum()
    ess = 1.0 / np.sum(w ** 2)
    return {"cfg": cfg, "w": w, "exact": all_exact, "ess": float(ess), "n": int(cfg.shape[0])}


def tile_tables(post, obs: Obs):
    """From posterior: P(outcome | shoot x) for every tile (64 x 9), hit prob (64), EIG bits (64).
    Outcome 0 water, 1..4 colour hit not sunk, 5..8 colour hit and sunk."""
    cfg_all, w_all = post["cfg"], post["w"]
    P = np.zeros((NT, 9))
    CH = 400_000
    for a0 in range(0, cfg_all.shape[0], CH):
        cfg, w = cfg_all[a0:a0 + CH], w_all[a0:a0 + CH]
        for c in range(4):
            sb = SPAN_BOOL[cfg[:, c]]                      # N x 64
            rem = popcount64(SPAN_MASK[cfg[:, c]] & ~np.uint64(obs.hits[c]))  # unrevealed tiles of ship c
            sinks = (rem == 1)
            P[:, c + 1] += w @ (sb & ~sinks[:, None])
            P[:, c + 5] += w @ (sb & sinks[:, None])
    P[:, 0] = 1.0 - P[:, 1:].sum(axis=1)
    P = np.clip(P, 0, 1)
    rev = obs.revealed
    revealed = np.array([(rev >> x) & 1 for x in range(NT)], dtype=bool)
    hit = P[:, 1:].sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        ent = -np.nansum(np.where(P > 0, P * np.log2(P), 0.0), axis=1)
    hit[revealed] = np.nan
    ent[revealed] = np.nan
    return {"P": P, "hit": hit, "eig": ent, "revealed": revealed}


# ---------------------------------------------------------------- exact prior marginals (for blind values)
def exact_prior_marginals(L):
    """Exact pi_L(tile occupied) for all 64 tiles, by enumeration of all configs with length multiset L.
    Returns (marg[64], Z_L = pi(multiset L), n_configs)."""
    L = tuple(sorted(L))
    occ_tot = np.zeros(NT)
    Z = 0.0
    ncfg = 0
    for a in sorted(set(itertools.permutations(L))):
        lists = [np.nonzero(SPAN_LEN == a[c])[0] for c in range(4)]
        # pairs R,G
        ii = np.repeat(lists[0], len(lists[1])); jj = np.tile(lists[1], len(lists[0]))
        ok = (SPAN_MASK[ii] & SPAN_MASK[jj]) == 0
        ii, jj = ii[ok], jj[ok]
        for p in lists[2]:
            ok = ((SPAN_MASK[ii] | SPAN_MASK[jj]) & SPAN_MASK[p]) == 0
            r, g = ii[ok], jj[ok]
            u = OVL[r]
            n1 = NS - np.bitwise_count(u).sum(1)
            u = u | OVL[g]
            n2 = NS - np.bitwise_count(u).sum(1)
            u = u | OVL[p]
            n3 = NS - np.bitwise_count(u).sum(1)
            wt = 1.0 / (NS * n1 * n2 * n3)
            occ3 = SPAN_MASK[r] | SPAN_MASK[g] | SPAN_MASK[p]
            Ol = lists[3]
            valid = (occ3[:, None] & SPAN_MASK[Ol][None, :]) == 0      # n x |O|
            cnt = valid.sum(1)
            Z += float((wt * cnt).sum())
            ncfg += int(cnt.sum())
            # tiles of r,g,p weighted by wt*cnt ; tiles of O weighted by sum wt over valid
            wc = wt * cnt
            occ_tot += wc @ (SPAN_BOOL[r] | SPAN_BOOL[g] | SPAN_BOOL[p])
            occ_tot += (wt @ valid) @ SPAN_BOOL[Ol]
    return occ_tot / Z, Z, ncfg


def all_length_multisets():
    return sorted(set(tuple(sorted(c)) for c in itertools.product(range(2, 6), repeat=4)))
