#!/usr/bin/env bash
# One offline command: tables, figure and claim map from the sealed predictions. Nothing is started.
#   private package: score15.py on pred15 with the Phase 14 reference, then analysis15.py.
#   REGENERATE=1 (private, needs the TraceWeaver authors' code and gurobipy): reruns the adapters on the frozen events into a scratch
#   directory and compares decisions per call with the sealed predictions.
#   shareable package: analysis15.py on results/*.csv.
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; PY=${PY:-python3}
if [ -f events_private/map.json ] && [ -f ../phase14/results/calls.csv ]; then
  $PY score15.py pred15 results > results/score.out || exit 1
  if [ "${REGENERATE:-0}" = 1 ]; then rm -rf regenerated; $PY predict15.py regenerated > /dev/null 2> regenerated.log || exit 1
    python3 -c "
import csv
t=lambda d:{(r['batch'],r['call_flow'],r['method']):(r['decision'],r['task_flow'],r['margin']) for r in csv.DictReader(open(d+'/predictions.csv'))}
a,b=t('pred15'),t('regenerated'); print('regenerated predictions identical:',a==b,'differences',sum(a[k]!=b.get(k) for k in a)); raise SystemExit(0 if a==b else 1)" || exit 1
  fi
else echo "private inputs not present: derived-data mode"; fi
$PY analysis15.py || exit 1
sha256sum results/*.csv results/check_counts.json results/controls.json claim_map.csv > results.sha256; grep -c . results.sha256
