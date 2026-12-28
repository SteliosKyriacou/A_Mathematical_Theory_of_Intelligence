# Round-4 (final) report on P2: statistics, Action Editor and cross-paper consistency

**Paper:** *Hidden-World Engineering Design Tasks: Measuring How AI Agents Turn Experiments into Working Designs* (`papers/p2_engineering/`)
**Role:** TMLR referee (statistics and experimental validity) and Action Editor.
**Materials:**
- P2: `main_submission.pdf` (37 pp) and `main.pdf` (49 pp), sources, `NUMBERS.md`, `exp/eng/`;
- round-3 reports and `RESPONSE.md`;
- P1: `papers/p1_theory`, current HEAD, including §Predictions Tested, `sec_computation.tex`, `exp/eng/predictions/`;
- P3: `main.tex` title.

**What I ran.**
- **Rebuild.** I rebuilt both P2 PDFs from the sources in a scratch copy with the repository's `tectonic`. There were no undefined references, citations or overfull boxes. The rebuilt `main_submission.pdf` has the same 37 pages, and its `pdftotext` output is identical to the committed PDF's.
- **Read-through.** I read the full text of the submission build.
- **Recomputation.** I recomputed the headline statistics and the cost and decomposition arithmetic.
- **Lean cross-check.** I cross-checked every Lean name and line number in Table 7 against `lean/MTI/MTI/*.lean` and `lean/axioms_output.txt`.
- **P1 cross-check.** I read P1's new sections against P2's statements and re-read P1's prediction outputs (`exp/eng/predictions/out/{logic,airfoil}.json`).

I wrote nothing to disk except this report, and I made no requests to referee ports.

## 1. Changes since round 3

The P2 diff since `ea9d9bd` is small:
- affiliation, in the full build only (`main.tex`, `app_details.tex` CRediT row);
- the P3 title in both companion bib files, with notes neutralized to "Companion manuscript";
- one sentence in `sec_intro.tex` describing P3 ("humans and language-model agents in Battleship, a game with an exactly computable posterior").

The P3 description is accurate: P3's title and intro say the same, and P3 now compares several models, which "language-model agents" covers. The P1 citation still uses the title "A Mathematical Theory of Intelligence", which is correct.

## 2. Round-3 must-fix items: status (all verified in the current text and code)

| Round-3 item | Status | Evidence |
|---|---|---|
| R1-MF1 airfoil feedback | Resolved | App. K: 3 of 4 players (w1; w3, w4); per-player halves 2→3, 4→1, 4→3, 4→2 match `out/airfoil_feedback.json` (`success_in_order`); Limitations bullet aligned. |
| R1-MF2 per-minute claim | Resolved | §6.2: A ahead per minute in logic, control and airfoil; B ahead in hydraulics (0.40 vs 0.36). I recomputed all eight Γ/min and Γ/$ values from Tables 3–4. |
| R1-MF3 core-hour bound | Resolved | 16 × session wall time = 5263 core-min ≈ 88 core-h. |
| R1-MF4 posterior-success pairs | Resolved | "four logic and hydraulics pairs and one of the two airfoil pairs; control has no posterior". |
| R1-MF5 hydraulics reference | Resolved | Table 3 note (fn02 two-world posterior, 19/20, 19.5 expected; the 20/20 is a re-run); Table 5 caption sensitivity: 0.77 bits (= log₂(1/0.586)). |
| R1-MF6 tiers | Resolved, but see M2 | Noisy tier served (`MTI_LOGIC_NOISE` in `logic/referee.py`, `test_noisy_logic.py` present). Airfoil K = 1 is now the exact-Γ\* tier. 0.025 bits. Optimality claimed only at K ≥ 3. **The airfoil K = 2 "bracket" is now superseded by P1's exact computation (M2).** |
| R1-MF7 Γ\*₄ an estimate | Resolved | 0.02197 ± 0.00020, Γ_G = 3.975 ± 0.013, 1.8 SE; the K = 2 overshoot is reported (`logic/out/gamma_star_se.json`). |
| R1-MF8 e2 near-ties | Resolved | §6.3 and App. B (four ties, within 0.004). |
| R1-MF9 captions and small numbers | Resolved | `control/out/s0.json` note fixed; Table 6 exact-fraction caption; "(screened) blind value"; compile and `nproc` list; Γ per experiment dropped. |
| R2-M1 TMLR anonymized build | Resolved for the main PDF; see M4 | Official `tmlr.sty` in anonymous mode, "Anonymous authors / Paper under double-blind review". **Text and metadata checked by decompressing every stream:** no Stylianos, Kyriacou, Saisho, stylianoskyriacou, github (except the SWE-bench title "GitHub issues"), `/home` or Author/Title metadata. The Info dictionary contains only Creator (tectonic), Producer (xdvipdfmx) and CreationDate, with no XMP. |
| R2-M2 review-history wording | Resolved | Grep for round-/revision/reviewer/in response/Holm finds only "ground-rule". |
| R2-M3, M4 cost and ceiling claims | Resolved | As R1-MF2, MF6 and MF7. |
| R2-M5 noisy tier servable | Resolved | Code present; §7 and §8 describe it accurately. |
| R2-M6 per-set analysis | Resolved | `setsel.py`; §8 "Analysis per task set". |
| R2-M7 stale text | Resolved | App. D values (0.59/0.44, 11/20); "58/60, the last with the approximate design routine". |
| R2-M8 licence | **Still open (author decision)** | No LICENSE file. `reviews/AUTHOR_DECISIONS.md` now exists but records no licence. The text says "licence to be fixed at publication". This is acceptable for submission but must be closed before camera-ready. |
| R2-M9 length | Resolved | Main body pp. 1–19 of 37. |

