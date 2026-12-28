"""anonymize19.py : writes derived/ = the scored tables needed by analysis19.py with every capture identifier (flow UUIDs) replaced by an opaque
sequential code and the blind batch names replaced by the batch identifier. Written after collection; changes no number."""
import csv, json, pathlib, re
H = pathlib.Path(__file__).resolve().parent; D = H / "derived"; (D / "results").mkdir(parents=True, exist_ok=True); (D / "pred").mkdir(exist_ok=True)
U = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"); pm = json.loads((H / "main/pred/private_map.json").read_text())
SRC = [(H / "main/results" / f"{n}.csv", D / "results" / f"{n}.csv") for n in ("calls", "tasks", "turns", "batches", "methods", "paired", "reconciliation")] + \
      [(H / "main/private/requests19.csv", D / "requests19.csv"), (H / "main/private/calls19.csv", D / "calls19.csv"), (H / "main/pred/predictions.csv", D / "pred/predictions.csv"), (H / "main/pred/turns_blind.csv", D / "pred/turns_blind.csv")]
ids = sorted({m for s, _ in SRC for m in U.findall(s.read_text())}); code = {u: f"id{i:05d}" for i, u in enumerate(ids)}
for s, d in SRC:
    t = U.sub(lambda m: code[m.group(0)], s.read_text())
    for k, v in pm.items(): t = t.replace(k, v)
    d.write_text(t)
(D / "README.txt").write_text("Derived, anonymised tables of Phase 19. Capture identifiers replaced by opaque codes (id00000...); blind batch names replaced by batch identifiers.\n")
print("identifiers replaced", len(ids), "files", len(SRC))
