"""freeze11.py write | check | check-lab : SHA-256 list of protocol, code, manifests and thresholds (FROZEN11.json).
check-lab verifies only the files shipped to a collection machine."""
import datetime, hashlib, json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; M = H / "FROZEN11.json"
LAB = ["protocol.md", "run11.py", "run8base.py", "tasks7.py", "make_manifest11.py", "manifest_planned.csv", "manifest_smoke.csv", "pull11.sh", "lab", "work", "cloud"]
EVAL = ["predict11.py", "reference11.py", "score11.py", "lib", "../phase10/core/reference.py", "../phase9/score9.py", "../phase8_mcp/evaluate8.py", "../phase7_mcp/evaluate7.py",
        "../phase10/sources/tw/repo/src"]
SKIP = {"__pycache__", "node_modules", "state", ".git", "out"}
def inventory(roots):
    out = {}
    for r in roots:
        p = H / r
        if not p.exists(): raise SystemExit(f"missing {r}")
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            if f.is_file() and not SKIP & set(f.parts) and f.name != "lab.env": out[str(f.resolve().relative_to(H.parent))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out
if sys.argv[1] == "write":
    if M.exists(): raise SystemExit("already frozen")
    inv = inventory(LAB + EVAL); M.write_text(json.dumps({"frozen_at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "files": inv}, indent=1)); print("frozen", len(inv))
else:
    f = json.loads(M.read_text())["files"]
    if sys.argv[1] == "check-lab":
        now = inventory(LAB); f = {k: v for k, v in f.items() if any(k == f"phase11/{r}" or k.startswith(f"phase11/{r}/") for r in LAB)}
    else: now = inventory(LAB + EVAL)
    bad = sorted(k for k in set(now) | set(f) if now.get(k) != f.get(k))
    print("freeze intact" if not bad else f"VIOLATED: {bad[:8]}"); sys.exit(bool(bad))
