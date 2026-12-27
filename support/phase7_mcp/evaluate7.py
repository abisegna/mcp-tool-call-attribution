#!/usr/bin/env python
"""Valutatore: predizioni degli osservatori (salvate prima) poi abbinamento uno a uno con i registri privati.
   evaluate7.py MANIFEST OUT_UNITS ANALYSIS"""
import collections, csv, datetime as dt, json, pathlib, re, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; W = H / "work"
sys.path[:0] = [str(W / "extraction"), str(H.parent / "phase6_mcp/baseline_jsonrpc"), str(H)]
import common, evalrows, jsonrpc_only as J, tasks7
rules = common.load_rules(); SRV = rules["destination_servers"]
TOOLNAMES = {"lab.mcp-a": ["lookup_product", "lookup_price", "lookup_supplier", "search_products", "get_product_specs", "check_status"],
             "lab.mcp-b": ["lookup_order", "lookup_invoice", "lookup_shipment", "search_orders", "get_order_history", "check_status"]}
ALLTOOLS = [(SRV[d], t) for d, ts in TOOLNAMES.items() for t in ts]
APPNAME = {"V06": "anythingllm", "V07": "chatui", "V08": "flowise", "V09": "ragflow", "V10": "openhands", "V11": "opencode", "control": "anythingllm"}
TOKEN = re.compile(r"\b(?:EXP|ORD)-\d{3}\b")
PRI = lambda p: [json.loads(l) for l in open(p)] if p.exists() else []
def write(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r)) if rows else ["none"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, restval=""); w.writeheader(); w.writerows(rows)
def base_tool(n):                       # nome esposto dal client -> nome del server (prefissi documentati)
    return re.sub(r"^(lab[-_](catalog|orders)[-_]{1,2})", "", str(n or "")).split("-->")[-1]

# ------------------------------------------------------------ osservatori: un record per tentativo (flusso B con tools/call)
def predictions(d, app):
    flows = evalrows._jsonl(str(d / "flows_B.jsonl")); evid = {e.get("flow_id"): e for e in evalrows._jsonl(str(d / "evidence_B.jsonl"))}
    adapt = {a["flow_id"]: a for a in PRI(d / "adapter_B.jsonl")}
    calls, _ = J.analyse(flows); byflow = {f["flow_id"]: f for f in flows}
    out = []
    for c in calls:
        if not str(c["destination"]).startswith("lab.mcp"): continue
        f = byflow[c["flow_id"]]; a = adapt.get(c["flow_id"], {}); ev = evid.get(c["flow_id"])
        keys, off = evalrows.http_events([ev] if ev else [], ALLTOOLS, rules, APPNAME[app])
        states = {s for (srv, t, s), n in keys.items() if n and t == c["tool"]} | {o[3] for o in off if o[2] == c["tool"]}
        o1 = "completed" if "completed" in states else "error" if "error" in states else "undetermined"
        o2 = c["outcome"] if c["outcome"] != "unknown" else "undetermined"
        status = f.get("status_code")
        o3 = "http_error" if o2 == "undetermined" and status and status >= 400 else o2
        out.append({"flow_id": c["flow_id"], "server": c["destination"], "tool": c["tool"], "id_ref": c["id_ref"], "status": status,
                    "o1_invoked": int("invoked" in states), "o1_outcome": o1, "o2_outcome": o2, "o3_outcome": o3,
                    "processing_reason": f.get("processing_reason"), "t0": a.get("t0"), "t1": a.get("t1"), "rpc_id": a.get("rpc_id"),
                    "conn": a.get("conn"), "mcp_session": a.get("mcp_session"), "meta_session": a.get("meta_session"),
                    "args": a.get("args") or {}, "tokens": a.get("request_tokens") or [], "interrupted": int(bool(a.get("error")))})
    return sorted(out, key=lambda r: r["t0"] or 0)

