#!/usr/bin/env python
"""Scoring (reads private references; run only after predictions are written). score9.py STUDY MANIFEST PRED_DIR OUT"""
import collections as C, csv, json, pathlib, random, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H / "work/provider9"), str(H / "traces9"), str(H.parent / "phase8_mcp"), str(H.parent / "phase7_mcp")]
import evaluate7 as E7, evaluate8 as E8, receipt, store, check_indistinguishability as CI
PUB = H / "work/config/receipt_pub.pem"
DEADLINES = (("immediate", 0.5), ("+1s", 1.0), ("+5s", 5.0), ("+30s", 30.0))
VIEWS = ("A0", "A1", "A2", "A3")
J = lambda p: [json.loads(l) for l in open(p)] if p.exists() else []
body = lambda r, k="request_chunks": "".join(c[1] for c in r.get(k, []))

def write(path, rows):
    if not rows: path.write_text(""); return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

def truth_db(d):
    """Independent reader of the effects table (services stopped)."""
    p = d / "registers/provider.db"
    if not p.exists(): return []
    with tempfile.TemporaryDirectory() as t:
        for f in (d / "registers").glob("provider.db*"): shutil.copy(f, t)
        c = sqlite3.connect(pathlib.Path(t) / "provider.db")
        rows = c.execute("SELECT operation_id, attempt_id FROM effects").fetchall(); c.close()
    return rows

def combine(sources):
    s = {x for x in sources if x in ("COMMITTED", "FINAL_NO_EFFECT")}
    return s.pop() if len(s) == 1 else "UNKNOWN"

def calls_of(d):
    out = []
    for r in J(d / "raw_B.jsonl"):
        if r.get("port") == 9700 and '"tools/call"' in body(r):
            h = {k.lower(): v for k, v in r["request_headers"]}; p = json.loads(body(r))["params"]
            out.append({"flow": r, "operation_id": h.get("x-lab-operation-id"), "attempt_id": h.get("x-lab-attempt-id"),
                        "digest": store.digest(p["name"], p.get("arguments")), "args": p.get("arguments")})
    return sorted(out, key=lambda c: c["flow"]["t_request"])

def success_time(flow):
    for ts, ch in flow["response_chunks"]:
        if '"result"' in ch and '"isError":true' not in ch.replace(" ", ""): return ts
    return None

