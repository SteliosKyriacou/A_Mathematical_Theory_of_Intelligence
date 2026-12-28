"""Exact (factored) posterior for Battleship, robust to concentrating formal-question answers.

pi_L(theta | shots, questions) is enumerated exactly, per length assignment (lengths -> colours):
  1. constraint propagation on per-ship span lists: water, own hits, other colours' hits, sunk length, length
     assignment, and every question that constrains a single ship (exact answers: tiles-question on a colour,
     horizontal, length; and 'any ship occupies T' answered NO = T is empty water for every ship);
  2. the first three ships in the generator's placement order (green, red, purple) are joined explicitly
     (pairwise non-overlap via bitmasks) -> triples with their exact prior weight 1/(352 n1 n2 n3); the prior
     weight does not depend on the last-placed ship (orange), so
  3. the orange ship is handled implicitly by a (triples x orange-spans) validity matrix (non-overlap, and the
     joint 'any ship occupies T' constraints), processed in chunks -> exact masses without materialising
     all configurations.
Noisy answers (answer correct with prob 1-eps) enter as likelihood factors instead of filters (same code path).
A question is (kind, colour|None, arg, answer[, eps]); eps defaults to 0 (exact).

API:
  tables(obs)      -> dict(P (64x9 outcome probs), hit, eig, revealed, Z (total unnormalised prior mass),
                           n (number of consistent configurations, exact), exact=True)
  logZ(obs)        -> log of the total prior mass of the consistent set (for answer probabilities:
                      P(answer | obs) = Z(obs + q)/Z(obs) for exact answers)
  sample(obs, n, rng) -> (n,4) configs drawn exactly from the posterior (no importance weights)
The cost is bounded by the size of the green-red-purple join (<= ~1e6 rows per assignment at the prior).
"""
from __future__ import annotations
import itertools
import math
import numpy as np
import bs_core as B

NS, NT = B.NS, B.NT
SM = B.SPAN_MASK
FIRST = np.array([B.SPAN_TILES[i][0] for i in range(NS)])
SECOND = np.array([B.SPAN_TILES[i][1] for i in range(NS)])
HORIZ = (SECOND - FIRST) == 1
POPC_OVL = np.bitwise_count(B.OVL).sum(1).astype(np.int64)
G_, R_, P_, O_ = 1, 0, 2, 3          # colour columns in placement order (green, red, purple, orange)
CHUNK = 250_000


def _qeps(q):
    return float(q[4]) if len(q) > 4 else 0.0


def _span_truth(q, c):
    """truth of single-ship question q for every span if the ship has colour column c (None if q is joint)."""
    kind, col = q[0], q[1]
    if kind == "tiles":
        if col is None:
            return None
        if col - 1 != c:
            return "na"
        return (SM & np.uint64(q[2])) != 0
    if col - 1 != c:
        return "na"
    if kind == "horizontal":
        return HORIZ
    if kind == "length":
        return B.SPAN_LEN == int(q[2])
    raise ValueError(kind)


def _ship_lists(obs, assign):
    """per-colour candidate span ids and per-span likelihood factors (None if all ones)."""
    base = [B._candidates(obs, c) for c in range(4)]
    lists, facs = [], []
    for c in range(4):
        ids = base[c][B.SPAN_LEN[base[c]] == assign[c]]
        f = np.ones(len(ids))
        for q in obs.questions:
            eps = _qeps(q)
            if q[0] == "tiles" and q[1] is None:
                if not q[3] and eps == 0:        # 'any' NO, exact: T is empty for every ship
                    ids_ok = (SM[ids] & np.uint64(q[2])) == 0
                    ids, f = ids[ids_ok], f[ids_ok]
                continue
            tr = _span_truth(q, c)
            if isinstance(tr, str):
                continue
            t = tr[ids] == bool(q[3])
            if eps == 0:
                ids, f = ids[t], f[t]
            else:
                f = f * np.where(t, 1 - eps, eps)
        lists.append(ids)
        facs.append(f)
    return lists, facs


def _joint_qs(obs):
    """questions that are joint over ships: 'any' tiles questions except exact NO answers (already propagated)."""
    out = []
    for q in obs.questions:
        if q[0] == "tiles" and q[1] is None:
            eps = _qeps(q)
            if q[3] or eps > 0:
                out.append((np.uint64(q[2]), bool(q[3]), eps))
    return out


