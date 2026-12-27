"""Run the AUTHORS' TraceWeaver code (MaxScoreBatchSubsetWithSkips) on neutral events. Format adapter only, except variant 'pool'.
tw_adapter.py EVENTS OUT_JSON   (run with venv_tw)"""
import contextlib, io, json, pathlib, random, sys, time
import numpy as np
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent
SRC = H.parents[1] / "phase10/sources/tw/repo/src/trace_reconstructor/ports/python"; sys.path.insert(0, str(SRC))
import networkx as nx
from spans import Span
from algorithms.traceweaver_v3 import TraceWeaverV3

class S(Span):
    def __init__(self, sid, start, end, kind, ep):
        super().__init__("t" + sid, sid, start, end - start, ep, [], ep, kind, []); self.fixed_ep = ep
    def GetParentProcess(self, *a): return self.fixed_ep
    def GetChildProcess(self, *a): return self.fixed_ep

class TW(TraceWeaverV3):
    """Records the scored candidates handed to the joint selection (no change of behaviour)."""
    log = None
    def GetAssignmentsMIS(self, top):
        chosen = super().GetAssignmentsMIS(top)
        for cands, ch in zip(top, chosen):
            if cands:
                ingress = cands[0][1][0].sid
                self.log[ingress] = {"cands": [(float(s), [x.sid for x in a[1:]]) for s, a in cands], "chosen": [x.sid for x in ch[1:]] if ch else []}
        return chosen

# fix carried into the frozen adapter (Phase 10, deviation 5b): the authors' scorer returns a bare 0 for an all-skip assignment
_orig = TW.ScoreAssignmentAsPerInvocationGraph
def _fixed(self, assignment, graph, out_eps, sub_scores, normalized=False):
    if self.AllSkip2(assignment): return 0, sub_scores
    return _orig(self, assignment, graph, out_eps, sub_scores, normalized)
TW.ScoreAssignmentAsPerInvocationGraph = _fixed

class TWPool(TW):
    """ADAPTATION: the two model roles draw from one pool of model spans; a span may serve only once across roles."""
    def AssignmentIntersect(self, a1, a2):
        return bool({s.GetId() for s in a1} & {s.GetId() for s in a2})

# variant -> (mcp end field, roles)
VARIANTS = {"tw_mcp_end": ("end", "mcp"), "tw_mcp_res": ("result", "mcp"), "tw_role_end": ("end", "role"), "tw_role_res": ("result", "role"),
            "tw_pool_end": ("end", "pool"), "tw_pool_res": ("result", "pool")}

def build(events, end_field, roles):
    ing, out, graph = [], {}, nx.DiGraph()
    for e in events:
        if e["kind"] == "ingress": ing.append(S(e["id"], e["start"], e["end"], "server", "ingress"))
    graph.add_node("mcp"); out["mcp"] = [S(e["id"], e["start"], e[end_field], "client", "mcp") for e in events if e["kind"] == "mcp" and e[end_field] is not None]
    if roles != "mcp":
        graph.add_edge("model_first", "mcp"); graph.add_edge("mcp", "model_final")
        for name, after in (("model_first", False), ("model_final", True)):
            out[name] = [S(e["id"], e["start"], e["end"], "client", name) for e in events
                         if e["kind"] == "model" and e["end"] is not None and (roles == "pool" or e["after_tool"] == after)]
    ing.sort(key=lambda s: (s.start_mus, s.start_mus + s.duration_mus))
    for v in out.values(): v.sort(key=lambda s: (s.start_mus, s.start_mus + s.duration_mus))
    return ing, out, graph

def run(events, variant):
    end_field, roles = VARIANTS[variant]; ing, out, graph = build(events, end_field, roles)
    random.seed(0); np.random.seed(0)                                        # the artifact fits GMMs without a fixed state
    cls = TWPool if roles == "pool" else TW
    tw = cls({s.GetId(): s for s in ing + [x for v in out.values() for x in v]}, {}); tw.log = {}
    truth = {ep: {s.GetId(): ("NA", "NA") for s in ing} for ep in out}          # dummy: the code needs the keys, no label is given
    t = time.time(); sink = io.StringIO()
    with contextlib.redirect_stdout(sink):
        res = tw.FindAssignments("MaxScoreBatchSubsetWithSkips", "app", {"ingress": ing}, out, False, [], truth, graph)
    assign = {}
    for s in ing:
        v = res[0].get("mcp", {}).get(s.GetId())
        v = v if not isinstance(v, list) else (v[0] if len(v) == 1 else None)
        if v and v[0] != "None" and v[1] != "NA": assign[s.sid] = v[1]
    return {"ingress_to_mcp": assign, "candidates": {k: v for k, v in tw.log.items()}, "out_order": list(nx.topological_sort(graph)), "seconds": round(time.time() - t, 3)}

if __name__ == "__main__":
    data = json.loads(pathlib.Path(sys.argv[1]).read_text()); out = {}
    for app in sorted({b["app"] for b in data}):
        ev = [e for b in data if b["app"] == app for e in b["events"]]
        for v in VARIANTS:
            try: out[f"{app}|{v}"] = run(ev, v)
            except Exception as e:
                import traceback; out[f"{app}|{v}"] = {"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-900:]}
            r = out[f"{app}|{v}"]; print(app, v, r.get("error") or f"assigned {len(r['ingress_to_mcp'])} in {r['seconds']} s", flush=True)
    pathlib.Path(sys.argv[2]).write_text(json.dumps(out))
