"""Build the anonymized supplementary archive of Paper T (no upload; local file only).

Output: V3/paper_T/anon_archive/paper_T_supplementary_anon.zip and MANIFEST.txt (sha256 of every member).
Layout of the archive (the paths printed in main_anon.pdf / supplement_anon.pdf):
  NUMBERS.md               provenance of every number (paths rewritten to this layout)
  scripts/                 numerical checks of the paper and their outputs (scripts/out/), table renderer,
                           check_outputs.py (re-runs the checks, compares with the packed outputs and tables),
                           tables/ (the tables and derived-number macros of the submission)
  aux/bounds/              auxiliary scripts for value, alpha-family and Battleship numbers (outputs in out/),
                           NUMBERS.md (extract: the rows cited as BN:row)
  aux/bounds/rates/        rate scripts, logs and JSON in results/
  aux/compute/             the four computation scripts cited by the paper, outputs in aux/compute/results/,
                           NUMBERS.md (extract: the rows cited as CN:row)
  aux/interp/              mini-Battleship and interpretation checks, outputs in aux/interp/out/
  lean/                    the Lake project (lake build; lake env lean Axioms.lean), lean/axioms_output.txt
Only git-tracked files are packed (plus the generated extracts and README). Every text file is scrubbed of names,
home and repository paths and references to other manuscripts; the build fails if any forbidden string survives
(FORBID_CI, FORBID_CS, and manuscript labels such as P1 outside code identifiers). A smoke test unpacks the archive
and re-renders the tables from the packed JSON, which must equal the committed tables.

Run from anywhere:  python3 V3/paper_T/scripts/make_anon_archive.py
"""
import hashlib, io, os, re, shutil, subprocess, sys, tempfile, tokenize, zipfile

H = os.path.dirname(os.path.abspath(__file__))
PT = os.path.dirname(H)
ROOT = os.path.dirname(os.path.dirname(PT))
OUTDIR = os.path.join(PT, "anon_archive")
ZIP = os.path.join(OUTDIR, "paper_T_supplementary_anon.zip")

# (repository prefix, archive prefix); a file is packed if its tracked path starts with a prefix.
COMPUTE = ["sim_priced", "noisy_irreducible", "circuit_budget", "parity_memory"]   # the only ones the paper cites
MAP = [
    ("V3/paper_T/NUMBERS.md", "NUMBERS.md"),
    ("V3/theory/scripts/", "scripts/"),
    ("V3/paper_T/scripts/engineering_example.py", "scripts/engineering_example.py"),
    ("V3/paper_T/scripts/make_tables.py", "scripts/make_tables.py"),
    ("V3/paper_T/scripts/lean_coverage.py", "scripts/lean_coverage.py"),
    ("V3/paper_T/scripts/check_outputs_archive.py", "scripts/check_outputs.py"),
    ("V3/paper_T/scripts/out/", "scripts/out/"),
    ("V3/paper_T/tab_coverage.tex", "scripts/tables/tab_coverage.tex"),
    ("V3/paper_T/tab_minibs.tex", "scripts/tables/tab_minibs.tex"),
    ("V3/paper_T/tab_eng.tex", "scripts/tables/tab_eng.tex"),
    ("V3/paper_T/derived_numbers.tex", "scripts/tables/derived_numbers.tex"),
    ("papers/p1_theory/scripts/rates/p4lib.py", "aux/bounds/rates/ratelib.py"),
    ("papers/p1_theory/scripts/", "aux/bounds/"),
] + [(f"papers/p4_compute/scripts/{c}.py", f"aux/compute/{c}.py") for c in COMPUTE] \
  + [(f"papers/p4_compute/results/{c}.json", f"aux/compute/results/{c}.json") for c in COMPUTE] + [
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
    ("p4lib", "ratelib"),
]
# references to other manuscripts, revision history and tooling that are safe to rewrite in code too
SAFE = [
    (re.compile(r"exp/p\d+/battleship/out/"), "data/"),
    (re.compile(r" ?\(the round-\d+ P3 design\)"), ""),
    (re.compile(r" ?\(round-\d+ revision\)"), ""),
    (re.compile(r" ?\(was §[^)]*\)"), ""),
    (re.compile(r" ?\(`exp/eng/[\w/]*`\)"), ""),
]
# the same in prose (.md, .lean, .txt): never applied to .py/.json, where P1, P4 are also code identifiers
PROSE = [
    (re.compile(r"executable `circuit_eval` used by the companion benchmark"), "executable `circuit_eval` (netlist evaluator; not used by the paper)"),
    (re.compile(r"\bCompanion to "), "Accompanies "),
    (re.compile(r"average-case companion"), "average-case counterpart"),
    (re.compile(r" ?\(price of computation, P4\)"), " (price of computation)"),
    (re.compile(r"the price of computation \(P4\)"), "the price of computation"),
    (re.compile(r"\bthe earlier P1 examples\b"), "the earlier examples"),
    (re.compile(r"\bP1's\b"), "the paper's"),
    (re.compile(r"\bP1 results are cited by name\b"), "Results are cited by name"),
    (re.compile(r"\bP4 results:"), "Computation results:"),
    (re.compile(r"\b(in|of|for|from|into|to|as in|used in|than) P[14]\b"), r"\1 the paper"),
    (re.compile(r"\((?:P[14]),? "), "("),
    (re.compile(r"\bthe paper and P4\b"), "the paper"),
    (re.compile(r"\bP4's\b"), "the computation section's"),
    (re.compile(r"\bThe P4 reading\b"), "The computation reading"),
    (re.compile(r"\bP4 asks\b"), "the computation section asks"),
    (re.compile(r"= P1 success"), "= the paper's success"),
    (re.compile(r";\s+P[14]\s+(?=Prop|Thm)"), "; the paper's "),
    (re.compile(r"\bP[14]\s+(?=(?:Sec|Thm|Prop|Def|Cor|Lemma|style|running|is|splits|conversion|defines|`|\())"), "the paper "),
    (re.compile(r"\(`sec_model\.tex`, Def\. 1–3\)"), "(Section 2)"),
    (re.compile(r"Status: theory note for later folding into the paper \(draft section: [^)]*\)\."),
     "Status: development note; the results used are stated and proved in the paper and its supplement."),
    (re.compile(r"\bsupplement S5\b"), "supplement S7"),        # rates supplement of this submission
    (re.compile(r"Phase A, item 3 of `ROADMAP\.md` \(§2\.1\)\. "), ""),
]
# literal fixes of docstrings in .py files (each must apply somewhere; see build())
PY_FIX = [
    ("Battleship numbers in P1 (", "Battleship numbers in the paper ("),
    ("rates section of P1 (", "rates section of the paper ("),
    ("(used in P1)", "(used in the paper)"),
    ("; supplement S5).", "; supplement S7)."),
    ("(supplement S5;", "(supplement S7;"),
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
] + SAFE

