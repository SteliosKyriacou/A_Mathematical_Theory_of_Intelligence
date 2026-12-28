#!/usr/bin/env python3
"""Commit-reveal helper for future hidden-world task sets.

The task sets used in the paper were generated from seeds written in public code, so anyone can regenerate
their answer keys; those keys are therefore published in the repository (exp/eng/*/secrets/tasks.json).
For a future evaluation that must remain a fresh test, draw a PRIVATE seed, publish only its SHA-256
commitment before the evaluation, and reveal the seed afterwards so that anyone can regenerate the keys and
check them against the commitment.

Usage
  python exp/eng/commit_seed.py new  [--family logic] [--out private_seed_logic.txt]
        draws a 256-bit seed with the OS CSPRNG, writes it to a private file (gitignored: **/private_seed*),
        and prints the commitment line to publish.
  python exp/eng/commit_seed.py commit SEED [--family logic]
        prints the commitment for a given seed (hex or decimal string).
  python exp/eng/commit_seed.py verify SEED COMMITMENT [--family logic]
        checks a revealed seed against a published commitment (exit code 0 if it matches).

Commitment = SHA-256( "mti-task-seed-v1|" + family + "|" + seed ), hex-encoded. The 256-bit seed acts as its own
blinding nonce, so the commitment reveals nothing about it. To use the seed with the existing generators, derive
an integer, e.g. int(seed, 16) % 2**63, and pass it in place of the fixed base seed (2027 + family offset).
"""
import argparse
import hashlib
import os
import secrets
import sys

TAG = "mti-task-seed-v1"


def commitment(seed: str, family: str) -> str:
    return hashlib.sha256(f"{TAG}|{family}|{seed.strip()}".encode()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new"); a.add_argument("--family", default="generic"); a.add_argument("--out")
    b = sub.add_parser("commit"); b.add_argument("seed"); b.add_argument("--family", default="generic")
    c = sub.add_parser("verify"); c.add_argument("seed"); c.add_argument("commitment"); c.add_argument("--family", default="generic")
    args = ap.parse_args(argv)

    if args.cmd == "new":
        seed = secrets.token_hex(32)
        out = args.out or f"private_seed_{args.family}.txt"
        if os.path.exists(out):
            sys.exit(f"refusing to overwrite {out}")
        fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(seed + "\n")
        print(f"private seed written to {out} (keep it secret until the evaluation is over)")
        print(f"PUBLISH: {TAG} family={args.family} sha256={commitment(seed, args.family)}")
    elif args.cmd == "commit":
        print(f"{TAG} family={args.family} sha256={commitment(args.seed, args.family)}")
    else:
        ok = commitment(args.seed, args.family) == args.commitment.strip().lower()
        print("MATCH" if ok else "MISMATCH")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
