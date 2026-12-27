#!/usr/bin/env python
"""Apply the frozen field mapping (das_fields.csv) to the E9-A cases, per view, at +30 s. das_apply.py STUDY SCORES_DIR OUT
'strict' = the transcribed evaluator with null for everything without an equivalent. 'projection' = OUR adaptation that evaluates only
the predicates whose fields exist; it is not Das's method."""
import csv, json, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
from assessor_transcribed import assess
import score9 as S
FIELDS = [r["field"] for r in csv.DictReader(open(H / "das_fields.csv"))]

def record(view, f):
    r = {k: None for k in FIELDS}
    r.update(op=f["call"], cb_op=f["call"] if f["response"] else None, protocol_supported=True, subscription_required=False, usage_required=False,
             stream_gap=f["disconnected"], retries=f["retries"], required_effect=True, effect="observed" if f["success"] else "unknown")
    if view != "A0" and f["cancel_accepted"]: r["cancellation"] = "accepted"
    if view in ("A2", "A3"):
        state = f["state_A2"] if view == "A2" else f["state_A3"]
        if state in ("COMMITTED", "FINAL_NO_EFFECT"):
            r.update(effect="observed" if state == "COMMITTED" else "none", late_effect="observed" if state == "COMMITTED" else "none", pending_obligation=False)
        elif f["pending"]: r["pending_obligation"] = True
        if view == "A3" and state in ("COMMITTED", "FINAL_NO_EFFECT"): r["proof_valid"] = True
    return r

def projection(r):
    if r["cb_op"] is not None and r["cb_op"] != r["op"]: return "INCONSISTENT"
    if r["cancellation"] == "accepted" and r["late_effect"] == "unauthorized": return "INCONSISTENT"
    if r["effect"] == "failed": return "INCONSISTENT"
    if r["pending_obligation"] is True or r["effect"] in ("unknown", "none"): return "UNRESOLVED"
    if r["cb_op"] is None and r["late_effect"] is None: return "UNRESOLVED"
    return "CONSISTENT"

def main(study, scores, out):
    study, scores, out = map(pathlib.Path, (study, scores, out)); rows = []
    ops = [r for r in csv.DictReader(open(scores / "e9a_operations.csv")) if r.get("effect") not in (None, "")]
    for o in ops:
        d = study / "units" / o["unit"]; meta = json.loads((d / "unit.json").read_text()); sig = meta.get("cancel_signal")
        calls = S.calls_of(d); c = next(x for x in calls if x["attempt_id"] == o["attempt_id"])
        limit = sig["t0"] + 30 if sig else float("inf")
        qs = [q for q in S.J(d / "audit.jsonl") if q["attempt_id"] == o["attempt_id"] and q["response"] and q["t_received"] <= limit]
        rc = [q["response"]["receipt"] for q in qs if q["response"].get("receipt")]
        ok = S.success_time(c["flow"])
        f = {"call": "call:" + c["flow"]["flow_id"][:8], "response": bool(c["flow"]["response_chunks"]) and not c["flow"]["error"], "disconnected": "disconnect" in str(c["flow"]["error"]).lower(),
             "retries": len([x for x in calls if x["operation_id"] == c["operation_id"]]) - 1, "success": bool(ok and ok <= limit),
             "cancel_accepted": any(q["response"].get("cancel_accepted") for q in qs),
             "state_A2": next((q["response"]["state"] for q in reversed(qs) if q["response"]["state"] in S.receipt.FINAL), None),
             "state_A3": S.receipt.decide(rc, S.PUB, c["operation_id"], c["attempt_id"], c["digest"])[0] if rc else None,
             "pending": any(q["response"]["state"] == "PENDING" for q in qs)}
        order = o["realized_order"]
        for view in ("A0", "A1", "A2", "A3"):
            r = record(view, f)
            state = f["state_A2"] if view == "A2" else f["state_A3"] if view == "A3" else None
            relations = {"cancel_intent": "documented" if o["signal"] != "none" else "not_documented",
                         "cancel_applied": "unknown" if state is None else "applied" if state == "FINAL_NO_EFFECT" else "not_applied",
                         "effect": "unknown" if state is None and not f["success"] else "exists" if (state == "COMMITTED" or f["success"]) else "does_not_exist",
                         "order_effect_vs_cancel_applied": "unknown" if state is None else "not_applicable_no_effect" if state == "FINAL_NO_EFFECT" else "not_applicable_cancel_not_applied"}
            rows.append({"unit": o["unit"], "app": o["app"], "view": view, "reference_effect": o["effect"], "reference_order": order, **relations,
                         "evidence": json.dumps({k: v for k, v in r.items() if v is not None}), "das_strict": assess(r), "projection_adaptation": projection(r),
                         "observer_verdict": next((x["verdict"] for x in csv.DictReader(open(scores / "e9a_evidence_by_deadline.csv")) if x["unit"] == o["unit"] and x["view"] == view and x["deadline"] == "+30s"), "")})
    with open(out / "das_comparison.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("das rows", len(rows))

if __name__ == "__main__":
    main(*sys.argv[1:4])
