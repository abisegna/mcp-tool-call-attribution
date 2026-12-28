"""Independent checker of witness files (uses only the JSON): both reconstructions must satisfy every constraint of the model against
the same observation and must give different owners to the designated call. check_witness.py DIR -> exit 1 on any failure."""
import json, pathlib, sys
def valid(o, h):
    eps = o["tolerance_s"]; ex = {m["m"]: m for m in o["model_exchanges"]}; prod = {p["id"]: (m["m"], p) for m in o["model_exchanges"] for p in m["proposals"]}
    ret = {x: m["m"] for m in o["model_exchanges"] for x in m["returns"]}; hist_of = {x: g["h"] for g in o["histories"] for x in g["proposals"]}
    if len(set(h["call_to_proposal"])) != len(o["tool_calls"]) or set(h["call_to_proposal"]) != set(ret): return "calls and returned proposals are not in bijection"
    if sorted(h["history_to_request"]) != sorted(r["r"] for r in o["requests"]): return "histories and requests are not in bijection"
    for c, x in zip(o["tool_calls"], h["call_to_proposal"]):
        p, e = prod[x]
        if e["tool"] != c["tool"] and not e["tool"].endswith(c["tool"]): return "tool name differs"
        if e["args"] != c["args"]: return "arguments differ"
        if not (ex[p]["end"] <= c["start"] and c["result"] <= ex[ret[x]]["start"]): return "call outside its turn"
    for g, r in zip(o["histories"], h["history_to_request"]):
        q = o["requests"][r]
        if not (q["start"] - eps <= ex[g["first_exchange"]]["start"] and ex[g["last_exchange"]]["end"] <= q["end"] + eps): return "history outside the request window"
        if r not in g["requests_passing_reply_test"]: return "reply test fails"
    own = [h["history_to_request"][hist_of[x]] for x in h["call_to_proposal"]]
    return "" if own == h["owner_of_each_call"] else "owner list inconsistent"
bad = n = 0
for f in sorted(pathlib.Path(sys.argv[1]).glob("real_w*.json")):
    w = json.loads(f.read_text()); n += 1; e1, e2 = valid(w["observation"], w["H1"]), valid(w["observation"], w["H2"]); i = w["call"]
    if e1 or e2 or w["H1"]["owner_of_each_call"][i] == w["H2"]["owner_of_each_call"][i]: bad += 1; print("FAIL", f.name, e1, e2)
print("witness files", n, "invalid", bad); sys.exit(1 if bad else 0)
