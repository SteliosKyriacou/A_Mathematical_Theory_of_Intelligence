"""Dual-role actions (Battleship shots that are both experiments and scored actions): whole-game
decomposition by hybrid-policy telescoping, exactly, on small boards.

Model: board r x c, ships (lengths), uniform prior over legal placements. Each step the agent either
SHOOTS an unshot tile (observes hit/miss exactly; the shot counts toward the goal) or ASKS "is tile x
occupied?" (answer flipped w.p. EPS, no repeats). Goal (G2-like): every ship tile has been shot by the
end of the n_t steps (binary). Static mode: questions only, then one final shot, goal = that shot hits.

For an agent (belief map q_h from a prior rho with likelihood tempering gamma, policy = belief-optimal
plan with probability 1-eta, uniform random legal action with probability eta) we compute exactly:
  s*   = V*_pi(root)                     (best closed-loop policy)
  s    = agent's success
  s(sigma_t) = E_sigma V*_pi(h_t)        (agent for t steps, then optimal)
  delta_t = log s(sigma_t)/s(sigma_{t+1}) >= 0, sum_t delta_t = log s*/s
  delta_t^int = log E V*_pi(h_t) / E V*_pi(h_t, a_q(h_t)),  a_q = argmax_a V*_{q_h}(h_t, a)
  delta_t^dec = log E V*_pi(h_t, a_q) / E V*_pi(h_t, a_t)
Checks: identity, signs, per-history Hilbert bound V*_p(h)/V*_p(h,a_q) <= 2^{d_H(p_h,q_h)}, static
reduction (question-step deltas sum to L_acq, final step = L_int + L_dec), sequential ceiling
s* <= Lambda(P_sigma*) s0^OL, and the per-shot G1 accounting is not a decomposition.
Run: nice -n 19 python dual_role.py  (-> out/dual_role.json)
"""
import itertools, json, math, os, sys
import numpy as np

L2 = np.log2
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
res = {}


def check(name, ok, **info):
    res[name] = dict(pass_=bool(ok), **info)
    print(("PASS " if ok else "FAIL ") + name, info)


def dH(p, q):
    if np.any((p > 1e-300) != (q > 1e-300)):
        return math.inf
    m = p > 1e-300
    r = p[m] / q[m]
    return L2(r.max()) - L2(r.min())


class Game:
    def __init__(self, R, C, ships, n_t, eps, mode="game", allow_q=True, allow_s=True):
        self.R, self.C, self.NT = R, C, R * C
        segs = lambda L: [frozenset(r * C + c + i for i in range(L)) for r in range(R) for c in range(C - L + 1)] + \
            ([frozenset((r + i) * C + c for i in range(L)) for r in range(R - L + 1) for c in range(C)] if L > 1 else [])
        boards = set()
        for combo in itertools.product(*[segs(L) for L in ships]):
            if sum(len(s) for s in combo) == len(frozenset().union(*combo)):
                boards.add(frozenset().union(*combo))
        self.boards = sorted(boards, key=sorted)
        self.nB = len(self.boards)
        self.Occ = np.zeros((self.nB, self.NT))
        for i, b in enumerate(self.boards):
            self.Occ[i, list(b)] = 1
        self.n_t, self.eps, self.mode = n_t, eps, mode
        self.allow_q, self.allow_s = allow_q, allow_s
        self.memo = {}

    # action = ('s', x) or ('q', x); state = (shots frozenset, asked frozenset, t)
    def legal(self, shots, asked, t):
        last = t == self.n_t - 1
        acts = []
        if self.mode == "static":
            if last:
                return [("s", x) for x in range(self.NT)]
            return [("q", x) for x in range(self.NT) if x not in asked]
        if self.allow_s:
            acts += [("s", x) for x in range(self.NT) if x not in shots]
        if self.allow_q and not last:
            acts += [("q", x) for x in range(self.NT) if x not in asked and x not in shots]
        return acts

    def obs_lik(self, a):  # returns list of (y, likelihood vector over boards)
        kind, x = a
        occ = self.Occ[:, x]
        if kind == "s":
            return [(1, occ), (0, 1 - occ)]
        e = self.eps
        return [(1, occ * (1 - e) + (1 - occ) * e), (0, (1 - occ) * (1 - e) + occ * e)]

    def terminal(self, w, shots):  # unnormalised value
        if self.mode == "static":
            raise RuntimeError
        sh = np.zeros(self.NT); sh[list(shots)] = 1
        done = (self.Occ * (1 - sh)).sum(1) == 0
        return float(w @ done)

    def V(self, w, shots, asked, t):
        """unnormalised optimal continuation value under weights w (law of theta jointly with h)."""
        tot = w.sum()
        if tot <= 0:
            return 0.0
        if t == self.n_t:
            return self.terminal(w, shots) if self.mode != "static" else 0.0
        key = (shots, asked, t, tuple(np.round(w / tot, 12)))
        if key in self.memo:
            return self.memo[key] * tot
        best = max(self.Qv(w, shots, asked, t, a) for a in self.legal(shots, asked, t))
        self.memo[key] = best / tot
        return best

    def Qv(self, w, shots, asked, t, a):
        kind, x = a
        if self.mode == "static" and t == self.n_t - 1:
            return float(w @ self.Occ[:, x])
        v = 0.0
        for y, lk in self.obs_lik(a):
            w2 = w * lk
            if kind == "s":
                v += self.V(w2, shots | {x}, asked, t + 1)
            else:
                v += self.V(w2, shots, asked | {x}, t + 1)
        return v

    def step(self, shots, asked, a):
        kind, x = a
        return (shots | {x}, asked) if kind == "s" else (shots, asked | {x})