def part_a(u, d, meta):
    app = u["app"]; calls = calls_of(d); effects = truth_db(d); ev = J(d / "registers/gt7_a.jsonl")
    obs = {p["flow_id"]: p for p in E7.predictions(d, app)}
    audit = J(d / "audit.jsonl"); sig = meta.get("cancel_signal")
    op_rows, long = [], []
    names = [e["event"] for e in ev]
    order = "".join({"effect_committed": "w", "cancel_applied": "c", "cancel_too_late": "c", "write_refused": "w"}.get(n, "") for n in names)
    realized = "W" if order.startswith("w") else "C" if order.startswith("c") else "none"
    base = {"unit": u["unit"], "app": app, "block": u["block"], "planned_order": u["cell_order"], "realized_order": realized,
            "signal": sig["source"] if sig else "none", "observed_calls": len(calls), "task_status": meta["tasks_private"][0]["status"]}
    if not calls:
        return [{**base, "call": "none"}], long
    target = next((c for c in calls if sig and c["attempt_id"] == sig["attempt_id"]), calls[0])
    eff = int(any(a == target["attempt_id"] for _, a in effects))
    o = obs.get(target["flow"]["flow_id"], {})
    t0 = sig["t0"] if sig else None
    ok_at = success_time(target["flow"])
    qs = [q for q in audit if q["attempt_id"] == target["attempt_id"] and q["response"]]
    first_final = next((q["t_received"] - t0 for q in qs if t0 and q["response"]["state"] in receipt.FINAL), "")
    recs = [q["response"]["receipt"] for q in qs if q["response"].get("receipt")]
    saved = receipt.decide(recs, PUB, target["operation_id"], target["attempt_id"], target["digest"])[0] if recs else "UNKNOWN"
    row = {**base, "operation_id": target["operation_id"], "attempt_id": target["attempt_id"], "effect": eff, "effects_for_operation": sum(op == target["operation_id"] for op, _ in effects),
           "o1": o.get("o1_outcome", ""), "o2": o.get("o2_outcome", ""), "o3": o.get("o3_outcome", ""), "http_status": o.get("status", ""),
           "s_to_first_final_state": round(first_final, 3) if first_final != "" else "", "audit_requests": len([q for q in audit if q["attempt_id"] == target["attempt_id"]]),
           "bytes_status_responses": sum(q["bytes"] for q in qs), "bytes_one_receipt": len(json.dumps(recs[-1])) if recs else "", "saved_receipt_verified_offline": saved}
    op_rows.append(row)
    for dname, D in DEADLINES:
        limit = (t0 + D) if t0 else float("inf")
        traffic = "COMMITTED" if ok_at and ok_at <= limit else None
        have = [q for q in qs if q["t_received"] <= limit]
        a2 = next((q["response"]["state"] for q in reversed(have) if q["response"]["state"] in receipt.FINAL), None)
        rs = [q["response"]["receipt"] for q in have if q["response"].get("receipt")]
        a3 = receipt.decide(rs, PUB, target["operation_id"], target["attempt_id"], target["digest"])[0] if rs else None
        naive = "COMMITTED" if traffic else "FINAL_NO_EFFECT"
        for view, v in (("A0", combine([traffic])), ("A1", combine([traffic])), ("A2", combine([traffic, a2])), ("A3", combine([traffic, a3])), ("A0_naive", naive)):
            long.append({"unit": u["unit"], "app": app, "signal": base["signal"], "order": realized, "deadline": dname, "view": view, "effect": eff, "verdict": v,
                         "correct": int((v == "COMMITTED" and eff) or (v == "FINAL_NO_EFFECT" and not eff))})
    return op_rows, long

def sanitized(d, t):
    """A0 traffic: adapter headers and audit channel removed."""
    t = pathlib.Path(t); t.mkdir(parents=True, exist_ok=True)
    for name in ("raw_B.jsonl", "raw_C.jsonl"):
        with open(t / name, "w") as f:
            for r in J(d / name):
                if "flow_id" in r:
                    r["request_headers"] = [h for h in r["request_headers"] if not h[0].lower().startswith("x-lab-")]
                f.write(json.dumps(r) + "\n")
    return t

def pairs(study, ops):
    by = {(r["app"], r["block"], r["planned_order"]): r for r in ops if "effect" in r}
    out = []
    for app, block in sorted({k[:2] for k in by}):
        a, b = by.get((app, block, "C")), by.get((app, block, "W"))
        if not (a and b): continue
        row = {"app": app, "block": block, "signal": a["signal"] if a["signal"] == b["signal"] else f"{a['signal']}/{b['signal']}", "effect_C": a["effect"], "effect_W": b["effect"],
               "same_observer_labels": int([a[k] for k in ("o1", "o2", "o3", "http_status")] == [b[k] for k in ("o1", "o2", "o3", "http_status")])}
        with tempfile.TemporaryDirectory() as t:
            da, db = sanitized(study / "units" / a["unit"], f"{t}/a"), sanitized(study / "units" / b["unit"], f"{t}/b")
            for level, name, per in (("O3", "content_call_perimeter", "call"), ("O4", "timed_trace", "call")):
                diff = CI.differences(CI.history(da, level, "BC", perimeter=per), CI.history(db, level, "BC", perimeter=per))
                row[f"{name}_equal"] = int(not diff); row[f"{name}_first_differences"] = ";".join(diff)
        out.append(row)
    return out

