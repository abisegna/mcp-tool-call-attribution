#!/usr/bin/env bash
# Study 10. Recreate the public tables without network access or laboratory services.
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 - "${1:-out}" <<'PYTHON'
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

for line in Path("SHA256SUMS").read_text().splitlines():
    expected, name = line.split(maxsplit=1)
    if digest(Path(name)) != expected:
        raise SystemExit("Checksum mismatch: " + name)
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, "verify_study10.py", out], check=True)
with tempfile.TemporaryDirectory() as work:
    subprocess.run([sys.executable, "code/analysis19.py", "data", "data/requests.csv",
                    "data/call_checks.csv", "data/pred", "data/manifest19.csv", work], check=True)
    (out / "tables").mkdir(exist_ok=True)
    tables = sorted(Path("tables").glob("*.csv"))
    if len(tables) != 11:
        raise SystemExit("Expected 11 public tables")
    for f in tables:
        data = (Path(work) / f.name).read_bytes()
        if f.read_bytes() != data:
            raise SystemExit("Table mismatch: " + f.name)
        (out / f).write_bytes(data)
        print("identical", f.name)
files = ["verification.csv", "primary_recomputed.csv", "call_scores_recomputed.csv", *tables]
(out / "OUTPUT_HASHES.txt").write_text("".join(f"{digest(out / f)}  {f}\n" for f in files))
PYTHON
