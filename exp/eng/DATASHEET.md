# Datasheet: hidden-world engineering design tasks (release v2)

Format after Gebru et al., *Datasheets for Datasets* (CACM 64(12), 2021). The "dataset" is a set of task
generators with four published pilot task sets (20 tasks per family), their referee logs, reference-agent
outputs and the transcripts of the 16 pilot subjects.

## Motivation
* **Purpose.** Evaluate how agents turn a small budget of chosen experiments on a hidden but precisely modelled
  system into a design that meets a specification, with quantities (blind value s0, worst-case information R_max,
  attainable control, acquisition/conversion split) computable from the rules.
* **Creators.** Stylianos Kyriacou (https://stylianoskyriacou.ai/) with Claude (Anthropic) agents acting under their direction (see the
  paper's contribution table). No external funding.

## Composition
* **Instances.** A task = (hidden world θ, specification, experiment budget K). Families: logic (6-input Boolean
  functions from a random-circuit prior), control (stable SISO plants, continuous prior), hydraulics (163,800
  network conditions, conditioned on feasibility), airfoil (225 flow conditions; per-task specifications).
* **Pilot sets.** 20 tasks per family, public answer keys `exp/eng/*/secrets/tasks.json`, generated from public
  seeds 2027 + family offset + task index. They are NOT fresh tests for systems trained after their publication.
* **Fresh sets.** Any number, from private seeds (`exp/eng/fresh_set.py`); fresh airfoil sets are
  feasibility-conditioned (every task winnable), pilot airfoil tasks are not (6 of 20 unwinnable).
* **Labels.** The hidden world and, where useful, oracle designs (control) or counts of successful designs
  (hydraulics). Success is computed by the referee's simulator; there is no human labelling.
* **Other data.** Referee logs (`exp/eng/*/data/*.jsonl`), reference-agent runs, calibration outputs, and the 16
  subject transcripts with an audit (`exp/transcripts/`).
* **Personal or sensitive data.** None. Subjects were AI instances; transcripts contain local file paths of the
  host and the harness's tool outputs; the harness's generic system prompt is not included (its hash is).
* **Third-party content.** The airfoil table is output of MIT XFOIL 6.99 (GPL; only output is redistributed; the
  build script downloads the source). Hydraulics validation used EPANET 2.2 via WNTR; airfoil validation uses
  published NACA measurements (NASA TM-4074; Abbott & von Doenhoff). `data/xfoil_table.jsonl` contains 38 extra
  rows (Re = 6e5, 1.6e6) from a pilot grid; they are ignored by the table builder.

## Collection process
* Task generators are deterministic functions of a seed; priors and simulators are stated in the rules served by
  each referee (`GET /rules`). Pilot runs: 27 December 2026, model `claude-opus-5-5`, two conditions (reasoning
  only; private code scratchpad), 2 instances per condition and family, enforcement by instruction plus a
  programmatic transcript audit (no sandbox).
* Subjects were told they were solving design tasks on a local server, not that they were part of a study.

## Preprocessing
* XFOIL polars were tabulated once with a fixed protocol and frozen; isolated non-converged points (gaps of at
  most 0.5 deg) are filled by linear interpolation in angle (583 points), everything else is "not converged".
* The logic prior is tabulated from 10^9 generator draws (`logic/out/prior_table.npz`).

## Uses
* **Intended.** Evaluating agents (AI or human) on budgeted experimentation and design; studying the effect of
  tools, budgets and noise; contamination tests at budgets where the information ceiling binds.
* **Not intended.** Ranking models from the pilot (one model, two instances per arm); claims about open-ended
  scientific discovery or real engineering practice; training on the public keys and then reporting results on
  the public sets as fresh tests.
* **Known limitations.** Official budgets are saturated by a tool-using agent (use the ladders and tiers);
  control has no external numerical cross-check; airfoil realism is validated at Re >= 2e6 only; the airfoil
  simulator cannot be reproduced by players without XFOIL; the pilot referee rules (v1) describe the nominal
  bit count as "worst-case information" (corrected in rules v2).

## Distribution
* Repository: https://github.com/SteliosKyriacou/A_Mathematical_Theory_of_Intelligence (directory `exp/eng/`).
* Licence: to be stated at release (none granted before then). XFOIL output is subject to XFOIL's GPL terms as
  applicable to output; WNTR is BSD-licensed; NACA data are US-government publications.
* History: raw third-party puzzle files of an unrelated study were purged from the repository history on
  27 December 2026 (force-push); old commit hashes may persist in hosting caches.

## Maintenance
* Maintainer: the author(s) (issues on the repository). Versions are tagged; rules versions are reported by
  `/health` (`rules_version`, `rules_sha256`). Errata and corrections are recorded in the paper's response
  letters (`reviews/`) and in the family READMEs.
