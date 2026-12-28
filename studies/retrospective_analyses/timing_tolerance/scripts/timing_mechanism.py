"""Phase 17.1 A4. Why a wider client tolerance lowers coverage: for every call that strict consensus attributes at 50 ms and leaves ambiguous at 200 ms,
compare the owner chosen at 50 ms with each request that becomes a candidate only at 200 ms. Uses the sealed predictions and the client windows (adapter_C)
only; no reference. Writes mechanism_gaps.csv and an anonymised example (example.md). timing_mechanism.py PRED_DIR UNITS_DIR OUT_DIR"""
import csv, json, pathlib, sys, statistics, collections as C
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parents[2]; sys.path.insert(0, str(X / "study6_validation/lib")); import rules13 as M
pred, units, out = map(pathlib.Path, sys.argv[1:4]); pm = json.loads((pred / "private_map.json").read_text()); P = list(csv.DictReader(open(pred / "predictions_timing.csv")))
key = lambda r: (r["batch"], r["call_flow"]); S = {t: {key(r): r for r in P if r["method"] == "strict" and r["variant"] == "full" and int(r["tolerance_ms"]) == t} for t in (50, 200)}
lost = [k for k, r in S[50].items() if r["decision"] == "assigned" and S[200][k]["decision"] == "ambiguous"]; rows = []; cache = {}; ex = None
for k in lost:
    b = k[0]
    if b not in cache:
        app = S[50][k]["app"]; calls, tasks, models = M.load13(units / pm[b], app); cache[b] = ({t["flow"]: t for t in tasks}, {c["flow"]: c for c in calls}, models)
    T, Cc, models = cache[b]; own = S[50][k]["task_flow"]; new = [x for x in S[200][k]["candidates"].split("|") if x and x != own]
    for n in new:
        rows.append(dict(app=S[50][k]["app"], start_gap_s=round(abs(T[n]["t0"] - T[own]["t0"]), 4), end_gap_s=round(T[n]["t1"] - T[own]["t1"], 4), abs_end_gap_s=round(abs(T[n]["t1"] - T[own]["t1"]), 4), new_candidates=len(new)))
    if ex is None and len(new) == 1 and len(T) == 2: ex = (k, own, new[0])
with open(out / "mechanism_gaps.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for a in ("V06", "V07", "V08", "all"):
    v = [r["abs_end_gap_s"] for r in rows if a == "all" or r["app"] == a]
    if v: print(a, "pairs", len(v), "abs gap between the response ends of owner and new candidate: min", min(v), "median", statistics.median(v), "max", max(v), "| in (0.05, 0.2]:", sum(0.05 < x <= 0.2 for x in v), "| <= 0.05:", sum(x <= 0.05 for x in v), "| start gap max", max(r["start_gap_s"] for r in rows if a == "all" or r["app"] == a))
if ex:
    k, own, new = ex; T, Cc, models = cache[k[0]]; t0 = min(t["t0"] for t in T.values()); nm = {own: "R1 (owner at 50 ms)", new: "R2 (added at 200 ms)"}; c = Cc[k[1]]
    ms = [m for m in models if m["end"] is not None]; last = max(m["end"] for m in ms if m["end"] <= max(t["t1"] for t in T.values()) + 0.5)
    L = ["# Anonymised example: a wider tolerance admits a second reconstruction (Study 6, " + {"V06": "AnythingLLM", "V07": "Chat UI", "V08": "Flowise"}[S[50][k]["app"]] + ", two concurrent requests)", "",
         "Times in seconds from the first client request; identifiers renamed; no payload.", ""]
    for f, lab in nm.items(): L.append(f"- client request {lab}: sent {T[f]['t0'] - t0:.3f}, response ends {T[f]['t1'] - t0:.3f}")
    L += [f"- tool call c: sent {c['start'] - t0:.3f}, result readable {c['result'] - t0:.3f}", f"- response of R2 ends {T[new]['t1'] - T[own]['t1']:+.3f} s relative to the response of R1",
          "", "At 50 ms a model history must end no later than 0.050 s after the response of its recipient. The history that ends with the later response cannot belong to the request whose response ended earlier, so the two histories can be assigned to the two requests in one way only and c has one possible owner.",
          f"At 200 ms a history may end up to 0.200 s after the response of its recipient. The two responses end {abs(T[new]['t1'] - T[own]['t1']):.3f} s apart, so the later history now also fits the earlier request: exchanging the two histories gives a second complete reconstruction and strict consensus reports c as ambiguous.",
          "No event moved and no group changed; only the admissible interval widened."]
    (out / "example.md").write_text("\n".join(L) + "\n"); print("\n".join(L[4:8]))
