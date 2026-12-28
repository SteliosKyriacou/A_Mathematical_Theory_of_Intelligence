# JMLR — Round 2 Report on P1 (Action Editor: novelty, framing, related work, citations, policy)

**Manuscript:** P1, *A Mathematical Theory of Intelligence* (S. Kyriacou). This is the theory paper split from the combined round-1 manuscript.
**Files read:** `papers/p1_theory/*.tex`, `refs.bib`, `main.pdf` and `main_submission.pdf` (both 34 pp; main body pp. 1–20), `SPLIT_NOTES.md`, `NUMBERS.md`. Also all of `reviews/round1/` (R1, R4, RESPONSE, handoff_theory) and, for cross-checks, `papers/p2_engineering/{main.tex,refs.bib}`.
**Verification (27 Dec 2026):**
- Primary PDFs downloaded and searched: Alvim et al. 2012 (CSF), Chen–Guntuboyina–Zhang 2016 (JMLR), Köpf–Basin 2007 (CCS).
- Policy pages read: JMLR author information, TMLR editorial policies, arXiv moderation, COPE.
- Bibliographic records checked on dblp, IEEE, publisher pages and arXiv.
- Every `\lean{...}` theorem name in App. B and §6 was grepped against `lean/MTI/MTI/*.lean`: all 70+ declarations exist. `axioms_output.txt` has 67 "depends on axioms" lines, as the paper says.

---

## 1. Summary

P1 asks a single question: by how much can an agent's experience of an unknown world raise its probability of achieving a goal? It answers with the known QIF bound $\Gamma=\log(s/s_0)\le R(P)=\log\sum_o\max_\theta P(o\mid\theta)$. In QIF this is the miracle theorem / maximal leakage; in universal coding $R$ is the log-Shtarkov sum. Around the bound the paper offers:
- **Extensions:** a variable-length adaptive chain rule, private coins, an open-loop sequential form, general world spaces, and a joint input–output limit.
- **Agent measures:** "attainable control" $\Gamma^*$, agent efficiency $\varepsilon=\Gamma/\Gamma^*$ and channel relevance $\kappa=\Gamma^*/R$.
- **Certificates:** a certificate-of-outside-information lemma with a Fano-type Shannon counterpart.
- **Formalization:** Lean 4 proofs of the finite-set statements.
- **Wordle:** an exact computation (the guess-2 ceiling is $150/2315$).
- **Open problem:** a reformulated, goal-relative problem on pricing computation, bracketed by two cryptographic examples.

All empirical work has moved to two companion papers (P2: engineering benchmark; P3: humans vs. AI agents in Wordle and Battleship).

The split and the round-1 revision fixed most of what was wrong with the combined manuscript:
- The open problem is now well posed.
- $\eta$ is demoted.
- The Shannon analogy is bounded explicitly.
- VoI, maximal-leakage, Shtarkov and contamination work is cited.
- The machine-checked list is exact.
- Length is within JMLR's 35-page threshold.

The mathematics is correct; I re-derived every main-text proof and the two cryptographic examples.

Two problems remain, and both are about novelty and significance rather than correctness.
- **Attribution.** The most prominent "new" quantity, attainable control $\Gamma^*$, is exactly Alvim et al.'s multiplicative $g$-leakage, and Theorem 8 is their Definition 3.3 plus Theorem 5.1. The "Fano-type" proposition is Chen–Guntuboyina–Zhang's generalized Fano inequality. The paper says neither.
- **Standing alone.** Once the empirics are removed, what is left is a careful, honest and formally verified synthesis of known one-line bounds, plus a few small extensions, one exact Wordle number and an open problem. I am not convinced this is a JMLR research article without at least one substantive new result or one ML-native demonstration of the evaluation methodology the paper says it enables.

## 2. Recommendation: **Major revision**

**Justification.**
- **Correctness and honesty are high.** Proofs are correct, Lean names match, the scope paragraph is good, and the "What is and is not new" paragraph is better than most papers manage.
- **The novelty ledger is still wrong in two places** (M1, M2). The central selling points of the abstract, "goal-relative attainable control … that separates agent efficiency from channel relevance" and "a certificate … with a Fano-type Shannon counterpart", rest on quantities and inequalities that already exist under other names. With those corrected, the genuinely new mathematics is:
  - the path-maximum refinement of the adaptive chain rule;
  - the open-loop sequential form and the general-$\Theta$ form (both immediate);
  - a two-line input–output corollary;
  - the certificate lemma (a one-line corollary of T1 and T3);
  - the exact guess-2 Wordle value.
