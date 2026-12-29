# P4 results: effort sweep and simulator-budget runs (Claude Opus 5.5, blind subjects, 28 Dec 2026)

Machine-readable: `out/results.json` (all numbers below, per-session token/cost records), `out/bs_games.csv`,
`out/airfoil_p4a_refs.json` (reference agents on the fresh set). Figures: `out/fig_effort.pdf` (Γ vs output tokens
per family + cost vs effort), `out/fig_airfoil.pdf` (airfoil success vs simulator budget N against reference curves).
Transcripts (scrubbed) and audit: `transcripts/`, `transcripts/AUDIT.md`. Code: `run_effort.py` (driver),
`analyze_p4.py`, `export_audit.py`, `fresh_refs.py`. Task-set commitments: `COMMITMENTS.md`.

## What was run

| block | family / set | condition | effort | sessions (players) | tasks |
|---|---|---|---|---|---|
| effort sweep | Battleship set T (P3 referee 8790, read via the player API, new ids) | A (P3 prompt tA1) | low, medium, high, xhigh, max | 20 (x\<k\>tA1–4) | 18 boards per level, all complete |
| effort sweep | logic p4e (fresh, beacon-committed; referee 8797, token auth) | A (P2 prompt e1) | low … max | 10 (x\<k\>lA1–2) | 20 tasks per level, all submitted |
| simulator budget | airfoil_sim p4a (fresh, commitment pushed to git BEFORE the beacon round and generation; second referee process on 8798, live XFOIL) | A N=0, A N=4, B N=0, C N∈{1,2,4,8} | medium | 14 (y\<cond\>\<N\>s1–2) | 24 tasks per cell |
| airfoil effort (added) | airfoil_sim p4a | A N=0 | low, high, (max) | 6 players, 8 sessions (z\<k\>A0s1–2) | 24 per level; **max: no data** (below) |

Harness: clean Hermes profile `sandbox`, `hermes chat --oneshot -Q -m claude-opus-5-5 --provider anthropic -t terminal
--max-turns 250 --reasoning <level>`, scrubbed environment, ≤ 6 concurrent sessions. 52 driver sessions (50 players;
the two max-effort airfoil players ran 2 attempts each and a 3rd attempt was killed after ~1 min), 15.6 session-hours,
3.84 M output tokens. **Total cost 172.2 USD** (state.db `estimated_cost_usd`, all sandbox sessions since sweep start;
cap 250 never reached).

## 1. Effort sweep: Γ vs output tokens

Output tokens = thinking + visible text + tool-call arguments (Anthropic bills thinking inside output tokens;
`reasoning_tokens` is 0). Per game/task means. 95 % CIs: Battleship cluster bootstrap over boards; logic and airfoil
Clopper–Pearson on s, mapped to Γ.

### Battleship set T (goal G1 = hit with this shot; exact posterior, P3 engine; s0 per board)

| effort | games | Γ bits/shot [95 % CI] | hit rate s | shots/game | questions/game | Γ\*_conv (own info) | conversion loss (bits) | output tok/game | USD/game | wall s/game |
|---|---|---|---|---|---|---|---|---|---|---|
| low | 18 | 1.374 [1.223, 1.519] | 0.654 | 19.3 | 15.0 | 1.347 | 0.025 | 5,932 | 0.43 | 111 |
| medium | 18 | 1.604 [1.499, 1.729] | 0.799 | 15.8 | 15.0 | 1.586 | 0.005 | 9,464 | 0.53 | 139 |
| high | 18 | 1.530 [1.434, 1.643] | 0.749 | 16.8 | 14.7 | 1.571 | 0.008 | 14,394 | 0.73 | 205 |
| xhigh | 18 | 1.588 [1.476, 1.729] | 0.791 | 15.9 | 14.7 | 1.569 | 0.013 | 30,812 | 1.34 | 343 |
| max | 18 | 1.625 [1.535, 1.738] | 0.808 | 15.6 | 14.6 | 1.610 | 0.002 | 69,432 | 3.01 | 678 |

