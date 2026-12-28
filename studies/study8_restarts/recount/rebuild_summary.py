"""Reproduce the confirmatory summary from the anonymous batch counts."""
import collections as C
import csv, pathlib, random, sys
H = pathlib.Path(__file__).resolve().parents[1]
out = pathlib.Path(sys.argv[1])
U = {}
with (H/"results/per_unit.csv").open(newline="") as src:
    for row in csv.DictReader(src):
        for k in ("ref_strong", "ref_other", "correct", "false_consensus", "client_errors", "unique_on_unscored"):
            row[k] = int(row[k])
        row["fault_injected"] = row["fault_injected"] == "True"
        counts = row.pop("withheld_by_class").split("; ")
        row["classes"] = C.Counter({name: int(n) for name, n in (s.rsplit(" ", 1) for s in counts if s)})
        U[row["unit"]] = row
units = list(U)
# Same bootstrap and strata as score_live2.py.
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
