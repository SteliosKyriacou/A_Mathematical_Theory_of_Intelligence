# P2x finalisation: remaining steps (written as a checkpoint; delete when done)

Done: adopt (h2aB2), cost ($263.95), audit (out/AUDIT.md, INCIDENTS 4-7), reveal of all five sets (verified MATCH,
COMMITMENTS.md, revealed/), referees stopped+disabled, analysis code (analyze_p2x.py: ceiling tests, sensitivity,
pooled ranking), summary figures (make_figs_p2x.py), P2d gallery (cfd_figs.py gallery).

Running / to do:
1. `analyze_p2x.py --fam-analysis --families airfoil --workers 14` (lazy XFOIL; out/analysis/airfoil/per_game.json).
2. `hydraulics_post.py --cmax 1000 --workers 4` (SIGSTOPped while airfoil runs; resume with kill -CONT).
3. `cfd_figs.py designs` (figs/cfd/).
4. Then: `analyze_p2x.py` (no flags) → out/results_final.json; `make_figs_p2x.py`; `write_results.py` → RESULTS.md;
   commit `-- exp/p2x exp/eng/airfoil_bez deploy` and push.
