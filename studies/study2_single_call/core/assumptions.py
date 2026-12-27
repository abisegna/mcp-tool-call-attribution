"""Post-prediction audit of the manuscript's assumptions A1-A6 per batch (uses the private reference).
assumptions.py PRED_DIR REFERENCE_CSV UNITS_DIR OUT_DIR"""
import collections as C, csv, json, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ours as O

def model_owners(d, tasks):
    """model flow -> task index, from the app-context hook and the local socket port (k-th send on a port = k-th flow from that port)."""
    reg = O.M.J(d / "app_register.jsonl"); priv = O.M.J(d / "private_B.jsonl")
    peer = {r["peer_port"]: r["inbound"] for r in reg if r.get("event") == "task_received"}
    up = {r["flow_id"]: r["upstream_port"] for r in O.M.J(d / "private_C.jsonl")}
    task_of = {peer[up[x["flow"]]]: i for i, x in enumerate(tasks) if up.get(x["flow"]) in peer}
    flows, sends = C.defaultdict(list), C.defaultdict(list)
    for r in sorted(priv, key=lambda r: r["t0"]):
        if r["listen_port"] == 9081 and r["method"] == "POST": flows[r["client_port"]].append(r["flow_id"])
    fwd = {r["out_port"]: r["in_port"] for r in reg if r.get("event") == "forward"}
    for r in reg:
        if r.get("event") == "model_send" and r.get("method") == "POST": sends[r["local_port"]].append(r.get("inbound"))
    out = {}
    for port, fl in flows.items():
        s = sends.get(fwd.get(port, port), [])
        if len(s) == len(fl): out.update({f: task_of.get(i) for f, i in zip(fl, s)})
    return out

