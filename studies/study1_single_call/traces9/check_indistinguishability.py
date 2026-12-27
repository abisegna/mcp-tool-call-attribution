#!/usr/bin/env python
"""Supplementary formal/empirical check (post hoc, introduced after the freeze; see INTRODUCTION_RECORD.md).
Usage: check_indistinguishability.py PHASE8_DIR OUT_DIR     offline; reads study/units and analysis/*.csv, writes CSV files."""
import collections as C, csv, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import chain_analysis as CA

RULES = json.loads((Path(__file__).resolve().parent / "equivalence_rules.json").read_text())
PAT = [(k, re.compile(p)) for k, p in RULES["renamed_tokens"]]
VOLHDR = set(RULES["renamed_headers"])
TIMEKEYS = re.compile(RULES["measurement_fields"])
J = CA.J
MCP = (9700, 9710)

def write(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

class Renamer:
    """Consistent alpha-renaming over one history: equal values stay equal, different values stay different."""
    def __init__(self): self.m = {}
    def token(self, kind, v): return self.m.setdefault((kind, v), f"<{kind}#{sum(k == kind for k, _ in self.m) + 1}>")
    clock = True                            # False below O4: clock readings are timing information, not identifiers
    def __call__(self, s):
        s = TIMEKEYS.sub(lambda m: m.group(1) + "<measure>", s)       # before id patterns: long decimal fractions look like hex
        for kind, p in PAT: s = p.sub(lambda m: f"<{kind}>" if not self.clock and kind in ("datetime", "epoch") else self.token(kind, m.group(0)), s)
        return s

def flows(d, view):
    out = []
    for name in ("B", "C"):
        if name in view:
            out += [dict(r, view=name) for r in J(d / f"raw_{name}.jsonl") if "flow_id" in r]
    return out

def body(r, k): return "".join(c[1] for c in r[k])

def rpc_messages(text):
    if text.lstrip().startswith("{"):
        try: return [json.loads(text)]
        except ValueError: return []
    return list(CA.sse(text))

def project(r, level, ren):
    """One flow as seen at an observation level."""
    if level == "O2":                       # JSON-RPC / MCP semantic content only
        if r["view"] != "B" or r["port"] not in MCP: return None
        msgs = [m for k in ("request_chunks", "response_chunks") for m in rpc_messages(body(r, k))]
        return None if not msgs else {"messages": ren(json.dumps(msgs, sort_keys=True, ensure_ascii=False))}
    head = lambda h: sorted([k.lower(), f"<{k.lower()}>" if not ren.clock and k.lower() in ("date", "content-length", "etag") else ren.token("hdr_" + k.lower(), v) if k.lower() in VOLHDR else ren(v)] for k, v in (h or []))
    strip = lambda t: ren("\n".join(l for l in t.replace("\r", "").split("\n") if not re.match(RULES["keepalive_line"], l) and l))
    x = {"view": r["view"], "port": r.get("port"), "method": r["method"], "path": ren(r["path"]), "status": r["status"],
         "request_headers": head(r["request_headers"]), "request_body": strip(body(r, "request_chunks")),
         "response_headers": head(r["response_headers"]), "response_body": strip(body(r, "response_chunks")), "error": r["error"] or "",
         "client_disconnected": r.get("client_disconnected", "")}
    if level == "O4":                       # adds order, connection reuse, timing, keep-alive lines
        x["connection"] = ren.token("conn", json.dumps(r.get("conn"), sort_keys=True))
        x["keepalive_lines"] = sum(bool(re.match(RULES["keepalive_line"], l)) for l in body(r, "response_chunks").replace("\r", "").split("\n"))
    return x

def history(d, level, view, t_end=None, perimeter="all"):
    rows = sorted(flows(d, view), key=lambda r: r["t_request"])
    if not rows: return []
    t0 = rows[0]["t_request"]
    if t_end is not None:                   # prefix: flows that started before the effect point
        rows = [r for r in rows if r["t_request"] - t0 < t_end]
    if perimeter == "call":                 # MCP flows: only the tool call and its cancellation
        rows = [r for r in rows if r["view"] != "B" or r["port"] not in MCP or re.search(r'"(tools/call|notifications/cancelled)"', body(r, "request_chunks"))]
    if level != "O4":                       # order-free: canonical order independent of arrival times
        rows.sort(key=lambda r: (r["view"], str(r.get("port")), r["method"], re.sub(r"[0-9a-f-]{8,}|ses_\w+|msg_\w+", "", r["path"] + body(r, "request_chunks"))))
    ren, out = Renamer(), []
    ren.clock = level == "O4"
    for r in rows:
        x = project(r, level, ren)
        if x is None: continue
        if level == "O4":
            x["t_start"], x["t_stop"] = round(r["t_request"] - t0, 1), round(r["t_end"] - t0, 1)
        out.append(x)
    return out

def differences(a, b):
    if a == b: return []
    f = set()
    if len(a) != len(b): f.add("number_of_flows")
    for x, y in zip(a, b):
        f |= {k for k in set(x) | set(y) if x.get(k) != y.get(k)}
    return sorted(f) or ["number_of_flows"]

def e4(P, out):
    ops = list(csv.DictReader(open(P / "analysis/e4_operations.csv")))
    by = {(r["app"], r["condition"], r["policy"], r["rep"]): r for r in ops}
    paired, diffs = [], []
    pairs = [("between_policies", k, k[:2] + ("P2",) + k[3:]) for k in by if k[2] == "P1"]
    pairs += [("within_policy", k, k[:3] + (str(int(k[3]) + 1),)) for k in by if int(k[3]) < 5]
    for kind, a, b in sorted(pairs):
        ra, rb = by[a], by[b]; da, db = (P / "study/units" / r["unit"] for r in (ra, rb))
        lab = [ra[k] for k in ("o1", "o2", "o3", "http_status")] == [rb[k] for k in ("o1", "o2", "o3", "http_status")]
        row = {"comparison": kind, "app": a[0], "condition": a[1], "unit_1": ra["unit"], "unit_2": rb["unit"], "effect_1": ra["effect"], "effect_2": rb["effect"],
               "O1_B_equal": int(lab)}
        for view in ("B", "C", "BC"):
            for level in ("O2", "O3", "O4"):
                if level == "O2" and view != "B": continue
                d = differences(history(da, level, view), history(db, level, view))
                row[f"{level}_{view}_equal"] = int(not d)
                if d: diffs.append({"comparison": kind, "unit_1": ra["unit"], "unit_2": rb["unit"], "level": level, "view": view, "window": "full_capture", "differs_in": ";".join(d)})
        for level in ("O3",):               # window ending at the effect point (handler entry + 75 s; capture starts before handler entry)
            d = differences(history(da, level, "BC", 75), history(db, level, "BC", 75))
            row["O3_BC_prefix75s_equal"] = int(not d)
            if d: diffs.append({"comparison": kind, "unit_1": ra["unit"], "unit_2": rb["unit"], "level": level, "view": "BC", "window": "first_75s", "differs_in": ";".join(d)})
        for view in ("B", "BC"):
            d = differences(history(da, "O3", view, perimeter="call"), history(db, "O3", view, perimeter="call"))
            row[f"O3call_{view}_equal"] = int(not d)
            if d: diffs.append({"comparison": kind, "unit_1": ra["unit"], "unit_2": rb["unit"], "level": "O3", "view": view, "window": "call_perimeter", "differs_in": ";".join(d)})
        row["literal_equal"] = int(all(json.dumps([{k: r[k] for k in ("request_headers", "request_chunks", "response_headers", "response_chunks")} for r in flows(da, "BC")]) ==
                                       json.dumps([{k: r[k] for k in ("request_headers", "request_chunks", "response_headers", "response_chunks")} for r in flows(db, "BC")]) for _ in (0,)))
        paired.append(row)
    write(out / "E4_paired_observations.csv", paired); write(out / "observation_differences.csv", diffs)
    return paired

def e5(P, out):
    calls = P / "analysis/e5_calls.csv"
    chain = CA.run(P / "study", calls, out / "E5_chain_attribution.csv")
    attr = list(csv.DictReader(open(P / "analysis/e5_attribution.csv")))
    units = C.defaultdict(list)
    for r in chain: units[(r["unit"], r["level"])].append(r)
    alt = [{"unit": u, "app": g[0]["app"], "cond": g[0]["cond"], "workload": g[0]["workload"], "level": lv, "executions": len(g), "admissible_assignments": g[0]["admissible_task_assignments"],
            "assignments_call_to_task": g[0]["assignments"], "reference": "".join(r["true_task"] for r in g)} for (u, lv), g in sorted(units.items())]
    write(out / "E5_alternative_assignments.csv", alt)
    classes = []
    def add(exp, level, app, wl, rows_total, truths, amb, resolved_by):
        classes.append({"experiment": exp, "level": level, "app": app, "workload": wl, "executions": rows_total, "distinct_truth_values": truths, "ambiguous_executions": amb, "resolved_at_next_level_by": resolved_by})
    for app in ("V06", "V07", "V08", "V11"):
        for wl in ("W1", "W2"):
            g = [r for r in attr if r["app"] == app and r["workload"] == wl and r["cond"] != "C1" and r["result"] != "no_reference"]
            n = sum(r["rule"] == "R_args" for r in g)
            add("E5", "O1/O2 (frozen rules except R_appid)", app, wl, n, "task of each call", sum(r["rule"] == "R_args" and r["result"] == "ambiguous" for r in g), "model exchanges and client responses; application identifier")
            if app == "V11":
                add("E5", "O3 (with application identifier)", app, wl, n, "task of each call", sum(r["rule"] == "R_appid" and r["result"] != "correct" for r in g), "")
                continue
            for lv, name, nxt in (("content", "O3 (full content, no order/time)", "happens-before between model, MCP and client messages"), ("content+time", "O4 (content, order, times)", "")):
                h = [r for r in chain if r["app"] == app and r["workload"] == wl and r["cond"] != "C1" and r["level"] == lv]
                add("E5", name, app, wl, len(h), "task of each call", sum(not r["determined"] for r in h), nxt)
    return chain, classes

def main(P, out):
    P, out = Path(P), Path(out); out.mkdir(parents=True, exist_ok=True)
    paired = e4(P, out); chain, classes = e5(P, out)
    cols = [k for k in paired[0] if k.endswith("equal")]
    for app in ("V06", "V09", "V11"):
        g = [r for r in paired if r["app"] == app and r["condition"] == "F7" and r["comparison"] == "between_policies"]
        diff = sum(r["effect_1"] != r["effect_2"] for r in g)
        for k in cols:
            classes.append({"experiment": "E4", "level": k.replace("_equal", ""), "app": app, "workload": "F7", "executions": 2 * len(g), "distinct_truth_values": 2 if diff else 1,
                            "ambiguous_executions": 2 * sum(r[k] and r["effect_1"] != r["effect_2"] for r in g), "resolved_at_next_level_by": ""})
    write(out / "equivalence_classes.csv", classes)
    for kind in ("between_policies", "within_policy"):
        for app in ("V06", "V09", "V11"):
            g = [r for r in paired if r["app"] == app and r["comparison"] == kind]
            for c in ("F0", "F7"):
                h = [r for r in g if r["condition"] == c]
                print(kind, app, c, len(h), {k.replace("_equal", ""): sum(r[k] for r in h) for k in cols})
    print("chain wrong", sum(r["correct"] == 0 for r in chain), "truth excluded", sum(r["truth_admissible"] == 0 for r in chain))
    for c in classes:
        if c["experiment"] == "E5": print(c["app"], c["workload"], c["level"], c["ambiguous_executions"], "/", c["executions"])

if __name__ == "__main__":
    main(*sys.argv[1:3])
