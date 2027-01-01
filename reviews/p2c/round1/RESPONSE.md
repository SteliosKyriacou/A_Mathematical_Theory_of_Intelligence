# P2c — Response to the round-1 referee report (R1)

We thank the referee for an unusually careful report, including independent recomputations that we could check
line by line. Every point is addressed below. All new numbers come from scripts in `exp/p2x/` and are traced in
`papers/p2c_hydraulics/NUMBERS.md` (section "Round-1 revision"). New or changed files:

- `exp/p2x/p2c_r1_post.py` (new): blind design on every game's consistent set (M1); Monte Carlo Bayes design for
  every game with |C| > 1000 (M4); re-derivation of the reference agent's readings with its original seeds and its
  posterior-expected success at K = 3, 4 (M3, m9). Output `exp/p2x/out/analysis/hydraulics/p2c_r1_post.json`.
- `exp/p2x/p2c_numbers.py`: new key `rev1` (task-level tests, interaction, conditional logit, matched blind
  baseline, all-games split, reference comparisons, counts for m11, session position for m7).
- `exp/p2x/p2c_tables.py`: one s0 (0.0877) for Γ; new tables `blind.tex`, `vsref.tex`; revised `cells.tex`,
  `acq.tex`, `pooled.tex`, `behaviour.tex`.
- `exp/p2x/p2c_figs.py`: overview panel (c) now shows the matched blind baseline per cell; task figures use all
  consistent worlds and show each player's own-posterior P(success) vs speed; ξ for the loss coefficient.
- `exp/p2x/numpy_replay/` (new): offline referee replay stub, aggregation script, replay records (M5).
- `exp/p2x/out/AUDIT.md`: correction (h5aB1 used scipy.sparse).
- `papers/p2c_hydraulics/`: `main.tex`, `refs.bib`, `companions_anon.bib`, `NUMBERS.md`, tables, figures, PDFs.

## Major issues

### M1 — "near blind" compared unmatched scales; model heterogeneity
**Agreed; claim rewritten.** `p2c_r1_post.py` evaluates the blind design on every game's own consistent set (all 397
games; our numbers agree with the referee's scratch computation). New Table 6 (`tables/blind.tex`) and the cells table
column "blind, same C" report it per model and cell; overview Figure 1(c) now draws the matched baseline per cell
instead of the s0 line. Pooled A: 0.095 vs matched 0.064 (task-level Wilcoxon p = 0.019). Two groups, now stated in
abstract, §4.3 and conclusion: haiku-4-5 0.017 vs 0.047 and haiku-5-5 0.018 vs 0.057 (worse than blind, p ≤ 0.0014);
sonnet-5-6 0.050 vs 0.060 (level, p = 0.37); opus-5-6 0.206 vs 0.071 and opus-5-5 0.185 vs 0.083 (2–3×, p ≤ 5e-4).
With code 0.33–0.50 vs 0.05–0.06 (haiku-4-5 excepted). We add that the blind design succeeds on 1/20 tasks in the
true world. All posterior quantities in the paper are now on one scale (uniform on C), and §3 explains why s0
(feasibility-conditioned) is not the comparison.

### M2 — clustered pairs; interaction untested
**Done.** Every pooled claim now has task-level inference (§3 Statistics, Table 3 right half):
- B > A on all 20 tasks (sign test p = 1.9e-6; difference 0.305, task-bootstrap 95% CI 0.23–0.38); per model
  12/0, 14/0, 13/1, 13/2 tasks (Wilcoxon, Holm, p_holm ≤ 0.0084). The 4e-14 p-value is removed from the abstract; the
  game-level McNemar columns are kept only for comparison and labelled anti-conservative.
- Tier effect with code 14 up / 4 down (p = 0.0046); without code 4/4 (p = 1).
- Interaction tested directly: per-task (B tier effect − A tier effect) 14/4, Wilcoxon p = 0.0095, mean 0.26
  [0.10, 0.41]; conditional logit stratified by task (top four models, n = 320): B×K4 = 1.38 (SE 0.61, p = 0.024),
  K4 alone −0.12 (p = 0.81).
- The text notes that tiers were played by different sessions (session variance inside the tier effect) and that A
  is near its floor.

