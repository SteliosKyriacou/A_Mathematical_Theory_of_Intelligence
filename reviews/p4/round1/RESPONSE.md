# P4 round 1 — response to the referees and the action editor

Paper: *The Price of Computation: Control from Experiments, Simulator Calls and Thinking*
(`papers/p4_compute/`; builds `main.pdf` and `main_submission.pdf`).
Theory/editor items were handled by the theory fixer; the empirical items by the empirical fixer (see
`reviews/p4/round1/handoff_empirical.md`). Section numbers refer to the revised submission build.

---

## R1 (theory)

**M1 — Lipschitz `log2(k+1)` claim.** Fixed everywhere. Abstract, Introduction (contribution 2) and the paragraph
after Corollary `cor:lip` now say "on the bump (needle) priors that realise the classical lower bound". New
Remark `rem:lipcounter` gives your counterexample (f_j = −L|x−c_j|, one exact call at 0 identifies j, Γ = log2 N with
k = 1) and states that over the whole Lipschitz class exact real-valued calls have unbounded revealable information
(ℓ = ∞ in Theorem `thm:count`). The proof of Corollary `cor:lip` now says explicitly that each answer is a
deterministic relabelling of the binary indicator "the needle is in the cell of x". NUMBERS.md and THEORY.md updated.

**M2 — diagnostic redesign.** Section 7 rewritten.
* Definition `def:binding` now has the margin ε in both directions: information-limited iff Γ ≥ Γ*_k − ε;
  computation-limited iff Γ < Γ*_k − ε, with sub-labels effort-responsive / flat in effort. The plateau is now a
  sub-type of computation-limited (choosing experiments is computation; editor M3c).
* Tests renamed C1–C3 (T1 is P1's theorem): **C1a** non-inferiority H0: s ≤ s*_k·2^{−ε} (rejection ⇒
  information-limited); **C1b** H0: s ≥ s*_k·2^{−ε} (rejection ⇒ computation-limited); neither ⇒ **unresolved**;
  **C2** effort gain larger than ε (H0: s(T_max) ≤ 2^ε s(T0)); **C3** conversion on the exact posterior gap.
  "Information-limited" is a rejection, never a default; with only a reference (lower bound) on Γ*_k, C1a is not
  testable and no information-limited label is issued.
* `scripts/diagnostic_power.py` rewritten (exact success formula for the needle task, 4,000 replications, five
  agents incl. a small-effect agent with Δs = 0.08 as R2 asked, ε ∈ {0.1, 0.25, 0.5}, n from 20 to 12,800). Full
  confusion matrices in `results/diagnostic_power.json`; Table `tab:power` shows ε = 0.25 at n = 20 and n = 3,200.
  At n = 20, 86–91 % of cells of every type are unresolved and a wrong-side label occurs in ≤ 2.3 % (≤ 4.5 % over all
  ε, n). Every agent is classified correctly with probability ≥ 0.8 from n = 3,200 (agents ≥ 0.25 bits from the
  margin from n = 400–800). The script reproduces your observation for the old margin-free rule: 68–84 % of
  below-ceiling agents labelled information-limited at n = 20 (`old_rule`).
* Abstract: "Three one-sided tests decide" → tests "classify ... or return unresolved".

**M3 — posterior-sample Battleship example.** Relabelled and recomputed, as you suggested, with the exact ceiling:
DP over all adaptive 4-shot strategies on the 956 boards gives Γ*_k = 1.22 bits (s*_k = 0.652). New column
"DP-optimal" and row "acquisition gap to Γ*_k" in Table `tab:bscompute`. Every sample budget is computation-limited
at ε = 0.25: up to ~16 samples mostly conversion; from ~64 samples conversion is exhausted and the 0.51-bit residual
is acquisition (greedy shooting does not set up the fifth shot). Only the planning strategy is information-limited.
`battleship_compute.py` now checks that Γ*_k dominates every own-experience value (PASS).

