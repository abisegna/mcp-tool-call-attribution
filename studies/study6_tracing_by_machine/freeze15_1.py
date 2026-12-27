import datetime, hashlib, json, pathlib, subprocess, sys
H = pathlib.Path(__file__).resolve().parent
FILES = ["protocol.md", "partition.json", "pool_structure.json", "predict15_1.py", "wrapper.diff", "compare15_1.py", "freeze15_1.py", "../phase15/FROZEN15.json", "../phase15/predict15.py", "../phase15/score15.py", "../phase15/events/events.json",
         "../phase15/events_private/map.json", "../phase15/events_private/key.json", "../phase15/pred15/predictions.csv", "../phase15/results/calls.csv", "../phase14/manifest_executed.csv", "../phase14/FROZEN14.json",
         "../phase11/lib/tw_adapter.py", "../phase11/lib/crosstrace.py", "../phase11/lib/tau_frozen.json"]
sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest(); man = lambda: "".join(f"{sha(f)}  {f}\n" for f in FILES)
if sys.argv[1] == "write":
    (H / "FROZEN15_1_manifest.txt").write_text(man()); c = subprocess.run(["git", "-C", str(H), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (H / "FROZEN15_1.json").write_text(json.dumps({"frozen_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "local_commit_before_freeze": c, "files": len(FILES), "manifest_file": "FROZEN15_1_manifest.txt",
        "manifest_sha256": hashlib.sha256(man().encode()).hexdigest(), "nature": "local post hoc freeze of a sensitivity analysis; Phase 15 outcomes were known"}, indent=1)); print(open(H / "FROZEN15_1.json").read())
else:
    ok = man() == (H / "FROZEN15_1_manifest.txt").read_text(); print("freeze15_1 intact" if ok else "FREEZE15_1 BROKEN"); sys.exit(0 if ok else 1)
