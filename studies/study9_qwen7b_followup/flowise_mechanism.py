"""flowise_mechanism.py OUT_CSV EXAMPLES_MD SPEC...  with SPEC = label|pred_dir|units_dir  (label-free: reads the blind turn and group tables of the predictor and raw_B)
Per source, for Flowise (V08) batches: replies with proposals, with one / several proposals, return type of multi-proposal replies (complete, partial, none,
several follow-ups), proposals and tool sends, groups with reused identifiers, replies not finished normally, unparsable arguments, model requests rejected by the engine.
EXAMPLES_MD: event order of up to two batches per source, with renamed requests, proposals and calls and times relative to the first event; no payload."""
import csv, json, pathlib, sys, collections
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib")); import rules as R
rd = lambda p: list(csv.DictReader(open(p))); rows = []; ex = ["# Flowise: anonymised event order (no payload, renamed identifiers, seconds from the first event)\n"]
for spec in sys.argv[3:]:
    label, pred, units = spec.split("|"); pred = pathlib.Path(pred); units = pathlib.Path(units); m = json.loads((pred / "private_map.json").read_text())
    T = [t for t in rd(pred / "turns_blind.csv") if t["app"] == "V08"]; G = [g for g in rd(pred / "group_diagnostics_blind.csv") if g["app"] == "V08"]; multi = [t for t in T if int(t["proposals"]) > 1]
    P = [p for p in rd(pred / "predictions.csv") if p["app"] == "V08" and p["method"] == "mpc_all"]; bt = sorted({m[g["batch"]] for g in G} | {m[p["batch"]] for p in P})
    sends = rej = 0
    for u in bt:
        calls, tasks, models = R.load(units / u, "V08"); sends += len(calls)
        rej += sum(1 for r in R.J(units / u / "raw_B.jsonl") if r.get("path", "").endswith("/chat/completions") and str(r.get("status_code", "")).startswith(("4", "5")))
    k = collections.Counter(t["return_type"] for t in multi)
    rows.append(dict(source=label, flowise_batches=len(bt), replies_with_proposals=len(T), replies_one_proposal=len(T) - len(multi), replies_several_proposals=len(multi), multi_complete=k["complete"], multi_partial=k["partial"],
        multi_none=k["none"], multi_several_followups=k["several_followups"], proposals=sum(int(t["proposals"]) for t in T), tool_sends=sends, calls_in_groups_with_reused_identifier=sum(p["note"] == "identifier_reused" for p in P),
        replies_not_finished_normally=sum(int(g["all_replies_not_finished_normally"] or 0) for g in G), unparsable_arguments=sum(int(g["all_unparsable_arguments"] or 0) for g in G), model_requests_rejected_http_4xx_5xx=rej))
    for u in bt[:2]:
        calls, tasks, models = R.load(units / u, "V08"); ev = []
        for i, t in enumerate(tasks): ev += [(t["t0"], f"client request R{i + 1} starts"), (t["t1"], f"client response R{i + 1} ends")]
        pid = {}
        for j, mo in enumerate(models):
            for e in mo["emitted"]: pid.setdefault(e[0], f"p{len(pid) + 1}")
            ev.append((mo["start"], f"model request M{j + 1} sent" + (f" (returns result of {pid.get(mo['tool_in'], 'an unknown proposal')})" if mo["tool_in"] else "")))
            if mo["end"] is not None: ev.append((mo["end"], f"model reply M{j + 1}: " + (f"{len(mo['emitted'])} proposal(s) " + ",".join(pid[e[0]] for e in mo["emitted"]) if mo["emitted"] else "final text")))
        for j, c in enumerate(calls): ev += [(c["start"], f"tool call c{j + 1} sent ({c['name'].split('_')[-2] if '_' in c['name'] else 'tool'}...)"), (c["result"], f"tool result of c{j + 1} readable")] if c["result"] is not None else [(c["start"], f"tool call c{j + 1} sent, no result captured")]
        ev = sorted(e for e in ev if e[0] is not None); t0 = ev[0][0] if ev else 0
        ex.append(f"\n## {label}, batch {bt.index(u) + 1} ({len(tasks)} requests)\n" + "\n".join(f"{e[0] - t0:8.2f}  {e[1]}" for e in ev))
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
pathlib.Path(sys.argv[2]).write_text("\n".join(ex) + "\n")
for r in rows: print(r)
