#!/usr/bin/env python
"""PRIVATE. reference.csv (blind id, call -> true client request) with the same rules as the frozen score9. make_reference.py STUDY PRED OUT"""
import csv, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P9 = H.parent
sys.path.insert(0, str(P9))
import score9 as S

def main(study, pred, out):
    study, pred = map(pathlib.Path, (study, pred)); rows = []
    for m in csv.DictReader(open(pred / "private_blind_map.csv")):
        d = study / "units" / m["unit"]; app = m["unit"].split("-")[1]
        att = S.E7.predictions(d, app); ct = S.E8.c_requests(d, app)
        if not att: continue
        truth, _ = S.E8.truth_node(d, att, ct)
        raw = {r["flow_id"]: r for r in S.J(d / "raw_B.jsonl") if "flow_id" in r}
        s2 = S.second_signal(d, [raw[p["flow_id"]] for p in att], ct)
        _, conversation, n, profile, block = m["unit"].split("-")[1:]
        for i, (a, b) in enumerate(zip(truth, s2)):
            t, strength = (None, "none") if a is None else (a, "weak") if b is None else (a, "strong") if a == b else (None, "conflict")
            rows.append({"blind_id": m["blind_id"], "unit": m["unit"], "app": app, "conversation": conversation, "n": n[1:], "profile": profile, "block": block[1:],
                         "call": i, "flow_id": att[i]["flow_id"], "true_task_flow_id": "" if t is None else ct[t]["flow_id"], "reference": strength})
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("reference rows", len(rows))

if __name__ == "__main__":
    main(*sys.argv[1:4])