## 3. Statistics re-check (current text)

All of the following are correct:
- **Sign tests.** 2⁻⁷ = 0.0078 and 2⁻⁵ = 0.031.
- **Pair differences.** (73−40)/80 = 0.41; (60−30)/60 = 0.50.
- **McNemar.** Discordant 7/0, 7/0, 16/0, 4/1 give 0.016, 0.016, 3×10⁻⁵ and 0.375.
- **Table 5.** Every log-ratio recomputes from its p̄ columns. Logic A 0.51. Hydraulics A 0.73 / 0.42 / 1.16 / 1.13. Airfoil A 0.17 / 0.44 / 0.61 / −0.12 and B 0.35 / 0.14 / 0.49 / −0.39.
- **Cost-normalized values.** Γ/$: 208/54, 43/22, 24/1.3, 21/26. Γ/min: 12.5/2.1, 4.7/2.35, 0.36/0.40, 6.4/4.6. USD per hydraulics task: 0.90 / 0.14. The abstract's "lower token cost in three of four families" matches Table 4.
- **Logic and noisy tier.** Γ\*₄ interval ≈ [3.95, 4]. Noisy R_max: 16 log₂1.9 = 14.8 and 16 log₂1.8 = 13.6.
- **Airfoil exact values.** s\*₁ = 0.668 gives 2.87 bits; 0.794 gives 3.12 bits.

The inferential framing is appropriate and unchanged since round 3: instance-level co-primary tests at their floor, intervals for size, McNemar descriptive, Newcombe CIs with an explicit non-equivalence statement, and post-hoc status disclosed.

## 4. MUST-FIX (new; all text-level, no new runs)

### M1. §3.4 misstates the companion paper's open problem, and the sentence is now false under P1's definition
- **Location:** `sec_framework.tex` l.77: "The companion paper formulates the missing part as an open problem, the price of computation ΔT = Γ∗ − Γ∗T for policies restricted to circuits of size T. Known-physics design is the case Γ∗ = 0, where ΔT is the entire problem."
- **What P1 now says.** P1 (`sec_computation.tex` l.7–12) calls Δ_T "the price of *using the observation*", and states explicitly: "Δ_T measures only the cost of using the observation, not the cost of optimizing under the prior: in a fully specified problem (R = 0) Δ_T = 0, however hard the problem is". That second cost needs uniform agents.
- **Why P2's sentence is false.** With Γ\* = 0 and a hard-wired blind action, 0 ≤ Γ\*_T ≤ Γ\* = 0, so Δ_T = 0. Δ_T is therefore *none* of the known-physics problem, not "the entire problem".
- **Fix.** For example: "…formulates as an open problem the resource-bounded attainable control Γ\*_T, whose loss Δ_T = Γ\* − Γ\*_T prices the use of the observation, and a separate price of optimizing under the prior (for uniform agents). Known-physics design (Γ\* = 0) has Δ_T = 0; its whole difficulty is the second price."
- **Also check consistency.** P1's l.42 ("consistent with a large Δ_{T,K}, or a large price of optimizing under the prior") should match P2's §5 and §9 premise, which it does.

### M2. Airfoil s\*₂ is no longer "bracketed": the companion paper computes it exactly, on P2's own tasks
- **What P1 computed.** P1 §Predictions and `exp/eng/predictions/out/airfoil.json` (`exact_opt2`, exhaustive over all 3920 first and second experiments on the 20 official specifications) give:
  - uniform prior: s\*₂ = 0.7938 = full information on **every** task;
  - feasibility-conditioned prior: s\*₂ = 1.000.
  - P1's text says "where the exact optimum is computable … airfoil K = 1 exactly and K = 2 up to 0.005", and its RESULTS.md says "Exact s\*_1 = 0.668, s\*_2 = 0.794".
