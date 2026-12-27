#!/usr/bin/env python
"""Planned manifest of 10B (evaluator-private): 120 main batches and 30 tool-name diagnostic batches."""
import csv, json, pathlib, random
H = pathlib.Path(__file__).resolve().parent
SEEDS = [211, 223, 227, 229, 233]; SEED = 10092
MAIN = ["What is the current inventory count for catalogue item {p}?",
        "Using the product catalogue, find how many pieces of {p} we have on hand.",
        "I need the available quantity of item {p}; please consult the product catalogue.",
        "Could you verify in the product catalogue how many units of {p} can be shipped today?"]
STOCK = ["How many units of product {p} are on hand according to the product catalogue?",
         "Please find the available quantity of catalogue item {p}."]
STATE = ["What is the status of catalogue record {p}?",
         "Please check whether catalogue record {p} is active."]
def main():
    R = random.Random(SEED); rows = []; q = 400
    for app in ("V06", "V07", "V08"):
        for b in range(1, 6):
            cells = [("main", c, n, pr) for c in ("shared", "separate") for n in (2, 4) for pr in ("P1", "P2")] + [("diag", "shared", n, "P1") for n in (2, 4)]
            R.shuffle(cells)
            for group, c, n, pr in cells:
                p = f"EXP-{q}"; q += 1
                if group == "main":
                    f = R.randrange(4); prompts = [MAIN[f].format(p=p)] * n; kinds = ["lookup"] * n
                else:
                    f = R.randrange(2); kinds = ["lookup", "status"] * (n // 2); R.shuffle(kinds)
                    prompts = [(STOCK if k == "lookup" else STATE)[f].format(p=p) for k in kinds]
                rows.append(dict(order=len(rows) + 1, unit=f"{'T' if group == 'main' else 'N'}-{app}-{c}-n{n}-{pr}-b{b}", group=group, app=app, block=b, conversation=c, tasks=n, profile=pr,
                                 product=p, formulation=f + 1, seed=SEEDS[b - 1], slots=4, delay_ms=2000, delays=json.dumps([round(R.uniform(0.5, 3.5), 2) for _ in range(8)]) if pr == "P2" else "",
                                 prompts=json.dumps(prompts), intended=json.dumps(kinds), model="M1"))
    with open(H / "manifest_planned.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    sm = []
    q = 950
    for app in ("V06", "V07", "V08"):
        for group in ("main", "diag"):
            p = f"EXP-{q}"; q += 1
            kinds = ["lookup", "lookup"] if group == "main" else ["status", "lookup"]
            prompts = [("Tell me the stock figure for {p} from the product catalogue." if k == "lookup" else "Report the record status of {p} from the catalogue.").format(p=p) for k in kinds]
            sm.append(dict(rows[0], order=len(sm) + 1, unit=f"SMOKE-{app}-{group}", group=group, app=app, block=0, conversation="shared", tasks=2, profile="P1", product=p, formulation=0, seed=101,
                           delays="", prompts=json.dumps(prompts), intended=json.dumps(kinds)))
    with open(H / "manifest_smoke.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sm[0])); w.writeheader(); w.writerows(sm)
    print("planned", len(rows), "main", sum(r["group"] == "main" for r in rows), "tasks", sum(r["tasks"] for r in rows), "smoke", len(sm))
if __name__ == "__main__":
    main()
