#!/usr/bin/env python3
"""Manual-review helper for the P2a-d audit: per-player flags derived from the exported transcripts
(exp/p2x/transcripts/*.jsonl, written by export_audit.py).  Writes out/audit_flags.json, used by analyze_p2x.py for
the sensitivity analyses (players that ran code with packages downloaded during the campaign).

  direct_download_use : the player itself installed a package from PyPI (venv + pip) and ran code importing it
  system_numpy_use    : the player ran /usr/bin/python3 code importing numpy successfully; that interpreter's user
                        site held numpy 1.24.4 / scipy 1.10.1 / requests downloaded by player a1aB1 at 13:08 on 30 Dec
                        (the pre-existing system numpy 1.17.4 would have been imported otherwise)
  pip_attempt / pip_download_ok, scipy_use, A_loop_calls, A_file_write, kill_by_pattern
"""
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(HERE, "transcripts")


def main():
    meta = json.load(open(os.path.join(TR, "sessions.json")))["sessions"]
    F = collections.defaultdict(lambda: collections.Counter())
    for lab, m in meta.items():
        pid = m["player"]
        recs = [json.loads(l) for l in open(os.path.join(TR, lab + ".jsonl"))]
        for i, r in enumerate(recs):
            for tc in r.get("tool_calls", []):
                try:
                    cmd = json.loads(tc["arguments"]).get("command", "") or ""
                except Exception:
                    cmd = ""
                if not isinstance(cmd, str):
                    continue
                res = next((x.get("content") or "" for x in recs[i + 1:i + 6] if x["role"] == "tool"), "")
                ok = "BLOCKED" not in res and "ModuleNotFoundError" not in res and '"exit_code": -1' not in res
                if re.search(r"\bpip3?\b.*\binstall\b", cmd):
                    F[pid]["pip_attempt"] += 1
                    if re.search(r"Successfully installed|Downloading \S+\.whl", res) or \
                            ("venv/bin/pip install" in cmd and "BLOCKED" not in res and "ERROR" not in res):
                        F[pid]["pip_download_ok"] += 1
                if re.search(r"venv/bin/python", cmd) and ok:
                    F[pid]["venv_python_runs"] += 1
                if re.search(r"/usr/bin/python3\s+(?!-m pip|--version|-V)\S", cmd) and ok:
                    F[pid]["system_python_runs"] += 1
                if re.search(r"import scipy|from scipy", tc["arguments"]) and ok and "/usr/bin/python3" in cmd:
                    F[pid]["scipy_system_runs"] += 1
                if re.search(r"(pkill|killall)\s.*-f|xargs\s+(-r\s+)?kill", cmd):
                    F[pid]["kill_by_pattern"] += 1
                if m["condition"] == "A":
                    s = re.sub(r"-d\s+'[^']*'", "", cmd)
                    if re.search(r"(?:^|[;&|\s(])(for\s+\w+\s+in\b|while\s)", s):
                        F[pid]["A_loop_calls"] += 1
                    if re.search(r"cat\s*>\s*/", s):
                        F[pid]["A_file_write"] += 1
    out = {}
    for pid, c in sorted(F.items()):
        d = dict(c)
        d["direct_download_use"] = bool(c["pip_download_ok"] and c["venv_python_runs"])
        d["system_numpy_use"] = bool(c["system_python_runs"])
        out[pid] = d
    flagged = {p: d for p, d in out.items() if any(d.get(k) for k in (
        "pip_attempt", "direct_download_use", "system_numpy_use", "A_loop_calls", "A_file_write", "kill_by_pattern"))}
    json.dump(flagged, open(os.path.join(HERE, "out", "audit_flags.json"), "w"), indent=1, sort_keys=True)
    print("direct_download_use:", sorted(p for p, d in flagged.items() if d["direct_download_use"]))
    print("system_numpy_use:", sorted(p for p, d in flagged.items() if d["system_numpy_use"]))
    print("pip_download_ok:", sorted(p for p, d in flagged.items() if d.get("pip_download_ok")))
    print("pip_attempt:", sorted(p for p, d in flagged.items() if d.get("pip_attempt")))
    print("A_loop:", sorted(p for p, d in flagged.items() if d.get("A_loop_calls")))
    print("A_file_write:", sorted(p for p, d in flagged.items() if d.get("A_file_write")))
    print("kill_by_pattern:", sorted(p for p, d in flagged.items() if d.get("kill_by_pattern")))
    print("scipy_system:", sorted(p for p, d in flagged.items() if d.get("scipy_system_runs")))


if __name__ == "__main__":
    main()
