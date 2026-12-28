"""Confirmatory live fault study: 3 applications x 4 faults x {2, 4} concurrent requests x 10 batches = 240, plus controls
3 x 2 x 5 = 30. Qwen2.5-3B-Instruct (M1), three dependent steps, wording 1 and 2 of Study 6 alternating, block seeds 701..761.
Fault offset after the first executed tool call: uniform on [0.5, 8.0] s, drawn here (seed 18002). Order: per application, shuffled.
Records: 90 per application from the unused pool (reused across applications, never inside one)."""
import csv, json, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "study6_validation")); import make_manifest14 as G
H = pathlib.Path(__file__).resolve().parent; R = random.Random(18002); KINDS = ["app_restart", "mcp_restart", "capture_restart_B", "model_restart"]
pool = list(range(111, 121)) + list(range(124, 200)) + list(range(320, 400)) + list(range(940, 950)) + list(range(976, 1000)) + list(range(1213, 1220)); rows = []
SEEDS = [701, 709, 719, 727, 733, 739, 743, 751, 757, 761]
for app in ("V08", "V06", "V07"):
    cells = [(k, n, b) for k in KINDS for n in (2, 4) for b in range(1, 11)] + [("none", n, b) for n in (2, 4) for b in range(1, 6)]; R.shuffle(cells); rec = R.sample(pool, len(cells))
    for i, (k, n, b) in enumerate(cells):
        r = G.row(len(rows) + 1, f"lf-{app}-{k}-n{n}-b{b}", "livefault", app, b, n, f"EXP-{rec[i]}", b % 2, SEEDS[b - 1], 3); r["kind"] = k; r["offset_s"] = round(R.uniform(0.5, 8.0), 2) if k != "none" else 0; rows.append(r)
with open(H / "manifest_live.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=G.FIELDS + ["kind", "offset_s"]); w.writeheader(); w.writerows(rows)
half = {}
for app in ("V08", "V06", "V07"):
    u = [r["unit"] for r in rows if r["app"] == app]; half[f"{app}-A"] = u[:45]; half[f"{app}-B"] = u[45:]
(H / "worker_units.json").write_text(json.dumps(half, indent=1)); print(len(rows), {k: len(v) for k, v in half.items()})
