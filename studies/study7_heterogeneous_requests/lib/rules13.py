"""Phase 13: consensus over histories whose model turns may propose several tool calls (multi_proposal_consensus).
Reads captured traffic only (views C and B), through the unchanged Phase 11 module. No label, hook or private map is opened here.

Model of a history: one uninterrupted succession of TURNS per task. A turn is one model reply with a non-empty set of
proposals and the unique later model request that returns their results. Every returned proposal is one SLOT; all slots of
a turn, and all turns of a history, have the same owner.

Variants (both fixed before scoring):
  "all"  (main, conservative): the follow-up returns all and only the k proposals of the turn, once each, in any order.
  "echo" (secondary): the follow-up returns a non-empty subset; accepted only when the assistant message echoed in that
         follow-up lists exactly the returned identifiers (the application itself shows which proposals it kept).
         Proposals that are not returned form no slot.
"""
import json, pathlib, sys
sys.dont_write_bytecode = True
P11 = pathlib.Path(__file__).resolve().parents[2] / "study3_sequential" / "lib"
if str(P11) not in sys.path: sys.path.insert(0, str(P11))
import rules as R

EPS = R.EPS

def request_block(q):
    """(echo ids of the last assistant message or None, ids of the trailing run of tool messages) of one model request body."""
    msgs = q.get("messages") or []; block = []
    i = len(msgs)
    while i > 0 and msgs[i - 1].get("role") == "tool":
        i -= 1; block.append(msgs[i].get("tool_call_id"))
    block.reverse()
    echo = None
    if block and i > 0 and msgs[i - 1].get("role") == "assistant":
        echo = [c.get("id") for c in msgs[i - 1].get("tool_calls") or []]
    return echo, block

def finish_reasons(r):
    t = R.body(r, "response_chunks"); out = []
    if t.lstrip().startswith("{"):
        try: out = [c.get("finish_reason") for c in json.loads(t).get("choices", [])]
        except ValueError: out = ["__unparsable__"]
    else:
        for e in R.sse(t):
            out += [c.get("finish_reason") for c in e.get("choices", []) if c.get("finish_reason")]
    return out

def load13(d, app, ports=R.MCP_PORTS):
    """Same calls, tasks and model exchanges as R.load, each exchange enriched with its whole trailing block of tool results."""
    d = pathlib.Path(d); calls, tasks, models = R.load(d, app, ports)
    raw = {r["flow_id"]: r for r in R.J(d / "raw_B.jsonl") if "flow_id" in r}
    for m in models:
        r = raw[m["flow"]]
        try: q = json.loads(R.body(r))
        except ValueError: q = {}
        m["echo"], m["block"] = request_block(q); m["finish"] = finish_reasons(r)
    return calls, tasks, models

def has_multi(models):
    return any(len(m["emitted"]) > 1 or len(m.get("block") or []) > 1 for m in models)

def turns_of(models, variant="all"):
    """(slots {id: (p, q)}, histories [[ids]], dropped ids), reason.  First failing prerequisite is returned as the reason."""
    prod = {}
    for i, m in enumerate(models):
        seen = set()
        for e in m["emitted"]:
            if e[0] in seen or e[0] in prod or not e[0]: return None, "identifier_reused"
            seen.add(e[0])
        for e in m["emitted"]: prod[e[0]] = i
    if not prod: return None, "no_proposal"
    foll, returned = {}, {}
    for i, m in enumerate(models):
        b = m.get("block") or []
        if not b: continue
        if len(set(b)) != len(b) or any(x is None for x in b): return None, "duplicate_or_missing_return_id"
        if any(x not in prod for x in b): return None, "followup_without_proposal"
        ps = {prod[x] for x in b}
        if len(ps) > 1: return None, "return_spans_several_turns"
        p = ps.pop()
        if p in foll: return None, "several_followups"
        if m.get("echo") is None: return None, "return_without_assistant_turn"
        if set(m["echo"]) != set(b): return None, "partial_return_of_echoed_turn"
        full = {e[0] for e in models[p]["emitted"]}
        if variant == "all" and set(b) != full: return None, "partial_return"
        foll[p] = i; returned[p] = list(b)
    producers = [i for i, m in enumerate(models) if m["emitted"]]
    if any(p not in foll for p in producers): return None, "missing_followup"
    if any(models[foll[p]]["end"] is None for p in producers): return None, "followup_without_response"
    order = {e[0]: k for m in models for k, e in enumerate(m["emitted"])}
    hist, seen = [], set()
    for p in sorted(producers, key=lambda i: models[i]["start"]):
        if models[p].get("block"): continue                     # continuation of an earlier turn
        ids = []; cur = p
        while cur is not None:
            if cur in seen: return None, "cycle"
            seen.add(cur); ids += sorted(returned[cur], key=order.get)
            q = foll[cur]; cur = q if models[q]["emitted"] else None
        hist.append(ids)
    if seen != set(producers): return None, "cycle"
    slots = {x: (p, foll[p]) for p in producers for x in returned[p]}
    dropped = sorted(x for x in prod if x not in slots)
    return (slots, hist, dropped), ""

