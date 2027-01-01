#!/usr/bin/env python3
"""mti-fresh-v3: commit-reveal protocol for the V3 evaluation sets (PLAN.md §2.7 = fresh-set v2 + four fixes).

Fixes over v2: (1) the commitment line is COMMITTED AND PUSHED to the public remote BEFORE the beacon round
(`check-pushed` records the remote check with the then-latest drand round; `generate` refuses without it); (2) a
registry (REGISTRY.jsonl + COMMITMENTS.md) lists EVERY commitment ever made, including abandoned ones; (3) pilots
never use evaluation items (pilot items come from a public seed, items.py; evaluation items only from here);
(4) raw referee logs and session records are committed before analysis (`freeze-logs`).  Also: PREREG.md must be
committed (clean) before any commitment; the generator code (fam/, items.py, campaigns.py) is bound by its git
object ids and must be unchanged at generation.

  fresh.py round-for --minutes 45                     drand quicknet round published ~45 min from now
  fresh.py commit --stage core --round R              new private salt + registry line (then COMMIT AND PUSH at once)
  fresh.py check-pushed --tag v3core                  verify the registry commit is on origin/V3 before round R
  fresh.py generate --tag v3core [--workers 4]        after round R: seed = sha256(salt | beacon | tag); sets ->
                                                      secrets/sets/<tag>/<family>.jsonl; hashes -> registry
  fresh.py abandon --tag T --reason "..."             keep the record, never use the tag
  fresh.py freeze-logs --tag T                        copy raw referee logs + session records into logs/<tag>/
  fresh.py reveal --tag T                             publish salt + items (revealed/<tag>/)
  fresh.py verify --tag T                             regenerate from the revealed salt + beacon; compare hashes
Seeds: item i of (family, cfg) uses sha256(seed | family | cfg | i) (items.item_seed).
"""
import argparse
import datetime
import hashlib
import json
import os
import secrets as pysecrets
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import campaigns as CA  # noqa: E402
from fam import paths  # noqa: E402

REPO = paths.REPO
REGISTRY = os.path.join(HERE, "REGISTRY.jsonl")
COMMITMENTS = os.path.join(HERE, "COMMITMENTS.md")
CHAIN = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971"      # drand quicknet
GENESIS, PERIOD = 1692803367, 3
RELAYS = ["https://api.drand.sh", "https://api2.drand.sh", "https://drand.cloudflare.com"]
GEN_PATHS = ["V3/exp/fam", "V3/exp/items.py", "V3/exp/campaigns.py"]
PROTOCOL = "mti-fresh-v3"


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, check=True).stdout.strip()


def utc(t=None):
    return datetime.datetime.fromtimestamp(t or time.time(), datetime.timezone.utc).isoformat(timespec="seconds")


def round_time(r):
    return GENESIS + (r - 1) * PERIOD


def beacon(r=None):
    path = "/%s/public/%s" % (CHAIN, "latest" if r is None else int(r))
    last = None
    for base in RELAYS:
        try:
            with urllib.request.urlopen(base + path, timeout=15) as f:
                d = json.load(f)
            return d
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError("drand unreachable: %r" % last)


def registry():
    return [json.loads(l) for l in open(REGISTRY)] if os.path.exists(REGISTRY) else []


def reg_append(ev):
    ev["logged_utc"] = utc()
    with open(REGISTRY, "a") as f:
        f.write(json.dumps(ev, sort_keys=True) + "\n")
    write_md()


def write_md():
    R = registry()
    lines = ["# V3 commitments registry (generated from REGISTRY.jsonl by fresh.py; every commitment ever made)", "",
             "| tag | stage | event | drand round (UTC) | commitment / hashes | note |", "|---|---|---|---|---|---|"]
    for e in R:
        rt = "%s (%s)" % (e.get("round", ""), utc(round_time(e["round"])) if e.get("round") else "")
        h = e.get("commitment") or ", ".join("%s %s" % (k, v[:12]) for k, v in (e.get("set_sha256") or {}).items())
        lines.append("| %s | %s | %s | %s | %s | %s |" % (e.get("tag"), e.get("stage", ""), e["event"], rt, h,
                                                          e.get("note", e.get("reason", ""))))
    open(COMMITMENTS, "w").write("\n".join(lines) + "\n")


def gen_tree():
    return {p: git("rev-parse", "HEAD:" + p) for p in GEN_PATHS}


def cells_sha(stage):
    return hashlib.sha256(json.dumps(sorted((f, c, n) for (f, c), n in CA.set_cells(stage).items())).encode()).hexdigest()


def commitment(tag, stage, tree, csha, prereg, rnd, salt):
    s = "|".join([PROTOCOL, tag, stage, json.dumps(tree, sort_keys=True), csha, prereg, str(rnd), salt])
    return hashlib.sha256(s.encode()).hexdigest()


