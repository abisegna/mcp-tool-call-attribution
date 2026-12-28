"""E2, post hoc family C3e: coherent loss built by the fault controller with the reference (the methods stay blind).
For every ordered pair (A, B) of requests of a batch: the client record of A is removed and so are all B-side events of B (its model
exchanges and its tool calls). The observation then has as many histories as requests, while A's calls have no visible owner.
Variants: e1 = as above; e2 = B's tool calls are kept (only its model exchanges vanish); e3 = only A's client record and B's exchanges
of the LAST turn (the answer) vanish. e2_coherent.py NAME UNITS_DIR REFERENCE_CSV OUT_DIR [PREFIX]
The view construction reads the reference; decide() never does. Output: coherent_cases.csv, coherent_summary.csv."""
import csv, pathlib, sys, collections as C
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib")); sys.path.insert(0, str(H))
import rules13 as M, enum_e1 as E, e2_censor as Z
def owners(calls, tasks, models, g):
    """true owner of every model exchange, via the admissible reconstruction that agrees with the reference on every call; None if not available."""
    jm = E.joint_maps(calls, tasks, models)
    if not jm: return None
    slot_ids, hs, maps = jm; want = [g.get(c["flow"]) for c in calls]
    if any(w is None for w in want): return None
    T, _ = E.build_turns(models); follow = T[1]
    for a, b, own in maps:
        if [tasks[o]["flow"] for o in own] == want:
            ex = {}
            for j, h in enumerate(hs):
                for p, _ in h: ex[models[p]["flow"]] = tasks[b[j]]["flow"]
                ex[models[follow[h[-1][0]]]["flow"]] = tasks[b[j]]["flow"]
            return ex
    return None
def main(name, units, ref, out, prefix=""):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); G = C.defaultdict(dict)
    for r in csv.DictReader(open(ref)):
        if r["reference"] == "strong": G[r["unit"]][r["flow_id"]] = r["true_task_flow_id"]
    rows = []; skipped = 0
    for d in sorted(pathlib.Path(units).iterdir()):
        if not d.name.startswith(prefix) or not (d / "raw_B.jsonl").exists(): continue
        app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08")); calls, tasks, models = M.load13(d, app); g = G[d.name]
        ex = owners(calls, tasks, models, g) if len(M.R.components(calls, tasks, models)) == 1 else None
        if ex is None: skipped += 1; continue
        last = {}
        for m in models:
            if m["flow"] in ex and not m["emitted"]: last[ex[m["flow"]]] = m["flow"]
        for A in tasks:
            for B in tasks:
                if A is B: continue
                bm = [("model", m["flow"]) for m in models if ex.get(m["flow"]) == B["flow"]]; bc = [("call", c["flow"]) for c in calls if g[c["flow"]] == B["flow"]]
                for var, rem in (("e1_history_and_calls", bm + bc), ("e2_history_only", bm), ("e3_answer_exchange_only", [("model", last[B["flow"]])] if B["flow"] in last else None)):
                    if rem is None: continue
                    cs, ts, ms = Z.apply(calls, tasks, models, [("request", A["flow"])] + rem); dec = Z.decide(cs, ts, ms) if cs and ts else {}
                    for meth in ("strict", "strict_guard", "sequential", "rank_threshold", "rank_forced"):
                        k = C.Counter()
                        for c in cs:
                            cls, task, cand, why = dec[c["flow"]][meth]; mine = g[c["flow"]] == A["flow"]
                            if cls == "assigned": k["correct" if task == g[c["flow"]] else ("false_consensus_origin_unobserved" if mine else "false_consensus_origin_observed")] += 1
                            else: k["abstain_" + cls] += 1
                        rows.append({"dataset": name, "unit": d.name, "app": app, "requests": len(tasks), "variant": var, "method": meth, "calls_in_view": len(cs), "calls_of_unobserved_request": sum(g[c["flow"]] == A["flow"] for c in cs), **k})
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out / "coherent_cases.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, restval=0); w.writeheader(); w.writerows(rows)
    S = C.defaultdict(C.Counter)
    for r in rows:
        a = S[(r["variant"], r["method"])]; a["views"] += 1; a["batches"] = 0
        for k, v in r.items():
            if isinstance(v, int) and k not in ("requests",): a[k] += v
        fc = r.get("false_consensus_origin_unobserved", 0) + r.get("false_consensus_origin_observed", 0); a["views_with_false_consensus"] += fc > 0
    nb = {(v, m): len({r["unit"] for r in rows if r["variant"] == v and r["method"] == m and (r.get("false_consensus_origin_unobserved", 0) + r.get("false_consensus_origin_observed", 0)) > 0}) for v, m in S}
    srows = [{"dataset": name, "variant": v, "method": m, **dict(a), "batches": len({r["unit"] for r in rows}), "batches_with_false_consensus": nb[(v, m)]} for (v, m), a in sorted(S.items())]
    keys = list(dict.fromkeys(k for r in srows for k in r))
    with open(out / "coherent_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, restval=0); w.writeheader(); w.writerows(srows)
    print(name, "batches used", len({r["unit"] for r in rows}), "skipped (no reconstruction equal to the reference, or several groups)", skipped)
    for r in srows: print(f'  {r["variant"]:26} {r["method"]:15} views {r["views"]:4} calls {r["calls_in_view"]:5} correct {r.get("correct",0):5} FC(owner unobserved) {r.get("false_consensus_origin_unobserved",0):4} FC(owner observed) {r.get("false_consensus_origin_observed",0):4} views with FC {r["views_with_false_consensus"]:4} batches with FC {r["batches_with_false_consensus"]}')
if __name__ == "__main__": main(*sys.argv[1:6])