def general(calls, tasks, models, variant="all", use_name=True):
    """The general procedure. Same outputs as R.sequential: (decisions, info), info = (slot ids, histories, G, J) or a reason."""
    n = len(calls)
    if not calls or not tasks: return [("missing", None, [])] * n, None
    if any(c["result"] is None for c in calls): return [("missing", None, [])] * n, None
    built, why = turns_of(models, variant)
    if built is None: return [("inapplicable", None, [])] * n, why
    slots, hist, _ = built
    if len(hist) != len(tasks): return [("inapplicable", None, [])] * n, "chains!=requests"
    prop = {e[0]: e for m in models for e in m["emitted"]}
    ids = sorted(slots, key=lambda x: (models[slots[x][0]]["start"], x)); pos = {x: k for k, x in enumerate(ids)}
    G = []
    for c in calls:
        row = set()
        for x in ids:
            p, q = slots[x]; e = prop[x]
            if ((not use_name) or e[1].endswith(c["name"])) and e[2] == c["args"] and models[p]["end"] <= c["start"] and c["result"] <= models[q]["start"]: row.add(pos[x])
        G.append(row)
    Jg = []
    for h in hist:
        first, last = models[slots[h[0]][0]], models[slots[h[-1]][1]]
        reply = R.recipients(tasks, h, last["text"])
        Jg.append({t for t, task in enumerate(tasks) if task["t0"] - EPS <= first["start"] and last["end"] <= task["t1"] + EPS and t in reply})
    Gs, Js = R.supported(G, len(ids)), R.supported(Jg, len(tasks))
    if Gs is None or Js is None: return [("inconsistent", None, [])] * n, "no_perfect_matching"
    hist_of = {pos[x]: k for k, h in enumerate(hist) for x in h}
    out = []
    for i in range(n):
        D = sorted({t for s in Gs[i] for t in Js[hist_of[s]]})
        out.append(("assigned", D[0], D) if len(D) == 1 else ("ambiguous", None, D))
    return out, (ids, hist, Gs, Js)

def multi_proposal_consensus(calls, tasks, models, variant="all", use_name=True):
    """Explicit compatibility path: a group without any multi-proposal reply or multi-result return is decided by the unchanged
    historical rule. Otherwise the general procedure. Third value: which path was used."""
    if not has_multi(models):
        dec, info = R.sequential(calls, tasks, models, use_name)
        return dec, info, "historical"
    dec, info = general(calls, tasks, models, variant, use_name)
    return dec, info, "general"

def slot_unique(info, i):
    """True if call i has exactly one supported slot (only meaningful when info is a tuple)."""
    return len(info[2][i]) == 1

def structure(models, variant="all"):
    """Label-free description of a group's model traffic for diagnostics."""
    built, why = turns_of(models, variant)
    return {"exchanges": len(models), "replies_with_proposals": sum(bool(m["emitted"]) for m in models), "replies_with_several_proposals": sum(len(m["emitted"]) > 1 for m in models),
            "max_proposals_in_reply": max([len(m["emitted"]) for m in models] or [0]), "proposals": sum(len(m["emitted"]) for m in models),
            "returns_with_several_results": sum(len(m.get("block") or []) > 1 for m in models), "returned_results": sum(len(m.get("block") or []) for m in models),
            "unparsable_arguments": sum("__unparsable__" in e[2] for m in models for e in m["emitted"] if isinstance(e[2], dict)),
            "replies_not_finished_normally": sum(not set(m.get("finish") or []) & {"tool_calls", "stop"} for m in models),
            "turn_reason": why, "histories": len(built[1]) if built else "", "slots": len(built[0]) if built else "", "dropped_proposals": len(built[2]) if built else ""}
