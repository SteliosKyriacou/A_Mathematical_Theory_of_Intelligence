# P2a anonymous supplementary archive: contents and exclusions

The anonymized submission (`main_submission.pdf`) cites files by neutral archive paths. Build the archive from a
clean checkout with this mapping and these exclusions.

## Path mapping

| archive path | repository path |
|---|---|
| `campaign/` | `exp/p2x/` |
| `family/` | `exp/eng/logic/` |
| `paper/` | `papers/p2a_logic/` |

## Exclude or redact (identifying)

| file | problem | action |
|---|---|---|
| `exp/p2x/revealed/push_event_commitments.json` | contains the public repository URL (owner name) and a searchable commit SHA | **exclude**; ship `exp/p2x/revealed/push_event_commitments_redacted.json` in its place (event type and time only); offer the full record to the editors confidentially |
| `exp/p2x/revealed/REVEAL.txt`, `exp/p2x/revealed/{p2a,p2an}/commit.json`, `exp/p2x/COMMITMENTS.md` | contain the generator's git commit SHA, which is bound into each commitment and is searchable on the hosting service | replace the SHA by `<generator-commit>` and ship the generator source at that commit as a directory; the commitment check itself needs the SHA, which is offered to the editors confidentially |
| `exp/p2x/revealed/verify_all.sh`, `exp/p2x/revealed/VERIFY.log`, `exp/eng/logic/out/difftest.json` | absolute home-directory paths containing the user name | replace the home directory by `<HOME>` |
| transcripts and leak-scan outputs | already scrubbed (home paths as `<HOME>`, bearer tokens as `<TOKEN>`) | ship as is |
| `papers/p2a_logic/main.tex`, `NUMBERS.md`, `companions_full.bib`, `main.pdf`, `reviews/` | author names, repository URL | do not ship; ship `main_submission.pdf` and the scripts only |

Checked with: `grep -rlI -i "SteliosKyriacou\|/home/stelios\|Kyriacou" exp/p2x exp/eng/logic` (the P2a files it
reports are the ones listed above).
