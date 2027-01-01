# Venue / submission notes for Paper T

* **Anonymity caveat.** The title, *A Mathematical Theory of Intelligence* (subtitle *Theory*), equals the name of the
  authors' public repository and of the top-level PDF `V3/A_Mathematical_Theory_of_Intelligence_Theory.pdf`. A reviewer
  who searches the title will find the repository. The title is an author decision and is kept; for double-blind
  venues, either declare the preprint per the venue policy or ask the venue whether a title search counts as a breach.
* The anonymous builds (`main_anon.pdf`, `supplement_anon.pdf`) contain no repository paths, no commit hash, no author
  names, no acknowledgments and no AI-contributor table (neutral AI-contribution sentence only). Paths are routed
  through `\anonpath`, `\thscript`, `\ptscript`, `\reused`, `\leandir`, `\leanfile` (macros.tex). Check with
  `pdftotext main_anon.pdf - | grep -i "papers/\|V3/\|repos\|kyriacou\|github"` (only the Battleship dataset URL and
  JMLR URLs in the bibliography may match).
* The anonymized supplementary archive exists: `anon_archive/paper_T_supplementary_anon.zip` (with `MANIFEST.txt`,
  sha256 per member), built by `python3 scripts/make_anon_archive.py` from the git-tracked files only. It packs
  `NUMBERS.md`, the paper's scripts and outputs (`scripts/`), the auxiliary scripts and their own NUMBERS files
  (`aux/bounds/`, `aux/compute/`, `aux/interp/`) and the Lean project (`lean/`), rewrites every repository path to the
  layout printed in the anonymous PDFs, scrubs names/affiliation/URLs, refuses to write the zip if any identifying
  string survives, and smoke-tests that the tables re-rendered inside the archive equal the committed ones. Rebuild
  it after every commit that changes scripts, outputs, Lean or NUMBERS.md. It is not uploaded anywhere.
