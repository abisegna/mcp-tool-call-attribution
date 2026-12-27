import datetime, hashlib, json, pathlib, subprocess, sys
H = pathlib.Path(__file__).resolve().parent
FILES = ["protocol.md", "materialise15.py", "predict15.py", "score15.py", "freeze15.py", "inputs15.json", "../phase11/lib/tw_adapter.py", "../phase11/lib/crosstrace.py", "../phase11/lib/tau_frozen.json", "../phase11/lib/rules.py",
         "../phase11/predict11.py", "../phase14/FROZEN14.json", "../phase14/manifest14.csv", "../phase14/pred14/predictions.csv", "../phase14/results/calls.csv", "../phase14/results/tasks.csv", "../phase12/calibration/threshold.json"]
sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest(); man = lambda: "".join(f"{sha(f)}  {f}\n" for f in FILES)
if sys.argv[1] == "write":
    (H / "FROZEN15_manifest.txt").write_text(man()); c = subprocess.run(["git", "-C", str(H), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (H / "FROZEN15.json").write_text(json.dumps({"frozen_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "local_commit_before_freeze": c, "files": len(FILES), "manifest_file": "FROZEN15_manifest.txt",
        "manifest_sha256": hashlib.sha256(man().encode()).hexdigest(), "nature": "post hoc offline re-analysis; not a preregistration"}, indent=1)); print(open(H / "FROZEN15.json").read())
else:
    ok = man() == (H / "FROZEN15_manifest.txt").read_text(); print("freeze15 intact" if ok else "FREEZE15 BROKEN"); sys.exit(0 if ok else 1)
