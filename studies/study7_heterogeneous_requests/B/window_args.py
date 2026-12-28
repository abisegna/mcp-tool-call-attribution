"""Historical rule "window plus arguments" (Study 1, R_args of phase7_mcp/evaluate7.rules_attribution, imported unchanged; request selection as in
phase9/predict9.py): a call is given to the only request whose client window contains its start and whose text shares a token with its arguments.
Reads adapter_B/C and raw files only; no label. window_args.py UNITS_DIR MANIFEST OUT_CSV
Two columns. "frozen": the rule exactly as frozen; its token pattern accepts three-digit records only (EXP-ddd), so with the four-digit records used since
Study 3 it abstains on every call (checked on Study 6: 469 of 469). "adapted": same rule with the pattern widened to any number of digits and the request text
read from the raw client request (defined on 28 December 2026 after the Arm B freeze and before any Arm B data existed; a declared deviation)."""
import csv, pathlib, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; X = H.parent.parent; sys.path[:0] = [str(X / "study1_single_call"), str(X / "../support/phase7_mcp")]
import evaluate7 as E7, predict9 as P9
import json, re
sys.path.insert(0, str(H.parent / "lib")); import rules as R
TOK = re.compile(r"\b(?:EXP|ORD)-\d+\b")
units, man, out = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]; rows = []
for m in csv.DictReader(open(man)):
    d = units / m["unit"]
    if not (d / "adapter_C.jsonl").exists(): continue
    att = E7.predictions(d, m["app"]); ct = P9.c_requests(d, m["app"]); fz = {}
    for p, r in zip(att, E7.rules_attribution(att, ct) if att else []):
        v = r["R_args"]; fz[p["flow_id"]] = ("assigned" if isinstance(v, int) else v, ct[v]["flow_id"] if isinstance(v, int) else "")
    calls, tasks, _ = R.load(d, m["app"]); C = {r["flow_id"]: r for r in R.J(d / "raw_C.jsonl") if "flow_id" in r}
    for c in calls:
        vals = set(TOK.findall(json.dumps(c["args"])))
        cand = [t["flow"] for t in tasks if R.in_window(c, t) and vals & set(TOK.findall(R.body(C[t["flow"]])))] if vals else []
        ad = ("assigned", cand[0]) if len(cand) == 1 else ("ambiguous", "") if cand else ("abstain", "")
        f = fz.get(c["flow"], ("absent", "")); rows.append(dict(unit=m["unit"], call_flow=c["flow"], frozen_decision=f[0], frozen_task_flow=f[1], adapted_decision=ad[0], adapted_task_flow=ad[1]))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("calls", len(rows))
