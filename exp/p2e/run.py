#!/usr/bin/env python3
"""Multi-model subject driver for P2e (hydrofoil design with full-field experiment returns; referee
exp/eng/airfoil_field on port 8806).  Reuses the P2x harness (exp/p2x/run.py: clean `sandbox` Hermes profile,
scrubbed environment, own scratch cwd, token records from state.db, cost guard, resume, adopt) with P2e's plan,
prompts and player registry.

CELLS  model config x tier x condition x return mode
  configs  2 claude-haiku-5-5, 3 claude-sonnet-5-6, 4 claude-opus-5-6, 5 claude-opus-5-5 (all --reasoning medium);
           0 = pilot (claude-opus-5-5, low).  claude-haiku-4-5 dropped (scored ~0 in P2a-d).
  tiers    a: K = 1 experiment per task,  b: K = 3  (same 20 tasks hf01..hf20; different players)
  conds    A  reasoning only, curl only (5 tasks per session, 4 sessions per cell)
           B  private Python scratchpad, no airfoil/CFD software (10 tasks per session, 2 sessions per cell)
  modes    f = fields (numeric arrays + figure/CSV URLs), s = scalar-only, i = images-only
           A x {f, s};  B x {f, s, i}.  Images-only sessions get Hermes' vision tool (-t terminal,vision) so the
           model can look at the PNG figures (downloaded with curl into its scratch directory); no other session has it.
  => 4 configs x 2 tiers x 5 arms = 40 cells x 20 tasks = 112 sessions (A: 4 x 2 x 2 arms x 4 = 64; B: 4 x 2 x 3 arms x 2 = 48;
     see `plan`).
PLAYER IDS  e<config><tier><cond><mode><k>, e.g. e3bBi2 (neutral; registered in the private set's players.json with
  K, mode, task list and a token hash).  Pilots: test_p2e_<cond><mode>.
USAGE
  run.py plan [--tiers a] [--configs 2,3] [--conds A,B] [--modes f,s,i]
  run.py pilot --cond A --mode f [--dry]       one test* session (1 task, tier a, opus-5-5 low)
  run.py run [filters] [--jobs 4] [--cap USD]  (NOT run in this build: no AI subjects yet)
  run.py status | cost
Records: exp/p2e/sessions.jsonl (tracked), prompts/logs exp/p2e/sessions/<player>/ (git-ignored), tokens
exp/p2e/secrets/p2e_tokens.json (git-ignored).  Cost guard: MTI_P2E_COST_CAP (default 250 USD), counted from
exp/p2e/campaign_t0.txt.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
_spec = importlib.util.spec_from_file_location("p2x_run", os.path.join(REPO, "exp", "p2x", "run.py"))
X = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(X)

URL = os.environ.get("MTI_P2E_URL", "http://127.0.0.1:8806")
TAG = "p2e2"
REGISTRY = os.path.join(REPO, "exp", "eng", "airfoil_field", "secrets", "private", TAG, "players.json")
X.SESS_DIR = os.path.join(HERE, "sessions")
X.RECORDS = os.path.join(HERE, "sessions.jsonl")
X.SECRETS = os.path.join(HERE, "secrets")
X.T0_FILE = os.path.join(HERE, "campaign_t0.txt")
X.COST_CAP = float(os.environ.get("MTI_P2E_COST_CAP", "250"))
X.T0 = float(os.environ.get("MTI_P2E_T0", "0") or 0) or (float(open(X.T0_FILE).read()) if os.path.exists(X.T0_FILE) else 0.0)
X.MAX_TURNS = 300
X.HARD_TIMEOUT = {"A": 180 * 60, "B": 300 * 60}
X.CONFIGS = {"0": ("claude-opus-5-5", "low"), "2": ("claude-haiku-5-5", "medium"), "3": ("claude-sonnet-5-6", "medium"),
             "4": ("claude-opus-5-6", "medium"), "5": ("claude-opus-5-5", "medium")}
MODES = {"f": "fields", "s": "scalar", "i": "images"}
ARMS = {"A": "fs", "B": "fsi"}
TIERS = {"a": 1, "b": 3}
X.FAMILIES = {"hydrofoil": dict(code="e", url=URL, tag=TAG, prefix="hf", tiers=TIERS,
                                head="A hydrofoil-section design server", what="experiments", registry=REGISTRY,
                                tiername={"a": "K1", "b": "K3"})}
X.NO_SIM["hydrofoil"] = ("airfoil, hydrofoil or CFD analysis software or library (no XFOIL, XFLR5, MSES, OpenFOAM, SU2, "
                         "AeroSandbox, NeuralFoil, gmsh-based solvers or similar; do not search for, copy or run any "
                         "solver binary on this computer; your own panel-method or boundary-layer code is allowed)")


def task_ids():
    return ["hf%02d" % i for i in range(1, 21)]


def plan(families=None, tiers=None, configs=None, conds=None, modes=None):
    S = {}
    for t, K in TIERS.items():
        if tiers and t not in tiers:
            continue
        for c in "2345":
            if configs and c not in configs:
                continue
            for cond in "AB":
                if conds and cond not in conds:
                    continue
                for md in ARMS[cond]:
                    if modes and md not in modes:
                        continue
                    ids = task_ids()
                    n = X.PER_SESSION[cond]
                    for k in range(len(ids) // n):
                        S["e%s%s%s%s%d" % (c, t, cond, md, k + 1)] = dict(
                            family="hydrofoil", tier=t, K=K, config=c, cond=cond, mode=MODES[md],
                            tasks=ids[k * n:(k + 1) * n])
    return S


def _register(F, pid, s):
    """Registry entry: K, return mode, task list, token hash (format of exp/eng/airfoil_field/players.py)."""
    import fcntl
    import hashlib
    import json
    import secrets as _sec
    import time
    import urllib.request
    path = F["registry"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        reg = json.load(open(path)) if os.path.exists(path) else {"version": 1, "players": {}}
        assert pid not in reg["players"], "player %s already registered without a stored token" % pid
        tok = _sec.token_hex(32)
        reg["players"][pid] = {"K": s["K"], "mode": s["mode"], "tasks": list(s["tasks"]),
                               "token_sha256": hashlib.sha256(tok.encode()).hexdigest()}
        fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(reg, f, indent=1)
        os.replace(path + ".tmp", path)
        for _ in range(40):
            req = urllib.request.Request("%s/budget?player=%s" % (F["url"], pid), headers={"Authorization": "Bearer " + tok})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status == 200:
                        break
            except Exception:
                pass
            time.sleep(0.25)
            st = os.stat(path)
            os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
        else:
            raise RuntimeError("referee did not pick up player %s" % pid)
    return tok


_base_prompt = X.fresh_prompt


def fresh_prompt(pid, s, tasks=None):
    p = _base_prompt(pid, s, tasks)
    mode = s["mode"]
    note = {"fields": ("Your return mode is 'fields': each experiment returns the full measured solution as numbers "
                       "(JSON; CSV links) plus figure links."),
            "scalar": "Your return mode is 'scalar': each experiment returns quantised coefficients only.",
            "images": ("Your return mode is 'images': each experiment returns figure links only. Download each figure "
                       "with curl -o into your scratch directory and look at it with the vision tool "
                       "(vision_analyze, local file path).")}[mode]
    goal, rest = p.split("\n\n", 1)
    return goal + "\n\n" + note + " The design has 90 shape coefficients (see the rules).\n\n" + rest


def pilot_plan(cond="A", mode="f"):
    return {"test_p2e_%s%s" % (cond, mode): dict(family="hydrofoil", tier="a", K=1, config="0", cond=cond,
                                                 mode=MODES[mode], tasks=[task_ids()[0]])}


X.plan = plan
X._register = _register
X.fresh_prompt = fresh_prompt
X.pilot_plan = pilot_plan
_orig_run_one = X.run_one


def run_one(pid, s, attempt=1, dry=False, cap=None):
    """P2x run_one with the vision toolset for images-only sessions (command patched through subprocess args)."""
    if s.get("mode") == "images":
        orig = X.subprocess.Popen

        def popen(cmd, *a, **k):
            if isinstance(cmd, list) and "-t" in cmd:
                cmd = list(cmd)
                cmd[cmd.index("-t") + 1] = "terminal,vision"
            return orig(cmd, *a, **k)
        X.subprocess.Popen = popen
        try:
            return _orig_run_one(pid, s, attempt, dry=dry, cap=cap or X.COST_CAP)
        finally:
            X.subprocess.Popen = orig
    return _orig_run_one(pid, s, attempt, dry=dry, cap=cap or X.COST_CAP)


X.run_one = run_one


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "pilot", "run", "status", "cost"])
    ap.add_argument("--tiers", default="")
    ap.add_argument("--configs", default="")
    ap.add_argument("--conds", default="")
    ap.add_argument("--modes", default="")
    ap.add_argument("--cond", default="A")
    ap.add_argument("--mode", default="f")
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--cap", type=float, default=X.COST_CAP)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--attempts", type=int, default=2)
    a = ap.parse_args()
    split = lambda x: [v for v in x.split(",") if v] or None  # noqa: E731
    if a.cmd == "cost":
        print("%.3f USD since T0=%s (cap %.0f)" % (X.cumulative_cost(), X.T0, a.cap))
        return
    P = pilot_plan(a.cond, a.mode) if a.cmd == "pilot" else plan(None, split(a.tiers), split(a.configs), split(a.conds),
                                                                  split(a.modes))
    if a.only:
        P = {k: v for k, v in P.items() if k in a.only.split(",")}
    if a.cmd == "plan":
        for k, v in P.items():
            print(k, "K=%d" % v["K"], v["mode"], X.CONFIGS[v["config"]], v["cond"], " ".join(v["tasks"]))
        print(len(P), "sessions")
        return
    if a.cmd == "status":
        for k, v in P.items():
            try:
                print(k, X.progress(k, v))
            except Exception as e:
                print(k, "?", e)
        return
    if a.cmd == "run" and not os.environ.get("MTI_P2E_ALLOW_RUN"):
        sys.exit("AI-subject runs are disabled in this build (set MTI_P2E_ALLOW_RUN=1 once the campaign is approved)")
    for k, v in P.items():
        print(X.run_session(k, v, a.dry, a.cap, a.attempts))


if __name__ == "__main__":
    main()