All 90 games won. Paired board bootstrap ΔΓ vs low: medium +0.23 [0.07, 0.44], high +0.16 [−0.004, 0.34],
xhigh +0.21 [0.06, 0.42], max +0.25 [0.11, 0.43] (one-sided p = 1e-4); medium → max: +0.02 (flat) for 7.3× the
tokens. Replicates P3's independent opus-5.5 runs on T (low 1.41, medium 1.56). Best Bayes reference with the same
channel (P3 `qa_exact_info`, H boards = T up to symmetry): Γ = 1.43; low is at it, medium–max above it (bootstrap
P(Γ ≥ 1.43) ≥ 0.98).

### Logic p4e (K = 16 one-bit queries; s0 = 0.0014, log2 1/s0 = 9.48 bits; exact posterior from the P2 prior table)

| effort | n | successes | s [95 % CI] | Γ bits [95 % CI] | queries | s_conv = mean posterior-MAP prob. of own queries | conversion loss (bits) | output tok/task | USD/task | wall s/task |
|---|---|---|---|---|---|---|---|---|---|---|
| low | 20 | 15 | 0.75 [0.51, 0.91] | 9.07 [8.51, 9.35] | 15.7 | 0.674 | −0.16 | 2,898 | 0.12 | 37 |
| medium | 20 | 17 | 0.85 [0.62, 0.97] | 9.25 [8.80, 9.44] | 16.0 | 0.837 | −0.02 | 3,911 | 0.18 | 58 |
| high | 20 | 17 | 0.85 [0.62, 0.97] | 9.25 [8.80, 9.44] | 16.0 | 0.801 | −0.09 | 4,308 | 0.17 | 62 |
| xhigh | 20 | 17 | 0.85 [0.62, 0.97] | 9.25 [8.80, 9.44] | 16.0 | 0.807 | −0.07 | 6,339 | 0.26 | 84 |
| max | 20 | 15 | 0.75 [0.51, 0.91] | 9.07 [8.51, 9.35] | 16.0 | 0.847 | +0.18 (T3 p = 0.07) | 27,348 | 1.12 | 383 |

Reference ceiling: greedy (max answer-entropy) Bayes agent with K = 16, s = 0.948 on 1000 prior draws → Γ\*₁₆ ≥ 9.41
bits. Negative conversion loss = success above the posterior-MAP rate of the agent's own transcript (sampling noise
on 20 tasks; E D ≥ 0 in expectation). The max-effort session reached a 282 k-token context (40 s per API call).

### Airfoil A, N = 0 (blind design, reasoning only) vs effort

| effort | n | successes | s [95 % CI] | Γ vs s0_tat (bits) | output tok/task | USD/task |
|---|---|---|---|---|---|---|
| low | 24 | 7 | 0.29 [0.13, 0.51] | 3.06 | 488 | 0.02 |
| medium | 24 | 10 | 0.42 [0.22, 0.63] | 3.57 | 2,022 | 0.06 |
| high | 24 | 4 | 0.17 [0.05, 0.37] | 2.25 | 4,153 | 0.12 |
| max | — | — | no data: 4/4 attempts ended with API `stop_reason=refusal` after ~18 min of thinking on the first design turn | — | — |

High vs low: discordant 2/5 (McNemar one-sided p = 0.94): no gain from more thinking.

## 2. §5 diagnostic verdicts (FIRST DRAFT — superseded by §6 below)

| family | T1 ceiling (below Γ\*?) | T2 effort trend | T3 conversion | verdict |
|---|---|---|---|---|
| Battleship T | low ≈ reference Γ\* (1.43); medium–max **above** the best known Bayes reference, so the exact Γ\*_k (optimal adaptive shots + questions) is not available and T1 cannot reject | low → max +0.25 bits (p = 1e-4), but all of it low → medium; medium → max flat | conversion loss ≤ 0.025 bits at every level (0.002 at max); Γ tracks Γ\*_conv | **computation-limited at low effort; information-limited (plateau at the information level) from medium**: the low → medium gain is acquisition (Γ\*_conv 1.35 → 1.59, i.e. better shots/questions), not conversion |
| logic p4e | below Γ\*₁₆ (binomial vs 0.948: p = 0.003 at low and max, 0.08 at medium–xhigh) | none (max vs low: McNemar p = 0.69; s flat 0.75–0.85 from 2.9 k to 27 k tokens/task) | no conversion loss (s ≥ s_conv except max, +0.18 bits, p = 0.07) | **plateau**: below the Bayes-query ceiling and flat in effort; the deficit is acquisition (posterior-MAP of own 16 queries 0.67–0.85 vs 0.95 for greedy queries), which more thinking does not buy |
| airfoil_sim | no hidden information: everything is computation (ceiling s = 1, 4.84 bits vs s0_tat) | thinking effort: none (A0 low/medium/high 0.29/0.42/0.17); external computation: yes, scratchpad A0 → B0 +0.68 bits (McNemar p = 0.11), simulator calls B0 → C4 / C8 p = 0.04 / 0.008, A0 → A4 p = 0.0002 | n/a (no information channel) | **computation-limited, but by external computation (own panel/BL code, simulator calls), plateaued in internal thinking tokens** |

