#!/usr/bin/env python
"""Elementary tables, resources, completeness, false verdicts and example traces (post-scoring, read-only on study/).
export9.py STUDY SCORES PRED SUPP_PRED REFERENCE OUT   (OUT gets elementary/ and traces/)"""
import collections as C, csv, datetime, json, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import score9 as S
study, scores, pred, supp, reference, out = map(pathlib.Path, sys.argv[1:7])
E = out / "elementary"; T = out / "traces"; E.mkdir(parents=True, exist_ok=True); T.mkdir(parents=True, exist_ok=True)
R = lambda p: list(csv.DictReader(open(p)))
man = {m["unit"]: m for m in R(H / "manifest_planned.csv")}
attempts, tasks, resources, complete, executed = [], [], [], [], []
for u in man:
    d = study / "units" / u; meta = json.loads((d / "unit.json").read_text()); part = man[u]["part"]
    executed.append({**man[u], "status": meta["status"], "started_utc": meta["started"], "finished_utc": meta["finished"]})
    resources.append({"unit": u, **{k: meta[k] for k in ("duration_s", "cpu_s", "mem_available_min_gib", "disk_free_gib")}})
    for t in meta.get("tasks_private", []):
        tasks.append({"unit": u, "task_uid": t.get("task_uid", u + "-" + str(t.get("task_id", ""))), "status": t.get("status"), "error": t.get("error", ""),
                      "duration_s": round(t["t1"] - t["t0"], 3) if "t1" in t and "t0" in t else ""})
    raw = {n: S.J(d / f"raw_{n}.jsonl") for n in "BC"}  # the control client has no view C
    flows = [r for n in "BC" for r in raw[n] if "flow_id" in r]
    calls = S.calls_of(d)
    complete.append({"unit": u, "part": part, "planned_tasks": man[u]["tasks"], "B_flows": sum("flow_id" in r for r in raw["B"]), "C_flows": sum("flow_id" in r for r in raw["C"]),
                     "tool_calls_on_B": len(calls), "flows_with_error": sum(bool(r.get("error")) for r in flows), "flows_without_response": sum(not r.get("response_chunks") for r in flows)})
    if part == "A":
        eff = S.truth_db(d)
        for c in calls:
            attempts.append({"unit": u, "operation_id": c["operation_id"], "attempt_id": c["attempt_id"], "effect_rows": sum(a == c["attempt_id"] for _, a in eff)})
    elif part == "Actl":
        eff = S.truth_db(d)
        for t in meta["tasks_private"]:
            for a in t.get("attempts", []):
                attempts.append({"unit": u, "operation_id": t.get("operation_id"), "attempt_id": a["attempt_id"], "effect_rows": sum(x == a["attempt_id"] for _, x in eff)})

blind = {r["blind_id"]: r["unit"] for r in R(pred / "private_blind_map.csv")}
preds = [{"unit": blind[p["blind_id"]], "call": p["call"], "flow_id": p["flow_id"], "method": p["method"], "decision": p["decision"], "task_flow_id": p["task_flow_id"]}
         for p in R(pred / "predictions.csv")]
refs = R(reference)
sp = {(p["blind_id"], int(p["call"]), p["method"]): p for p in R(supp / "predictions.csv")}
outcomes = []
for r in refs:
    for m in ("H", "L", "G", "T", "M", "F"):
        p = sp[r["blind_id"], int(r["call"]), m]
        res = "no_reference" if not r["true_task_flow_id"] else ("correct" if p["task_flow_id"] == r["true_task_flow_id"] else "wrong") if p["decision"] == "assigned" else p["decision"]
        outcomes.append({**{k: r[k] for k in ("unit", "app", "conversation", "n", "profile", "block", "call", "reference")}, "method": m, "result": res})
# false verdicts: every defined verdict that disagrees with the independent effect
false = [r for r in R(scores / "e9a_evidence_by_deadline.csv") if r["verdict"] != "UNKNOWN" and r["correct"] == "0"]
def put(name, rows, keys=None):
    keys = keys or list(dict.fromkeys(k for r in rows for k in r))
    with open(E / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print(name, len(rows))
put("manifest_executed.csv", executed); put("resources.csv", resources); put("capture_completeness.csv", complete); put("attempts.csv", attempts)
put("tasks.csv", tasks); put("predictions.csv", preds); put("method_outcomes.csv", outcomes); put("e9a_false_verdicts.csv", false)

# example traces: private chronology (provider worker log) and observable projection, kept in separate blocks
def trace_a(u):
    d = study / "units" / u; meta = json.loads((d / "unit.json").read_text()); t0 = meta["cancel_signal"]["t0"]
    gt = S.J(d / "registers/gt7_a.jsonl"); c = S.calls_of(d)[0]
    lines = [f"# {u}", "", "## Private chronology (provider worker log; not visible to any view)", ""]
    for e in gt:
        ts = datetime.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).timestamp()
        lines.append(f"- {round(ts - t0, 3)} s  {e['event']}")
    lines += ["", "## Observable projection (seconds from the first cancellation signal)", "",
              f"- {round(c['flow']['t_request'] - t0, 3)} s  tools/call sent (view B)", f"- 0.000 s  cancellation signal: {meta['cancel_signal']['source']}"]
    for q in S.J(d / "audit.jsonl"):
        if q["attempt_id"] == c["attempt_id"] and q["response"]:
            lines.append(f"- {round(q['t_received'] - t0, 3)} s  status read (A2/A3): state={q['response']['state']}, receipt={'yes' if q['response'].get('receipt') else 'no'}")
    lines += [f"- successful tool result delivered on B: {'yes' if S.success_time(c['flow']) else 'no'}", ""]
    (T / f"{u}.md").write_text("\n".join(lines))
for u in ("E9A-V06-C-b1", "E9A-V06-W-b1", "E9A-V09-C-b1", "E9A-V09-W-b1"): trace_a(u)

def trace_b(u, title):
    lines = [f"# {title}: {u}", "", "| call | method | decision | outcome |", "|---|---|---|---|"]
    res = {(o["call"], o["method"]): o["result"] for o in outcomes if o["unit"] == u}
    bid = next(b for b, x in blind.items() if x == u)
    for (b, i, m), p in sorted(sp.items()):
        if b == bid and m in ("H", "G", "T", "M", "F"): lines.append(f"| {i} | {m} | {p['decision']} | {res[str(i), m]} |")
    (T / f"{title.replace(' ', '_')}.md").write_text("\n".join(lines) + "\n")
F = C.defaultdict(list)
for o in outcomes:
    if o["method"] == "F": F[o["unit"]].append(o["result"])
trace_b(min(u for u, v in F.items() if all(x == "correct" for x in v) and "shared-n4-P1" in u), "E9B example resolved batch")
trace_b(min(u for u, v in F.items() if "ambiguous" in v and "shared-n4-P1" in u), "E9B example ambiguous batch")
