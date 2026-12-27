#!/usr/bin/env python
"""Phase 9 copy of the Phase 8 post hoc script, frozen before Phase 9 data. Only change: keyword app_rules (ablation; default unchanged).
 can MCP calls be attributed from the FULL traffic (C and B, incl. model exchanges and times)?
Chain: MCP call c  --(happens-before)-->  model tool call X  --(content)-->  C task.
Usage: chain_analysis.py STUDY_DIR E5_CALLS_CSV OUT_CSV   (reads only traffic for the constraints; the reference is used afterwards to check)."""
import csv, itertools, json, re, sys
from pathlib import Path

J = lambda p: [json.loads(l) for l in open(p)]
body = lambda r, k: "".join(c[1] for c in r[k])
RCPT = re.compile(r"\[rcpt:([0-9a-f]{10})\]")

def sse(text):
    for line in text.split("\n"):
        if line.startswith("data:") and "[DONE]" not in line:
            try: yield json.loads(line[5:])
            except ValueError: pass

def model_answer(r):
    """(tool_call ids emitted, final text, time at which the output was complete)"""
    t = body(r, "response_chunks"); ids, out, done = [], "", r["t_end"]
    if t.lstrip().startswith("{"):
        j = json.loads(t)
        if "choices" not in j: return [], "", done          # other endpoints (errors, props)
        m = j["choices"][0]["message"]
        return [c["id"] for c in m.get("tool_calls") or []], m.get("content") or "", done
    for e in sse(t):
        for ch in e.get("choices", []):
            d = ch.get("delta") or {}
            out += d.get("content") or ""
            ids += [c["id"] for c in d.get("tool_calls") or [] if c.get("id")]
    for ts, chunk in r["response_chunks"]:
        if '"finish_reason":"tool_calls"' in chunk or '"finish_reason":"stop"' in chunk: done = ts
    return ids, out, done

def client_answers(app, rows):
    """answer text (or whole body) per C task response, in the order of e5 task indices (request start as in evaluate8.c_requests)."""
    want = {"V06": r"/chat$", "V07": r"/conversation/[0-9a-f]{24}$", "V08": r"/prediction/", "V11": r"/prompt$"}[app]
    out = []
    for r in rows:
        if r["method"] == "POST" and re.search(want, r["path"]):
            t, ans = body(r, "response_chunks"), None
            if app == "V06": ans = json.loads(t).get("textResponse")
            elif app == "V08": ans = json.loads(t).get("text")
            elif app == "V07":
                for line in t.split("\n"):
                    if '"finalAnswer"' in line: ans = json.loads(line.strip().strip("\0")).get("text")
            out.append({"flow_id": r["flow_id"], "answer": ans, "raw": t, "t_end": r["t_end"]})
    return out

def matchings(n, cand):
    """all assignments call->chain (injective) allowed by cand[call]"""
    keys = sorted({x for c in cand for x in c})
    if len(keys) < n: return []
    return [p for p in itertools.permutations(keys, n) if all(p[i] in cand[i] for i in range(n))]

