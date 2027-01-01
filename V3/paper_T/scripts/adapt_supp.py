"""One-off adaptation of reused proof text (earlier development notes in papers/p1_theory, papers/p4_compute)
to Paper T's frozen notation and labels. Output: supp_alpha.tex, supp_value.tex, supp_rates.tex, supp_pnp.tex."""
import re
R = "../../papers/p1_theory/"
def rd(f): return open(R + f).read()

# ---- S2 alpha
s = rd("app_proofs_alpha.tex")
s = s.replace("\\section{Proofs for Section~\\ref{sec:alpha} (the \\texorpdfstring{$\\alpha$}{alpha}-family)}\n\\label{app:alpha}",
              "\\section{Proofs for Section~\\ref{sec:why} (why these quantities)}\n\\label{app:alpha}")
s = s.replace("Notation is that of Section~\\ref{sec:alpha} of the main paper", "Notation is that of Section~\\ref{sec:why}")
for i in range(4): s = s.replace(f"(A{i})", f"(B{i})")
s = s.replace("\\sigma", "\\nu")
# BSC formulas: crossover p -> varepsilon
s = s.replace("For $\\mathrm{BSC}_p$, $C_\\alpha=1+\\frac1{\\alpha-1}\\log((1-p)^\\alpha+p^\\alpha)$ and $C_\\infty=\\log(2(1-p))$",
              "For $\\mathrm{BSC}_\\varepsilon$, $C_\\alpha=1+\\frac1{\\alpha-1}\\log((1-\\varepsilon)^\\alpha+\\varepsilon^\\alpha)$ and $C_\\infty=\\log(2(1-\\varepsilon))$")
s = s.replace("$\\mathrm{BSC}_p$", "$\\mathrm{BSC}_\\varepsilon$")
s = s.replace("\\kappa C_\\alpha-c", "\\kappa' C_\\alpha-c")
s = s.replace("Proposition~\\ref{prop:tight-any}", "Proposition~\\ref{prop:tight-any}")
s = s.replace("\\paragraph{Battleship.} For a deterministic", "\\paragraph{Battleship (Section~\\ref{sec:why}).} For a deterministic")
open("supp_alpha.tex", "w").write(s)

# ---- S4 value
s = rd("app_proofs_value.tex")
s = re.sub(r"(?<![\\A-Za-z])L(?![A-Za-z])", r"{\\Lk}", s)
s = s.replace("\\Lambda(P)\\le {\\Lk}", "\\Lambda(P)\\le{\\Lk}")
s = re.sub(r"(?<![\\A-Za-z])L(?=s_0|V\()", r"{\\Lk}", s)
s = s.replace("tL_1", "t{\\Lk}_1")
s = "\\section{Proofs for Section~\\ref{sec:acq} (acquisition and the value of revealable bits)}\n\\label{app:value}\n\nWrite $\\Lk$ for a revelation level (a real number $\\ge1$) and $\\Lk(P)$ for the revelation factor of a channel.\n\n" + s
s = s.replace("\\file{papers/p1\\_theory/scripts/}", "\\file{papers/p1\\_theory/scripts/value\\_bits.py}")
open("supp_value.tex", "w").write(s)

# ---- S7 rates
s = rd("app_proofs_rates.tex")
s = s.replace("\\section{Proofs for Section~\\ref{sec:rates} (rates in an uncooperative world)}", "\\section{Proofs for Section~\\ref{sec:rates} (rates in an uncooperative world)}")
s = s.replace("numerical checks are produced by the scripts in \\file{papers/p4\\_theory/scripts/} (outputs in \\file{papers/p4\\_theory/results/})",
              "numerical checks are produced by the scripts in \\file{papers/p1\\_theory/scripts/rates/} (outputs and logs in its \\file{results/})")
s = s.replace("Lemma~\\ref{lem:rates-basic}(iii)", "the product form of posteriors (Lemma~\\ref{lem:rates-basic}(iii))", 1)
s = s.replace("(Section~\\ref{sec:formal})", "(Section~\\ref{sec:formal})")
# lemma statement for rates-basic (stated after Def. uncoop in main text; give it a label here)
lemma = ("\\begin{lemma}\\label{lem:rates-basic}\n(i) $D^*$ is nonincreasing, convex and continuous on $[0,\\infty)$, with $D^*(0)=D_{\\max}$. "
         "(ii) $D^*(k)=\\sup_{\\lambda\\ge0}[W_\\lambda(\\pi)-\\lambda k]$. (iii) In the local model the posterior after any history is a product "
         "$\\prod_jp_j(\\theta_j)$ of single-component posteriors.\n\\end{lemma}\n\n")
