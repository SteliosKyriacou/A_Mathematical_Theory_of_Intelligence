"""Lean coverage table for Paper T: every numbered result (main paper and supplement) -> Lean declarations
(or 'paper proof'). Checks that every Lean name appears in lean/axioms_output.txt (i.e. is audited by
Axioms.lean, axioms propext/Classical.choice/Quot.sound only) and that every label exists in the sources.
Writes V3/paper_T/tab_lean.tex (input by the supplement), coverage_counts.tex and scripts/out/lean_coverage.json."""
import json, os, re, glob
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); ROOT = os.path.dirname(os.path.dirname(P))
ax = open(os.path.join(ROOT, "lean/axioms_output.txt")).read()
pairs = re.findall(r"'MTI\.([^']+)' depends on axioms: \[([^\]]*)\]", ax)
audited = set(n for n, _ in pairs)
bad_axioms = [n for n, a in pairs if not set(x.strip() for x in a.split(",")) <= {"propext", "Classical.choice", "Quot.sound"}]

# (label, short name, Lean names (namespace-qualified below MTI), what is checked / remark)
ROWS = [
 ("thm:experience", "Experience theorem", ["experience_theorem", "experience_theorem_det", "control_le_revelation_log"], "full"),
 ("cor:card", "Cardinality", ["one_le_revelation", "revelation_le_card", "revelation_le_card_worlds", "revelation_det"], "multiplicative forms"),
 ("thm:attainable", "Attainable control", ["success_le_bayesValue", "bayesValue_attained", "blindValue_le_bayesValue", "bayesValue_le_revelation_mul"], "full"),
 ("prop:tight-any", "Identification attains $R$", ["ml_attains", "tightness"], "first sentence; $2^r$ instance"),
 ("thm:chain", "Adaptive chain rule", ["chain_rule_bound", "chain_rule_rounds"], "product forms"),
 ("thm:tree", "Path-maximum chain rule", ["DTree.revelation_tree_le", "DTree.revelation_tree_le_paths", "DTree.tree_experience_theorem"], "product forms"),
 ("lem:random", "Private randomness", ["randomized_experience_theorem", "revelation_coinMix_le", "revelation_indep_coin"], "full"),
 ("thm:sequential", "Sequential experience theorem", ["DTree.sequential_experience_theorem"], "deterministic agents; non-anticipation not enforced"),
 ("cor:battleship", "Battleship ceiling", ["Battleship.battleship_ceiling", "Battleship.battleship_ceiling_pow", "Battleship.shot_revelation_le", "Battleship.question_revelation_le_two", "Battleship.first_shot_revelation_le"], "deterministic agents, fixed shot/question schedule; adaptive order and randomization paper"),
 ("prop:mi", "$I\\le R$", [], "paper proof (known)"),
 ("prop:fano", "Generalized Fano", [], "paper proof (known)"),
 ("thm:unique", "Uniqueness of control", ["Decomp.gamma_unique", "revelation_tensor"], "uniqueness; product facts for $s_0,s^*$ on paper"),
 ("thm:charR", "Operational characterization of $R$", ["revelation_isGreatest", "prior_uniform_attains", "success_le_blind_mul_revelation_garble", "kAction_bound", "kAction_attained", "revelation_two_rows"], "(i)--(ii)"),
 ("thm:five", "Exact decomposition", ["Decomp.five_term_identity", "Interp.interp_identity", "Interp.sqv_le_bv", "Interp.sav_le_bv", "blindValue_le_bayesValue"], "identity (log algebra); signs from the listed inequalities (closed agents)"),
 ("prop:dec-sign", "Sign of decision loss", ["Interp.sav_consistent", "Decomp.negative_decision_loss", "Interp.agent_gain_avg"], "(i) deterministic agents, (ii), (iii); (iv) paper"),
 ("thm:zero", "Zero-budget reduction", ["Decomp.zero_budget_reduction", "Decomp.bv_null", "Decomp.wrong_prior_bound"], "identity and signs for any action ($\\rho$-optimality not encoded), (ii)--(iii); (i), (iv) numerics"),
 ("thm:dual", "Sequential decomposition", ["Decomp.hybrid_telescope", "Decomp.step_split"], "(a)--(b) abstract telescoping only; (c)--(f) paper"),
 ("thm:knowledge", "Knowledge theorem", ["Decomp.knowledge_theorem", "Decomp.knowledge_theorem_joint", "Decomp.blindValue_meta", "certificate_pre"], "(a), (d), (e); (b) innate term paper"),
 ("thm:knowconv", "Knowledge conversion", ["Decomp.knowledge_conversion", "Decomp.knowledge_conversion_hilbert", "Decomp.meta_val", "Decomp.knowledge_single_run_tail"], "(a), (b), multiplicative (c), uncontaminated form; tail bound of (g); (d)--(f) and the rest of (g) paper"),
 ("prop:certificate", "Certificate of outside knowledge", ["certificate", "certificate_pre"], "expectation form; statistical form paper"),
 ("cor:wrongprior", "Wrong-prior propagation", ["Interp.wrong_prior_ratio", "Decomp.wrong_prior_bound"], "prior part; likelihood and tempering paper"),
 ("thm:value", "Value of $r$ revealable bits", ["revelation_garble_le", "bayes_recommendation", "recValue_le_bayesValue", "budget_value_le", "bayesValue_le_full", "revelation_mix_le", "budget_mix", "det_channel_menu"], "(i) principle, (ii) bound, mixing, (iv) deterministic menus; LP form, corner test, stochastic channels paper"),
 ("cor:acqcap", "Acquisition capped by $V$", ["budget_value_le"], "via (i); rest paper"),
 ("prop:value-cases", "Exact cases and a gap", ["ident_value", "subset_gap"], "(a), (b) $K_4$; (c) paper"),
 ("sec:strip", "Strip Battleship", ["Battleship.strip_blind", "Battleship.strip_full", "Battleship.strip_question", "Battleship.strip_value_le", "Battleship.strip_shot"], "values; LP check numerics"),
 ("prop:goaldep", "Goal-dependent exploration", [], "paper proof"),
 ("prop:greedy", "No greedy guarantee", [], "paper proof"),
 ("thm:hilbert", "Hilbert bound and tightness", ["Interp.hilbert_bound", "Interp.interp_bound_avg", "Interp.agent_gain_avg", "Interp.hilbert_tight"], "(i)--(ii) same support; (iii) paper"),
 ("thm:goalbound", "Goal-coarsened bound", ["Interp.goal_bound"], "first inequality of (i); (ii) paper"),
 ("prop:bregman", "Regret is Bregman", ["Interp.regret_bregman"], "identity with the Bayes value and subgradient encoded; TV bounds paper"),
 ("prop:logscore", "Log-score decomposition", [], "paper proof (known)"),
 ("prop:subjective", "Subjective decision loss", [], "paper proof"),
 ("thm:action", "Action theorem", ["control_converse", "control_converse_avg", "input_output", "input_output_sharp"], "full"),
 ("prop:gT", "Bounded control", ["Compute.chain_value_later", "Compute.chain_value_earlier", "Compute.chain_bayes_later", "Compute.control_decomposition"], "(iv) two-block; (i)--(iii), (v) paper"),
 ("thm:prices", "Prices of computation", ["Decomp.pipeline_price_le"], "log algebra of (b), (d) given the orderings; rest paper/numerics"),
 ("thm:count", "Transcript count", ["Compute.card_image_run_le", "Compute.lsum_succ", "Compute.LdimLe.mono"], "binary calls, deterministic experiments"),
 ("thm:simpriced", "Simulator-priced control", ["Compute.sim_priced_control", "Compute.det_experience", "Compute.needle_ldim", "Compute.needle_control"], "binary calls, deterministic experiments (bound $|E|^{e(\\tau)}$); needle class"),
 ("thm:coding", "Uncooperative coding theorem", ["Coding.lagrangian_converse", "Coding.converse_convexity", "Coding.MStrat.sim_dist", "Coding.MStrat.sim_cost", "Coding.sum_resample", "Coding.expected_budget_counterexample", "Coding.noiseless_cell_lagrangian"], "(a) Lagrangian form, (d); (b)--(c) paper"),
 ("thm:anatomycomp", "Price by component", [], "paper proof"),
 ("thm:ident", "Identification", ["Decomp.split_not_identified"], "(b) instance; rest paper"),
 ("thm:rb", "Rao--Blackwellized scores", ["Decomp.rb_unbiased", "Decomp.rb_second_moment"], "finite unbiasedness, second moment"),
 ("thm:luck", "Answer-luck adjustment", [], "paper proof"),
 # supplement
 ("thm:nonunique", "Axioms admit a continuum", ["revelation_tensor", "R_garble_le", "revelation_id_bool"], "(i) for $R$ only"),
 ("thm:sharp", "Sharp threshold and gap", [], "paper proof"),
 ("thm:alphacontrol", "$\\alpha$-control bound", [], "paper proof (known for events)"),
 ("thm:twolevel", "Two levels", ["revelation_tensor", "revelation_bec", "bec_shannon_lt_R"], "(a) and fogged-shot facts; (b)--(c) paper"),
 ("thm:alphainterp", "$\\alpha$-interpretation bound", [], "paper proof"),
 ("thm:reschain", "Resource chain rule", ["Compute.chain_value_later"], "two-block form; rest paper"),
 ("thm:memory", "Memory binds", [], "paper proof (Raz known)"),
 ("prop:oracle", "Oracle versus computation", [], "paper proof (conditional)"),
 ("thm:coopbound", "Cooperative bound", [], "paper proof"),
 ("thm:anatomy", "Decomposition of the price", ["Coding.price_split", "Coding.zero_price_iff"], "algebraic identity only"),
 ("cor:strictgap", "Strict gap", [], "paper proof"),
 ("prop:grv", "Matched points isolated", ["Coding.grv_garbling_strict", "Coding.qary_grv_garbling_strict", "Coding.qaryEntropy_max"], "key strict inequalities"),
 ("prop:erasure", "Erasures", ["Coding.erasure_converse", "Coding.erasure_repeat_cost", "Coding.erasure_repeat_dist", "Coding.erasure_repeat_tight"], "converse line and attainment"),
 ("prop:noisy", "Noisy probes", [], "paper proof"),
 ("prop:universal", "Locality creates the price", [], "paper proof"),
 ("prop:adaptivity", "Adaptivity first-order", ["Coding.bsc_potential", "Coding.bsc_chord_lower_bound"], "lower bound in (i)"),
 ("prop:oneshot-rates", "One-shot versus rates", ["revelation_tensor"], "multiplicativity; rest paper"),
]