def agent_eval(g, pi, rho, gamma, eta, greedy=False, trust=False):
    """Exact evaluation over the agent's trajectories; returns dict with s, per-step quantities."""
    T = g.n_t
    EV = np.zeros(T + 1); EVaq = np.zeros(T); EVa = np.zeros(T); hil_viol = 0.0
    s_total = 0.0
    # stack of (w_true, w_belief_loglik-tempered, shots, asked, t)
    stack = [(pi.copy(), rho.copy(), frozenset(), frozenset(), 0)]
    while stack:
        w, wq, shots, asked, t = stack.pop()
        if w.sum() <= 1e-15:
            continue
        Vt = g.V(w, shots, asked, t)
        EV[t] += Vt
        if t == T:
            continue
        acts = g.legal(shots, asked, t)
        qv = [g.Qv(w, shots, asked, t, a) for a in acts]
        if greedy:  # shoots the max-marginal unshot tile (G1-greedy), never asks
            qn = wq / wq.sum(); marg = qn @ g.Occ
            cand = [i for i, a in enumerate(acts) if a[0] == "s"]
            iq = max(cand, key=lambda i: marg[acts[i][1]])
        else:
            bq = [g.Qv(wq / wq.sum(), shots, asked, t, a) for a in acts]
            iq = int(np.argmax(bq))
        EVaq[t] += qv[iq]
        pol = np.full(len(acts), eta / len(acts)); pol[iq] += 1 - eta
        EVa[t] += float(pol @ np.array(qv))
        p = w / w.sum(); q = wq / wq.sum()
        if not greedy:
            lhs = L2(Vt / qv[iq]) if qv[iq] > 0 else (math.inf if Vt > 0 else 0)
            hil_viol = max(hil_viol, lhs - dH(p, q))
        if g.mode == "static" and t == T - 1:
            continue
        for i, a in enumerate(acts):
            if pol[i] <= 0:
                continue
            sh2, as2 = g.step(shots, asked, a)
            for y, lk in g.obs_lik(a):
                lq = lk if not (trust and a[0] == "q") else (g.Occ[:, a[1]] if y == 1 else 1 - g.Occ[:, a[1]]) + 1e-9
                stack.append((w * lk * pol[i], wq * (lq ** gamma), sh2, as2, t + 1))
    return dict(EV=EV, EVaq=EVaq, EVa=EVa, hil=hil_viol)


