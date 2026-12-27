#!/usr/bin/env python
"""manifest_planned.csv (E9-A apps 20, E9-A control 12, E9-B 120). Seed fixed; the file is private to the evaluator."""
import csv, json, pathlib, random
H = pathlib.Path(__file__).resolve().parent
R = random.Random(20261226); SEEDS = [101, 103, 107, 109, 113]
FORM = ["How many units of product {p} are currently available according to the product catalogue?",
        "Please check the product catalogue and tell me whether item {p} is in stock.",
        "Look up the stock level of catalogue product {p} and report it briefly.",
        "Is product {p} available right now? Use the product catalogue to find out."]
def main():
    rows = []
    def add(**k):
        base = dict(order=len(rows) + 1, unit="", part="", app="", model="M1", block="", cell_order="", strategy="", conversation="", tasks=1, profile="",
                    product="", formulation="", seed="", slots=1, delay_ms=0, delays="")
        base.update(k); rows.append(base)
    p = 101
    for app in ("V06", "V09"):
        for b in range(1, 6):
            cells = ["C", "W"]; R.shuffle(cells)
            for o in cells:
                add(unit=f"E9A-{app}-{o}-b{b}", part="A", app=app, block=b, cell_order=o, product=f"EXP-{p}", formulation=1, seed=SEEDS[b-1])
            p += 1
    for b in range(1, 4):
        cells = [(o, s) for o in "CW" for s in ("R1", "R2")]; R.shuffle(cells)
        for o, s in cells:
            add(unit=f"E9A-control-{o}-{s}-b{b}", part="Actl", app="control", block=b, cell_order=o, strategy=s, product=f"EXP-{120+b}", seed=SEEDS[b-1])
    q = 200
    for app in ("V06", "V07", "V08"):
        for b in range(1, 6):
            cells = [(c, n, pr) for c in ("shared", "separate") for n in (2, 4) for pr in ("P1", "P2")]; R.shuffle(cells)
            for c, n, pr in cells:
                add(unit=f"E9B-{app}-{c}-n{n}-{pr}-b{b}", part="B", app=app, block=b, conversation=c, tasks=n, profile=pr, product=f"EXP-{q}", formulation=R.randint(1, 4),
                    seed=SEEDS[b-1], slots=4, delay_ms=2000, delays=json.dumps([round(R.uniform(0.5, 3.5), 2) for _ in range(8)]) if pr == "P2" else "")
                q += 1
    with open(H / "manifest_planned.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print({k: sum(r["part"] == k for r in rows) for k in ("A", "Actl", "B")}, "tasks B", sum(r["tasks"] for r in rows if r["part"] == "B"))

if __name__ == "__main__":
    main()
