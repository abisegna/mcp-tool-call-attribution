#!/usr/bin/env python
"""Fase 8, valutatore. evaluate8.py MANIFEST OUT_UNITS ANALYSIS
Prima le decisioni degli osservatori (dai soli record di traffico), poi l'abbinamento con i riferimenti privati.
Osservatori O1/O2/O3 e regole R_* sono quelli della Fase 7, importati senza modifiche."""
import collections as C, csv, json, pathlib, re, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P7 = H.parent / "phase7_mcp"
sys.path.insert(0, str(P7)); import evaluate7 as E7

J = lambda p: [json.loads(l) for l in open(p)] if p.exists() else []
RULES = ("R_time", "R_session", "R_connection", "R_args", "R_appid")
RCPT = re.compile(r"\[rcpt:([0-9a-f]{10})\]")
TOKEN = E7.TOKEN

def write(path, rows):
    E7.write(path, rows)

def server_attempts(d):
    """Eventi del servizio per tentativo (uid)."""
    reg = C.OrderedDict(); extra = []
    for r in J(d / "registers/gt7_a.jsonl"):
        if "uid" not in r:
            extra.append(r); continue
        x = reg.setdefault(r["uid"], {"uid": r["uid"], "args": r["args"], "rpc_id": r["rpc_id"], "fault": r["fault"], "events": [], "mono": {}})
        x["events"].append(r["event"]); x["mono"].setdefault(r["event"], r["mono"])
    effects = {r["uid"] for r in J(d / "registers/effects_a.jsonl")}
    for x in reg.values():
        x["effect"] = x["uid"] in effects
    return list(reg.values()), extra

def peak(iv):
    ev = sorted([(a, 1) for a, z in iv] + [(z, -1) for a, z in iv]); c = m = 0
    for _, s in ev:
        c += s; m = max(m, c)
    return m

# ---------------------------------------------------------------- E5
def c_requests(d, app):
    """Una voce per ogni richiesta di task visibile in C (candidati delle regole)."""
    A = J(d / "adapter_C.jsonl")
    want = {"V06": r"/chat$", "V07": r"/conversation/[0-9a-f]{24}$", "V08": r"/prediction/", "V11": r"/prompt$"}[app]
    out = []
    for r in A:
        if r["method"] == "POST" and re.search(want, r["path"]):
            ids, t1 = set(r["session_ids"]), r["t1"]
            if app == "V11":            # come in Fase 7: fine = ultima richiesta con lo stesso identificativo di sessione
                sess = {s for s in ids if s.startswith("ses_")}
                t1 = max([t1] + [q["t1"] for q in A if sess & set(q["session_ids"])])
            out.append({"ids": ids, "t0": r["t0"], "t1": t1, "tokens": set(r["request_tokens"]), "flow_id": r["flow_id"]})
    return out

def truth_node(d, att, ctasks):
    """Chiamata B -> richiesta C, tramite le porte dei socket (registro privato nel processo dell'applicazione)."""
    reg = J(d / "app_register.jsonl")
    peer = {r["peer_port"]: r["inbound"] for r in reg if r["event"] == "task_received"}
    up = {r["flow_id"]: r["upstream_port"] for r in J(d / "private_C.jsonl")}
    inbound_to_c = {}
    for i, t in enumerate(ctasks):
        n = peer.get(up.get(t["flow_id"]))
        if n is not None: inbound_to_c[n] = i
    flows = C.defaultdict(list); sends = C.defaultdict(list)
    for r in sorted(J(d / "private_B.jsonl"), key=lambda r: r["t0"]):
        if r["listen_port"] in (9700, 9710) and r["method"] == "POST": flows[r["client_port"]].append(r["flow_id"])
    for r in reg:
        if r["event"] == "http_send" and r["method"] == "POST": sends[r["local_port"]].append(r)
    fwd = {r["out_port"]: r["in_port"] for r in reg if r["event"] == "forward"}      # Chat UI: inoltro TCP davanti al proxy
    by_flow = {}
    for port, fl in flows.items():
        port = fwd.get(port, port)
        if len(sends[port]) == len(fl):                 # k-esima POST sul socket = k-esimo invio: se i conteggi non tornano, nessun riferimento
            by_flow.update({f: s["inbound"] for f, s in zip(fl, sends[port])})
    rpc = C.defaultdict(set)                             # seconda via, indipendente: contesto al momento della serializzazione
    for r in reg:
        if r["event"] == "tool_send": rpc[(str(r["rpc_id"]), json.dumps(r.get("args"), sort_keys=True))].add(r["inbound"])
    truth, check = [], C.Counter()
    for p in att:
        n = by_flow.get(p["flow_id"])
        cand = rpc.get((str(p["rpc_id"]), json.dumps(p["args"], sort_keys=True)), set())
        if n is None:
            truth.append(None); check["no_socket_match"] += 1; continue
        if cand and n not in cand:
            truth.append(None); check["methods_disagree"] += 1; continue
        check["methods_agree_unique" if cand == {n} else "socket_only_serialisation_ambiguous" if cand else "socket_only"] += 1
        truth.append(inbound_to_c.get(n))
    return truth, check

