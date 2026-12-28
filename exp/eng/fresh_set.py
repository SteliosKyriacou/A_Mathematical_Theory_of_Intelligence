#!/usr/bin/env python3
"""Fresh private task sets with a commit-reveal protocol that binds code, seed and answer key (round-2 revision;
review R2 M5).  Supersedes the seed-only commitment of commit_seed.py (kept for the record).

Protocol (one family; repeat per family):
  1. COMMIT (before anything is generated):
       python exp/eng/fresh_set.py commit --family airfoil --tag 2027a [--beacon "drand quicknet round 12345678"]
     Requires a clean checkout of exp/eng (generator code = a public git commit).  Draws a 256-bit seed from the OS
     CSPRNG into exp/eng/<family>/secrets/private/<tag>/commit.json (git-ignored, mode 600) and prints the line to
     PUBLISH, with a timestamp, somewhere public:
       commitment = SHA-256("mti-fresh-v2|<family>|<tag>|<git commit>|<beacon spec>|<seed>")
     The commitment binds the generator version (git commit) and, if given, a FUTURE public randomness beacon.
  2. GENERATE (only after the commitment is public):
       python exp/eng/fresh_set.py generate --family airfoil --tag 2027a [--beacon-value <hex>] [--workers 8]
     Refuses to run without the commit record, on a different git commit, or on a dirty tree.  The task seed is
     SHA-256(seed | beacon value) when a beacon was committed, else the seed.  Runs the family generator with
     MTI_TASK_SEED / MTI_TASKS_OUT (exp/eng/taskseed.py): answer key, per-set s0 and reference calibration (airfoil:
     recomputed for the set, feasibility-conditioned) are written to the private directory only.  Prints the
     SHA-256 of the answer key, which may also be published before the evaluation (binds the key).
  3. EVALUATE with the referee started on the private set, e.g.
       MTI_TASKS=<private>/tasks.json MTI_LOG=<private>/referee_log.jsonl MTI_TOKENS=<private>/tokens.json \
       MTI_RULES_VERSION=2 python exp/eng/<family>/referee.py --port <port>
  4. REVEAL after the evaluation: `fresh_set.py reveal` prints seed, beacon value and git commit; anyone can run
       python exp/eng/fresh_set.py verify --family F --tag T --git-commit G --seed S --commitment C \
           [--beacon-spec B --beacon-value V] [--tasks-sha256 H]
     which checks the commitment and, with --tasks-sha256, regenerates the key from a git worktree at G and compares.
Rule against seed shopping: commit exactly once per evaluation, publish the commitment BEFORE generating, never
generate from an uncommitted seed, and report every commitment made (a beacon removes the evaluator's choice
entirely: the task seed is unknown to anyone until the beacon round is published).
"""
import argparse
import datetime
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile

ENG = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(ENG))
TAG = "mti-fresh-v2"
GEN = {"logic": ["make_tasks.py"], "control": ["make_tasks.py", "official"], "fluids": ["make_tasks.py"],
       "airfoil": ["calibrate.py"]}
CODE_PATHS = ["exp/eng/taskseed.py", "exp/eng/refauth.py"]


def git(*a, cwd=ROOT):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def head():
    return git("rev-parse", "HEAD")


def dirty(family):
    return git("status", "--porcelain", "--untracked-files=all", f"exp/eng/{family}", *CODE_PATHS)   # untracked files too: an untracked module could shadow the generator


def commitment(family, tag, commit, beacon, seed):
    return hashlib.sha256(f"{TAG}|{family}|{tag}|{commit}|{beacon}|{seed}".encode()).hexdigest()


def task_seed(seed, beacon, beacon_value):
    if not beacon:
        return seed
    if not beacon_value:
        sys.exit("this commitment names a beacon; pass --beacon-value (the published beacon output)")
    return hashlib.sha256(f"{seed}|{beacon_value.strip().lower()}".encode()).hexdigest()


def private_dir(family, tag, root=ENG):
    return os.path.join(root, family, "secrets", "private", tag)


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def run_generator(family, tseed, outdir, eng=ENG, workers=None):
    env = dict(os.environ, MTI_TASK_SEED=tseed, MTI_TASKS_OUT=outdir)
    cmd = [sys.executable, *GEN[family]] + ([str(workers)] if family == "airfoil" and workers else [])
    subprocess.run(cmd, cwd=os.path.join(eng, family), env=env, check=True)
    return os.path.join(outdir, "tasks.json")