def control(u, d, meta):
    t = meta["tasks_private"][0]; effects = truth_db(d)
    op = t.get("operation_id"); n = sum(o == op for o, _ in effects)
    first = t["attempts"][0]["attempt_id"] if t.get("attempts") else None
    return {"unit": u["unit"], "block": u["block"], "order": u["cell_order"], "strategy": u["strategy"], "status": t["status"], "interrupted": int(bool(t.get("attempts") and t["attempts"][0].get("interrupted"))),
            "attempts_sent": len(t.get("attempts", [])), "first_attempt_effect": int(any(a == first for _, a in effects)), "effects_for_operation": n, "verdict_read": t.get("verdict", ""), "decision": t.get("decision", "")}

# ------------------------------------------------------------ E9-B
def second_signal(d, flows, ctasks):
    """(session sent by the context, rpc id serialised in it) -> inbound -> client task, without socket order."""
    reg = J(d / "app_register.jsonl"); up = {r["flow_id"]: r["upstream_port"] for r in J(d / "private_C.jsonl")}
    peer = {r["peer_port"]: r["inbound"] for r in reg if r["event"] == "task_received"}
    task_of = {peer[up[t["flow_id"]]]: i for i, t in enumerate(ctasks) if up.get(t["flow_id"]) in peer}
    sess = C.defaultdict(set); rpc = C.defaultdict(set)
    for r in reg:
        if r["event"] == "http_send" and r.get("mcp_session"): sess[r["inbound"]].add(r["mcp_session"])
        if r["event"] == "tool_send": rpc[r["inbound"]].add(str(r["rpc_id"]))
    out = []
    for f in flows:
        h = {k.lower(): v for k, v in f["request_headers"]}; rid = str(json.loads(body(f))["id"])
        cand = {n for n in sess if h.get("mcp-session-id") in sess[n] and rid in rpc[n]}
        out.append(task_of.get(cand.pop()) if len(cand) == 1 else None)
    return out

def part_b(u, d, meta, preds):
    app = u["app"]; att = E7.predictions(d, app); ct = E8.c_requests(d, app)
    truth, check = E8.truth_node(d, att, ct)
    raw = {r["flow_id"]: r for r in J(d / "raw_B.jsonl") if "flow_id" in r}
    flows = [raw[p["flow_id"]] for p in att]
    s2 = second_signal(d, flows, ct)
    ref = []
    for a, b in zip(truth, s2):
        if a is not None and b is not None: ref.append((a, "strong") if a == b else (None, "conflict"))
        elif a is not None: ref.append((a, "weak"))
        else: ref.append((None, "none"))
    srv, _ = E8.server_attempts(d)
    iv = [(x["mono"]["handler_enter"], x["mono"]["handler_exit"]) for x in srv if "handler_exit" in x["mono"]]
    inversions = sum((a[0] - b[0]) * (a[1] - b[1]) < 0 for i, a in enumerate(iv) for b in iv[i + 1:])
    per_task = C.Counter(t for t, _ in ref if t is not None)
    base = {k: u[k] for k in ("unit", "app", "conversation", "profile", "block")}; base["n"] = u["tasks"]
    batch = {**base, "planned_tasks": u["tasks"], "client_task_requests": len(ct), "observed_calls": len(att), "task_errors": sum(t["status"] != "ok" for t in meta["tasks_private"]),
             "calls_with_reference": sum(t is not None for t, _ in ref), "strong_reference": sum(s == "strong" for _, s in ref), "weak_reference": sum(s == "weak" for _, s in ref),
             "conflicting_reference": sum(s == "conflict" for _, s in ref), "tasks_with_no_call": u["tasks"] - len(per_task) if all(t is not None for t, _ in ref) else "unknown",
             "tasks_with_several_calls": sum(v > 1 for v in per_task.values()), "peak_handlers": E8.peak(iv), "response_order_inversions": inversions}
    conform = int(len(att) == u["tasks"] and len(ct) == u["tasks"] and len(per_task) == u["tasks"] and not batch["task_errors"])
    batch["one_call_per_task"] = conform
    flow_task = {t["flow_id"]: i for i, t in enumerate(ct)}
    calls = []
    for p in preds:
        i = int(p["call"]); t, strength = ref[i]
        if att[i]["flow_id"] != p["flow_id"]: raise RuntimeError("prediction/call mismatch " + u["unit"])
        if t is None: result = "no_reference"
        elif p["decision"] == "assigned": result = "correct" if flow_task[p["task_flow_id"]] == t else "wrong"
        else: result = p["decision"]
        calls.append({**base, "one_call_per_task": conform, "call": i, "flow_id": p["flow_id"], "method": p["method"], "decision": p["decision"], "result": result, "reference": strength})
    return batch, calls