def main(pred, reference, units, out):
    pred, units, out = map(pathlib.Path, (pred, units, out)); out.mkdir(parents=True, exist_ok=True)
    pmap = json.loads((pred / "private_map.json").read_text())
    ref = {(r["unit"], r["flow_id"]): r for r in csv.DictReader(open(reference))}
    batches, calls_out = [], []
    for blind, unit in sorted(pmap.items(), key=lambda x: x[1]):
        d = units / unit; app = unit.split("-")[1]; meta = json.loads((d / "unit.json").read_text())
        calls, tasks, models = O.load(d, app); n_tasks = int(meta["tasks"])
        fin = []
        B = [r for r in O.M.J(d / "raw_B.jsonl") if "flow_id" in r]
        for r in sorted(B, key=lambda r: (r["t_request"], r["flow_id"])):
            if r["method"] != "POST" or not r["path"].endswith("/chat/completions"): continue
            done = None
            for ts, ch in r["response_chunks"]:
                if '"finish_reason":"tool_calls"' in ch or '"finish_reason":"stop"' in ch: done = ts
            fin.append(done)
        truth = []
        for c in calls:
            r = ref.get((unit, c["flow"])); truth.append([t["flow"] for t in tasks].index(r["true_task_flow_id"]) if r and r["true_task_flow_id"] else None)
        model_flows = [r["flow_id"] for r in sorted(B, key=lambda r: (r["t_request"], r["flow_id"])) if r["method"] == "POST" and r["path"].endswith("/chat/completions")]
        owner = model_owners(d, tasks)
        mine = {k: owner.get(f) for k, f in enumerate(model_flows)}                       # model exchange -> task, private hook (10B only)
        ids = C.Counter(m["tool_id"] for m in models if m["tool_id"]); issued = C.Counter(x for m in models for x in m["emitted"])
        one = len(calls) == n_tasks == len(tasks) and None not in truth and len(set(truth)) == len(truth)
        worst = C.defaultdict(lambda: "verified")
        ok = O.content_filter(calls, tasks, models)
        for i, c in enumerate(calls):
            t = truth[i]; row = {"unit": unit, "call": i, "call_flow": c["flow"], "name": c["name"], "reference": "strong" if t is not None else "none"}
            # the model chain carrying this call, identified by content in the true task's history (evaluator side)
            chain = []
            if t is not None:
                for k2, m2 in enumerate(models):
                    x = m2["tool_id"]
                    for k1, m1 in enumerate(models):
                        e = m1["emitted"].get(x) if x else None
                        if e and e[0].endswith(c["name"]) and e[1] == c["args"] and m1["out"] <= (c["result"] or c["out"]) <= m2["out"]:
                            text = m2["text"]; raw = tasks[t]["raw"]
                            if x in raw or (text and text in O.M.strings(raw)): chain.append((k1, k2))
                own = [(k1, k2) for k1, k2 in chain if mine.get(k1) == t and mine.get(k2) == t]
                if own: chain = own
            row["chain"] = "identified" if len(chain) == 1 else "several_candidates" if chain else "not_verifiable"
            row["first_violated_constraint"] = "not_verifiable"
            if chain:                                    # with several content-identical chains a margin is reported only if all agree in sign
                task = tasks[t]; per = []
                for k1, k2 in chain:
                    m1, m2 = models[k1], models[k2]
                    per.append({"dispatch_minus_finish_reason_ms": None if fin[k1] is None else 1000 * (c["start"] - fin[k1]),
                                "dispatch_minus_model_stream_end_ms": 1000 * (c["start"] - m1["out"]),
                                "next_model_request_minus_result_ms": None if c["result"] is None else 1000 * (m2["start"] - c["result"]),
                                "next_model_request_minus_call_stream_end_ms": 1000 * (m2["start"] - c["out"]),
                                "client_end_minus_final_model_end_ms": 1000 * (task["t1"] - m2["out"]),
                                "dispatch_minus_client_start_ms": 1000 * (c["start"] - task["t0"])})
                for k in per[0]:
                    v = [x[k] for x in per]; lim = -1000 * O.M.TOL if k.startswith("client_end") else 0
                    if None in v or len({y < lim for y in v}) > 1: row[k] = ""
                    else: row[k] = round(min(v), 3)
                firsts = set()
                for k1, k2 in chain:
                    m1, m2 = models[k1], models[k2]; first = "none"
                    for name, bad in (("window", not O.M.in_window(c, task)), ("A3_dispatch_after_model_output", m1["out"] > c["start"]),
                                      ("A3_A4_result_before_next_request(stream_end)", c["out"] > m2["start"]), ("A3_A4_result_before_next_request(result)", c["result"] is None or c["result"] > m2["start"]),
                                      ("A3_client_closes_after_answer", m2["out"] > task["t1"] + O.M.TOL), ("A5_arguments_name", not ok(i, (k1, k2), t))):
                        if bad: first = name; break
                    firsts.add(first)
                row["first_violated_constraint"] = firsts.pop() if len(firsts) == 1 else "depends_on_chain"
            calls_out.append(row)
        rows = [r for r in calls_out if r["unit"] == unit]
        col = lambda f: "not_verifiable" if not rows or any(f(r) is None for r in rows) else ("violated" if any(f(r) for r in rows) else "verified")
        num = lambda r, k: None if r.get(k, "") == "" else float(r[k])
        sols = {v: O.M.solutions("M", [dict(c, out=c[clock]) for c in calls], tasks, models, O.content_filter(calls, tasks, models))
                for v, clock in (("M", "out"), ("R", "result"))} if one and all(c["result"] for c in calls) else {}
        batches.append({"unit": unit, "app": app, "planned_tasks": n_tasks, "client_requests": len(tasks), "observed_calls": len(calls), "task_errors": sum(t["status"] != "ok" for t in meta["tasks_private"]),
                        "A1_one_call_per_task": "verified" if one else ("not_verifiable" if None in truth else "violated"),
                        "A2_distinct_chain_ids": "verified" if issued and max(issued.values()) == 1 else "violated" if issued else "not_verifiable",
                        "A3_dispatch_after_finish_reason": col(lambda r: None if num(r, "dispatch_minus_finish_reason_ms") is None else num(r, "dispatch_minus_finish_reason_ms") < 0),
                        "A3A4_result_before_next_model_request": col(lambda r: None if num(r, "next_model_request_minus_result_ms") is None else num(r, "next_model_request_minus_result_ms") < 0),
                        "A4_stream_closed_before_next_model_request": col(lambda r: None if num(r, "next_model_request_minus_call_stream_end_ms") is None else num(r, "next_model_request_minus_call_stream_end_ms") < 0),
                        "A3_client_closes_after_answer": col(lambda r: None if num(r, "client_end_minus_final_model_end_ms") is None else num(r, "client_end_minus_final_model_end_ms") < -1000 * O.M.TOL),
                        "A5_complete_readable": "verified" if calls and all(c["result"] for c in calls) and all(m["out"] for m in models) else "violated" if calls else "not_verifiable",
                        "A6_true_mapping_survives_R": "not_verifiable" if not sols else "verified" if tuple(truth) in sols["R"] else "violated",
                        "A6_true_mapping_survives_M": "not_verifiable" if not sols else "verified" if tuple(truth) in sols["M"] else "violated",
                        "call_start_overlap_pairs": sum(a["start"] < b["start"] < a["out"] for a in calls for b in calls if a is not b),
                        "task_window_peak": max((sum(x["t0"] <= y["t0"] <= x["t1"] for x in tasks) for y in tasks), default=0)})
    for name, rows in (("assumptions_by_batch.csv", batches), ("assumptions_by_call.csv", calls_out)):
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with open(out / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print("batches", len(batches), "calls", len(calls_out))

if __name__ == "__main__":
    main(*sys.argv[1:5])