def labels_in(pattern):
    out = set()
    for f in glob.glob(os.path.join(P, pattern)):
        out |= set(re.findall(r"\\label\{([^}]+)\}", open(f).read()))
    return out


main_labels = labels_in("sec_*.tex"); supp_labels = labels_in("supp_*.tex")
missing_labels = [r[0] for r in ROWS if r[0] not in main_labels | supp_labels]
missing_names = sorted({n for r in ROWS for n in r[2] if n not in audited})
n_lean = sum(1 for r in ROWS if r[2]); n_paper = sum(1 for r in ROWS if not r[2])
n_main = sum(1 for r in ROWS if r[0] in main_labels and not r[0].startswith("sec:"))
n_supp = sum(1 for r in ROWS if r[0] in supp_labels)
lines = []
for lab, name, ns, rem in ROWS:
    ref = ("\\S\\ref{%s}" % lab) if lab.startswith("sec:") else ("\\ref{%s}" % lab)
    lean = ", ".join("\\lean{%s}" % n.replace("_", "\\_") for n in ns) if ns else "---"
    lines.append(f"{ref} & {name} & {lean} & {rem}\\\\")
tex = ("{\\footnotesize\\setlength{\\tabcolsep}{3pt}\n\\begin{longtable}{@{}l>{\\raggedright\\arraybackslash}p{0.2\\textwidth}>{\\raggedright\\arraybackslash}p{0.44\\textwidth}>{\\raggedright\\arraybackslash}p{0.22\\textwidth}@{}}\n"
       "\\caption{Lean coverage of every numbered result of the paper and of this supplement (S-numbers; names below the namespace \\lean{MTI}; ``---'' means a paper proof only). The last column says which part is machine-checked. Generated and checked against \\anonpath{lean/axioms\\_output.txt}{lean/axioms\\_output.txt} by \\ptscript{lean\\_coverage.py}.}\\label{tab:lean}\\\\\n"
       "\\toprule result & name & Lean declarations & checked part\\\\\\midrule\\endfirsthead\n\\toprule result & name & Lean declarations & checked part\\\\\\midrule\\endhead\n"
       + "\n".join(lines) + "\n\\bottomrule\n\\end{longtable}}\n")
open(os.path.join(P, "tab_lean.tex"), "w").write(tex)
open(os.path.join(P, "coverage_counts.tex"), "w").write(
    "of the %d entries listed there (%d numbered results of the paper, %d of the supplement and the Battleship strip), %d have a machine-checked part and %d are proved on paper only.\n"
    % (len(ROWS), n_main, n_supp, n_lean, n_paper))
out = dict(n_results=len(ROWS), n_main=n_main, n_supp=n_supp, n_with_lean=n_lean, n_paper_only=n_paper,
           n_audited=len(audited), missing_labels=missing_labels, missing_lean_names=missing_names,
           nonstandard_axioms=bad_axioms, decomp_decls=sorted(n for n in audited if n.startswith("Decomp.")))
os.makedirs(os.path.join(H, "out"), exist_ok=True)
json.dump(out, open(os.path.join(H, "out", "lean_coverage.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
