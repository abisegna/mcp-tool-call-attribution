"""Study 6 sensitivity recount. Usage: timing_score.py PRED_DIR CALLS_CSV OUT_DIR.

Use the unique event key shared by both released files. The sealed batch
identifier suffices for counting batches. No private name map is needed.
"""
import csv, pathlib, sys, collections as C

pred, ref, out = map(pathlib.Path, sys.argv[1:4])

def rd(file):
    with file.open(newline="") as stream:
        return list(csv.DictReader(stream))

scores = rd(ref)
score = {r["call_flow"]: r for r in scores}
assert len(score) == len(scores) and all(score)
G, D, app = {}, {}, {}
for r in rd(pred / "predictions_timing.csv"):
    row = score[r["call_flow"]]
    assert row["app"] == r["app"]
    if row["reference"] != "strong":
        continue
    k = (r["batch"], r["call_flow"])
    condition = (r["method"], int(r["tolerance_ms"]), r["variant"])
    assert (condition, k) not in D
    G[k] = row["true_task_flow"]
    app[k] = row["app"]
    D[condition, k] = r
conds = sorted({c for c, _ in D})
calls = sorted(G)
assert len(calls) == sum(r["reference"] == "strong" for r in scores) == 469
assert len(D) == len(conds) * len(calls)

def cls(c, k):
    r = D[c, k]; return ("correct" if r["task_flow"] == G[k] else "wrong") if r["decision"] == "assigned" else r["decision"]
sens, byapp = [], []
for c in conds:
    for a in ("all", "V06", "V07", "V08"):
        ks = [k for k in calls if a == "all" or app[k] == a]; n = len(ks); t = C.Counter(cls(c, k) for k in ks); dec = t["correct"] + t["wrong"]
        row = dict(rule=c[0], tolerance_ms=c[1], variant=c[2], application=a, N=n, correct=t["correct"], wrong=t["wrong"], ambiguous=t["ambiguous"], inapplicable=t["inapplicable"], missing=t["missing"], inconsistent=t["inconsistent"],
                   other=sum(v for x, v in t.items() if x not in ("correct", "wrong", "ambiguous", "inapplicable", "missing", "inconsistent")), coverage_pct=round(100 * dec / n, 1) if n else "n.d.", risk_pct=round(100 * t["wrong"] / dec, 1) if dec else "n.d.",
                   batches_with_decision=len({k[0] for k in ks if cls(c, k) in ("correct", "wrong")}))
        (sens if a == "all" else byapp).append(row)
A = lambda c: {k for k in calls if D[c, k]["decision"] == "assigned"}; own = lambda c, k: D[c, k]["task_flow"]
def overlap(c1, c2, label):
    a, b = A(c1), A(c2); both = a & b; same = sum(own(c1, k) == own(c2, k) for k in both)
    return dict(comparison=label, first=f"{c1[0]} {c1[1]} ms ({c1[2]})", second=f"{c2[0]} {c2[1]} ms ({c2[2]})", N=len(calls), assigned_first=len(a), assigned_second=len(b), both_same_request=same, both_different_request=len(both) - same,
                only_first=len(a - b), only_second=len(b - a), neither=len(calls) - len(a | b), jaccard=round(len(both) / len(a | b), 4) if a | b else "n.d.", identical_sets=a == b and same == len(both))
S = lambda t, v="full": ("strict", t, v); Q = lambda t, v="full": ("sequential", t, v)
ov = [overlap(S(200), Q(50), "1 strict 200 ms vs sequential 50 ms"), overlap(S(200), S(50), "2 strict 200 ms vs strict 50 ms"), overlap(S(100), S(50), "3 strict 100 ms vs strict 50 ms"), overlap(S(500), S(50), "4 strict 500 ms vs strict 50 ms"),
      overlap(S(200), Q(200), "strict 200 ms vs sequential 200 ms"), overlap(S(500), Q(500), "strict 500 ms vs sequential 500 ms"), overlap(S(100), Q(100), "strict 100 ms vs sequential 100 ms"), overlap(Q(200), Q(50), "sequential 200 ms vs sequential 50 ms"),
      overlap(S(200, "groups"), S(50), "strict 200 ms groups-only vs strict 50 ms"), overlap(S(200, "windows"), S(50), "strict 200 ms windows-only vs strict 50 ms")]
s50, q50 = A(S(50)), A(Q(50)); extra = s50 - q50; GR = rd(pred / "groups_timing.csv"); mech = []
for t in (50, 100, 200, 500):
    for v in ("full", "groups", "windows"):
        if (S(t, v), calls[0]) not in D: continue
        a = A(S(t, v)); g = [r for r in GR if int(r["tolerance_ms"]) == t and r["variant"] == v]; ncand = lambda k, c: len([x for x in D[c, k]["candidates"].split("|") if x])
        lost = s50 - a; lost_app = C.Counter(app[k] for k in lost)
        mech.append(dict(tolerance_ms=t, variant=v, groups_total=sum(int(r["groups"]) for r in g), batches_with_one_group=sum(int(r["groups"]) == 1 for r in g), batches_with_several_groups=sum(int(r["groups"]) > 1 for r in g),
            calls_assigned=len(a), strict50_assigned_kept=len(s50 & a), strict50_assigned_lost=len(lost), lost_now_ambiguous=sum(D[S(t, v), k]["decision"] == "ambiguous" for k in lost), lost_other_class=sum(D[S(t, v), k]["decision"] != "ambiguous" for k in lost),
            newly_assigned=len(a - s50), extra122_surviving=len(extra & a), sequential252_surviving=len(q50 & a), sequential252_lost=len(q50 - a), lost_V06=lost_app["V06"], lost_V07=lost_app["V07"], lost_V08=lost_app["V08"],
            calls_with_more_candidates_than_at_50=sum(ncand(k, S(t, v)) > ncand(k, S(50)) for k in calls), mean_windows_containing_call=round(sum(int(D[S(t, v), k]["windows_containing_call"]) for k in calls) / len(calls), 3),
            wrong=sum(cls(S(t, v), k) == "wrong" for k in calls)))
for nm, rr in (("timing_sensitivity.csv", sens), ("timing_by_application.csv", byapp), ("timing_overlap.csv", ov), ("mechanism.csv", mech)):
    with open(out / nm, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
for r in sens:
    if r["variant"] == "full": print(r["rule"], r["tolerance_ms"], "correct", r["correct"], "wrong", r["wrong"], "amb", r["ambiguous"], "inappl", r["inapplicable"], "miss", r["missing"], "incons", r["inconsistent"], "cov", r["coverage_pct"])
for r in ov: print(r)
for r in mech: print(r)
