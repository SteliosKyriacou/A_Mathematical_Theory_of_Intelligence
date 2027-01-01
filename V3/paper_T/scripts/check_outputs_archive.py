"""Reproducibility check, packed into the anonymized archive as `scripts/check_outputs.py`.

Run from the archive root or from `scripts/`:   python3 scripts/check_outputs.py [script.py ...]

Copies `scripts/` into a scratch directory, re-runs every numerical script of the paper there, and compares each
fresh JSON output byte for byte with the packed one in `scripts/out/`; then re-renders the tables and derived-number
macros from the packed outputs (`make_tables.py`) and checks that they equal the rendered files of the submission in
`scripts/tables/`. Exits non-zero on any difference. Takes about 10 minutes on an idle machine (the coverage table of
`measurement.py` dominates); scripts run under `nice -n $NICE` (default 19) with the interpreter `$PYTHON` (default:
the one running this file; needs numpy and scipy). Optional arguments restrict the re-runs to the named scripts.
"""
import filecmp, os, shutil, subprocess, sys, tempfile

H = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("PYTHON", sys.executable)
JOBS = [("core_checks.py", "core_checks.json"), ("dual_role.py", "dual_role.json"),
        ("anatomy_compute.py", "anatomy_compute.json"), ("knowledge_conversion.py", "knowledge_conversion.json"),
        ("measurement.py", "measurement.json"), ("engineering_example.py", "engineering_example.json")]
TABLES = ["tab_coverage.tex", "tab_minibs.tex", "tab_eng.tex", "derived_numbers.tex"]


def main():
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    bad = []
    try:
        wd = os.path.join(tmp, "scripts")
        shutil.copytree(H, wd, ignore=shutil.ignore_patterns("__pycache__", "out_tables"))
        # make_tables.py also reads the mini-Battleship output from ../aux/interp/out/
        interp = os.path.join(os.path.dirname(H), "aux", "interp", "out")
        shutil.copytree(interp, os.path.join(tmp, "aux", "interp", "out"))
        only = sys.argv[1:]
        for script, out in JOBS:
            if only and script not in only:
                continue
            os.remove(os.path.join(wd, "out", out))
            r = subprocess.run(["nice", "-n", os.environ.get("NICE", "19"), PY, script], cwd=wd,
                               capture_output=True, text=True)
            fresh, packed = os.path.join(wd, "out", out), os.path.join(H, "out", out)
            same = r.returncode == 0 and os.path.exists(fresh) and filecmp.cmp(fresh, packed, shallow=False)
            print(("SAME   " if same else "DIFFERS"), "scripts/out/" + out, flush=True)
            if not same:
                bad.append(out)
                if r.returncode:
                    print(r.stderr[-2000:])
        # tables and derived numbers rendered from the packed outputs must equal the submitted ones
        for out in os.listdir(os.path.join(H, "out")):       # render from the packed JSON, not from re-runs
            shutil.copy(os.path.join(H, "out", out), os.path.join(wd, "out", out))
        subprocess.run([PY, "make_tables.py"], cwd=wd, check=True, capture_output=True)
        for t in TABLES:
            same = filecmp.cmp(os.path.join(wd, "out_tables", t), os.path.join(H, "tables", t), shallow=False)
            print(("SAME   " if same else "DIFFERS"), "rendered", t)
            if not same:
                bad.append(t)
    finally:
        shutil.rmtree(tmp)
    if bad:
        sys.exit(f"reproducibility check FAILED: {bad}")
    print("reproducibility check passed")


if __name__ == "__main__":
    main()
