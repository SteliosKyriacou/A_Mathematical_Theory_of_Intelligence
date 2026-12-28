# Round-2 referee report — P3 "Human and Agentic Intelligence Measured in Bits of Control"
**Referee R1 (statistics, behavioural data, AI-agent evaluation). Venue: TMLR.**
Material reviewed: `papers/p3_human_vs_agent/*.tex`, `main.pdf`, `NUMBERS.md`, `VENUE.md`; `exp/p3/` (README, DATASETS, battleship code and outputs, transcripts, AUDIT); `exp/p3/wordle/same_words.py`; the Wordle outputs in `exp/out`, `exp/v2/out`; round-1 reports and `RESPONSE.md`.

**What I re-ran.**
- `analyze_ai.py --procs 14`, a full recomputation from the referee log, on a scratch copy of `exp/p3/battleship/`. It reproduces `ai_summary.json` exactly (0 differing floats).
- `exp/p3/wordle/same_words.py`. It reproduces `same_words.json`.
- My own analyses from `out/{human,ai}_{moves,games}.csv`, the referee log and the transcripts:
  - two-way (captain × board) bootstrap;
  - T/H play order in the session;
  - share of the gap and noise cost under each B session;
  - a lower bound on the human conversion loss.

The repository was not modified.

---

## 1. Summary of the submission
The paper measures humans and one LLM agent (`claude-opus-5-5`) in "bits of control", Γ = log2(s/s0), on identical instances of two games with known priors.

**Wordle.**
- Human data: NYT WordleBot 2022.
- Certificates of outside information (2.66 one-sided worst-case bits at the first guess).
- 75% of the exact guess-2 ceiling.
- On the same 40 answers, the agent needs 0.26–0.56 fewer guesses than the human sample, with no detectable difference from an information-greedy solver.

**Battleship (BattleshipQA).**
- Exact posterior by factored enumeration.
- 126 human games with free-text questions: Γ = 0.76 bits/shot.
- The agent with exact formal yes/no questions reaches 1.40–1.69.
- Channel-matching arms: no questions (N); answers correct with probability 0.925 (Q).
- Reasoning-only (A) versus code-scratchpad (B) players.
- A same-session test on symmetry-transformed boards (T) versus the published boards (H), offered as evidence against contamination.

The engineering is strong:
- The posterior is validated in several ways.
- The analysis pipeline is deterministic and reproduces exactly.
- Provenance (`NUMBERS.md`) is excellent.
- The round-1 statistical corrections for Wordle were carried over almost completely.

The main problems are in **inference and interpretation**, not in computation:
- The contamination test, as run, cannot detect what it claims to test. Its stated design (T always before H) is factually wrong.
- Condition B is the play of autonomous LLM-written programs, one session per cell, and session variance is excluded from every CI.
- The headline human-vs-agent conversion contrast compares two different estimands.
- The "channel-matched" framing claims more than the N and Q arms can support.
- The Wordle same-answer comparison is read as "conversion, not information", although the prior information differed.

## 2. Recommendation: **Major revision**
TMLR asks whether claims are supported by evidence.
- Most numbers are correct and reproducible; I found one rounding error in the abstract (Table 4).
- Several *claims built on the numbers* are not supported as worded: abstract, thesis items (iii)–(v), the Discussion and the Conclusion.
- One design description is false (Major 1).

All fixes are feasible:
- Most need re-analysis and rewording only.
- One small new data collection is strongly advised: reasoning-only players on T/F, and ≥2 more B sessions per cell.

I would support acceptance once the major issues are addressed.

---

## 3. MAJOR issues

### M1. The same-session contamination test has a false design description, and as run it cannot detect board knowledge
*Locations:*
- §5.4 "Same-session test" ("Because each published board followed its transformed copy, within-session learning would have favoured H");
- Table 8 caption ("a T game always preceded the H game of the same source board");
- abstract ("A same-session test … finds no advantage on the published boards");
- thesis (v); Discussion "Certificates";
- `ai_summary.json` `same_session_TH_test.order_note`.