### M3 — "exceed the reference" untested; noisy reference
**Done; wording softened, proper tests added (new Table 4, `tables/vsref.tex`).**
- Realized, paired per task against the reference's deterministic outcomes (exact McNemar, Holm over B cells): no
  significant lead (opus-5-5 K=4 6/1, p = 0.125 raw, 0.5 Holm; sonnet 4/0; opus-5-6 5/5). The text now says
  "higher point estimates, … a tie or a point-estimate lead".
- Reference calibration: re-run with its original seeds (all 20 runs reproduce the recorded |C| and outcomes);
  posterior-expected success 0.47 at K=4 (exact on all 20 at the cut-off) vs realized 0.55 — the set was lucky for
  the reference; K=3 0.33 (16 exact) vs 0.25.
- Posterior-expected comparison on matched tasks (all 20, exact or MC — no selection): sonnet/opus-5-6/opus-5-5 B
  acquisition 0.58/0.57/0.58 vs reference 0.40 at K=4 and 0.42/0.39/0.39 vs 0.24 at K=3, ahead on 14–17 of 20 tasks,
  p_holm ≤ 0.015. This is what the abstract and conclusion now claim.
- The companion pilot's strategy coding is no longer cited as the mechanism; §4.2 says explicitly that this
  campaign's transcripts were not coded.

### M4 — selected exact subset; "conversion loss larger" unsupported
**Done; the claim is withdrawn.** The Bayes design is now approximated by Monte Carlo for every game with |C| > 1000
(236 games): all designs graded on 60 sampled worlds, the 40 best upgrade sets (plus the blind set and the player's
own) graded at all speeds on 600 further worlds (first 151 games) or 300 (last 85, after a host resource cap), and
the chosen design evaluated on the rest of C (held-out, unbiased for that design; a lower estimate of the Bayes
value). Mean held-out SE 0.006; in-sample exceeds held-out by 0.011 (upper bracket, reported). **Exact cut-off stated:
1000 worlds** (largest exact 987, smallest non-exact 1043; `hydraulics_post.py` default changed from 3000 to 1000 to
match). New Table 5 covers all 397 games:
- A: acquisition 0.213, conversion 0.095 (45% kept), acquisition shortfall vs the reference 0.104, conversion loss
  0.118. Per task neither loss is larger (9 vs 11 tasks, p = 0.78); at K=4 the shortfall is larger (0.17 vs 0.13,
  p = 0.18), at K=3 the conversion loss (0.11 vs 0.04, p = 0.021). Text: "A players lose at both stages; which is
  larger depends on the budget" — the old sentence is explicitly withdrawn.
- B: acquisition 0.390, conversion 0.361 (93% kept), shortfall −0.074 (B acquires more than the reference).
- Bayes/own with intervals: all A games 47 vs 21 (34/8 discordant, p < 1e-4; Wilson 0.18–0.30 vs 0.07–0.16); exact
  subset 15 vs 8 (10/3, p = 0.09).

### M5 — top cell depends on the downloaded numpy
**Partly re-executed; flagged in abstract, limitations, audit; one correction.**
- New `exp/p2x/numpy_replay/`: the affected players' own per-task drivers were re-run with the pre-installed
  interpreter and numpy 1.17.4 (user site disabled), with no network (`unshare -rn`), and every referee call answered
  offline from the revealed log (a query is answered only if it matches the recorded experiment at that position;
  submissions compared with the recorded design). Result: **37/37 experiments and 11/11 designs identical** —
  h3bB2 (sonnet-5-6, K=3) all 8 tasks it played with its final code; h5bB1 (opus-5-5, K=3) fn01–fn02 (+1 query);
  h5aB2 (opus-5-5, K=4) fn11 (+2 queries). h5bB2's decisions ran in its own C programs; its numpy analysis scripts
  print identical results under 1.17.4 (up to the last float digits). Precomputed tables were reused (stated).
- The h5bB1/h5aB2 drivers spawn 15–16 processes per call; those replays were stopped when a host resource limit
  (≤ 4 worker processes) was imposed mid-revision, so they are partial — stated in the paper and in REPLAY.json.
- **Correction found while doing this:** h5aB1 (opus-5-5, K=4, fn01–fn10, half of the 16/20 cell) used
  `scipy.sparse`, which existed only in the downloaded packages; its code cannot run in the pre-installed
  environment. The paper's earlier "no session called scipy" was wrong; fixed in §5 and `out/AUDIT.md`.
