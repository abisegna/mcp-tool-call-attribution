"""POST HOC sensitivity, written after the 10B results were seen. Frozen code and frozen predictions are not modified.
(1) TraceWeaver: the authors' scorer returns a bare 0 for an all-skip assignment while its caller unpacks two values; return (0, sub_scores).
(2) CrossTrace: Eq. (2) (difference of averages) is evaluated inside each batch and averaged with ingress-count weights, instead of once over
    all batches of an application (meaningless when layers have unequal counts). Identical to the frozen rule when counts are equal in every batch.
baselines_posthoc.py PRED_DIR OUT_DIR"""
import collections, hashlib, json, pathlib, shutil, sys, csv
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(H / "core"))
import numpy as np
import ast, tw_adapter as TA, crosstrace as CT
# projection function and column list taken verbatim from the frozen predict.py (importing it would need packages absent in venv_tw)
_src = ast.parse((H / "core/predict.py").read_text()); P = type("P", (), {})
_ns = {}
exec(compile(ast.Module([n for n in _src.body if (isinstance(n, ast.FunctionDef) and n.name == "baseline_rows") or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FIELDS")], []), "predict", "exec"), _ns)
P.baseline_rows, P.FIELDS = _ns["baseline_rows"], _ns["FIELDS"]

def main(pred, out):
    pred, out = pathlib.Path(pred), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    ev = json.loads((pred / "events.json").read_text()); key = json.loads((pred / "private_key.json").read_text())
    batch_of = {e["id"]: b["batch"] for b in ev for e in b["events"]}
    orig = TA.TW.ScoreAssignmentAsPerInvocationGraph
    def fixed(self, assignment, graph, out_eps, sub_scores, normalized=False):
        if self.AllSkip2(assignment): return 0, sub_scores
        return orig(self, assignment, graph, out_eps, sub_scores, normalized)
    TA.TW.ScoreAssignmentAsPerInvocationGraph = fixed
    frozen_means = CT.means
    def per_batch(ing, layers, roles):
        if roles == "pool": return frozen_means(ing, layers, roles)
        res, w = [], []
        for b in sorted({batch_of[i[0]] for i in ing}):
            I = [i for i in ing if batch_of[i[0]] == b]; L = [[e for e in l if batch_of[e[0]] == b] for l in layers]
            if all(L): res.append(frozen_means(I, L, roles)); w.append(len(I))
        return [float(x) for x in np.average(np.array(res), axis=0, weights=w)] if res else None
    CT.means = per_batch
    tw, ct = {}, {}
    for pool in sorted({b["app"] for b in ev}):
        e = [x for b in ev if b["app"] == pool for x in b["events"]]
        for mod, store in ((TA, tw), (CT, ct)):
            for v in mod.VARIANTS:
                try: store[f"{pool}|{v}"] = mod.run(e, v)
                except Exception as ex: store[f"{pool}|{v}"] = {"error": f"{type(ex).__name__}: {ex}"}
    (out / "tw_raw.json").write_text(json.dumps(tw)); (out / "ct_raw.json").write_text(json.dumps(ct))
    base = P.baseline_rows(ev, key, tw, ct)
    ours = [r for r in csv.DictReader(open(pred / "predictions.csv")) if not r["method"].startswith(("tw_", "ct_"))]
    rows = sorted(ours + base, key=lambda r: (r["batch"], r["method"], r["call_flow"]))
    with open(out / "predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=P.FIELDS); w.writeheader(); w.writerows(rows)
    shutil.copy(pred / "private_map.json", out / "private_map.json")
    # how many baseline decisions differ from the frozen ones
    frz = {(r["batch"], r["method"], r["call_flow"]): (r["decision"], r["task_flow"]) for r in csv.DictReader(open(pred / "predictions.csv"))}
    ch = collections.Counter(r["method"] for r in base if frz[r["batch"], r["method"], r["call_flow"]] != (r["decision"], r["task_flow"]))
    print("changed decisions per method:", dict(sorted(ch.items())))
    print(hashlib.sha256((out / "predictions.csv").read_bytes()).hexdigest(), "predictions.csv")

if __name__ == "__main__":
    main(*sys.argv[1:3])
