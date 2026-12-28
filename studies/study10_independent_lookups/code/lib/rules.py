"""Attribution rules of manuscript v20, written from its text (sections 3.4, 3.5, 4.3). Reads captured traffic only (views C and B).
No label, hook or private map is opened here. Standard library only."""
import functools, itertools, json, pathlib, re

EPS = 0.05
MCP_PORTS = (9700, 9710)                       # every MCP destination of the laboratory, from the start
CLIENT_PATHS = {"V06": r"/chat$", "V07": r"/conversation/[0-9a-f]{24}$", "V08": r"/prediction/"}
J = lambda p: [json.loads(l) for l in open(p) if l.strip()] if pathlib.Path(p).exists() else []
body = lambda r, k="request_chunks": "".join(c[1] for c in r.get(k, []))

def sse(text):
    for line in text.split("\n"):
        if line.startswith("data:") and "[DONE]" not in line:
            try: yield json.loads(line[5:])
            except ValueError: pass

def result_time(flow):
    """r(c): first chunk after which the JSON-RPC result or error with the request id is completely parseable."""
    rid = json.loads(body(flow))["id"]; buf = ""; seen = 0
    for ts, ch in flow.get("response_chunks") or []:
        buf += ch
        for line in buf[seen:].split("\n")[:-1]:
            seen += len(line) + 1
            if line.startswith("data:"):
                try: m = json.loads(line[5:].strip())
                except ValueError: continue
                if m.get("id") == rid and ("result" in m or "error" in m): return ts
        if buf.lstrip().startswith("{"):
            try: m = json.loads(buf)
            except ValueError: continue
            if m.get("id") == rid and ("result" in m or "error" in m): return ts
    return None

def model_content(r):
    """(tool calls emitted [(id, name, args)], final text) of one model response."""
    t = body(r, "response_chunks"); parts, order, text = {}, [], ""
    if t.lstrip().startswith("{"):
        try: m = json.loads(t)["choices"][0]["message"]
        except (ValueError, KeyError, IndexError): return [], ""
        for c in m.get("tool_calls") or []: order.append(c["id"]); parts[c["id"]] = [c["function"]["name"], c["function"]["arguments"]]
        text = m.get("content") or ""
    else:
        cur = {}
        for e in sse(t):
            for ch in e.get("choices", []):
                d = ch.get("delta") or {}; text += d.get("content") or ""
                for c in d.get("tool_calls") or []:
                    k = c.get("index", 0)
                    if c.get("id"): cur[k] = c["id"]; parts[c["id"]] = ["", ""]; order.append(c["id"])
                    f = c.get("function") or {}
                    if k in cur: parts[cur[k]][0] += f.get("name") or ""; parts[cur[k]][1] += f.get("arguments") or ""
    out = []
    for i in order:
        name, args = parts[i]
        try: args = json.loads(args)
        except ValueError: args = {"__unparsable__": args}
        out.append((i, name, args))
    return out, text

def strings(text):
    out = set()
    def walk(v):
        if isinstance(v, str): out.add(v)
        elif isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
    for chunk in [text] + text.split("\n"):
        try: walk(json.loads(chunk.strip().strip("\0")))
        except ValueError: pass
    return out

def load(d, app, ports=MCP_PORTS):
    """calls, tasks, model exchanges of one batch directory."""
    d = pathlib.Path(d)
    B = sorted((r for r in J(d / "raw_B.jsonl") if "flow_id" in r), key=lambda r: (r["t_request"], r["flow_id"]))
    C = {r["flow_id"]: r for r in J(d / "raw_C.jsonl") if "flow_id" in r}
    calls, models = [], []
    for r in B:
        b = body(r)
        if r["port"] in ports and '"tools/call"' in b:
            p = json.loads(b)["params"]
            calls.append({"flow": r["flow_id"], "port": r["port"], "start": r["t_request"], "result": result_time(r), "end": (r.get("response_chunks") or [[r.get("t_end")]])[-1][0], "name": p["name"], "args": p.get("arguments")})
        elif r["method"] == "POST" and r["path"].endswith("/chat/completions"):
            try: q = json.loads(b)
            except ValueError: q = {}
            msgs = q.get("messages") or []; emitted, text = model_content(r); ch = r.get("response_chunks")
            models.append({"flow": r["flow_id"], "start": r["t_request"], "end": ch[-1][0] if ch else None, "emitted": emitted, "text": text,
                           "tool_in": msgs[-1].get("tool_call_id") if msgs and msgs[-1].get("role") == "tool" else None})
    tasks = []
    for a in J(d / "adapter_C.jsonl"):
        if a["method"] == "POST" and re.search(CLIENT_PATHS[app], a["path"]):
            raw = body(C[a["flow_id"]], "response_chunks")
            tasks.append({"flow": a["flow_id"], "t0": a["t0"], "t1": a["t1"], "raw": raw, "values": strings(raw)})
    return calls, tasks, models

