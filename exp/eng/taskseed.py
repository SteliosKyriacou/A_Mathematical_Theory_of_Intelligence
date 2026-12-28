"""Task-seed plumbing shared by the four task generators (round-2 revision; review R2 M5).

Pilot behaviour (no environment variables): task i of a family uses the fixed public seed
SEED_BASE + FAMILY_OFFSET + i and the generator writes the PUBLIC answer key secrets/tasks.json, exactly as before.

Fresh private set: set MTI_TASK_SEED (a hex string; normally the derived seed printed by
`fresh_set.py generate`, which also sets the other variables).  Then
  * task i uses seed int(SHA-256("mti-task-v2|<family>|<MTI_TASK_SEED>|<i>")[:16 hex], 16)   (64-bit),
    independent of the public seeds and of the seeds used for the prior samples and s0 (which never change);
  * the answer key and every seed-dependent output go to MTI_TASKS_OUT (default
    secrets/private/<first 12 hex of SHA-256(seed)>/), a git-ignored directory, never to the tracked
    secrets/tasks.json;
  * the airfoil generator conditions the hidden world on feasibility by default (MTI_FEASIBLE_ONLY=1).
"""
import hashlib
import os


def fresh():
    return bool(os.environ.get("MTI_TASK_SEED"))


def task_seed(family, i, public_seed):
    s = os.environ.get("MTI_TASK_SEED")
    if not s:
        return public_seed
    h = hashlib.sha256(f"mti-task-v2|{family}|{s.strip().lower()}|{i}".encode()).hexdigest()
    return int(h[:16], 16)


def out_dir(family_dir):
    """Directory for the answer key and seed-dependent outputs."""
    if not fresh():
        d = os.path.join(family_dir, "secrets")
        os.makedirs(d, exist_ok=True)
        return d
    d = os.environ.get("MTI_TASKS_OUT")
    if not d:
        tag = hashlib.sha256(os.environ["MTI_TASK_SEED"].strip().lower().encode()).hexdigest()[:12]
        d = os.path.join(family_dir, "secrets", "private", tag)
    os.makedirs(d, exist_ok=True)
    os.chmod(d, 0o700)
    return d


def tasks_path(family_dir):
    return os.path.join(out_dir(family_dir), "tasks.json")


def feasible_only(default_when_fresh=True):
    v = os.environ.get("MTI_FEASIBLE_ONLY")
    if v is None:
        return fresh() and default_when_fresh
    return v == "1"


def provenance():
    return {"fresh": fresh(), "seed_scheme": "mti-task-v2" if fresh() else "public SEED_BASE+FAMILY_OFFSET+i"}