# forbidden in every packed text file and path (case-insensitive)
FORBID_CI = re.compile(
    r"/home/|kyriacou|stelios|stylianos|reneubio|saisho|github|mti-v3|repos/|papers/p[0-9]|\bV3/"
    r"|claude|opus|sonnet|haiku|anthropic|openai|\bgpt-?\d|gemini|hermes|copilot|cursor\.sh"
    r"|companion|referee|secrets/|predecessor|combined manuscript|first draft|reviewer|\bround[- ]?\d"
    r"|A_Mathematical_Theory|\bexp/|p\d_(?:theory|compute)|p\dlib|airfoil_p\d", re.I)
# forbidden, case-sensitive: the title of an earlier manuscript, the repository name
FORBID_CS = re.compile(r"Price of Computation|\bmti\b")
# manuscript labels (P1, P4N, ...); allowed only as code identifiers in .py/.json (P1 = ..., KL(P0, P1), "P1": ...)
LABEL = re.compile(r"\bP[0-9]+N?\b")
HASH = re.compile(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*[0-9])[0-9a-f]{7,12}\b")


def label_hits(name, txt):
    code = name.endswith((".py", ".json"))
    for m in LABEL.finditer(txt):
        if m.group(0) == "P0":          # P0 is the prior/null channel in the notation, never a manuscript
            continue
        nxt = txt[m.end():m.end() + 8].lstrip(" ")
        if code and nxt[:1] in "=,)]|\"'[.":
            continue
        yield m


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return out.split("\n")


def target(path):
    for src, dst in MAP:
        if path == src or (src.endswith("/") and path.startswith(src)):
            return dst + path[len(src):] if src.endswith("/") else dst
    return None


PY_USED = set()


def scrub(text, name=""):
    for a, b in REWRITE:
        text = text.replace(a, b)
    for r, b in REWRITE_RE:
        text = r.sub(b, text)
    if name.endswith((".py", ".json")):
        for a, b in PY_FIX:
            if a in text:
                PY_USED.add(a)
                text = text.replace(a, b)
    else:
        for r, b in PROSE:
            text = r.sub(b, text)
    return text


ARCHIVE_NOTE = """**This archive.** Paths in this file are relative to the archive root. The rows cited as BN:row and CN:row are
in `aux/bounds/NUMBERS.md` and `aux/compute/NUMBERS.md` (extracts that keep the row numbers of the full provenance
tables), packed beside the scripts and outputs they cite."""


