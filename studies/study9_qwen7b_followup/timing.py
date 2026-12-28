"""timing.py OUT_CSV : origin check of the "30-70 s to first content" figure (time unit of Study 5: 70 s AnythingLLM, 31 s Chat UI, 54 s Flowise, stated in
phase12/protocol.md as "median time to the first client-visible response content with two concurrent tasks, Study 3"; no derivation script was archived).
Recomputed here from the pre-existing Study 3 captures only (phase11/study/units), main arm, fault-free batches with two concurrent requests.
Per client request (raw_C): start = request sent (t_request); first response byte = first response chunk; first content = first response chunk that
contains text other than whitespace or keep-alive markers; completion = last response chunk. Per request also, from raw_B: first proposal = end of the first
model reply that proposes a tool, among replies inside the request window (batch-level for concurrent requests, so reported per batch as the earliest).
"First response chunk later than 1 s" separates, for a streaming application, the stream opening from the first later event.
Batch duration = last response end minus first request start. Seconds. Quantiles: min, 25%, median, 75%, max."""
import csv, json, pathlib, re, statistics, sys
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib")); import rules as R
U = H.parent / "study3_sequential/study/units"; man = [m for m in csv.DictReader(open(H.parent / "study3_sequential/manifest_planned.csv"))]
rows = []; q = lambda v: [round(x, 1) for x in (min(v), statistics.quantiles(v, n=4)[0], statistics.median(v), statistics.quantiles(v, n=4)[2], max(v))] if len(v) > 1 else ["n.d."] * 5
content = lambda s: bool(re.sub(r"(:\s*keep-?alive|event:\s*ping|data:\s*$|\s)", "", s or "", flags=re.I | re.M))
for sel_name, sel in (("two concurrent requests, main arm, no fault", lambda m: m["tasks"] == "2" and m.get("fault", "F0") in ("F0", "") and m.get("arm", "") in ("main", "val", "")),
                      ("four concurrent requests, main arm, no fault", lambda m: m["tasks"] == "4" and m.get("fault", "F0") in ("F0", "") and m.get("arm", "") in ("main", "val", ""))):
    for app in ("V06", "V07", "V08"):
        fb, fc, done, prop, dur, nb, f1 = [], [], [], [], [], 0, []
        for m in man:
            d = U / m["unit"]
            if m["app"] != app or not sel(m) or not (d / "raw_C.jsonl").exists(): continue
            calls, tasks, models = R.load(d, app); C = {r["flow_id"]: r for r in R.J(d / "raw_C.jsonl") if "flow_id" in r}
            if not tasks: continue
            nb += 1; t0s = []
            for t in tasks:
                r = C[t["flow"]]; ch = r.get("response_chunks") or []; s = r["t_request"]; t0s.append(s)
                if ch: fb.append(ch[0][0] - s); done.append(ch[-1][0] - s)
                c1 = next((c[0] for c in ch if content(c[1])), None)
                if c1 is not None: fc.append(c1 - s)
                c2 = next((c[0] for c in ch if c[0] - s > 1.0), None)
                if c2 is not None: f1.append(c2 - s)
            p = [mo["end"] for mo in models if mo["emitted"] and mo["end"] is not None]
            if p: prop.append(min(p) - min(t0s))
            dur.append(max(t["t1"] for t in tasks) - min(t0s))
        for name, v, unit in (("first response byte", fb, "client request"), ("first content", fc, "client request"), ("first response chunk later than 1 s after the request", f1, "client request"), ("completion of the response", done, "client request"), ("first tool proposal (earliest in batch)", prop, "batch"), ("batch duration", dur, "batch")):
            a = q(v); rows.append(dict(source="Study 3 (phase11/study/units)", selection=sel_name, application=app, batches=nb, quantity=name, start_event="client request sent" if unit == "client request" else "first client request sent",
                end_event=name, unit_of_analysis=unit, n=len(v), min_s=a[0], q25_s=a[1], median_s=a[2], q75_s=a[3], max_s=a[4], stated_unit_s={"V06": 70, "V07": 31, "V08": 54}[app]))
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    if r["selection"].startswith("two"): print(r["application"], r["quantity"], "n", r["n"], "median", r["median_s"], "IQR", r["q25_s"], r["q75_s"], "stated", r["stated_unit_s"])
