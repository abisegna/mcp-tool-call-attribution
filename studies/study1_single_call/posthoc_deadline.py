#!/usr/bin/env python
"""POST HOC sensitivity (not in the frozen plan): what the response to each SCHEDULED status query said, whatever its arrival time.
posthoc_deadline.py STUDY SCORES_DIR OUT_CSV"""
import csv, json, pathlib, sys
study, scores, out = map(pathlib.Path, sys.argv[1:4]); rows = []
J = lambda p: [json.loads(l) for l in open(p)]
for o in csv.DictReader(open(scores / "e9a_operations.csv")):
    d = study / "units" / o["unit"]; t0 = json.loads((d / "unit.json").read_text())["cancel_signal"]["t0"]
    qs = [q for q in J(d / "audit.jsonl") if q["attempt_id"] == o["attempt_id"] and q["response"]]
    qs.sort(key=lambda q: q["t_received"])
    for name, q in zip(("immediate", "+1s", "+5s", "+30s"), qs):
        rows.append({"unit": o["unit"], "app": o["app"], "effect": o["effect"], "query": name, "received_s_after_t0": round(q["t_received"] - t0, 3), "state": q["response"]["state"]})
    if len(qs) != 4: print("unexpected number of queries", o["unit"], len(qs))
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
import collections as C
for k, n in sorted(C.Counter((r["app"], r["query"], r["effect"], r["state"]) for r in rows).items()): print(k, n)
for name in ("immediate", "+1s", "+5s", "+30s"):
    x = [r["received_s_after_t0"] for r in rows if r["query"] == name]; print(name, min(x), max(x))
