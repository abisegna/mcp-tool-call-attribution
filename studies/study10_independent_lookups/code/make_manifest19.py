"""Phase 19 manifest (evaluator-private), deterministic, design seed 31002 (a seed of the design, not of the hosted model).
2 applications (Chat UI V07, Flowise V08) x {2,4} concurrent requests x 10 blocks = 40 batches, 120 requests, 240 intended operations.
Each block holds the four cells in an order randomised here. One new shared conversation per batch, simultaneous start, identical text and product for
all requests of a batch, tool delay 2 s. Prompt: the independent prompt of the Phase 18 screening with only the product replaced.
Products EXP-3001..3040, one per batch, never used in any earlier manifest; price and specifications are served for each (checked below with the
laboratory tool code). Unit names carry the application in the second field (ind-V07-n2-b01), as the frozen reference script expects.
Field "seed" is 1019 for every batch (never used before): the runner passes it to the process that stands for the engine; the hosted model ignores it.
A constant value keeps one gateway process per machine for the whole collection, so that its request and cost caps cover all batches of that machine."""
import csv, json, pathlib, random, sys
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "phase11/work/synthetic_services")); import tools7
PROMPT = "What is the unit price of product {product_id}, and what are its technical specifications?"
FIELDS = ["order", "unit", "arm", "app", "block", "conversation", "tasks", "profile", "product", "formulation", "seed", "slots", "delay_ms", "delays", "prompts", "arrivals", "roles", "fault", "model", "steps"]
def main():
    R = random.Random(31002); rows = []; q = 3001
    for b in range(1, 11):
        cells = [(a, n) for a in ("V07", "V08") for n in (2, 4)]; R.shuffle(cells)
        for a, n in cells:
            p = f"EXP-{q}"; q += 1
            assert tools7.catalog("lookup_price", p, {}).startswith(f"price of {p}: ") and tools7.catalog("get_product_specs", p, {}).startswith(f"specifications of {p}: ")
            rows.append(dict(order=len(rows) + 1, unit=f"ind-{a}-n{n}-b{b:02d}", arm="ind", app=a, block=b, conversation="shared", tasks=n, profile="P1", product=p, formulation="independent", seed=1019, slots=4, delay_ms=2000,
                             delays="", prompts=json.dumps([PROMPT.format(product_id=p)] * n), arrivals="", roles="", fault="F0", model="M9", steps=2))
    with open(H / "manifest19.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    print(len(rows), sum(r["tasks"] for r in rows), {a: sum(r["tasks"] for r in rows if r["app"] == a) for a in ("V07", "V08")})
if __name__ == "__main__": main()