- **The split removed the part that round 1 judged to be the real contribution** (R4 §2: "the empirical work is the real contribution"). P1 must now justify itself as theory (M3).
- **Title.** The author's decision to keep it is respected. I judge the in-text scope statements adequate for a careful reader but not for the title as a bibliographic object, and I ask for a minimal, compatible fix (M4).
- **Policy and companion handling** need tightening before submission (M5–M7).

**Conditions for the next round.** If the next version (i) corrects the attribution and (ii) either adds one substantive new theorem or an ML-native worked evaluation, I expect to recommend minor revision. If neither (i) nor (ii) is addressed, my recommendation would move to reject, with advice to target a venue for expository or formalization work (e.g. TMLR, or ITP/CPP for the Lean component).

---

## 3. MAJOR issues

**M1. "Attainable control" $\Gamma^*$ is multiplicative $g$-leakage, and Theorem 8 is known. The paper presents both as new.**
- *Location:* abstract (`main.tex:84`, "goal-relative attainable control $\Gamma^*$ that separates agent efficiency from channel relevance"); `sec_intro.tex:24–25` (Contributions 1–2: "New results around the known bound … attainable control (Theorem~\ref{thm:attainable})"); `sec_model.tex:56–64` (Def. 3); `sec_theorems.tex:114–116` (Thm 8).
- *Problem:* Alvim et al. (2012) define the posterior $g$-vulnerability $V_g(\pi,C)=\sum_y\max_w\sum_x C[x,y]\pi[x]g(w,x)$ (their Def. 3.3) and the prior vulnerability $V_g(\pi)=\max_w\sum_x\pi[x]g(w,x)$. These are exactly $s^*(S,P)$ and $s_0$. Their $g$-leakage $\mathcal L_g(\pi,C)=\log V_g(\pi,C)/V_g(\pi)$ is therefore exactly $\Gamma^*$.
  - Their Theorem 5.1 ("Miracle", so named in the 2012 paper itself; verified in the PDF) proves $\mathcal{ML}_g(C)\le\mathcal{ML}(C)$ by bounding $V_g(\pi,C)$. That is the inequality $s^*\le\Lambda s_0$.
  - Their §IV shows $\mathcal L_g\ge0$, which is $s_0\le s^*$.
  - The Bayes policy attaining $s^*$ is the definition of posterior vulnerability.
  - So Thm 8 is entirely known, and $\kappa=\Gamma^*/R$ is the ratio of $g$-leakage to min-capacity. Alvim et al. 2012 §V and the 2020 book compare exactly these.
  - The only genuinely new object is $\varepsilon=\Gamma/\Gamma^*$ for a *sub-optimal* policy: the realized gain-leakage of a given policy divided by the Bayes $g$-leakage. That is useful notation, not a result.
- *Fix:*
  - In Def. 3 say: "$\Gamma^*(S,P)$ is the multiplicative $g$-leakage $\mathcal L_g^\times(\pi,P)$ of Alvim et al. (2012) with $g=S$".
  - Mark Thm 8 "known (Alvim et al., 2012, Def. 3.3, §IV and Thm 5.1)".
  - Remove attainable control from "New results" in Contribution 2, and from the "extend" list in the abstract. Keep $\varepsilon$, $\kappa$ and the acquisition–conversion decomposition as the paper's vocabulary.
  - Add the $g$-leakage name to the name map in `sec_related.tex:3` and in `sec_intro.tex:20` ("Terminology").

