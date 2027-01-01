# Response to round-1 reports on Paper T

Reports: `R1_theory.md` (minor revision; M1–M3, minors 1–16) and `R2_lean_editor.md` (major revision; majors 1–8,
minors). Numbers below refer to the revised PDFs (main 51 pp incl. references and statements, supplement 32 pp).
Every changed number is traced in `V3/paper_T/NUMBERS.md` ("Round-1 additions"); every new or changed result in
`V3/theory/THEOREMS.md` ("Round-1 revision").

## Author decisions

* **Title kept** (*A Mathematical Theory of Intelligence — Theory*). Editor M5 is answered by a new Section 13,
  *How Far the Analogy with Shannon Goes*, which compares the theory property by property with Shannon's (unique
  quantity, exact answers, surprise, design principle) and states what is and is not achieved (below, R2-M5).
* **Headline definition unchanged, verbatim**: "Intelligence is how well you turn what you know and can learn about
  the world into a better chance of reaching your goal." It is now delivered in full (R2-M4).

## R1 (theory) — majors

**M1. Prices of computation (Thm 9.3, was 10.3).** Fixed. The computation model is now explicit (Def. 9.1:
acquisition class 𝒮_{T_a}, belief-representation class ℬ_{T_i}, decision class 𝒟_{T_d}, properties M1–M4).
(b)/(d) use *chained pipeline* prices: Δ_acq against s*_K, Δ_int given the best acquisition of its class, Δ_dec
given both; (c) is *agent-relative* (Δ_int^τ, Δ_dec^{τ,q} with residuals ≥ 0 when the agent's component lies in its
class). Text, S6, `anatomy_compute.py` (new model; checks: nonnegative, monotone, vanishing; pipeline identity to
1e−10; Δ_comp ≤ sum in 30,000 triples, strict in 15,171; residuals ≥ 0) and Lean `pipeline_price_le` (log algebra of
(b),(d) with the orderings as hypotheses, stated as such) are aligned.

**M2. Δ_dec is not a price.** Fixed. Δ_dec is now measured against the best *unbounded* decision map of the same
class (belief-measurable maps), so it is ≥ 0, nonincreasing and vanishes at full budget. The signed quantity is
renamed the *decision-stage correction* C_dec ∈ [−Δ_int, 0] and explicitly "not a price" (it is a belief error
repaired by the decision map; 218 of 6,000 cells negative, most negative = −Δ_int). Belief representation is part of
the computation model (ℬ_{T_i}); Thm 9.3(e) states that the Δ_int/Δ_dec split depends on it. The inversion example
(S6, Ex. `ex:invert`) now says: implicit beliefs ⇒ the price is at decision; explicit vectors/samplers ⇒ computing
the point mass *is* inversion and the price is at interpretation.

**M3. Thm 11.3(a) (was 12.3(a)) false for Z on fixed sets.** Fixed. (a) now states: E[Υ|θ] = 0 for closed agents;
hence Y − χΥ is unbiased conditionally on θ (fixed sets) and Z − χΥ only for prior draws, since
E[Z − χΥ | θ] = E[Z | θ]. New test `measurement.py::fixed_set_luck` (10 atypical boards × 10 plays, 400 sessions):
Y − χ̂Υ = 0.400 vs set success 0.402 (z = −0.7); Z and Z − χ̂Υ = 0.494 (z ≈ 110). The fixed-set paragraph says no
adjustment of Z removes its bias. (Luck martingale renamed Υ, coefficient χ, per NOTATION.)

## R1 — minors

1. Necessity examples: a > 0, a ≠ 1 and c > 0, c ≠ 1 (S1); Aczél–Daróczy 1975 cited with Aczél 1966 and Good.
2. Ties: Def. 2.3 adopts the randomized-tie convention (ignorant action = uniform mixture over π_∅-optimal
   actions), used for s_∅, a_q and s_q⁰. (a) innate example made tie-free: S = diag(0.9, 1, 0.8), uniform values
   0.3, 1/3, 0.267, unique ignorant action (`core_checks.py`). (b) Thm 11.1 values κ = 0.49, −0.74 now follow from
   the stated convention (s_∅ = 0.5); `measurement.py` comment corrected.
3. "κ ≤ R(P_Z) + κ_innate in expectation" reworded everywhere to κ̄ = log(E_μ s_ρ / E_μ s_∅) (log of a ratio of
   expectations); the marginal is written π_μ, never π_∅.
4. RB scores and contamination: Thm 11.2 requires closed agents; the text states that posterior scores hide
   contamination and certificates must use realized outcomes (Prop. 5.3 uses Y).
5. Birkhoff–Hopf: non-expansiveness of positive linear maps is now attributed as such; Thm 7.2(ii) adds the strict
   contraction d_S ≤ tanh(ln2·Δ(S)/4)·d_H (Birkhoff 1957; Bushell 1973), checked on 20,000 random kernels.