def truth_v11(d, att, ctasks, meta):
    """Ricevuta unica del risultato -> messaggio dell'assistente nella sessione; proprietario = l'unico prompt del suo turno."""
    owner = {}
    for sid, msgs in meta.get("v11_messages", {}).items():
        users = [m for m in msgs if m.get("type") == "user"]
        for m in msgs:
            for part in m.get("content") or []:
                if m.get("type") == "assistant" and part.get("type") == "tool":
                    for u in RCPT.findall(json.dumps(part.get("state"))):
                        owner[u] = (sid, len(users), [x.get("id") for x in users])
    raw = {r["flow_id"]: "".join(c[1] for c in r["response_chunks"]) for r in J(d / "raw_B.jsonl") if "flow_id" in r}
    truth, check = [], C.Counter()
    for p in att:
        m = RCPT.search(raw.get(p["flow_id"], ""))
        o = owner.get(m.group(1)) if m else None
        if o is None:
            truth.append(None); check["no_receipt"] += 1; continue
        sid, n, ids = o
        if n != 1:
            truth.append(None); check["merged_turn_several_prompts"] += 1; continue
        hit = [i for i, t in enumerate(ctasks) if ids[0] in t["ids"]] or [i for i, t in enumerate(ctasks) if sid in t["ids"]]
        truth.append(hit[0] if len(hit) == 1 else None); check["receipt_unique_prompt" if len(hit) == 1 else "no_c_match"] += 1
    return truth, check

def e5_unit(u, d, meta):
    app = u["app"]
    att = E7.predictions(d, app); ct = c_requests(d, app)
    res = E7.rules_attribution(att, ct)                  # decisioni fissate prima di leggere i riferimenti
    truth, check = (truth_v11(d, att, ct, meta) if app == "V11" else truth_node(d, att, ct))
    base = {k: u[k] for k in ("unit", "app", "cond", "workload", "rep")}
    attr, calls = [], []
    for i, p in enumerate(att):
        for rule in RULES:
            v = res[i][rule]; t = truth[i]
            result = "no_reference" if t is None else v if not isinstance(v, int) else "correct" if v == t else "wrong"
            attr.append({**base, "attempt": i, "rule": rule, "decision": "assigned" if isinstance(v, int) else v, "result": result})
        arg = next(iter(p["args"].values()), "") if p["args"] else ""
        calls.append({**base, "attempt": i, "flow_id": p["flow_id"], "tool": p["tool"], "argument": arg, "true_task": "" if truth[i] is None else truth[i],
                      "argument_in_own_prompt": "" if truth[i] is None else int(str(arg) in ct[truth[i]]["tokens"]), "observer_outcome": p["o2_outcome"]})
    srv, _ = server_attempts(d)
    tasks = meta["tasks_private"]
    ids_c = {i for t in ct for i in t["ids"] if len(i) > 8}
    ids_b = " ".join(json.dumps({k: r[k] for k in ("path", "request_headers", "request_chunks")}) for r in J(d / "raw_B.jsonl") if r.get("port") in (9700, 9710))
    shared = sorted(i for i in ids_c if i in ids_b)
    unit = {**base, "status": meta["status"], "tasks": len(tasks), "conversations": len({t["session"] for t in tasks}), "c_task_requests": len(ct),
            "task_errors": sum(t["status"] != "ok" for t in tasks), "max_tasks_in_flight": peak([(t["t0"], t["t1"]) for t in tasks]),
            "handler_entries": len([x for x in srv if "handler_enter" in x["events"]]),
            "max_handlers_in_flight": peak([(x["mono"]["handler_enter"], x["mono"]["handler_exit"]) for x in srv if "handler_exit" in x["mono"]]),
            "observed_attempts": len(att), "with_reference": sum(t is not None for t in truth), "tasks_with_a_call": len({t for t in truth if t is not None}),
            "c_ids_also_seen_at_b": ";".join("ses" if s.startswith("ses_") else "msg" if s.startswith("msg_") else "other" for s in shared),
            "reference_checks": ";".join(f"{k}={v}" for k, v in sorted(check.items())), "duration_s": meta["duration_s"], "cpu_s": meta["cpu_s"]}
    return attr, calls, unit