**(a) The ordering claim is false.**
- Game ids are paired as t01,h01,t02,h02,…, but the H and T ids were permuted independently. For example, t01 is source B16 while h01 is source B03.
- I reconstructed tB1's play order from `data/ai_games.jsonl` and `secrets/boards.json`. The T copy precedes the H copy for only **9 of 18** source boards.
- Examples: B03 is h01 (position 1) and t09 (position 16); B07 is h03 (5) and t15 (28).
- So the argument "within-session learning would have favoured H" is invalid. The design is in effect counterbalanced, which is fine, but the text must say so.
- I checked order directly:
  - per-board shots, second-played minus first-played copy: −0.44, exact sign-flip p = 0.62;
  - board fixed-effects regression of shots on set and session position: H effect +1.03 shots, position slope −0.03 shots per game.
- Order does not explain the null, but the stated reasoning must be replaced.

**(b) The test has essentially no power against the hypothesis it is said to address.**
- The transcript shows that tB1 wrote an enumerator (`enum.c`, `play.py`). It tuned it on simulated boards (`sim.py`, `batch.sh`), then ran games t02…h18 unattended in one background job (`runall.py`: `for g in games: play.real_game(g,0,2)`).
- The policy that played the H boards is a deterministic program that reads only the referee state. Whatever the model remembers about the public boards cannot reach the moves unless it is coded in.
- That 7/18 boards have *identical* shot counts on T and H is the signature of a symmetric deterministic solver. The remaining differences come from symmetry-breaking ties.
- b1, b2, qB1 and nB1 were likewise batch-driven (`for g in h03 … h18; do python3 play.py $g; done`, etc.).
- The players for whom recognition could matter are the reasoning-only players a1–a3. Their H results (Γ = 1.50, ratio 1.97 to humans) drive the headline "about twice the humans' control". They **never played T or F**.
- *Fixes:*
  1. Correct the ordering statement everywhere and report the counterbalance and my order analysis.
  2. Re-describe the T/H test as a check that *the program written by the agent* is invariant under symmetry, not as a contamination test of the model.
  3. For the A arm, the only available evidence is the residual against the exact posterior. A/H residual is 0.029 (board-bootstrap CI −0.04 to 0.10), against 0.02–0.06 for reference agents on the same boards. Report this as the contamination evidence for A, with its limits: the board-luck null is shifted on fixed boards.
  4. Preferably, run 2–3 reasoning-only players on T (and F) in the same session as H, with the order counterbalanced and recorded.
  5. Remove "finds no advantage on the published boards" from the abstract or qualify it ("for a scripted scratchpad player").

### M2. Condition B is autonomous program play with one session per cell; session variance is absent from every CI, and B-based quantitative claims depend on which session is used
*Locations:* §5.2 "Subjects and conditions"; §5.3 "Reasoning only versus scratchpad", "Matched channels"; abstract ("about half of the unmatched gap"); thesis (iii)–(iv); Table 5 and 7 CIs.

- All B players wrote programs and ran them in batch (nB1: 18 games in about 1 minute; tB1: 35 games in one background job). b2 and tB1 tuned hyper-parameters on boards from their own simulated generator.
- So "AI-B" quantities, including "converting with almost no loss" (≤0.012), are properties of **one program per session**. The paper's wording ("the agent … converts what it knows almost losslessly") attributes them to the model's in-context reasoning.
- The paper itself documents that **session-to-session variation of the same condition on the same boards is 0.30 bits/shot** (b1 vs tB1; paired CI 0.17–0.44 in my recomputation). That implies a between-session SD of about 0.2 bits.
- Every CI resamples boards only. For B cells with n_sessions = 1, the session component is entirely missing. For A cells, player and board are confounded (each player saw a disjoint board subset).
- Consequences I verified (board bootstrap, B = 10,000):
  - Noise cost for B is reported as 0.47 [0.22, 0.70] using b1 as the exact-question baseline. With tB1, the other B session on the same H boards, it is **0.17 [−0.06, 0.39]**.
  - Share of the exact-question gap removed by matching answer accuracy:
    - A: 0.55 [0.26, 0.84];
    - B with b1: 0.50 [0.29, 0.72];
    - B with tB1: **0.27 [−0.10, 0.60]**.
  - So "about half" holds for one of two B sessions, and its CI is wide even for A.