s = s.replace("\\paragraph{Lemma~\\ref{lem:rates-basic}.}", lemma + "\\paragraph{Proof of Lemma~\\ref{lem:rates-basic}.}")
# BSC crossover p -> varepsilon in the GRV, adaptivity and exponent parts
rep = [("one look and the majority rule give $p=h^{-1}(1-C)$", "one look and the majority rule give $\\varepsilon=h^{-1}(1-C)$"),
       ("the one-step posterior is $(1-p,p)$, and $I((1-p,p);\\mathrm{BSC}_p)<1-h(p)$", "the one-step posterior is $(1-\\varepsilon,\\varepsilon)$, and $I((1-\\varepsilon,\\varepsilon);\\mathrm{BSC}_\\varepsilon)<1-h(\\varepsilon)$"),
       ("$\\ln2-h_{\\mathrm e}(\\frac{1-k}2+kp)<k(\\ln2-h_{\\mathrm e}(p))$", "$\\ln2-h_{\\mathrm e}(\\frac{1-k}2+k\\varepsilon)<k(\\ln2-h_{\\mathrm e}(\\varepsilon))$"),
       ("the stopping risk is $b(s)=p^{|s|}/(p^{|s|}+(1-p)^{|s|})$. With $\\lambda=\\frac12-p$", "the stopping risk is $b(s)=\\varepsilon^{|s|}/(\\varepsilon^{|s|}+(1-\\varepsilon)^{|s|})$. With $\\lambda=\\frac12-\\varepsilon$"),
       ("$\\E d+(\\frac12-p)\\E N\\ge\\frac12$", "$\\E d+(\\frac12-\\varepsilon)\\E N\\ge\\frac12$"),
       ("(at $p=0.2$, $\\E N=", "(at $\\varepsilon=0.2$, $\\E N="),
       ("the smallest gap on $(1,8]$ is $1.2\\times10^{-3}$ at $p=0.2$", "the smallest gap on $(1,8]$ is $1.2\\times10^{-3}$ at $\\varepsilon=0.2$"),
       ("$D_0=D_1=D(p\\|1-p)=(1-2p)\\ln\\frac{1-p}p$", "$D_0=D_1=D(\\varepsilon\\|1-\\varepsilon)=(1-2\\varepsilon)\\ln\\frac{1-\\varepsilon}\\varepsilon$"),
       ("Fitted slopes at $p=0.2$", "Fitted slopes at $\\varepsilon=0.2$")
       ]
for a, b in rep:
    assert a in s, a
    s = s.replace(a, b)
s = s.replace("for the binary and the $M$-ary instance", "for the binary and the $M$-ary instance")
# 'q' as ship density in Battleship cells -> keep but call it q_c? NOTATION reserves q for beliefs: rename density to c=0.17
s = s.replace("so $D^*(k)=q(1-k)^+$ (the hull of $(0,q)$ and $(1,0)$); $D_\\pi(k)=h^{-1}(h(q)-k)$", "so $D^*(k)=0.17(1-k)^+$; $D_\\pi(k)=h^{-1}(h(0.17)-k)$")
s = s.replace("$1=0.342+0+0+0.658$ (drift, garbling, mismatch, $R_\\pi(0)=h(0.17)$", "$1=0.342+0+0+0.658$ (drift, garbling, mismatch, $R_\\pi(0)=h(0.17)$")
s = s.replace("$I(\\theta;H_N)=k\\,h(q)$ and $I(\\theta;a)=h(kq)-q\\,h(k)<k\\,h(q)$. At $k=0.5$ the price $k-R_\\pi(q(1-k))=0.262$ splits into drift $k(1-h(q))=0.171$",
              "with cell density $c=0.17$, $I(\\theta;H_N)=k\\,h(c)$ and $I(\\theta;a)=h(kc)-c\\,h(k)<k\\,h(c)$. At $k=0.5$ the price $k-R_\\pi(c(1-k))=0.262$ splits into drift $k(1-h(c))=0.171$")
s = s.replace("For $M=3$ and $q=0.1,0.2,0.3$", "For $M=3$ and crossover $0.1,0.2,0.3$")
open("supp_rates.tex", "w").write(s)

# ---- S8 P vs NP
s = rd("app_pnp.tex")
s = s.replace("This section expands the summary at the end of Section~\\ref{sec:computation} of the main paper. Notation is that of Definition~\\ref{def:bounded};",
              "This section expands the summary at the end of Section~\\ref{sec:compute}. Agents are Boolean circuits (Definition~\\ref{def:compmodel}), and $\\Delta_T=\\Gs-\\Gs_T=\\log(s^*/s^*_T)$ is the price of using the observation;")
s = s.replace("Section~\\ref{sec:value}", "Section~\\ref{sec:acq}")
s = s.replace("Definition~\\ref{def:bounded}", "Definition~\\ref{def:compmodel}")
s = s.replace("the agent efficiency $\\varepsilon=\\Gamma/\\Gamma^*$ measures exactly the shortfall that computation must close", "the shortfall $\\Gs-\\Gamma$ is exactly what computation must close")
open("supp_pnp.tex", "w").write(s)
print("ok")