def _iter_blocks(obs):
    """yield per (assignment, chunk): dict with triples (g,r,p span ids), wt (prior x per-ship factors),
    orange ids, orange factor, V (validity/likelihood matrix rows x orange)."""
    jq = _joint_qs(obs)
    for assign in sorted(set(itertools.permutations(obs.L))):
        lists, facs = _ship_lists(obs, assign)
        if any(len(l) == 0 for l in lists):
            continue
        Gl, Rl, Pl, Ol = lists[G_], lists[R_], lists[P_], lists[O_]
        gi, ri = np.nonzero((SM[Gl][:, None] & SM[Rl][None, :]) == 0)
        if gi.size == 0:
            continue
        occ2 = SM[Gl[gi]] | SM[Rl[ri]]
        # triples, chunked over pairs to bound memory
        step = max(1, 4_000_000 // max(1, len(Pl)))
        for a0 in range(0, gi.size, step):
            o2 = occ2[a0:a0 + step]
            pi_, pk = np.nonzero((o2[:, None] & SM[Pl][None, :]) == 0)
            if pi_.size == 0:
                continue
            pi_ += a0
            for c0 in range(0, pi_.size, CHUNK):
                ii, kk = pi_[c0:c0 + CHUNK], pk[c0:c0 + CHUNK]
                g, r, p = Gl[gi[ii]], Rl[ri[ii]], Pl[kk]
                u = B.OVL[g]
                n1 = NS - POPC_OVL[g]
                u = u | B.OVL[r]
                n2 = NS - np.bitwise_count(u).sum(1).astype(np.int64)
                u = u | B.OVL[p]
                n3 = NS - np.bitwise_count(u).sum(1).astype(np.int64)
                wt = 1.0 / (NS * n1.astype(float) * n2 * n3)
                wt = wt * facs[G_][gi[ii]] * facs[R_][ri[ii]] * facs[P_][kk]
                occ3 = SM[g] | SM[r] | SM[p]
                valid = (occ3[:, None] & SM[Ol][None, :]) == 0
                soft = []
                for T, ans, eps in jq:
                    h3 = (occ3 & T) != 0
                    ho = (SM[Ol] & T) != 0
                    if eps == 0:       # exact 'any ... yes': the triple or the orange ship must touch T
                        valid &= h3[:, None] | ho[None, :]
                    else:
                        soft.append((h3, ho, ans, eps))
                if soft:
                    # factor(row, col) = prod_q [h3_q(row) ? f_q(True) : f_q(ho_q(col))]; rows sharing the same
                    # h3 pattern share one column-factor vector -> a single pass over the matrix
                    code = np.zeros(len(occ3), dtype=np.int64)
                    for k, (h3, _, _, _) in enumerate(soft):
                        code |= h3.astype(np.int64) << k
                    uc, pidx = np.unique(code, return_inverse=True)
                    Fp = np.ones((len(uc), len(Ol)))
                    for k, (h3, ho, ans, eps) in enumerate(soft):
                        fT = (1 - eps) if ans else eps
                        fcol = np.where(ho == ans, 1 - eps, eps)
                        row_on = ((uc >> k) & 1).astype(bool)
                        Fp[row_on] *= fT
                        Fp[~row_on] *= fcol[None, :]
                    V = valid * (Fp[pidx] * facs[O_][None, :])
                else:
                    V = valid.astype(float)
                    if not np.all(facs[O_] == 1):
                        V *= facs[O_][None, :]
                yield {"g": g, "r": r, "p": p, "wt": wt, "O": Ol, "V": V, "valid": valid, "assign": assign}


def _sink_flags(obs):
    """sink[c][s]: True if span s (as ship c) has exactly one unrevealed tile (shooting it sinks)."""
    out = []
    for c in range(4):
        rem = np.bitwise_count(SM & ~np.uint64(obs.hits[c])).astype(np.int64)
        out.append(rem == 1)
    return out


def tables(obs, need_P=True):
    spanmass = np.zeros((4, NS))
    Z = 0.0
    n = 0
    for blk in _iter_blocks(obs):
        V, wt = blk["V"], blk["wt"]
        cnt = V.sum(1)
        rowm = wt * cnt
        Z += float(rowm.sum())
        n += int(np.count_nonzero(blk["valid"]))
        if need_P:
            spanmass[G_] += np.bincount(blk["g"], weights=rowm, minlength=NS)
            spanmass[R_] += np.bincount(blk["r"], weights=rowm, minlength=NS)
            spanmass[P_] += np.bincount(blk["p"], weights=rowm, minlength=NS)
            np.add.at(spanmass[O_], blk["O"], wt @ V)
    if Z <= 0:
        raise ValueError("no consistent board")
    out = {"Z": Z, "n": n, "exact": True, "ess": float(n)}
    if not need_P:
        return out
    sink = _sink_flags(obs)
    P = np.zeros((NT, 9))
    for c in range(4):
        m = spanmass[c] / Z
        P[:, c + 1] = (m * ~sink[c]) @ B.SPAN_BOOL
        P[:, c + 5] = (m * sink[c]) @ B.SPAN_BOOL
    P[:, 0] = 1.0 - P[:, 1:].sum(1)
    P = np.clip(P, 0, 1)
    rev = obs.revealed
    revealed = np.array([(rev >> x) & 1 for x in range(NT)], dtype=bool)
    hit = P[:, 1:].sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        ent = -np.nansum(np.where(P > 0, P * np.log2(P), 0.0), axis=1)
    hit[revealed] = np.nan
    ent[revealed] = np.nan
    out.update({"P": P, "hit": hit, "eig": ent, "revealed": revealed})
    return out


def logZ(obs):
    try:
        return math.log(tables(obs, need_P=False)["Z"])
    except ValueError:
        return -math.inf


def answer_prob(obs, q):
    """P(answer = q[3] | obs) for an exact question q (truth probability), by mass ratio."""
    o2 = obs.copy()
    o2.questions = list(obs.questions) + [tuple(q[:4])]
    return math.exp(logZ(o2) - logZ(obs))


def sample(obs, n, rng):
    """exact posterior samples: pick (block,row) by row mass, then the orange span by its V-row."""
    blocks, masses = [], []
    for blk in _iter_blocks(obs):
        rowm = blk["wt"] * blk["V"].sum(1)
        keep = rowm > 0
        if not keep.any():
            continue
        blocks.append({"g": blk["g"][keep], "r": blk["r"][keep], "p": blk["p"][keep], "O": blk["O"],
                       "V": blk["V"][keep]})
        masses.append(rowm[keep])
    tot = np.array([m.sum() for m in masses])
    if tot.sum() <= 0:
        raise ValueError("no consistent board")
    nb = rng.multinomial(n, tot / tot.sum())
    out = []
    for blk, m, k in zip(blocks, masses, nb):
        if k == 0:
            continue
        rows = rng.choice(len(m), k, p=m / m.sum())
        cfg = np.zeros((k, 4), dtype=np.int64)
        cfg[:, G_], cfg[:, R_], cfg[:, P_] = blk["g"][rows], blk["r"][rows], blk["p"][rows]
        Vr = blk["V"][rows]
        cum = np.cumsum(Vr, 1)
        u = rng.random(k) * cum[:, -1]
        j = (cum < u[:, None]).sum(1)
        cfg[:, O_] = blk["O"][j]
        out.append(cfg)
    cfg = np.concatenate(out)
    return cfg[rng.permutation(len(cfg))]


def work_bound(obs):
    """upper bound on the number of (green,red,purple,orange) cells the exact path visits."""
    tot = 0
    for assign in sorted(set(itertools.permutations(obs.L))):
        lists, _ = _ship_lists(obs, assign)
        tot += math.prod(len(l) for l in lists)
    return tot


EXACT_CELLS = 6e7      # exact whenever the (propagated) candidate product is below this (~<=2 s)
EXACT_CELLS_SOFT = 4e6  # lower threshold when noisy answers are present (they cannot prune the lists)
MIN_ESS = 2000         # IS accepted only with at least this effective sample size, else exact


def posterior_tables(obs, rng=None, n_is=200_000, exact_cells=EXACT_CELLS, force_exact=False):
    """Exact tables when the propagated candidate product is <= exact_cells (always the case once questions
    or shots concentrate the posterior); otherwise importance sampling (bs_core.posterior, validated against
    exact), and exact again whenever IS degenerates (no consistent draws or ESS < MIN_ESS)."""
    if any(_qeps(q) > 0 for q in obs.questions):
        exact_cells = min(exact_cells, EXACT_CELLS_SOFT)
    if force_exact or work_bound(obs) <= exact_cells:
        t = tables(obs)
        t["method"] = "exact"
        return t
    try:
        hard = obs.copy()
        hard.questions = [q for q in obs.questions if _qeps(q) == 0]
        soft = [q for q in obs.questions if _qeps(q) > 0]
        post = B.posterior(hard, rng or np.random.default_rng(0), n_is=n_is, exact_cap=0)
        if soft:   # noisy answers: reweight hard-constrained IS draws by the answer likelihoods
            lw = np.log(post["w"])
            for q in soft:
                t = B.question_truth(post["cfg"], q[:3]) == bool(q[3])
                lw += np.where(t, math.log(1 - _qeps(q)), math.log(_qeps(q)))
            w = np.exp(lw - lw.max()); w /= w.sum()
            post = dict(post, w=w, ess=float(1.0 / np.sum(w ** 2)))
        if post["ess"] < MIN_ESS:
            raise ValueError("IS degenerate")
    except ValueError:
        t = tables(obs)
        t["method"] = "exact_fallback"
        return t
    t = B.tile_tables(post, obs)
    t.update({"exact": False, "ess": post["ess"], "n": post["n"], "Z": float("nan"), "method": "IS"})
    return t