# ------------------------------------------------------------ attribuzione B -> task visibile in C (solo dati osservabili)
def c_tasks(d, unit):
    """Task come li vede un osservatore in C: finestre e identificativi delle richieste dell'applicazione."""
    A = PRI(d / "adapter_C.jsonl"); app = unit["app"]
    want = {"V06": "/chat", "V07": "/conversation/", "V08": "/prediction/", "V09": "/chat/completions", "V10": "/api/conversations", "V11": "/api/"}[app]
    reqs = [r for r in A if want in r["path"] and r["method"] == "POST"]
    groups = {}
    if app in ("V10", "V11"):
        allr = [r for r in A if r["session_ids"]]
        for r in allr:
            for s in r["session_ids"]:
                if (app == "V11" and s.startswith("ses_")) or (app == "V10" and len(s) == 36):
                    g = groups.setdefault(s, {"ids": {s}, "t0": r["t0"], "t1": r["t1"], "tokens": set()})
                    g["t0"] = min(g["t0"], r["t0"]); g["t1"] = max(g["t1"], r["t1"]); g["tokens"] |= set(r["request_tokens"])
        for r in A:                     # V10: la richiesta di creazione porta il messaggio, l'id e nella risposta
            for s in r["session_ids"]:
                if s in groups: groups[s]["tokens"] |= set(r["request_tokens"]); groups[s]["t0"] = min(groups[s]["t0"], r["t0"])
        return list(groups.values())
    if app == "V07":
        reqs = [r for r in reqs if re.search(r"/conversation/[0-9a-f]{24}$", r["path"])]
    return [{"ids": set(r["session_ids"]), "t0": r["t0"], "t1": r["t1"], "tokens": set(r["request_tokens"])} for r in reqs]

def rules_attribution(att, ctasks):
    """Per ogni tentativo e regola: indice del task C assegnato oppure 'ambiguous' / 'abstain'."""
    inwin = lambda p: [i for i, t in enumerate(ctasks) if p["t0"] is not None and t["t0"] - 0.05 <= p["t0"] <= t["t1"] + 0.05]
    pick = lambda c: c[0] if len(c) == 1 else "ambiguous" if c else "abstain"
    res = []
    for p in att:
        r = {}
        r["R_time"] = pick(inwin(p))
        for name, key in (("R_session", "mcp_session"), ("R_connection", "conn")):
            if not p.get(key): r[name] = "abstain"; continue
            group = [q for q in att if q.get(key) == p[key]]
            common_ = set(range(len(ctasks)))
            for q in group: common_ &= set(inwin(q))
            r[name] = pick(sorted(common_))
        vals = set(TOKEN.findall(json.dumps(p["args"]))) | set(p["tokens"])
        r["R_args"] = pick([i for i, t in enumerate(ctasks) if vals & t["tokens"] and i in inwin(p)]) if vals else "abstain"
        r["R_appid"] = pick([i for i, t in enumerate(ctasks) if p.get("meta_session") and p["meta_session"] in t["ids"]]) if p.get("meta_session") else "abstain"
        res.append(r)
    return res

# ------------------------------------------------------------ riferimento privato
def truth_server(d):
    reg = collections.OrderedDict()
    for f in sorted((d / "registers").glob("gt7_*.jsonl")):
        for r in map(json.loads, open(f)):
            x = reg.setdefault(r["uid"], {"uid": r["uid"], "server": r["service_id"], "tool": r["tool"], "id_ref": r["id_ref"], "rpc_id": r["rpc_id"],
                                          "args": r["args"], "fault": r["fault"], "events": [], "mono": r["mono"], "ts": r["timestamp"], "enter": None, "exit": None})
            x["events"].append(r["event"])
            if r["event"] == "handler_enter": x["enter"] = r["mono"]
            if r["event"] == "handler_exit":
                x["exit"] = r["mono"]; x["exit_ts"] = dt.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00")).timestamp()
    eff = {json.loads(l)["uid"] for f in (d / "registers").glob("effects_*.jsonl") for l in open(f)}
    for x in reg.values(): x["effect"] = x["uid"] in eff
    return sorted(reg.values(), key=lambda x: x["ts"])