**M2. Three further results need attribution or recalibration. After correction the "extend" claim must be scaled down.**
- *(a) Prop. 5 (Fano-type), `sec_model.tex:83–85`.* Chen, Guntuboyina and Zhang (JMLR 2016, Thm 2 with $f=\mathrm{KL}$; their "generalized Fano inequality", eq. (5)) prove $I(w,P)\ge\phi_{\mathrm{KL}}(R_{\rm Bayes},R_0)$ for every zero-one loss and any $\Theta,A,w$, with $R_0$ the blind Bayes risk. In success terms this is $I\ge d(s\|s_0)$. The paper's proof is the same data-processing argument, extended to $[0,1]$-valued gains by Bernoulli randomization, which is a standard step. The current wording, "of the Fano type (Chen et al.)", and listing the result in Contribution 2 and the abstract, understate the overlap. *Fix:* header "Proposition 5 (known; Chen et al. 2016, Thm 2 with KL; extended to $[0,1]$ gains)". Cite Gushchin (2003) and Duchi–Wainwright / Xu–Raginsky as CGZ do, or at least CGZ's pin-cite.
- *(b) Thm 12 (variable-length chain rule), `sec_theorems.tex:146–152`.*
  - The deterministic case, leakage of an adaptive attack $\le\log(\#\text{leaves})$, is QIF folklore. Adaptive attack strategies as decision trees are the model of Köpf & Basin (CCS 2007). That entry is **already in `refs.bib` (`kopf2007adaptive`) but is no longer cited anywhere in P1.**
  - For fixed depth, the stochastic case follows from Issa et al.'s adaptive composition after padding with trivial channels ($\Lambda=1$).
  - What is new is only the refinement from $\prod_t\max_h B_t$ to $\max_{\text{paths}}\prod_v c_v$ when alphabets vary by branch.
  - *Fix:* cite Köpf–Basin 2007 (and Köpf & Smith, CSF 2010, for $n\log r$-type bounds on adaptive timing leakage). State precisely what Thm 12 adds over padded adaptive composition.
- *(c) Thm 22 (Shtarkov identity) as a "link between the value of information and the regret of learning".* The identity is correctly marked known. But the observation that maximal leakage and the Shtarkov/NML complexity coincide, and its use to connect NML learning with maximal leakage, was made by Rosas, Mediano & Gastpar, "Learning, compression, and leakage: Minimising classification error via meta-universal compression principles", IEEE ITW 2020 (arXiv:2010.07382). Their introduction: "Stochastic complexity has a remarkable similarity to maximal leakage". The abstract foregrounds this link, so the prior work must be cited.
- *(d) Calibrate the claims.*
  - Lemma 13 (coins) is T3 with a first stage that has $\Lambda=1$.
  - Thm 15 (sequential) is T1 with action set $A^n$ (the proof says so).
  - Prop. 26 (general $\Theta$) is T1's proof with Tonelli.
  - Thm 19 (input–output) is T1 applied to each goal $g$ (gain $W_\theta(g\mid a)$, blind value $\max_a\bar W_\pi(g\mid a)$), followed by T4's summation.

  These are fine to include, but Contribution 2 ("New results") and the abstract's "We collect, extend and formally verify … the results needed" should call them *forms* or *corollaries*. Thm 19 should be labelled a corollary.

**M3. Does P1 stand alone as a JMLR paper after the split? Not yet.**
- *Location:* whole paper; `sec_intro.tex:22–30`; `sec_discussion.tex:69` ("Implications for evaluating AI agents").
- *Problem:* The stated aim is "to make [the bound] a tool for evaluating agents" (`sec_intro.tex:13`). Within P1, however, the only evaluated agents are three scripted Wordle solvers, and every ML use is deferred to P2/P3. The theorems are one- to five-line inequalities, mostly known (M1, M2). The Lean formalization is careful, but its object is elementary. The open problem is well posed but unsolved; its two examples are standard consequences of Goldreich–Levin and one-wayness. JMLR's scope asks for new principled theory or algorithms, or substantial empirical work. P1 as it stands is an expository and methodological synthesis with a formalization appendix.
- *Fix:* do **one** of the following, ideally both.
  1. **A substantive new result.** Candidates the paper itself points to:
     - a fixed-goal achievability characterization, the "value of $r$ worst-case bits" $V_S(r)=\sup\{s^*(S,P):R(P)\le r\}$, with its structure (concavity in $2^r$? attained by deterministic channels? closed form for identification and threshold goals);
     - computability or approximability of the budget-$K$ attainable control $\Gamma^*_K$ for adaptive strategies (NP-hardness via Wordle results, approximation via adaptive submodularity à la Golovin–Krause);
     - optimality of the bits-valued certificate, e.g. that $\log(p_{lo}/s_0)-R$ is the uniformly most accurate lower confidence bound for $R(P')$ under the model;
     - a nontrivial bound on $\Delta_T$ for a natural restricted goal class (Open Problem 1(ii)).
  2. **An ML-native worked case inside P1.** For example: Bayesian active learning or a finite bandit with a published prior, or adaptive data analysis with a holdout. Compute $\Gamma$, $\Gamma^*_K$, $\varepsilon$, the acquisition–conversion split and a certificate for standard algorithms (Thompson sampling, information-directed sampling, greedy information gain). This would show that the "measurement vocabulary" (Contribution 1) yields conclusions that existing tools (information ratio, Bayes-risk lower bounds) do not.

**M4. Title and Shannon framing: the scope statements are adequate in the text but not on the title page.**
- *Location:* title; epigraph and `sec_intro.tex:8` ("This paper makes the analogous move for one part of intelligence"); `sec_contrib.tex:23` (CRediT row: "a Shannon-style mathematical theory of intelligence"); keywords (`main.tex:88`, which pointedly omit "intelligence").
- *Assessment:*
  - The Scope paragraph (`sec_intro.tex:15`), "How far the Shannon analogy goes" (`:17`, citing *The Bandwagon*), the Measures-of-intelligence disclaimer (`sec_related.tex:13`) and the Conclusion together prevent overclaiming *for a reader of the paper*. This is a real improvement over round 1.
  - But the content is a theory of the worst-case multiplicative value of information in a single decision problem. Even the keywords avoid "intelligence". The title will be cited without the scope paragraph, and the epigraph and Figure 1 still invite a reading as Shannon's counterpart. The paper itself says this reading is not earned: no coding theorem, no rates, no separation, tightness only for the adversarial goal.
- *Fix (compatible with the author's choice):*
  - Add a descriptive subtitle, e.g. "A Mathematical Theory of Intelligence: Information Ceilings on Control in Single Decision Problems". Alternatively, make the abstract's first sentence carry the scope ("We study one question … in a single decision problem").
  - Replace "makes the analogous move for one part of intelligence" with "borrows Shannon's move of setting meaning aside".
  - In the CRediT row, describe the framing neutrally.

  I would not block publication on the title alone, but the subtitle is the minimal condition I will ask for.

**M5. The abstract regresses on what is machine-checked (R1 M6).**
- *Location:* `main.tex:84`, "We collect, extend and formally verify (in Lean 4) the results needed …: … general world spaces, …, and a certificate of outside information with a Fano-type Shannon counterpart."
- *Problem:* Grammatically this says all listed items are formally verified. Per `sec_formal.tex:29`, general world spaces (Prop. 26), the Fano-type bound (Prop. 5), the statistical certificate and the randomized Wordle extension are **not** machine-checked. The next sentence ("We state exactly which results are machine-checked") does not cancel the claim.
- *Fix:* "We collect and extend the results …; the finite-set statements are machine-checked in Lean 4 (general world spaces, the Fano-type bound and the statistical certificate have paper proofs)."

**M6. Handling of the companion papers: unpublished, partly non-existent, yet quoted as evidence.**
- *Location:* `sec_computation.tex:30`; `sec_discussion.tex:83` (§8.2); `sec_intro.tex:30`; `refs.bib` `companionP2`, `companionP3` ("forthcoming (working title)").
- *Problem:*
  - **P3 does not exist** in the repository: there is no `papers/p3_*`, and the last commit message says "ignore WIP exp/p3". P2 exists as a draft.
  - P1 nonetheless quotes numbers from both: "40 to 73 of 80"; "about 3 worst-case bits"; "about 0.3% of plays".
  - P1 uses the P2 result argumentatively: "this is evidence that $\Delta$ is large for that agent" (`sec_computation.tex:30`).
  - §8.2 inherits the WordleBot certificate, which was computed from NYT data whose acquisition was the subject of R4 M8 (permission not obtained). P1's ethics statement says P1 "uses no … third-party behavioural data" but still reports a result derived from them.
  - Cross-paper inconsistency: **P2's `refs.bib` cites P1 as "Kyriacou, Stylianos and others"** (`papers/p2_engineering/refs.bib:1110–1114`). That contradicts the sole-author submission build and perpetuates the dual author record (see M7).
- *Fix:*
  1. Submit P2 (and P3 when it exists) to the editor as confidential supplementary material, or post preprints and cite their arXiv IDs. Disclose the three-way split in the cover letter (JMLR's dual-submission rules).
  2. Until P3 exists, remove its numbers from §8.2, or state them as "preliminary, in preparation".
  3. In §7, weaken "evidence that $\Delta$ is large" to "consistent with". Note that Def. 24 defines $\Delta_T$ for a *fixed* channel $P$, whereas the scratchpad changes the agent's experiment strategy $P_\tau$. The P2 observation therefore concerns a budget-$K$ analogue $\Delta_{T,K}=\Gamma^*_K-\Gamma^*_{T,K}$ that the paper does not define. Define it, or say so.
  4. Point §8.2's WordleBot sentence to P3's data statement, or drop it.
  5. Align P2's bibliography entry for P1 with the submitted author list.

**M7. Authorship, AI statement and JMLR compliance of `main_submission.pdf`.**
- *What is compliant:*
  - sole human author;
  - AI Contribution Statement at the end, with model identifier;
  - responsibility statement;
  - "not peer review" disclosure for internal AI review;
  - competing interests;
  - no mention of the AI-author build.

  I confirmed these in the PDF text.
- *Remaining problems:*
  - **(a) TMLR policy under-reported.** `sec_contrib.tex:5` says TMLR "states that authors are fully responsible for content produced with LLM assistance". The TMLR page (read 27 Dec 2026) also says explicitly: "**LLMs are not eligible for authorship.**" This is JMLR's sister journal and the strongest available support for the sole-author build. Quote it.
  - **(b) Verifiable responsibility (R4 M10c) is still generic.** "Reviewed the agents' outputs" does not say what the human author personally checked: which theorem statements and Lean statements he read, which numbers he recomputed. State it concretely, or state honestly that verification rests on the Lean kernel and on NUMBERS.md scripts and was not performed by hand.
  - **(c) Inconsistent credit for the central new idea.** The Acknowledgements (`main.tex:103`) credit the internal AI reviewer instances with "the goal-relative formulation of attainable control and of the open problem". The contribution table (`sec_contrib.tex:24`) credits the orchestrating agent with "attainable control … the reformulated open problem". Make the record consistent. Note that round-1 R1 M2 proposed $\eta_S=\Gamma/\Gamma^*_S$ almost verbatim.
  - **(d) Dual record.** `main.pdf` (three Claude authors; running head "Kyriacou and Claude") sits beside the submission build in the public repository, and P2 cites P1 with "and others". Under review, only one author list should be in circulation (R4 M10b).
  - **(e) JMLR title-page requirements** (JMLR *Information for Authors*: "complete name, post and e-mail address of the corresponding author", "a list of five key-words"). The title page has no e-mail and no postal address, only "Saisho.ai, Palo Alto, CA, USA". There are eight keywords. Fix both.

---

## 4. MINOR issues

1. **Notation clash on $\varepsilon$.**
   - $\varepsilon=\Gamma/\Gamma^*$ is agent efficiency (`sec_model.tex:61`, `sec_intro.tex:24`, `sec_discussion.tex:67`).
   - $\varepsilon$ is also the probability that the answer is known (`sec_model.tex:86`, `sec_examples.tex:23`, NUMBERS.md).
   - In §5.3 both readings are plausible. Rename the latter (e.g. $\beta$).
2. **"Ceiling ratio" names three different quantities:**
   - $\Gamma/R=\varepsilon\kappa$ (`sec_model.tex:64`);
   - $\rho=s/(\Lambda(P_\tau)s_0)$ (`sec_model.tex:72`; a ratio of success probabilities, not of bits);
   - $\Gamma^*/R=\kappa$ (`app_synth.tex:20`: "ceiling ratio $\Gamma^*/R$ (the channel relevance $\kappa$)").

   Keep one name per quantity. Suggestion: "ceiling ratio" for $\Gamma/R$, "conversion ratio" for $\rho$ (as §5.1 already does), "channel relevance" for $\kappa$.
3. **Revision-history artefacts are back** (R4 M11 asked for their removal):
   - `sec_model.tex:64`: "which an earlier version of this paper called conversion efficiency $\eta$". This also clashes with the new "conversion efficiency $c$" in eq. (7)'s paragraph.
   - `sec_contrib.tex:29` caption: "The revision after the first round of review of the combined manuscript". A JMLR editor will read "first round of review" as peer review. Say "internal AI review", or move it to the cover letter.
   - `main.tex:103`: "four referee reports on the combined manuscript".
   - `sec_discussion.tex:83`: "The combined study from which this paper was split".

   P1 is a first submission; the history belongs in the cover letter.
4. **Measure-theoretic wording is inconsistent.** The abstract and `sec_intro.tex:15` say "standard Borel"; Prop. 26 (`app_proofs.tex:10`) says "measurable spaces" with countable $O$. Use one (the proof needs only measurability and Tonelli). Also say in the abstract that only T1 is extended to general spaces.
5. **Alvim et al. 2012 hypotheses.** Their Thm 5.1 is for $g:W\times X\to[0,1]$ (their §III). The phrase "for every prior and nonnegative gain function" (`sec_related.tex:3`) describes the later generalization (Alvim et al. 2014; the 2020 book). Pin-cite accordingly.
6. **Blackwell = $g$-leakage order.** `sec_related.tex:3` credits only the 2020 book. The robust-ordering theorem is due to McIver, Morgan, Smith, Espinoza & Meinicke, "Abstract channels and their robust information-leakage ordering", POST 2014, LNCS 8414. Cite it.
7. **Further related work a JMLR theory/ML reader will expect** (all verified to exist):
   - Rosas, Mediano & Gastpar (ITW 2020) (M2c).
   - Köpf & Basin (CCS 2007) and Köpf & Smith (CSF 2010) (M2b).
   - Saeidian, Cervia, Oechtering & Skoglund, "Pointwise maximal leakage", IEEE TIT 69(12), 2023. This is the per-outcome analogue, relevant to per-item certificates.
   - Alvim et al., "Axioms for information leakage", CSF 2016.
   - Lu, Van Roy, Dwaracherla, Ibrahimi, Osband & Wen, "Reinforcement learning, bit by bit", FnT ML 16(6), 2023; and Arumugam & Van Roy, "Deciding what to learn: a rate-distortion approach", ICML 2021 (PMLR 139). These are information-theoretic agent design and goal-relevant information, closest in spirit to $\kappa$.
   - Polani, Martinetz & Kim, "An information-theoretic approach for the quantification of relevance", ECAL 2001 (relevant information).
   - Kostina & Hassibi, "Rate-cost tradeoffs in control", IEEE TAC 2019, next to Tatikonda–Mitter.
8. **Thm 19 (input–output).** Note in the text that it is T1 per goal followed by T4's summation. The sentence "It is a joint converse, with no coding theorem behind it" is good; keep it.
9. **§8.1 (certificates) relative to P1's scope.** Nine LLM-contamination citations in a paper with no LLM content read as a remnant of the combined manuscript. Condense "Probe designs" to two sentences, and keep the formal "Relation to existing tests" paragraph, which is good.
10. **Length and appendix B.** At 34 pp the paper sits just under the 35-page threshold. About 5 pp of verbatim Lean (pp. 23–27) could go to supplementary material, leaving room for M3.
11. **Bibliography hygiene:**
    - DOIs missing for `dwork2015generalization`, `oren2024proving` (add OpenReview URL), `chen2016bayes` (add JMLR URL) and `grunwald2007mdl` (doi:10.7551/mitpress/4643.001.0001).
    - For `shtarkov1987universal` I confirmed the original (*Probl. Peredachi Inf.* 23(3):3–17) but could not confirm the translation pages 175–186 from a primary source; check them.
    - `companionP2` and `companionP3`: replace "forthcoming (working title)" with "Manuscript submitted" or "in preparation" and an arXiv ID when available.
12. **`sec_formal.tex:3`.** P1's Lean file list includes `Circuit.lean`, and the axiom count mixes in its 8 theorems, though the paper says it is not used by P1. Either drop it from P1's count or keep the current explicit split, which is acceptable. Do not let "67 audited theorems" travel alone into the abstract or a cover letter.
13. **Figure 1 caption.** "The layout follows Shannon's (1948) Figure 1, but the correspondence is structural only" is fine. Consider dropping the first clause if the subtitle (M4) is adopted.
14. **The Wordle claim "Theorem 6 is thus attained in a nontrivial interactive task"** (`sec_examples.tex:13`) should say "by the consistent agent (Prop. 23)". The information-greedy agent does not attain it at $t=1$.

---

## 5. Status of relevant round-1 issues in P1

| Round-1 issue | Status in P1 | Note |
|---|---|---|
| R4 M1 Title/framing overclaim | **Partly** | Title kept (author's decision). Good Scope paragraph and working-definition framing. Subtitle requested (M4). |
| R4 M2 Shannon analogy inexact | **Resolved** (minor residue) | "How far the analogy goes", one-shot converse (PPV), *Bandwagon* cited. Residue: epigraph and "analogous move" (M4). |
| R4 M3 Novelty delineation incomplete | **Partly** | (a) Shtarkov added, but Rosas et al. 2020 missing. (b)–(e) resolved. (f) new $\Gamma^*$ is $g$-leakage, unacknowledged (M1). (g) glosses kept, with a name map. Fano attribution missing (M2a). |
| R4 M4 VoI / performance-limits literature | **Resolved** | Kelly, Barron–Cover, Blackwell, DeGroot, Howard, Stratonovich, CGZ, Raginsky–Rakhlin, Russo–Van Roy, Tatikonda–Mitter, Conant. Minor additions in m7. |
| R4 M5 $\eta$ prior-dependence and saturation | **Resolved** | $\varepsilon=\Gamma/\Gamma^*$, $\kappa$; prior dependence stated as a property. Naming clashes (m1–m3). |
| R4 M6 Dilger / ambiguous bits | **Resolved for P1** | Dilger cited; worst-case vs. Shannon bits explicit (§3.2, §5.3). |
| R4 M7 Contamination literature | **Resolved** | Formal comparison with Oren et al. is good; could be condensed (m9). |
| R4 M8/M9 NYT and social-media ethics | **Moved to P3**; residue | P1 still quotes the WordleBot certificate (§8.2) (M6). |
| R4 M10a/b AI authorship, dual versions | **Partly** | Submission build compliant. `main.pdf` with AI authors persists; P2 cites P1 "and others"; TMLR's "not eligible" clause not cited (M7). |
| R4 M10c Verifiable responsibility | **Partly** | Still generic (M7b). |
| R4 M10d–f Placement, competing interests, internal review | **Resolved** | |
| R4 M11 Length/structure | **Resolved** by split (34 pp, related work in §2) | New revision-history artefacts (m3). |
| R4 m17 Bibliography hygiene | **Mostly resolved** | A few DOIs missing (m11). Spot check found no fabricated entries. |
| R4 m19 Keywords | **Resolved**, overshoot | 8 keywords vs. JMLR's 5 (M7e). |
| R1 M1 Open problem ill posed | **Resolved** | Goal-relative $\Delta_T$; echo remark; identification identity; corrected examples. One gap: the evaluation paragraph uses an undefined budgeted $\Delta$ (M6.3). |
| R1 M2 $\eta$ unsound | **Resolved** (attribution open) | See M1. |
| R1 M3 Max-leakage vs. Shannon bits | **Resolved** | Lemma 14 with units, sampling model and prior-mismatch caveat. |
| R1 M4 Reference-prior dependence | **Resolved** | §4.5 as interpretation, with a worked 2.49-bit example. |
| R1 M5 Scope (sequential, general $\Theta$, dynamics) | **Resolved** | Thm 15, Prop. 26, dynamics remark. |
| R1 M6 Lean overstatement | **Resolved in body; regressed in abstract** | M5. All Lean names verified to exist. |
| R1 M7 Engineering bound | **Moved to P2** | Thm 12 retained in P1. |
| R1 M8 Shannon analogy not earned | **Partly** | Thm 19 and the Shtarkov identity added; no fixed-goal achievability (a candidate for M3). |
| R1 m13 "Miracle" attribution | **Resolved, now confirmed** | The 2012 CSF PDF itself labels Thm 5.1 "Miracle". |
| R1 m16 Which number is intelligence | **Resolved** | "Profile of one agent on one task". |

---

## 6. Citation verification (≥10 entries, including new ones)

| Key | Claimed | Verified against | Status |
|---|---|---|---|
| alvim2012gain | CSF 2012, 265–279; Thm 5.1 "miracle" | Author PDF (UFMG): "Theorem 5.1 ("Miracle")", $g:W\times X\to[0,1]$, Def. 3.3 posterior $g$-vulnerability | Correct. Gains in [0,1], not "nonnegative" (m5). |
| chen2016bayes | JMLR 17(218):1–58 | jmlr.org; PDF Thm 2 (generalized Fano) | Correct. Overlap with Prop. 5 (M2a). |
| kurri2024operational | IEEE TIT 70(2):1349–1375 | dblp, ACM DL (vol. 70, no. 2) | Correct |
| liao2019tunable | IEEE TIT 65(12):8043–8066 | IEEE Xplore 8804205, dblp | Correct |
| esposito2021generalization | IEEE TIT 67(8):4986–5004 | dblp | Correct |
| raginsky2011ibc | IEEE TIT 57(10):7036–7056 | Author PDF header "7036 … VOL. 57, NO. 10" | Correct |
| hsiao2007conditional | EUROCRYPT 2007, LNCS 4515:169–186 | dblp | Correct |
| dodis2008fuzzy | SIAM J. Comput. 38(1):97–139 | ACM DL / dblp | Correct |
| issa2016operational | CISS 2016, 234–239 | dblp | Correct |
| rogers2016maxinfo | FOCS 2016, 487–494 | FOCS PDF (3933a487), dblp | Correct |
| dwork2015generalization | NIPS 2015, 2350–2358 | dblp, NeurIPS proceedings | Correct |
| verdu2015alpha | ITA 2015, doi 10.1109/ITA.2015.7308959 | IEEE Xplore 7308959 | Correct |
| bertsimas2025wordle | Oper. Res. 73(3):1384–1394 | dblp, INFORMS | Correct (salet, 3.421: consistent with the published abstract) |
| shtarkov1987universal | PIT 23(3):175–186 (transl. of 3–17) | mathnet.ru (original 3–17) | Original confirmed; translation pages not confirmed (m11) |
| yudkowsky2008optimization | LessWrong, 27 Oct 2008 | LessWrong page | Correct (non-archival, labelled) |
| tmlr2026llmpolicy | TMLR LLM policy | jmlr.org/tmlr/editorial-policies.html | Exists. Paper omits "LLMs are not eligible for authorship" (M7a). |
| arxiv2023aipolicy | arXiv policy on generative AI | info.arxiv.org moderation page: "should not be listed as an author" | Correct |
| cope2023authorship | COPE position | publicationethics.org: "AI tools cannot be listed as an author" | Correct |
| companionP2 | Unpublished, forthcoming | `papers/p2_engineering/main.tex` (title matches) | Exists as draft; not public (M6) |
| companionP3 | Unpublished, forthcoming | No draft in repository | **Not yet written** (M6) |

No fabricated entries were found. Every checked entry exists, with correct venue, volume and pages, except the unverifiable translation pages noted.

---

## 7. Strengths

1. **Correct, clean mathematics with minimal hypotheses.** Every main-text proof checks. The cryptographic examples are now correct: $s_0=\tfrac12+2^{-n-1}$; $\Delta_T\to1$ bit; $\Delta_T\ge cR$ under exponential hardness. The identification identity $\Delta_T=H^{\rm unp}_T-\tilde H_\infty$ is a nice touch.
2. **Exemplary candour.** The "What is and is not new" paragraph, theorem headers marked *known*, and the name map are far above the norm. The fixes requested in M1 and M2 extend this candour to two remaining items; they do not contradict it.
3. **A well-posed open problem.** The echo remark ("the goal contains the decoder") explains why goal-uniform pricing of computation is trivial, and the two examples bracket the goal-relative version. This is a genuine conceptual contribution that others can build on.
4. **Scope discipline.** The Scope paragraph, reference-prior accounting (with the 2.49-bit example), the worst-case vs. Shannon distinction (Props. 4–5, §5.3) and the certificate's sampling model and prior-mismatch caveat are all clearly stated.
5. **Formal-verification reporting.** The machine-checked list is exact and the Lean names match the sources. The note that kernel–implementation agreement rests on testing, not proof, is good practice.
6. **Exactly solvable instance.** Wordle's guess-2 ceiling of $150/2315$ (attained by opening with *trace*), with $\rho_t=1$ for consistent agents, makes every quantity of the theory concrete.
7. **Length and structure.** At 34 pp, with related work in §2 and proofs in an appendix, the paper is now within JMLR norms and reads well.

---

**Editor's bottom line.** P1 is honest, correct and well written. To be a JMLR article it needs three things: correct attribution of $\Gamma^*$ (it is $g$-leakage) and of the Fano-type bound (it is CGZ's generalized Fano), together with the two missing prior links (Köpf–Basin; Rosas–Mediano–Gastpar); one substantive new theorem or an ML-native worked evaluation; and a tidy submission package (subtitle, abstract fix, companion-paper disclosure, the TMLR quote, a single author record, JMLR title-page details).
