#!/usr/bin/env python3
"""Fresh private task sets for the P2e hydrofoil field family: the commit-reveal protocol of
exp/eng/fresh_set.py with family 'airfoil_field' (generator make_tasks.py).  Same sub-commands and flags:

  python exp/eng/airfoil_field/fresh_set.py commit   --family airfoil_field --tag p2e --beacon 'drand quicknet round R'
  python exp/eng/airfoil_field/fresh_set.py generate --family airfoil_field --tag p2e --beacon-value <hex>
  python exp/eng/airfoil_field/fresh_set.py reveal   --family airfoil_field --tag p2e
  python exp/eng/airfoil_field/fresh_set.py verify   --family airfoil_field --tag p2e --git-commit G --seed S --commitment C

Publish-before-generate: the base protocol refuses to generate unless HEAD equals the committed generator commit,
which forbids recording the PUBLISH line in git between commitment and generation.  This wrapper relaxes that one
check: `generate` is allowed when HEAD differs from the committed commit only OUTSIDE the generator paths
(exp/eng/airfoil_field, exp/eng/fresh_set.py and the shared CODE_PATHS), verified with `git diff --quiet`.  The
generator that runs is therefore byte-identical to the committed one, and `verify` (which checks out the committed
commit in a worktree) is unchanged.

Private outputs: exp/eng/airfoil_field/secrets/private/<tag>/ (git-ignored).  Start a referee on the set with
  MTI_TASKS=<private>/tasks.json MTI_LOG=<private>/referee_log.jsonl MTI_PLAYERS=<private>/players.json \\
  MTI_EVAL_CACHE=<private>/eval_cache.jsonl MTI_GETLOG=<private>/get_log.jsonl python exp/eng/airfoil_field/referee.py --port 8806
"""
import json
import os
import subprocess
import sys

ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ENG)
import fresh_set as F  # noqa: E402

F.GEN["airfoil_field"] = ["make_tasks.py"]
F.CODE_PATHS = list(F.CODE_PATHS)   # the generator (make_tasks.py) reads only exp/eng/airfoil_field (make_tasks.py needs no library)


def _allow_publish_commit(argv):
    """For `generate`: if HEAD != committed commit but the generator paths are identical, let the base check pass."""
    if not argv or argv[0] != "generate" or "--tag" not in argv:
        return
    fam = argv[argv.index("--family") + 1] if "--family" in argv else "airfoil_field"
    tag = argv[argv.index("--tag") + 1]
    rec = json.load(open(os.path.join(F.private_dir(fam, tag), "commit.json")))
    c = rec["git_commit"]
    if c == F.head():
        return
    paths = [f"exp/eng/{fam}", "exp/eng/fresh_set.py", *F.CODE_PATHS]
    r = subprocess.run(["git", "diff", "--quiet", c, "HEAD", "--", *paths], cwd=F.ROOT)
    if r.returncode != 0:
        sys.exit(f"generator paths changed between the committed commit {c} and HEAD; refusing to generate")
    print(f"HEAD differs from the committed commit {c[:12]} only outside the generator paths (publish commit): OK")
    F.head = lambda: c


if __name__ == "__main__":
    _allow_publish_commit(sys.argv[1:])
    sys.exit(F.main())
