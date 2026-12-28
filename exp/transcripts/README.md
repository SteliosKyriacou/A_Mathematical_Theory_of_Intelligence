# Subject prompts and transcripts (LLM experiments)

All 36 LLM subject sessions of the paper: 8 first-wave Wordle players (`p1`–`p8`), 10 second-wave players
(`q1`–`q4` set O, `q5`–`q7` set R, `q8`–`q10` set M), 2 memorization-probe instances (`probe2022`, `probe2026`) and
16 engineering players (`e*` logic, `h*` control, `v*` hydraulics, `w*` airfoil; instances 1–2 = condition A
reasoning only, 3–4 = condition B code scratchpad).

| file | content |
|---|---|
| `prompts.json` | verbatim task (`goal`) and instructions (`context`) given to each subject, with dispatch time |
| `sessions.json` | model id, provider, reasoning setting, start/end, tokens, tool-call counts, session id; whether the skill index shown to the subject listed the `research-paper-production` skill |
| `<subject>.jsonl` | every message: kickoff, assistant text, the reasoning summary returned by the API, every tool call **with full arguments**, every tool result |
| `audit_transcripts.py` → `audit.json`, `AUDIT.md` | programmatic audit (below) |
| `export_transcripts.py` | one-time export from the local Hermes session store (read-only; the store itself is not public) |

**Model and settings.** Every subject ran `claude-opus-5-5` (Anthropic API, via the Hermes agent harness) on
27 December 2026, with extended reasoning enabled at the harness's `medium` effort setting and `max_tokens` unset;
temperature and other sampling parameters were not set by the harness (provider defaults). The harness's
system prompt (generic agent instructions plus an index of available skills) is not deposited because it contains
unrelated local configuration; its SHA-256 is in `sessions.json`. The task-specific instructions are in `prompts.json`.

**Sanitization.** Cryptographic signatures of the reasoning blocks and UI metadata were dropped. A regex pass for
API-key patterns found nothing to redact. Answers revealed by the referees after each game/submission are kept
(all task sets are public).

## Audit result (all 36 sessions; `python3 audit_transcripts.py`)

* **Network.** No tool call by any subject referenced any host other than `127.0.0.1`/`localhost`; no `file://` URL;
  no mention of `nytimes`. (Searched in every tool call's full arguments, including code written to files.)
* **Files.** Wordle and condition-A engineering subjects made no file access at all (only `curl` to the referee).
  Condition-B subjects read and wrote only inside their own scratch directory
  `~/.hermes/cache/scratch/<id>/`; no path outside it (other scratch directories, the repository, the skills or
  memory directories, referee code, `secrets`) occurs in any tool call. No `../` path occurs.
* **Skills and memory.** No subject called `skill_view`, `skills_list` or a memory tool. Two subjects (h3, h4,
  control B) called `skill_manage` *after finishing* to save their strategy as a skill (disclosed in the paper; the
  skills were deleted before the next batch). The skill index shown to the 16 engineering subjects (system prompt
  hash `f307b2…`) listed the study-describing skill `research-paper-production` by its one-line description
  ("Use when asked to produce a full research paper."); the index shown to the Wordle subjects (hash `2c8d36…`) did not.
* **Tools.** Wordle and condition-A subjects used only the `terminal` tool. Condition-B subjects used `terminal`,
  `write_file`, `patch`, `execute_code` (e3, once) and `process_manage` (to wait for their own background jobs).
  The probes made no tool calls.
* **Ground-rule deviations (instruction-only rules).** First wave: p2, p4 and p6 sent the opener `crane` to all five
  of their games in one shell loop, and p1, p3, p4, p5 occasionally chained the next game's opener after a solve
  (9 calls). Engineering A: one empty shell loop before a single `curl` (e1, h2), two `curl` calls in one command
  (v1, 2 calls). None of these can reveal more about a hidden world than the same requests sent one by one.
* **Ordering.** Hydraulics v3's first referee request (03:49:49 UTC) came after v4's last (03:40:20 UTC); v3 did not
  access v4's directory.

Limitations: the audit covers what subjects requested through their tools; enforcement was by instruction, not by
sandboxing (curl could have reached `file://` paths or the internet). Future runs should restrict network egress to
the referee and use a fresh skills directory.