# ---------------------------------------------------------------- E4
MASK = [(re.compile(p), s) for p, s in (
    (r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(\.\d+)?([+-]\d\d:\d\d|Z)?", "DATETIME"), (r"\[rcpt:[0-9a-f]+\]", "[rcpt]"), (r'"timings":\{[^{}]*\}', '"timings":X'), (r'"(duration|outputTps|predicted_ms|prompt_ms)":[0-9.]+', r'"\1":X'), (r"\b[A-Za-z0-9]{32}\b", "ID32"), (r"(msg|ses|prt|cal|toolu|chatcmpl|call)[_-][A-Za-z0-9]+", r"\1_X"),
    (r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "UUID"), (r"\b[0-9a-f]{16,}\b", "HEX"), (r"\b1[6-9]\d{8}(\.\d+)?\b", "TS"))]
def mask(s):
    for p, r in MASK: s = p.sub(r, s)
    return s
VOLATILE = {"date", "content-length", "etag", "mcp-session-id", "x-request-id", "host", "traceparent"}

def exchange(r):
    """Un flusso MCP senza i soli valori volatili: tutto il resto di ciò che passa sul filo."""
    head = lambda h: sorted((k.lower(), "X" if k.lower() in VOLATILE else mask(v)) for k, v in (h or []))
    body = lambda ch: mask("".join(c[1] for c in ch))
    return {"method": r["method"], "path": r["path"], "port": r["port"], "status": r["status"], "request_headers": head(r["request_headers"]),
            "request_body": body(r["request_chunks"]), "response_headers": head(r["response_headers"]), "response_body": body(r["response_chunks"]), "error": r["error"] or ""}

def e4_unit(u, d, meta):
    app = u["app"]
    att = E7.predictions(d, app)
    srv, extra = server_attempts(d)
    raw = [r for r in J(d / "raw_B.jsonl") if r.get("port") in (9700, 9710)]
    call_flows = [r for r in raw if '"tools/call"' in "".join(c[1] for c in r["request_chunks"])]
    cancels = [r for r in raw if '"notifications/cancelled"' in "".join(c[1] for c in r["request_chunks"])]
    p = att[0] if att else None
    r = next((x for x in call_flows if p and x["flow_id"] == p["flow_id"]), None)
    x = srv[0] if srv else None
    m = x["mono"] if x else {}
    has = lambda e: int(bool(x) and e in x["events"])
    since = lambda e: round(m[e] - m["handler_enter"], 2) if e in m and "handler_enter" in m else ""
    task = meta["tasks_private"][0]
    row = {**{k: u[k] for k in ("unit", "app", "condition", "policy", "rep")}, "status": meta["status"], "task_status": task["status"], "tool_attempts": len(srv),
           "observed_attempts": len(att), "http_status": p["status"] if p else "", "o1": p["o1_outcome"] if p else "", "o2": p["o2_outcome"] if p else "", "o3": p["o3_outcome"] if p else "",
           "received": has("received"), "handler_enter": has("handler_enter"), "cancel_received": has("cancel_requested_by_client"),
           "cancel_notification_on_wire": int(bool(cancels)), "http_disconnect_seen_by_service": has("http_disconnect_seen"), "handler_aborted": has("handler_aborted"),
           "effect": int(bool(x and x["effect"])), "response_produced": has("response_produced"), "handler_exit": has("handler_exit"),
           "cancel_before_effect": "" if not has("cancel_requested_by_client") else int("effect_recorded" not in m or m["cancel_requested_by_client"] < m["effect_recorded"]),
           "s_enter_to_cancel": since("cancel_requested_by_client"), "s_enter_to_effect": since("effect_recorded"), "s_enter_to_exit": since("handler_exit"),
           "s_request_to_response_end": round(r["t_end"] - r["t_request"], 2) if r else "",
           "s_request_to_cancel_notification": round(cancels[0]["t_request"] - r["t_request"], 2) if cancels and r else "",
           "sse_events": "".join(c[1] for c in r["response_chunks"]).count("data:") if r else "", "close_error": (r["error"] or "") if r else "",
           "max_attempts_note": len(att)}
    everything = sorted((r for r in J(d / "raw_B.jsonl") if "flow_id" in r), key=lambda f: f["t_request"])
    seq = {"call_exchanges": [exchange(f) for f in sorted(call_flows + cancels, key=lambda f: f["t_request"])],
           "all_mcp": [exchange(f) for f in sorted(raw, key=lambda f: f["t_request"])],
           "model_requests": [{k: v for k, v in exchange(f).items() if k in ("method", "path", "port", "request_body")} for f in everything if f.get("port") not in (9700, 9710)],
           "client_side": [exchange(f) for f in sorted((r for r in J(d / "raw_C.jsonl") if "flow_id" in r), key=lambda f: f["t_request"])]}
    return row, seq

def compare(a, b):
    """Differenze fra due sequenze di scambi MCP (multinsieme, indipendente dall'ordine di arrivo delle richieste ausiliarie)."""
    ka, kb = C.Counter(json.dumps(x, sort_keys=True) for x in a), C.Counter(json.dumps(x, sort_keys=True) for x in b)
    if ka == kb: return []
    da = [json.loads(k) for k in (ka - kb).elements()]; db = [json.loads(k) for k in (kb - ka).elements()]
    fields = set()
    if len(a) != len(b): fields.add("number_of_flows")
    for x in da:
        y = next((y for y in db if (y["method"], y["path"], y["port"]) == (x["method"], x["path"], x["port"])), None)
        fields |= {k for k in x if y is None or x[k] != y[k]} if y else {"unmatched_flow"}
    return sorted(fields)

# ----------------------------------------------------------------
def main(manifest, out, analysis):
    out, A = pathlib.Path(out), pathlib.Path(analysis); A.mkdir(parents=True, exist_ok=True)
    attr, calls, units, e4, seqs, missing = [], [], [], [], {}, []
    for u in csv.DictReader(open(manifest)):
        d = out / "units" / u["unit"]
        if not (d / "unit.json").exists():
            missing.append(u["unit"]); continue
        meta = json.loads((d / "unit.json").read_text())
        if meta["status"] != "completed":
            missing.append(u["unit"]); continue
        if u["experiment"] == "E5":
            a, c, x = e5_unit(u, d, meta); attr += a; calls += c; units.append(x)
        else:
            row, seq = e4_unit(u, d, meta); e4.append(row); seqs[(u["app"], u["condition"], u["policy"], u["rep"])] = (row, seq)
    pairs = []
    for (app, cond, pol, rep), (row, seq) in sorted(seqs.items()):
        if pol != "P1": continue
        other = seqs.get((app, cond, "P2", rep))
        if not other: continue
        r2, s2 = other
        same_labels = all(row[k] == r2[k] for k in ("o1", "o2", "o3"))
        cmpd = {view: compare(seq[view], s2[view]) for view in seq}
        pairs.append({"app": app, "condition": cond, "rep": rep, "same_observer_labels": int(same_labels), "effect_P1": row["effect"], "effect_P2": r2["effect"],
                      "effects_differ": int(row["effect"] != r2["effect"]), "cancel_P1": row["cancel_received"], "cancel_P2": r2["cancel_received"],
                      "same_http_status": int(row["http_status"] == r2["http_status"]),
                      **{f"{v}_identical": int(not f) for v, f in cmpd.items()}, **{f"{v}_differs_in": ";".join(f) for v, f in cmpd.items()},
                      "s_response_end_P1": row["s_request_to_response_end"], "s_response_end_P2": r2["s_request_to_response_end"]})
    # variabilita entro la stessa politica: base di confronto per le differenze fra politiche
    within = []
    for app, cond, pol in sorted({k[:3] for k in seqs}):
        reps = sorted(k[3] for k in seqs if k[:3] == (app, cond, pol))
        for a_, b_ in zip(reps, reps[1:]):
            cmpd = {v: compare(seqs[(app, cond, pol, a_)][1][v], seqs[(app, cond, pol, b_)][1][v]) for v in seqs[(app, cond, pol, a_)][1]}
            within.append({"app": app, "condition": cond, "policy": pol, "reps": f"{a_}-{b_}", **{f"{v}_identical": int(not f) for v, f in cmpd.items()},
                           **{f"{v}_differs_in": ";".join(f) for v, f in cmpd.items()}})
    for name, rows in (("e4_operations.csv", e4), ("e4_pairs.csv", pairs), ("e4_within_policy.csv", within), ("e5_attribution.csv", attr), ("e5_calls.csv", calls), ("e5_units.csv", units)):
        write(A / name, rows)
    print("E4", len(e4), "pairs", len(pairs), "E5 units", len(units), "calls", len(calls), "missing", len(missing))

if __name__ == "__main__":
    main(*sys.argv[1:4])
