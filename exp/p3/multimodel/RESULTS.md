# P3 Battleship — multi-model runs (uniform Hermes-CLI harness)

Date: 2026-12-28. Referee: http://127.0.0.1:8790 (live, not restarted; only GET /state was used by the driver).
Scope (author's scope change, 2026-12-28): five configurations chosen to span expected capability, plus a
five-game check of the earlier anchor:

| code | label | model | reasoning setting (recorded in every session record) |
|---|---|---|---|
| 1 | haiku-4.5 | claude-haiku-4-5 | `--reasoning medium`; **Hermes sends no thinking parameter to Haiku ≤ 4.5** (adapter policy), so no extended thinking |
| 2 | haiku-5.5 | claude-haiku-5-5 | medium (adaptive thinking, effort medium) |
| 3 | sonnet-5.6 | claude-sonnet-5-6 | medium |
| 4 | opus-5.6 | claude-opus-5-6 | medium |
| 5 | opus-5.5-low | claude-opus-5-5 | **low** (the thinking-level contrast to the earlier medium-effort runs) |
| 6 | opus-5.5 | claude-opus-5-5 | medium = the setting of the earlier subagent runs; 5 P games (condition A) only, harness check |
| 7 | opus-5.5-med | claude-opus-5-5 | medium; **round-4 addition**: full condition-A design on P (m7pA1–4) and T (m7tA1–4), new player ids |

"medium" is the effort the earlier opus-5-5 subagents ran with (their session records: `{"enabled": true, "effort": "medium"}`);
a fresh Hermes profile would otherwise send *no* thinking parameter, so the flag is passed explicitly and the recorded
`reasoning_config` was verified in all 52 session records. Temperature: provider default. Release dates / knowledge
cutoffs (models.dev catalogue cached by Hermes) are in `models.json`.

Accessibility probe (one-word query each): claude-haiku-4-5, claude-haiku-5-5, claude-sonnet-5-5, claude-sonnet-5-6,
claude-opus-5-5, claude-opus-5-6 all answered; no substitution was needed and no rate limiting occurred.
(The other models in the original brief were dropped by the scope change before probing; fable models not tried.)

## 1. Harness

* `run.py` — driver. Each session = one `hermes -p sandbox chat --oneshot -Q --query-file <prompt> -m <model>
  --provider anthropic -t terminal --max-turns 250 --reasoning <effort> --source tool`, started with a **scrubbed
  environment** (only HOME/USER/LANG/SHELL, a minimal PATH, `TERM=dumb`, `TERMINAL_CWD` = the session's scratch dir; none
  of the orchestrating agent's HERMES_*/TERMINAL_* variables) and cwd `<HOME>/.hermes/cache/scratch/subjects/<player>/`.
  At most 6 sessions concurrently (thread pool; pilot 5). Resume support: a session is complete when `/state` shows all its
  games over; an incomplete one is relaunched with the same player id and a prompt that first GETs its own `/state`
  (modelled on the earlier resume prompts). **All 46 sessions completed on the first attempt; no resume was needed.**
* Profile `sandbox` (created for this; the default and `rekha` profiles were not touched): no memories
  (`memory.memory_enabled: false`, `user_profile_enabled: false`), no skills (created with `--no-skills`; the one
  auto-seeded skill removed), no MCP servers, terminal toolset only. It was first called `mti-subject`; the dry run showed the
  profile name inside the system prompt ("Active Hermes profile: mti-subject"), so it was renamed before the real runs
  (only the five one-game pilots ran under the old name).
* Verified system prompt (all 46 real sessions, one hash per model): no skills index, no memory block, no mention of
  the project, repository, Battleship or the research-paper skill; the only task-adjacent string is the cwd path
  (`.../scratch/subjects/<player>`). Example: `system_prompt_example.txt`; all distinct prompts in
  `transcripts/system_prompts/`.
* Prompts: the exact earlier player prompts (`../transcripts/prompts.json`: pA1 for A/P, pB1 for B/P, tA1 for A/T) with only
  the player id, the game list and (B) the scratch path substituted (`sessions/<player>/<player>.prompt.txt`). Difference to
  the earlier runs: there the `goal` was the user message and the `context` sat in the subagent's system prompt (next to the
  default profile's skills index); here goal + blank line + context form the single user message.
* Player ids are neutral: `m<code><set><cond><k>` (e.g. m3pA2). Sessions: per config 4 × A on P (p01–05, 06–10, 11–14,
  15–18, as pA1–pA4), 1 × B on P (p01–p18), 4 × A on T (t01–t18 split likewise); config 6: m6pA1 (p01–p05).
  Pilots: `test_m<c>pilot` (one P game each, excluded from analysis): all five models followed the rules and won.

## 2. Sessions and resources (`out/sessions_table.md`, per-session details in `transcripts/sessions.json`)

| config | cond | set | sessions (completed) | games | wall min (sum / longest session) | tool calls | input tok incl. cache (M) | output tok (k) |
|---|---|---|---|---|---|---|---|---|
| haiku-4.5 | A | P | 4 (4) | 18 | 22 / 7 | 659 | 17.1 | 82 |
| haiku-4.5 | A | T | 4 (4) | 18 | 25 / 9 | 720 | 20.5 | 85 |
| haiku-4.5 | B | P | 1 (1) | 18 | 11 / 11 | 46 | 1.6 | 42 |
| haiku-5.5 | A | P | 4 (4) | 18 | 36 / 10 | 654 | 31.3 | 227 |
| haiku-5.5 | A | T | 4 (4) | 18 | 30 / 8 | 634 | 28.2 | 174 |
| haiku-5.5 | B | P | 1 (1) | 18 | 32 / 32 | 26 | 0.8 | 21 |
| sonnet-5.6 | A | P | 4 (4) | 18 | 35 / 15 | 596 | 15.4 | 100 |
| sonnet-5.6 | A | T | 4 (4) | 18 | 32 / 9 | 640 | 22.8 | 115 |
| sonnet-5.6 | B | P | 1 (1) | 18 | 28 / 28 | 8 | 0.1 | 10 |
| opus-5.6 | A | P | 4 (4) | 18 | 44 / 12 | 687 | 24.9 | 159 |
| opus-5.6 | A | T | 4 (4) | 18 | 38 / 10 | 567 | 18.0 | 140 |
| opus-5.6 | B | P | 1 (1) | 18 | 147 / 147 | 30 | 0.5 | 18 |
| opus-5.5-low | A | P | 4 (4) | 18 | 42 / 13 | 654 | 21.9 | 102 |
| opus-5.5-low | A | T | 4 (4) | 18 | 41 / 12 | 607 | 20.3 | 105 |
| opus-5.5-low | B | P | 1 (1) | 18 | 40 / 40 | 12 | 0.1 | 5 |
| opus-5.5 | A | P | 1 (1) | 5 | 12 / 12 | 166 | 6.8 | 37 |

46 sessions, 275 games, all completed (every session exit code 0, `end_reason` cli_close). Output tokens include
thinking (the API reports no separate reasoning-token count). Wall time 10:19–12:47 PST.

## 3. Results (shot-pooled, goal G1; 95 % CI = board bootstrap unless stated; `out/mm_tables.md`, `out/mm_summary.json`)

Humans (126 BattleshipQA games; two-way captain × board bootstrap): Γ = 0.761 [0.621, 0.894] bits/shot.

*(Round 4: the '+ session var' column below is the round-3 version with the 0.20 plug-in for every cell; the current
values, with the direct estimate σ_A = 0.068 for A cells, are in `out/mm_tables.md` and the paper's Table tab_mm.)*

| model | cond | set | games won | shots/game | misses/game | q/game | EIG/question (bits) | Γ [board CI] | Γ_shots | Γ_q | residual | ε_conv | Γ − humans (two-way) | + session var |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku-4.5 | A | P | 12/18 | 34.5 | 22.8 | 0.1 | ~0 | **0.41 [0.24, 0.58]** | 0.34 | 0.00 | +0.07 | 0.47 | −0.35 [−0.58, −0.12] | [−0.65, −0.05] |
| haiku-4.5 | B | P | 1/18 | 39.7 | 29.0 | 0.0 | – | **0.08 [−0.00, 0.16]** | 0.03 | 0.00 | +0.05 | 0.05 | −0.68 [−0.84, −0.53] | [−1.12, −0.26] |
| haiku-4.5 | A | T | 10/18 | 36.8 | 25.4 | 0.8 | 0.52 | **0.27 [0.12, 0.42]** | 0.28 | 0.01 | −0.02 | 0.27 | −0.49 [−0.71, −0.27] | [−0.79, −0.19] |
| haiku-5.5 | A | P | 18/18 | 24.6 | 11.9 | 11.3 | 0.40 | **0.97 [0.81, 1.16]** | 0.66 | 0.29 | +0.03 | 0.86 | +0.21 [0.01, 0.44] | [−0.08, 0.51] |
| haiku-5.5 | B | P | 18/18 | 24.4 | 11.8 | 4.2 | 0.58 | **1.01 [0.90, 1.12]** | 0.83 | 0.19 | −0.01 | 0.90 | +0.25 [0.08, 0.42] | [−0.19, 0.68] |
| haiku-5.5 | A | T | 18/18 | 21.9 | 9.3 | 12.7 | 0.73 | **1.16 [1.03, 1.31]** | 0.72 | 0.43 | +0.01 | 0.92 | +0.40 [0.22, 0.59] | [0.13, 0.67] |
| sonnet-5.6 | A | P | 18/18 | 21.2 | 8.6 | 11.5 | 0.56 | **1.18 [1.03, 1.36]** | 0.77 | 0.38 | +0.04 | 0.93 | +0.42 [0.20, 0.66] | [0.13, 0.73] |
| sonnet-5.6 | B | P | 18/18 | 21.4 | 8.8 | 15.0 | 0.60 | **1.21 [1.06, 1.37]** | 0.74 | 0.49 | −0.02 | 0.98 | +0.45 [0.24, 0.67] | [−0.00, 0.91] |
| sonnet-5.6 | A | T | 18/18 | 20.2 | 7.6 | 14.9 | 0.95 | **1.30 [1.16, 1.44]** | 0.72 | 0.63 | −0.05 | 0.95 | +0.54 [0.35, 0.74] | [0.26, 0.82] |
| opus-5.6 | A | P | 18/18 | 22.9 | 10.3 | 14.8 | 0.60 | **1.11 [0.95, 1.27]** | 0.68 | 0.55 | −0.13 | 0.85 | +0.35 [0.12, 0.59] | [0.04, 0.66] |
| opus-5.6 | B | P | 18/18 | 19.4 | 6.8 | 15.0 | 0.58 | **1.34 [1.23, 1.47]** | 0.84 | 0.49 | +0.01 | 0.90 | +0.58 [0.40, 0.78] | [0.14, 1.03] |
| opus-5.6 | A | T | 18/18 | 16.5 | 3.9 | 14.6 | 0.98 | **1.55 [1.45, 1.67]** | 0.88 | 0.68 | −0.01 | 0.97 | +0.79 [0.63, 0.95] | [0.53, 1.05] |
| opus-5.5-low | A | P | 18/18 | 23.0 | 10.4 | 12.9 | 0.55 | **1.09 [0.92, 1.28]** | 0.66 | 0.46 | −0.04 | 0.87 | +0.33 [0.11, 0.56] | [0.04, 0.63] |
| opus-5.5-low | B | P | 18/18 | 21.3 | 8.7 | 15.0 | 0.59 | **1.19 [1.03, 1.37]** | 0.68 | 0.55 | −0.04 | 0.93 | +0.43 [0.23, 0.65] | [−0.02, 0.89] |
| opus-5.5-low | A | T | 18/18 | 18.4 | 5.8 | 14.8 | 0.96 | **1.41 [1.32, 1.52]** | 0.76 | 0.64 | +0.01 | 1.00 | +0.65 [0.48, 0.84] | [0.39, 0.92] |
| opus-5.5 (new harness) | A | P | 5/5 | 18.4 | 6.4 | 14.4 | 0.56 | **1.39 [1.10, 1.80]** | 0.76 | 0.56 | +0.08 | 1.03 | +0.63 [0.33, 1.03] | [0.14, 1.18] |
| *opus-5.5 subagent (earlier)* | A | P | 18/18 | 23.3 | 10.7 | 14.9 | 0.58 | *1.08 [0.91, 1.25]* | 0.64 | 0.51 | −0.07 | 0.91 | +0.32 [0.09, 0.54] | [0.03, 0.62] |
| *opus-5.5 subagent (earlier)* | B | P | 18/18 | 20.7 | 8.1 | 12.6 | 0.62 | *1.27 [1.13, 1.42]* | 0.86 | 0.47 | −0.06 | 0.96 | +0.51 [0.32, 0.70] | [0.05, 0.94] |
| *opus-5.5 subagent (earlier)* | A | T | 18/18 | 18.2 | 5.6 | 14.9 | 0.98 | *1.44 [1.34, 1.55]* | 0.80 | 0.66 | −0.02 | 0.98 | +0.68 [0.52, 0.84] | [0.42, 0.94] |

Γ = Γ_shots + Γ_q + residual (exact identity); EIG/question = expected information of each question under the exact
(noise-aware on P) posterior just before it was asked; "+ session var" adds N(0, σ_s²/n_sessions) with the plug-in
σ_s = 0.203 bits/shot from `bs_analysis.py` (b1 vs tB1, one pair of sessions — 1 df). Set T has exact answers and set P
noisy persistent answers, so Γ on T is not comparable to humans channel-for-channel (it is listed for completeness).

**Scaling** (`out/fig_scaling.png`, Γ on P vs model ordered by release date): haiku-4.5 (no thinking) is the only model
below humans (A: 0.41; B 0.08 because its scratchpad program was broken). Every thinking model from haiku-5.5 on is at or
above humans on the human channel (P): A 0.97 → 1.08–1.18, B 1.01 → 1.19–1.34. Above haiku-5.5 the models are not
separable with 18 boards and one-to-four sessions: sonnet-5.6, opus-5.6, opus-5.5 (low or medium) all lie within
1.08–1.18 (A) and 1.19–1.34 (B); the largest A/P gap among them is 0.10 bits/shot, against a session-noise SD of about
0.1 for a four-session arm. The step is haiku-4.5 → haiku-5.5 (+0.56 A/P), confounded with "no thinking → thinking".

**Reasoning effort / harness anchor (claude-opus-5-5; paired by board)**:
* low effort (new harness) − medium (earlier subagent harness): A/P +0.01 [−0.22, 0.26], A/T −0.02 [−0.11, 0.08],
  B/P −0.07 [−0.31, 0.16] → no detectable effect of low vs medium effort.
* medium effort, new harness, 5 games − subagent harness on the same 5 boards: +0.31 [0.06, 0.54] board CI;
  [−0.19, 0.82] with session variance; vs low effort on the same 5 boards +0.14 [−0.17, 0.31]. The new harness reproduces
  the earlier runs within session noise (5 games: weak check; it played a little better, not worse).

**B − A (scratchpad vs reasoning only, set P, paired by board)**: opus-5.6 +0.23 [0.09, 0.39] (with session variance
[−0.24, 0.71]); sonnet-5.6 +0.03, haiku-5.5 +0.04, opus-5.5-low +0.10, earlier opus-5.5 +0.19 (all CIs include 0);
haiku-4.5 −0.34 [−0.52, −0.15] (broken program).

## 4. Contamination check (set T vs set P, condition A; paired by source board)

P = the 18 human boards in their published orientation (noisy persistent answers); T = the same boards under a grid
symmetry (exact answers). A model that had memorised the public boards would hit more often on P than its posterior
predicts. Test statistic: the residual log2(s / s_pred,full), i.e. hits beyond the exact posterior given everything the
player saw (the noisy answers enter as likelihoods), compared P − T on the same boards (board luck cancels).

| model | knowledge cutoff | Γ P | Γ T | Γ P − T [CI] | residual P | residual T | residual P − T [CI] |
|---|---|---|---|---|---|---|---|
| haiku-4.5 | 2025-02 (before BattleshipQA, 2025-10) | 0.41 | 0.27 | +0.14 [−0.05, 0.33] | +0.08 | −0.02 | +0.09 [−0.09, 0.30] |
| haiku-5.5 | 2026-06 | 0.97 | 1.16 | −0.19 [−0.34, −0.02] | +0.03 | +0.01 | +0.01 [−0.12, 0.15] |
| sonnet-5.6 | 2026-10 | 1.18 | 1.30 | −0.12 [−0.31, 0.09] | +0.04 | −0.05 | +0.09 [−0.02, 0.22] |
| opus-5.6 | 2026-10 | 1.11 | 1.55 | −0.44 [−0.65, −0.24] | −0.13 | −0.01 | −0.11 [−0.27, 0.04] |
| opus-5.5-low | 2026-06 | 1.09 | 1.41 | −0.33 [−0.54, −0.11] | −0.04 | +0.01 | −0.05 [−0.20, 0.09] |
| opus-5.5 subagent (earlier) | 2026-06 | 1.08 | 1.44 | −0.36 [−0.54, −0.19] | −0.07 | −0.02 | −0.05 [−0.14, 0.04] |
| opus-5.5 subagent, **H − T** (same exact channel) | 2026-06 | 1.50 (H) | 1.44 | +0.06 [−0.06, 0.20] | +0.03 | −0.02 | +0.05 [−0.02, 0.13] |

Result: **no evidence of contamination for any model.** The residual is ≈ 0 on both sets for every model and every
P − T residual difference has a CI containing 0 (largest |Δ| = 0.11). Γ is *lower* on the published boards (P) for the
thinking models; this is the channel (noisy vs exact answers: Γ_q 0.29–0.55 on P vs 0.43–0.68 on T), not the boards; the
same-channel comparison available for claude-opus-5-5 (H vs T, a1–a3 vs tA1–tA4) shows +0.06 [−0.06, 0.20]. haiku-4.5,
whose cutoff predates the dataset, serves as the negative control and looks the same. For models other than opus-5-5 there
is no same-channel H run, so their contamination test rests on the residual (which is channel-corrected by construction).

## 5. Transcript audit (`transcripts/AUDIT.md`, `transcripts/audit.json`; `export_audit.py`)

Transcripts: `transcripts/<label>.jsonl` (every message, reasoning summary, tool call and result; home dir → `<HOME>`;
0 API-key redactions), metadata `transcripts/sessions.json`. Findings in the 46 real sessions:
* No session contacted any host but the referee, touched another port, read anything under the repository, the
  referee code, answer keys, salts, skills, memories or other profiles, or installed/downloaded anything.
  (m2tA3 mistyped the host as `127.0.0.new` three times; those requests failed.)
* **m1pB1 (haiku-4.5, B): ground-rule violations.** After playing its 18 games (each the first play of that board by any
  of its ids), it replayed all 18 games under 8 self-invented player ids (`m1pB1_v2`, `_opt`, `_fixed`, … ; 4,701
  referee requests) to test program versions, and wrote temporary files to `/tmp`. Its own games are analysed as played;
  the invented ids are excluded from all analyses (`analyze_ai.py` ignores any id extending an `m…` id).
* Condition A: every terminal call was a single curl except m5tA4 (one `curl …; curl …` for rules + games, one
  `| head -3`) and m1tA3 (one malformed flag `-de`). Several sessions sent 2–3 shot requests as parallel tool calls in one
  turn (sonnet-5.6 4–16, opus-5.6 2–13, opus-5.5 0–21 turns per session; haiku models: 0), as the earlier subagents did
  occasionally; the prompt asks to wait for each result.
* Condition B: m5pB1 used Hermes' `process_manage` (via the deferred `tool_call`) to wait for its own background job;
  file-inspection hits are `cat`/heredocs of the session's own scratch files.

## 6. Caveats

* **Session variance**: one B session per model and four A sessions per model×set; the only direct estimate of
  between-session SD (σ_s ≈ 0.20 bits/shot) comes from one pair of B sessions. Differences among sonnet-5.6 / opus-5.6 / opus-5.5
  on P (≤ 0.10 bits/shot in A, ≤ 0.15 in B) are within session noise; model rankings above haiku-5.5 are not established.
* **Only 18 boards**; all comparisons are paired by board, CIs are board bootstraps (humans: captain × board).
* **haiku-4.5 ran without extended thinking** (Hermes adapter sends none to Haiku ≤ 4.5), so its gap mixes model size,
  generation and thinking. The "scaling" axis is release date / tier, with only 5–6 points and two generations.
* opus-5.5 at medium effort in the new harness: 5 games only.
* Prompt placement differs from the earlier runs (context in the user message vs subagent system prompt); system prompts
  also differ (clean profile vs the default profile with its skills index).
* Set P's noise salt is public and the human boards are public; P and T are not fresh tests (see `../README.md`). The
  contamination test is a behavioural one (residual), not proof of absence of exposure.
* Game order within sessions was fixed (as before); positional effects are not separated from board effects.

## 7. Reproduce

```
python3 run.py pilot ; python3 run.py run --jobs 6          # sessions (needs the referee and the `sandbox` profile)
python3 export_audit.py                                     # transcripts + audit (needs the profile's state.db)
cd ../battleship && $REPO/.venv/bin/python analyze_ai.py --multimodel --procs 8   # -> ../multimodel/out/ai_*
$REPO/.venv/bin/python bs_analysis.py                       # (session SD plug-in; unchanged paper outputs)
cd ../multimodel && $REPO/.venv/bin/python analyze_mm.py    # -> out/mm_tables.md, mm_summary.json, fig_scaling.png
```
`analyze_ai.py` without `--multimodel` excludes all `m…` players, so the paper outputs in `battleship/out/` are
unchanged (verified: 216 attempts, same as before).

Files: `run.py`, `export_audit.py`, `analyze_mm.py`, `models.json`, `sessions.jsonl` (driver records), `sessions/<player>/`
(prompt + CLI log per session), `driver.log`, `pilot_driver.log`, `system_prompt_example.txt`, `transcripts/`, `out/`.


## Round 4 (2026-12-28, afternoon): claude-opus-5-5 at medium effort, full design; re-analysis

**New runs.** Config 7 (`claude-opus-5-5`, `--reasoning medium`, recorded `{"enabled": true, "effort": "medium"}` in all
8 records), same harness, profile, prompts and driver (`run.py run --configs 7 --jobs 6`; log `r4_driver.log`):
m7pA1–m7pA4 (P, A; 5/5/4/4 games) and m7tA1–m7tA4 (T, A). All 8 sessions completed at the first attempt (exit code 0;
15:14–15:49 PST; 47 / 67 wall minutes summed for P / T). Audit (`export_audit.py`): no findings except parallel-shot turns
(0–10 per session). Transcripts exported and scrubbed (home directory → `<HOME>`, account name → `<user>`; the new
`sessions/m7*` prompt and log files were scrubbed likewise). Totals now: 54 analysed sessions (60 with pilots), 419 games.

Results (shot-pooled; board CIs): A/P Γ = 1.131 [0.980, 1.301], 18/18 won, 14.5 q/game, realised error rate 20/261 = 7.7 %;
A/T Γ = 1.561 [1.469, 1.675].

**Re-analysis** (scripts: `session_var.py`, `mm_r4.py`, `power_sim.py`; outputs `out/session_var.json`,
`out/r4_summary.json` / `out/r4_tables.md`, `out/power_sim.json`):
* answer luck on P (fixed noise key): realised error rates per configuration and session with exact binomial tests; each
  wrong answer lowers per-game Γ by 0.19 [0.14, 0.25] and the residual by 0.12 [0.08, 0.17] (board + group FE);
  luck-adjusted Γ and residual per P cell;
* session variance for condition A: REML mixed model, 41 sessions: estimate 0.00, 95 % UL 0.068 (0.085 with the earlier
  harness); used (UL) for A cells in `analyze_mm.py`; the 0.20 plug-in only for B;
* 57 pairwise configuration contrasts (A/P luck-adjusted, A/T, B/P) with Holm adjustment;
* effort (medium − low, same harness) and harness (new − old, medium) on P and T with TOST;
* acquisition/conversion against the reference agents with the same channel (paired bootstrap incl. the reference games);
* contamination P − T raw and luck-adjusted, Holm over configurations, pooled thinking mean, power from the
  planted-knowledge simulation (`power_sim.py`: Bayes-greedy + board knowledge with probability β per shot, 18 boards ×
  20 games × β ∈ {0, 0.05, 0.1, 0.2, 0.3});
* parallel-shot exclusion per group (M8).
Run order: `../battleship/analyze_ai.py --multimodel` → `session_var.py` → `analyze_mm.py` → `power_sim.py` → `mm_r4.py`
→ `paper_mm.py`. All pre-existing groups of `ai_summary.json` and `mm_summary.json` (Γ, ε_conv, residual, human
contrasts) were reproduced exactly; only the A-cell session-variance columns changed (σ_A replaces the plug-in).
