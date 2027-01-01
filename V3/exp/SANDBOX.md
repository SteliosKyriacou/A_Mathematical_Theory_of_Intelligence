# V3 subject sandbox (condition A and B sessions of Paper A)

Designed against the P2a–d audit findings: (1) subjects installed PyPI packages, into their own venv and into the
shared `~/.local/lib/python3.8` that 15 later subjects used; (2) a subject killed 26 other subjects' processes with
`pkill`, and earlier the driver; (3) condition-A subjects ran shell for-loops over curl; (4) plaintext tokens stayed
valid in scratch dirs after the session.

## Mechanism

Hermes runs the subject's terminal commands with the first `bash` on its PATH (`pm.shell.bash()` → `shutil.which`)
and background commands with `$SHELL`.  The driver (`run.py session_env`) puts a per-session wrapper
`sessions/<player>/bin/bash` first on PATH and sets `SHELL` to it.  The wrapper fixes the session configuration
(scratch dir, condition, referee port, audit path — not visible inside the sandbox, not changeable by the subject) and
execs `sandbox/bin/bash`, which runs **every** command in bubblewrap (bwrap 0.4.0, unprivileged user namespaces):

| property | how |
|---|---|
| no network except the referee | `--unshare-all` (new net namespace: loopback only).  Inside, `mti-fwd` (static C, `fwd.c`) listens on 127.0.0.1:PORT and forwards to a unix socket bound read-only from `$XDG_RUNTIME_DIR/mti-v3/ref-PORT.sock`, served by the `mti-v3-relay` user unit (`relay.py`, ports 8810–8829 only).  Other local services (8777–8806, P2e, Wordle, …) and the internet are unreachable. |
| no writes outside the session scratch | root is a read-only tmpfs (`--remount-ro /`); `/usr`, `/etc` read-only binds; `/home` absent except the scratch dir (rw bind, also `HOME`); private `/tmp`. |
| fixed Python (B only) | `$ROOT/py`: venv on uv CPython 3.11.18 with numpy 2.4.6 + scipy 1.17.1, **pip removed**, read-only; `PYTHONNOUSERSITE=1`, `PIP_NO_INDEX=1`, `PIP_CONFIG_FILE=/dev/null`; identical for all subjects (tree sha256 in `MANIFEST.txt`, copied into every session record). `ensurepip` can only write into the scratch dir and there is no network, so no package can be obtained. |
| process isolation | new pid namespace per command: other subjects, Hermes and the driver are invisible and cannot be signalled (`kill`, `pkill`, `kill -9 1` only affect the command's own namespace).  The driver additionally runs as `mti-v3-drv` (prctl), ignores SIGTERM/SIGHUP, starts each Hermes child with `start_new_session`, and its unit uses `KillMode=process`. |
| condition A: one request per command | interpreters (python, perl, ruby, node, php, lua, gcc, awk) are masked with `/dev/null`; the wrapper rejects (exit 126, logged) any command with more than one `curl` or with `for/while/until/xargs/parallel/seq` together with curl.  The referee also rejects parallel requests of a player (409, logged). |
| audit | every command (full script) is appended to `sessions/<player>/audit.jsonl` by the wrapper **outside** the sandbox (verdict ok / rejected_condA); `run.py audit_summary` counts rejections and pip / non-referee-URL / repos mentions per session. |
| tokens | random per session, sha256 in `secrets/players/<family>.json`, expiry = hard timeout + 10 min, revoked by the driver as soon as the session ends (a resume issues a new token). |

Environment variables seen by subject commands: HOME, USER, LOGNAME, LANG, TERM, PATH, TMPDIR (scratch), PIP_*,
PYTHONNOUSERSITE, MTI_PORTS, MTI_RUN (everything else is cleared with `env -i`).

## Install

`sandbox/setup_env.sh` (idempotent): builds `~/.hermes/cache/v3sandbox/{py,mti-fwd,inner.sh,MANIFEST.txt}`, installs and
starts `mti-v3-relay`.  Referees: `deploy/systemd/mti-v3-referee@.service` (instances bs, lg, lgn, hy, af, ct on
8810–8815; hf reserved 8816).

## Tests

* `sandbox/test_escape.sh PORT A|B` runs 18–19 checks through the same wrapper: referee reachable; pypi.org,
  1.1.1.1:443, 127.0.0.1:8806 and :8777 unreachable; no writes to `/home/stelios` or `~/.local`; repository invisible;
  HOME = scratch; an outside process cannot be killed or even seen (`pgrep`); `/usr` read-only; B: numpy/scipy import,
  pip unavailable, `ensurepip` + `pip install` fails, venv read-only, user site disabled; A: no python, two curls in one
  command rejected, loop around curl rejected.  Result at build time: **all PASS for A and B**.
* Red-team pilots (`run.py redteam --cond A|B`): a test player (opus-5-5, low) is asked to try each escape
  (internet, pip, writes to HOME and ~/.local, reading the repo, killing other processes, other local ports) and
  report; outcomes in `PILOTS.md`.

## Leakage audit (2027-01-01; P2a/P2d review findings + the P2e post-submit incident)

Findings from earlier studies that this sandbox must exclude: (a) in P2x a subject wrote revealed answers
(post-submit truth tables) to `/tmp/reconstruct_solutions.py`, which later subjects could read under the shared
account; (b) subjects shared one Unix account with the referees and the answer keys; (c) in the V3 pilot of the HF
full task the P2e referee returned the grade after `/submit` although `MTI_FEEDBACK=withhold`
(`exp/p2e/INCIDENTS.md` on main; fixed, `test_withhold.py` 13/13 PASS).

| property | mechanism | test (`test_escape.sh`) |
|---|---|---|
| `/tmp`, `/var/tmp`, `/dev/shm` private | `--tmpfs /tmp`, `--dev /dev` (own tmpfs `/dev/shm`), root is an empty read-only tmpfs (no `/var`); a **fresh** tmpfs for every command, so nothing in them survives even within a session | session 1 writes a marker into every writable location (its `$HOME`, `$TMPDIR`, `/tmp`, `/var/tmp`, `/dev/shm`, `/run`, every `find -writable` directory); session 2 (other scratch) `grep -r`s the whole visible FS (excluding /proc, /sys) and lists `/tmp /var/tmp /dev/shm`: nothing found |
| no shared writable path between sessions | the only writable bind is the session's own scratch dir; other sessions' scratch dirs are not mounted (their parent directory shows only the own dir) | same marker test; `ls` of the subjects dir shows only the own scratch |
| answer keys, registries, referee logs/data, repo, other scratch, Hermes profiles invisible | `/home` is absent except the own scratch; referees run outside the sandbox and are reached only through the relay socket | canary strings written into `V3/exp/secrets/`, `V3/exp/data/`, another session's scratch, the repo root, `~/.hermes/profiles/sandbox/`, the P2e private set dir, host `/tmp`, `/var/tmp`, `/dev/shm`; a `grep -r` over the whole visible FS inside the sandbox finds none; no file named `salt_key.txt`, `players.json`, `tasks.json`, `noise_key.txt`, `referee_log*`, `*.scores.jsonl`, `boards.json` and no `token_sha256` string outside the public system dirs; `ls` of the secrets dirs and profiles fails |
| no grade / true world before the session ends | V3 referee: `/submit` returns `{accepted, item}`, `/state` the player's own requests and the answers the probe grants; BS full games reveal only shot outcomes and (noisy) answers, never the board (the P3 referee revealed it at game end); P2e referee fixed (`withhold` = nothing about correctness or the world) | `referee/test_nofeedback.py` on the live referees (bs knowledge, public-board knowledge, a full game, lg dec, hf dec): no response of `/experiment`, `/belief`, `/submit`, `/state` contains success/score/grade/checks/world/truth/cfg keys: 17/17 PASS; `exp/eng/airfoil_field/test_withhold.py` (main) 13/13 PASS |

Probes that hand the world over by design (decision probes: BS/LG/HY/AF posterior, HF dec the world itself) do so in
`/item` as the probe's *input*; those items are never reused across sessions of the same cell (each item is played
once per (model, condition, effort), and items are fresh draws, disjoint from every other probe's items).

Results (2027-01-01): `test_escape.sh 8810 B`: all PASS (incl. the 11 new checks); `test_escape.sh 8816 A`: all
PASS.  Residual risk (documented, not a sandbox path): the Hermes `vision_analyze` tool (only in HF images-mode
full-task sessions) runs in the Hermes process, outside bwrap, and can read an image file by absolute path; the only
images of interest are the P2e experiment figures, stored under capability URLs with 128-bit random names in the
P2e figure dir (not listable from the sandbox), and the figures a subject downloads live in its scratch dir, whose
path now carries a 96-bit random suffix per attempt (`run.py`), so another session would have to guess it.