def salt_path(tag):
    return os.path.join(paths.SECRETS, "fresh", tag, "salt.txt")


def entry(tag, event="commit"):
    es = [e for e in registry() if e.get("tag") == tag and e["event"] == event]
    return es[-1] if es else None


# ------------------------------------------------------------------ commands
def cmd_round_for(a):
    r = int((time.time() + a.minutes * 60 - GENESIS) // PERIOD) + 1
    print(r, utc(round_time(r)))


def cmd_commit(a):
    tag = CA.CAMPAIGNS[a.stage]["tag"] if not a.tag else a.tag
    if entry(tag):
        raise SystemExit("tag %s already committed (registry); use a new tag" % tag)
    if git("status", "--porcelain", "--", *GEN_PATHS, "V3/PREREG.md"):
        raise SystemExit("generator paths or V3/PREREG.md have uncommitted changes")
    prereg = git("rev-parse", "HEAD:V3/PREREG.md")       # fails if PREREG.md is not committed
    if round_time(a.round) < time.time() + 600:
        raise SystemExit("round %d is less than 10 min away: choose a later round (round-for)" % a.round)
    os.makedirs(os.path.dirname(salt_path(tag)), mode=0o700, exist_ok=True)
    salt = pysecrets.token_hex(32)
    fd = os.open(salt_path(tag), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(salt + "\n")
    tree, csha = gen_tree(), cells_sha(a.stage)
    c = commitment(tag, a.stage, tree, csha, prereg, a.round, salt)
    reg_append({"event": "commit", "tag": tag, "stage": a.stage, "protocol": PROTOCOL, "gen_tree": tree,
                "cells_sha256": csha, "prereg_blob": prereg, "round": a.round, "commitment": c,
                "head_at_commit": git("rev-parse", "HEAD"), "note": a.note or ""})
    print("commitment", c)
    print("NOW: git add V3/exp/REGISTRY.jsonl V3/exp/COMMITMENTS.md && git commit && git push origin V3, then run "
          "`fresh.py check-pushed --tag %s` — all before %s" % (tag, utc(round_time(a.round))))


def cmd_check_pushed(a):
    e = entry(a.tag)
    subprocess.run(["git", "-C", REPO, "fetch", "-q", "origin", "V3"], check=True,
                   env=dict(os.environ, SSH_AUTH_SOCK="/run/user/1001/keyring/.ssh"))
    line_commit = git("log", "-n", "1", "--format=%H", "-S", e["commitment"], "--", "V3/exp/REGISTRY.jsonl")
    if not line_commit:
        raise SystemExit("the commitment line is not committed")
    subprocess.run(["git", "-C", REPO, "merge-base", "--is-ancestor", line_commit, "origin/V3"], check=True)
    latest = beacon()
    ok = latest["round"] < e["round"]
    reg_append({"event": "pushed", "tag": a.tag, "round": e["round"], "registry_commit": line_commit,
                "remote_checked_utc": utc(), "drand_latest_round_at_check": latest["round"], "before_round": ok})
    print("pushed commit", line_commit, "latest drand round", latest["round"], "<", e["round"], ":", ok)
    if not ok:
        raise SystemExit("TOO LATE: the round has passed; abandon this tag")


def _gen_family(tag, stage, family, seed_hex, outdir, workers):
    cmd = [sys.executable, __file__, "_gen", "--tag", tag, "--stage", stage, "--family", family, "--seed", seed_hex,
           "--outdir", outdir, "--workers", str(workers)]
    subprocess.run(["nice", "-n", "19", *cmd], check=True)


def cmd__gen(a):
    import items as IT
    cells = {c: n for (f, c), n in CA.set_cells(a.stage).items() if f == a.family}
    out = os.path.join(a.outdir, a.family + ".jsonl")
    for cfg, n in sorted(cells.items()):
        IT.write_items(IT.gen_items(a.family, cfg, n, a.seed, a.tag, 1, a.workers), out)


def cmd_generate(a):
    e, p = entry(a.tag), entry(a.tag, "pushed")
    if not e or entry(a.tag, "abandon"):
        raise SystemExit("no active commitment for %s" % a.tag)
    if not p or not p["before_round"]:
        raise SystemExit("no successful check-pushed record before the round")
    if gen_tree() != e["gen_tree"]:
        raise SystemExit("generator code changed since the commitment")
    if time.time() < round_time(e["round"]):
        raise SystemExit("round %d not yet published (at %s)" % (e["round"], utc(round_time(e["round"]))))
    salt = open(salt_path(a.tag)).read().strip()
    assert commitment(a.tag, e["stage"], e["gen_tree"], e["cells_sha256"], e["prereg_blob"], e["round"], salt) == \
        e["commitment"], "salt does not match the commitment"
    b = beacon(e["round"])
    seed = hashlib.sha256(("%s|%s|%s" % (salt, b["randomness"], a.tag)).encode()).hexdigest()
    outdir = a.outdir or os.path.join(paths.SECRETS, "sets", a.tag)
    if os.path.exists(outdir) and os.listdir(outdir):
        raise SystemExit("output exists: %s" % outdir)
    os.makedirs(outdir, mode=0o700, exist_ok=True)
    fams = sorted({f for (f, _) in CA.set_cells(e["stage"])})
    for f in fams:
        _gen_family(a.tag, e["stage"], f, seed, outdir, a.workers)
    import items as IT
    hashes = {f: IT.set_sha256(os.path.join(outdir, f + ".jsonl")) for f in fams}
    if not a.outdir:
        reg_append({"event": "generated", "tag": a.tag, "round": e["round"], "beacon_randomness": b["randomness"],
                    "set_sha256": hashes})
    print(json.dumps(hashes, indent=1))
    return hashes


def cmd_abandon(a):
    reg_append({"event": "abandon", "tag": a.tag, "reason": a.reason})


def cmd_freeze_logs(a):
    dst = os.path.join(HERE, "logs", a.tag)
    os.makedirs(dst, exist_ok=True)
    for fam in os.listdir(paths.DATA):
        f = os.path.join(paths.DATA, fam, a.tag + ".jsonl")
        if os.path.exists(f):
            shutil.copy2(f, os.path.join(dst, fam + "_referee_log.jsonl"))
    shutil.copy2(os.path.join(HERE, "sessions.jsonl"), os.path.join(dst, "sessions.jsonl"))
    reg_append({"event": "logs_frozen", "tag": a.tag, "note": "commit logs/%s before running analysis" % a.tag})


def cmd_reveal(a):
    dst = os.path.join(HERE, "revealed", a.tag)
    os.makedirs(dst, exist_ok=True)
    shutil.copy2(salt_path(a.tag), os.path.join(dst, "salt.txt"))
    src = os.path.join(paths.SECRETS, "sets", a.tag)
    for f in os.listdir(src):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    reg_append({"event": "revealed", "tag": a.tag})


def cmd_verify(a):
    e, g = entry(a.tag), entry(a.tag, "generated")
    salt = open(os.path.join(HERE, "revealed", a.tag, "salt.txt")).read().strip()
    ok_c = commitment(a.tag, e["stage"], e["gen_tree"], e["cells_sha256"], e["prereg_blob"], e["round"], salt) == \
        e["commitment"]
    b = beacon(e["round"])
    seed = hashlib.sha256(("%s|%s|%s" % (salt, b["randomness"], a.tag)).encode()).hexdigest()
    tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "mti-v3-verify-" + a.tag)
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    import items as IT
    ok = ok_c and b["randomness"] == g["beacon_randomness"]
    for f, h in g["set_sha256"].items():
        _gen_family(a.tag, e["stage"], f, seed, tmp, a.workers)
        h2 = IT.set_sha256(os.path.join(tmp, f + ".jsonl"))
        print(f, h2 == h)
        ok &= h2 == h
    print("commitment ok:", ok_c, "ALL OK" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("round-for"); s.add_argument("--minutes", type=float, default=45)
    s = sub.add_parser("commit"); s.add_argument("--stage", required=True, choices=list(CA.CAMPAIGNS))
    s.add_argument("--round", type=int, required=True); s.add_argument("--tag"); s.add_argument("--note")
    s = sub.add_parser("check-pushed"); s.add_argument("--tag", required=True)
    s = sub.add_parser("generate"); s.add_argument("--tag", required=True); s.add_argument("--workers", type=int, default=4)
    s.add_argument("--outdir")
    s = sub.add_parser("_gen"); s.add_argument("--tag"); s.add_argument("--stage"); s.add_argument("--family")
    s.add_argument("--seed"); s.add_argument("--outdir"); s.add_argument("--workers", type=int, default=1)
    s = sub.add_parser("abandon"); s.add_argument("--tag", required=True); s.add_argument("--reason", required=True)
    s = sub.add_parser("freeze-logs"); s.add_argument("--tag", required=True)
    s = sub.add_parser("reveal"); s.add_argument("--tag", required=True)
    s = sub.add_parser("verify"); s.add_argument("--tag", required=True); s.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    {"round-for": cmd_round_for, "commit": cmd_commit, "check-pushed": cmd_check_pushed, "generate": cmd_generate,
     "_gen": cmd__gen, "abandon": cmd_abandon, "freeze-logs": cmd_freeze_logs, "reveal": cmd_reveal,
     "verify": cmd_verify}[a.cmd.replace("_", "-") if a.cmd != "_gen" else "_gen"](a)


if __name__ == "__main__":
    main()
