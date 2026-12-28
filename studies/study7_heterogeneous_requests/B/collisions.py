"""Arm B. Actual collisions of the captured tool calls, per batch and per step (tool), from raw_B only plus, when the scored call table is given,
the reference owner of each call. A call "collides" when another call of the same batch has the same server port, tool name and arguments.
"across requests" (needs calls.csv): the colliding call belongs, by the strong reference, to a different request.
collisions.py UNITS_DIR MANIFEST CATALOGUE OUT_CSV [CALLS_CSV]"""
import csv, json, pathlib, sys, collections
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "lib")); import rules as R
units, man, cat, out = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
owner = {}
if len(sys.argv) > 5:
    for r in csv.DictReader(open(sys.argv[5])):
        if r["reference"].startswith("strong"): owner[r["unit"], r["call_flow"]] = r["true_task_flow"]
prof = collections.defaultdict(lambda: "none", {r["unit"]: r["het_profile"] for r in csv.DictReader(open(cat))} if cat != "-" else {}); STEP = {"lookup_supplier": 1, "search_products": 2, "lookup_product": 3}
rows = []
for m in csv.DictReader(open(man)):
    d = units / m["unit"]
    if not (d / "raw_B.jsonl").exists(): continue
    calls, _, _ = R.load(d, m["app"]); key = lambda c: (c["port"], c["name"], json.dumps(c["args"], sort_keys=True))
    G = collections.defaultdict(list)
    for c in calls: G[key(c)].append(c)
    for step in (1, 2, 3, 0):
        st = lambda c: next((v for k, v in STEP.items() if c["name"].endswith(k)), 0); cs = [c for c in calls if st(c) == step]
        if not cs and step != 1: continue
        same = [c for c in cs if len(G[key(c)]) > 1]
        cross = [c for c in cs if (m["unit"], c["flow"]) in owner and any((m["unit"], o["flow"]) in owner and owner[m["unit"], o["flow"]] != owner[m["unit"], c["flow"]] for o in G[key(c)] if o is not c)]
        rows.append(dict(unit=m["unit"], app=m["app"], het_profile=prof[m["unit"]], tasks=m["tasks"], steps=m["steps"], step=step or "other", calls=len(cs), distinct_keys=len({key(c) for c in cs}),
                         calls_colliding=len(same), calls_colliding_across_requests=len(cross) if owner else "NA", calls_with_owner=sum((m["unit"], c["flow"]) in owner for c in cs) if owner else "NA"))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
T = collections.defaultdict(lambda: [0, 0, 0])
for r in rows:
    t = T[r["het_profile"], r["step"]]; t[0] += r["calls"]; t[1] += r["calls_colliding"]; t[2] += r["calls_colliding_across_requests"] if owner else 0
for k in sorted(T, key=str): print(k, "calls", T[k][0], "colliding", T[k][1], "across requests", T[k][2] if owner else "NA")