def truth_app(d, meta):
    """Per task vero: elenco delle chiamate secondo il registro lato applicazione (indipendente dal traffico). None se non disponibile."""
    app = meta["app"]; tasks = meta["tasks_private"]
    if app in ("V06", "V07", "V08"):
        by = {t.get("session"): [] for t in tasks}
        for r in PRI(d / "app_register.jsonl"):
            if r["event"] == "tool_send" and r.get("session") in by:
                by[r["session"]].append({"tool": r["tool"], "args": r.get("args") or {}, "rpc_id": r.get("rpc_id"), "received": None, "t": r["t"]})
            elif r["event"] == "response_decoded_by_client" and r.get("session") in by:
                for c in by[r["session"]]:
                    if c["rpc_id"] == r["rpc_id"] and c["received"] is None: c["received"] = "received"; break
        return [by.get(t.get("session"), []) for t in tasks]
    if app in ("V10", "V11"):
        def when(c):
            if c.get("completed_t"): return c["completed_t"]
            v = c.get("completed_iso")
            return dt.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp() if v else None
        return [[{"tool": base_tool(c["tool"]), "args": (c.get("args") or {}).get("data", c.get("args") or {}), "rpc_id": None, "received": c.get("client_result"), "tc": when(c)}
                 for c in t.get("app_calls", [])] for t in tasks]
    return None

def match(att, srv, apps):
    """Abbinamento uno a uno: server <-> traffico (server, rpc id, argomenti, ordine); poi task vero dal registro applicativo."""
    free = list(range(len(att))); pairs = []
    canon = lambda a: json.dumps(a or {}, sort_keys=True)
    for x in srv:
        c = [i for i in free if att[i]["server"] == x["server"] and att[i]["rpc_id"] == x["rpc_id"] and canon(att[i]["args"]) == canon(x["args"])]
        if c: free.remove(c[0])
        pairs.append((x, c[0] if c else None, len(c) > 1))
    owner = {}
    if apps is not None:
        pool = [(ti, c) for ti, calls in enumerate(apps) for c in calls]
        used = set()
        by_att = {i: x.get("exit_ts") for x, i, _ in pairs if i is not None}
        for i, p in enumerate(att):
            cand = [k for k, (ti, c) in enumerate(pool) if k not in used and c["tool"] == p["tool"] and canon(c["args"]) == canon(p["args"])
                    and (c["rpc_id"] is None or c["rpc_id"] == p["rpc_id"])]
            if cand:
                tasks = {pool[k][0] for k in cand}
                chosen, ambiguous = cand[0], len(tasks) > 1
                exit_ts = by_att.get(i)          # fine dell'handler del tentativo abbinato: canale indipendente dall'identificativo di sessione
                if ambiguous and exit_ts and all(pool[k][1].get("tc") for k in cand):
                    order = sorted(cand, key=lambda k: abs(pool[k][1]["tc"] - exit_ts))
                    chosen = order[0]
                    ambiguous = pool[order[0]][0] != pool[order[1]][0] and abs(abs(pool[order[1]][1]["tc"] - exit_ts) - abs(pool[order[0]][1]["tc"] - exit_ts)) < 0.005
                owner[i] = {"task": "collision" if ambiguous else pool[chosen][0], "received": pool[chosen][1]["received"]}
                used.add(chosen)
    return pairs, free, owner

