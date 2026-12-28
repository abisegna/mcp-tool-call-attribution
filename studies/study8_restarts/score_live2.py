"""Scoring of the live fault units. score_live2.py BASE_DIR  (reads observed/sets.csv after its seal, private_reference.csv, fault logs)."""
import csv, hashlib, json, pathlib, random, sys, collections as C
B = pathlib.Path(sys.argv[1]); out = B / "results"; out.mkdir(exist_ok=True)
assert hashlib.sha256((B / "observed/sets.csv").read_bytes()).hexdigest() == (B / "observed/SEALED.txt").read_text().split()[0]
S = [r for r in csv.DictReader(open(B / "observed/sets.csv")) if r["mode"] == "impl_strict"]; G = {(r["unit"], r["flow_id"]): r for r in csv.DictReader(open(B / "private_reference.csv"))}
M = {r["unit"]: r for r in csv.DictReader(open(B / "manifest_live.csv"))}; units = sorted(p.name for p in (B / "done_units").iterdir()); U = {}
for u in units:
    j = json.load(open(B / "done_units" / u / "unit.json")); fl = B / "done_units" / u / "fault_log.json"; f = json.load(open(fl)) if fl.exists() else {}
    U[u] = {"unit": u, "app": M[u]["app"], "fault": M[u]["kind"], "requests": M[u]["tasks"], "status": j.get("status"), "client_errors": sum(t.get("status") != "ok" for t in j.get("tasks_private", [])),
            "fault_injected": M[u]["kind"] == "none" or ("t_kill" in f and "error" not in f), "calls": 0, "ref_strong": 0, "ref_other": 0, "correct": 0, "false_consensus": 0, "withheld": 0, "unique_on_unscored": 0, "classes": C.Counter()}
for r in S:
    a = U[r["unit"]]; g = G.get((r["unit"], r["call_flow"]), {"reference": "none"}); a["calls"] += 1
    if g["reference"] != "strong": a["ref_other"] += 1; a["unique_on_unscored"] += r["class"] == "unique"; continue
    a["ref_strong"] += 1
    if r["class"] == "unique": a["correct" if r["candidates"] == g["true_task_flow_id"] else "false_consensus"] += 1
    else: a["withheld"] += 1; a["classes"][r["class"] + (f'({r["reason"]})' if r["reason"] else "")] += 1
rows = [{**{k: v for k, v in a.items() if k != "classes"}, "withheld_by_class": "; ".join(f"{k} {v}" for k, v in sorted(a["classes"].items()))} for a in U.values()]
with open(out / "per_unit.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
rnd = random.Random(18091)
def summarise(key, label):
    res = []
    for k in sorted({key(a) for a in U.values()}):
        A = [a for a in U.values() if key(a) == k]; n = sum(a["ref_strong"] for a in A); c = sum(a["correct"] for a in A); fc = sum(a["false_consensus"] for a in A); b = sum(1 for a in A if a["ref_strong"] > 0)
        cl = C.Counter()
        for a in A: cl.update(a["classes"])
        boots = []
        for _ in range(10000):
            d = [rnd.choice(A) for _ in A]; t = sum(x["ref_strong"] for x in d)
            if t: boots.append(100 * sum(x["correct"] + x["false_consensus"] for x in d) / t)
        boots.sort()
        res.append({"by": label, "level": k if isinstance(k, str) else " / ".join(k), "batches": len(A), "fault_not_injected": sum(not a["fault_injected"] for a in A), "batches_with_client_error": sum(a["client_errors"] > 0 for a in A), "batches_silent_to_clients": sum(a["client_errors"] == 0 for a in A),
                    "scored_calls": n, "unscored_calls": sum(a["ref_other"] for a in A), "correct": c, "false_consensus": fc, "withheld": n - c - fc, "coverage_pct": "NA" if not n else round(100 * (c + fc) / n, 1),
                    "coverage_lo": "NA" if not boots else round(boots[int(.025 * len(boots))], 1), "coverage_hi": "NA" if not boots else round(boots[int(.975 * len(boots)) - 1], 1), "batches_with_scored_calls": b, "batches_with_false_consensus": sum(a["false_consensus"] > 0 for a in A),
                    "upper95_batch_with_false_consensus_pct": round(100 * (1 - 0.05 ** (1 / b)), 1) if b and not fc else "NA", "unique_on_unscored_calls": sum(a["unique_on_unscored"] for a in A), "withheld_by_class": "; ".join(f"{x} {v}" for x, v in cl.most_common())})
    return res
T = summarise(lambda a: "all faults" if a["fault"] != "none" else "control", "condition") + summarise(lambda a: a["fault"], "fault") + summarise(lambda a: (a["fault"], a["app"]), "fault x application") + summarise(lambda a: (a["fault"], a["requests"]), "fault x requests")
with open(out / "summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(T[0])); w.writeheader(); w.writerows(T)
print("units", len(units))
for r in T:
    if r["by"] in ("condition", "fault"): print(f'{r["level"]:20} batches {r["batches"]:3} silent {r["batches_silent_to_clients"]:3} scored {r["scored_calls"]:4} correct {r["correct"]:4} FC {r["false_consensus"]} withheld {r["withheld"]:4} cov {r["coverage_pct"]} [{r["coverage_lo"]}, {r["coverage_hi"]}] bound {r["upper95_batch_with_false_consensus_pct"]}')