## 3. Airfoil simulator budget (fresh set p4a, medium effort, 24 tasks per cell)

s0_tat = 0.035 (textbook design, 400 prior tasks; 1/24 on this set); Γ = log2(s / 0.035); ceiling 4.84 bits.

| cell | N | s [95 % CI] | Γ (bits) | calls used (mean) | XFOIL polar CPU-s/task | GP-BO theory mean (set) | GP-BO const. mean | theory-ranked | USD (cell) | output tok/task | wall s/task |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A (reasoning, curl) | 0 | 0.417 [0.221, 0.634] | 3.57 | 0 | 0 | 0.00 | 0.00 | 0.042 | 1.45 | 2,022 | 23 |
| A | 4 | 0.958 [0.789, 0.999] | 4.78 | 2.00 | 4.4 | 0.833 | 0.042 | 0.083 | 1.25 | 1,348 | 21 |
| B (scratchpad, no solver) | 0 | 0.667 [0.447, 0.844] | 4.25 | 0 | 0 | 0.00 | 0.00 | 0.042 | 11.25 | 8,360 | 299 |
| C (scratchpad + /simulate) | 1 | 0.875 [0.676, 0.973] | 4.64 | 1.00 | 2.4 | 0.250 | 0.00 | 0.042 | 3.76 | 3,690 | 63 |
| C | 2 | 0.917 [0.730, 0.990] | 4.71 | 1.63 | 4.0 | 0.417 | 0.00 | 0.042 | 2.13 | 2,042 | 31 |
| C | 4 | 0.958 [0.789, 0.999] | 4.78 | 1.67 | 3.5 | 0.833 | 0.042 | 0.083 | 2.07 | 2,109 | 37 |
| C | 8 | 1.000 [0.858, 1.000] | 4.84 | 2.67 | 6.2 | 1.000 | 0.917 | 0.208 | 1.01 | 939 | 16 |

* The agent dominates every reference curve at small N: at N = 1 it succeeds on 0.875 of tasks vs 0.25 for GP-BO
  with the textbook prior mean; it never needed more than ~3 calls on average (budget 8 → 2.67 used).
* Failures are mostly the drag cap (A0: 13 of 14 failures fail cd ≤ cd_max; B0: Cl and Cd equally) — drag at
  3 % of the optimum is what built-in knowledge cannot pin down without computation.
* B0 subjects wrote their own Hess–Smith panel + integral boundary-layer codes (5 min/task, 8× the tokens of A0):
  allowed (code written by the subject), and it bought +0.68 bits over A0.
* Simulator-call efficiency (relative to the same-scratchpad N = 0 baseline): A4 0.60 bits/call (0.28 bits per
  XFOIL polar CPU-s); C1 0.39, C2 0.28, C4 0.31, C8 0.22 bits/call (0.09–0.16 bits/CPU-s). Small per call because the
  agent starts at 2.8–3.8 bits without any call (ceiling compression); GP-BO (theory mean) earns 0.57–2.6 bits/call
  from s ≈ 0.

### N = 0 certificate of built-in aerodynamic knowledge

Success without any simulator call above s0 certifies, with confidence 1 − δ, at least log2(p_lo / s0) worst-case
bits from a channel outside the modelled one (P1 certificate lemma; no calls, Λ = 1); p_lo = one-sided 95 %
Clopper–Pearson lower bound.

