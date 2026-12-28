"""Phase 19 task-completion check for independent operations (fixed before collection; does not use any attribution).
tasks19.py UNITS_DIR MANIFEST CALLS_CSV TASKS_CSV OUT_REQUESTS_CSV OUT_CALLS_CSV
Canonical operations for a request about product P: lookup_price(product_id=P) and get_product_specs(product_id=P) (tool names compared on their
suffix, as applications may prefix them; the argument compared after strip/upper). A call has a VALID result when a result was captured, it is not an
error, and its text contains "price of P:" (price) or "specifications of P:" (specifications).
Per request (client request = task), using the strong reference for ownership of each call:
 exact_two      - exactly two calls owned, one of each canonical operation, both valid;
 both_plus_extra- both canonical operations valid at least once, plus further owned calls (retries, duplicates or other tools);
 incomplete     - at least one canonical operation without a valid result among the owned calls (includes requests with no call);
 unverifiable   - some call of the batch has no strong reference, so the calls of the request cannot be enumerated with certainty and the request
                  is not already 'incomplete' by a positive finding... (rule: any weak/none/conflict call in the batch -> requests of that batch that
                  are not exact_two or both_plus_extra on the strongly referenced calls are 'unverifiable'; those that are stay as classified but are
                  flagged batch_reference_incomplete).
Client-side errors are reported in their own column and do not change the class."""
import csv, json, pathlib, sys, collections as C
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib")); import rules as R
OPS = {"lookup_price": "price of {p}:", "get_product_specs": "specifications of {p}:"}
def op_of(name): return next((k for k in OPS if name.endswith(k)), None)
def classify(owned, product):
    """owned: list of dicts {name, arg, result_text, is_error}. Returns class and details."""
    ok = C.Counter(); canon = 0
    for c in owned:
        o = op_of(c["name"]); good = o is not None and (c["arg"] or "").strip().upper() == product and c["result_text"] is not None and not c["is_error"] and OPS[o].format(p=product) in c["result_text"]
        canon += o is not None and (c["arg"] or "").strip().upper() == product; ok[o] += good
    both = all(ok[k] >= 1 for k in OPS)
    if both and len(owned) == 2: return "exact_two"
    if both: return "both_plus_extra"
    return "incomplete"
def main(units, man, calls_csv, tasks_csv, out_req, out_calls):
    units = pathlib.Path(units); M = {r["unit"]: r for r in csv.DictReader(open(man))}; CS = list(csv.DictReader(open(calls_csv))); TS = list(csv.DictReader(open(tasks_csv)))
    by = C.defaultdict(list); rows_c = []; refbad = C.Counter()
    for u in sorted({c["unit"] for c in CS} | {t["unit"] for t in TS}):
        d = units / u; app = M[u]["app"]; raw = {r["flow_id"]: r for r in R.J(d / "raw_B.jsonl") if "flow_id" in r} if (d / "raw_B.jsonl").exists() else {}
        for c in [c for c in CS if c["unit"] == u]:
            r = raw.get(c["call_flow"]); arg = None; txt = None; err = False
            if r is not None:
                try: arg = json.loads(R.body(r))["params"].get("arguments", {}).get("product_id")
                except Exception: pass
                resp = R.body(r, "response_chunks"); txt = resp if resp else None; flat = resp.replace(" ", ""); err = '"isError":true' in flat or ('"error":{' in flat and '"result"' not in flat)
            rec = dict(unit=u, app=app, call_flow=c["call_flow"], tool=c["tool"], canonical_operation=op_of(c["tool"]) or "other", argument_is_requested_product=(arg or "").strip().upper() == M[u]["product"], result_captured=txt is not None, result_is_error=err,
                       result_valid=bool(op_of(c["tool"]) and txt and not err and OPS[op_of(c["tool"])].format(p=M[u]["product"]) in txt and (arg or "").strip().upper() == M[u]["product"]), reference=c["reference"], true_task_flow=c["true_task_flow"])
            rows_c.append(rec)
            if c["reference"] == "strong": by[u, c["true_task_flow"]].append(dict(name=c["tool"], arg=arg, result_text=txt, is_error=err))
            else: refbad[u] += 1
    rows_r = []; win = {}
    for u in sorted({t["unit"] for t in TS}):
        try: tk = R.load(units / u, M[u]["app"])[1]
        except Exception: tk = []
        for a in tk: win[u, a["flow"]] = (a["t0"], a["t1"], sum(1 for b in tk if b["flow"] != a["flow"] and b["t0"] < a["t1"] and a["t0"] < b["t1"]))
    for t in TS:
        u = t["unit"]; owned = by.get((u, t["task_flow"]), []); cl = classify(owned, M[u]["product"])
        if refbad[u] and cl == "incomplete": cl = "unverifiable"
        rows_r.append(dict(unit=u, app=t["app"], tasks=t["tasks"], task_flow=t["task_flow"], completion_class=cl, owned_calls_strong=len(owned), batch_reference_incomplete=bool(refbad[u]), client_error=t["task_status"] != "ok",
                           multi_proposal_reply=t["observed_structure"].startswith("joint"), observed_structure=t["observed_structure"],
                           start_spread_ms=round(1000 * (win[u, t["task_flow"]][0] - min(w[0] for k, w in win.items() if k[0] == u)), 1) if (u, t["task_flow"]) in win else "", duration_s=round(win[u, t["task_flow"]][1] - win[u, t["task_flow"]][0], 3) if (u, t["task_flow"]) in win else "",
                           overlapping_requests=win[u, t["task_flow"]][2] if (u, t["task_flow"]) in win else ""))
    for p, rr in ((out_req, rows_r), (out_calls, rows_c)):
        with open(p, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr[0]) if rr else ["empty"]); w.writeheader(); w.writerows(rr)
    print(C.Counter((r["app"], r["completion_class"]) for r in rows_r))
if __name__ == "__main__": main(*sys.argv[1:7])
