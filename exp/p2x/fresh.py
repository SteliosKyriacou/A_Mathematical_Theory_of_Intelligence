#!/usr/bin/env python3
"""Fresh private task sets for the P2a-c hard tiers: the commit-reveal protocol of exp/eng/fresh_set.py
(mti-fresh-v2) for the families logic / control / fluids, with the publish-before-generate relaxation of
exp/eng/airfoil_sim/fresh_set.py.  Same sub-commands and flags as exp/eng/fresh_set.py:

  python exp/p2x/fresh.py commit   --family logic --tag p2a --beacon 'drand quicknet round R'
  (record the PUBLISH line in exp/p2x/COMMITMENTS.md, commit and push it BEFORE round R)
  python exp/p2x/fresh.py generate --family logic --tag p2a --beacon-value <hex of round R>
  python exp/p2x/fresh.py reveal   --family logic --tag p2a
  python exp/p2x/fresh.py verify   --family logic --tag p2a --git-commit G --seed S --commitment C \
         --beacon-spec 'drand quicknet round R' --beacon-value V --tasks-sha256 H

The base protocol refuses to generate unless HEAD equals the committed generator commit, which forbids recording the
PUBLISH line in git between commitment and generation.  This wrapper relaxes that one check: `generate` is allowed
when HEAD differs from the committed commit only OUTSIDE the generator paths (exp/eng/<family>,
exp/eng/fresh_set.py and the shared CODE_PATHS), verified with `git diff --quiet`.  The generator that runs is
therefore byte-identical to the committed one; `verify` (a worktree at the committed commit) is unchanged.
Private outputs: exp/eng/<family>/secrets/private/<tag>/ (git-ignored).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "exp", "eng"))
import fresh_set as F  # noqa: E402


def _allow_publish_commit(argv):
    if not argv or argv[0] != "generate" or "--tag" not in argv or "--family" not in argv:
        return
    fam, tag = argv[argv.index("--family") + 1], argv[argv.index("--tag") + 1]
    rec = json.load(open(os.path.join(F.private_dir(fam, tag), "commit.json")))
    c = rec["git_commit"]
    if c == F.head():
        return
    paths = [f"exp/eng/{fam}", "exp/eng/fresh_set.py", *F.CODE_PATHS]
    if subprocess.run(["git", "diff", "--quiet", c, "HEAD", "--", *paths], cwd=F.ROOT).returncode != 0:
        sys.exit(f"generator paths changed between the committed commit {c} and HEAD; refusing to generate")
    print(f"HEAD differs from the committed commit {c[:12]} only outside the generator paths (publish commit): OK")
    F.head = lambda: c


if __name__ == "__main__":
    _allow_publish_commit(sys.argv[1:])
    sys.exit(F.main())
