"""Phase 14 planned manifest (evaluator-private), deterministic, seed 14002.
3 applications x tasks {2,4} x requested steps {2,3} x 5 blocks = 60 batches, 180 tasks; shared conversation, common start, fixed 2 s
tool delay, as in Study 4 (12B). Block seeds 503, 509, 521, 523, 541 (never used before). Records EXP-1130..1189 (smokes 1190..1192) exist in the Phase 11
fixture and were never used. New wording (two formulations per length); same record and text for all tasks of a batch.
Order: per application, block by block; inside a block the four tasks x steps cells in random order."""
import csv, json, pathlib, random
H = pathlib.Path(__file__).resolve().parent
SEEDS = [503, 509, 521, 523, 541]
FORMS = {2: ["I'd like to know which company supplies item {p}. When you have the supplier's name, please look that name up in the catalogue search and tell me what comes back.",
             "Could you check who the supplier of {p} is, and then use the supplier's name as a search term in the product catalogue? I need both the supplier and the search results."],
         3: ["I'd like to know which company supplies item {p}. When you have the supplier's name, please look that name up in the catalogue search. Then tell me whether the first item in those results is in stock.",
             "Could you check who the supplier of {p} is, and then use the supplier's name as a search term in the product catalogue? After that, let me know the stock availability of the first product the search returned."]}
EXPECT = ["lookup_supplier", "search_products", "lookup_product"]
FIELDS = ["order", "unit", "arm", "app", "block", "conversation", "tasks", "profile", "product", "formulation", "seed", "slots", "delay_ms", "delays", "prompts", "arrivals", "roles", "fault", "model", "steps"]
def row(order, unit, arm, app, block, n, product, f, seed, steps):
    return dict(order=order, unit=unit, arm=arm, app=app, block=block, conversation="shared", tasks=n, profile="P1", product=product, formulation=f + 1, seed=seed, slots=4, delay_ms=2000, delays="",
                prompts=json.dumps([FORMS[steps][f].format(p=product)] * n), arrivals="", roles="", fault="F0", model="M1", steps=steps)
def main():
    R = random.Random(14002); rows = []; q = 1130
    for app in ("V08", "V06", "V07"):
        forms = {}
        for n in (2, 4):
            for s in (2, 3):
                fs = [0, 1, 0, 1, R.randrange(2)]; R.shuffle(fs)
                for b in range(1, 6): forms[b, n, s] = fs[b - 1]
        for b in range(1, 6):
            cells = [(n, s) for n in (2, 4) for s in (2, 3)]; R.shuffle(cells)
            for n, s in cells:
                rows.append(row(len(rows) + 1, f"val-{app}-s{s}-n{n}-b{b}", "val", app, b, n, f"EXP-{q}", forms[b, n, s], SEEDS[b - 1], s)); q += 1
    with open(H / "manifest14.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    sm = [row(i + 1, f"SMOKE14-{app}", "smoke", app, 0, 2, f"EXP-{1190 + i}", i % 2, 991, 2 + i % 2) for i, app in enumerate(("V08", "V06", "V07"))]
    with open(H / "manifest14_smoke.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(sm)
    import collections
    print(len(rows), sum(r["tasks"] for r in rows), sum(r["tasks"] * r["steps"] for r in rows), collections.Counter((r["app"], r["steps"], r["formulation"]) for r in rows))
if __name__ == "__main__": main()
