"""Adds 700 synthetic catalogue records EXP-600..EXP-1299 to the phase11 copy of the validation fixtures."""
import hashlib, json, pathlib, random
F = pathlib.Path(__file__).resolve().parents[1] / "work/synthetic_services/fixtures"
d = json.loads((F / "validation.json").read_text()); R = random.Random(11001)
for i in range(600, 1300):
    d["products"].setdefault(f"EXP-{i}", f"disponibile: {R.randrange(2, 400)} unità, magazzino {R.choice('ABC')}")
(F / "validation.json").write_text(json.dumps(d, ensure_ascii=False))
rows = [l.split() for l in (F / "SHA256SUMS").read_text().split("\n") if l.strip()]
(F / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((F / n).read_bytes()).hexdigest()}  {n}\n" for _, n in rows))
print("products", len(d["products"]))