- Abstract now says the top cell is sensitive to the environment incident and untested with that player excluded;
  the conclusion qualifies 0.75–0.80; the limitation states that "opus-5-5 best with code" is untested under S2;
  §5 and limitations note that the V3 campaign reruns hydraulics in a clean per-subject sandbox. We did not spend on
  re-running opus-5-5 B sessions (a paid campaign decision for the author).
- h2aB1/h2aB2 (haiku-5-5) were not replayed (stated).

### M6 — fn17 caption wrong
**Corrected.** Bands now use all consistent worlds (no 400-world subsample). Caption: B band wider (7.8–8.0 vs
5.7–5.9 L/s). Panel (c) gains each player's own-posterior P(success) vs speed (right axis, dashed) for all three task
figures. §4.5 rewritten: A's own posterior made ω = 1.00/1.01 best (0.48/0.47) but it submitted 0.99 (0.17) —
a conversion failure; B's choice (1.01, P = 0.40) was its own best and partly fortunate. fn01/fn05 paragraphs now
quote own-posterior values (A 0.007/0.04 vs B 0.70/0.46).

## Minor issues
- **m1** One s0 = 0.0877 everywhere; Γ recomputed in `p2c_tables.py` (opus-5-5 B K=4 Γ = 3.19).
- **m2** Minor-loss coefficient renamed ξ (text, appendix caption, figure legends).
- **m3** "pre-committed five-model comparison" → "five-model comparison on a pre-committed fresh task set"; new §3
  paragraph: what was committed (set, generator, tiers; K = 4 primary per PLAN.md), what is post hoc (pooling,
  task-level tests, split, reference comparisons, behaviour, S1/S2); per-cell K=4 tests presented first.
- **m4** h2aB2's four launches now called a protocol deviation in §3.
- **m5** Cost caption: haiku-5-5 charged at the >100k tier (upper bound). Sentence added: sonnet-5-6 B at K=4 is
  cheaper than its A cell (0.039 vs 0.083 USD/task).
- **m6** Qualifier (no extended thinking; confounded) added where haiku-4-5 is ranked.
- **m7** Limitation on within-session amortization; position analysis (B 43/80 first half vs 39/80 second half),
  with the confound with task order stated.
- **m8** New limitation on hydraulic realism (single steady state, fixed-head tank, no EPS/fire flow; tank inflow
  stands in for turnover; narrow windows partly an artefact).
- **m9** Reference designed exactly at the 1000-world cut-off: 12 instead of 11 successes at K=4, 5 unchanged at K=3;
  ladder unchanged in substance (§2).
- **m10** The 6597-world random-experiment figure is flagged as from the companion's task set, not recomputed.
- **m11** Counts given (26/196 vs 4/200); behaviour table has a "both" column; text and limitation explain that
  replacing the blocked pipes is neither necessary nor sufficient.
- **m12** Anonymized build: companion P1 cited as "Companion theory manuscript (title withheld for anonymous review)"
  (`companions_anon.bib`). Repository visibility / an anonymized mirror remains an author decision.

## Related work
All suggested works were verified against Crossref (DOIs in `refs.bib`) and added: Ostfeld et al. 2012 (BWCN,
JWRPM 138(5):523–532), Kapelan, Savić & Walters 2007 (J. Hydraul. Eng. 133(8):927–936), Puust et al. 2010 (Urban
Water J. 7(1):25–45), Pérez et al. 2011 (Control Eng. Pract. 19(10):1157–1167), Vrachimis et al. 2022 (BattLeDIM,
JWRPM 148(12)), Savić & Walters 1997 (JWRPM 123(2):67–77), Dandy & Engelhardt 2001 (JWRPM 127(4):214–223), Kleiner &
Rajani 2001 (Urban Water 3(3):131–150), Babayan et al. 2005 (JWRPM 131(5):375–382), Lansey et al. 2001 (J. Hydraul.
Eng. 127(4):270–279). None had to be dropped. A new paragraph "Rehabilitation and design under uncertainty" frames
the Bayes design over C as robust/stochastic design.

## Build
`main.pdf` 24 pp. (JMLR preprint style), `main_submission.pdf` 19 pp. (anonymized TMLR); no overfull boxes or
undefined references. Top-level copy `papers/P2c_Hydraulics.pdf` updated.

