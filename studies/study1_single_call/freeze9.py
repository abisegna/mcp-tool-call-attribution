#!/usr/bin/env python
"""freeze9.py write|check : SHA-256 of code, plan and manifest (local freeze)."""
import datetime, hashlib, json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; M = H / "FROZEN9.json"
ROOTS = ["protocol.md", "analysis_plan.md", "evidence_contract.md", "manifest_planned.csv", "make_manifest9.py", "run9.py", "run8base.py", "tasks7.py", "chain9.py",
         "predict9.py", "score9.py", "tests9.py", "freeze9.py", "pull9.sh", "collect9.sh", "traces9", "work", "../phase7_mcp/evaluate7.py", "../phase8_mcp/evaluate8.py"]
SKIP = {"__pycache__", "node_modules", "state", ".pytest_cache"}
def inventory():
    out = {}
    for r in ROOTS:
        p = H / r
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            if f.is_file() and not SKIP & set(f.parts): out[str(f.resolve().relative_to(H.parent))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out
if sys.argv[1] == "write":
    M.write_text(json.dumps({"frozen_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "files": inventory()}, indent=1)); print("frozen", len(inventory()))
else:
    f = json.loads(M.read_text())["files"]; now = inventory(); bad = sorted(k for k in set(now) | set(f) if now.get(k) != f.get(k))
    print("freeze intact" if not bad else f"VIOLATED: {bad[:8]}"); sys.exit(bool(bad))
