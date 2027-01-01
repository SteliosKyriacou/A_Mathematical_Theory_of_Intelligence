"""Build the anonymized supplementary archive of Paper T (no upload; local file only).

Output: V3/paper_T/anon_archive/paper_T_supplementary_anon.zip and MANIFEST.txt (sha256 of every member).
Layout of the archive (the paths printed in main_anon.pdf / supplement_anon.pdf):
  NUMBERS.md               provenance of every number (paths rewritten to this layout)
  scripts/                 numerical checks of the paper and their outputs (scripts/out/), table renderer
  aux/bounds/              auxiliary scripts for value, alpha-family and rate numbers (+ their NUMBERS.md)
  aux/bounds/rates/        rate scripts, logs and JSON in results/
  aux/compute/             auxiliary scripts for the computation numbers, outputs in aux/compute/results/
  aux/interp/              mini-Battleship and interpretation checks, outputs in aux/interp/out/
  lean/                    the Lake project (lake build; lake env lean Axioms.lean), lean/axioms_output.txt
Only git-tracked files are packed. Every text file is scrubbed of names, home paths and repository paths;
the build fails if any identifying string survives. A smoke test unpacks the archive and re-renders the
tables from the packed JSON, which must equal the committed tables.

Run from anywhere:  python3 V3/paper_T/scripts/make_anon_archive.py
"""
import hashlib, io, os, re, shutil, subprocess, sys, tempfile, zipfile

H = os.path.dirname(os.path.abspath(__file__))
PT = os.path.dirname(H)
ROOT = os.path.dirname(os.path.dirname(PT))
OUTDIR = os.path.join(PT, "anon_archive")
ZIP = os.path.join(OUTDIR, "paper_T_supplementary_anon.zip")

# (repository prefix, archive prefix); a file is packed if its tracked path starts with a prefix.
MAP = [
    ("V3/paper_T/NUMBERS.md", "NUMBERS.md"),
    ("V3/theory/scripts/", "scripts/"),
    ("V3/paper_T/scripts/engineering_example.py", "scripts/engineering_example.py"),
    ("V3/paper_T/scripts/make_tables.py", "scripts/make_tables.py"),
    ("V3/paper_T/scripts/lean_coverage.py", "scripts/lean_coverage.py"),
    ("V3/paper_T/scripts/out/", "scripts/out/"),
    ("papers/p1_theory/scripts/", "aux/bounds/"),
    ("papers/p1_theory/NUMBERS.md", "aux/bounds/NUMBERS.md"),
    ("papers/p4_compute/scripts/", "aux/compute/"),
    ("papers/p4_compute/results/", "aux/compute/results/"),
    ("papers/p4_compute/NUMBERS.md", "aux/compute/NUMBERS.md"),
    ("theory/interp/", "aux/interp/"),
    ("theory/alpha_family.md", "aux/alpha_family.md"),
    ("theory/interpretation.md", "aux/interpretation.md"),
    ("lean/axioms_output.txt", "lean/axioms_output.txt"),
    ("lean/MTI/", "lean/"),
]
SKIP = re.compile(r"(__pycache__|\.pyc$|/\.lake/|\.olean$|/\.github/|\.gitignore$)")

# text rewrites, applied in order (longest, most specific first)
REWRITE = [
    ("/home/stelios/repos/mti-v3/", ""), ("/home/stelios/repos/mti/", ""), ("/home/stelios/", "~/"),
    ("V3/paper_T/NUMBERS.md", "NUMBERS.md"), ("V3/theory/scripts/", "scripts/"), ("V3/paper_T/scripts/", "scripts/"),
    ("V3/paper_T/", ""), ("V3/theory/THEOREMS.md", "the theory ledger"), ("V3/NOTATION.md", "the notation file"),
    ("papers/p1_theory/scripts/", "aux/bounds/"), ("papers/p1_theory/NUMBERS.md", "aux/bounds/NUMBERS.md"),
    ("papers/p4_compute/scripts/", "aux/compute/"), ("papers/p4_compute/results/", "aux/compute/results/"),
    ("papers/p4_compute/NUMBERS.md", "aux/compute/NUMBERS.md"),
    ("theory/interp/", "aux/interp/"), ("theory/alpha_family.md", "aux/alpha_family.md"),
    ("theory/interpretation.md", "aux/interpretation.md"),
    ("lean/MTI/MTI/", "lean/MTI/"), ("lean/MTI/", "lean/"),
]
REWRITE_RE = [
    (re.compile(r"https?://github\.com/[^\s)\]>'\"]*", re.I), "[repository withheld]"),
    (re.compile(r"https?://stylianoskyriacou\.ai/?", re.I), "[withheld]"),
    (re.compile(r"(Stylianos|Stelios)\s+Kyriacou", re.I), "Anonymous"),
    (re.compile(r"SteliosKyriacou|Kyriacou|Stylianos|Stelios", re.I), "Anonymous"),
    (re.compile(r"[\w.]+@reneubio\.com|reneubio(\.com)?|Saisho(\.ai)?", re.I), "[withheld]"),
    (re.compile(r"A_Mathematical_Theory_of_Intelligence"), "ANON_REPO"),
    (re.compile(r"mti-v3"), "repo"),
    (re.compile(r"papers/p\d\w*(/[\w./-]*)?"), "[development notes, withheld]"),
    (re.compile(r'P4 "The price of computation", ?'), ""),
]
FORBID = re.compile(r"/home/|kyriacou|stelios|stylianos|reneubio|saisho|github\.com/stel|mti-v3|papers/p[0-9]|\bV3/",
                    re.I)


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return out.split("\n")