def numbers_top(text):
    """the archive copy of NUMBERS.md: repository-only paragraph replaced by a note on the archive"""
    text, n = re.subn(r"<!-- repo-only -->.*?<!-- /repo-only -->", ARCHIVE_NOTE, text, flags=re.S)
    assert n == 1, "repo-only block missing in NUMBERS.md"
    return text


def cited_rows(top, tag):
    rows = {int(r) for r in re.findall(tag + r":(\d+)", top)}
    for a, b in re.findall(tag + r" rows (\d+)[–-](\d+)", top):
        rows |= set(range(int(a), int(b) + 1))
    return rows


BN_HEAD = """# aux/bounds/NUMBERS.md: provenance rows cited as BN:row

Extract of the provenance table for the auxiliary Battleship, value, alpha-family and rate numbers. Only the rows
cited in `NUMBERS.md` are kept, each with its row number in the full table, so that every citation BN:row resolves
here. Paths are relative to the archive root.

* **BE** = `aux/bounds/out/battleship_example.json` (script `aux/bounds/battleship_example.py`). The 8×8 rows read
  `data/s0_by_L.json`, an exact enumeration of the board generator's prior per ship-length multiset; that data set is
  not redistributed, and the values used are re-exported in `battleship_example.json`.
* value rows: `aux/bounds/out/value_bits.json` (script `aux/bounds/value_bits.py`, seed 20261227).
* **AF** = `aux/bounds/out/alpha_family.json` (script `aux/bounds/alpha_family.py`, seed 20261228; 28 checks).
* **R/** = `aux/bounds/rates/results/` (scripts `aux/bounds/rates/e1–e8*.py`, run from `aux/bounds/rates/`).
* *derived* = one-line arithmetic given in the row. Supplement section numbers refer to this submission's supplement.

| row | number | source |
|---|---|---|
"""
CN_HEAD = """# aux/compute/NUMBERS.md: provenance rows cited as CN:row

Extract of the provenance table for the auxiliary computation numbers. Only the rows cited in `NUMBERS.md` are kept
(plus row 36, which rows 35 and 37 refer to), each with its row number in the full table, so that every citation
CN:row resolves here. Paths are relative to the archive root.

* **TH/x** = `aux/compute/results/x.json`, written by `aux/compute/x.py` (all checks PASS) for
  x ∈ {sim_priced, noisy_irreducible, circuit_budget, parity_memory}.

| row | number | source |
|---|---|---|
"""
# the full tables number supplement sections of another layout; map them to this submission's supplement
SUPP = [(re.compile(r"\b(supp\.|supplement) S3\b"), r"\1 S2"), (re.compile(r"\b(supp\.|supplement) S5\b"), r"\1 S7")]
ROW_FIX = [(" ; PN `theory.toy_*`", ""), ("; PN `theory.toy_*`", "")]
REL = {"papers/p1_theory/NUMBERS.md": "aux/bounds/", "papers/p4_compute/NUMBERS.md": "aux/compute/"}


def extract(src, head, rows):
    lines = open(os.path.join(ROOT, src), encoding="utf-8").read().split("\n")
    out = [head.rstrip("\n")]
    for r in sorted(rows):
        line = lines[r - 1]
        assert line.startswith("| ") and not line.startswith("| number") and not line.startswith("|---"), (src, r, line)
        for a, b in ROW_FIX:
            line = line.replace(a, b)
        line = line.replace("`scripts/", "`" + REL[src])      # paths relative to the manuscript directory
        for rx, b in SUPP:
            line = rx.sub(b, line)
        out.append(f"| {r} {line}")
    return scrub("\n".join(out) + "\n")


README = """# Anonymized supplementary archive

Code, outputs and formal proofs for the submission. Paths printed in the anonymous PDFs refer to this layout.

* `NUMBERS.md` maps every number in the paper and the supplement to the script and output that produce it.
* `scripts/` numerical checks (`core_checks.py`, `dual_role.py`, `anatomy_compute.py`, `measurement.py`,
  `knowledge_conversion.py`, `engineering_example.py`) with outputs in `scripts/out/`; `make_tables.py` re-renders
  the paper's tables and derived-number macros from those outputs (into `scripts/out_tables/` when run inside this
  archive); `tables/` holds the rendered files of the submission; `lean_coverage.py` needs the paper sources and is
  included for reference.
* Reproducibility check: `python3 scripts/check_outputs.py` re-runs every numerical check in a scratch copy,
  compares each fresh output byte for byte with `scripts/out/`, re-renders the tables and compares them with
  `scripts/tables/`; it fails on any difference (about 10 minutes on an idle machine; optional arguments restrict it
  to the named scripts).
* `aux/` auxiliary scripts for the value, alpha-family, rate, computation and mini-Battleship numbers, each with
  its outputs (`aux/bounds/NUMBERS.md` and `aux/compute/NUMBERS.md` hold the rows cited as BN:row and CN:row in
  `NUMBERS.md`). Some of them read data sets that are not redistributed; their outputs are included.
* `lean/` Lean 4 project (Mathlib). `cd lean && lake build`; `lake env lean Axioms.lean` reproduces
  `lean/axioms_output.txt`.

Python: numpy and scipy. Every script is seeded; `measurement.py` and `knowledge_conversion.py` draw each test from
its own random stream, so their outputs are reproducible bit for bit on the same numpy version.
"""