def in_window(c, t): return t["t0"] - EPS <= c["start"] <= t["t1"] + EPS

def recipients(tasks, ids, text):
    """Reply test: tasks whose response contains one of the identifiers, else the exact answer text, else every task."""
    hit = [i for i, t in enumerate(tasks) if any(x in t["raw"] for x in ids)]
    hit = hit or [i for i, t in enumerate(tasks) if text and text in t["values"]]
    return set(hit) or set(range(len(tasks)))

# ------------------------------------------------------------ single-call rules (joint constraints, exhaustive)
def pairs(call, task, models, content, use_name=True):
    """(p, q) exchange pairs admissible for this call inside this task. content=False: model timing only."""
    if call["result"] is None or not in_window(call, task): return []
    P = [i for i, m in enumerate(models) if m["end"] is not None and task["t0"] - EPS <= m["start"] and m["end"] <= call["start"]]
    Q = [i for i, m in enumerate(models) if m["end"] is not None and call["result"] <= m["start"] and m["end"] <= task["t1"] + EPS]
    return [(a, b) for a in P for b in Q if a != b]

def single_maps(calls, tasks, models, content=True, use_name=True):
    """All complete maps call -> task for which pairwise disjoint exchange pairs exist."""
    n = len(calls); opts = [dict() for _ in range(n)]
    for i, c in enumerate(calls):
        for t, task in enumerate(tasks):
            ok = pairs(c, task, models, content)
            if content:
                good = []
                for a, b in ok:
                    x = models[b]["tool_in"]
                    e = next((e for e in models[a]["emitted"] if e[0] == x), None) if x else None
                    if e and (not use_name or e[1].endswith(c["name"])) and e[2] == c["args"] and t in recipients(TASKS_REF[0], [x], models[b]["text"]): good.append((a, b))
                ok = good
            if ok: opts[i][t] = ok
    out = []
    if len({x for o in opts for l in o.values() for pq in l for x in pq}) < 2 * n: return []      # not enough exchanges for disjoint pairs
    # enumerate task maps first, then test existence of disjoint witnesses (memoised on the remaining options)
    def witness(assign):
        @functools.lru_cache(maxsize=None)
        def w(i, used):
            if i == n: return True
            return any(a not in used and b not in used and w(i + 1, used | {a, b}) for a, b in opts[i][assign[i]])
        return w(0, frozenset())
    def maps(i, used_t, cur):
        if i == n:
            if witness(cur): out.append(tuple(cur))
            return
        for t in opts[i]:
            if t not in used_t: maps(i + 1, used_t | {t}, cur + [t])
    maps(0, frozenset(), [])
    return out

TASKS_REF = [None]

def decide_from_maps(n, maps):
    out = []
    for i in range(n):
        c = sorted({m[i] for m in maps})
        out.append(("assigned" if len(c) == 1 else "ambiguous" if c else "inconsistent", c[0] if len(c) == 1 else None, c))
    return out

def single_call(calls, tasks, models, content=True, use_name=True):
    """Revised rule (content=True) or model timing (content=False). Returns (decisions, maps)."""
    n = len(calls); TASKS_REF[0] = tasks
    if not calls or not tasks: return [("missing", None, [])] * n, []
    if any(c["result"] is None for c in calls): return [("missing", None, [])] * n, []
    if n != len(tasks): return [("inapplicable", None, [])] * n, []
    maps = single_maps(calls, tasks, models, content, use_name)
    return decide_from_maps(n, maps), maps

# ------------------------------------------------------------ margin ranking over a given set of maps
def map_cost(calls, tasks, m):
    return sum(round((calls[i]["start"] - tasks[t]["t0"]) * 1e6) ** 2 + round((tasks[t]["t1"] - calls[i]["result"]) * 1e6) ** 2 for i, t in enumerate(m))