- *Fixes:*
  1. State plainly in §5.2 and the abstract that B play was executed by agent-written programs.
  2. Report the session as the unit for B. Either add ≥2 further B sessions per cell (H, N, Q), or inflate B CIs with a session variance component (e.g. SD ≈ 0.2 from b1/tB1) and say which conclusions survive.
  3. Report both B baselines (b1 and tB1) for every B contrast.
  4. Give CIs for the "share of the gap" claims, or remove "about half".

### M3. The headline human-vs-agent conversion contrast compares different estimands
*Locations:* abstract ("converting with almost no loss"); thesis (ii); §5.3 "Humans", "Exact questions"; Discussion ("humans lost 0.59 bits per shot at conversion"); Table 5 "conv. loss".

- For humans, the conversion loss −0.586 is log2(s_pred/s_conv) under the **shot-only (board) posterior**. Their question answers cannot enter.
- Human shots aimed at tiles that an answer made likely, but that the board posterior rates low, are counted as *conversion loss*. In truth those are acquisition paid off.
- For the agent the loss uses p^full, which includes the answers.
- The paper acknowledges this direction of bias for Γ_shots ("biased downward because their shots were partly steered by answers") but not for the conversion loss, which is the more prominent claim.
- A bound is available:
  - For any likelihood model of the answers, E max p_full ≥ E max p_board. So s_conv^full ≥ s_conv^board = 0.543.
  - With s_pred^full ≈ s·2^(−luck), where s = 0.434 and the greedy luck is 0.037, the human conversion loss relative to their full experience is at most log2(0.434·2^−0.037/0.543) ≈ **−0.36**, i.e. at least 0.32–0.36 bits/shot in magnitude.
  - The true value could be larger, but it is not the 0.59 estimand.
- *Fix:* Report the human conversion loss as a bound ("at least ≈0.32 bits/shot relative to any posterior that includes their answers; 0.59 relative to the shot-only posterior"). Make the comparison with the agent's ≤0.012 on that basis.
- Related: the Discussion says the agent "acquired about twice as much decision-relevant information through questions". Human question information is never measured here. Yet Grand et al. report a human **mean EIG of 0.351 bits/question** (noise model ε = 0.1, max 0.531; `raw/grand2025.txt` l.560–572). Their gold programs would allow you to compute it under your posterior and the 0.075 noise. Use it, or drop the "twice" claim.

### M4. The "channel-matched" framing overreaches (N is not matched; Q is matched only on one dimension)
*Locations:*
- abstract ("When the channel is matched, the gap shrinks: without questions the agent … is indistinguishable … from the humans with questions");
- thesis (iii);
- §5.3 ("matching the answer accuracy removes about half of the gap, and removing questions removes all of it");
- Discussion "How much of the gap is the channel" ("The remaining gap is therefore an upper bound on what better inference alone explains");
- Conclusion ("all of it when questions are removed").

**N arm.**
- Set N removes questions from the *agent only*; the humans still had questions. This is a handicap, not a match.
- "Removing questions removes all of the gap" says only that a question-less agent ≈ humans with questions.
- On the only available like-for-like proxy, the humans' Γ_shots (0.50), the agent leads by 0.24–0.29. The paper calls that proxy biased downward but does not bound the bias.
- The board-luck-adjusted proxy in `ai_summary.json` (0.535) should be reported.

**Q arm.**
- The 92.5% figure is Spotter accuracy on 931 *gold* questions retained after removing every question with inter-annotator disagreement (Grand et al. App. A.3). That set is 90% of the 1,033 questions, and the vague and ambiguous items are excluded. The effective noise of the human channel over all questions is therefore higher than 7.5%.
- Noise in Q is i.i.d. per question index, so repeated questions average it out; qB1 used this. A human Spotter who misreads a question will usually misread its repeat.
- **Question volume is not purely skill.** Human captains were told their bonus was "contingent on asking thoughtful questions" and that "low-effort" behaviour forfeits it. They also had a per-move time limit, whose value the paper should state. The agent had neither.
- **Question form is not one-directional.** The referee's three formal forms allow arbitrary tile sets (favouring the agent). Free text allows arbitrary predicates (adjacency, conjunctions), which the referee does not.
- Hence the claim that the residual Q gap is an "upper bound on what better inference alone explains" needs an argument, or should be dropped.