def analyse(d, app, rows, app_rules=True):
    B = [r for r in J(d / "raw_B.jsonl") if "flow_id" in r]
    C_ = sorted((r for r in J(d / "raw_C.jsonl") if "flow_id" in r), key=lambda r: r["t_request"])
    model = [r for r in B if r["port"] not in (9700, 9710)]
    m1, m2 = {}, {}
    for r in model:
        ids, text, done = model_answer(r)
        for x in ids: m1[x] = {"done": done}
        if not body(r, "request_chunks").startswith("{"): continue
        q = json.loads(body(r, "request_chunks"))
        msgs = q.get("messages") or []
        if msgs and msgs[-1].get("role") == "tool":
            m2[msgs[-1]["tool_call_id"]] = {"start": r["t_request"], "text": text, "tool_message": json.dumps(msgs[-1], ensure_ascii=False), "done": done,
                                           "args": next((json.loads(c["function"]["arguments"]) for x in msgs for c in x.get("tool_calls") or [] if c["id"] == msgs[-1]["tool_call_id"]), None)}
    flows = {r["flow_id"]: r for r in B}
    calls = []
    for row in rows:
        f = flows[row["flow_id"]]
        got = [ts for ts, ch in f["response_chunks"] if '"result"' in ch or '"error"' in ch]
        rc = RCPT.search(body(f, "response_chunks"))
        calls.append({"start": f["t_request"], "result_at": got[0] if got else f["t_end"], "args": json.loads(body(f, "request_chunks"))["params"]["arguments"], "name": json.loads(body(f, "request_chunks"))["params"]["name"], "rcpt": rc.group(0) if rc else None})
    X = [x for x in m1 if x in m2]
    time_cand = [[x for x in X if m1[x]["done"] <= c["start"] and c["result_at"] <= m2[x]["start"] and m2[x]["args"] == c["args"]] for c in calls]
    text_cand = [[x for x in X if m2[x]["args"] == c["args"]] for c in calls]
    ca = client_answers(app, C_)
    order = [r["flow_id"] for r in J(d / "adapter_C.jsonl")]    # same task indices as e5_calls.csv (evaluate8.c_requests)
    ca.sort(key=lambda t: order.index(t["flow_id"]))
    link = {}                                   # chain X -> set of C tasks it may belong to
    for x in X:
        hit = [i for i, t in enumerate(ca) if x in t["raw"]]; how = "tool_call_id_in_client_response"
        if not hit:
            hit = [i for i, t in enumerate(ca) if t["answer"] and t["answer"] == m2[x]["text"]]; how = "answer_text_equals_model_output"
        if not hit:
            hit = list(range(len(ca))); how = "no_link"
        link[x] = {"content": (hit, how), "content+time": ([i for i in hit if m2[x]["done"] <= ca[i]["t_end"]], how)}   # a task cannot end before the model output it returns
    out = []
    for level, cand in (("content", text_cand), ("content+time", time_cand)):
        lk = {x: link[x][level] for x in link}
        ms = matchings(len(calls), cand)
        # each (call->chain) matching is expanded to every one-to-one chain->task mapping allowed by the content link
        xs = sorted(lk)
        task_maps = [dict(zip(xs, p)) for p in itertools.permutations(range(len(ca)), len(xs)) if all(p[k] in lk[x][0] for k, x in enumerate(xs))] if len(xs) <= len(ca) else []
        assignments = {tuple(tm[x] for x in m) for m in ms for tm in task_maps}
        if app == "V07" and level == "content+time" and app_rules:                        # a task's stream cannot report a tool result before the service sent it
            shown = []
            for t in ca:
                chunks = next(r["response_chunks"] for r in C_ if r["flow_id"] == t["flow_id"])
                shown.append([ts for ts, ch in chunks if re.search(r'"subtype": ?"result"', ch)])
            assignments = {a for a in assignments if all(not shown[t] or max(shown[t]) >= calls[i]["result_at"] for i, t in enumerate(a))}
        for i, row in enumerate(rows):
            poss = sorted({a[i] for a in assignments})
            truth = int(row["true_task"]) if row["true_task"] != "" else None
            out.append({"unit": row["unit"], "app": app, "cond": row["cond"], "workload": row["workload"], "call": i, "level": level,
                        "admissible_chain_matchings": len(ms), "admissible_task_assignments": len(assignments), "assignments": "|".join("".join(map(str, a)) for a in sorted(assignments)), "true_task": row["true_task"], "possible_tasks": ";".join(map(str, poss)),
                        "determined": int(len(poss) == 1), "correct": "" if len(poss) != 1 or truth is None else int(poss[0] == truth),
                        "truth_admissible": "" if truth is None else int(truth in poss), "client_link": ";".join(sorted({h for _, h in lk.values()}))})
    return out

def run(study, calls_csv, out_csv):
    by = {}
    for r in csv.DictReader(open(calls_csv)): by.setdefault(r["unit"], []).append(r)
    rows = []
    for unit, g in by.items():
        if g[0]["app"] == "V11": continue          # application identifier available; handled separately
        rows += analyse(Path(study) / "units" / unit, g[0]["app"], g)
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows

if __name__ == "__main__":
    import collections as C
    rows = run(*sys.argv[1:4])
    for k, n in sorted(C.Counter((r["app"], r["workload"], r["cond"], r["level"], r["determined"], str(r["correct"]), str(r["truth_admissible"]), r["client_link"]) for r in rows).items()):
        if k[1] == "W2": print(k, n)
    print("wrong", sum(r["correct"] == 0 for r in rows), "truth_excluded", sum(r["truth_admissible"] == 0 for r in rows))
