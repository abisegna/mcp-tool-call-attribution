#!/usr/bin/env bash
# Recount tables from published scores and verify the release checksums. Offline; needs python3 with numpy.
# The original scripts for Studies 1-6 are byte-identical to the ones used in the studies and address each other by their original
# working-folder ids (second column of layout.tsv). This script copies the tree into .build/ under those ids,
# runs each study's own reproduce.sh there and compares the regenerated hashes with the committed ones.
set -u; cd "$(dirname "$0")"; rm -rf .build; mkdir .build
while IFS=$'\t' read -r dir id; do [ -n "$dir" ] && cp -r "$dir" ".build/$id" && [ -f ".build/$id/PACKAGE_README.md" ] && mv ".build/$id/PACKAGE_README.md" ".build/$id/README.md"; done < layout.tsv
rc=0
while IFS=$'\t' read -r dir id; do
  [ "$id" != study10_independent_lookups ] || continue  # included in the portable checks below
  [ -f ".build/$id/reproduce.sh" ] || continue
  cp ".build/$id/results.sha256" ".build/$id.expected"
  if (cd ".build/$id" && bash reproduce.sh > ../$id.log 2>&1) && diff -q ".build/$id/results.sha256" ".build/$id.expected" > /dev/null; then echo "OK    $dir"; else echo "FAIL  $dir (see .build/$id.log)"; rc=1; fi
done < layout.tsv
# Later studies provide portable entry points and use the repository layout directly.
export PYTHONDONTWRITEBYTECODE=1
for id in study7_heterogeneous_requests study8_restarts model_checks study9_qwen7b_followup \
          retrospective_analyses retrospective_analyses/timing_tolerance study10_independent_lookups study11_search_then_lookups; do
  log=".build/${id##*/}.log"
  out=".build/${id##*/}/recounted"
  if python3 support/recount.py "studies/$id" "$out" > "$log" 2>&1; then
    echo "OK    studies/$id"
  else
    echo "FAIL  studies/$id (see $log)"
    rc=1
  fi
done
if python3 extensions/check.py > .build/extensions.log 2>&1; then
  echo "OK    extensions"
else
  echo "FAIL  extensions (see .build/extensions.log)"
  rc=1
fi
exit $rc
