"""Parity world (Raz): information is plentiful, memory binds.

World x uniform on {0,1}^n; experience = stream of m samples (a_t, <a_t,x>), a_t uniform.
 * Lambda(P_m) = E_A[2^{rank A}]  (deterministic labels given A; |image of A| = 2^{rank})
   so R = log2 E 2^{rank} -> n, and identification attains it: Gamma*_id = R.
 * Prediction goal (fresh a* revealed at the end, guess <a*,x>):
   s0 = 1/2 + 2^{-n-1};  s* = 1/2 + E[2^{rank-n}]/2.
 * A natural bounded-memory learner ("keep the first r independent equations", memory about
   r(n+1) bits) has identification success E 2^{min(r,rank)-n} and prediction success
   1/2 + E 2^{min(r,rank)-n}/2: prediction control ~ 2^{r-n}/ln 2 until r ~ n, i.e. memory ~ n^2.
   (Illustration only; the lower bound for ALL learners is Raz's theorem.)
 * Fourier-sampling lemma (used to turn Raz's identification bound into a prediction bound):
   for any state map v = h(x, stream) and predictors g_v: {0,1}^n -> [-1,1],
   Pr[decoder outputs x] = E[ghat_v(x)^2] >= (2 adv)^2,  adv = Pr[correct prediction] - 1/2.
   Checked exhaustively on random garblings for n = 3,4,5.
Writes ../results/parity_memory.json.
"""
import json, math, random
import numpy as np

random.seed(3)
np.random.seed(3)


def rank_dist(n, m):
    p = np.zeros(n + 1); p[0] = 1.0
    for _ in range(m):
        q = np.zeros(n + 1)
        for r in range(n + 1):
            if p[r] == 0:
                continue
            up = 1 - 2.0 ** (r - n)
            q[r] += p[r] * (1 - up)
            if r < n:
                q[r + 1] += p[r] * up
        p = q
    return p


def parity_table(n, ms, rs):
    rows = []
    s0_id = 2.0 ** -n
    s0_pr = 0.5 + 2.0 ** (-n - 1)
    for m in ms:
        p = rank_dist(n, m)
        Lam = sum(p[r] * 2 ** r for r in range(n + 1))
        R = math.log2(Lam)
        s_pr = 0.5 + 0.5 * sum(p[r] * 2.0 ** (r - n) for r in range(n + 1))
        row = dict(n=n, m=m, R=R, Gamma_star_id=math.log2(Lam * s0_id / s0_id),
                   Gamma_star_pred=math.log2(s_pr / s0_pr))
        for r in rs:
            sid = sum(p[k] * 2.0 ** (min(k, r) - n) for k in range(n + 1))
            spr = 0.5 + 0.5 * sid
            row[f"keep{r}_mem_bits"] = r * (n + 1)
            row[f"keep{r}_Gamma_id"] = math.log2(sid / s0_id)
            row[f"keep{r}_Gamma_pred"] = math.log2(spr / s0_pr)
        rows.append(row)
    return rows


def fourier_check(n, trials):
    N = 2 ** n
    X = np.arange(N)
    # chi[x, a] = (-1)^{<a,x>}
    pc = np.array([[bin(x & a).count("1") % 2 for a in range(N)] for x in range(N)])
    chi = 1 - 2 * pc
    worst = np.inf
    for _ in range(trials):
        V = random.choice([2, 3, N // 2, N])
        h = np.random.randint(0, V, size=N)        # state = garbling of x (stream absorbed)
        mode = random.random()
        G = np.zeros((V, N))
        for v in range(V):
            xs = X[h == v]
            if len(xs) == 0:
                G[v] = np.random.choice([-1, 1], size=N)
                continue
            if mode < 0.5:   # Bayes predictor given the state
                G[v] = np.sign(chi[xs].mean(axis=0) + 1e-12)
            else:            # random bounded predictor
                G[v] = np.random.uniform(-1, 1, size=N)
        ghat = (G @ chi.T) / N                     # ghat[v, x] = E_a g_v(a) chi_x(a)
        corr = ghat[h, X]                          # per-world correlation
        adv = 0.5 * corr.mean()                    # Pr[correct] - 1/2 (avg over x, a)
        dec = (ghat[h, X] ** 2).mean()             # Pr[Fourier sampling outputs x]
        worst = min(worst, dec - 4 * adv ** 2)
    return dict(n=n, trials=trials, min_slack=float(worst), PASS=bool(worst >= -1e-12))


if __name__ == "__main__":
    out = {}
    out["table_n12"] = parity_table(12, [6, 12, 14, 18, 24], [2, 4, 6, 8, 10, 12])
    out["table_n24"] = parity_table(24, [24, 28, 32], [6, 12, 18, 22, 24])
    out["fourier"] = [fourier_check(n, 300) for n in (3, 4, 5)]
    ok = all(f["PASS"] for f in out["fourier"])
    out["PASS"] = ok
    for r in out["table_n12"]:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if "mem" not in k})
    for r in out["table_n24"]:
        print({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items() if "pred" in k or k in ("m", "R")})
    print(out["fourier"])
    print("PASS" if ok else "FAIL")
    json.dump(out, open("../results/parity_memory.json", "w"), indent=1)
