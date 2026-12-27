"""JSON-RPC-only baseline. Uses only the minimised JSON-RPC messages kept in the observations:
request_body_excerpt, response_body_excerpt, sse_events (method, params.name, id_ref, result, error, result.isError).
No MCP headers, HTTP status, tool configuration, expected names or registers. The destination identifier is used only
to say which server a message belongs to. Nothing is imported from the frozen extractor."""


def _messages(x):
    if not isinstance(x, dict) or not x:
        return []
    if isinstance(x.get("batch"), list):
        return [m for m in x["batch"] if isinstance(m, dict) and m]
    return [x] if ("jsonrpc" in x or "method" in x or "result" in x or "error" in x) else []


def _requests(rec):
    return [m for m in _messages(rec.get("request_body_excerpt")) if m.get("method")]


def _responses(rec):
    out = [m for m in _messages(rec.get("response_body_excerpt")) if "result" in m or "error" in m]
    for ev in rec.get("sse_events") or []:
        out += [m for m in _messages(ev) if "result" in m or "error" in m]
    return out


def _outcome(msg):
    if msg is None:
        return "unknown"
    if "error" in msg:
        return "error_protocol"
    result = msg.get("result")
    if isinstance(result, dict) and result.get("isError") is True:
        return "error_application"
    return "completed"


def analyse(records):
    """records: observations of ONE run and ONE view. Returns (tools/call list, set of listed (destination, tool))."""
    calls, listed, pending, spare = [], set(), [], []
    for i, rec in enumerate(records):
        dest = rec.get("destination_id")
        replies = _responses(rec)
        used = set()
        for req in _requests(rec):
            method, ref = req.get("method"), req.get("id_ref")
            match = next((k for k, m in enumerate(replies) if k not in used and ref is not None and m.get("id_ref") == ref), None)
            reply = None if match is None else replies[match]
            if match is not None:
                used.add(match)
            item = {"destination": dest, "method": method, "id_ref": ref, "order": i, "flow_id": rec.get("flow_id"),
                    "tool": (req.get("params") or {}).get("name"), "reply": reply}
            if method in ("tools/call", "tools/list"):
                pending.append(item)
        spare += [(i, dest, m) for k, m in enumerate(replies) if k not in used]
    for item in pending:                     # reply carried on another stream of the same server
        if item["reply"] is None:
            for k, (i, dest, m) in enumerate(spare):
                if i >= item["order"] and dest == item["destination"] and m.get("id_ref") == item["id_ref"] and item["id_ref"]:
                    item["reply"] = m
                    del spare[k]
                    break
    for item in pending:
        if item["method"] == "tools/call" and item["tool"]:
            calls.append({"destination": item["destination"], "tool": item["tool"], "id_ref": item["id_ref"],
                          "flow_id": item["flow_id"], "outcome": _outcome(item["reply"])})
        elif item["method"] == "tools/list" and item["reply"]:
            for t in ((item["reply"].get("result") or {}).get("tools") or []):
                listed.add((item["destination"], t.get("name")))
    return calls, listed


def events(records):
    """[(destination, tool, state)] with state in listed / invoked / completed / error."""
    calls, listed = analyse(records)
    out = [(d, t, "listed") for d, t in sorted(listed, key=str)]
    for c in calls:
        out.append((c["destination"], c["tool"], "invoked"))
        if c["outcome"] == "completed":
            out.append((c["destination"], c["tool"], "completed"))
        elif c["outcome"].startswith("error"):
            out.append((c["destination"], c["tool"], "error"))
    return out