KINDS = ("correct", "wrong", "ambiguous", "abstain", "incoherent", "no_reference")
def tally(rows):
    n = C.Counter(r["result"] for r in rows); ref = len(rows) - n["no_reference"]; asg = n["correct"] + n["wrong"]
    by = C.defaultdict(list)
    for r in rows: by[r["unit"]].append(r["result"])
    return {"observed_calls": len(rows), **{k: n[k] for k in KINDS}, "with_reference": ref, "coverage": f"{asg}/{ref}" if ref else "NA",
            "correct_over_reference": f"{n['correct']}/{ref}" if ref else "NA", "precision_assigned": f"{n['correct']}/{asg}" if asg else "NA",
            "batches_all_correct": sum(all(x == "correct" for x in v) for v in by.values()), "batches_with_wrong": sum("wrong" in v for v in by.values()), "batches_with_calls": len(by)}

def difference(calls):
    """Paired difference full - window_args in correct / calls with reference, with a batch bootstrap within cell."""
    u = C.defaultdict(lambda: [0, 0, 0]); cell = {}
    for r in calls:
        if r["method"] not in ("full", "window_args") or r["result"] == "no_reference": continue
        x = u[r["unit"]]; cell[r["unit"]] = (r["app"], r["conversation"], r["n"], r["profile"])
        if r["method"] == "full": x[0] += r["result"] == "correct"; x[2] += 1
        else: x[1] += r["result"] == "correct"
    if not u: return {"difference": "NA"}
    est = lambda keys: (sum(u[k][0] - u[k][1] for k in keys) / sum(u[k][2] for k in keys))
    groups = C.defaultdict(list)
    for k in sorted(u): groups[cell[k]].append(k)
    R = random.Random(9); boot = sorted(est([R.choice(g) for g in groups.values() for _ in g]) for _ in range(10000))
    f, w, n = (sum(u[k][i] for k in u) for i in (0, 1, 2))
    return {"full_correct": f, "window_args_correct": w, "calls_with_reference": n, "batches": len(u), "difference": round(est(list(u)), 4), "boot_2.5": round(boot[249], 4), "boot_97.5": round(boot[9749], 4)}

