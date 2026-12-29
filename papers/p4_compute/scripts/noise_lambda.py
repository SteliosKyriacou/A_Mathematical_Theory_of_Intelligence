"""Revelation factor of one simulator call at accuracy delta (continuous outputs).

Model: the call at x returns y = f(x) + e, with f(x) ranging over an interval [0,B] as f ranges
over F (the worst case for Lambda), and
  (U) e ~ Uniform[-delta, delta]:  Lambda = int max_mu p(y|mu) dy = 1 + B/(2 delta)
  (G) e ~ N(0, sigma^2):           Lambda = 1 + B/(sigma sqrt(2 pi))
  (Q) y = quantiser with cells of width 2 delta (deterministic): Lambda = #cells hit
      = ceil(B/(2delta)) or +1 depending on alignment (<= 1 + B/(2 delta) + 1).
Checks the closed forms by numerical integration.  Writes ../results/noise_lambda.json.
"""
import json, math
import numpy as np


def lam_numeric(pdf, B, lo, hi, n=400001, nmu=2001):
    y = np.linspace(lo, hi, n)
    mus = np.linspace(0, B, nmu)
    # max over mu of pdf(y - mu): for unimodal symmetric pdf the max is at the projection of y on [0,B]
    proj = np.clip(y, 0, B)
    vals = pdf(y - proj)
    # sanity: brute-force max on a coarse grid
    yc = np.linspace(lo, hi, 2001)
    brute = np.max(pdf(yc[:, None] - mus[None, :]), axis=1)
    assert np.all(brute <= pdf(yc - np.clip(yc, 0, B)) + 1e-9) and np.allclose(brute, pdf(yc - np.clip(yc, 0, B)), rtol=1e-2, atol=1e-3)
    return np.trapezoid(vals, y)


out = {}
ok = True
for B in (1.0, 4.0, 10.0):
    for d in (0.05, 0.25, 1.0):
        pdfU = lambda z, d=d: (np.abs(z) <= d) / (2 * d)
        lu = lam_numeric(pdfU, B, -2 * d, B + 2 * d)
        fu = 1 + B / (2 * d)
        s = d
        pdfG = lambda z, s=s: np.exp(-z ** 2 / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
        lg = lam_numeric(pdfG, B, -12 * s, B + 12 * s)
        fg = 1 + B / (s * math.sqrt(2 * math.pi))
        out[f"B={B},delta={d}"] = dict(uniform_num=lu, uniform_formula=fu, gauss_num=lg, gauss_formula=fg,
                                       R_uniform_bits=math.log2(fu), R_gauss_bits=math.log2(fg))
        ok &= abs(lu - fu) / fu < 1e-3 and abs(lg - fg) / fg < 1e-4
out["PASS"] = bool(ok)
for k, v in out.items():
    print(k, v if k == "PASS" else {a: round(b, 4) for a, b in v.items()})
print("PASS" if ok else "FAIL")
json.dump(out, open("../results/noise_lambda.json", "w"), indent=1)
