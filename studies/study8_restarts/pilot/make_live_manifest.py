"""Manifest of the live fault pilot (feasibility only, never pooled with any study). Qwen (M1), Flowise first, 3 dependent steps,
2 and 4 concurrent requests, wording 1 of Study 6, records EXP-1226..1239 and 1246..1249 (never used), seed 701."""
import csv, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "study6_validation")); import make_manifest14 as G
H = pathlib.Path(__file__).resolve().parent; KINDS = ["none", "app_restart", "mcp_restart", "capture_restart_B", "model_restart"]; rec = list(range(1226, 1240)) + list(range(1246, 1250)) + list(range(956, 1000)); rows = []
for app in sys.argv[1:] or ["V08"]:
    for n in (2, 4):
        for k in KINDS:
            r = G.row(len(rows) + 1, f"live-{app}-{k}-n{n}", "live", app, 0, n, f"EXP-{rec[len(rows)]}", 0, 701, 3); r["fault"] = "F0"; r["roles"] = ""; r["kind"] = k; r["offset_s"] = [1.0, 3.5][len(rows) % 2]; rows.append(r)
with open(H / "manifest_live.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=G.FIELDS + ["kind", "offset_s"]); w.writeheader(); w.writerows(rows)
print(len(rows), [r["unit"] for r in rows])
