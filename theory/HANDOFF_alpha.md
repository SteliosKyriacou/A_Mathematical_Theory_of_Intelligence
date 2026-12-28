# HANDOFF — α-family theorem (Phase A item 3)

**Deliverables**
- `theory/alpha_family.md` contains the definitions, Theorems A–D with full proofs, the Battleship examples, prior art and what is new, the numerics and the references (all verified by web search).
- `theory/sec_alpha_draft.tex` is a LaTeX section draft for P1 (proof sketches; full proofs are in the .md). It has **not been compiled**, because there is no TeX on this host. Braces and environments were checked by script.
- `papers/p1_theory/scripts/alpha_family.py` runs in about 1 min and passes 34/34 checks. It writes `scripts/out/alpha_family.json`.
- `lean/MTI/MTI/Alpha.lean`, imported from `lean/MTI/MTI.lean`, builds with `lake build`. It contains no `sorry` and no `native_decide`. The word appears only in the docstring.

## Theorem names for `Axioms.lean` (all in `namespace MTI`, file `MTI/Alpha.lean`)

```
MTI.colMax_tensor
MTI.revelation_tensor
MTI.R_tensor
MTI.R_garble_le
MTI.revelation_id_bool
MTI.success_le_blind_mul_revelation_garble
MTI.revelation_garble_le_sub
MTI.kAction_bound
MTI.revelation_sub_le
MTI.kAction_card
MTI.kAction_attained
MTI.revelation_two_rows
MTI.revelation_isGreatest
MTI.prior_uniform_attains
MTI.revelation_bec
MTI.mutualInfo_bec
MTI.bec_shannon_lt_R
MTI.noiseless_shannon_eq_R
```
The definitions introduced are `MTI.tensorChan`, `MTI.idBool`, `MTI.mutualInfo` and `MTI.bec`. The existing names reused are `revelation_garble_le` and `garble` (Budget.lean), and `ml_attains`, `unifPrior`, `idGain`, `colMax_exists`, `success_det` and `bayesValue_attained` (Extensions.lean).

## Integration notes for P1 (for the agent editing the .tex)
1. **Placement.** The section belongs after the theorems section (or as a subsection of §"Worst-case and Shannon bits"). It supersedes the one-line remark in `sec_model.tex` that R "is the Rényi capacity of order ∞". Prop. `mi` (I ≤ R) becomes a special case of (1), the ordering C_1 ≤ C_α ≤ C_∞.
2. **Labels used:** `sec:alpha`, `thm:nonunique`, `thm:charR`, `thm:alphacontrol`, `thm:twolevel`, `eq:sibson`, `eq:alpha-order`, `eq:alphacontrol`. The draft refers to the existing `thm:experience` (T1).
3. **New bib entries needed.** The keys below are missing from `refs.bib`. `kurri2024operational`, `alvim2016axioms` and `shannon1948` already exist.
```bibtex
@article{nakiboglu2019renyi, author={Nakibo{\u{g}}lu, Bar{\i}{\c{s}}}, title={The {R}{\'e}nyi Capacity and Center}, journal={IEEE Transactions on Information Theory}, volume={65}, number={2}, pages={841--860}, year={2019}, doi={10.1109/TIT.2018.2861002}}
@article{gallager1965simple, author={Gallager, Robert G.}, title={A Simple Derivation of the Coding Theorem and Some Applications}, journal={IEEE Transactions on Information Theory}, volume={11}, number={1}, pages={3--18}, year={1965}, doi={10.1109/TIT.1965.1053730}}
@article{vanerven2014renyi, author={van Erven, Tim and Harremo{\"e}s, Peter}, title={{R}{\'e}nyi Divergence and {K}ullback--{L}eibler Divergence}, journal={IEEE Transactions on Information Theory}, volume={60}, number={7}, pages={3797--3820}, year={2014}, doi={10.1109/TIT.2014.2320500}}
@article{arimoto1973converse, author={Arimoto, Suguru}, title={On the Converse to the Coding Theorem for Discrete Memoryless Channels}, journal={IEEE Transactions on Information Theory}, volume={19}, number={3}, pages={357--359}, year={1973}, doi={10.1109/TIT.1973.1055007}}
@inproceedings{polyanskiy2010arimoto, author={Polyanskiy, Yury and Verd{\'u}, Sergio}, title={Arimoto Channel Coding Converse and {R}{\'e}nyi Divergence}, booktitle={Proc. 48th Annual Allerton Conference on Communication, Control, and Computing}, pages={1327--1333}, year={2010}, doi={10.1109/ALLERTON.2010.5707067}}
@article{sason2018arimoto, author={Sason, Igal and Verd{\'u}, Sergio}, title={{A}rimoto--{R}{\'e}nyi Conditional Entropy and {B}ayesian {$M$}-ary Hypothesis Testing}, journal={IEEE Transactions on Information Theory}, volume={64}, number={1}, pages={4--25}, year={2018}, doi={10.1109/TIT.2017.2757496}}
@article{dueck1979reliability, author={Dueck, Gunter and K{\"o}rner, J{\'a}nos}, title={Reliability Function of a Discrete Memoryless Channel at Rates above Capacity}, journal={IEEE Transactions on Information Theory}, volume={25}, number={1}, pages={82--85}, year={1979}, doi={10.1109/TIT.1979.1056003}}
```
4. **Honesty framing to keep.**
   - Theorem B(i) and B(ii) are **known** (Braun et al. 2009; Alvim et al. 2012 "Miracle"; Alvim et al. 2014 g_π; Issa–Wagner–Kamath 2020).
   - Theorem C is the Polyanskiy–Verdú/Arimoto technique extended to [0,1] gains.
   - Theorem D(b) is Shannon's theorem seen through the goal-uniform supremum.
   - The new items are the non-uniqueness theorem with U as the largest solution and the order reversal, the action-channel / k-action bound (G_2 = log(1+max TV)), the sharp α-threshold with unbounded violation, and the two-level framing.
   - Do **not** claim structural axioms that characterise R: the flagged-mixture attempt fails (see §7 of the .md).
5. **Battleship.** The fogged shot (BEC) and lying spotter (BSC) fit the Battleship running example (they need only a noise parameter on the existing kernel). If the Battleship agent wants a Lean link, `bec` here is the fogged single-cell shot. The noiseless shot collapses the α-family: C_α = log(#outcomes) for every α.
6. **Phase B (coding-theorem agent).** Theorem D gives the target statement for i.i.d. components with chosen prior. Still open: adaptive experiments for C_1, a fixed (not chosen) prior (the no-encoder gap), and achievability of the trade-off curve D(c), related to Dueck–Körner.

## Page estimate
The main-text section (draft as is) is about 2.5–3 JMLR pages. The full proofs as an appendix are about 3 pages. One extra table (C_α for the Battleship instruments) takes about 0.3 page.

## Git
Only the files listed above were committed. MTI.lean was committed as HEAD + `import MTI.Alpha`. The other agent's uncommitted changes in the working copy (Battleship import, Wordle removal) were left unstaged and untouched.