def decompose(g, pi, rho, gamma, eta, **kw):
    r = agent_eval(g, pi, rho, gamma, eta, **kw)
    EV = r["EV"]
    s_star = EV[0]
    if g.mode == "static":
        s = r["EVa"][-1]
    else:
        s = EV[-1]
    delta = [L2(EV[t] / r["EVa"][t]) for t in range(g.n_t)]
    dint = [L2(EV[t] / r["EVaq"][t]) for t in range(g.n_t)]
    ddec = [L2(r["EVaq"][t] / r["EVa"][t]) for t in range(g.n_t)]
    # s(sigma_{t+1}) = E V*(h_t, a_t) must equal E V*(h_{t+1})
    hyb_err = max(abs(r["EVa"][t] - EV[t + 1]) for t in range(g.n_t - 1)) if g.n_t > 1 else 0.0
    return dict(s_star=s_star, s=s, delta=delta, dint=dint, ddec=ddec, hyb_err=hyb_err, hil=r["hil"])


def run_game_checks():
    g = Game(3, 3, [2], n_t=3, eps=0.2)
    rng = np.random.default_rng(7)
    pi = rng.dirichlet(np.ones(g.nB))          # non-uniform generator (breaks the board symmetries)
    rows = []
    ok_id = ok_sign = ok_hil = True
    agents = [("bayes", pi, 1.0, 0.0), ("wrong_prior", None, 1.0, 0.0), ("conservative", pi, 0.5, 0.0),
              ("overconf", pi, 3.0, 0.0), ("trusting", pi, 1.0, 0.0), ("ignorant_prior", np.ones(12) / 12, 1.0, 0.0), ("bayes+noise", pi, 1.0, 0.3), ("wrong+noise", None, 1.0, 0.3)]
    for name, rho, gamma, eta in agents:
        if rho is None:
            rho = 0.1 * np.ones(g.nB) / g.nB; rho[3] += 0.9   # fixated on one board
        d = decompose(g, pi, rho, gamma, eta, trust=(name == "trusting"))
        tot = L2(d["s_star"] / d["s"])
        ok_id &= abs(sum(d["delta"]) - tot) < 1e-9 and d["hyb_err"] < 1e-12 and \
            max(abs(a + b - c) for a, b, c in zip(d["dint"], d["ddec"], d["delta"])) < 1e-9
        ok_sign &= min(d["delta"]) > -1e-12 and min(d["dint"]) > -1e-12
        ok_hil &= d["hil"] <= 1e-9
        rows.append(dict(agent=name, s_star=d["s_star"], s=d["s"], loss=tot, delta=d["delta"], dint=d["dint"],
                         ddec=d["ddec"], L_int=sum(d["dint"]), L_dec=sum(d["ddec"])))
        print(name, round(d["s_star"], 4), round(d["s"], 4), [round(x, 4) for x in d["delta"]])
    check("dual_identity_sum_delta_eq_log_sstar_over_s", ok_id, board="3x3, ship 2, 3 steps, eps=0.2", rows=rows)
    check("dual_signs_delta_ge0_dint_ge0", ok_sign)
    check("dual_per_step_hilbert_bound", ok_hil)
    # sequential ceiling: s* <= Lambda(P_sigma*) * s0^OL. s0^OL: best fixed sequence of shots (questions useless open loop)
    best_ol = 0.0
    for seq in itertools.combinations(range(g.NT), g.n_t):  # (questions are useless open loop)
        best_ol = max(best_ol, g.terminal(pi, frozenset(seq)))
    # Lambda of the optimal policy's transcript channel: sum over transcripts of max_theta P(h|theta)
    lam = 0.0
    stack = [(np.ones(g.nB), frozenset(), frozenset(), 0)]
    while stack:
        lik, shots, asked, t = stack.pop()
        if t == g.n_t:
            lam += lik.max(); continue
        w = pi * lik
        if w.sum() <= 0:
            lam += 0; continue
        acts = g.legal(shots, asked, t)
        a = acts[int(np.argmax([g.Qv(w, shots, asked, t, a) for a in acts]))]
        sh2, as2 = g.step(shots, asked, a)
        for y, lk in g.obs_lik(a):
            stack.append((lik * lk, sh2, as2, t + 1))
    s_star = rows[0]["s_star"]
    check("dual_sequential_ceiling_sstar_le_Lambda_s0OL", s_star <= lam * best_ol + 1e-12, s_star=s_star, s0_OL=best_ol,
          Lambda=lam, Gamma_star=float(L2(s_star / best_ol)), R=float(L2(lam)))


