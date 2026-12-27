#!/bin/bash
# PRIVATE package. Recompute predictions of the supplement, reference, scores and Das tables from the saved traffic and compare.
set -e
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; T=$(mktemp -d)
python3 predict9.py study "$T/blind" "$T/pred" > /dev/null
python3 - "$T" <<'P'
import csv, sys
def key(d):
    m = {r["blind_id"]: r["unit"] for r in csv.DictReader(open(d + "/private_blind_map.csv"))}
    return sorted((m[p["blind_id"]], p["call"], p["method"], p["decision"], p["task_flow_id"]) for p in csv.DictReader(open(d + "/predictions.csv")))
assert key("outputs/pred") == key(sys.argv[1] + "/pred"), "frozen-method predictions differ"
print("identical  frozen-method predictions (per unit and call)")
P
python3 supplement_offline_attribution/methods.py outputs/blind outputs/pred "$T/supp_pred" > /dev/null
python3 supplement_offline_attribution/make_reference.py study outputs/pred "$T/reference.csv" > /dev/null
python3 score9.py study manifest_planned.csv outputs/pred "$T/scores" > /dev/null
python3 supplement_offline_attribution/score_supp.py outputs/blind outputs/pred "$T/supp_pred" "$T/reference.csv" "$T/supp_scores" > /dev/null
python3 das/das_apply.py study "$T/scores" "$T/scores" > /dev/null
ok=0
cmp -s "$T/supp_pred/predictions.csv" outputs/supp_pred/predictions.csv && echo "identical  supplement predictions" || { echo "DIFFERENT supplement predictions"; ok=1; }
cmp -s "$T/reference.csv" outputs/private_reference.csv && echo "identical  private reference" || { echo "DIFFERENT reference"; ok=1; }
for d in scores supp_scores; do for f in outputs/$d/*.csv; do n=$(basename "$f"); if cmp -s "$f" "$T/$d/$n"; then echo "identical  $d/$n"; else echo "DIFFERENT  $d/$n"; ok=1; fi; done; done
python3 reproduce_tables.py "$T/rebuilt" || ok=1
rm -rf "$T"; exit $ok
