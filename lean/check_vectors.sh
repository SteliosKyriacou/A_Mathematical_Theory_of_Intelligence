#!/usr/bin/env bash
# Differential test: Lean-compiled wordle_fb vs. exp/data/fb_vectors.txt ('guess answer expected').
set -euo pipefail
cd "$(dirname "$0")/MTI"
export PATH=$HOME/.local/mamba/root/envs/git/bin:$HOME/.elan/bin:$PATH
lake build wordle_fb >/dev/null
V=${1:-../../exp/data/fb_vectors.txt}
OUT=$(mktemp)
cut -d' ' -f1,2 "$V" | ./.lake/build/bin/wordle_fb > "$OUT"
paste -d' ' "$V" "$OUT" | awk '{n++; if ($3 != $4) {m++; if (m<=20) print "MISMATCH:", $0}} END {printf "vectors=%d mismatches=%d\n", n, m+0}'
rm -f "$OUT"
