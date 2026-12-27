#!/usr/bin/env python
"""E9-B predictions, without any reference. predict9.py STUDY BLIND_DIR OUT_DIR
Each unit's traffic files are copied under a random id; only the application label (needed by the frozen app-specific parsing)
and the traffic are visible. Writes predictions.csv (blind) and private_blind_map.csv (evaluator only)."""
import csv, hashlib, json, os, pathlib, secrets, shutil, sys
sys.dont_write_bytecode = True
H = pathlib.Path(__file__).resolve().parent; P7 = H.parent / "phase7_mcp"
sys.path[:0] = [str(H), str(P7)]
import evaluate7 as E7
import chain9 as CA
FILES = ("adapter_B.jsonl", "adapter_C.jsonl", "evidence_B.jsonl", "evidence_C.jsonl", "flows_B.jsonl", "flows_C.jsonl", "egress_B.jsonl", "egress_C.jsonl", "raw_B.jsonl", "raw_C.jsonl")
WANT = {"V06": r"/chat$", "V07": r"/conversation/[0-9a-f]{24}$", "V08": r"/prediction/"}

def c_requests(d, app):
    import re
    return [{"ids": set(r["session_ids"]), "t0": r["t0"], "t1": r["t1"], "tokens": set(r["request_tokens"]), "flow_id": r["flow_id"]}
            for r in CA.J(d / "adapter_C.jsonl") if r["method"] == "POST" and re.search(WANT[app], r["path"])]

def main(study, blind, out):
    study, blind, out = map(pathlib.Path, (study, blind, out)); blind.mkdir(parents=True); out.mkdir(parents=True, exist_ok=True)
    units = sorted(p for p in (study / "units").glob("E9B-*") if json.loads((p / "unit.json").read_text())["status"] == "completed")
    ids = {u.name: "b" + secrets.token_hex(6) for u in units}
    preds, seen = [], []
    for u in sorted(units, key=lambda u: ids[u.name]):
        app = u.name.split("-")[1]; d = blind / ids[u.name]; d.mkdir()
        for f in FILES:
            if (u / f).exists(): shutil.copy(u / f, d / f)
        att = E7.predictions(d, app); ct = c_requests(d, app)
        flows = [p["flow_id"] for p in att]
        seen.append({"blind_id": ids[u.name], "app": app, "client_task_requests": len(ct), "observed_calls": len(att), "client_flow_ids": ";".join(t["flow_id"] for t in ct)})
        if not att: continue
        base = E7.rules_attribution(att, ct)
        stub = [{"unit": ids[u.name], "app": app, "cond": "", "workload": "", "flow_id": f, "true_task": ""} for f in flows]
        results = {}
        for name, app_rules in (("full", True), ("no_app_rules", False)):
            for r in CA.analyse(d, app, stub, app_rules=app_rules):
                lv = r["level"]
                if name == "no_app_rules" and lv != "content+time": continue
                results[("content_only" if lv == "content" else "full") if name == "full" else "no_app_rules", r["call"]] = r
        for i, f in enumerate(flows):
            for method in ("window_args", "content_only", "full", "no_app_rules"):
                if method == "window_args":
                    v = base[i]["R_args"]; kind = "assigned" if isinstance(v, int) else v; task = v if isinstance(v, int) else ""
                else:
                    r = results[method, i]
                    kind = "incoherent" if r["admissible_task_assignments"] == 0 else "assigned" if r["determined"] else "ambiguous"
                    task = r["possible_tasks"] if r["determined"] else ""
                preds.append({"blind_id": ids[u.name], "call": i, "flow_id": f, "method": method, "decision": kind,
                              "task_flow_id": ct[int(task)]["flow_id"] if task != "" else ""})
    for name, rows in (("predictions.csv", preds), ("observed_units.csv", seen), ("private_blind_map.csv", [{"blind_id": v, "unit": k} for k, v in ids.items()])):
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("units", len(units), "predictions", len(preds), "sha256", hashlib.sha256((out / "predictions.csv").read_bytes()).hexdigest())

if __name__ == "__main__":
    main(*sys.argv[1:4])