def cmd_commit(a):
    if dirty(a.family) and not a.allow_dirty:
        sys.exit(f"exp/eng/{a.family} or shared code has uncommitted changes; commit them first (the commitment "
                 f"binds a public git commit)")
    d = private_dir(a.family, a.tag)
    if os.path.exists(os.path.join(d, "commit.json")):
        sys.exit(f"{d}/commit.json exists: one commitment per tag (report every commitment you make)")
    os.makedirs(d, exist_ok=True)
    os.chmod(d, 0o700)
    seed = secrets.token_hex(32)
    rec = {"family": a.family, "tag": a.tag, "git_commit": head(), "beacon": a.beacon or "", "seed": seed,
           "committed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    rec["commitment"] = commitment(a.family, a.tag, rec["git_commit"], rec["beacon"], seed)
    fd = os.open(os.path.join(d, "commit.json"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(rec, f, indent=1)
    print(f"private record: {d}/commit.json (keep secret until the evaluation is over)")
    print(f"PUBLISH: {TAG} family={a.family} tag={a.tag} git={rec['git_commit']} beacon={rec['beacon']!r} "
          f"committed={rec['committed_utc']} sha256={rec['commitment']}")


def cmd_generate(a):
    d = private_dir(a.family, a.tag)
    rec = json.load(open(os.path.join(d, "commit.json")))
    if rec["git_commit"] != head():
        sys.exit(f"HEAD {head()} differs from the committed generator version {rec['git_commit']}")
    if dirty(a.family) and not a.allow_dirty:
        sys.exit("uncommitted changes in the generator code; refusing to generate")
    ts = task_seed(rec["seed"], rec["beacon"], a.beacon_value)
    p = run_generator(a.family, ts, d, workers=a.workers)
    man = {"family": a.family, "tag": a.tag, "git_commit": rec["git_commit"], "commitment": rec["commitment"],
           "beacon": rec["beacon"], "beacon_value": a.beacon_value or "", "tasks_sha256": sha_file(p),
           "generator": GEN[a.family], "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    json.dump(man, open(os.path.join(d, "manifest.json"), "w"), indent=1)
    print(f"answer key: {p}")
    print(f"PUBLISH (optional, before the evaluation): {TAG} family={a.family} tag={a.tag} "
          f"tasks_sha256={man['tasks_sha256']}")
    print(f"start the referee:  MTI_TASKS={p} MTI_LOG={d}/referee_log.jsonl MTI_RULES_VERSION=2 "
          f"[MTI_TOKENS={d}/tokens.json] python exp/eng/{a.family}/referee.py --port <port>")


def cmd_reveal(a):
    d = private_dir(a.family, a.tag)
    rec = json.load(open(os.path.join(d, "commit.json")))
    man = json.load(open(os.path.join(d, "manifest.json"))) if os.path.exists(os.path.join(d, "manifest.json")) else {}
    print(f"REVEAL: {TAG} family={a.family} tag={a.tag} git={rec['git_commit']} beacon={rec['beacon']!r} "
          f"beacon_value={man.get('beacon_value', '')!r} seed={rec['seed']} commitment={rec['commitment']} "
          f"tasks_sha256={man.get('tasks_sha256', '')}")


def cmd_verify(a):
    ok = commitment(a.family, a.tag, a.git_commit, a.beacon_spec or "", a.seed) == a.commitment.lower()
    print("commitment:", "MATCH" if ok else "MISMATCH")
    if not ok:
        return 1
    if a.tasks_sha256:
        tmp = tempfile.mkdtemp(prefix="mti_verify_", dir=os.environ.get("TMPDIR"))
        wt = os.path.join(tmp, "wt")
        try:
            git("worktree", "add", "--detach", wt, a.git_commit)
            eng = os.path.join(wt, "exp", "eng")
            outdir = os.path.join(tmp, "out")
            os.makedirs(outdir)
            ts = task_seed(a.seed, a.beacon_spec, a.beacon_value)
            p = run_generator(a.family, ts, outdir, eng=eng, workers=a.workers)
            h = sha_file(p)
            print("answer key:", "MATCH" if h == a.tasks_sha256.lower() else f"MISMATCH ({h})")
            ok = h == a.tasks_sha256.lower()
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", wt], cwd=ROOT, capture_output=True)
            shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("commit")
    c.add_argument("--family", required=True, choices=sorted(GEN))
    c.add_argument("--tag", required=True)
    c.add_argument("--beacon", help="public randomness beacon round named in advance, e.g. 'drand quicknet round N'")
    c.add_argument("--allow-dirty", action="store_true", help="testing only; the commitment then binds an unpublished tree")
    g = sub.add_parser("generate")
    g.add_argument("--family", required=True, choices=sorted(GEN))
    g.add_argument("--tag", required=True)
    g.add_argument("--beacon-value")
    g.add_argument("--workers", type=int)
    g.add_argument("--allow-dirty", action="store_true")
    r = sub.add_parser("reveal")
    r.add_argument("--family", required=True, choices=sorted(GEN))
    r.add_argument("--tag", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--family", required=True, choices=sorted(GEN))
    v.add_argument("--tag", required=True)
    v.add_argument("--git-commit", required=True)
    v.add_argument("--seed", required=True)
    v.add_argument("--commitment", required=True)
    v.add_argument("--beacon-spec", default="")
    v.add_argument("--beacon-value")
    v.add_argument("--tasks-sha256")
    v.add_argument("--workers", type=int)
    a = ap.parse_args(argv)
    return {"commit": cmd_commit, "generate": cmd_generate, "reveal": cmd_reveal, "verify": cmd_verify}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
