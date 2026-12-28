# JMLR — Round 1 Report (Action Editor + Referee R4: novelty, related work, citations, significance, presentation)

**Manuscript:** "A Mathematical Theory of Intelligence" (S. Kyriacou; primary build `main.pdf` lists six Claude agents as co-authors; the policy-compliant build `main_submission.pdf` lists the human author only). 45 pp. including appendices.
**Files reviewed:** `paper/main.pdf`, `paper/main_submission.pdf`, all `paper/*.tex`, `paper/refs.bib`. Spot checks of the repository were read-only (git-tracked files, `.gitignore`).
**Date of review:** 27 December 2026. All web verifications below were done on this date.

---

## 1. Summary of the submission

The paper proposes a "Shannon-style" theory of intelligence. A goal is an arbitrary gain function $S:\Theta\times A\to[0,1]$. *Control* is $\Gamma=\log_2(s/s_0)$, the log-ratio of the agent's success to the best blind success. *Revealable information* is $R(P)=\log_2\sum_o\max_\theta P(o\mid\theta)$. The paper calls the bound $\Gamma\le R$ for every prior, goal and policy the *experience theorem*. Four more results go with it: tightness, an adaptive chain rule, an "action theorem" using $C_\infty$, and Bayes-mixture dominance with a converse. All are formalized in Lean 4. The empirical part has four components:

- exact Wordle quantities for reference solvers;
- a "forensic" estimate of out-of-game information in human play, based on NYT WordleBot, MCM tweet and Kaggle tweet data (3.05 bits for first-try wins);
- 140 refereed LLM Wordle games, with a priming ablation, post-cutoff puzzles, a Mastermind-like code game and a memorization probe;
- four families of hidden-world engineering design tasks, where a reasoning-only LLM solves 40/80 and the same model with a code scratchpad solves 73/80.

The paper says openly, and to its credit, that the experience theorem is the known "miracle theorem" of g-leakage (Alvim et al. 2012) and that $R$ is maximal leakage / multiplicative Bayes capacity. It also says the learning theorem is standard Bayes-mixture dominance and the chain rule is known. The claimed contributions are therefore:

1. a reinterpretation (the agent plays the adversary, the world plays the secret);
2. an "operational measure of intelligence", $\eta=\Gamma/R$, with an acquisition/conversion split;
3. a "unification" of nature and nurture;
4. the Lean formalization;
5. a forensic/contamination use;
6. the empirical studies.

## 2. Recommendation

**Reject with encouragement to resubmit** (equivalently, a major revision that amounts to a new submission).

**Justification.**

- **No new theory, and the novelty statement is incomplete.** The paper's honesty about the mathematics is exemplary and unusual. But once the known mathematics is set aside, what remains does not support a 45-page JMLR article titled *A Mathematical Theory of Intelligence*:
  - The reinterpretation is a change of vocabulary.
  - $\eta$ and the acquisition/conversion split are a ratio and an algebraic identity.
  - The nature/nurture "unification" is the chain rule plus a narrative.
  - The Lean work formalizes inequalities whose proofs are one to five lines.

  The "what is new" statement is also incomplete. It misses that $R(P)$ is exactly the Shtarkov/NML minimax regret of the experience channel, which links T1 and T5/T5b exactly. It misses the classical value-of-information literature: Kelly 1956, Barron–Cover 1988, Blackwell, DeGroot, Howard, Stratonovich. It misses the existing WordleBot-based cheating analysis of Dilger (2023), and the contamination-detection literature that already implements the proposed probe designs.
- **The empirical work is the real contribution, but it is a pilot.** It is interesting and carefully disclosed, but small: one model family, 18 + 16 instances, two instances per condition and family, 140 games. It answers questions the theory does not price. The headline engineering result (40 → 73 of 80) is explicitly about computation, which the theory excludes.
- **Fit.** The JMLR fit is marginal as framed. A refocused paper could fit JMLR well: an evaluation methodology for interactive agents with information-certified ceilings, hidden-world tasks and certified contamination bounds, with the theory presented as known background. Alternatively the paper could be split: (a) a short note on QIF bounds as evaluation ceilings plus Wordle forensics; (b) a benchmark/evaluation paper on hidden-world design tasks.
- **Ethics and policy issues must be fixed before any resubmission.** These are the NYT data acquisition and redistribution, the per-account inferences from social-media data, and the dual author lists (see M8–M10).

---

## 3. MAJOR issues

**M1. The title and framing overclaim.** Locations: title; abstract, first sentence; §1 epigraph and paragraphs 1–4; Conclusion.
- *Problem.* A "mathematical theory of intelligence" whose central theorem is a known three-line inequality has a narrow scope: finite, one-shot or finitely repeated tasks, a single goal and environment, binary success, and no computation, generalization across tasks or learning dynamics. That is a theory of the *multiplicative value of information for a single decision problem*, not of intelligence. The authors' own experiments make the point: the largest effect they measure (reasoning-only vs. code scratchpad, 50% → 91%, McNemar $p=2\times10^{-9}$) is the factor the theory says nothing about. Chollet's (2019) central concern is generalization across tasks relative to priors, and Legg–Hutter's is breadth over environments. The $\eta$ proposed here measures neither (§9 concedes this).
- *Fix.* Retitle descriptively, e.g. "No Control Without Information: Gain-Function Leakage Bounds as Certified Ceilings for Evaluating Agents" or "Information Ceilings on Agent Performance: A Quantitative-Information-Flow View, with Wordle and Hidden-World Design Tasks". Remove "fundamental problem of intelligence" from the abstract's first sentence or present it explicitly as a working definition. Shannon (1956, "The Bandwagon") warned against exactly this kind of extrapolation of the Shannon framing; citing that editorial and engaging with it would be candid.

