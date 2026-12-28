"""Render out/bs_analysis.json (bs_analysis.py) as out/bs_analysis.md (Battleship analyses)."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
J = json.load(open(HERE / "out/bs_analysis.json"))


def f(d, k=3, p=False):
    if d is None:
        return "–"
    if isinstance(d, (int, float)):
        return f"{d:.{k}f}"
    s = (f"{d['est']:.{k}f} " if "est" in d else "") + f"[{d['lo']:.{k}f}, {d['hi']:.{k}f}]"
    if p and "p_two_sided" in d:
        s += " (p < 1e-4)" if d["p_two_sided"] == 0 else f" (p = {d['p_two_sided']:.3g})"
    return s


L = ["# Battleship analyses", "",
     "Source: `bs_analysis.py` → `out/bs_analysis.json` (rendered by `bs_report.py`); answer-conditioned human posterior and",
     "question measures: `bs_human_full.py` → `out/answers/`; question translations: `bs_translate.py` + `bs_translations_manual.json`.",
     "All CIs 95 %, B = 10,000, seed 2027. 'two-way' = captain × board product-weight bootstrap (humans) with the same board",
     "weights for the agent (paired by source board). Agent-agent contrasts: paired same-board bootstrap. Bits are Shannon",
     "unless tagged worst-case (WC) or order-∞ (L∞).", ""]

# (a)
a = J["a_human_full_posterior"]
tw, cp = a["two-way"], a["captain"]
qm = J["b_question_measures"]
tr = qm["translation"]
s_ = tw["s"]["est"]
bound_ref = math.log2(s_ * 2 ** -0.0368 / tw["s_conv_full"]["est"])
L += ["## (a) Human conversion with an answer-conditioned posterior", "",
      f"Translation of the 1,033 human questions into the referee's formal forms (tile-set question for any ship or a colour,",
      f"orientation, length): {tr['formal_and_answered']} of the {tr['answered']} answered questions are expressible "
      f"({tr['formal_and_answered']/tr['answered']:.1%}); the rest (touching, conjunctions such as 'horizontal ship in row G',",
      "counts, 'which half has more', advice requests, unresolvable discourse) are left out. Regions read pragmatically as",
      "'a not-yet-revealed ship tile' (the gold annotators' stateful reading). The program agrees with the gold answer on the",
      f"true board for {tr['gold_answer_eq_program_truth']['agree']} of {tr['gold_answer_eq_program_truth']['n']} gold-labelled translated "
      f"questions ({tr['gold_answer_eq_program_truth']['share']:.1%}; not blind: the translator saw the gold labels); the Spotter's answer equals the program's truth",
      f"for {tr['spotter_answer_eq_program_truth']:.1%} of the {tr['formal_and_answered']} (≈ the 92.5 % gold accuracy). The Spotter's",
      "answer enters as a likelihood factor with ε = 0.075 (sensitivity ε = 0.15).", "",
      "| humans, pooled over 3,470 shots | estimate | captain CI | two-way CI | two-way, ε = 0.15 |", "|---|---|---|---|---|"]
for k, lab in (("Gamma", "Γ"), ("Gamma_shots", "Γ_shots (board posterior)"), ("Gamma_q", "Γ_q (translated answers)"),
               ("luck_full", "residual log2(s/s_pred,full)"), ("conv_loss_full", "conversion loss, full posterior"),
               ("conv_loss_board", "conversion loss, board posterior (paper)"), ("Gamma_conv_star_full", "Γ*_conv, full"),
               ("eps_conv_full", "ε_conv, full"), ("s_pred_full", "s_pred, full"), ("s_conv_full", "s_conv, full")):
    e2 = a["eps0.15_two-way"][k] if a.get("eps0.15_two-way") else None
    L.append(f"| {lab} | {tw[k]['est']:.3f} | [{cp[k]['lo']:.3f}, {cp[k]['hi']:.3f}] | [{tw[k]['lo']:.3f}, {tw[k]['hi']:.3f}] | {f(e2)} |")
L += ["",
      f"* Adding the answers moves {a['frac_shots_after_a_used_answer']:.0%} of the human shots' posteriors, raises the best attainable hit rate",
      f"  (s_conv 0.543 → {tw['s_conv_full']['est']:.3f}) as much as the predicted rate (0.362 → {tw['s_pred_full']['est']:.3f}), so the human conversion",
      f"  loss is unchanged: **{tw['conv_loss_full']['est']:.2f} bits/shot {f(tw['conv_loss_full'],2)[5:]} (two-way)**, vs −0.59 on the board posterior.",
      f"* Bound for any posterior that refines this one (e.g. one that also used the untranslated questions): E max p can only",
      f"  increase, so s_conv ≥ {tw['s_conv_full']['est']:.3f}; with s_pred ≤ s·2^−0.037 (the Bayes-greedy residual on the same boards),",
      f"  the human conversion loss is at most log2(0.434·2^−0.037/{tw['s_conv_full']['est']:.3f}) = **{bound_ref:.2f} bits/shot** (R1's bound with the",
      f"  board-posterior s_conv was {a['R1_bound_log2(s*2^-luck_greedy/s_conv_board)']:.2f}). Magnitude ≥ 0.52 bits/shot.",
      f"* Residual after the translated answers: {tw['luck_full']['est']:.3f} {f(tw['luck_full'])[6:]} (two-way); the untranslated third of the",
      "  questions and pragmatic answers plausibly carry it (bayes-greedy null 0.037).",
      "* Agent − human, two-way CIs (agent conversion loss in brackets):", ""]
L += ["| agent group | agent conv. loss | Δ conversion loss | Δ Γ_q | Δ residual |", "|---|---|---|---|---|"]
for g, v in a["agent_minus_human"].items():
    L.append(f"| {g} | {v['agent_conv_loss_full']:.3f} | {f(v['conv_loss_full'])} | {f(v['Gamma_q'])} | {f(v['luck_full'])} |")
L += ["", "Caveat (R2-M2): 'conversion loss' is the per-shot greedy-hit deficit (G1 is myopic); part of it can be deliberate",
      "exploration that pays off later — see the sink-all goal in (c).", ""]

# (b)
h = qm["humans_translated"]
L += ["## (b) Question information: humans vs agent under the same measures", "",
      "Per formal question, under the posterior just before it (all earlier shots and answers): EIG_ε = H2(p_yes(1−ε)+(1−p_yes)ε) − H2(ε)",
      "(Shannon bits about the board; Grand et al. use ε = 0.1, max 0.531); probability gain PG_ε = Σ_a P(a) max_x p(x|a) − max_x p(x)",
      "(Nelson 2005, hit goal); L∞_ε = log2(Σ_a P(a) max_x p(x|a) / max_x p(x)) = g-leakage of the answer for the hit gain function",
      "(order-∞ / min-entropy family, Γ currency); WC_ε = maximal leakage of the question channel on the current support",
      "(P1 worst-case bits: 1 bit for any non-redundant exact question, log2(2·0.925) = 0.888 for a noisy one, 0 if redundant).",
      "Humans: the 686 translated, answered questions (posterior conditioned on earlier translated answers with ε = 0.075).", "",
      "| group | n q | q/game | EIG_0.1 | EIG_0.075 | PG_0.075 | L∞_0.075 | WC (actual channel) | EIG / PG / L∞ actual channel |",
      "|---|---|---|---|---|---|---|---|---|"]
L.append(f"| humans (translated) | {h['n_questions']} | {qm['humans_questions_per_game']['all']:.1f} asked, {qm['humans_questions_per_game']['translated_and_answered']:.1f} transl. | "
         f"{f(h['EIG_0.1'])} | {f(h['EIG_0.075'])} | {f(h['PG_0.075'])} | {f(h['Linf_0.075'])} | {f(h['WC_actual'])} | (= ε 0.075) |")
for g, v in qm["agents"].items():
    L.append(f"| {g} | {v['n_questions']} | {v['questions_per_game']:.1f} | {f(v['EIG_0.1'])} | {f(v['EIG_0.075'])} | {f(v['PG_0.075'])} | "
             f"{f(v['Linf_0.075'])} | {f(v['WC_actual'])} | {v['EIG_actual']['est']:.3f} / {v['PG_actual']['est']:.3f} / {v['Linf_actual']['est']:.3f} |")
hs = qm["humans_per_game_sums_translated"]
L += ["", f"* Human mean EIG at ε = 0.1: **{h['EIG_0.1']['est']:.3f} {f(h['EIG_0.1'])[6:]} bits/question** (translated questions, exact posterior) vs",
      "  Grand et al.'s 0.351 (all questions, their SMC posterior and CodeSpotter translations); redundant (p_yes ∈ {0,1}): "
      f"{h['redundant_frac']:.1%} (Grand: 2.8 %).",
      f"* Per game (translated questions only): humans EIG_0.075 {hs['EIG_0.075']:.2f}, PG {hs['PG_0.075']:.2f}, L∞ {hs['Linf_0.075']:.2f}, WC {hs['WC_0.075']:.2f};"
      f" if the untranslated answered questions were as informative: EIG_0.1 {qm['humans_EIG0.1_per_game_if_untranslated_like_translated']:.2f} bits/game.",
      "  Agent per game: " + "; ".join(f"{g} EIG_0.075 {v['per_game_sums']['EIG_0.075']:.2f}, PG {v['per_game_sums']['PG_0.075']:.2f}, L∞ {v['per_game_sums']['Linf_0.075']:.2f}"
                                       for g, v in qm["agents"].items() if g in ("AI-A/H", "AI-A/Q", "AI-B/H", "AI-B/Q")) + ".",
      "* Same-measure ratios (agent A/H : humans): EIG_0.075 per question "
      f"{qm['agents']['AI-A/H']['EIG_0.075']['est']/h['EIG_0.075']['est']:.2f}×, PG {qm['agents']['AI-A/H']['PG_0.075']['est']/h['PG_0.075']['est']:.2f}×, "
      f"L∞ {qm['agents']['AI-A/H']['Linf_0.075']['est']/h['Linf_0.075']['est']:.2f}×; per game EIG_0.075 {qm['agents']['AI-A/H']['per_game_sums']['EIG_0.075']/hs['EIG_0.075']:.1f}× "
      f"(translated only) or {qm['agents']['AI-A/H']['per_game_sums']['EIG_0.075']/(h['EIG_0.075']['est']*8.02):.1f}× (all answered questions at the human mean).",
      "  The paper's 'about twice as much decision-relevant information' should be replaced by these numbers.",
      "* First 8 questions only (human-like budget), EIG_0.075 / PG_0.075: " + "; ".join(f"{g} {v['first8']['EIG_0.075']['est']:.3f} / {v['first8']['PG_0.075']['est']:.3f}" for g, v in qm["agents"].items()) + ".",
      "* Worst-case (P1) bits per question are ≈ the maximum for everyone (humans 0.868 of 0.888 at ε = 0.075; agents 1.000 exact /",
      "  0.884–0.888 noisy): the worst-case currency does not separate players; the order-∞ goal measure L∞ does (humans 0.30,",
      "  agents 0.12–0.65 at ε = 0.075). Note the scripted-B sessions tB1 and b2 ask max-EIG questions (EIG ≈ max) with low",
      "  probability gain (0.04–0.06): high EIG is not high goal value (Grand et al.; Nelson et al. 2010).", ""]

# (c)
c = J["c_sink_all"]
L += ["## (c) Sink-all goal", "",
      "s_k = P(all four ships sunk within k shots); s0_k = blind lower bound (greedy blind search, `blind_completion.json`), so",
      "Γ_G2(k) = log2(s_k/s0_k) are upper estimates; the s0-free comparison on the same boards is s_k itself.", "",
      "| group | games | win | mean shots (won) | median shots-to-win (loss = ∞) | mean misses | s_20 | s_25 | s_30 | s_35 | s_40 | Γ_G2(30) | Γ_G2(40) |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for g, v in c.items():
    gg = lambda k: f"{v[f'Gamma_G2_{k}_upper']:.2f}" if v.get(f"Gamma_G2_{k}_upper") is not None else "–"
    L.append(f"| {g} | {v['n_games']} | {v['win_rate']:.2f} | {v['mean_shots_won']:.1f} | {v['median_shots_to_win(loss=inf)']:.1f} | {v['mean_misses']:.1f} | "
             + " | ".join(f"{v[f's_within_{k}']:.2f}" for k in (20, 25, 30, 35, 40)) + f" | {gg(30)} | {gg(40)} |")
L += ["", "Reading: for all-won groups per-shot Γ is a monotone transform of shots-to-win (s = Σ ship tiles / shots). Without",
      "questions the agent (N) sinks all ships in a median 30–30.5 shots, like humans *with* questions (29, losses as ∞) and",
      "Bayes-greedy (28.5); it never loses within 40 (humans lose 29 %). With exact questions (A/H, A/T, B/H) it finishes in",
      "15.5–18.5 shots; with noisy questions (Q) in 19–21.", ""]

# (d)(f)
d = J["d_f_human_vs_agent"]
L += ["## (d, f) Human-vs-agent contrasts with two-way clustering", "",
      f"Human Γ = 0.761: captain CI {f(d['human_Gamma_CI']['captain'])[6:]}, board CI {f(d['human_Gamma_CI']['board'])[6:]}, two-way {f(d['human_Gamma_CI']['two-way'])[6:]}.",
      f"Human shots-only proxy Γ_shots (board-predicted) = {f(d['human_Gamma_shots_board_predicted'])} (two-way); luck-adjusted "
      f"{d['human_Gamma_shots_luck_adjusted_est']:.3f} (Γ_shots + greedy residual 0.037).", "",
      "| agent group | agent Γ | Δ vs humans with questions: board-only | two-way | 90 % two-way | TOST ±0.2 | Δ vs human shots-only proxy (two-way) |",
      "|---|---|---|---|---|---|---|"]
for g, v in d["agent_minus_human"].items():
    L.append(f"| {g} | {v['agent_Gamma']:.3f} | {f(v['diff_board'])} | {f(v['diff_two-way'])} | [{v['diff_two-way_90'][0]:.3f}, {v['diff_two-way_90'][1]:.3f}] | "
             f"{'equivalent' if v['TOST_margin0.2_equivalent'] else 'no'} | {f(v['minus_human_Gamma_shots'])} |")
L += ["", "(f) Reviewers' reading: agent *without* questions vs the human shots-only proxy — A/N "
      f"+{d['agent_minus_human']['AI-A/N']['minus_human_Gamma_shots']['est']:.2f} {f(d['agent_minus_human']['AI-A/N']['minus_human_Gamma_shots'],2)[5:]}, "
      f"B/N +{d['agent_minus_human']['AI-B/N']['minus_human_Gamma_shots']['est']:.2f} {f(d['agent_minus_human']['AI-B/N']['minus_human_Gamma_shots'],2)[5:]} bits/shot "
      f"(vs luck-adjusted proxy 0.535: +{d['agent_minus_human']['AI-A/N']['agent_Gamma']-0.5347:.2f} / +{d['agent_minus_human']['AI-B/N']['agent_Gamma']-0.5347:.2f}); "
      "agent *with* noisy questions vs humans with questions — A/Q "
      f"+{d['agent_minus_human']['AI-A/Q']['diff_two-way']['est']:.2f} {f(d['agent_minus_human']['AI-A/Q']['diff_two-way'],2)[5:]}, B/Q +{d['agent_minus_human']['AI-B/Q']['diff_two-way']['est']:.2f} {f(d['agent_minus_human']['AI-B/Q']['diff_two-way'],2)[5:]}.",
      "Agent without questions vs humans with questions (A/N, B/N): equivalent within ±0.2 bits/shot by TOST (90 % two-way CIs",
      f"[{d['agent_minus_human']['AI-A/N']['diff_two-way_90'][0]:.2f}, {d['agent_minus_human']['AI-A/N']['diff_two-way_90'][1]:.2f}] and "
      f"[{d['agent_minus_human']['AI-B/N']['diff_two-way_90'][0]:.2f}, {d['agent_minus_human']['AI-B/N']['diff_two-way_90'][1]:.2f}]); the 95 % two-way CIs exclude differences beyond "
      f"{d['agent_minus_human']['AI-A/N']['excluded_beyond']:.2f} and {d['agent_minus_human']['AI-B/N']['excluded_beyond']:.2f}.", ""]

# paired + session
ss = J["session_sd_B"]
L += ["## (d, e) Paired same-board agent contrasts and session variance", "",
      f"Session SD for condition B from the only same-cell pair (b1 vs tB1 on H): b1 − tB1 = {f(ss['b1_minus_tB1_H'])} (paired);",
      f"method-of-moments σ_session = sqrt((d² − Var_board(d))/2) = **{ss['sigma_session_est']:.3f}** bits/shot (1 df; plug-in). 'with session' adds",
      "N(0, σ²(1/k_a + 1/k_b)) to each replicate (k = sessions in the cell; A cells assumed to vary like B — conservative/sensitivity).", "",
      "| contrast | Δ Γ paired board CI | Δ Γ with session variance | added SD | Δ residual | Δ Γ_q |", "|---|---|---|---|---|---|"]
for k, v in J["d_e_paired_agent_contrasts"].items():
    L.append(f"| {k} | {f(v['Gamma'], p=True)} | {f(v.get('Gamma_with_session_var')) if v.get('Gamma_with_session_var') else 'same session'} | "
             f"{v.get('session_sd_added', 0):.3f} | {f(v['luck_full'])} | {f(v['Gamma_q'])} |")
gs = J["e_gap_share"]
L += ["", "Share of the exact-question gap removed by matching answer accuracy, share = (Γ_X/H − Γ_X/Q)/(Γ_X/H − Γ_humans), humans two-way:", "",
      "| arm (exact-q baseline) | noise cost | exact gap | share | noise cost with session var | share with session var |", "|---|---|---|---|---|---|"]
for k, v in gs.items():
    L.append(f"| {k} | {f(v['noise_cost'])} | {f(v['exact_gap'])} | {f(v['share'], 2)} | {f(v['noise_cost_session'])} | {f(v['share_session'], 2)} |")
L += ["", "Reading: 'Q closes about half the gap' holds for A (0.55) and for B with b1 (0.50) but not with tB1 (0.27); with both B",
      "sessions as the baseline it is 0.40 [0.14, 0.68]; once session variance is included every share CI spans ≈ 0 to 1.",
      "Recommended wording: 'matching answer accuracy removed 0.27–0.55 of the gap depending on arm and session (CIs wide)'.", ""]

# (g)
g = J["g_contamination"]
r = g.get("reasoning_only_T_vs_H", {})
L += ["## (g) Contamination test", "",
      f"**tB1 play order.** The T copy preceded the H copy for **{g['T_before_H_boards']} of {g['n_boards']}** source boards (ids t01,h01,… were",
      "interleaved but H and T were permuted independently) — the design was effectively counterbalanced, not 'T always first'.",
      f"Second-played minus first-played copy: {g['second_minus_first_shots_mean']:+.2f} shots per board (exact sign-flip p = {g['signflip_p_exact']:.2f});",
      f"board fixed-effects regression of shots on set and session position: H effect {g['fe_regression_H_effect_shots']:+.2f} shots, position slope",
      f"{g['fe_regression_position_slope']:+.3f} shots/game. {g['identical_shot_counts_T_H']}/18 boards have identical shot counts on T and H (deterministic",
      "solver; tB1 ran a program unattended, so model memory could not reach its moves: this is a symmetry-invariance check of the",
      "agent-written program, not a contamination test of the model).", ""]
if r:
    L += [f"**Reasoning-only players on T.** tA1–tA4 (condition A, curl only; {g['tA_games_complete']} games, all 18 T boards,",
          "5/5/4/4 games) vs a1–a3 on the same 18 source boards in H (different sessions). Paired by source board:", "",
          "| quantity | A/T (tA1–4) | A/H (a1–3) | H − T, paired board CI |", "|---|---|---|---|"]
    for k in ("Gamma", "luck_full", "Gamma_q", "Gamma_shots", "s", "conv_loss_full"):
        v = r[k]
        L.append(f"| {k} | {v['T']:.3f} | {v['H']:.3f} | {f(v['diff_H_minus_T'], p=True)} |")
    sb = r.get("shots_H_minus_T_per_board", {})
    L += ["", f"* Γ H − T with session variance (σ = {ss['sigma_session_est']:.2f}, 3 vs 4 sessions): {f(r['Gamma_diff_with_session_var'], p=True)}.",
          f"* Residual against the exact posterior (zero-mean without outside information): T {f(r['luck_full_T'])}, H {f(r['luck_full_H'])};",
          "  board knowledge would show as a positive H residual and a positive H − T difference; neither is detectable",
          f"  (upper 95 % limit of H − T: {r['luck_full']['diff_H_minus_T']['hi']:.3f} bits/shot).",
          f"* Shots per board, H − T: {sb.get('mean', float('nan')):+.2f} (exact sign-flip p = {sb.get('signflip_p_exact', float('nan')):.2f}); totals H {sb.get('total_H', 0):.0f} vs T {sb.get('total_T', 0):.0f}.",
          f"* Within-session order (tA players): slope of per-game Γ on position {r.get('within_session_position_slope_Gamma_per_game', float('nan')):+.3f} bits/game.",
          "* Limits: different sessions (session SD ≈ 0.2 bits/shot for B), 18 boards; the residual test is shifted on fixed boards",
          "  (reference agents show +0.02 to +0.06 on H).", ""]
hp = J.get("h_set_P")
if hp:
    nz = json.load(open(HERE / "out/bs_set_p_noise.json"))   # current realised-noise file (also embedded in the json)
    L += ["## (h) Set P: persistent question noise", "",
          "Fresh blind instances: pA1–pA4 (condition A, 5/5/4/4 games) and pB1 (condition B, 18 games), p01–p18 = the 18 human",
          "boards; every distinct question on a game has one fixed answer, wrong w.p. 0.075 (identical on repeats and across players).", "",
          "**Realised error rate** (truth is logged; `bs_set_p_noise.py` → `out/bs_set_p_noise.json`):", "",
          "| player | questions | wrong answers | rate | exact 95 % CI | binomial p vs 0.075 | repeats |", "|---|---|---|---|---|---|---|"]
    for p_, v in nz["per_player"].items():
        L.append(f"| {p_} | {v['questions']} | {v['errors']} | {v['rate']:.3f} | [{v['ci95'][0]:.3f}, {v['ci95'][1]:.3f}] | {v['p_two_sided_vs_0.075']:.2f} | {v['repeats']} |")
    for k, lab in (("reasoning_only_A", "all A"), ("overall_asked", "all")):
        v = nz[k]
        L.append(f"| {lab} | {v['questions']} | {v['errors']} | {v['rate']:.3f} | [{v['ci95'][0]:.3f}, {v['ci95'][1]:.3f}] | {v['p_two_sided_vs_0.075']:.2f} | |")
    qr = nz.get("set_Q_repeats", {})
    L += ["", f"No player repeated a question in P; {nz['shared_across_players']} (game, question) pairs were asked by two players and got the same answer.",
          f"The salt flips {nz['salt_population_flip_rate_random_tile_questions']['rate']:.3%} of 200,000 random tile questions. In set Q the players repeated "
          + ", ".join(f"{p_} {v['repeats']} of {v['questions']}" for p_, v in qr.items()) + " questions, so independent re-draws on repeats",
          "cannot have mattered there either.", "",
          "| condition | quantity | P | Q | P − Q, paired board CI |", "|---|---|---|---|---|"]
    for c_ in ("AI-A", "AI-B"):
        d_ = hp.get(c_)
        if not d_:
            continue
        for k in ("Gamma", "Gamma_q", "Gamma_shots", "luck_full", "conv_loss_full", "acq_ratio_full", "s"):
            L.append(f"| {c_} | {k} | {d_[k]['P']:.3f} | {d_[k]['Q']:.3f} | {f(d_[k]['diff_P_minus_Q'], p=True)} |")
    L += [""]
    for c_ in ("AI-A", "AI-B"):
        d_ = hp.get(c_)
        if not d_:
            continue
        o = d_["outcomes"]
        L.append(f"* {c_}: Γ P − Q with session variance {f(d_['Gamma_diff_with_session_var'])}; per-board shots P − Q {d_['shots_P_minus_Q_per_board']['mean']:+.2f} "
                 f"(sign-flip p = {d_['shots_P_minus_Q_per_board']['signflip_p_exact']:.2f}); P: {o['P']['won']}/{o['P']['games']} won, {o['P']['shots_per_game']:.1f} shots, "
                 f"{o['P']['misses_per_game']:.1f} misses, {o['P']['questions_per_game']:.1f} questions per game (Q: {o['Q']['shots_per_game']:.1f} / {o['Q']['misses_per_game']:.1f} / {o['Q']['questions_per_game']:.1f}).")
        L.append(f"  Agent on P − humans with questions (two-way): {f(d_['P_minus_humans_two_way'])}, with session variance {f(d_['P_minus_humans_with_session_var'])}; "
                 f"ratio {f(d_['ratio_P_over_humans'], 2)}; minus the human shots-only proxy {f(d_['P_minus_human_Gamma_shots'])}.")
    L += ["", "Reading: making errors persistent (the human-partner-like channel) did not detectably lower the agent's control; P ≈ Q in",
          "both conditions. The scratchpad player asked fewer questions on P (12.6 vs 14.8 per game; Γ_q −0.17) and shot better (Γ_shots +0.26).", ""]

het = J["captain_heterogeneity"]
q = het["quantiles_0_10_25_50_75_90_100"]
L += ["## Other", "",
      f"* Per-captain Γ (42 captains, 3 games each): min {q[0]:.2f}, 10 % {q[1]:.2f}, quartiles {q[2]:.2f} / {q[3]:.2f} / {q[4]:.2f}, 90 % {q[5]:.2f}, max {q[6]:.2f};",
      f"  {het['n_captains_ge_0.70']} captains ≥ 0.70 (the lowest agent per-player value) and {het['n_captains_ge_1.0']} ≥ 1.0; none reaches the agent's exact-question range (1.40–1.69).",
      "* Human per-move time limit: 60 s per stage (move, question or answer); released data `duration` = 60 for 10,444 of 10,475 stage",
      "  rows (treatment file says maxTime 150; Grand et al. do not state it). Timed-out moves (18 in 8 games) use the 40-move budget",
      "  but are not shots.", ""]
open(HERE / "out/bs_analysis.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
