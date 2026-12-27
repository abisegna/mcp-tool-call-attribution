"""Post-scoring descriptive tables for 10B (written after scoring; adds no decision rule). analyze10.py  (run from phase10/)"""
import collections as C, csv, json, math, pathlib, sys, shutil, secrets
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(H / "core"))
import ours as O
U = H / "tenB/study/units"; OUT = H / "results/10B_extra"; OUT.mkdir(parents=True, exist_ok=True)
R_ = lambda p: list(csv.DictReader(open(p)))
def put(n, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / n, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"]); w.writeheader(); w.writerows(rows)
jl = lambda p: [json.loads(l) for l in open(p)] if p.exists() else []
calls = R_(H / "results/10B/calls.csv"); ref = R_(H / "tenB/reference_private.csv")
assume = {r["unit"]: r for r in R_(H / "results/10B/assumptions_by_batch.csv")}
preds = R_(H / "tenB/pred/predictions.csv"); pmap = json.loads((H / "tenB/pred/private_map.json").read_text())
manifest = R_(H / "tenB/manifest_planned.csv")
idx = {(r["unit"], r["call_flow"], r["method"]): r for r in calls}
batches, tasks_rows, timing, cand_rows, quality = [], [], [], [], []
mismatch = 0
for d in sorted(U.iterdir()):
    unit = d.name; uj = json.loads((d / "unit.json").read_text()); app = unit.split("-")[1]
    received = sum(e.get("event") == "received" for f in sorted((d / "registers").glob("*.jsonl")) for e in jl(f))
    hook = C.Counter(e.get("event") for e in jl(d / "app_register.jsonl"))
    rc = [r for r in ref if r["unit"] == unit]
    cl, tk, md, res = O.predict(d, app)                                        # offline regeneration, deterministic
    t0 = min(t["t0"] for t in tk)
    per_task = C.Counter(r["true_task_flow_id"] for r in rc if r["true_task_flow_id"])
    for i, t in enumerate(sorted(tk, key=lambda t: t["t0"])):
        tasks_rows.append({"unit": unit, "task_flow": t["flow"], "order_of_arrival": i, "calls_attributed_by_reference": per_task[t["flow"]]})
        timing.append({"unit": unit, "event": "task_request", "flow": t["flow"], "start_ms": round(1000 * (t["t0"] - t0), 3), "end_ms": round(1000 * (t["t1"] - t0), 3), "result_ms": ""})
    for c in cl:
        timing.append({"unit": unit, "event": "tool_call", "flow": c["flow"], "start_ms": round(1000 * (c["start"] - t0), 3), "end_ms": round(1000 * (c["out"] - t0), 3), "result_ms": "" if c["result"] is None else round(1000 * (c["result"] - t0), 3)})
    frozen = {(r["call_flow"], r["method"]): (r["decision"], r["task_flow"]) for r in preds if pmap[r["batch"]] == unit}
    for m, out_m in res.items():
        for c, (kind, ti, cand) in zip(cl, out_m):
            tf = tk[ti]["flow"] if ti is not None else ""
            mismatch += frozen.get((c["flow"], m)) != (kind, tf)
            cand_rows.append({"unit": unit, "call_flow": c["flow"], "method": m, "decision": kind, "candidate_task_flows": ";".join(tk[j]["flow"] for j in cand)})
    batches.append({"unit": unit, "app": app, "group": uj["group"], "conversation": uj["conversation"], "n": uj["tasks"], "profile": uj["profile"], "block": uj["block"],
                    "planned_tasks": int(uj["tasks"]), "started_tasks": len(tk), "tasks_with_ok_status": sum(t["status"] == "ok" for t in uj["tasks_private"]),
                    "tasks_without_call": sum(per_task[t["flow"]] == 0 for t in tk), "tasks_with_several_calls": sum(per_task[t["flow"]] > 1 for t in tk),
                    "server_received_calls": received, "proxy_captured_calls": len(cl), "app_tool_send_events": hook.get("tool_send", 0),
                    "strong_reference_calls": sum(r["reference"] == "strong" for r in rc), "weak": sum(r["reference"] == "weak" for r in rc), "conflict": sum(r["reference"] == "conflict" for r in rc), "none": sum(r["reference"] == "none" for r in rc),
                    "call_start_overlap_pairs": int(assume[unit]["call_start_overlap_pairs"]), "A1": assume[unit]["A1_one_call_per_task"]})
print("regenerated decisions differing from frozen predictions:", mismatch)
assert mismatch == 0
put("batches.csv", batches); put("tasks.csv", tasks_rows); put("timing_events.csv", timing); put("candidates_ours.csv", cand_rows)
put("manifest_executed.csv", [{"unit": b["unit"], "status": "completed", "planned": any(b["unit"] in m.values() for m in manifest)} for b in batches])
# reconciliation and reference quality per application and pool
tot = []
for key in sorted({(b["app"], b["group"]) for b in batches}) + [("all", "main"), ("all", "diag")]:
    g = [b for b in batches if key[0] in (b["app"], "all") and b["group"] == key[1]]
    s = {k: sum(int(b[k]) for b in g) for k in ("planned_tasks", "started_tasks", "tasks_with_ok_status", "tasks_without_call", "tasks_with_several_calls", "server_received_calls", "proxy_captured_calls", "app_tool_send_events", "strong_reference_calls", "weak", "conflict", "none")}
    tot.append({"app": key[0], "group": key[1], "batches": len(g), **s, "batches_violating_one_call_per_task": sum(b["A1"] == "violated" for b in g),
                "evaluable_fraction": round(s["strong_reference_calls"] / s["proxy_captured_calls"], 4)})
put("reconciliation.csv", tot)
# observed overlap strata, name x time factorial
strata, fact = [], []
ov = {b["unit"]: ("overlapping_call_starts" if int(b["call_start_overlap_pairs"]) else "no_overlap") for b in batches}
for grp in ("main", "diag"):
    base = [r for r in calls if r["group"] == grp and r["reference"] == "strong"]
    for cond in ("all", "P1_shared"):
        rs = [r for r in base if cond == "all" or (r["profile"] == "P1" and r["conv"] == "shared")]
        for stratum in ("overlapping_call_starts", "no_overlap"):
            for m in ("F", "M", "R", "T_result", "ct_pool_res", "tw_role_res"):
                v = [r["result"] for r in rs if r["method"] == m and ov[r["unit"]] == stratum]
                strata.append({"group": grp, "condition": cond, "stratum": stratum, "method": m, "N": len(v), "correct": v.count("correct"), "wrong": v.count("wrong")})
        for m, name, time in (("M_noname", "no", "stream_end"), ("R_noname", "no", "result_arrival"), ("M", "yes", "stream_end"), ("R", "yes", "result_arrival")):
            v = [r["result"] for r in rs if r["method"] == m]
            fact.append({"group": grp, "condition": cond, "method": m, "uses_tool_name": name, "time_of_completion": time, "N": len(v), "correct": v.count("correct"), "wrong": v.count("wrong")})
put("overlap_strata.csv", strata); put("factorial_name_time.csv", fact)
# Clopper-Pearson upper bound for batches with >= 1 wrong attribution
cp = []
for grp in ("main", "diag"):
    for m in sorted({r["method"] for r in calls}):
        for cond in ("all", "P1_shared"):
            per = C.defaultdict(list)
            for r in calls:
                if r["group"] == grp and r["method"] == m and r["reference"] == "strong" and (cond == "all" or (r["profile"] == "P1" and r["conv"] == "shared")): per[r["unit"]].append(r["result"])
            B = sum(bool({"correct", "wrong"} & set(v)) for v in per.values()); W = sum("wrong" in v for v in per.values())
            cp.append({"group": grp, "condition": cond, "method": m, "batches_with_a_decision": B, "batches_with_wrong": W,
                       "cp_upper_95_one_sided": round(1 - 0.05 ** (1 / B), 4) if B and not W else "NA"})
put("clopper_pearson.csv", cp)
# every call where a tracing baseline beats R, or errs
cases = []
for r in [r for r in calls if r["method"] == "R" and r["reference"] == "strong"]:
    k = (r["unit"], r["call_flow"])
    row = {"unit": r["unit"], "call_flow": r["call_flow"], "R": r["result"], **{m: idx[k + (m,)]["result"] for m in ("F", "M", "T_result", "ct_pool_res", "ct_role_res", "tw_role_res", "tw_mcp_res", "ct_mcp_res")}}
    if r["result"] == "wrong" or (r["result"] != "correct" and "correct" in list(row.values())[3:]): cases.append(row)
put("cases_against_R.csv", cases)
costs = []
for u in sorted({r["batch"] for r in preds}):
    s = {r["seconds"] for r in preds if r["batch"] == u and not r["method"].startswith(("tw_", "ct_"))}
    costs.append({"scope": "ours_all_variants", "unit": pmap[u], "seconds": max(map(float, s))})
for f, tool in (("tw_raw.json", "traceweaver"), ("ct_raw.json", "crosstrace")):
    for k, v in json.loads((H / "tenB/pred" / f).read_text()).items():
        costs.append({"scope": tool, "unit": k, "seconds": v.get("seconds", ""), "failure": v.get("error", "")})
put("costs_and_failures.csv", costs)
for r in tot: print(r)
for r in fact: print(r)
for r in strata:
    if r["condition"] == "all" and r["group"] == "main": print(r)
for r in cp:
    if r["method"] in ("F", "R", "M", "T_result"): print(r)
print("cases", len(cases), C.Counter(c["R"] for c in cases))
import statistics as S
v = [c["seconds"] for c in costs if c["scope"] == "ours_all_variants"]; print("ours s/batch median", S.median(v), "max", max(v))

# one minimal sanitized trace per wrong decision (times in ms from the first task request of the batch), frozen run and sensitivity S2
for tag, cpath in (("frozen", H / "results/10B/calls.csv"), ("S2_posthoc", H / "posthoc/S2_results/calls.csv")):
    if not cpath.exists(): continue
    T_ = {(t["unit"], t["flow"]): t for t in timing}
    out = []
    for r in R_(cpath):
        if r["result"] != "wrong" or r["reference"] != "strong": continue
        c, ch, tr = T_.get((r["unit"], r["call_flow"])), T_.get((r["unit"], r["task_flow"])), T_.get((r["unit"], r["true_task_flow"]))
        span = lambda x, k: "" if x is None else x[k]
        out.append({"unit": r["unit"], "method": r["method"], "call_flow": r["call_flow"], "call_start_ms": span(c, "start_ms"), "call_result_ms": span(c, "result_ms"),
                    "chosen_task_start_ms": span(ch, "start_ms"), "chosen_task_end_ms": span(ch, "end_ms"), "true_task_start_ms": span(tr, "start_ms"), "true_task_end_ms": span(tr, "end_ms")})
    put(f"errors_trace_{tag}.csv", out); print("errors", tag, len(out))