**"Indistinguishable."**
- This claim rests on non-significance: CIs within ±0.17, which is ±22% of human Γ, and wider under correct clustering (M6). No equivalence test is given.

**Fixes:**
- Rename N as "agent without questions vs humans with questions".
- Report the luck-adjusted human shots proxy.
- State the gold-set filtering and the instruction and time asymmetries.
- Give equivalence tests (TOST with a stated margin) or say "no detectable difference; differences beyond ±0.2 bits excluded".
- Rewrite the abstract and Conclusion sentences listed above.

### M5. The Wordle same-answer comparison is read as "conversion, not information", but prior information differed, and the CI is conditional
*Locations:* §4.4 ("it shows a difference in efficiency at converting feedback into the answer, not in information available, since both received the same channel"); abstract; thesis (ii); Table 4.

**The feedback channel was the same, but the prior was not:**
- The wave-1 agent was told that answers come from the original 2021–22 list.
- Its probe recalled 6/40 of these exact answers by date.
- Its set-level knowledge (the 2315-word list, or the set of 2022 answers) is explicitly not quantified (§4.3).
- Humans in 2022 mostly did not know the list.
- In this paper's own framework, knowing a narrower prior is information: s0 depends on π. The O arm still shows −0.26, but O does not remove list knowledge from memory.

**Composition differs:**
- 20% of the human plays were hard mode.
- The human mean includes the ≈0.3% of plays with outside knowledge.
- Time and incentives differ.

**Inference:**
- `same_words.py` resamples instances only. The docstring says it also resamples words "inside", but the code does not.
- The 40 human per-word means are treated as fixed. That is fine given about 93k plays per word, but the inference is then conditional on these 40 words.
- *Fixes:*
  1. Replace "not in information available" with a statement that the feedback channel is identical but the prior information (list knowledge, memorized answers) is not, so the difference mixes conversion with prior.
  2. Report the human mean separately for normal and hard mode.
  3. Correct the docstring or add the word resampling (two-stage bootstrap) and report both.
  4. Add a sensitivity check: the solver with the 2315-list prior versus the allowed-word prior on the same 40 words, which bounds the value of list knowledge.

### M6. Clustering, equivalence and multiplicity in the Battleship comparisons
*Locations:* §3 "Statistics"; Tables 5, 7; Fig. 1.

**Clustering.**
- Human games are crossed: 42 captains × 18 boards, 3 games per captain, 7 per board.
- Human-only CIs cluster by captain. Human-vs-agent CIs resample boards only, treating human per-board totals as fixed apart from board resampling and ignoring the captain crossing.
- I ran a two-way (captain × board, product-weight) bootstrap.
  - Human Γ CI: [0.62, 0.89], against [0.67, 0.86] by captain and [0.70, 0.83] by board.
  - Agent − human, board-only versus board+captain:

| contrast | board-only | board + captain |
|---|---|---|
| A/N | [−0.16, 0.14] | [−0.20, 0.18] |
| B/N | [−0.09, 0.14] | [−0.14, 0.19] |
| A/Q | [0.11, 0.54] | [0.09, 0.58] |
| B/Q | [0.26, 0.70] | [0.22, 0.73] |
| tB1/H | [0.53, 0.74] | [0.48, 0.79] |

- The conclusions survive, but the reported CIs are about 20–40% too narrow, which directly affects the "indistinguishable" claims (M4).

**Other points.**
- Captain identity is itself a proxy (pair and role parity; App. C.1). Say so in §3.
- `condition_differences` uses *independent* bootstraps for groups that share the same 18 source boards (e.g. A/H vs A/Q, b1 vs tB1). Paired bootstraps are more efficient and more appropriate; the current approach is conservative and inconsistent with Table 7.
- About 30 Battleship contrasts are reported (Table 7, 11 condition differences, 6 T/H quantities) with no multiplicity control. All are post hoc.
- *Fixes:* Use a two-way bootstrap for every human quantity and human–agent contrast. Use paired board bootstraps for same-board condition contrasts. Label the families and give Holm-adjusted p-values, or label everything exploratory.

---

## 4. MINOR issues