6. Atar–Zeitouni 1997 and Le Gland–Oudjane 2004 cited for Hilbert-metric propagation (Cor. 5.4, Thm 3.4(iii), §14).
   Bibliographic data verified on numdam / Project Euclid.
7. Novelty toned down: Thm 3.5(a) "log-ratio form of the standard hybrid argument"; TV bounds of Prop. 7.3
   "folklore"; private coins "elementary; stated for completeness" (ledger, §14).
8. Rational inattention: Sims 2003, Matějka–McKay 2015, Caplin–Dean 2015 cited in §14 with the contrast (Shannon
   cost vs bits of control / worst-case budget). Verified on aeaweb.org.
9. Stale cross-refs: the α-control proof is written out in S2 (below, R2-M1); S4 Prop. 6.3(a) now defines the
   channel P_c; S7 states (G1)–(G3) in Prop. `prop:grv`; S7 points to `V3/paper_T/NUMBERS.md`.
10. `\repohash` updated to the commit that contains all scripts named (5ff418b; scripts, Lean and outputs
    unchanged since); reused scripts are labelled "reused from earlier stages" via `\reused`.
11. Mini-Battleship: Table 2 reports ∞ for both trusting agents; caption explains the 1e−9 implementation values
    (15.2, 83.7 bits); §12 text aligned.
12. §10: "a wrong prior gives distortion above D*(k)", not another point on the curve.
13. 3×3 example: "3.82, a vacuous ceiling" (S3).
14. Needle: n_c ≥ s/s₀ − 1 in general, n_c ≥ sN_cell − 1 for the uniform bump prior (S6).
15. Abstract: "the value of a linear program, concave in the budget" (abstract now ≤ 200 words); κ′ in Thm 4.13
    replaced by c₁, c₂.
16. s_q⁰ uses the same tie convention as a_q (Def. 2.3); bounds hold for every argmax element, as stated.

## R2 (Lean + editor) — majors

**M1. Proof of the α-control bound (S2, Thm S2.3).** Written in full in the [0,1]-gain form: auxiliary
Z ~ Bern(S(θ,a)), data processing for D_α, the binary Rényi divergence kl_α defined, minimisation over q giving
Sibson's I_α, α = ∞ and s = 1 (α < 1) cases. Attribution: "known for events (Esposito et al. 2021, Cor. 1); the
auxiliary variable extends it to [0,1] gains". New numeric check: 20,000 instances including s = 1, α < 1.

**M2. Transcript measurability.** Def. 2.4 (*closed agent*: action depends on θ only through the transcript and
independent coins) is stated once and invoked wherever needed: κ ≤ κ*, L_conv ≥ 0 (Thm 3.2), L_int⁰ + L_dec⁰ ≥ 0
(Thm 3.4), s ≤ s*_τ, sequential decomposition, RB scores, luck adjustment, knowledge conversion (L_know ≥ 0). The
contamination case is treated separately: knowledge theorem (e) (data may depend on θ), certificate with realized
outcomes, and the example 0.299 > s₀ = 0.292 is presented as a *violation of closedness*, detected, not bounded.

**M3. Formal-verification prose (§15, S1).** Rewritten: three kinds of checked statements (substantive theorems;
identities whose content is in their hypotheses — five-term identity, zero-budget reduction, hybrid telescope, step
split, pipeline price, price split are log algebra; instances). `regret_bregman` is no longer vacuous: it encodes
the Bayes value G = sup′ (`bayesG`), the Bregman form, the subgradient inequality and nonnegativity. S1 lists
*all* deviations: weaker hypotheses, conventions, closed agents via typing, **fixed Battleship schedule**,
**deterministic experiments / binary calls** in simulator theorems, **deterministic agents and channels** for
`sav_consistent`/`det_channel_menu`, abstract telescoping forms, first inequality only for `goal_bound`. The
coverage table (now Table S1, covering all 59 numbered entries of paper and supplement) says the same per row.