**M4 — novelty claims.** Verified on the web and credited:
* (a) Prediction corollary: Garg–Raz–Tal STOC 2018 §4.4 "Lower bounds for weak learning" (checked in arXiv
  1708.02639: no hypothesis with non-negligible correlation with the true function). Theorem `thm:memory`(b) is now
  presented as known in substance, with our Fourier-sampling (Goldreich–Levin/KM-type) derivation from Raz's Thm 1 as
  a short self-contained proof. Garg–Kothari–Raz 2020 cited for related distinguishing bounds.
* (b) Blackwell example: now "an illustration, not a new phenomenon", crediting Xu et al. ICLR 2020 (computation
  creates usable information; decryption example) and Finzi et al. 2026 (epiplexity).
* (c) m-ary count: credited to Rakhlin–Sridharan–Tewari (NeurIPS 2010; JMLR 2015), noting their sequential
  fat-shattering dimension is ≥ Daniely's Ldim so our form is marginally sharper but "essentially theirs". The
  deterministic-call part of Theorem `thm:simpriced` is now described as the decision-tree leaf count composed with
  T1, with Köpf–Basin CCS 2007 (adaptive attack, ≤ r^n partition blocks) and Smith 2009 cited.
* Introduction "What is new and what is not" rewritten accordingly (known list extended; new list narrowed).

**M5 — non-vacuous corollaries.**
* Corollary `cor:irreducible` now states the count ⌈(γ − Γ*_sim(∞))/r_exp⌉ as its content, gives the per-strategy
  form s*(τ) ≤ B_exp(τ)·s*_sim(k(τ)), and says plainly that the goal-uniform r_exp makes the count loose for single
  goals and tight for identification-type goals. The multi-fidelity paragraph now says the counts are trivial there
  (R_exp(1) = 2.81 > ceiling 1.65; κ(1), κ(2) ≥ 1 vs exact 2, 4).
* New `scripts/noisy_irreducible.py` (PASS): (i) your suggestion on the multi-fidelity world with BSC experiments —
  still loose (p = 0.25: r_exp = 0.585 bits; γ = 1.4 needs exactly 4 experiments vs bound 1), reported honestly;
  (ii) a new instance where the counts are tight: identification of θ ∈ {0,1}^8, simulator right about 5 bits and
  ignorant of 3, erasure experiments with β = 0.25 (r_exp = 0.322 bits). Exact DP (checked against a brute-force
  Bayes recursion): min experiments 2/4/5/8 for γ = 5.5/6/6.5/7 vs bound 2/4/5/7; exchange rate κ(m) equals the bound
  for every m ≤ 8.
* Abstract sentence rephrased so the chain rule is credited with the count, not the qualitative claim.

**Minor issues.**
1. Ldim now defined by recursion on d (well founded for infinite classes), stated to coincide with Daniely et al.'s
   multiclass mistake trees; proof of Theorem `thm:count` updated.
2. Notation: answer levels m → ℓ (g_ℓ(k,d)); exchange rate e(m) → κ(m); tests T1–T3 → C1–C3.
3. Theorem `thm:chain`: the three properties (monotone, homogeneous, superadditive over a split) are stated in the
   text and in Appendix B.
4. Lean ↔ paper: docstrings of `chain_value_later`/`chain_value_earlier` fixed ("later block priced by Λ̄" /
   "earlier block priced by Λ"; Λ̄ may exceed N_F(k)); Table `tab:lean` and Section 3/8 say the Lean chain rules are
   form (i) for two blocks and Prop. `prop:gT`(iv), not form (ii). Names unchanged (axiom audit unchanged; line
   numbers unchanged; `lake build` passes).
5. Table `tab:lean` row: "deterministic experiments, |E|^{e(τ)} in place of B_exp"; the LdimLe-over-univ remark is in
   Section 8. (The unused `[DecidableEq E]` linter note is a section-variable artefact; left as is.)
6. Proposition `prop:callcost` now assumes a known f (F a singleton) and an explicit *oracle substitution* axiom
   (stronger than (M4)), with a sentence on when it holds.
7. Prop. `prop:gT`(v): "Blackwell's order does not imply the order of Γ*_T".
8. Prop. `prop:gT`(vi): the acquisition/conversion sentence replaced (conversion is agent-side; both sit in the last
   two terms).