- **What P2 still says:**
  - §7: "s\*_K is exact except at K = 2 … three suffice for the full-information value"; "the decision-greedy reference is … at the lower end of the bracket at K = 2";
  - Table 6: K = 2 row "0.780–0.794, 3.09–3.12", and its caption;
  - Fig. 3 legend: "exact/bracket";
  - Limitations: "Γ\*_K is exact only in airfoil (K ≠ 2, where it is bracketed)";
  - conditioned tier: "s\*₂ ∈ [0.991, 1]".
- **Why it matters.** A reader with both papers finds P2 calling unknown a number that P1 reports for the same tasks.
- **Fix:**
  - set s\*₂ = 0.794 (Γ\*₂ = 3.12) and say two experiments suffice;
  - the decision-greedy reference (top-48 candidate pool) is 0.014 below s\*₂;
  - conditioned s\*₂ = 1;
  - Γ\*_K is exact in airfoil at every K;
  - point `NUMBERS.md` to `exp/eng/predictions/run_airfoil.py` / `out/airfoil.json`.
  - Optionally note that P2's decision-greedy restricts candidates to the 48 highest-entropy experiments, which is why it is 0.010 below s\*₁ at K = 1, where a full one-step lookahead is optimal by definition.

### M3. Logic "information-greedy" reference: the tie-breaking rule decides the headline Γ\*₄ claim, and P1 reports a different number for "the same" agent
- **P2's numbers.** P2's greedy breaks ties among max-entropy rows **uniformly at random** (`logic/agents.py`, `ladder.py`): 0.02197 at K = 4 (Γ_G = 3.975), and 0.0411 at K = 5.
- **P1's numbers.** P1's info-max (`predictions/run_logic.py`) breaks ties to the **lowest row** and is evaluated exactly over the tabulated prior: 0.0190 at K = 4 (≈0.24 bits below V(16) = ceiling) and 0.0353 at K = 5.
- **The conflict.** P1's RESULTS.md describes it as "the P2 'greedy' reference". P1's text says info-max is below the V-guided agent "at every budget K = 3,…,16, by 0.017 to 0.47 bits". P2 says the information-greedy reference is within 0.025 bits of the ceiling at K = 4. The 0.003 gap is about 15 Monte Carlo SE, so it is not noise. It is the tie rule.
- **Fix (P2):**
  - state the tie rule in §4.5 and the Table 6 caption ("ties among maximal-entropy rows broken uniformly at random");
  - add one clause that deterministic tie-breaking loses about 0.24 bits at K = 4 (P1), so Γ_G is a property of this randomized reference, not of "information-greedy" as such.
- **Fix (P1, for consistency):** drop or qualify the identity claim in RESULTS.md, and say in §Predictions that info-max uses lowest-row tie-breaking.
- **Recommended in the same edit.** P1's exact computation also tightens P2's logic statements:
  - the exact optimum is 2^K s₀ for K ≤ 3;
  - a V-guided agent attains V(16) = 0.02236 at K = 4 exactly, i.e. Γ\*₄ = 3.998 bits under the tabulated prior;
  - V(2^K) is a tighter upper bound than min(K, log₂(1/s₀)) for K ≥ 5. At K = 9, V = 0.347, against the ceiling 0.716, so P2's reference (0.317) is within 0.13 bits of Γ\*₉, not merely "1.2 bits below the ceiling".
  - Citing this would replace "estimated … within Monte Carlo error" with exact values. It would also correct the impression, in §3.2 and §7, that the reference is far from optimal at logic K = 7 and 9: there the ceiling, not the reference, is loose.

### M4. Anonymization residue and the supplementary material
- **(a) Datasheet.** `app_datasheet.tex` reads "Creators: the human author with Claude agents under **his** direction" and "Maintained by **the author**". In the anonymized build these reveal a single, male author. Use "the author(s) … under their direction", as everywhere else in the submission build.
- **(b) P1 anonymized PDF.** `papers/p1_theory/main_anon.pdf`, the anonymized P1 that P2 says is "supplied as supplementary material", is **stale**. It was built at 13:52, before the 14:07 `refs.bib` update, and still cites P3 as "Bits of control: Humans and a language-model agent on identical **Wordle** and Battleship instances". That contradicts P3's current title and the author decision "No Wordle anywhere". Rebuild `main_anon` and `supplement_anon` before upload.
- **(c) Code archive (carried over, author).** The anonymized code and data archive does not exist yet. 20 tracked files under `exp/` (transcripts, `audit.json`) contain `/home/stelios`. Scrub these before upload.
- **(d) Sources.** Upload only the PDF: `main.tex` contains the names in its `\else` branch.

