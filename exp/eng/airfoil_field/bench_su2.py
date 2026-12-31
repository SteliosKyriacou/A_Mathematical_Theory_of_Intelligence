"""SU2 benchmark (SOLVER.md): NACA 0012 / 4412 fits at Re 3e6, SA / SST / SST+LM; parallel cases, JSONL output.
  bench_su2.py OUT.jsonl  "code re alpha turb [LM]" ...
"""
import concurrent.futures as cf
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom  # noqa: E402
import su2case  # noqa: E402

TMP = os.environ.get("TMPDIR", "/tmp")


def one(spec):
    f = spec.split()
    code, re_, al, turb = f[0], float(f[1]), float(f[2]), f[3]
    trans = len(f) > 4 and f[4] == "LM"
    v = geom.fit_naca4(code)
    wd = os.path.join(TMP, "su2b", spec.replace(" ", "_"))
    try:
        r = su2case.run_case(v, al, re_, wd, turb=turb, trans=trans)
    except Exception as e:
        r = {"error": repr(e)}
    r.update(code=code, re=re_, alpha=al, turb=turb, trans=trans)
    return r


if __name__ == "__main__":
    out = sys.argv[1]
    specs = sys.argv[2:]
    with cf.ProcessPoolExecutor(min(8, len(specs))) as ex:
        for r in ex.map(one, specs):
            with open(out, "a") as fh:
                fh.write(json.dumps(r) + "\n")
            print(json.dumps(r), flush=True)