**M2. The Shannon analogy is structurally inexact and should be weakened.** Locations: §1 paragraphs 1–4; Figure 1 caption; Conclusion.
- *Problem 1: no coding theorem.* Shannon's capacity is an *operational* quantity with matching achievability (random coding) and converse in an asymptotic regime. Here there is only a converse. "Tightness" (T2 / Prop. 2) holds for a worst-case goal (identification under a uniform prior), not for the goal the agent actually has.
- *Problem 2: worst case, not average.* $R$ is a worst-case, Rényi-$\infty$ quantity, unlike mutual information. The paper's own forensic example shows $R$ can exceed $I$ by two orders of magnitude.
- *Problem 3: relevance is where intelligence lives.* "Discarding meaning" works for Shannon because the receiver must reproduce *any* message. For agents, goal-relevance is exactly where the action is: 34% of random systems have $\eta=0$ (App. A.4). The relevant-information literature addresses this directly: the information bottleneck (Tishby–Pereira–Bialek 1999), Stratonovich's value of information, and semantic information (Kolchinsky–Wolpert 2018).
- *Fix.* Present the result as a *one-shot converse* (in the sense of Polyanskiy–Poor–Verdú) and drop "theory of intelligence analogous to Shannon's" language. Add a paragraph listing where the analogy breaks: no achievability for a fixed goal, worst case vs. average, no rates.

**M3. The novelty delineation is honest but incomplete. Several "contributions" and named results are known.** Locations: §1 "What is and is not new"; §2 Prop. 1; §3 T2, Prop. 2, T4, T5, T5b, Cor. 3; §8.
- (a) **Shtarkov identity (missed).** $\Lambda(P)=\sum_o\max_\theta P(o\mid\theta)$ is precisely the Shtarkov sum, the NML normalizer. $R(P)$ is therefore the minimax pointwise log-loss regret of the model class $\{P(\cdot\mid\theta)\}$ (Shtarkov 1987; Grünwald 2007, ch. 6). T5b is the special case of deterministic worlds. The paper's rhetorical claim "the cost of ignorance and the value of information are measured in the same bits" is in fact an exact, known identity, and it should be stated and credited as such. This is also the single most interesting structural fact available to the paper, and it is absent.
- (b) **Prop. 1 is known.** $I\le R$ follows from monotonicity in $\alpha$ of Sibson's $I_\alpha$ and is stated in Issa et al. (2020) and Verdú (2015). Cite it rather than presenting it as a new proposition.
- (c) **T4 is known.** The "action theorem" is the same bound applied to $W$ (maximal leakage from $A$ to $Y$ / a one-shot converse with a trivial decoder). Cite Polyanskiy–Poor–Verdú (2010) for one-shot converses.
- (d) **Cor. 3 (Wordle ceiling) is folklore.** It is the classical decision-tree counting lower bound, as in comparison sorting ($\lceil\log_{243}M\rceil$-type arguments), and is common in Mastermind analyses (Knuth 1976; Chvátal 1983; Neuwirth 1982). Its exact guess-2 form is a nice computation but not a new idea.
- (e) **Adaptive composition.** Pin-cite the adaptive-composition lemma of Issa et al. (2020) and its use for adaptive data analysis by Esposito, Gastpar and Issa (2019, 2021). The current "cf." is too vague for a result restated as T3.
- (f) **$\eta$ and the acquisition/conversion split.** $\Gamma=R+\log\rho$ is an identity, and $\eta$ is the ratio of the realized g-leakage of a (possibly suboptimal) policy to the min-capacity. Fine as notation, but "operational measure of intelligence" overstates it. See M5.
- (g) **Renaming.** The paper renames known objects: miracle theorem → "experience theorem", maximal leakage / multiplicative Bayes capacity → "revealable information", Bayes-capacity factor → "revelation factor". This fragments terminology.
- *Fix.* Put attributions in the theorem headers, e.g. "Theorem 1 (Alvim et al. 2012, Thm 5.1; restated)", and demote the known results to "Proposition (known)". Use the standard names, with the new names at most as parenthetical glosses. In the abstract, replace "We prove that the bound is tight, that …" with "We collect, and formally verify, known results showing that …".