9. Prop. `prop:diag`: Γ*_{T,k} defined; (c) (heuristic) removed; (b) states the non-anticipation assumption and that
   side information (memorised boards) breaks it, so negative E D is a contamination signal.
10. Section 2: effort settings are an analogy; the bound Γ ≤ Γ*_T is nominal for LLM effort levels.
11. Keep-r learner: exact form log2((1+2^{r−n})/(1+2^{−n})).
12. Digital-logic remark: "within a bit of trivial" with g_2(16,8) = 15.26 bits and 15.98 at d = 12; we did not
    compute N_F(16) for P2's table and say that the experiments do not test Theorem `thm:count`.
13. Raz's α: "a (small) constant fraction"; GRT's extractor generalisation cited.
14. Related work added (all verified on the web): Hay–Russell–Tolpin–Shimony UAI 2012; Lieder–Griffiths Psych. Rev.
    2017; Gershman–Horvitz–Tenenbaum Science 2015; Bull JMLR 2011; Plaskota 1996.
15. refs.bib: page numbers removed from the two ICLR entries (Merrill–Sabharwal, Snell et al.); RST, GRT §4.4
    (by section), Hay et al. added.
16. Prop. `prop:exact`(a): attainment is of Λ(transcript channel) under the uniform prior on the support, not of
    B_exp·N_F(k) or under the given π.

---

## R3 (action editor) — theory/editor items

**1. Anonymity.** New macros in `main.tex`: `\withheld{}` (drand round numbers), `\anonpath{named}{anon}` (repository
paths → neutral archive paths `experiments/…`, `scripts/…`, `lean/Compute.lean`), `\publicrepo` ("a public
timestamped repository (link withheld for review)"), `\leanref{name}{Lk}` (Lean identifiers → neutral labels L1–L12
in the submission build; the archive maps labels to names). Applied in all theory/editor files (Sections 3, 5, 8,
reproducibility, appendices) and, via the handoff, in the experiments files. The submission PDF was checked with
`pdftotext` for drand round numbers, Lean identifiers, `MTI`, repository paths, "public repository", author names
and GitHub URLs (results below in "Builds").

**2–5. Certificate, nulls, diagnostic application, logic conclusion.** See the empirical section below for the
data-side changes. On the theory side: the diagnostic definition now makes "choosing better questions is
computation" explicit (computation-limited includes acquisition loss; "flat in effort" replaces "plateau"), and the
Discussion/Conclusion no longer contrast "thinking" with "asking the right questions": the statement is that more
thinking tokens did not improve query choice, and that P2 had already found reasoning-alone logic losses to be
acquisition losses (disclosed next to the failed prediction). The certificate lemma is restated in Appendix A
(Lemma `lem:p1-cert`) with its hypothesis (Bayes blind value) and the explicit weakening when s0 is a reference rule.

**6. Related work.** Added and verified: Köpf–Basin CCS 2007; Smith FoSSaCS 2009; Finzi et al. 2026 (epiplexity,
arXiv 2601.03220); Gema et al. TMLR 2025 (inverse scaling in test-time compute); Gandhi et al. 2025 (BoxingGym); De
Sabbata et al. 2024 (rational metareasoning for LLMs); Hay et al. 2012; Garg–Kothari–Raz APPROX/RANDOM 2020;
Petroni et al. EMNLP 2019. Grand et al. 2026 is now discussed as the closest empirical precedent (LLM Battleship
captains with and without Bayesian Monte Carlo computation; claim checked against their abstract).

