"""Verifies the planned properties of the Arm B catalogue from catalogue_B.csv and the synthetic tool code (no traffic read). Exit 1 on any violation."""
import csv, collections, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "lib")); import tools7
C = list(csv.DictReader(open(H / "catalogue_B.csv"))); U = collections.defaultdict(list); bad = []
for r in C:
    U[r["unit"]].append(r); assert tools7.catalog("lookup_supplier", r["product"], {}) == f"supplier of {r['product']}: {r['supplier']}"
used = collections.Counter()
for u, rs in U.items():
    h = rs[0]["het_profile"]; ps = [r["product"] for r in rs]; ss = [r["supplier"] for r in rs]; fs = [r["formulation"] for r in rs]
    for p in set(ps): used[p] += 1
    if h == "H1" and not (len(set(ps)) == len(ps) and len(set(ss)) == len(ss) and len(set(fs)) == 1): bad.append(u)
    if h == "H2" and not (len(set(ps)) == len(ps) and len(set(ss)) == 1 and len(set(fs)) == 1): bad.append(u)
    if h == "H3" and not (len(set(ps)) == 1 and len(set(fs)) == len(fs)): bad.append(u)
bad += [p for p, n in used.items() if n != 1]
s2 = {tools7.catalog("search_products", x, {}).split(": ", 1)[1] for x in ("Lab Supplier 1", "Lab Supplier 5")}
print("batches", len(U), "tasks", len(C), "records", len(used), "violations", bad)
print("expected distinct arguments per step: H1 step1 distinct, step2 distinct, step3 EQUAL; H2 step1 distinct, step2 EQUAL, step3 EQUAL; H3 all EQUAL")
print("search_products output independent of the query:", len(s2) == 1, s2, "-> the third step asks the stock of the same product in every profile (property of the Study 6 tool, not changed)")
sys.exit(1 if bad else 0)
