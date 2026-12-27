"""freeze13.py write|check : FROZEN13.json holds the SHA-256 of a separate manifest (FROZEN13_manifest.txt)."""
import datetime, hashlib, json, pathlib, subprocess, sys
H = pathlib.Path(__file__).resolve().parent
FILES = ["protocol.md", "lib/rules13.py", "lib/brute13.py", "tests/test_rules13.py", "predict13.py", "score13.py", "freeze13.py", "inputs13.json",
         "../phase11/lib/rules.py", "../phase12/calibration/threshold.json", "../phase12/manifest12B.csv", "../phase12/pred_B/predictions.csv", "../phase12/results/12B_calls.csv", "../phase12/results/12B_tasks.csv"]
sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest(); man = lambda: "".join(f"{sha(f)}  {f}\n" for f in FILES)
if sys.argv[1] == "write":
    (H / "FROZEN13_manifest.txt").write_text(man()); c = subprocess.run(["git", "-C", str(H), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (H / "FROZEN13.json").write_text(json.dumps({"frozen_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "local_commit_before_freeze": c, "files": len(FILES), "manifest_file": "FROZEN13_manifest.txt",
        "manifest_sha256": hashlib.sha256(man().encode()).hexdigest(), "nature": "retrospective post hoc analysis; aggregates of Phase 12 and label-free decision counts were known", "public_preregistration": False}, indent=1)); print(open(H / "FROZEN13.json").read())
else:
    ok = man() == (H / "FROZEN13_manifest.txt").read_text(); print("freeze13 intact" if ok else "FREEZE13 BROKEN"); sys.exit(0 if ok else 1)