1. **Reference agents are unstable, and the "easier boards" claim contradicts the numbers given.**
   - App. C.4 and the Discussion say "the human boards are somewhat easier than average for question-free play". The evidence offered is 43.8% (H, exact engine, pooled) against 45.3% (population). That is the *opposite* direction.
   - The 45.3% is `ref_summary.json` "precision", which comes from the older IS engine and appears to be a per-game mean. The old engine's per-game value on H is 0.481 (Γ 0.876), while the paper's exact-engine pooled value is 0.438 (Γ 0.79).
   - The same policy on the same boards thus differs by about 0.09 bits across engine, tie-breaking and estimand, which is comparable to several reported effects. ε_ref for N (0.94/0.99) depends on it.
   - Fix: rerun the population greedy with the exact engine and pooled estimand, use more seeds (5 is few given the documented tie divergence), and report seed SDs for every reference.
2. **Rounding:** the one-sided WordleBot bound is 2.6545 bits (`v2_forensics_r1.json` `bits_percentile_lower95`), which rounds to **2.65**, not 2.66 (abstract, §1 (v), §4.2, Discussion, NUMBERS.md). The same value appears in round-1 RESPONSE.
3. **"Holm p ≥ 0.19"** (abstract source, §4.3 Results): 0.19 is the Holm p of the *O-vs-wave-1* contrast. The smallest Holm-adjusted agent-vs-solver p is 0.38 (R). Reword as "agent-vs-solver contrasts: Holm p ≥ 0.38".
4. **"Ratios of sums, which are unbiased under the stop-at-last-hit rule"** (§3): pooled ratios are consistent, not unbiased. They also target a different estimand (shot-weighted) from per-game means: humans 0.761 pooled vs 0.807 per game (`human_report.md`). State the estimand. Note also that for won games s = (total ship tiles)/shots, so Γ for the agent groups (all won) is a monotone transform of shots-to-win. Say so; it aids interpretation.
5. **Blind baseline:** s0 = max prior marginal is used for every shot. A blind player who knows its own past shot locations has a per-shot blind value ≤ s0 at later shots, so Γ is conservative. Add one sentence.
6. **Parallel shot requests** (58 turns, A players) are scored with a posterior that overstates what the player knew. Report A metrics with those shots excluded, or rescored using the posterior before the earlier shot in the batch.
7. **"Questions were worth roughly 0.2 bits per shot"** (§5.3 Humans) subtracts the greedy reference's luck (0.037) from the human residual. Other references show 0.02–0.06 on H. Give a range and a paired CI.
8. **Stale companion outputs:** `exp/p3/README.md` §3 and `out/human_report.md` still show Bayes-greedy Γ 0.876, residual null +0.109, ε_conv 0.70 and residual 0.312 (trial-level), which conflict with the paper. Mark them as legacy (IS engine / trial-level) or regenerate them. NUMBERS.md cites `human_report.md` for F1 and questions, which are fine.
9. **Human time limit:** state its value and how the 18 timed-out moves enter s (as shots? as misses?).
10. **Human bonus instruction:** quote the "fewer moves" and "thoughtful questions" instructions in §5.1. They bear on the question-volume comparison (M4).
11. **ε_conv certificate paragraph** (§5.4): you rightly note that the board bootstrap is not a valid test of ε_conv ≤ 1 on fixed boards. Then do not call b1's CI "1.01–1.10" evidence either way. Present the comparison with the references descriptively only.
12. **Table 5 / Fig. 1:** CI clustering differs between humans (captain) and agents (board) in the same table. After M6, use a single scheme, or footnote the difference in Table 5 as well.
13. **"Extracting about 1.00 bit per question"** (abstract): realized bits ≈ 1 is guaranteed for any question whose answer is ≈50/50 under the posterior. The expected bits (0.97–1.00) is the informative figure. Lead with that.
14. **Abstract length and hedging:** the final sentence ("All AI results concern one model, 18 boards and small numbers of instances") should also say "one to three sessions per condition", given M2.
15. **Multiplicity of the T/H table:** six correlated p-values, no adjustment. Label the table descriptive.
16. **Round-1 carry-over:** the following were carried into P3 correctly:
    - outcome-inclusive (not "unbiased") wording;
    - one-sided and distribution-free certificates;
    - the median-day claim withdrawn;
    - MCM rounding interval and matched-rounding 1.55×;
    - two-factor priming disclosed;
    - instance-level Holm and TOST;
    - model, version and sampling specified;
    - probe scoped to one transcript;
    - hard/normal heterogeneity;
    - "in expectation over a uniform answer".

    Still open from round 1, and acknowledged:
    - ≥10 instances per Wordle set;
    - a one-factor priming rerun;
    - a set-membership probe;
    - sandboxing.

    The set-membership probe is now directly relevant to M5.