def target(path):
    for src, dst in MAP:
        if path == src or (src.endswith("/") and path.startswith(src)):
            return dst + path[len(src):] if src.endswith("/") else dst
    return None


def scrub(text):
    for a, b in REWRITE:
        text = text.replace(a, b)
    for r, b in REWRITE_RE:
        text = r.sub(b, text)
    return text


README = """# Anonymized supplementary archive

Code, outputs and formal proofs for the submission. Paths printed in the anonymous PDFs refer to this layout.

* `NUMBERS.md` maps every number in the paper and the supplement to the script and output that produce it.
* `scripts/` numerical checks (`core_checks.py`, `dual_role.py`, `anatomy_compute.py`, `measurement.py`,
  `knowledge_conversion.py`, `engineering_example.py`) with outputs in `scripts/out/`; `make_tables.py` re-renders
  the paper's tables from those outputs (into `scripts/out_tables/` when run inside this archive);
  `lean_coverage.py` needs the paper sources and is included for reference.
* `aux/` auxiliary scripts for the value, alpha-family, rate, computation and mini-Battleship numbers, each with
  its outputs (`aux/bounds/NUMBERS.md`, `aux/compute/NUMBERS.md` trace them row by row; the rows cited as P1N/P4N
  in `NUMBERS.md`). Some of them read data sets that are not redistributed; their outputs are included.
* `lean/` Lean 4 project (Mathlib). `cd lean && lake build`; `lake env lean Axioms.lean` reproduces
  `lean/axioms_output.txt`.

Python: numpy and scipy. Every script is seeded; `measurement.py` and `knowledge_conversion.py` draw each test from
its own random stream, so their outputs are reproducible bit for bit on the same numpy version.
"""


def build():
    members = {}
    for path in tracked():
        if not path or SKIP.search(path):
            continue
        dst = target(path)
        if dst is None:
            continue
        data = open(os.path.join(ROOT, path), "rb").read()
        try:
            data = scrub(data.decode("utf-8")).encode("utf-8")
        except UnicodeDecodeError:
            pass
        members[dst] = data
    members["README.md"] = README.encode()
    bad = []
    for name, data in members.items():
        try:
            txt = data.decode("utf-8")
        except UnicodeDecodeError:
            if FORBID.search(data.decode("latin-1")):
                bad.append((name, "binary"))
            continue
        for m in FORBID.finditer(txt):
            bad.append((name, txt[max(0, m.start() - 40):m.end() + 40].replace("\n", " ")))
        if FORBID.search(name):
            bad.append((name, "path"))
    if bad:
        for b in bad[:40]:
            print("IDENTIFYING:", b)
        sys.exit(f"{len(bad)} identifying strings survive; archive not written")
    os.makedirs(OUTDIR, exist_ok=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(members):
            info = zipfile.ZipInfo("supplement/" + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, members[name])
    open(ZIP, "wb").write(buf.getvalue())
    with open(os.path.join(OUTDIR, "MANIFEST.txt"), "w") as f:
        f.write(f"# {os.path.basename(ZIP)}  sha256 {hashlib.sha256(buf.getvalue()).hexdigest()}\n")
        for name in sorted(members):
            f.write(f"{hashlib.sha256(members[name]).hexdigest()}  supplement/{name}\n")
    print(f"wrote {ZIP}: {len(members)} files, {len(buf.getvalue()) / 1e6:.2f} MB")
    return members


def smoke_test():
    """unpack, re-render the tables from the packed JSON, compare with the committed tables"""
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    try:
        zipfile.ZipFile(ZIP).extractall(tmp)
        s = os.path.join(tmp, "supplement", "scripts")
        py = sys.executable
        subprocess.run([py, "make_tables.py"], cwd=s, check=True, capture_output=True)
        for t in ["tab_coverage.tex", "tab_minibs.tex", "tab_eng.tex", "derived_numbers.tex"]:
            a = open(os.path.join(s, "out_tables", t)).read()
            b = scrub(open(os.path.join(PT, t)).read())
            assert a == b, f"{t} differs when rendered inside the archive"
        print("smoke test: tables re-rendered inside the archive equal the committed tables")
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    build()
    smoke_test()
