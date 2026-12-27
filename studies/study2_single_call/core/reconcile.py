"""Control of reading: rebuild the historical Phase 9 counts from the raw captures (development use; not a Phase 10 result)."""
import collections as C, csv, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import ours as O
P9 = O.P9
ref = {(r["unit"], r["flow_id"]): r["true_task_flow_id"] for r in csv.DictReader(open(P9 / "outputs/private_reference.csv"))}
tot = C.defaultdict(C.Counter); diff_rt = 0; n_calls = 0
for d in sorted((P9 / "study/units").glob("E9B-*")):
    app = d.name.split("-")[1]; calls, tasks, models, res = O.predict(d, app)
    leg = [dict(c, result=c["legacy_result"]) for c in calls]
    res["M_legacy_result"] = O.family(leg, tasks, models, "R"); res["T_legacy_result"] = O.family(leg, tasks, models, "T_result")
    diff_rt += sum(c["result"] != c["legacy_result"] for c in calls); n_calls += len(calls)
    prim = "-shared-" in d.name and "-P1-" in d.name
    for m, out in res.items():
        for c, (kind, t, _) in zip(calls, out):
            r = kind if kind != "assigned" else "correct" if tasks[t]["flow"] == ref[d.name, c["flow"]] else "wrong"
            tot[m]["all_" + r] += 1
            if prim: tot[m]["prim_" + r] += 1
print("calls", n_calls, "result time differs from the Phase 9 sensitivity in", diff_rt)
for m in sorted(tot): print(m, dict(sorted(tot[m].items())))
