#!/bin/bash
# verify the five revealed P2x sets (commitment + regenerated answer key)
cd /home/stelios/repos/mti
PY=.venv/bin/python
while read -r line; do
  fam=$(sed -E 's/.*family=([^ ]+).*/\1/' <<<"$line"); tag=$(sed -E 's/.* tag=([^ ]+).*/\1/' <<<"$line")
  git=$(sed -E 's/.* git=([^ ]+).*/\1/' <<<"$line"); seed=$(sed -E 's/.* seed=([^ ]+).*/\1/' <<<"$line")
  com=$(sed -E 's/.* commitment=([^ ]+).*/\1/' <<<"$line"); th=$(sed -E 's/.* tasks_sha256=([^ ]+).*/\1/' <<<"$line")
  bv=$(sed -E "s/.* beacon_value='([^']+)'.*/\1/" <<<"$line"); bs=$(sed -E "s/.* beacon='([^']+)'.*/\1/" <<<"$line")
  if [ "$fam" = airfoil_bez ]; then tool=exp/eng/airfoil_bez/fresh_set.py; else tool=exp/p2x/fresh.py; fi
  echo "=== verify $fam $tag"
  nice -n 19 $PY $tool verify --family $fam --tag $tag --git-commit $git --seed $seed --commitment $com \
     --beacon-spec "$bs" --beacon-value $bv --tasks-sha256 $th 2>&1 | grep -Ev '^(c|fn|lg)[0-9]+ ' | grep -E 'commitment|answer key|tasks'   # keep the commitment line (per-task lines pushed it out of tail -5)
done < exp/p2x/revealed/REVEAL.txt
echo DONE
