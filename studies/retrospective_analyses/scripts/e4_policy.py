"""E4 policy overlay on recorded traces (post hoc, synthetic policy; no new traffic).
In every batch each request is in turn the only one without permission (all choices enumerated, so no random draw). A call is a
violation when its true requester is the unauthorised one. For each attribution policy we count, over all choices:
violations attributed to the violator; violations attributed to an authorised requester (false accusation); violations left
unattributed; and compliant calls attributed to the violator (phantom violation).
e4_policy.py NAME PRED_DIR(predictions.csv + private_map.json) REFERENCE_CSV THRESHOLD OUT_DIR"""
import csv, json, pathlib, sys, collections as C
name, pd, ref, thr, out = sys.argv[1:6]; pd, out = pathlib.Path(pd), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); thr = float(thr)
pm = json.load(open(pd / "private_map.json")); G = C.defaultdict(dict)
for r in csv.DictReader(open(ref)):
    if r["reference"] == "strong": G[r["unit"]][r["flow_id"]] = r["true_task_flow_id"]
P = C.defaultdict(dict)
for r in csv.DictReader(open(pd / "predictions.csv")): P[(pm[r["batch"]], r["call_flow"])][r["method"]] = r
def assigned(u, f, policy):
    d = P[(u, f)]; s = d["mpc_all"]; rk = d.get("rank_mpc_all")
    if policy == "strict": return s["task_flow"] if s["decision"] == "assigned" else None
    if s["decision"] == "assigned": return s["task_flow"]
    if not rk or rk["decision"] != "assigned": return None
    if policy == "rank_forced": return rk["task_flow"]
    return rk["task_flow"] if float(rk["margin"]) >= thr else None
rows = []
for policy in ("strict", "rank_threshold", "rank_forced"):
    a = C.Counter(); per_app = C.defaultdict(C.Counter)
    for u, g in G.items():
        reqs = sorted(set(g.values())); app = next(p for p in u.split("-") if p in ("V06", "V07", "V08"))
        for bad in reqs:
            for f, t in g.items():
                x = assigned(u, f, policy)
                for k in (a, per_app[app]):
                    if t == bad:
                        k["violations"] += 1; k["violation_attributed_to_violator" if x == bad else "violation_unattributed" if x is None else "false_accusation_of_authorised_requester"] += 1
                    else:
                        k["compliant_calls"] += 1; k["phantom_violation"] += x == bad; k["compliant_attributed_correctly"] += x == t
            k = a; k["scenarios"] += 1
    for sc, k in [("all", a)] + sorted(per_app.items()):
        v = k["violations"]; att = k["violation_attributed_to_violator"] + k["false_accusation_of_authorised_requester"]
        rows.append({"dataset": name, "scope": sc, "policy": policy, "scenarios": a["scenarios"] if sc == "all" else "", "violations": v, "attributed_to_violator": k["violation_attributed_to_violator"], "false_accusations": k["false_accusation_of_authorised_requester"],
                     "unattributed": k["violation_unattributed"], "false_accusations_pct_of_attributed": "NA" if not att else round(100 * k["false_accusation_of_authorised_requester"] / att, 1), "false_accusations_pct_of_violations": round(100 * k["false_accusation_of_authorised_requester"] / v, 1),
                     "violations_resolved_pct": round(100 * k["violation_attributed_to_violator"] / v, 1), "compliant_calls": k["compliant_calls"], "phantom_violations": k["phantom_violation"]})
with open(out / "policy_audit.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    if r["scope"] == "all": print(name, r["policy"].ljust(15), "violations", r["violations"], "resolved", r["attributed_to_violator"], f'({r["violations_resolved_pct"]}%)', "false accusations", r["false_accusations"], f'({r["false_accusations_pct_of_attributed"]}% of attributed)', "unattributed", r["unattributed"], "phantom", r["phantom_violations"], "of", r["compliant_calls"])
