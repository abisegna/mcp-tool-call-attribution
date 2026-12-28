"""Independent exhaustive enumerator for E1 (written from phase13/METHOD.md; shares no decision code with lib/rules*.py).
Input: the parsed events of one group (calls, tasks, model exchanges) as produced by the frozen loader. Output per call: the set
S(c,O) of request indices that own c in at least one admissible joint reconstruction, with an explicit completeness flag.
Modes (one constraint family removed at a time):
  full         strict model: complete returns, one history per request, reply test
  no_reply     as full, histories matched to requests by time windows only (no identifier / answer-text test)
  no_grouping  proposals are not chained into histories: each returned proposal is matched to a request on its own
  window       client windows only: any request whose window contains the call
When the explicit enumeration of call -> proposal assignments exceeds the limit, the reachable proposals are obtained by one existence
test per edge (a complete assignment that uses the edge exists or not; own augmenting-path matching): still exact, reason
"existence_tests", maps = -1. Only if that is disabled (allow_exact=False) a group is reported as truncated.
Classes: unique, multiple, empty (no admissible reconstruction), out_of_model (reason), missing_result, truncated."""
import itertools, time
EPS = 0.05
def build_turns(models, need_complete=True):
    owner = {}
    for i, m in enumerate(models):
        ids = [e[0] for e in m["emitted"]]
        if len(set(ids)) != len(ids) or any((not x) or x in owner for x in ids): return None, "identifier_reused"
        for x in ids: owner[x] = i
    if not owner: return None, "no_proposal"
    follow, back = {}, {}
    for i, m in enumerate(models):
        blk = list(m.get("block") or [])
        if not blk: continue
        if len(set(blk)) != len(blk) or any(x is None for x in blk): return None, "duplicate_or_missing_return_id"
        if any(x not in owner for x in blk): return None, "followup_without_proposal"
        src = {owner[x] for x in blk}
        if len(src) != 1: return None, "return_spans_several_turns"
        p = next(iter(src))
        if p in follow: return None, "several_followups"
        if m.get("echo") is None: return None, "return_without_assistant_turn"
        if set(m["echo"]) != set(blk): return None, "partial_return_of_echoed_turn"
        if need_complete and set(blk) != {e[0] for e in models[p]["emitted"]}: return None, "partial_return"
        follow[p] = i; back[p] = blk
    prods = [i for i, m in enumerate(models) if m["emitted"]]
    if need_complete:
        if any(p not in follow for p in prods): return None, "missing_followup"
        if any(models[follow[p]]["end"] is None for p in prods): return None, "followup_without_response"
    return (owner, follow, back, prods), ""
def histories(models, t):
    owner, follow, back, prods = t; hs, seen = [], set()
    for p in sorted(prods, key=lambda i: models[i]["start"]):
        if models[p].get("block"): continue
        ids, cur = [], p
        while cur is not None:
            if cur in seen: return None
            seen.add(cur); ids.append((cur, list(back[cur]))); nxt = follow[cur]; cur = nxt if models[nxt]["emitted"] else None
        hs.append(ids)
    return hs if seen == set(prods) else None
def matchings(adj, n_right, limit, counter):
    """all injective complete assignments left -> right; raises OverflowError beyond the limit."""
    out = []
    def rec(i, used, cur):
        if i == len(adj):
            counter[0] += 1
            if counter[0] > limit: raise OverflowError
            out.append(tuple(cur)); return
        for r in adj[i]:
            if r not in used: rec(i + 1, used | {r}, cur + [r])
    rec(0, frozenset(), []); return out
def kuhn(adj, n_right, forced=None):
    """size of a maximum matching (own augmenting-path code); forced = (left, right) edge that must be used."""
    match_r = {}
    if forced is not None:
        if forced[1] not in adj[forced[0]]: return -1
        match_r[forced[1]] = forced[0]
    def aug(u, seen):
        for v in adj[u]:
            if v in seen or (forced is not None and v == forced[1]): continue
            seen.add(v)
            if v not in match_r or aug(match_r[v], seen): match_r[v] = u; return True
        return False
    size = len(match_r)
    for u in range(len(adj)):
        if forced is not None and u == forced[0]: continue
        if aug(u, set()): size += 1
    return size
def reach_exact(adj, n_right):
    """for every left node, the right nodes it takes in at least one complete assignment (existence test per edge); None if no complete assignment."""
    if kuhn(adj, n_right) != len(adj): return None
    return [{v for v in adj[u] if kuhn(adj, n_right, (u, v)) == len(adj)} for u in range(len(adj))]
def reply_hits(tasks, ids, text):
    a = {k for k, t in enumerate(tasks) if any(x in t["raw"] for x in ids)}
    if a: return a
    b = {k for k, t in enumerate(tasks) if text and text in t["values"]}
    return b or set(range(len(tasks)))
