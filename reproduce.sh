#!/usr/bin/env bash
# Recount every table from the published call-level data. Offline; needs python3 with numpy.
# The frozen scripts are byte-identical to the ones used in the studies and address each other by their original
# working-folder ids (second column of layout.tsv). This script copies the tree into .build/ under those ids,
# runs each study's own reproduce.sh there and compares the regenerated hashes with the committed ones.
set -u; cd "$(dirname "$0")"; rm -rf .build; mkdir .build
while IFS=$'\t' read -r dir id; do [ -n "$dir" ] && cp -r "$dir" ".build/$id" && [ -f ".build/$id/PACKAGE_README.md" ] && mv ".build/$id/PACKAGE_README.md" ".build/$id/README.md"; done < layout.tsv
rc=0
while IFS=$'\t' read -r dir id; do
  [ -f ".build/$id/reproduce.sh" ] || continue
  cp ".build/$id/results.sha256" ".build/$id.expected"
  if (cd ".build/$id" && bash reproduce.sh > ../$id.log 2>&1) && diff -q ".build/$id/results.sha256" ".build/$id.expected" > /dev/null; then echo "OK    $dir"; else echo "FAIL  $dir (see .build/$id.log)"; rc=1; fi
done < layout.tsv
exit $rc
