#!/bin/sh
# Build Paper T: main.pdf, main_anon.pdf, supplement.pdf, supplement_anon.pdf, and the top-level named copy.
# The supplements read the main labels through xr from filtered .aux files (labels only, no \bibcite).
# ./build.sh --check additionally re-runs every numerical script in a scratch copy and fails if any committed
# output, table or derived number differs from the re-run (scripts/check_outputs.py, ~10 min).
set -e
cd "$(dirname "$0")"
if [ "$1" = "--check" ]; then ${PYTHON:-/home/stelios/repos/mti/.venv/bin/python} scripts/check_outputs.py; fi
T=${TECTONIC:-/home/stelios/repos/mti/tectonic}
python3 scripts/make_tables.py >/dev/null 2>&1 || /home/stelios/repos/mti/.venv/bin/python scripts/make_tables.py
python3 scripts/lean_coverage.py >/dev/null
for f in main main_anon; do $T --keep-intermediates --keep-logs $f.tex; grep '^\\newlabel' $f.aux > labels_$f.aux; done
for f in supplement supplement_anon; do $T --keep-intermediates --keep-logs $f.tex; done
cp main.pdf ../A_Mathematical_Theory_of_Intelligence_Theory.pdf
for f in main main_anon supplement supplement_anon; do echo "$f: $(pdfinfo $f.pdf | grep Pages)"; done