def analyse(calls, tasks, models, mode="full", limit=2_000_000, relax_missing=False, allow_exact=True):
    t0 = time.perf_counter(); n = len(calls)
    def done(cls, S=None, why="", maps=0, complete=True):
        return {"class": [cls] * n if isinstance(cls, str) else cls, "S": S or [[] for _ in calls], "reason": why, "maps": maps, "complete": complete, "runtime_ms": round(1000 * (time.perf_counter() - t0), 3)}
    if not calls or not tasks: return done("empty", why="no_calls_or_requests")
    if mode == "window":
        S = [sorted(k for k, t in enumerate(tasks) if t["t0"] - EPS <= c["start"] and (c["result"] if c["result"] is not None else c["start"]) <= t["t1"] + EPS) for c in calls]
        return done(["unique" if len(s) == 1 else "multiple" if s else "empty" for s in S], S, maps=1)
    if any(c["result"] is None for c in calls) and not relax_missing: return done("missing_result", why="call_without_parseable_result")
    T, why = build_turns(models, need_complete=(mode != "no_grouping"))
    if T is None: return done("out_of_model", why=why)
    owner, follow, back, prods = T; prop = {e[0]: e for m in models for e in m["emitted"]}
    if mode == "no_grouping": slot_ids = sorted(owner)                       # every proposal, returned or not
    else: slot_ids = sorted(x for p in prods for x in back[p])
    def fits(c, x):
        p = owner[x]; q = follow.get(p) if x in (back.get(p) or []) else None; e = prop[x]
        if not e[1].endswith(c["name"]) or e[2] != c["args"] or not (models[p]["end"] is not None and models[p]["end"] <= c["start"]): return False
        if c["result"] is None or q is None: return True
        return c["result"] <= models[q]["start"]
    adj = [[k for k, x in enumerate(slot_ids) if fits(c, x)] for c in calls]; counter = [0]
    if mode != "no_grouping" and len(slot_ids) != n: return done("empty", why="calls!=returned_proposals")
    exact = False
    try: cm = matchings(adj, len(slot_ids), limit, counter)
    except OverflowError:
        if not allow_exact: return done("truncated", why="enumeration_limit", maps=limit, complete=False)
        exact = True; rs = reach_exact(adj, len(slot_ids)); cm = None
        if rs is None: return done("empty", why="no_call_slot_assignment")
    if not exact and not cm: return done("empty", why="no_call_slot_assignment")
    slot_reach = rs if exact else [{a[i] for a in cm} for i in range(n)]; nmaps = -1 if exact else len(cm)
    if mode == "no_grouping":
        def owners_of(x):
            p = owner[x]; q = follow.get(p) if x in (back.get(p) or []) else None; hit = {k for k, t in enumerate(tasks) if x in t["raw"]} or set(range(len(tasks)))
            return {k for k, t in enumerate(tasks) if t["t0"] - EPS <= models[p]["start"] and (q is None or models[q]["end"] is None or models[q]["end"] <= t["t1"] + EPS) and k in hit}
        own = [owners_of(x) for x in slot_ids]; S = [sorted({k for x in slot_reach[i] for k in own[x]}) for i in range(n)]
        return done(["unique" if len(s) == 1 else "multiple" if s else "empty" for s in S], S, why="existence_tests" if exact else "", maps=nmaps)
    hs = histories(models, T)
    if hs is None: return done("out_of_model", why="cycle")
    if len(hs) != len(tasks): return done("out_of_model", why="chains!=requests")
    hadj = []
    for h in hs:
        first = models[h[0][0]]; last = models[follow[h[-1][0]]]; ids = [x for _, b in h for x in b]
        ok = {k for k, t in enumerate(tasks) if t["t0"] - EPS <= first["start"] and last["end"] <= t["t1"] + EPS}
        if mode == "full": ok &= reply_hits(tasks, ids, last["text"])
        hadj.append(sorted(ok))
    counter[0] = 0
    try: hm = matchings(hadj, len(tasks), limit, counter)
    except OverflowError: return done("truncated", why="enumeration_limit", maps=limit, complete=False)
    if not hm: return done("empty", why="no_history_request_assignment")
    hist_of = {x: j for j, h in enumerate(hs) for _, b in h for x in b}
    reach_h = [{hist_of[slot_ids[x]] for x in slot_reach[i]} for i in range(n)]; reach_t = [{b[j] for b in hm} for j in range(len(hs))]
    S = [sorted({k for j in reach_h[i] for k in reach_t[j]}) for i in range(n)]            # the two assignments are independent
    return done(["unique" if len(s) == 1 else "multiple" for s in S], S, why="existence_tests" if exact else "", maps=-1 if exact else nmaps * len(hm))
def joint_maps(calls, tasks, models, limit=200000):
    """explicit joint reconstructions of the full model: list of (call->slot ids, history->request) or None."""
    T, _ = build_turns(models)
    if T is None or any(c["result"] is None for c in calls): return None
    owner, follow, back, prods = T; prop = {e[0]: e for m in models for e in m["emitted"]}; slot_ids = sorted(x for p in prods for x in back[p]); hs = histories(models, T)
    if hs is None or len(hs) != len(tasks) or len(slot_ids) != len(calls): return None
    adj = [[k for k, x in enumerate(slot_ids) if prop[x][1].endswith(c["name"]) and prop[x][2] == c["args"] and models[owner[x]]["end"] <= c["start"] and c["result"] <= models[follow[owner[x]]]["start"]] for c in calls]
    hadj = []
    for h in hs:
        first = models[h[0][0]]; last = models[follow[h[-1][0]]]; ids = [x for _, b in h for x in b]
        hadj.append(sorted({k for k, t in enumerate(tasks) if t["t0"] - EPS <= first["start"] and last["end"] <= t["t1"] + EPS} & reply_hits(tasks, ids, last["text"])))
    c = [0]
    try: cm = matchings(adj, len(slot_ids), limit, c); hm = matchings(hadj, len(tasks), limit, c)
    except OverflowError: return None
    hist_of = {x: j for j, h in enumerate(hs) for _, b in h for x in b}
    return slot_ids, hs, [(a, b, tuple(b[hist_of[slot_ids[a[i]]]] for i in range(len(calls)))) for a in cm for b in hm]