def main(manifest, out, analysis):
    out, A = pathlib.Path(out), pathlib.Path(analysis); A.mkdir(parents=True, exist_ok=True)
    units = list(csv.DictReader(open(manifest)))
    preds, attempts, tasks_rows, attr, unit_rows, quality, sources = [], [], [], [], [], [], []
    for u in units:
        d = out / "units" / u["unit"]
        if not (d / "unit.json").exists():
            unit_rows.append({"unit": u["unit"], "status": "missing"}); continue
        meta = json.loads((d / "unit.json").read_text()); app = u["app"]
        att = predictions(d, app)
        ct = c_tasks(d, meta) if app != "control" else []
        rules_res = rules_attribution(att, ct)
        preds += [{"unit": u["unit"], "seq": i, **{k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in p.items()}, **rules_res[i]} for i, p in enumerate(att)]
        # --- da qui in poi il riferimento privato
        srv = truth_server(d); apps = truth_app(d, meta) if app != "control" else None
        pairs, unmatched_obs, owner = match(att, srv, apps)
        tasks = meta["tasks_private"]
        # corrispondenza task C osservato -> task vero (solo per il valutatore): id di sessione, altrimenti ordine temporale
        cmap = {}
        for ci, c in enumerate(ct):
            hit = [ti for ti, t in enumerate(tasks) if t.get("session") and t["session"] in c["ids"]]
            if not hit: hit = [ti for ti, t in enumerate(tasks) if t["t0"] - 0.5 <= c["t0"] <= t["t0"] + 0.5]
            if len(hit) != 1: hit = [ti for ti, t in enumerate(tasks) if t["t0"] - 0.05 <= c["t0"] and c["t1"] <= t["t1"] + 0.05]
            cmap[ci] = hit[0] if len(hit) == 1 else None
        for x, i, coll in pairs:
            p = att[i] if i is not None else None
            executed = "handler_enter" in x["events"]; done = "handler_exit" in x["events"]
            row = {"unit": u["unit"], "experiment": u["experiment"], "app": app, "model": u["model"], "condition": u["condition"], "attempt_fault": x["fault"], "cancel_requested": int("cancel_requested_by_client" in x["events"]), "policy": u["policy"],
                   "level": u["level"], "workload": u["workload"], "rep": u["rep"], "server": x["server"], "tool": x["tool"], "observed": int(p is not None),
                   "collision": int(coll), "srv_received": 1, "srv_read_complete": int("read_complete" in x["events"]), "srv_dispatch": int("dispatch" in x["events"]),
                   "handler_enter": int(executed), "handler_exit": int(done), "effect": int(x["effect"]),
                   "srv_response_handed": int("response_handed_to_transport" in x["events"]), "cut": int("cut" in x["events"]),
                   "enter_mono": x["enter"], "exit_mono": x["exit"]}
            o = owner.get(i) if i is not None else None
            row["client_receipt"] = (o or {}).get("received") or "unknown"
            row["true_task"] = o["task"] if o else ""
            if p:
                row.update({k: p[k] for k in ("status", "interrupted", "o1_invoked", "o1_outcome", "o2_outcome", "o3_outcome", "flow_id")})
            attempts.append(row)
        log = (d / "app_stdout.log").read_text(errors="replace") if (d / "app_stdout.log").exists() else None
        cev = evalrows._jsonl(str(d / "evidence_C.jsonl")) if (d / "evidence_C.jsonl").exists() else []
        cnames = {str(e.get("identity")) + " " + str(e.get("assertion")) for r_ in cev for e in (r_.get("evidence") or [])}
        for x, i, _ in pairs:
            p = att[i] if i is not None else None
            sources.append({"unit": u["unit"], "experiment": u["experiment"], "app": app, "condition": x["fault"], "tool": x["tool"],
                            "B_requested": int(p is not None), "B_outcome_determinate": int(bool(p) and p["o1_outcome"] != "undetermined"),
                            "C_names_tool": int(any(x["tool"] in n for n in cnames)), "applog_names_tool": "" if log is None else int(x["tool"] in log),
                            "executed_reference": int("handler_enter" in x["events"])})
        for i in unmatched_obs:
            attempts.append({"unit": u["unit"], "experiment": u["experiment"], "app": app, "condition": u["condition"], "server": att[i]["server"],
                             "tool": att[i]["tool"], "observed": 1, "srv_received": 0, "status": att[i]["status"], "o1_outcome": att[i]["o1_outcome"],
                             "o2_outcome": att[i]["o2_outcome"], "o3_outcome": att[i]["o3_outcome"]})
        if u["experiment"] in ("E2", "E1"):
            for i, p in enumerate(att):
                o = owner.get(i)
                for rule, val in rules_res[i].items():
                    truth = o["task"] if o else None
                    if isinstance(val, int):
                        assigned_true = cmap.get(val)
                        result = "no_reference" if truth is None or truth == "collision" or assigned_true is None else "correct" if assigned_true == truth else "wrong"
                    else:
                        result = val if truth is not None and truth != "collision" else "no_reference"
                    attr.append({"unit": u["unit"], "experiment": u["experiment"], "app": app, "workload": u["workload"], "level": u["level"], "rep": u["rep"],
                                 "attempt": i, "rule": rule, "decision": "assigned" if isinstance(val, int) else val, "result": result})
        # task: conformita e accuratezza rispetto alle chiamate effettive
        for ti, t in enumerate(tasks):
            real = apps[ti] if apps is not None else None
            exp = collections.Counter((s, tool, a) for s, tool, a in t["expected"])
            got = None
            srv_in = None
            if u["experiment"] != "E2":         # task sequenziali: chiamate effettive dal registro dei server nella finestra del task
                srv_in = collections.Counter(("lab-catalog" if x["server"] == "lab.mcp-a" else "lab-orders", x["tool"], str(next(iter(x["args"].values()), "")))
                                             for x in srv if t["t0"] - 0.05 <= dt.datetime.fromisoformat(x["ts"].replace("Z", "+00:00")).timestamp() <= t["t1"] + 0.05)
            if real is not None:
                got = collections.Counter(("lab-catalog" if c["tool"] in TOOLNAMES["lab.mcp-a"] and str(list(c["args"].values())[:1]).find("ORD") < 0 else "lab-orders",
                                           c["tool"], str(next(iter(c["args"].values()), ""))) for c in real)
            tasks_rows.append({"unit": u["unit"], "experiment": u["experiment"], "app": app, "model": u["model"], "task": t["task_id"], "rep": u["rep"],
                               "status": t["status"], "expected_calls": sum(exp.values()), "real_calls_app_register": "" if got is None else sum(got.values()),
                               "conform": "" if got is None else int(got == exp), "server_calls": "" if srv_in is None else sum(srv_in.values()), "conform_server": "" if srv_in is None else int(srv_in == exp), "duration_s": round(t["t1"] - t["t0"], 1), "t0": t["t0"], "t1": t["t1"]})
        # architettura di sessione e sovrapposizione effettiva
        sess = collections.defaultdict(set)
        for i, p in enumerate(att):
            if p["mcp_session"] and i in owner: sess[p["mcp_session"]].add(owner[i]["task"])
        def peak(iv):
            ev = sorted([(a, 1) for a, z in iv] + [(z, -1) for a, z in iv]); c = m = 0
            for _, s in ev: c += s; m = max(m, c)
            return m
        iv = [(x["enter"], x["exit"]) for x in srv if x["enter"] and x["exit"]]
        unit_rows.append({"unit": u["unit"], "experiment": u["experiment"], "app": app, "model": u["model"], "workload": u["workload"], "level": u["level"],
                          "rep": u["rep"], "condition": u["condition"], "policy": u["policy"], "status": meta["status"], "tasks": len(tasks),
                          "server_attempts": len(srv), "observed_attempts": len(att), "mcp_sessions": len({p["mcp_session"] for p in att if p["mcp_session"]}),
                          "max_tasks_per_mcp_session": max((len(v) for v in sess.values()), default=0),
                          "meta_session_ids": len({p["meta_session"] for p in att if p["meta_session"]}),
                          "rpc_id_reused": len(att) - len({(p["server"], p["rpc_id"]) for p in att}), "c_tasks": len(ct),
                          "max_tasks_in_flight": peak([(t["t0"], t["t1"]) for t in tasks]), "max_handlers_in_flight": peak(iv),
                          "duration_s": meta["duration_s"], "cpu_s": meta["cpu_s"], "mem_available_min_gib": meta["mem_available_min_gib"]})
        for view in ("C", "B"):
            fl = evalrows._jsonl(str(d / f"flows_{view}.jsonl"))
            c = collections.Counter(f.get("processing_reason") for f in fl if f.get("processing_state") == "partially_processed")
            quality.append({"unit": u["unit"], "app": app, "view": view, "flows": len(fl), **{k: c.get(k, 0) for k in
                            ("connection_closed_early", "stream_open_at_shutdown", "js_prefix_only", "sse_events_truncated", "body_truncated_at_limit")},
                            "mcp_calls_partial": sum(1 for f in fl if "lab.mcp" in str(f.get("destination_id")) and f.get("processing_state") == "partially_processed"
                                                     and (f.get("request_body_excerpt") or {}).get("method") == "tools/call")})
    write(A / "predictions.csv", preds); write(A / "attempts.csv", attempts); write(A / "tasks.csv", tasks_rows)
    write(A / "sources_e5.csv", sources); write(A / "attribution.csv", attr); write(A / "units.csv", unit_rows); write(A / "capture_quality.csv", quality)
    print("units", sum(r.get("status") != "missing" for r in unit_rows), "attempts", len(attempts), "tasks", len(tasks_rows))

if __name__ == "__main__":
    main(*sys.argv[1:4])
