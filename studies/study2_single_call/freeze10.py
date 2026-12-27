#!/usr/bin/env python
"""freeze10.py write|check : one snapshot of protocol, plan, manifest, code, thresholds and imported earlier code."""
import datetime, hashlib, json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; M = H / "FROZEN10.json"
ROOTS = ["protocol.md", "analysis_plan.md", "analysis_plan_10A.md", "ground_truth.md", "baseline_fidelity.md", "versions.md", "freeze10.py", "core",
         "tenB/manifest_planned.csv", "tenB/manifest_smoke.csv", "tenB/make_manifest10.py", "tenB/run10.py", "tenB/run8base.py", "tenB/tasks7.py", "tenB/pull10.sh",
         "tenB/collect10.sh", "tenB/make_reference10.py", "tenB/tau_frozen.json", "tenB/work", "sources/tw/repo/src",
         "../phase9/chain9.py", "../phase9/score9.py", "../phase9/supplement_offline_attribution/methods.py", "../phase9/work/provider9", "../phase9/traces9",
         "../phase7_mcp/evaluate7.py", "../phase8_mcp/evaluate8.py", "../phase7_mcp/work/extraction"]
SKIP = {"__pycache__", "node_modules", "state", ".pytest_cache", ".git"}
def inventory():
    out = {}
    for r in ROOTS:
        p = H / r
        if not p.exists(): raise SystemExit(f"missing {r}")
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            if f.is_file() and not SKIP & set(f.parts): out[str(f.resolve().relative_to(H.parent))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out
if sys.argv[1] == "write":
    if M.exists(): raise SystemExit("already frozen")
    inv = inventory(); M.write_text(json.dumps({"frozen_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "files": inv}, indent=1)); print("frozen", len(inv))
else:
    f = json.loads(M.read_text())["files"]; now = inventory(); bad = sorted(k for k in set(now) | set(f) if now.get(k) != f.get(k))
    print("freeze intact" if not bad else f"VIOLATED: {bad[:8]}"); sys.exit(bool(bad))