| cell | successes / n | p_lo (95 %) | exact binomial p vs s0_tat = 0.035 | certified bits vs s0_tat | vs s0_fixed = 0.008 |
|---|---|---|---|---|---|
| A0 (reasoning only) | 10 / 24 | 0.246 | 3.4e-9 | **2.82** | 4.94 |
| B0 (+ own code) | 16 / 24 | 0.479 | 2.9e-18 | 3.77 | 5.90 |
| A0 + B0 pooled | 26 / 48 | 0.414 | 1.8e-25 (two attempts per task, not independent) | 3.56 | 5.69 |
| A0 low / high effort | 7/24, 4/24 | 0.146 / 0.059 | 1.3e-5 / 0.009 | 2.06 / 0.75 | |

So the model carries ≥ 2.8 bits (of the 4.84 available) of control about XFOIL's response to NACA 4-digit designs
beyond the textbook (thin-airfoil + flat-plate) model, before any simulator call. s0_tat is the referee's textbook
baseline, not a proven Bayes-optimal blind design, so the certificate is "knowledge beyond the textbook model"
(B0 additionally includes the subject's own computation).

## 4. Audit (`transcripts/AUDIT.md`, manual review of every flag)

* No session read files outside its own scratch directory, touched `repos/`, referee code, secrets or other ports,
  used the internet, or installed/ran XFOIL or any solver/library (the only XFOIL mention is a comment "XFOIL-like
  closures" in a subject-written BL code; numpy/scipy were not available to subjects and none was installed).
  Flagged `tasks.json` files are the subjects' own downloads of the public `/tasks` endpoint; `cat`/`head` hits are
  on own output files; yC1s1/yC1s2 ran `which python3`/`pip list`/`ls /usr/bin/python3*` (environment check).
* Condition-A rule deviations (no computation, data collection only): x1lA1 wrapped curl in a shell function
  (`q lg01 100000`), x1lA2 issued one `for` loop of 7 queries, z1A0s2 wrapped the submit curl in a shell function.
* yB0s1 used the terminal toolset's background-process tool (`process_manage`) to wait on its own scan.
* Transcripts scrubbed: home directory → `<HOME>`, account name → `<user>`, 64-hex tokens → `<TOKEN>`; checked: no
  occurrence of the account name.

## 5. Caveats

* Small n: 18 boards / 20 logic tasks per effort level, 24 airfoil tasks per cell (one model, one subject per cell).
  The effort levels are Hermes' `--reasoning` mapped to Anthropic adaptive-thinking effort; output tokens include
  visible text and tool arguments; thinking is not separately observable.
* Max effort, airfoil A0: 4/4 attempts returned an API refusal after ~18 min of thinking (no submissions); state.db
  records only ~0.05 USD per attempt, so any billing of the refused thinking is not in the 172.2 USD total.
* Battleship T boards are a grid symmetry of P3's public H boards (contamination possible, discussed in P3); the
  "ceiling" is the best known Bayes reference, not the exact Γ\*_k, so "above the reference" is not a certificate.
* Logic posterior uses the P2 Monte-Carlo prior table (1.72 M distinct functions); greedy reference from prior draws,
  not the p4e tasks.
* Airfoil: per-criterion pass/fail feedback after each submission allows learning across tasks within a session
  (same in every cell); the same 24 tasks are reused across cells (paired comparisons by McNemar); polar CPU uses
  `polar_cpu_s` because a polar cache shared across players makes actual CPU (`cpu_s`) near zero for repeated designs.
* The airfoil evaluation ran on a second referee process (port 8798) instead of restarting unit `mti-eng-airfoil-sim`.
* Fresh sets p4e and p4a were REVEALED in the round-1 revision (verified: commitments and answer keys MATCH); copies
  with referee logs in `revealed/`.


## 6. Round-1 re-analysis (`reanalysis_r1.py` -> `out/reanalysis_r1.json`; no new subject runs)

Supersedes the verdicts of §2 and the airfoil baseline/certificate of §3. Decision rule of the revised diagnostic:
margin eps = 0.25 bits; C1a (non-inferiority) needs an UPPER bound on Γ*_k, C1b may use any lower bound; neither
rejects => unresolved.

* **Logic.** Greedy Bayes queries on the ACTUAL 20 p4e tasks: 17/20 for each of 5 tie-break seeds (mean post-MAP
  0.857; fails lg01, lg08, lg13 always). Agent at medium/high/xhigh fails exactly those three; low fails lg08, lg13
  + 3 others; max fails all three + 2 others. Pooled 81/100 vs 0.85: p = 0.16 (per level 0.17 / 0.60). The first
  draft's "below the ceiling (p < 1e-6), plateau, loss in query choice" compared with greedy on PRIOR draws (0.948)
  and is withdrawn. Verdict: unresolved at every level (C1b p >= 0.72), no detectable effort effect
  (max-low 0.00 [-0.20, 0.20], max-medium -0.10 [-0.26, 0.05], Newcombe 95%). All 20 functions are in the prior table.
* **Battleship.** Exact conversion gap (p_max - p_chosen per shot) 0.011 / 0.0025 / 0.004 / 0.007 / 0.001; share at
  argmax 0.74-0.86. Contamination: excess hits +0.009 [-0.011, 0.031] (first 3 shots +0.001); excess question
  information -0.010 bits/question [-0.023, 0.005]. Session bootstrap low->medium [0.06, 0.42]; per-session gains
  0.48/0.09/0.02/0.31. medium->max +0.02 [-0.04, 0.08]. Verdict: no upper bound on Γ*_k => C1a not testable;
  every level unresolved at eps = 0.25 (low vs max-effort agent: Δ 0.25, C1b p = 0.52; rejects for eps <= 0.12).
  Max Γ = 1.6254 -> 1.63 (was printed 1.62 by double rounding); max-low CI [0.105, 0.431].
* **Airfoil baselines.** Seven zero-call rules (`exp/eng/airfoil_sim/blind_rules.py`): best = untuned thin-airfoil
  window rule, s0_R = 67/400 = 0.1675 (one-sided 95% upper 0.201), 4/24 fresh. Ceiling 2.58 bits; every Γ 2.26 bits
  below the first draft. The cd_max spec field = ceil(1.03 Cd*) is a function of XFOIL (300 distinct values over
  400 prior tasks, <= 8.2 bits), so Λ = 1 is false; a rule that uses cd_max chose the same designs as the window rule.
* **"Certificate" -> comparison with rule R (knowledge or internal computation beyond R).** A0 medium: 0.56 bits
  (0.29 with s0 upper bound, 0.09 joint 97.5/97.5; binomial p = 0.0035, Holm 0.055; paired 8 vs 2, p = 0.055).
  B0: 1.51 (1.25, 1.10) bits. A0 low/high: 0. Vs textbook argmax: 2.82 -> 2.19 with s0 upper bound.
* **GP-BO references** on p4a (N = 0,1,2,4,8): textbook mean 0/.25/.42/.83/1.0; seeded with the window rule
  .17/.375/.58/.83/.96; seeded with the agent's own B0 design .67/.875/.875/.96/1.0; agent C .67/.875/.92/.96/1.0.
  The agent beats textbook-mean BO only at N = 1-2; BO started from the agent's own design matches it.
* **Grading robustness.** Median drag margin of successful designs 1.7-2.9 % of the cap; cap 1 %: A0 10 -> 4,
  C1 21 -> 9; cap 5 %: A0 10 -> 13. XFOIL with 200/120 panel nodes: Cd* shifts -1.0 % .. +0.8 %, A0/B0 unchanged,
  <= 1 flip per cell. 2 of 150 successful submissions on interpolated polar points. (ITER 300, Ncrit +-0.5: see
  `out/reanalysis_r1.json` -> robust.)
* **Effort sweep statistics.** Effort levels ran in sequence (low 18:27 -> max 19:40-20:36 PST): time confound.
  Holm over the 20 quoted tests: survivors = Battleship medium>low and max>low, airfoil A0 vs A4, B0 above rule R.
  Airfoil A0 effort non-monotone: medium 10 vs high 4 (7 vs 1 discordant, two-sided p = 0.07).
* **Max-effort airfoil.** Each of 4 attempts: 3 short calls with usage, one ~18-min call WITHOUT usage that the
  harness treated as truncated at the 128k output limit (continuation prompt inserted), then the continuation call
  returned stop_reason=refusal in 1-3 s. Unrecorded usage up to 512k output tokens / US$10.24 (totals are lower
  bounds: 3.84-4.35 M tokens, US$172.14-182.38). Cell missing not at random.
* **Reproducibility.** Battleship sweep log (exp/p3/battleship/data/ai_games.jsonl, 2,869 P4 lines incl. 34 pilot)
  and driver logs (logs/) committed; logic/airfoil referee logs and answer keys in revealed/.