## 5. SHOULD-FIX (minor; not blocking)
1. **Fig. 4** (`control/analyze.py` legend): "(Thm 3.1-3.2)" is stale numbering; P2's theorems are 3 and 4.
2. **"The 20 tasks are typical of the prior"** (App. B). P1 corrects for these tasks being *easier than average*: reference posterior 0.965 on them vs 0.937 over the prior at K = 16. P2's own p̄_ref is 0.961 vs 948/1000. Say "slightly easier than average for the reference (0.96 vs 0.95)".
3. **§6.3 Airfoil:** "Both conditions lose more by conversion than the other families". For A, 0.44 vs hydraulics 0.42 is no difference. Restrict the claim to B, or say "as much as or more".
4. **P1 side (FYI).** P1 `sec_discussion.tex` l.20 says P3 compares "humans and **a** language-model agent". P3 is now multi-model. P1's s₀ for logic (0.001399, the unpooled table maximum) differs from P2's pooled 0.001397. This is harmless at the two significant figures P1 prints, but a footnote in P1 would help.

## 6. Cross-paper consistency checked and found correct
- **Lean names.** Every Lean name and file:line in P2 Table 7 matches current HEAD: T:69/121/108/100; E:47/152/184/265/284/61/73/84/95/361; D:89/124/148/159; C:199/222/239/182. All depend only on {propext, Classical.choice, Quot.sound} in `lean/axioms_output.txt`. `Circuit.lean` has 248 lines, as stated.
- **Theorems P2 attributes to P1.** P1 still has:
  - the experience theorem (Alvim Thm 5.1);
  - the "Variable-length adaptive chain rule";
  - the certificate lemma;
  - the attainable-control theorem;
  - the resource-bounded open problem, apart from the naming in M1.
- **P1 §Predictions vs P2 (all consistent):**
  - logic: s₀ ≈ 0.0014, 1.72 M functions, K ≤ 16;
  - airfoil: 225 worlds, 62 outcomes, K ≤ 6, s\*₁ = 0.668, full information 0.794;
  - hydraulics: 163,800 worlds, 16 bins, K ≤ 8; the info-greedy ladder 0.10…1.00 equals P2 Table 6 (2, 4, 8, 11, 12, 18, 20 of 20);
  - control: 2988 outcomes, the particle agent 4, 10, 20, 22, 24 of 30 equals P2 Table 6;
  - the AI conditions (A 13/20, B 20/20; airfoil 10 and 13) match P2;
  - the 939 = 80 + 840 + 19 checks add up.
- **P1 §Computation l.42.** It describes P2's finding with the same "computation not controlled" hedge as P2.
- **P1's new α-family and rates sections** do not change any definition P2 restates (R, Γ, s₀, Λ, s\*_K).

## 7. TMLR format
- Official `tmlr.sty` (commit 7bf90ef) in anonymous mode, with the `tmlr.bst` bibliography style.
- Ethics, AI Contribution and Reproducibility statements are present. The AI statement cites TMLR's LLM policy.
- The main body is 19 pages. That is long but allowed; TMLR gives longer submissions more review time.

## Recommendation

**Accept with minor revisions (text only, no new runs).** The science, statistics and release are sound, and every round-3 must-fix item is resolved apart from the licence, which is pending the author. The remaining items come from P1's recent changes (M1–M3) and from anonymization housekeeping (M4). Each is a few sentences or a rebuild.

**Must-fix, one line each**
1. §3.4: replace "price of computation ΔT … known-physics design is the case Γ\* = 0, where ΔT is the entire problem" with P1's current framing: Δ_T prices using the observation and is 0 when Γ\* = 0; known-physics difficulty is the price of optimizing under the prior.
2. Airfoil: s\*₂ is exact (0.794 uniform, 1 conditioned; P1/`predictions/out/airfoil.json`). Update §7, Table 6 and caption, Fig. 3 legend, Limitations and the conditioned tier; "two suffice"; decision-greedy is 0.014 below s\*₂.
3. Logic: state the random tie-breaking of the information-greedy reference, note that lowest-row tie-breaking (P1's info-max) gives 0.019 at K = 4, and reconcile P1's "P2 greedy" label. Preferably cite P1's exact values (Γ\*₄ = 3.998; V bound for K ≥ 5).
4. Anonymization: datasheet "his direction" / "the author" → "their" / "author(s)"; rebuild P1 `main_anon` / `supplement_anon` (stale P3 title with Wordle) before supplying them; scrub `/home/stelios` from the code archive; upload the PDF only.
5. Before camera-ready (author decision carried over): choose and add the code and data licence and the DOI snapshot.