**M4. "How well you turn what you KNOW" (new §5.2, Thm 5.2).** New result, *knowledge conversion*. On the
meta-world W(z,θ) = Σ_φ μ(φ)P_Z(z|φ)π_φ(θ): attainable knowledge s*_Z (best blind action given the training data),
s_{q,Z} (acting optimally on the agent's prior ρ_z), knowledge gain K*_Z = log(s*_Z/s₀(π_μ)), knowledge available
κ^av = κ*_μ + K*_Z, and the identity

  κ̄ = κ*_μ + K*_Z − L^Z_int − L^Z_dec = κ^av − L_know,

with 0 ≤ K*_Z ≤ R(P_Z), 0 ≤ L^Z_int ≤ log Σ_z w_z 2^{d_H(π_z,ρ_z)} ≤ max_z d_H(π_z,ρ_z), L^Z_dec ≥ −max_z d_H,
L_know ≥ 0 for closed agents; it reduces to κ = κ* − L_int⁰ − L_dec⁰ when the data are uninformative. Knowledge
available and knowledge used are separate. Lean: `Decomp.knowledge_conversion` (identity, signs, ceiling — derived,
not assumed), `knowledge_conversion_hilbert`, `meta_val`. Numerics: `knowledge_conversion.py` (8,000 random
meta-worlds + 2,000 reduction instances, errors < 1e−15; identification instance with K*_Z = R(P_Z) = 2 bits) and
the engineering example (four agents: Bayes uses all 0.082 bits available; an agent ignoring its data wastes
K*_Z = 0.033; a 20% wrong-design agent has L^Z_dec = 0.185, κ̄ = −0.103). Also κ_q (belief-based knowledge) is
reported so that κ = κ_q − L_dec⁰ separates knowing from acting (R2 B1.2).

**M5. Title / Shannon.** Title kept (author decision); new §13 as described. Summary: (1) unique quantity —
achieved for control (Γ unique, Thm 4.12, machine-checked), only operationally for information (R is selected by
exactness, Thm 4.13; Rényi axioms admit a continuum, S2; structural characterization open); (2) exact answers —
achieved for the one-shot and rate questions posed (attained ceilings, exact LP, Hilbert tightness, every-n
converse), no closed forms, computation-bounded values characterized only in instances; (3) surprise — partly
(no coding gain without an encoder at any block length, hard/expected dichotomy, adaptivity first-order, no
separation, 22.3 vs 0.29 bits, two-sided order-∞ interpretation), weaker than Shannon's and partly known;
(4) design principle — for evaluation yes, for building agents only partial; no constructive principle comparable
to coding. The last paragraph states what the title claims and what it does not.

**M6. Anonymity.** No repository paths in `main_anon.pdf` / `supplement_anon.pdf` (all through `\anonpath`,
`\thscript`, `\ptscript`, `\reused`, `\leandir`; P1/P4 working paths and `e*.log` names replaced); no hash, URL or
names; AI contribution stated neutrally; the contributor table only in the named build. Checked with pdftotext
grep (only the third-party Battleship dataset and JMLR URLs remain). `V3/paper_T/VENUE_NOTES.md` records that the
title equals the repository name.

**M7. Notation.** Conformed to NOTATION.md: κ′/κ_ex → c₁,c₂ / n_c^ex; kernel K → Ψ/ψ; β (luck) → χ; ρ_YM → r_{YΥ};
m (samples) → n_smp, m (ships) → \mship only; M (memory) → b_mem, M (luck) → Υ; δ → δ_c/δ_rel/δ_u; a = 1−1/α →
λ_α; N_𝓕 → Π_𝓕; L (Lipschitz) → c_Lip; σ (noise) → ς. NOTATION.md updated with all new symbols (knowledge
conversion block, C_dec, classes 𝒮/ℬ/𝒟, Υ, χ, closed agent, κ_q).

**M8. Structure and length.** Abstract 200 words. Definition, the seven successes, the profile and the five-term
decomposition are in §§2–3 (pp. 3–7; the decomposition is also stated in the introduction, p. 2). Order: system →
decomposition → control → knowledge → acquisition → interpretation → decision → computation → rates → measurement →
examples → Shannon → prior work → Lean → discussion. Moved to the supplement with summaries in the main text: the
Rényi family (non-uniqueness, sharp threshold, α-control, two levels, α-interpretation → S2, S5), exchange rates,
memory and cryptographic instances (→ S6), cooperative bound, anatomy, strict gap, erasures, noisy probes, locality,
adaptivity, one-shot vs rates (→ S7).

## R2 — minors

* Innate tie-break and (A2)/(A4) wording: as R1 minors 1–2.
* Table S1: `revelation_le_card_worlds` added; "first inequality" for `goal_bound`; "deterministic experiments"
  for the simulator theorems; "deterministic" for `sav_consistent`, `det_channel_menu`; `blindValue_le_bayesValue`
  listed for Thm 3.2; `lean_coverage.py` also checks labels in the supplement.
* `lean/MTI/README.md`, `lean/REPORT.md`: 180 audited theorems (172 papers + 8 circuit), Decomp described.
* Zarrabian & Sadeghi → IEEE CSF 2025 (pp. 585–600; dblp conf/csfw/ZarrabianS25).
* tab_coverage caption quote fixed (``the shot hits'').
* Figure 1: checked; labels do not overlap; dotted contamination arrow (world → past data) present.
* Lean linter warnings fixed (the build is warning-free for MTI files).
* Revision-history wording: "the proof in the main text is complete except…" removed; no review/round wording.

## Not changed / remaining

* R is still not axiomatically unique; this is stated as an open problem (S2) and in §13.
* Closed forms for the fixed-goal value and D*(k) remain open (§13, §16).
* The knowledge-conversion terms s*_Z, K*_Z, κ^av need a model of training (stated in §11 and §16).
