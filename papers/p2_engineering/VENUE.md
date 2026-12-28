# P2 — venue notes: TMLR submission, anonymity and supplementary material

**Venue.** Transactions on Machine Learning Research (TMLR), anonymous mode of the official `tmlr.sty`
(`main_submission.tex` → `main_submission.pdf`). TMLR's January-2027 policies (submission fee, author quotas,
declaration of key claims) are summarized in `papers/p3_human_vs_agent/VENUE.md`; P2 and P3 share the author quota.

## What is uploaded
* **Only `main_submission.pdf`.** Do not upload LaTeX sources: `main.tex` contains the author's name, affiliation
  and URL in the `\else` branch of `\ifsubmission`, and `app_details.tex` the name in the CRediT table.
* Anonymity of the PDF is checked on every build (decompressed text and metadata; see `reviews/round4/p2/RESPONSE.md`).
* The anonymized companion P1 (`papers/p1_theory/main_anon.pdf`, `supplement_anon.pdf`) is rebuilt by the P1 owner;
  check its build time is later than the last `papers/p1_theory/refs.bib` change before supplying it.

## Anonymized code and data archive (to be built before upload; author)
The repository itself is not anonymous. If a code archive is supplied for review, build it from a clean export
and scrub the author's identity. Tracked files under `exp/` containing the home path `/home/stelios`
(`git grep -l /home/stelios -- exp/`, 19 files at round 4):

```
exp/eng/airfoil/out/xfoil_selftest.json
exp/eng/control/data/run_refs.log
exp/eng/logic/out/difftest.json
exp/out/ai_report.md
exp/transcripts/audit.json
exp/transcripts/audit_transcripts.py
exp/transcripts/e3.jsonl
exp/transcripts/e4.jsonl
exp/transcripts/h3.jsonl
exp/transcripts/h4.jsonl
exp/transcripts/prompts.json
exp/transcripts/v3.jsonl
exp/transcripts/v4.jsonl
exp/transcripts/w3.jsonl
exp/transcripts/w4.jsonl
exp/v2/data/fetch_stdout.log
exp/v2/data/fetch_stdout_2022.log
exp/v2/out/ai2_report.md
exp/v2/out/ai2_summary.json
```

Also scrub the name and URL in `exp/eng/DATASHEET.md` ("Creators" line), the root `README.md`, git history and
remote URLs (export without `.git`), and re-run `grep -rIl -i 'stelios\|kyriacou\|saisho' .` on the archive.

## Open before camera-ready (author decision)
* Code and data licence (no LICENSE file yet; text says "licence to be fixed at publication") and a DOI snapshot.