def ranking(calls, tasks, maps):
    """[(task, margin)] per call; margin = cost increase of the best map changing that call's task (inf if none), in s^2."""
    scored = sorted((map_cost(calls, tasks, m), m) for m in maps)
    if not scored: return None
    best_cost, best = scored[0]
    out = []
    for i in range(len(calls)):
        alt = next((c for c, m in scored if m[i] != best[i]), None)
        out.append((best[i], float("inf") if alt is None else (alt - best_cost) / 1e12))
    return out

# ------------------------------------------------------------ applicability screens
def screen_counts(calls, tasks, models):
    """Stronger traffic screen: calls over all destinations = client requests = distinct proposals, no simultaneous proposals,
    no new proposal in the exchange that returns a previous result."""
    why = []
    ids = {e[0] for m in models for e in m["emitted"]}
    if len(calls) != len(tasks): why.append("calls!=requests")
    if len(ids) != len(calls): why.append("proposals!=calls")
    if any(len(m["emitted"]) > 1 for m in models): why.append("parallel_proposals")
    if any(m["emitted"] and m["tool_in"] for m in models): why.append("proposal_after_result")
    return why

# ------------------------------------------------------------ sequential rule (section 3.5)
def chains_of(models):
    """slots {id: (p, q)}, chains [[ids]], or (None, reason) when a prerequisite fails."""
    prod, foll = {}, {}
    for i, m in enumerate(models):
        if len(m["emitted"]) > 1: return None, "parallel_proposals"
        for e in m["emitted"]:
            if e[0] in prod: return None, "identifier_reused"
            prod[e[0]] = i
        if m["tool_in"]:
            if m["tool_in"] in foll: return None, "several_followups"
            foll[m["tool_in"]] = i
    if not prod: return None, "no_proposal"
    if any(x not in foll for x in prod): return None, "missing_followup"
    if any(x not in prod for x in foll): return None, "followup_without_proposal"
    if any(models[foll[x]]["end"] is None for x in prod): return None, "followup_without_response"
    chains, seen = [], set()
    for x, p in sorted(prod.items(), key=lambda kv: models[kv[1]]["start"]):
        if models[p]["tool_in"]: continue                               # continuation of an earlier slot
        chain = []
        while x is not None:
            if x in seen: return None, "cycle"
            seen.add(x); chain.append(x); q = foll[x]; em = models[q]["emitted"]; x = em[0][0] if em else None
        chains.append(chain)
    if seen != set(prod): return None, "cycle"
    return ({x: (prod[x], foll[x]) for x in prod}, chains), ""

def matching(adj, n_right):
    """maximum bipartite matching; adj[u] = set of right vertices"""
    match = [None] * n_right
    def aug(u, vis):
        for v in adj[u]:
            if v in vis: continue
            vis.add(v)
            if match[v] is None or aug(match[v], vis): match[v] = u; return True
        return False
    size = sum(aug(u, set()) for u in range(len(adj)))
    return size, match

def supported(adj, n_right):
    """edges that belong to at least one perfect matching, or None if there is none (equal sides required)."""
    n = len(adj)
    if n != n_right: return None
    size, match = matching(adj, n_right)
    if size != n: return None
    mate = {u: v for v, u in enumerate(match)}
    # directed graph on left vertices: u -> u' if u has an edge to the mate of u'
    succ = [{match[v] for v in adj[u] if v != mate[u]} for u in range(n)]
    def reach(a, b):
        stack, vis = [a], {a}
        while stack:
            x = stack.pop()
            if x == b: return True
            for y in succ[x]:
                if y not in vis: vis.add(y); stack.append(y)
        return False
    return [{v for v in adj[u] if v == mate[u] or reach(match[v], u)} for u in range(n)]

