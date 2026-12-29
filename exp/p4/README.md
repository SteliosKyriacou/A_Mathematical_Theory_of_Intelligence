# P4 experiments: the price of computation

**Results of the full sweep (28 Dec 2026): `RESULTS.md`** (effort sweep on Battleship T / logic p4e / airfoil A0,
airfoil simulator-budget cells A/B/C on the fresh set p4a, §5 diagnostic, N = 0 certificate; 172 USD).

## Components

| what | where | status |
|---|---|---|
| airfoil simulator-budget family, referee 127.0.0.1:8796 (unit `mti-eng-airfoil-sim`) | `exp/eng/airfoil_sim/` (README there) | live; end-to-end test 16/16 PASS; reference curves done |
| logic referee for the effort sweep, fresh set p4e, token auth, 127.0.0.1:8797 (unit `mti-eng-logic-p4`) | unmodified `exp/eng/logic/referee.py`; set commitment in `COMMITMENTS.md` | live |
| Battleship set T (information-limited candidate) | P3 referee 127.0.0.1:8790 (untouched; subjects POST with new ids, driver only GETs /state) | in use by pilot only |
| effort / token sweep driver | `run_effort.py` | pilots done (below) |
| subject prompts (logic A; airfoil A/B/C) | `prompts.py` | piloted |

## Effort sweep design (`run_effort.py plan`)

Model `claude-opus-5-5`, reasoning effort ∈ {low, medium, high, xhigh, max} (Hermes `--reasoning`; the Anthropic
adapter sends adaptive thinking with that effort; all five levels accepted for this model), harness of P3
(`exp/p3/multimodel/run.py`: clean `sandbox` profile, scrubbed env, `-t terminal --max-turns 250`).

* Battleship T, condition A (P3 prompt tA1): 4 sessions per level (t01–05, t06–10, t11–14, t15–18), players
  `x<k>tA<j>` with k = 1..5 for low..max.  (P3 already has medium: m7tA1–4.)
* Logic p4e, condition A (P2 prompt e1 + token header): 2 sessions per level (lg01–10, lg11–20), players `x<k>lA<j>`.
* Airfoil_sim at medium effort: condition A (N = 0), B (N = 0, scratchpad, no XFOIL), C (scratchpad + N ∈ {1, 4,
  16}), 2 sessions of 12 tasks each, players `y<cond><N>s<j>`; extend to the N ladder {0,1,2,4,8,16,32} as budget allows.
  For the evaluation, generate a fresh airfoil_sim set (`COMMITMENTS.md`) and point the unit at it.
* Run: `run_effort.py run --family bs --efforts low,high --jobs 4` etc. (≤ 6 concurrent).  Resume of interrupted
  sessions is not automated (the driver reports `needs_resume`; P3's resume prompt can be reused).

## Token logging (where the numbers come from)

Hermes writes one row per session to `~/.hermes/profiles/sandbox/state.db`, table `sessions`
(`input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, reasoning_tokens, api_call_count,
tool_call_count, estimated_cost_usd, model_config.reasoning_config`), a per-model breakdown in
`session_model_usage`, and the messages in `messages` (assistant `reasoning` = the thinking text returned by the API).
`run_effort.token_record(session_id)` reads all three; each driver record in `sessions.jsonl` adds wall time,
referee progress before/after and per-task averages.  `run_effort.py tokens <session_id>` prints the record of any
sandbox session.

**Limitation:** with the Anthropic provider `reasoning_tokens` is always 0: the API bills thinking inside
`output_tokens` and returns only a summarised thinking text.  The effort measure is therefore `output_tokens`
(thinking + visible text + tool-call arguments); `visible_thinking_chars` and `messages_with_thinking` are secondary
proxies.  Input-side cost is dominated by `cache_read_tokens` (the transcript is re-read every API call).

## Pilot (28 Dec 2026, effort low, one short session per task type, players test_*; excluded from analysis)

| player | task | result | wall s | output tok | cache-read tok | API calls | cost USD | visible thinking chars |
|---|---|---|---|---|---|---|---|---|
| test_p4bs_low | Battleship t01 (A) | won, 19 shots, 15 questions | 88.8 | 5248 | 319,063 | 25 | 0.268 | 3622 |
| test_p4lg_low | logic lg01 (A, token auth) | fail (8 rows wrong; 15/16 queries) | 42.6 | 3462 | 65,788 | 9 | 0.140 | 1160 |
| test_p4afA_low | airfoil as01, A (N=0) | success, 0 calls (1410, α=2.75) | 29.6 | 1270 | 21,003 | 4 | 0.056 | 745 |
| test_p4afB_low | airfoil as01, B (N=0) | success, 0 calls (1410, α=2.75) | 33.1 | 1640 | 28,465 | 5 | 0.068 | 741 |
| test_p4afC_low | airfoil as01, C (N=4) | success, 1 call (1410, α=2.75) | 23.5 | 1130 | 31,781 | 6 | 0.068 | 485 |

Token logging works end to end (all fields populated; `reasoning_tokens` = 0 as explained).  Transcript audit of
the pilots (tool-call commands): no file reads, no `repos` paths, no XFOIL; python used only in B and C
(allowed).  as01 is NOT solved by the textbook reference design (only as18 and as20 are; the theory-ranked enumeration
needs more calls on as01), yet all three conditions submitted a successful design with at most one call: the
model's blind (N = 0) success may sit well above s0_tat = 0.035, which is the first thing the sweep will measure
(one task, n = 1, no inference).
