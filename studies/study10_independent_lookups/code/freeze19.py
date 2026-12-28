"""freeze19.py write|check|check-lab : SHA-256 manifest of the frozen Phase 19 files with the local commit -> FROZEN19.json. Local freeze, no public preregistration."""
import datetime, hashlib, json, pathlib, subprocess, sys
H = pathlib.Path(__file__).resolve().parent; cmd = sys.argv[1]
LAB = ["protocol.md", "manifest19.csv", "make_manifest19.py", "gateway19.py", "run19.py", "cloud/worker19.sh", "freeze19.py"]
FILES = LAB + ["lib/rules.py", "lib/rules13.py", "lib/brute13.py", "tests/test_rules13.py", "predict.py", "score.py", "analysis.py", "extra.py", "tasks19.py", "analysis19.py", "post19.sh", "ingest.py", "threshold_study2.json", "costs.csv", "software_versions.csv", "fixtures/classifier_cases.txt", "fixtures/FIXTURE_CHECKS.md"]
sha = lambda p: hashlib.sha256((H / p).read_bytes()).hexdigest(); man = lambda fs: "".join(f"{sha(f)}  {f}\n" for f in fs); JF = H / "FROZEN19.json"
if cmd == "write":
    c = subprocess.run(["git", "-C", str(H), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    ext = {"phase11/reference11.py": hashlib.sha256((H.parent / "phase11/reference11.py").read_bytes()).hexdigest(), "phase12/run12.py": hashlib.sha256((H.parent / "phase12/run12.py").read_bytes()).hexdigest()}
    JF.write_text(json.dumps({"frozen_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "local_commit_before_freeze": c, "public_preregistration": False, "design_seed": 31002, "bootstrap_seed": 31091,
        "manifest_sha256": hashlib.sha256(man(FILES).encode()).hexdigest(), "files": {f: sha(f) for f in FILES}, "external_frozen_files_used_unchanged": ext}, indent=1)); print(JF.read_text()[:300])
else:
    want = json.loads(JF.read_text())["files"]; fs = LAB if cmd == "check-lab" else FILES; bad = [f for f in fs if sha(f) != want[f]]
    print("freeze19 intact" if not bad else f"FREEZE19 BROKEN {bad}"); sys.exit(1 if bad else 0)
