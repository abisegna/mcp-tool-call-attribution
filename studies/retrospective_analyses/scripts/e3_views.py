"""E3: extra evidence as constraints on the same traces. Privileged script (it builds the extra links from the reference); the
resulting candidate sets are what an analyst holding those links would compute.
e3_views.py NAME UNITS_DIR REFERENCE_CSV OUT_DIR [PREFIX]
Links: V2 = tool call -> the model proposal it executes; V1r = client request -> its first model exchange (root of its history);
V5 = request identifier on every event (oracle: everything revealed). Budgets: share of the candidate links revealed
(0, 5, 10, 25, 50, 100 %), uniform random (20 seeds) or targeted at the calls / requests that are ambiguous in V0.
Output: evidence_budget.csv (coverage and false consensus per view, strategy, budget), ambiguity_source.csv."""
import csv, pathlib, random, sys, collections as C
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[1]; sys.path.insert(0, str(X / "study6_validation/lib")); sys.path.insert(0, str(H))
import rules13 as M, enum_e1 as E
BUDGETS = (0, 5, 10, 25, 50, 100); SEEDS = range(20)
def main(name, units, ref, out, prefix=""):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); G = C.defaultdict(dict); strongN = 0
    for r in csv.DictReader(open(ref)):
        if r["reference"] == "strong": G[r["unit"]][r["flow_id"]] = r["true_task_flow_id"]
    groups = []; other = C.Counter()
    for d in sorted(pathlib.Path(units).iterdir()):
        if not d.name.startswith(prefix) or not (d / "raw_B.jsonl").exists(): continue
        app = next(p for p in d.name.split("-") if p in ("V06", "V07", "V08")); calls, tasks, models = M.load13(d, app); g = G[d.name]; strongN += sum(c["flow"] in g for c in calls)
        for cs, ts, ms in M.R.components(calls, tasks, models):
            ns = sum(c["flow"] in g for c in cs); jm = E.joint_maps(cs, ts, ms)
            if not jm: other["calls_in_groups_outside_the_model_or_too_large"] += ns; continue
            slot_ids, hs, maps = jm; want = [g.get(c["flow"]) for c in cs]; tf = [t["flow"] for t in ts]
            true = next((m for m in maps if all(w is None or tf[o] == w for o, w in zip(m[2], want))), None)
            if true is None: other["calls_in_groups_without_reconstruction_equal_to_reference"] += ns; continue
            groups.append((d.name, app, cs, ts, maps, true, want, {x: j for j, h in enumerate(hs) for _, b in h for x in b}, slot_ids))
    def sets(maps, true, fix_calls, fix_hist, n):
        keep = [m for m in maps if all(m[0][i] == true[0][i] for i in fix_calls) and all(m[1][j] == true[1][j] for j in fix_hist)]
        return [sorted({m[2][i] for m in keep}) for i in range(n)]
    base = [sets(maps, true, (), (), len(cs)) for _, _, cs, ts, maps, true, want, _, _ in groups]
    src = C.Counter(); rows = []
    for gi, (u, app, cs, ts, maps, true, want, hist_of, slot_ids) in enumerate(groups):
        n = len(cs); s2 = sets(maps, true, range(n), (), n); s1 = sets(maps, true, (), range(len(ts)), n)
        for i in range(n):
            if want[i] is None or len(base[gi][i]) < 2: continue
            a, b = len(s2[i]) == 1, len(s1[i]) == 1
            src[(app, "resolved by V2 alone and by V1r alone" if a and b else "resolved by V2 alone (call -> proposal)" if a else "resolved by V1r alone (request -> first exchange)" if b else "needs both")] += 1
    with open(out / "ambiguity_source.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["dataset", "app", "source", "ambiguous_calls"]); [w.writerow([name, a, s, v]) for (a, s), v in sorted(src.items())]
    def evaluate(view, strategy, budget, seed):
        rnd = random.Random(f"17094-{name}-{view}-{strategy}-{budget}-{seed}"); uniq = wrong = revealed = total = 0
        for gi, (u, app, cs, ts, maps, true, want, hist_of, slot_ids) in enumerate(groups):
            n = len(cs); nh = len(ts); ci = list(range(n)); hi = list(range(nh))
            if view == "V5": fc, fh = (ci, hi) if budget == 100 else ([], [])
            else:
                amb_c = [i for i in ci if len(base[gi][i]) > 1]; amb_h = sorted({hist_of[slot_ids[true[0][i]]] for i in amb_c})
                def pick(items, amb):
                    k = round(len(items) * budget / 100)
                    if strategy == "random": return rnd.sample(items, k)
                    rest = [x for x in items if x not in amb]; rnd.shuffle(amb); rnd.shuffle(rest); return (amb + rest)[:k]
                fc = pick(ci, list(amb_c)) if view in ("V2", "V2+V1r") else []; fh = pick(hi, list(amb_h)) if view in ("V1r", "V2+V1r") else []
            revealed += len(fc) + len(fh); total += (n if view in ("V2", "V2+V1r", "V5") else 0) + (nh if view in ("V1r", "V2+V1r", "V5") else 0)
            S = sets(maps, true, fc, fh, n)
            for i in range(n):
                if want[i] is None: continue
                if len(S[i]) == 1: uniq += 1; wrong += ts[S[i][0]]["flow"] != want[i]
        return uniq, wrong, revealed, total
    for view in ("V2", "V1r", "V2+V1r"):
        for strategy in ("random", "targeted"):
            for b in BUDGETS:
                res = [evaluate(view, strategy, b, s) for s in (SEEDS if 0 < b < 100 else [0])]; u = [r[0] for r in res]
                rows.append({"dataset": name, "view": view, "strategy": strategy, "budget_pct": b, "N": strongN, "unique_origin_mean": round(sum(u) / len(u), 1), "unique_origin_min": min(u), "unique_origin_max": max(u),
                             "coverage_pct_mean": round(100 * sum(u) / len(u) / strongN, 1), "false_consensus_max": max(r[1] for r in res), "links_revealed_mean": round(sum(r[2] for r in res) / len(res), 1), "candidate_links": res[0][3], "seeds": len(res)})
    u, wv, rv, tv = evaluate("V5", "all", 100, 0); rows.append({"dataset": name, "view": "V5 (oracle)", "strategy": "all", "budget_pct": 100, "N": strongN, "unique_origin_mean": u, "unique_origin_min": u, "unique_origin_max": u, "coverage_pct_mean": round(100 * u / strongN, 1), "false_consensus_max": wv, "links_revealed_mean": rv, "candidate_links": tv, "seeds": 1})
    with open(out / "evidence_budget.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(name, "N", strongN, "groups analysed", len(groups), dict(other)); print(" ambiguity source", dict(C.Counter({k[1]: 0 for k in src}) + C.Counter({s: sum(v for (a, s2), v in src.items() if s2 == s) for (_, s) in src})))
    for r in rows:
        if r["strategy"] in ("targeted", "all") or r["budget_pct"] in (0, 100): print(f'  {r["view"]:12} {r["strategy"]:9} {r["budget_pct"]:3}%  unique {r["unique_origin_mean"]:7} cov {r["coverage_pct_mean"]:5}  FC {r["false_consensus_max"]}  links {r["links_revealed_mean"]}/{r["candidate_links"]}')
if __name__ == "__main__": main(*sys.argv[1:6])