def violations(members):
    bad = []
    for name, data in members.items():
        for rx in (FORBID_CI, FORBID_CS, LABEL):
            if rx is not LABEL and rx.search(name):
                bad.append((name, "path"))
        try:
            txt = data.decode("utf-8")
        except UnicodeDecodeError:
            txt = data.decode("latin-1")
            if FORBID_CI.search(txt) or FORBID_CS.search(txt):
                bad.append((name, "binary"))
            continue
        hits = list(FORBID_CI.finditer(txt)) + list(FORBID_CS.finditer(txt)) + list(label_hits(name, txt))
        if name.endswith(".md"):            # commit hashes are searchable in the public repository
            hits += list(HASH.finditer(txt))
        for m in hits:
            bad.append((name, txt[max(0, m.start() - 50):m.end() + 50].replace("\n", " ")))
    return bad


def code_intact(name, before, after):
    """scrubbing may change strings and comments of a script, never its code: same identifiers and operators"""
    def toks(src):
        keep = (tokenize.NAME, tokenize.OP, tokenize.NUMBER)
        return [t.string for t in tokenize.generate_tokens(io.StringIO(src).readline) if t.type in keep]
    compile(after, name, "exec")
    assert toks(before) == toks(after), f"scrubbing changed the code of {name}"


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
            text = data.decode("utf-8")
            if dst == "NUMBERS.md":
                text = numbers_top(text)
            data = scrub(text, dst).encode("utf-8")
            if dst.endswith(".py"):
                code_intact(dst, text.replace("p4lib", "ratelib"), data.decode())
        except UnicodeDecodeError:
            pass
        members[dst] = data
    unused = [a for a, _ in PY_FIX if a not in PY_USED]
    assert not unused, f"PY_FIX entries no longer apply: {unused}"
    top = members["NUMBERS.md"].decode()
    members["aux/bounds/NUMBERS.md"] = extract("papers/p1_theory/NUMBERS.md", BN_HEAD, cited_rows(top, "BN")).encode()
    members["aux/compute/NUMBERS.md"] = extract("papers/p4_compute/NUMBERS.md", CN_HEAD,
                                                cited_rows(top, "CN") | {36}).encode()
    members["README.md"] = README.encode()
    bad = violations(members)
    if bad:
        for b in bad[:60]:
            print("FORBIDDEN:", b)
        sys.exit(f"{len(bad)} forbidden strings survive; archive not written")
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
    """unpack; every BN/CN citation resolves; every packed path printed in NUMBERS.md exists; the tables re-render"""
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    try:
        zipfile.ZipFile(ZIP).extractall(tmp)
        sup = os.path.join(tmp, "supplement")
        top = open(os.path.join(sup, "NUMBERS.md")).read()
        for tag, f in [("BN", "aux/bounds/NUMBERS.md"), ("CN", "aux/compute/NUMBERS.md")]:
            have = {int(r) for r in re.findall(r"^\| (\d+) \|", open(os.path.join(sup, f)).read(), re.M)}
            missing = cited_rows(top, tag) - have
            assert not missing, f"{tag} rows {sorted(missing)} missing from {f}"
        texts = [open(os.path.join(sup, f)).read() for f in ["NUMBERS.md", "aux/bounds/NUMBERS.md", "aux/compute/NUMBERS.md"]]
        for p in sorted({p for t in texts for p in re.findall(r"`((?:scripts|aux|lean)/[\w./-]+)`", t)}):
            if "*" in p or "–" in p or "/x." in p:
                continue
            assert os.path.exists(os.path.join(sup, p)), f"NUMBERS path {p} not in the archive"
        s = os.path.join(sup, "scripts")
        py = sys.executable
        subprocess.run([py, "make_tables.py"], cwd=s, check=True, capture_output=True)
        for t in ["tab_coverage.tex", "tab_minibs.tex", "tab_eng.tex", "derived_numbers.tex"]:
            a = open(os.path.join(s, "out_tables", t)).read()
            assert a == open(os.path.join(s, "tables", t)).read(), f"{t} differs from the packed table"
            assert a == scrub(open(os.path.join(PT, t)).read()), f"{t} differs when rendered inside the archive"
        print("smoke test: BN/CN rows and NUMBERS paths resolve; tables re-rendered inside the archive equal the committed tables")
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    build()
    smoke_test()
