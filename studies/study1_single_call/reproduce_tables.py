#!/usr/bin/env python
"""Rebuild the aggregated tables from the elementary CSVs only (no traffic, no private reference, no models, no Docker) and compare
them with the delivered ones. reproduce_tables.py [OUT_DIR]   Exit status 0 = every table is identical."""
import collections as C, csv, hashlib, io, pathlib, random, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H / "supplement_offline_attribution")]
import score9 as S, score_supp as X
O = H / "outputs"; out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else H / "rebuilt"); out.mkdir(parents=True, exist_ok=True)
R = lambda p: list(csv.DictReader(open(p)))

long = R(O / "scores/e9a_evidence_by_deadline.csv")
matrix = []
for key in sorted({(r["app"], r["signal"], r["deadline"], r["view"]) for r in long}):
    g = [r for r in long if (r["app"], r["signal"], r["deadline"], r["view"]) == key]
    n = C.Counter((r["effect"], r["verdict"]) for r in g); defined = sum(r["verdict"] != "UNKNOWN" for r in g); right = sum(int(r["correct"]) for r in g)
    matrix.append({**dict(zip(("app", "signal", "deadline", "view"), key)), "operations": len(g),
                   **{f"effect{e}_{v}": n[(e, v)] for e in ("1", "0") for v in ("COMMITTED", "FINAL_NO_EFFECT", "UNKNOWN")},
                   "correct_over_total": f"{right}/{len(g)}", "defined_over_total": f"{defined}/{len(g)}", "correct_over_defined": f"{right}/{defined}" if defined else "NA",
                   "false_positive": n[("0", "COMMITTED")], "dangerous_false_negative": n[("1", "FINAL_NO_EFFECT")]})
S.write(out / "e9a_matrix.csv", matrix)

calls = R(O / "scores/e9b_calls.csv")
for r in calls: r["one_call_per_task"] = int(r["one_call_per_task"]); r["n"] = int(r["n"])
summary, primary = [], []
for profile, conv in (("P1", "shared"), ("P1", "separate"), ("P2", "shared"), ("P2", "separate")):
    for app in ("pooled", "V06", "V07", "V08"):
        base = [r for r in calls if r["profile"] == profile and r["conversation"] == conv and (app == "pooled" or r["app"] == app)]
        for subset in ("all", "one_call_per_task", "strong_reference_only"):
            g = [r for r in base if subset == "all" or (subset == "one_call_per_task" and r["one_call_per_task"]) or (subset == "strong_reference_only" and r["reference"] == "strong")]
            if not g: continue
            for m in ("window_args", "content_only", "full", "no_app_rules"):
                summary.append({"profile": profile, "conversation": conv, "app": app, "subset": subset, "method": m, **S.tally([r for r in g if r["method"] == m])})
        if base: primary.append({"analysis": "PRIMARY" if (profile, conv) == ("P1", "shared") else "secondary", "profile": profile, "conversation": conv, "app": app, **S.difference(base)})
S.write(out / "e9b_summary.csv", summary); S.write(out / "e9b_primary.csv", primary)

oc = R(O / "elementary/method_outcomes.csv")
res = {(r["unit"], r["call"], r["method"]): r["result"] for r in oc}
refs = [r for r in oc if r["method"] == "H"]
metrics, deltas = [], []
for scope, group, keep in X.scopes(refs):
    g = [r for r in refs if keep(r) and r["result"] != "no_reference"]
    if not g: continue
    N = len(g); units = C.defaultdict(list)
    for r in g: units[r["unit"]].append(r)
    for m in X.METHODS:
        by = [[res[u, r["call"], m] for r in rs] for u, rs in units.items()]
        n = C.Counter(x for v in by for x in v); c, e = n["correct"], n["wrong"]
        metrics.append({"scope": scope, "group": group, "method": m, "N": N, "correct": c, "wrong": e,
                        **{f"unassigned_{k}": n[k] for k in ("ambiguous", "incoherent", "abstain", "one_to_one_violated", "missing")},
                        "correct_over_N": f"{c}/{N}", "coverage": f"{c + e}/{N}", "precision": f"{c}/{c + e}" if c + e else "NA",
                        "batches": len(by), "batches_all_correct": sum(all(x == "correct" for x in v) for v in by), "batches_with_wrong": sum("wrong" in v for v in by)})
    cells = C.defaultdict(list)
    for u in sorted(units):
        r = units[u][0]; cells[r["app"], r["conversation"], r["n"], r["profile"]].append(u)
    for name, (a, b) in X.NEST.items():
        diff = {u: sum((res[u, r["call"], a] == "correct") - (res[u, r["call"], b] == "correct") for r in rs) for u, rs in units.items()}
        rnd = random.Random(9)
        boot = sorted(100 * sum(diff[u] for u in s) / sum(len(units[u]) for u in s) for s in ([rnd.choice(v) for v in cells.values() for _ in v] for _ in range(10000)))
        pair = [(res[r["unit"], r["call"], a], res[r["unit"], r["call"], b]) for r in g]
        deltas.append({"scope": scope, "group": group, "comparison": name, "N": N, "delta_correct": sum(diff.values()), "delta_points": round(100 * sum(diff.values()) / N, 2),
                       "boot_2.5": round(boot[249], 2), "boot_97.5": round(boot[9749], 2),
                       "recovered": sum(x == "correct" and y != "correct" for x, y in pair), "lost_correct": sum(x != "correct" and y == "correct" for x, y in pair),
                       "new_wrong": sum(x == "wrong" and y != "wrong" for x, y in pair), "avoided_wrong": sum(x != "wrong" and y == "wrong" for x, y in pair)})
X.write(out / "metrics.csv", metrics); X.write(out / "paired_deltas.csv", deltas)

ok = True
for name, ref in (("e9a_matrix.csv", "scores"), ("e9b_summary.csv", "scores"), ("e9b_primary.csv", "scores"), ("metrics.csv", "supp_scores"), ("paired_deltas.csv", "supp_scores")):
    a, b = (out / name).read_bytes(), (O / ref / name).read_bytes(); same = a == b; ok &= same
    print(f"{'identical' if same else 'DIFFERENT'}  {name}  {hashlib.sha256(a).hexdigest()}")
sys.exit(0 if ok else 1)
