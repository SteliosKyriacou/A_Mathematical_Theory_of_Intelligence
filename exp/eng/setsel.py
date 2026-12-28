"""Task-set selection for the analysis scripts (pilot vs fresh/private sets).

Every family analysis script and analyze_r2.py resolve WHICH answer key they analyse against and WHERE they write
through this module, so that a fresh set can never be analysed silently against the pilot key, and so that an
analysis of a fresh set can never overwrite the tracked pilot outputs or the paper's figures.

  key   : --tasks PATH  >  $MTI_TASKS  >  <family>/secrets/tasks.json (the published pilot key)
  pilot : the key is byte-identical to the pilot key AND the log is the deposited pilot log
  set id: pilot -> "pilot"; a fresh set -> "<family>-<tag>" from the manifest.json that fresh_set.py writes next
          to the key (the key's SHA-256 must equal the manifest's tasks_sha256, otherwise we refuse);
          anything else -> "custom-<first 12 hex of SHA-256(key)>-<first 8 hex of SHA-256(log)>"
  out   : pilot -> <family>/out (tracked; reproduces the paper);  otherwise --out DIR or
          <family>/out/sets/<set id>/ (git-ignored).  Writing a non-pilot analysis into <family>/out itself, or
          anywhere under papers/, is refused.  Paper figures are written only for the pilot.
Pilot-only inputs (reference agents run on the pilot tasks, e.g. logic/out/ref_tasks.json) are used only when the
set is the pilot, or when a per-set copy exists in the set's output directory.
"""
import hashlib
import json
import os
import sys

ENG = os.path.dirname(os.path.abspath(__file__))
PAPERS = os.path.normpath(os.path.join(ENG, "..", "..", "papers"))


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def add_args(ap, default_log):
    ap.add_argument("--tasks", default=None, help="answer key (default: $MTI_TASKS, else the published pilot key)")
    ap.add_argument("--log", default=default_log, help="referee log to analyse")
    ap.add_argument("--out", default=None, help="output directory (non-pilot sets only; default out/sets/<set id>)")
    return ap


class TaskSet:
    def __init__(self, family_dir, tasks=None, log=None, out=None, default_log=None):
        self.family_dir = family_dir
        self.pilot_key = os.path.join(family_dir, "secrets", "tasks.json")
        self.tasks = os.path.abspath(tasks or os.environ.get("MTI_TASKS") or self.pilot_key)
        self.log = os.path.abspath(log or default_log)
        self.tasks_sha256 = sha_file(self.tasks)
        pilot_key_sha = sha_file(self.pilot_key) if os.path.exists(self.pilot_key) else None
        same_key = self.tasks_sha256 == pilot_key_sha
        pilot_log = default_log and os.path.abspath(default_log) == self.log
        self.is_pilot = bool(same_key and pilot_log)
        man = os.path.join(os.path.dirname(self.tasks), "manifest.json")
        self.manifest = None
        if self.is_pilot:
            self.set_id = "pilot"
        elif os.path.exists(man) and not same_key:
            self.manifest = json.load(open(man))
            if self.manifest.get("tasks_sha256") != self.tasks_sha256:
                sys.exit(f"refusing: {self.tasks} does not match the tasks_sha256 of its manifest {man} "
                         f"(the answer key was modified after generation)")
            self.set_id = f"{self.manifest['family']}-{self.manifest['tag']}"
        else:
            lsha = sha_file(self.log)[:8] if os.path.exists(self.log) else "nolog"
            self.set_id = ("pilotkey" if same_key else "custom-" + self.tasks_sha256[:12]) + "-" + lsha
        tracked_out = os.path.join(family_dir, "out")
        if self.is_pilot:
            if out and os.path.abspath(out) != tracked_out:
                self.out = os.path.abspath(out)
            else:
                self.out = tracked_out
        else:
            self.out = os.path.abspath(out or os.path.join(tracked_out, "sets", self.set_id))
            if self.out == tracked_out or self.out.startswith(PAPERS + os.sep):
                sys.exit(f"refusing to write a non-pilot analysis ({self.set_id}) to {self.out}: the tracked pilot "
                         f"outputs and the paper's figures are reserved for the pilot; use --out or the default "
                         f"out/sets/<set id>/")
        os.makedirs(self.out, exist_ok=True)
        self.pilot_out = tracked_out

    def load_key(self):
        return json.load(open(self.tasks))

    def pilot_only(self, name):
        """Path of a pilot-specific input (e.g. reference agents on the pilot tasks) valid for this set, or None."""
        own = os.path.join(self.out, name)
        if os.path.exists(own):
            return own
        if self.is_pilot or self.tasks_sha256 == (sha_file(self.pilot_key) if os.path.exists(self.pilot_key) else None):
            p = os.path.join(self.pilot_out, name)
            return p if os.path.exists(p) else None
        return None

    def figures_allowed(self):
        return self.is_pilot

    def header(self):
        return {"set_id": self.set_id, "tasks": os.path.relpath(self.tasks, ENG), "tasks_sha256": self.tasks_sha256,
                "log": os.path.relpath(self.log, ENG), "pilot": self.is_pilot}

    def banner(self):
        return (f"task set {self.set_id} | key {os.path.relpath(self.tasks, ENG)} (sha256 {self.tasks_sha256[:12]}...) | "
                f"log {os.path.relpath(self.log, ENG)} | outputs -> {os.path.relpath(self.out, ENG)}")