**M4. The classical value-of-information and information-and-control literature is largely missing.** Location: §8.
- *Problem.* The paper's thesis, "intelligence is the conversion of information into control", has a canonical classical instance it does not cite: Kelly (1956) and Barron & Cover (1988). There the increase in log-optimal growth rate from side information is bounded by (and for horse races equals) the mutual information. That is an *average-case, log-scale* information→control conversion theorem.
- The decision-theoretic value of information (Blackwell 1953; DeGroot 1962; Howard 1966; Stratonovich 1965/2020) is the natural home for "gain functions uniformly over goals". The Blackwell order is exactly the "for all goals" order, and its equivalence with the g-leakage order is known in QIF (Alvim et al. 2020, ch. 9; McIver et al. 2014).
- Information-theoretic lower bounds on Bayes risk for general losses relative to the *blind* risk $R_0$ (Chen, Guntuboyina & Zhang 2016, **JMLR**) are directly comparable. JMLR readers will expect a comparison.
- Information-based complexity lower bounds for sequential querying (Raginsky & Rakhlin 2011) and the information ratio in bandits (Russo & Van Roy 2016, **JMLR**) are the ML-standard ways to turn "bits per query" into performance limits.
- The data-rate theorem for control under communication constraints (Tatikonda & Mitter 2004) and Conant (1969) are standard information-theoretic limits on control. They belong next to Touchette–Lloyd and Ashby.
- *Fix.* Add a related-work subsection on "Value of information and information-theoretic performance limits" that positions T1 among these results: worst-case/multiplicative vs. average/log. Say what the multiplicative, goal-uniform form buys that these do not.

**M5. As a "measure of intelligence", $\eta$ depends on the analyst's reference prior and saturates trivially.** Locations: §2.1; §6.1 (engineering); §9; Table 6.
- (a) **Dependence on the reference prior.** $s_0$ is computed under the analyst's $\pi$, not the agent's prior, while "priors are counted as experience". The value of $\Gamma$ (and hence $\eta$, and the forensic bits) therefore depends on a reference-prior choice. This is the same subjectivity Legg–Hutter face with the choice of UTM. The paper's own data show it: Set R goes from "agent beats solver" to "solver beats agent" when the prior changes, and the late-2026 human data go from 3.45 bits to 0.16 bits under a "policy-aware" prior. This must be analysed as a property of the measure, not handled as a caveat.
- (b) **Uninformative regime.** $\eta\le\log_2(1/s_0)/R$, so whenever experiments can reveal more than $\log_2(1/s_0)$ bits, $\eta$ is necessarily small (control, hydraulics; conceded in §6). A normalization such as $\Gamma/\min\{R,\log_2(1/s_0)\}$, or reporting $\rho$ directly, would be more meaningful. Discuss which normalization is appropriate and why.
- (c) **Policy-dependent $R$.** In interactive tasks $R$ is a property of the agent's own adaptive channel. "Acquisition" is then defined via $\Lambda$ of the agent's channel, a worst-case quantity, while the "acquisition efficiency" in Table 4 uses expected entropy. Reconcile the two notions or justify the mix.

**M6. Wordle forensics: an existing analysis of the same data is not cited, and "bits of information" is ambiguous.** Locations: §5.2; §8 "We are not aware of earlier work that … bound[s] out-of-game information"; abstract.
- (a) **Prior work.** Dilger (2023, arXiv:2309.02110) analysed NYT WordleBot daily data and observed that 0.2–0.5% of players solve on the first try against $1/2315=0.043\%$ at chance. He concluded that thousands of players obtain the answer outside the game. That is the same inference, without the bits. Other Wordle work is also missing: information-theoretic and optimal-strategy studies (Short 2022, arXiv:2202.02148; Cunanan & Thielscher 2023; Liu 2022), complexity results (Lokshtanov & Subercaseaux 2022; Rosenbaum 2022), and modelling of Twitter Wordle results (DiSilvio et al. 2023). The novelty claim must be removed or narrowed to "quantifying it in bits with a certified bound".
- (b) **Ambiguous wording.** "Certify 3.05 bits of information from outside the game" (abstract, §1) is a statement about maximal leakage (Rényi-$\infty$) of the outside channel. The paper itself shows the corresponding mutual information may be about 0.035 bits. In the abstract and contributions, say "revealable (maximal-leakage) information", or "equivalent to a fraction $\varepsilon\approx0.3\%$ of fully informed plays".

**M7. The contamination-detection claims are not positioned against a substantial literature that already implements the proposed probes.** Locations: §1 item 5; §9.1 (Certified contamination detection; Probe designs); §8 "Wordle and contamination".
- *Problem.* Only Sainz et al. (2023) is cited. The following are missing:
  - certified contamination tests with statistical guarantees (Oren et al., ICLR 2024, exchangeability-based p-values for black-box models);
  - cue-based guided-instruction probes (Golchin & Surdeanu, ICLR 2024), which match the "cue-only probes";
  - masked-option guessing (TS-Guessing; Deng et al., NAACL 2024) and option-permutation sensitivity (Zong et al., ICML 2024), which match the "option-shuffle probes";
  - fresh procedurally generated twins (GSM-Symbolic, Mirzadeh et al., ICLR 2025; GSM1k, Zhang et al., NeurIPS 2024), which match the "fresh twins";
  - post-cutoff/live evaluation (Roberts et al., ICLR 2024; LiveBench, ICLR 2025; LiveCodeBench, ICLR 2025);
  - memorization measurement (Carlini et al., ICLR 2023) and pretraining-data detection (Shi et al., ICLR 2024).
