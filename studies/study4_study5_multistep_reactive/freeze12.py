"""freeze12.py write|check  - FROZEN12.json holds the SHA-256 of a separate manifest (FROZEN12_manifest.txt) listing every frozen file."""
import datetime, hashlib, json, pathlib, subprocess, sys
H = pathlib.Path(__file__).resolve().parent
FILES = ["protocol.md", "make_manifest12.py", "manifest12B.csv", "manifest12C.csv", "manifest12B_smoke.csv", "manifest12C_smoke.csv", "run12.py", "client12.py", "score12.py", "score12C.py",
         "calibration/PLAN.md", "calibration/calibrate.py", "calibration/threshold.json", "calibration/threshold.sha256", "cloud/worker12.sh", "freeze12.py",
         "../phase11/FROZEN11.json", "../phase11/lib/rules.py", "../phase11/predict11.py", "../phase11/reference11.py", "../phase11/score11.py", "../phase11/run11.py", "../phase11/run8base.py",
         "../phase11/lib/tau_frozen.json", "../phase11/lib/tw_adapter.py", "../phase11/lib/crosstrace.py", "../phase11/work/synthetic_services/fixtures/validation.json",
         "../phase11/work/synthetic_services/mcp_a9.py", "../phase11/work/synthetic_services/tools7.py"]
sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest()
man = lambda: "".join(f"{sha(f)}  {f}\n" for f in FILES)
if sys.argv[1] == "write":
    (H / "FROZEN12_manifest.txt").write_text(man())
    commit = subprocess.run(["git", "-C", str(H), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (H / "FROZEN12.json").write_text(json.dumps({"frozen_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "local_commit_before_freeze": commit, "files": len(FILES),
        "manifest_file": "FROZEN12_manifest.txt", "manifest_sha256": hashlib.sha256(man().encode()).hexdigest(), "phase11_freeze_sha256": json.loads((H / "../phase11/FROZEN11.json").read_text()).get("manifest_sha256", ""), "public_preregistration": False}, indent=1))
    print(open(H / "FROZEN12.json").read())
elif sys.argv[1] == "check-lab":
    LAB = ["protocol.md", "make_manifest12.py", "manifest12B.csv", "manifest12C.csv", "manifest12B_smoke.csv", "manifest12C_smoke.csv", "run12.py", "client12.py", "cloud/worker12.sh", "freeze12.py"]
    want = dict(l.split("  ")[::-1] for l in (H / "FROZEN12_manifest.txt").read_text().splitlines())
    ok = all(sha(f) == want[f] for f in LAB); print("freeze12 lab intact" if ok else "FREEZE12 BROKEN"); sys.exit(0 if ok else 1)
else:
    ok = man() == (H / "FROZEN12_manifest.txt").read_text() and hashlib.sha256(man().encode()).hexdigest() == json.loads((H / "FROZEN12.json").read_text())["manifest_sha256"]
    print("freeze12 intact" if ok else "FREEZE12 BROKEN"); sys.exit(0 if ok else 1)