---

## 5. Spot-check table (paper vs. re-computed or source output)

| # | Paper claim (location) | Source / recomputation | Match |
|---|---|---|---|
| 1 | Humans Γ 0.76 [0.67, 0.86] (abstract, Table 5) | ai_summary Human pooled 0.761 [0.666, 0.856]; my recomputation 0.7610 | ✓ |
| 2 | s 0.434, s0 0.256 | 0.4340 / 0.256 | ✓ |
| 3 | Human conversion loss 0.59 [0.45, 0.73] | −0.586 [−0.731, −0.448] | ✓ (estimand issue: M3) |
| 4 | Human residual 0.26 [0.20, 0.32]; greedy 0.04 | 0.263 [0.200, 0.324]; 0.037 | ✓ |
| 5 | Acquisition 0.68; 29% at argmax; win 0.71; misses 15.6; 0.39 of ceiling | 0.677; 0.288; 0.706; 15.59; 0.387 | ✓ |
| 6 | AI-A/H 1.50 [1.39, 1.63] | 1.499 [1.39, 1.63] | ✓ |
| 7 | b1 1.69, tB1 H 1.40, tB1 T 1.47, b2 1.49 | 1.692, 1.397, 1.470, 1.487 | ✓ |
| 8 | N 0.74 / 0.78; ε_ref 0.94 / 0.99; greedy 0.79 | 0.742 / 0.785; 0.940 / 0.994; 0.790 | ✓ |
| 9 | Q 1.09 / 1.23; ε_ref 0.86 / 0.96; ref 1.27 | 1.091 / 1.227; 0.858 / 0.964; 1.272 | ✓ |
| 10 | Expected bits/q (Q) 0.56 / 0.54; qB1 single-tile 75% | 0.563 / 0.535; 0.748 | ✓ |
| 11 | Q lead 0.33 [0.12, 0.54], 0.47 [0.25, 0.70] | 0.330 [0.12, 0.54], 0.466 [0.25, 0.70] | ✓ (CI too narrow: M6) |
| 12 | Exact-q gaps 0.74, 0.93, 0.64; T 0.71; ratio 1.84–2.22 | 0.738, 0.931, 0.636, 0.709; 1.84–2.22 | ✓ |
| 13 | Noise cost 0.41 [0.19, 0.63] (A), 0.47 [0.22, 0.70] (B) | 0.408 [0.19, 0.63]; 0.466 [0.22, 0.70] | ✓ (B uses b1 only; with tB1: 0.17 [−0.06, 0.39]) |
| 14 | B−A: H +0.19 [0.02, 0.38]; tB1−A −0.10 [−0.26, 0.05]; N +0.04; Q +0.14 | 0.193 [0.02, 0.38]; −0.102 [−0.26, 0.05]; 0.043; 0.135 | ✓ |
| 15 | Γq B−A in Q 0.15 [0.04, 0.27] | 0.150 [0.04, 0.27] | ✓ |
| 16 | Same-session: −0.073 [−0.174, 0.019], p 0.13; shots 334 vs 316; sign-flip 0.22; residual −0.051 / 0.010 | identical | ✓ numbers; **✗ design description** ("T always first": actually 9/18) |
| 17 | b1−b2 0.21 [0.04, 0.38]; b1 residual 0.09 [0.02, 0.16]; b1−tB1 0.30 [0.14, 0.47]; tB1(T)−b2 −0.02 | 0.206 [0.04, 0.38]; 0.090 [0.02, 0.16] (mine); 0.296 [0.14, 0.47]; −0.017 | ✓ |
| 18 | ε_conv b1 1.055; qa_exact H 1.048 [1.02, 1.08]; F refs 1.00 | 1.055; 1.048 [1.020, 1.080]; 1.001 | ✓ |
| 19 | Per-player range 0.70–1.57 | nA2/N 0.697, a3/H 1.566 | ✓ |
| 20 | IS 12% human / 9% agent (402/3470; 305/3394) | posterior_methods | ✓ |
| 21 | 126 games, 89 won, 3,470 shots, 1,033 questions, 21/21 | parse_report.json | ✓ |
| 22 | F1 0.612, questions 8.198 | human_report.md | ✓ |
| 23 | Audit: 58 parallel turns (9+6+7+7+3+2+22+1+1) | AUDIT.md / Table 11 | ✓ |
| 24 | Wordle same-40: −0.56 [−0.71, −0.40], −0.26 [−0.43, −0.10]; 33/40, 27/40; post-launch −0.52 / −0.24 | re-run same_words.py: −0.562 [−0.714, −0.402], −0.262 [−0.428, −0.097]; 33/7, 27/13; −0.518 / −0.242 | ✓ |
| 25 | Humans on 40: s2 0.063, s3 0.373, mean 3.937, Γ1 7.19, Γ2 9.75 | 0.0630, 0.3731, 3.937, 7.19, 9.75 | ✓ |
| 26 | WordleBot one-sided bound **2.66** bits | bits_percentile_lower95 = 2.6545 | **✗ (2.65)** |
| 27 | Bootstrap-t 2.68; distribution-free 1.61; point 3.05; MCM ×1.55 [1.10, 1.91] | 2.679; 1.609; 3.052; 1.55 [1.10, 1.91] | ✓ |
| 28 | s2 4.89% [4.30, 5.53]; 75%; net 0.0457 | 0.04888 [0.0430, 0.0554]; 0.754; 0.04573 | ✓ |
| 29 | Probe CP 0.0674 → 7.29 bits | scipy beta.ppf(0.05, 6, 35) = 0.06740; log2(·2315) = 7.286 | ✓ |
| 30 | "Holm p ≥ 0.19" for agent-vs-solver | holm_instance_level: wave1 0.56, O 0.56, R 0.38, M 0.87; 0.19 = O_vs_wave1 | ~ (wording: m3) |
| 31 | Greedy 45.3% population vs 43.8% H ⇒ "H boards easier" | ref_summary (old IS engine, per-game): 0.453 pop, 0.481 H; exact pooled H 0.438 | ✗ (inference unsupported: m1) |