def sequential(calls, tasks, models, use_name=True):
    """Returns (decisions, info) with info = (slot ids, chains, G, J) for ranking and audit."""
    n = len(calls)
    if not calls or not tasks: return [("missing", None, [])] * n, None
    if any(c["result"] is None for c in calls): return [("missing", None, [])] * n, None
    built, why = chains_of(models)
    if built is None: return [("inapplicable", None, [])] * n, why
    slots, chains = built
    if len(chains) != len(tasks): return [("inapplicable", None, [])] * n, "chains!=requests"
    ids = sorted(slots, key=lambda x: (models[slots[x][0]]["start"], x)); pos = {x: k for k, x in enumerate(ids)}
    G = []
    for c in calls:
        row = set()
        for x in ids:
            p, q = slots[x]; e = models[p]["emitted"][0]
            if ((not use_name) or e[1].endswith(c["name"])) and e[2] == c["args"] and models[p]["end"] <= c["start"] and c["result"] <= models[q]["start"]: row.add(pos[x])
        G.append(row)
    Jg = []
    for ch in chains:
        first, last = models[slots[ch[0]][0]], models[slots[ch[-1]][1]]
        reply = recipients(tasks, ch, last["text"])
        Jg.append({t for t, task in enumerate(tasks) if task["t0"] - EPS <= first["start"] and last["end"] <= task["t1"] + EPS and t in reply})
    Gs, Js = supported(G, len(ids)), supported(Jg, len(tasks))
    if Gs is None or Js is None: return [("inconsistent", None, [])] * n, "no_perfect_matching"
    chain_of = {pos[x]: k for k, ch in enumerate(chains) for x in ch}
    out = []
    for i in range(n):
        D = sorted({t for s in Gs[i] for t in Js[chain_of[s]]})
        out.append(("assigned", D[0], D) if len(D) == 1 else ("ambiguous", None, D))
    return out, (ids, chains, Gs, Js)

def sequential_maps(n_calls, info, limit=200000):
    """Complete call -> task maps of the sequential histories (for ranking): call-slot matching x chain-task matching."""
    ids, chains, G, Jg = info
    chain_of = {ids.index(x): k for k, ch in enumerate(chains) for x in ch}
    def pm(adj):
        def rec(i, used, cur):
            if i == len(adj): yield tuple(cur); return
            for v in sorted(adj[i]):
                if v not in used: yield from rec(i + 1, used | {v}, cur + [v])
        yield from rec(0, frozenset(), [])
    out = set()
    T = list(pm(Jg))
    for a in itertools.islice(pm(G), limit):
        for b in T:
            out.add(tuple(b[chain_of[a[i]]] for i in range(n_calls)))
            if len(out) > limit: raise RuntimeError("too many histories")
    return sorted(out)

# ------------------------------------------------------------ margin ranking over sequential histories (assignment solver)
def ranking_sequential(calls, tasks, info):
    """Same cost and margin as ranking(), over every history of the sequential rule, without enumerating call-slot matchings."""
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    ids, chains, G, Jg = info; n, nt = len(calls), len(tasks)
    chain_of = [next(k for k, ch in enumerate(chains) if x in ch) for x in ids]
    cost = [[(round((c["start"] - t["t0"]) * 1e6) ** 2 + round((t["t1"] - c["result"]) * 1e6) ** 2) / 1e12 for t in tasks] for c in calls]
    def pm(i, used, cur):
        if i == len(Jg): yield tuple(cur); return
        for v in sorted(Jg[i]):
            if v not in used: yield from pm(i + 1, used | {v}, cur + [v])
    B = list(pm(0, frozenset(), []))
    def solve(b, forbid=None):
        M = np.full((n, n), np.inf)
        for c in range(n):
            for x in G[c]:
                if forbid != (c, b[chain_of[x]]): M[c, x] = cost[c][b[chain_of[x]]]
        try: r, col = linear_sum_assignment(M)
        except ValueError: return float("inf"), None
        return float(M[r, col].sum()), tuple(b[chain_of[x]] for x in col)
    best = min((solve(b) for b in B), key=lambda z: (round(z[0], 9), z[1] or ()))
    out = []
    for i in range(n):
        alt = min(solve(b, forbid=(i, best[1][i]))[0] for b in B)
        out.append((best[1][i], float("inf") if alt == float("inf") else alt - best[0]))
    return out

def components(calls, tasks, models):
    """Batches = connected components of the client windows (padded by EPS)."""
    order = sorted(range(len(tasks)), key=lambda i: tasks[i]["t0"]); groups, end = [], None
    for i in order:
        t = tasks[i]
        if groups and t["t0"] - EPS <= end: groups[-1].append(i); end = max(end, t["t1"] + EPS)
        else: groups.append([i]); end = t["t1"] + EPS
    out = []
    for g in groups:
        lo, hi = min(tasks[i]["t0"] for i in g) - EPS, max(tasks[i]["t1"] for i in g) + EPS
        out.append(([c for c in calls if lo <= c["start"] <= hi], [tasks[i] for i in sorted(g)], [m for m in models if lo <= m["start"] <= hi]))
    return out