def main(study, manifest, pred, out):
    study, pred, out = map(pathlib.Path, (study, pred, out)); out.mkdir(parents=True, exist_ok=True)
    ops, long, ctl, batches, calls, excluded = [], [], [], [], [], []
    blind = {}
    preds = C.defaultdict(list)
    if (pred / "private_blind_map.csv").exists():
        blind = {r["blind_id"]: r["unit"] for r in csv.DictReader(open(pred / "private_blind_map.csv"))}
        for p in csv.DictReader(open(pred / "predictions.csv")): preds[blind[p["blind_id"]]].append(p)
    for u in csv.DictReader(open(manifest)):
        u["tasks"] = int(u["tasks"]); d = study / "units" / u["unit"]
        if not (d / "unit.json").exists(): excluded.append({"unit": u["unit"], "reason": "not_run"}); continue
        meta = json.loads((d / "unit.json").read_text())
        if meta["status"] != "completed": excluded.append({"unit": u["unit"], "reason": meta["status"]}); continue
        if u["part"] == "A":
            o, l = part_a(u, d, meta); ops += o; long += l
            if not o or "effect" not in o[0]: excluded.append({"unit": u["unit"], "reason": "no_tool_call"})
            elif o[0]["signal"] != "notification": excluded.append({"unit": u["unit"], "reason": f"primary_pair_comparison: signal={o[0]['signal']}"})
        elif u["part"] == "Actl": ctl.append(control(u, d, meta))
        else:
            b, c = part_b(u, d, meta, preds[u["unit"]]); batches.append(b); calls += c
    matrix = []
    for k, g in sorted(C.defaultdict(list, {key: [r for r in long if (r["app"], r["signal"], r["deadline"], r["view"]) == key] for key in {(r["app"], r["signal"], r["deadline"], r["view"]) for r in long}}).items()):
        n = C.Counter((r["effect"], r["verdict"]) for r in g); defined = sum(r["verdict"] != "UNKNOWN" for r in g); right = sum(r["correct"] for r in g)
        matrix.append({"app": k[0], "signal": k[1], "deadline": k[2], "view": k[3], "operations": len(g),
                       **{f"effect{e}_{v}": n[(e, v)] for e in (1, 0) for v in ("COMMITTED", "FINAL_NO_EFFECT", "UNKNOWN")},
                       "correct_over_total": f"{right}/{len(g)}", "defined_over_total": f"{defined}/{len(g)}", "correct_over_defined": f"{right}/{defined}" if defined else "NA",
                       "false_positive": n[(0, "COMMITTED")], "dangerous_false_negative": n[(1, "FINAL_NO_EFFECT")]})
    pr = pairs(study, ops)
    for r in pr:
        for view in ("A0", "A1", "A2", "A3"):
            g = [x for x in long if x["view"] == view and x["deadline"] == "+30s" and x["app"] == r["app"] and x["unit"].endswith(f"-b{r['block']}")]
            r[f"both_members_correct_{view}"] = int(len(g) == 2 and all(x["correct"] for x in g))
    summary = []
    for profile, conv in (("P1", "shared"), ("P1", "separate"), ("P2", "shared"), ("P2", "separate")):
        for app in ("pooled", "V06", "V07", "V08"):
            for subset in ("all", "one_call_per_task", "strong_reference_only"):
                g = [r for r in calls if r["profile"] == profile and r["conversation"] == conv and (app == "pooled" or r["app"] == app)
                     and (subset == "all" or (subset == "one_call_per_task" and r["one_call_per_task"]) or (subset == "strong_reference_only" and r["reference"] == "strong"))]
                if not g: continue
                for m in ("window_args", "content_only", "full", "no_app_rules"):
                    summary.append({"profile": profile, "conversation": conv, "app": app, "subset": subset, "method": m, **tally([r for r in g if r["method"] == m])})
    primary = []
    for profile, conv in (("P1", "shared"), ("P1", "separate"), ("P2", "shared"), ("P2", "separate")):
        for app in ("pooled", "V06", "V07", "V08"):
            g = [r for r in calls if r["profile"] == profile and r["conversation"] == conv and (app == "pooled" or r["app"] == app)]
            if g: primary.append({"analysis": "PRIMARY" if (profile, conv) == ("P1", "shared") else "secondary", "profile": profile, "conversation": conv, "app": app, **difference(g)})
    wrong = [r for r in calls if r["result"] == "wrong"]
    for name, rows in (("e9a_operations.csv", ops), ("e9a_evidence_by_deadline.csv", long), ("e9a_matrix.csv", matrix), ("e9a_pairs.csv", pr), ("e9a_control.csv", ctl),
                       ("e9b_batches.csv", batches), ("e9b_calls.csv", calls), ("e9b_summary.csv", summary), ("e9b_primary.csv", primary), ("e9b_wrong.csv", wrong), ("exclusions.csv", excluded)):
        write(out / name, rows)
    print("A ops", len(ops), "control", len(ctl), "B batches", len(batches), "call rows", len(calls), "excluded", len(excluded))

if __name__ == "__main__":
    main(*sys.argv[1:5])