In total, 31 checks covered about 70 individual numbers: 1 numeric mismatch (rounding), 1 false design description, 2 unsupported inferences or wordings. Every Battleship number in Tables 5–8 and 10 is reproduced exactly by a full re-run.

---

## 6. Strengths
- **The exact posterior is valid and well validated.** It uses the factored enumeration with the generator's sequential prior. It is checked against independent prior marginals (1e−15), against explicit enumeration on 38 states (5e−14), and against the chain-rule identity on every won exact-answer game. The generator was reproduced on 18/18 boards. Importance sampling is used only above an ESS threshold. This is a solid basis for per-decision accounting.
- **Reproducibility is exemplary.** A full re-run of `analyze_ai.py` reproduced `ai_summary.json` bit-for-bit. `NUMBERS.md` maps every number to a source. Transcripts and the audit are deposited. Answer keys are published once the study was complete.
- **The decomposition Γ = Γ_shots + Γ_q + residual is a genuinely useful instrument.** For agents with formal questions it gives exact, interpretable acquisition and conversion terms. The residual is a principled zero-mean test for players without outside information.
- **The human data treatment is careful:** outcome-inclusive data, full replay with 0 mismatches, design-matrix check, pooled estimands that respect optional stopping.
- **The channel-manipulation design (N/Q/H/T/F) is the right idea.** With the fixes above it would be a model for human–agent comparisons.
- **The Wordle forensic statistics are a clear improvement over the combined paper:** one-sided and distribution-free certificates, matched-rounding comparison, honest scoping of the probe.
- **Limitations are largely candid**, including session variability, myopic references, instruction-only enforcement and shared-developer conflicts. The problems above concern claims that go further than the paper's own limitations section allows.
