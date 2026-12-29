"""Figure 1 (computation-bounded control vs formula size) from results/circuit_budget.json.

Writes ../figs/fig_circuit_theory.pdf (legend outside the axes, larger fonts; the experiment-side
paper_assets.py figure fig_circuit.pdf is no longer used by the paper).
"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
P4 = os.path.dirname(HERE)
d = json.load(open(os.path.join(P4, "results", "circuit_budget.json")))


def curve(key):
    v = d[key]
    if isinstance(v, dict):
        v = v.get("curve", v.get("Gamma_star_curve"))
    return list(v)


plt.rcParams.update({"font.size": 9})
fig, ax = plt.subplots(figsize=(6.4, 2.9))
series = [("blackwell-id", "-", "$o=x$, goal $x_1$"),
          ("blackwell-perm", "--", "$o=(x_1\\oplus x_2\\oplus x_3,\\,x_2,\\,x_3)$, goal $x_1$"),
          ("noisy-parity", "-.", "noisy $o$, goal parity"),
          ("noisy-majority", ":", "noisy $o$, goal majority")]
for key, ls, lab in series:
    c = curve(key)
    T = list(range(1, len(c) + 1))
    ax.step(T, c, where="post", ls=ls, lw=1.6, label=lab)
ax.set_xlabel("formula size $T$ (literal leaves)")
ax.set_ylabel("$\\Gamma^*_T$ (bits)")
ax.set_ylim(-0.03, 1.08)
ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(P4, "figs", "fig_circuit_theory.pdf"))
fig.savefig(os.path.join(os.environ.get("TMPDIR", "/tmp"), "fig_circuit_theory.png"), dpi=110)
print("wrote figs/fig_circuit_theory.pdf")