**7. Standalone appendix.** New Appendix A, "Results Used from the Companion Theory", states with short proofs:
T1 (column-maximum argument), cardinality form, identification attains revealable information, tensor rule
(P1's non-uniqueness proposition, part (i)), variable-length adaptive chain rule, private coins, acquisition and
conversion (with the per-game estimator), the certificate lemma, the inversion goal, the Fano-type bound, and the
two notions "resource-bounded attainable control" and "optimising under the prior". All "P1, '…'" by-name citations
in the theory files now point to these lemmas; the two failing names ("tensor rule", "optimising under the prior")
are restated there.

**8. Text reuse.** The first two Introduction paragraphs are rewritten in new words and structure (the ladder of
complexity assumptions and the coding analogy are re-expressed, not paraphrased).

**9. Key claims.** `VENUE.md` key-claims declaration rewritten to match the final text, including the diagnostic and
the Γ*_T items.

**Minor.** "What the theory now prices" → "What the theory prices". Figure 1 (computation budget) regenerated by
`scripts/fig_circuit.py` with the legend outside the axes (no overlap with the curves). Competing-interest wording
harmonised with P2/P3 ("affiliated with Saisho.ai"); the affiliation line is the author-decision value. Abstract
sentence 1 no longer presupposes the companion. Contribution 8 now says the experiments exercise the diagnostic, not
the bounds (m6). Merrill–Sabharwal's generalised pre-norm caveat restored and the effort-as-computation step marked
as an analogy (m5).

**Not done (author decisions / optional).** Option (b) of the anonymity question (declare TMLR's contextual
relaxation) is an author decision; we implemented option (a). Q1–Q3 (more models, preregistered replication) are
outside this revision; see the empirical section for what was run.

---

## R2 (empirical) and the empirical items of R3 — from `handoff_empirical.md` (empirical fixer, commit c8d78f5)

**R2 M1 / R3 M3b, M4 — logic ceiling.** Greedy Bayes recomputed on the 20 evaluation tasks: 17/20 for every tie-break
seed, failing the same three low-prior tasks that the agent fails at medium/high/xhigh. Pooled 81/100 vs 0.85:
p = 0.16. With the margin-based diagnostic every logic cell is **unresolved** (C1b p ≥ 0.72; C1a not testable, the
greedy reference is a lower bound). "Below the ceiling" and "the loss is in query choice" are withdrawn (query-choice
deficit visible only at low effort). The committed computation-limited prediction is reported as **not supported**
(no detectable effect of effort: max−low 0.00 [−0.20, 0.20], max−medium −0.10 [−0.26, 0.05]) and **not refuted**;
the text says it ran against P2's earlier acquisition finding and that P2 found a code scratchpad to help.

**R2 M2 / R3 M3a–b — Battleship verdicts.** The 1.43 reference is renamed "myopic max-information reference" (P3's
`qa_exact_info`) and treated as a lower bound: C1a not testable, so no information-limited label; every level is
unresolved at ε = 0.25 (low vs max Δ = 0.25, C1b p = 0.52). Descriptively: effort-responsive low→medium (+0.23 bits
per shot [0.07, 0.44], survives Holm), flat from medium (+0.02 [−0.04, 0.08]; gains > 0.08 bits/shot excluded). The
gain is acquisition; the exact posterior conversion gap (p_max − p_chosen) is 0.001–0.011 per shot and replaces the
realized-hit T3. Contamination checks added: excess hits +0.009 [−0.011, 0.031], question information −0.010
bits/question [−0.023, 0.005]: no evidence of memorisation. "Prediction held from medium on" removed. P3's
independent replication (low 1.41, medium 1.56) reported (R3 m8). Max Γ rounding fixed (1.63; CI 0.11).

**R2 M3 / R3 M1 — airfoil baseline and certificate.** Seven pre-specified blind rules evaluated; the untuned
thin-airfoil window rule (s0_R = 0.1675, 67/400) is the reference; ceiling 2.58 bits; all Γ 2.26 bits lower than
against the textbook argmax design. The "certificate of ≥ 2.8 bits of aerodynamic knowledge" is reframed as "success
above rule R, attributable to knowledge or internal computation", explicitly not a lower bound on an outside channel
(the spec's drag cap is a function of XFOIL; s0 is not the Bayes blind value; Lemma `lem:p1-cert` states the
hypothesis). A0 medium: 0.56 bits (0.29 / 0.09 with s0 uncertainty; does not survive Holm); B0: 1.51 bits (survives).
The ~10× dependence on the baseline (0.56 / 2.82 / 4.94) is stated as the main lesson.

**R2 M4 / R3 M2 — nulls, clustering, multiplicity, order.** "Bought no control" → "no detectable gain" with paired
CIs (Newcombe intervals for paired proportions) and exclusion bounds; session-level bootstrap/sensitivity reported;
Holm correction over 20 tests (Table `tab:holm`; survivors: Battleship medium>low and max>low, airfoil A0→A4, B0
above R); the sequential low→max order is disclosed as a time/serving confound; the non-monotone airfoil A0 curve is
discussed in the text.

**R2 M5 — max-effort airfoil.** Described precisely: each attempt was an ~18-minute call truncated at the output limit
(no usage record), then a continuation refused within 1–3 s; the cell is censored, not missing at random; tokens and
costs are lower bounds (US$172.14 to US$182.38; 3.84–4.35 M output tokens).

**R2 M6 — reproducibility and protocol.** Battleship sweep lines of `ai_games.jsonl` committed; both fresh sets
revealed and verified (commitment and answer key MATCH; `exp/p4/COMMITMENTS.md`, `exp/p4/revealed/`). Logic
commitment-after-generation now stated as a deviation that rests on trust (seed choice possible in principle);
prediction header committed after the five pilots (one on evaluation task lg01); ladder change {1,4,16} → {1,2,4,8},
A4 cell and airfoil effort block disclosed as post-plan changes; push time from local reflog.

**R2 M7 / R3 m1–m2 — airfoil references and per-call values.** "Dominates every reference curve" withdrawn: ahead of
textbook-mean GP-BO only at N = 1–2; GP-BO seeded with the agent's own condition-B design matches the agent. Per-call
values recomputed on the common baseline s0_R and per budget call; cross-agent per-call comparison dropped. Grading
robustness: insensitive to solver numerics (200/120 panel nodes, ITER 300), sensitive to the cap level (1 % cap:
A0 10→4).

**R2 minors / R3 m3–m8.** One-sided McNemar labels; logic conversion-loss caveat (all 20 true functions are in the
prior table); fresh-set id reuse and no-numpy sandbox disclosed; refusal-censored cell marked in Fig. `fig:effort`;
small-effect scenario added to the power study (theory side); Gema et al. 2025 cited at the airfoil effort result;
Merrill–Sabharwal pre-norm caveat (theory side); contribution 8 says the experiments do not test the bounds.

**Wording edits by the theory fixer in the empirical files (after the empirical DONE).** Revision-history phrases
("first draft", "a reviewer pointed out", "the reviewer's") removed from `sec_experiments.tex`, `app_exp.tex`,
`tab_airfoil.tex`, `tab_rules.tex` and the two caption/label strings in `paper_assets.py` (editor §8); a pointer to
Lemma `lem:p1-cert` added.

---

## Builds and checks
* `../../tectonic main.tex` and `main_submission.tex`: clean (no errors, no undefined references or citations).
* Page counts: `main_submission.pdf` 36 pp. (main text to the Discussion pp. 1–23; experiments pp. 13–21; Ethics/AI,
  AI-contribution and reproducibility statements pp. 24–25; references pp. 25–28; Appendix A (companion results)
  p. 29, B proofs pp. 30–31, C experimental details pp. 32–35, D contributions p. 36); `main.pdf` 48 pp. Growth comes from
  the standalone Appendix A, the diagnostic tables and the expanded experiments; TMLR has no page limit.
* Anonymity grep of `pdftotext main_submission.pdf` for author names, Saisho, /home, the author's GitHub URL, drand
  round numbers, `MTI`, Lean identifiers, repository paths, "public repository", "first draft", "reviewer": no hits.
* Lean: `lake build` passes; `lake env lean Axioms.lean` output identical to `lean/axioms_output.txt` (docstring-only
  change; names and line numbers unchanged).
* Scripts re-run with PASS: `diagnostic_power.py`, `battleship_compute.py`, `noisy_irreducible.py` (new),
  `fig_circuit.py` (new figure).
