"""Reproducibility check for Paper T (run by `./build.sh --check`).

Copies every numerical script of the paper into a scratch directory, re-runs it there, and compares the fresh
JSON outputs byte for byte with the committed ones; then re-renders the tables and derived-number macros and
checks that they equal the committed files. Exits non-zero on any difference, so a table can never silently
go stale when a script changes (for example when a new test shifts a shared random stream).
Takes about 10 minutes on an idle machine (the coverage table of measurement.py dominates); scripts run under
`nice -n $NICE` (default 19). Optional arguments restrict the check to the named scripts.
"""
import filecmp, os, shutil, subprocess, sys, tempfile

H = os.path.dirname(os.path.abspath(__file__)); PT = os.path.dirname(H); ROOT = os.path.dirname(os.path.dirname(PT))
PY = os.environ.get("PYTHON", "/home/stelios/repos/mti/.venv/bin/python")
JOBS = [("V3/theory/scripts", s, o) for s, o in [("core_checks.py", "core_checks.json"), ("dual_role.py", "dual_role.json"),
                                                  ("anatomy_compute.py", "anatomy_compute.json"),
                                                  ("knowledge_conversion.py", "knowledge_conversion.json"),
                                                  ("measurement.py", "measurement.json")]] + \
       [("V3/paper_T/scripts", "engineering_example.py", "engineering_example.json")]


def main():
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    bad = []
    try:
        for d in sorted({j[0] for j in JOBS}):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=shutil.ignore_patterns("__pycache__"))
        only = sys.argv[1:]                     # optional: restrict to the named scripts
        for d, script, out in JOBS:
            if only and script not in only:
                continue
            wd = os.path.join(tmp, d)
            os.remove(os.path.join(wd, "out", out))
            r = subprocess.run(["nice", "-n", os.environ.get("NICE", "19"), PY, script], cwd=wd, capture_output=True, text=True)
            fresh, committed = os.path.join(wd, "out", out), os.path.join(ROOT, d, "out", out)
            same = r.returncode == 0 and os.path.exists(fresh) and filecmp.cmp(fresh, committed, shallow=False)
            print(("SAME   " if same else "DIFFERS"), os.path.join(d, "out", out))
            if not same:
                bad.append(out)
                if r.returncode:
                    print(r.stderr[-2000:])
        # tables and derived numbers rendered from the committed JSON must equal the committed files
        subprocess.run([PY, os.path.join(H, "make_tables.py")], cwd=PT, check=True, capture_output=True)
        r2 = subprocess.run(["git", "diff", "--quiet", "--", "tab_coverage.tex", "tab_minibs.tex", "tab_eng.tex",
                             "derived_numbers.tex"], cwd=PT)
        if r2.returncode:
            print("DIFFERS rendered tables / derived_numbers.tex vs the committed files (see git diff)")
            bad.append("tables")
        else:
            print("SAME    rendered tables and derived_numbers.tex")
    finally:
        shutil.rmtree(tmp)
    if bad:
        sys.exit(f"reproducibility check FAILED: {bad}")
    print("reproducibility check passed")


if __name__ == "__main__":
    main()
