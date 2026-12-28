# SPLIT_NOTES — P1 (theory) from the combined manuscript

Source: `paper/` (combined, round-1 revised; left untouched as the archived version).
P1 = *A Mathematical Theory of Intelligence* (title kept, per the human author).
Companions (cited as forthcoming, working titles): P2 `papers/p2_engineering/` — *Hidden-World Engineering
Design: A Benchmark of Information-to-Control in AI Agents* (`\citep{companionP2}`); P3 — *Human and Agentic
Intelligence Measured in Bits of Control* (Wordle + Battleship; `\citep{companionP3}`).

Build: `cd papers/p1_theory && ../../tectonic main.tex && ../../tectonic main_submission.tex`
(`main.pdf`: human author + 3 Claude agent roles; `main_submission.pdf`: sole human author + AI contribution
statement; same `\submissionbuild` toggle as the combined paper). 34 pp total; main body (Sec. 1–9) pp. 1–20.

## File map (P1 file ← combined source)
| P1 file | from | changes |
|---|---|---|
| main.tex | paper/main.tex | new abstract/keywords (theory only); author block reduced to orchestrating agent, formal-proof agents (Lean), manuscript agents; acks now thank reviewer agents, no LLM subjects; competing-interests line kept; appendices = proofs, Lean, synthetic |
| sec_intro.tex | sec_intro.tex | quote, working definition, scope, Shannon-analogy limits, "what is new", diagram kept; contributions rewritten (theory, Lean, examples, open problem); pointer to P2/P3 |
| sec_related.tex | sec_related.tex | QIF/maximal leakage/Shtarkov, value of information/performance limits, control/requisite variety/empowerment, bounded rationality, measures of intelligence kept; "Wordle and games" + "Contamination" condensed into "Games and certificates" (human-data and LLM-eval citations dropped); experimental design trimmed |
| sec_model.tex | sec_model.tex | unchanged except: Γ* computability sentence (no engineering families); label `sec:shannonbits`; forensic pointer → Sec. 5.3 |
| sec_theorems.tex | sec_theorems.tex | all theorems kept; pointers to engineering plant / LLM agents replaced by generic statements |
| sec_examples.tex | NEW (from sec_experiments.tex §5.1 + discussion) | Wordle exactly-solvable instance (243^{k-1}/M, guess-2 150/2315, acquisition vs conversion with exact reference-agent Λ_t, no table); reference-prior example; certificate in worst-case vs Shannon bits (hypothetical ε=0.003) |
| sec_formal.tex | sec_formal.tex | exact machine-checked list kept; 67 audited = 59 P1 + 8 circuit (P2); circuit-checker paragraph moved to P2 |
| sec_computation.tex | sec_computation.tex | definition, echo remark, both examples, open problem kept; "Empirical evidence" → "Why it matters for evaluation" with one-sentence pointer to P2 |
| sec_discussion.tex | sec_discussion.tex | theory caveats, evaluation implications, certified contamination (theory: lemma, relation to tests, probe designs) kept; LLM memorization worked example and Wordle-data lessons removed; new §8.2 one-paragraph companion summary; limitations rewritten for theory; conclusion rewritten |
| sec_ethics.tex | sec_ethics.tex | replaced: theory paper, no human/LLM-subject data; AI-use statement |
| sec_contrib.tex | sec_contrib.tex | CRediT table reduced to human author + orchestrating, formal-proof (Lean), manuscript agents; experiments/human-data/engineering roles credited in companions |
| sec_repro.tex | sec_repro.tex | Lean build + Wordle/synthetic scripts only |
| app_proofs.tex | app_lean.tex (Proofs section) | unchanged (incl. Prop. general-theta, paper proof) |
| app_lean.tex | app_lean.tex (Lean map) | circuit-checker table row and Verbatim block removed (→ P2) |
| app_synth.tex | app_data.tex §Synthetic checks | promoted to appendix; η wording → channel relevance κ |
| refs.bib | refs.bib | copied; added `companionP2`, `companionP3` |
| NUMBERS.md | paper/NUMBERS.md | subset for P1 + derived arithmetic + companion numbers quoted in §8.2 |

## What moved out of P1
- **→ P2 (engineering benchmark):** sec_engineering.tex, app_eng.tex, figs `eng_*`, engineering paragraphs of
  limitations/repro/ethics, the engineering-tasks agents' credit, `Circuit.lean` checker description
  (formal paragraph + App. A circuit row/listing), 16 engineering LLM-subject instances in acks, the scratchpad
  result (40/80 vs 73/80; P1 keeps only a one-sentence pointer in §7 and §8.2).
- **→ P3 (human vs agentic, Wordle + Battleship):** sec_experiments.tex §5.2 (humans: MCM, WordleBot, Kaggle;
  certificates, Table 3, figs `v2_*`, `wordle_*`), §5.3 (LLM agents, code game, priming ablation, memorization
  probe), Table 2 of reference agents (P1 keeps the few exact numbers in prose), app_data.tex (word lists,
  MCM cleaning, WordleBot/Kaggle, LLM protocols), figs `ai_*`, ethics paragraphs on NYT/social-media data and
  LLM subjects, the memorization-probe certificate worked example (7.29 bits) and "lessons from the Wordle data",
  experiments/human-data/contamination agents' credit.
- **Dropped everywhere in P1:** "Reproducibility" items for referee servers, XFOIL, systemd, transcripts.

## Not changed
- `paper/` (archived combined version), `lean/` (shared formalization; P1 cites it as is).
- No figures copied: P1's only figure is the TikZ agent–world diagram.

## Round 2 (theory fixer)
New Sec. 5 (`sec_value.tex`, proofs in `app_proofs_value.tex`): value of r worst-case bits; Lean in `lean/MTI/MTI/Budget.lean`, other Lean additions in `Round2.lean`; numerical checks `scripts/value_bits.py`. Companion numbers removed from P1. Response: `reviews/round2/p1/RESPONSE.md`.

## Alpha-family integration
New Sec. 7 (`sec_alpha.tex`, "Why Revealable Information? The α-Family"; full proofs in supplement S3, `app_proofs_alpha.tex`) from `theory/alpha_family.md`; Lean `lean/MTI/MTI/Alpha.lean`; checks `scripts/alpha_family.py`. To keep main_submission.pdf ≤ 38 pp, the proofs of Thm "value of r bits" and Prop. "exact cases" (`app_proofs_value.tex`) moved from App. A to supplement S4.

## Round-4 restructure
Main order: intro, related, model, one-shot bounds (`sec_theorems.tex`, with the Battleship ceiling), α-family,
value of r bits (with the strip instance), rates, consistency checks (`sec_predictions.tex`), computation, formal,
discussion. `sec_examples.tex` removed (Battleship → `sec_theorems.tex` §4.4, strip → `sec_value.tex` §6.1,
certificate example → supplement S6). Supplement adds S6 `app_further.tex` (further known bounds, certificates),
S7 `app_pnp.tex` (P vs NP), S8 `app_proofs.tex` (former Appendix A). Rates scripts: `scripts/rates/`.
Response: `reviews/round4/p1/RESPONSE.md`.
