#!/usr/bin/env bash
# One offline command; no service is started. PY must provide numpy/scipy (bootstrap, ranking) and matplotlib (figures).
#  private package: unit tests -> scoring of the sealed predictions with the reference -> figures, claim map, recount.
#     RECOMPUTE=1 also recomputes the predictions from the captures and compares them with the sealed ones.
#  shareable package: figures, claim map and recount from results/*.csv.
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}
if [ -d study/units ] && [ -f private/reference.csv ]; then
  $PY tests/test_rules13.py > results/tests.out 2>&1 || { echo "tests failed"; exit 1; }
  $PY score14.py study/units pred14 private/reference.csv results manifest14.csv > results/score.out || exit 1
  if [ "${RECOMPUTE:-0}" = 1 ]; then rm -rf recomputed; $PY predict14.py study/units recomputed > /dev/null || exit 1
    python3 - <<'P' || exit 1
import csv, json
def tab(d):
    m = json.load(open(d + "/private_map.json")); return {(m[r["batch"]], r["call_flow"], r["method"]): (r["decision"], r["task_flow"], r["candidates"], r["margin"], r["note"]) for r in csv.DictReader(open(d + "/predictions.csv"))}
a, b = tab("pred14"), tab("recomputed"); print("recomputed predictions identical:", a == b); raise SystemExit(0 if a == b else 1)
P
  fi
else echo "private inputs not present: derived-data mode"; fi
$PY analysis14.py || exit 1
sha256sum results/*.csv results/check_counts.json claim_map.csv > results.sha256; grep -c . results.sha256
