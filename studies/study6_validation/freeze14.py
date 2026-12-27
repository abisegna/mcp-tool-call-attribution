"""freeze14.py write|check|check-lab : FROZEN14.json holds the SHA-256 of the separate manifest FROZEN14_manifest.txt."""
import datetime, hashlib, json, pathlib, subprocess, sys
H = pathlib.Path(__file__).resolve().parent
LAB = ["protocol.md", "make_manifest14.py", "manifest14.csv", "manifest14_smoke.csv", "cloud/worker14.sh", "freeze14.py"]
FILES = LAB + ["lib/rules.py", "lib/rules13.py", "lib/brute13.py", "tests/test_rules13.py", "predict14.py", "score14.py", "../phase12/run12.py", "../phase12/client12.py", "../phase12/calibration/threshold.json",
               "../phase11/FROZEN11.json", "../phase12/FROZEN12.json", "../phase13/FROZEN13.json", "../phase11/reference11.py", "../phase11/score11.py", "../phase11/run8base.py",
               "../phase11/work/synthetic_services/fixtures/validation.json", "../phase11/work/synthetic_services/mcp_a9.py", "../phase11/work/synthetic_services/tools7.py"]
sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest(); man = lambda fs: "".join(f"{sha(f)}  {f}\n" for f in fs)
if sys.argv[1] == "write":
    (H / "FROZEN14_manifest.txt").write_text(man(FILES)); c = subprocess.run(["git", "-C", str(H), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (H / "FROZEN14.json").write_text(json.dumps({"frozen_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "local_commit_before_freeze": c, "files": len(FILES), "manifest_file": "FROZEN14_manifest.txt",
        "manifest_sha256": hashlib.sha256(man(FILES).encode()).hexdigest(), "batch_manifest_sha256": sha("manifest14.csv"), "public_preregistration": False}, indent=1)); print(open(H / "FROZEN14.json").read())
else:
    want = dict(l.rstrip("\n").split("  ")[::-1] for l in (H / "FROZEN14_manifest.txt").read_text().splitlines()); fs = LAB if sys.argv[1] == "check-lab" else FILES
    bad = [f for f in fs if sha(f) != want[f]]; ok = not bad and (sys.argv[1] == "check-lab" or hashlib.sha256((H / "FROZEN14_manifest.txt").read_bytes()).hexdigest() == json.loads((H / "FROZEN14.json").read_text())["manifest_sha256"])
    print("freeze14 intact" if ok else f"FREEZE14 BROKEN {bad}"); sys.exit(0 if ok else 1)