- *Fix.* Present the $\log_2(p_{lo}/s_0)-R$ certificate as a bits-valued reformulation of a chance-level binomial test. Compare it formally with Oren et al.: what does it certify that a p-value does not, and under what assumptions on $s_0$? Drop "future work" designs that already exist, or cite them as prior instances.

**M8. Ethics and terms of use of the NYT data.** Locations: App. B.3 ("two undocumented public endpoints … fetched … 2017 days"); Reproducibility statement; repository.
- *Problem.* The NYT robots.txt (checked 27 Dec 2026) states: "Use of any device, tool, or process designed to data mine or scrape the content using automated means is prohibited without prior written permission". It lists among prohibited uses "(2) the development of any software, machine learning, artificial intelligence (AI)…" and "(3) creating or providing archived or cached data sets containing our content to others". The paper fetched roughly 4,000 JSON files automatically. The raw WordleBot files under `exp/v2/data/raw_wordlebot/` are **tracked in git** (4,045 tracked files under `exp/v2/data`, and they are not in `.gitignore`), and the remote is a GitHub repository.
- *Fix.* Obtain written permission from NYT, or (i) remove the raw files from the public repository and its history and release only derived daily aggregates, with a statement on fair use/TDM exceptions; (ii) add an explicit data-ethics/terms-of-use paragraph. JMLR cannot publish a paper whose reproducibility package may redistribute data against the provider's stated terms without this being addressed.

**M9. Ethics of the social-media (Kaggle/Twitter) data.** Locations: §5.2 "Selective sharing, measured"; App. B.3; `refs.bib: kagglewordle`.
- (a) **Per-account inferences.** The paper makes inferences about individual (pseudonymous) accounts: "three accounts have 262–272 first-try wins each, a bot or cheating signature". It screens users by outcome. Even pseudonymized, tweet-level data are re-identifiable by searching the tweet text. Labelling accounts as cheaters is an inference about persons and needs an ethics statement: IRB/exemption status or a justification, data minimization, and no release of user IDs. Report such findings only in aggregate.
- (b) **Provenance and licence.** The data came from a third-party Hugging Face mirror (`ExtraJeff/final_homework`) whose identity with the Kaggle original is "established by schema and content, not by checksum". The original licence is CC BY-SA 4.0 (share-alike obligations apply to derived releases), and X/Twitter's developer terms restrict redistribution of tweet content. State licence compliance, and prefer the original Kaggle source with a checksum.
- (c) **Missing statement.** There is no ethics statement at all, either for the human data or for the use of 36 LLM instances as "experimental subjects". The latter is unproblematic, but a short statement is expected.

