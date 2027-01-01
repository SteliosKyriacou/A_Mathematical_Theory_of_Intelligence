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
* The supplementary archive for an anonymous submission must be anonymised separately (strip `.git`, author names
  in Lean file headers, `NUMBERS.md` paths).