def run_static_checks():
    """questions then one final shot (goal: it hits): sequential deltas reduce to the static terms."""
    g = Game(2, 4, [2], n_t=3, eps=0.2, mode="static")
    pi = np.ones(g.nB) / g.nB
    rng = np.random.default_rng(3)
    worst = 0.0; rows = []
    for trial in range(6):
        rho = rng.dirichlet(np.ones(g.nB)); gamma = [1, .5, 3][trial % 3]; eta = [0, .3][trial % 2]
        d = decompose(g, pi, rho, gamma, eta)
        # static quantities: s*_K = V*(root); s*_tau = E_h max_x v_h(x) over the agent's question transcripts
        # = E V*(h_{K}) (= EV[K]); L_acq = log s*_K/s*_tau; final-step delta = L_int + L_dec
        L_acq_seq = sum(d["delta"][:-1])
        # recompute static terms independently by enumerating the agent's transcripts
        r = agent_eval(g, pi, rho, gamma, eta)
        s_tau = r["EV"][g.n_t - 1]
        L_acq = L2(d["s_star"] / s_tau)
        L_int = L2(s_tau / r["EVaq"][-1]); L_dec = L2(r["EVaq"][-1] / r["EVa"][-1])
        worst = max(worst, abs(L_acq_seq - L_acq), abs(d["dint"][-1] - L_int), abs(d["ddec"][-1] - L_dec))
        rows.append(dict(L_acq=L_acq, L_acq_seq=L_acq_seq, L_int=L_int, L_dec=L_dec,
                         question_step_dint=d["dint"][:-1], question_step_ddec=d["ddec"][:-1]))
    check("dual_static_reduction_question_steps_sum_to_L_acq", worst < 1e-9, max_err=worst, rows=rows)


def g1_counterexample():
    """Per-shot G1 accounting (shot t charged log(max marginal / marginal of shot tile)) vs whole game."""
    found = None
    for (R, C, ships, n_t) in [(1, 5, [2], 3), (1, 6, [2], 3), (1, 6, [3], 4), (2, 3, [2], 3), (2, 4, [2], 3),
                               (2, 4, [2], 4), (3, 3, [2], 3), (1, 7, [3], 4), (2, 4, [3], 4), (3, 3, [3], 4),
                               (1, 6, [2, 1], 4), (2, 3, [2, 1], 4)]:
        g = Game(R, C, ships, n_t=n_t, eps=0.0, allow_q=False)
        pi = np.ones(g.nB) / g.nB
        dg = decompose(g, pi, pi, 1.0, 0.0, greedy=True)
        loss_greedy = L2(dg["s_star"] / dg["s"])
        # G1 per-shot loss of the optimal agent: along its trajectories
        g1 = 0.0; stack = [(pi.copy(), frozenset(), 0)]; num = den = 0.0
        while stack:
            w, shots, t = stack.pop()
            if t == n_t or w.sum() <= 0:
                continue
            acts = g.legal(shots, frozenset(), t)
            a = acts[int(np.argmax([g.Qv(w, shots, frozenset(), t, a) for a in acts]))]
            marg = (w / w.sum()) @ g.Occ
            un = [x for x in range(g.NT) if x not in shots]
            num += w.sum() * max(marg[un]); den += w.sum() * marg[a[1]]
            for y, lk in g.obs_lik(a):
                stack.append((w * lk, shots | {a[1]}, t + 1))
        g1_opt = L2(num / den)
        print(R, C, ships, n_t, "greedy whole-game loss", round(loss_greedy, 4), "optimal agent G1 per-shot loss", round(g1_opt, 4))
        if g1_opt > 1e-6 and found is None:
            found = dict(board=f"{R}x{C}", ships=ships, n_t=n_t, s_star=dg["s_star"], s_greedy=dg["s"],
                         greedy_whole_game_loss_bits=loss_greedy, greedy_G1_loss_bits=0.0, note="greedy is also optimal here; the DP-optimal agent (another optimal tie-break) is charged by G1 accounting",
                         optimal_agent_G1_loss_bits=g1_opt, optimal_agent_whole_game_loss_bits=0.0)
    check("dual_G1_per_shot_split_is_not_a_decomposition", found is not None, example=found)


if __name__ == "__main__":
    g1_counterexample()
    run_static_checks()
    run_game_checks()
    json.dump(res, open(os.path.join(OUT, "dual_role.json"), "w"), indent=1, default=float)
    print(sum(r["pass_"] for r in res.values()), "/", len(res), "PASS")