**M10. Authorship, AI-contribution statement and policy.** Locations: `main.tex` author block; `sec_contrib.tex`; Acknowledgements.
- (a) **Only the human-author build is admissible.** `main.pdf` lists six "Claude (Anthropic)" agents as authors. Under arXiv's policy (Jan 2023 announcement) and prevailing publication ethics (COPE), AI systems cannot be authors. Only `main_submission.pdf` is admissible. **Note:** I could not find an explicit AI-authorship clause on JMLR's *Information for Authors* page (checked 27 Dec 2026). The sentence "Under the policies of arXiv and JMLR, AI systems are not eligible for authorship" should therefore cite the specific JMLR policy, or be rephrased: "Consistent with arXiv's policy and COPE guidance …". (TMLR, JMLR's sister journal, has an explicit LLM-use policy that makes authors fully responsible.)
- (b) **Delete the reference to the AI-author version.** Remove "A separate version of this paper lists the six Claude agents as authors at the human author's direction" from the submission. Do not circulate the seven-author build publicly while the paper is under review. Two author lists for the same work create a confusing record and can look like a way around the policy. The build comments in `main.tex` call the AI-author version "PRIMARY"; the submitted version should be the only version.
- (c) **Verifiable responsibility.** The contribution table attributes essentially all methodology, formal analysis, software, data curation, investigation and original drafting to the AI. The human author's roles are conceptualization, supervision and editing. "Full responsibility" is then only credible if the paper states concretely what the human author personally verified: which analyses he re-ran, which numbers he checked, and that he read every Lean statement. Add this.
- (d) **Placement.** Move the AI Contribution Statement and table from before the Introduction to the end (before the Acknowledgements). Their current position dominates page 2.
- (e) **Competing interests.** State whether Saisho.ai develops or sells AI-agent products. If it does, the claims about LLM agents' performance are a potential competing interest.
- (f) **Reviews.** "Three rounds of internal review by independent AI reviewer instances" is fine to disclose, but it is not peer review. Do not present it as validation.

**M11. Length, scope and structure.** Locations: whole paper; the reproducibility `Verbatim` block; Tables 4–6.
- *Problem.* At 45 pp. the paper exceeds JMLR's 35-page threshold for slower review (the 50-page desk-reject threshold is not reached). It combines three papers: (i) a restatement of QIF bounds as agent ceilings; (ii) human Wordle forensics; (iii) LLM-agent evaluation (Wordle plus four engineering families). Each is under-developed relative to its literature: QIF/VoI, crowd-data selection bias, contamination/agent benchmarks. The theory occupies about 6 pages, and most of it is known.
- Related work comes late (§8), after the experiments, and is a single page for a paper with this title.
- Revision-history artefacts appear in a first submission: "an earlier version of this analysis obtained 3.44 bits"; "The claim of an earlier version, that humans reach 97.6% …"; "We therefore no longer claim …". These refer to unpublished internal drafts and should be removed.
- *Fix.* Split the paper, or cut to the strongest line: certified information ceilings for interactive agent evaluation plus the hidden-world tasks. Move the Lean statements, Wordle kernel details and data cleaning to supplementary material. Move related work to §2. Target ≤35 pp.

**M12. The empirical claims are too strong for the sample, and the model is unspecified.** Locations: §5.3; §6; abstract; §1 items 6–7.
- *Problem.* "LLM agents" means one unspecified "Opus-class" Claude model with an unspecified training cutoff. Yet the whole contamination design rests on "after the model's training cutoff". The comparisons use 2–4 instances per set and condition. "Matching Bayes-optimal reference agents" (abstract) is based on 20 tasks per family.
- *Fix.* Name the exact model version, access date, system prompt and cutoff date (with its source). Add at least one other model family. Moderate the claims in the abstract to the sample sizes; for example, report the per-family CIs rather than "matching".

---

## 4. MINOR issues

1. **Abstract length.** About 420 words, roughly twice a typical JMLR abstract. Cut the experimental detail (e.g. priming ablation, opener counts).
2. **Abstract, "We prove … the price of not knowing the world is its description length".** This is Bayes-mixture dominance (one line) and should be attributed, not "proved".
3. **§1, contributions list.** Seven items is too many for the actual novelty; consolidate to three or four.
4. **§2, Def. 2.** Note that $\Gamma$ is undefined at $s=0$. Tables use "---", but the measure's behaviour at the boundary (agents with zero success) matters for evaluation use.
5. **§3, after Prop. 2.** "It justifies taking $R$ … as the measure of information" is circular: it is justified only for an adversarially chosen goal. Say so.
6. **§3.4 (Nature and nurture).** $R(P_0)$ for an "evolutionary channel" is not measurable. Label this paragraph as interpretation, not a result, and drop it from the contribution list (item 3).
7. **§3, T5.** The cited regret bound is $\log(1/\pi(\theta))$, i.e. description length under the prior. Saying it "is the MDL principle" overstates the link; cite the two-part/mixture-code equivalence specifically (Grünwald 2007, ch. 6).
8. **§4.** "24 main theorems" vs. five results plus corollaries in §3. Clarify the count (many are variants such as log forms and card forms).
9. **§5.3, Defense 2 text vs. Table 4.** Consistent-random on set M is **3.725** in the text but **3.707** in the table. Reconcile.
10. **§5.3, Defense 1.** The prior for set R (uniform over 12,972 allowed words) is a strawman for the solver. The paper notes this, but then "agent beats solver" should not be reported as a finding.
11. **§6.** The tasks were "generated after the model's training cutoff", but the generators are seeded functions of public code, so post-cutoff generation adds nothing beyond secrecy of the seeds. Say that secrecy, not date, is the operative property.
12. **§8, Empowerment.** Cite the review by Salge, Glackin & Polani (2014) and say more precisely how $C_\infty$ relates to Shannon-capacity empowerment. The FEP sentence is too cursory to be useful; expand it or drop it.
13. **§8, Bayesian experimental design.** "The scratchpad agents rediscovered it" overstates; they implemented a textbook method. Cite modern BED (Rainforth et al. 2024) and adaptive information-gathering guarantees (Golovin, Krause & Ray 2010; Nowak 2011). These bear directly on the information-greedy vs. decision-greedy comparison in the airfoil family.
14. **§9 (Pricing computation).** Usable/$\mathcal V$-information (Xu et al., ICLR 2020) is literally "information under computational constraints" and is the closest existing answer to Open Problem 1; it must be cited and compared (it lacks a chain rule, for example). Also cite bounded optimality (Russell & Subramanian 1995) and information-theoretic bounded rationality (Ortega & Braun 2013; Sims 2003).
15. **LLM Wordle/Mastermind/20Q prior work.** Cite LMRL-Gym (Abdulhai et al., ICML 2025), which includes Wordle; MastermindEval (Golde et al. 2025); and Bertolazzi et al. (INLG 2023) on LLM information-seeking in 20 Questions.
16. **Intelligence-measurement literature.** Cite Hernández-Orallo & Dowe (2010) and Hernández-Orallo (2017). The "optimization power in bits" idea ($\log$ of improbability of the achieved outcome; Yudkowsky 2008, non-archival) is a close informal antecedent of $\Gamma$ and should at least be acknowledged.
17. **Bibliography hygiene.** Missing pages: Legg & Hutter 2007 (391–444); Conant & Ashby 1970 (89–97); Shannon 1959 (Part 4, 142–163); Goldreich & Levin 1989 (25–32); Barak et al. 2003 (LNCS 2764, 200–215); Bertsimas & Paskov 2025 (1384–1394). The key `bertsimas2024wordle` has year 2025; rename it to avoid confusion. Add DOIs throughout.
18. **Figure 1.** The "goal → agent" and "success iff $y\in g$" arrows conflate goal-as-input with goal-as-evaluation. Draw the gain function as an evaluator, not an input.
19. **Keywords.** Add "quantitative information flow", "maximal leakage" and "value of information", so readers in those communities find the paper.
20. **Reproducibility block.** Move the 20-line shell listing to the repository README.

---

## 5. Missing references (all verified on 27 Dec 2026; full citations)

*Priority A: must cite (the novelty claims depend on them)*

1. Yu. M. Shtar'kov. Universal sequential coding of single messages. *Problemy Peredachi Informatsii* 23(3):3–17, 1987; English translation *Problems of Information Transmission* 23(3):175–186. (Verified: mathnet.ru.)
2. J. L. Kelly Jr. A new interpretation of information rate. *Bell System Technical Journal* 35(4):917–926, 1956. doi:10.1002/j.1538-7305.1956.tb03809.x.
3. A. R. Barron and T. M. Cover. A bound on the financial value of information. *IEEE Trans. Inf. Theory* 34(5):1097–, 1988.
4. D. Blackwell. Equivalent comparisons of experiments. *Ann. Math. Statist.* 24(2):265–272, 1953. doi:10.1214/aoms/1177729032.
5. M. H. DeGroot. Uncertainty, information, and sequential experiments. *Ann. Math. Statist.* 33(2):404–419, 1962. doi:10.1214/aoms/1177704567.
6. R. A. Howard. Information value theory. *IEEE Trans. Syst. Sci. Cybern.* 2(1):22–26, 1966. doi:10.1109/TSSC.1966.300074.
7. R. L. Stratonovich. *Theory of Information and its Value* (R. V. Belavkin, P. M. Pardalos, J. C. Principe, eds.). Springer, 2020. doi:10.1007/978-3-030-22833-0.
8. X. Chen, A. Guntuboyina, Y. Zhang. On Bayes risk lower bounds. *JMLR* 17(218):1–58, 2016.
9. J. P. Dilger. Wordle: A microcosm of life. Luck, skill, cheating, loyalty, and influence! arXiv:2309.02110, 2023.
10. Y. Oren, N. Meister, N. Chatterji, F. Ladhak, T. B. Hashimoto. Proving test set contamination in black box language models. *ICLR* 2024.
11. S. Golchin, M. Surdeanu. Time travel in LLMs: Tracing data contamination in large language models. *ICLR* 2024.
12. C. Deng, Y. Zhao, X. Tang, M. Gerstein, A. Cohan. Investigating data contamination in modern benchmarks for large language models. *NAACL* 2024 (long), pp. (2024.naacl-long.482).
13. Y. Xu, S. Zhao, J. Song, R. Stewart, S. Ermon. A theory of usable information under computational constraints. *ICLR* 2020.
14. C. E. Shannon. The bandwagon. *IRE Trans. Inf. Theory* 2(1):3, 1956.

*Priority B: should cite*

15. D. Russo, B. Van Roy. An information-theoretic analysis of Thompson sampling. *JMLR* 17(68):1–30, 2016.
16. M. Raginsky, A. Rakhlin. Information-based complexity, feedback and dynamics in convex programming. *IEEE Trans. Inf. Theory* 57(10), 2011.
17. S. Tatikonda, S. Mitter. Control under communication constraints. *IEEE Trans. Autom. Control* 49(7):1056–1068, 2004.
18. R. C. Conant. The information transfer required in regulatory processes. *IEEE Trans. Syst. Sci. Cybern.* 5(4):334–338, 1969. doi:10.1109/TSSC.1969.300226.
19. A. R. Esposito, M. Gastpar, I. Issa. Generalization error bounds via Rényi-, f-divergences and maximal leakage. *IEEE Trans. Inf. Theory* 67(8), 2021. (Also ITW 2019, "Learning and adaptive data analysis via maximal leakage", doi:10.1109/ITW44776.2019.8989057.)
20. G. R. Kurri, L. Sankar, O. Kosut. An operational approach to information leakage via generalized gain functions. *IEEE Trans. Inf. Theory* 70(2), 2024. doi:10.1109/TIT.2023.3341148.
21. J. Liao, O. Kosut, L. Sankar, F. P. Calmon. Tunable measures for information leakage and applications to privacy–utility tradeoffs. *IEEE Trans. Inf. Theory* 65(12), 2019.
22. Y. Polyanskiy, H. V. Poor, S. Verdú. Channel coding rate in the finite blocklength regime. *IEEE Trans. Inf. Theory* 56(5):2307–2359, 2010.
23. N. Tishby, F. C. Pereira, W. Bialek. The information bottleneck method. Proc. 37th Allerton Conf., 1999; arXiv:physics/0004057.
24. A. Kolchinsky, D. H. Wolpert. Semantic information, autonomous agency and non-equilibrium statistical physics. *Interface Focus* 8(6):20180041, 2018.
25. J. Hernández-Orallo, D. L. Dowe. Measuring universal intelligence: Towards an anytime intelligence test. *Artificial Intelligence* 174(18):1508–1539, 2010.
26. J. Hernández-Orallo. *The Measure of All Minds: Evaluating Natural and Artificial Intelligence.* Cambridge University Press, 2017.
27. C. Salge, C. Glackin, D. Polani. Empowerment – an introduction. In *Guided Self-Organization: Inception*, Springer, 2014, pp. 67–114. doi:10.1007/978-3-642-53734-9_4.
28. P. A. Ortega, D. A. Braun. Thermodynamics as a theory of decision-making with information-processing costs. *Proc. R. Soc. A* 469(2153):20120683, 2013.
29. S. J. Russell, D. Subramanian. Provably bounded-optimal agents. *JAIR* 2:575–609, 1995. doi:10.1613/jair.133.
30. C. A. Sims. Implications of rational inattention. *J. Monetary Econ.* 50(3):665–690, 2003.
31. M. Roberts, H. Thakur, C. Herlihy, C. White, S. Dooley. To the cutoff… and beyond? A longitudinal perspective on LLM data contamination. *ICLR* 2024.
32. C. White et al. LiveBench: A challenging, contamination-limited LLM benchmark. *ICLR* 2025.
33. N. Jain et al. LiveCodeBench: Holistic and contamination free evaluation of large language models for code. *ICLR* 2025.
34. I. Mirzadeh, K. Alizadeh, H. Shahrokhi, O. Tuzel, S. Bengio, M. Farajtabar. GSM-Symbolic: Understanding the limitations of mathematical reasoning in large language models. *ICLR* 2025.
35. H. Zhang et al. A careful examination of large language model performance on grade school arithmetic. *NeurIPS* 2024 (Datasets & Benchmarks).
36. Y. Zong, T. Yu, B. Zhao, et al. Fool your (vision and) language model with embarrassingly simple permutations. *ICML* 2024 (PMLR 235).
37. N. Carlini, D. Ippolito, M. Jagielski, K. Lee, F. Tramèr, C. Zhang. Quantifying memorization across neural language models. *ICLR* 2023.
38. W. Shi et al. Detecting pretraining data from large language models. *ICLR* 2024.
39. M. Abdulhai et al. LMRL Gym: Benchmarks for multi-turn reinforcement learning with language models. *ICML* 2025 (PMLR 267). (Includes Wordle.)
40. N. Golde et al. MastermindEval: A simple but scalable reasoning benchmark. ICLR 2025 Workshop on Reasoning and Planning for LLMs; arXiv:2503.05891.
41. L. Bertolazzi, D. Mazzaccara, et al. ChatGPT's information seeking strategy: Insights from the 20-questions game. *INLG* 2023.
42. V. Chvátal. Mastermind. *Combinatorica* 3(3–4):325–329, 1983. doi:10.1007/BF02579188.
43. E. Neuwirth. Some strategies for Mastermind. *Zeitschrift für Operations Research* 26:B257–B278, 1982.
44. D. Lokshtanov, B. Subercaseaux. Wordle is NP-hard. *FUN 2022*, LIPIcs 226, 19:1–19:8. doi:10.4230/LIPIcs.FUN.2022.19.
45. W. Rosenbaum. Finding a winning strategy for Wordle is NP-complete. arXiv:2204.04104, 2022.
46. M. Cunanan, M. Thielscher. On optimal strategies for Wordle and general guessing games. arXiv:2305.09111, 2023.
47. M. Short. Winning Wordle wisely. arXiv:2202.02148, 2022.
48. T. Rainforth, A. Foster, D. R. Ivanova, F. Bickford Smith. Modern Bayesian experimental design. *Statistical Science* 39(1), 2024. doi:10.1214/23-STS915.
49. D. Golovin, A. Krause, D. Ray. Near-optimal Bayesian active learning with noisy observations. *NeurIPS* 2010.
50. R. D. Nowak. The geometry of generalized binary search. *IEEE Trans. Inf. Theory* 57(12):7893–7906, 2011.

(Existence, venue, volume and year were verified for every item. Where I could not confirm full author lists or page ranges, I abbreviated with "et al." or left the pages open; complete them from the publisher record before inserting.)

---

## 6. Citation check (existing `refs.bib` entries; verified 27 Dec 2026 against dblp, publisher pages, arXiv, ACL Anthology)

| # | Key | Claimed | Verified source | Status |
|---|-----|---------|-----------------|--------|
| 1 | alvim2012gain | CSF 2012, 265–279, doi 10.1109/CSF.2012.26; "Theorem 5.1, miracle theorem" | dblp, ACM DL; "Miracle Theorem of [Alvim 2012]" named in Alvim et al. CSF 2014 (HAL); Thm 5.1 confirmed only via a secondary summary (HAL PDF behind a bot wall) | Correct; theorem number plausible, not confirmed from primary source |
| 2 | alvim2014additive | CSF 2014, 308–322 | HAL hal-00989462; uses the "Miracle Theorem" name | Correct |
| 3 | issa2020operational | IEEE TIT 66(3):1625–1657, 2020 | dblp, IEEE Xplore 8943950 | Correct (add doi 10.1109/TIT.2019.2962804) |
| 4 | issa2016operational | CISS 2016 | dblp / Issa homepage | Correct (pages missing) |
| 5 | smith2009foundations | FoSSaCS 2009, LNCS 5504, 288–302 | Springer, dblp | Correct |
| 6 | braun2009oneTry | ENTCS 249:75–91, 2009 (MFPS) | ScienceDirect, dblp | Correct |
| 7 | kopf2007adaptive | CCS 2007, 286–296 | dblp | Correct |
| 8 | espinoza2013minentropy | Inf. Comput. 226:57–75, 2013 | dblp, ScienceDirect | Correct |
| 9 | touchette2000limits | PRL 84(6):1156–1159, 2000 | APS | Correct |
| 10 | touchette2004control | Physica A 331:140–172, 2004 | INSPIRE / arXiv physics/0104007 | Correct |
| 11 | klyubin2005empowerment | CEC 2005, 128–135 | IEEE Xplore 1554676, dblp | Correct |
| 12 | tishby2011information | Perception-Action Cycle, Springer, 601–636 | Springer | Correct |
| 13 | csiszar1995 | IEEE TIT 41(1):26–34, 1995 | dblp | Correct |
| 14 | sibson1969 | Z. Wahrsch. verw. Geb. 14:149–160, 1969 | Springer PDF | Correct |
| 15 | solomonoff1978 | IEEE TIT 24(4):422–432, 1978 | dblp | Correct |
| 16 | legg2007universal | Minds & Machines 17(4), 2007 | Springer | Correct; **pages 391–444 missing** |
| 17 | conant1970good | IJSS 1(2), 1970 | Taylor & Francis | Correct; **pages 89–97 missing** |
| 18 | bertsimas2024wordle | Oper. Res. 73(3), 2025; "An Exact Solution to Wordle" | INFORMS, dblp: 73(3):1384–1394 | Correct; **pages missing**; key/year mismatch (preprint title "An Exact and Interpretable Solution to Wordle") |
| 19 | knuth1976mastermind | J. Recreational Math. 9(1):1–6, 1976 | Knuth PDF ("Vol. 9(1), 1976–77") | Correct |
| 20 | sainz2023contamination | Findings of EMNLP 2023 | ACL Anthology 2023.findings-emnlp.722 | Correct (Anthology lists the second author as "Jon Campos") |
| 21 | kagglewordle | Ó. Calvet Sisó, Kaggle "Wordle games dataset" | Kaggle page | Correct; the HF mirror used is unofficial (see M9) |
| 22 | shannon1948 | BSTJ 27(3):379–423, 623–656 | standard | Correct; the epigraph and the "semantic aspects … irrelevant" quote are accurate |
| 23 | shannon1959ratedistortion | IRE Nat. Conv. Rec. 7, Pt 4 | standard | Correct; **pages 142–163 missing** |
| 24 | goldreich1989hardcore, barak2003computational | STOC 1989; RANDOM-APPROX 2003 | standard | Correct; **pages / LNCS volume missing** |

All 24 spot-checked entries exist and are substantially correct. There is no fabricated citation. The problems are incompleteness (pages, DOIs) and one theorem-number attribution that could only be confirmed from a secondary source.

---

## 7. Strengths

1. **Exceptional candour about prior work on the core mathematics.** The "What is and is not new" paragraph and §8 are models of honest delineation. I wish more submissions did this.
2. **A clean, uniform formalism.** Defining goals as gain functions makes the goal-uniform bound transparent, and the Wordle instance makes every quantity exactly computable. The exact guess-2 ceiling (150/2315) is a nice concrete artefact.
3. **Careful empirical hygiene.** The priming ablation (and the authors' retraction of their own earlier inference), set M with evaluator-generated random secrets, the memorization probe with Clopper–Pearson certification, the request-level logs with feedback recomputation, and the per-number provenance file (`NUMBERS.md`) are all well done.
4. **The forensic use of a goal-uniform bound is a useful idea for evaluation methodology**, once it is positioned against Dilger (2023) and Oren et al. (2024). It turns "above chance" into a bits-valued lower bound that composes with known in-task information.
5. **The hidden-world engineering tasks are a genuinely valuable benchmark design.** They have a stated prior, quantized experiments, a mathematical ceiling and a reusable referee. They cleanly separate information from computation. This is the strongest candidate for a JMLR-worthy contribution in a refocused paper.
6. **Thorough formal-verification reporting.** The axioms audit, the deviations list, and the honest note that the kernel-to-implementation equivalence is tested rather than proved are all good practice.

---

*Action Editor's note to authors.* The paper I would like to see is a ≤35-page JMLR article that does three things. (i) It presents the gain-function/maximal-leakage bound and the Shtarkov identity as known background, linking them to the value of information and to performance limits in ML. (ii) It develops the "information-certified ceiling" methodology for interactive agent evaluation and contamination, including its dependence on the reference prior, compared formally with existing tests. (iii) It reports the hidden-world task suite with several models and adequate replication. It should have a descriptive title, a short abstract, the NYT/Twitter data issues resolved, and only the human-author version in circulation.
