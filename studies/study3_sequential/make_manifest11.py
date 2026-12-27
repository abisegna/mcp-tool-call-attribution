"""Planned manifest of Phase 11 (evaluator-private). Deterministic (seed 11002). make_manifest11.py -> manifest_planned.csv, manifest_smoke.csv"""
import csv, itertools, json, pathlib, random
H = pathlib.Path(__file__).resolve().parent
SEED = 11002
S3_SEEDS = [307, 311, 313, 317, 331]
NEW = ["Can you tell me from the product catalogue what quantity of {p} is currently held?",
       "Before I place an order, check the product catalogue for the stock of item {p}.",
       "I would like to know the remaining units of {p}; the product catalogue should have it.",
       "Report the current availability of catalogue product {p}, using the catalogue tool."]
S1_FORMS = ["How many units of product {p} are currently available according to the product catalogue?",
            "Please check the product catalogue and tell me whether item {p} is in stock.",
            "Look up the stock level of catalogue product {p} and report it briefly.",
            "Is product {p} available right now? Use the product catalogue to find out."]
S2_FORMS = ["What is the current inventory count for catalogue item {p}?",
            "Using the product catalogue, find how many pieces of {p} we have on hand.",
            "I need the available quantity of item {p}; please consult the product catalogue.",
            "Could you verify in the product catalogue how many units of {p} can be shipped today?"]
APPS = ("V08", "V06", "V07")
FIELDS = ["order", "unit", "arm", "app", "block", "conversation", "tasks", "profile", "product", "formulation", "seed", "slots", "delay_ms", "delays", "prompts", "arrivals", "roles", "fault", "model"]
CELLS = list(itertools.product(("shared", "separate"), (2, 4, 8), ("P1", "P2")))

def main():
    R = random.Random(SEED); rows = []; q = [600]
    def product():
        p = f"EXP-{q[0]}"; q[0] += 1; return p
    def add(arm, app, tag, *, conv, n, prof, forms, f, seed, block=1, arrivals="", roles="", fault="F0", model="M1", p=None):
        p = p or product()
        rows.append(dict(order=len(rows) + 1, unit=f"{arm}-{app}-{tag}", arm=arm, app=app, block=block, conversation=conv, tasks=n, profile=prof, product=p, formulation=f + 1,
                         seed=seed, slots=4, delay_ms=2000, delays=json.dumps([round(R.uniform(0.5, 3.5), 2) for _ in range(32)]) if prof == "P2" else "",
                         prompts=json.dumps([forms[f].format(p=p)] * n), arrivals=arrivals, roles=roles, fault=fault, model=model))
    for app in APPS:
        # step 1: 40 batches per application = three complete blocks of 12 cells plus 4 cells drawn once
        plan = [(b, c) for b in (1, 2, 3) for c in R.sample(CELLS, 12)] + [(4, c) for c in R.sample(CELLS, 4)]
        for b, (conv, n, prof) in plan:
            add("main", app, f"{conv}-n{n}-{prof}-b{b}", conv=conv, n=n, prof=prof, forms=NEW, f=R.randrange(4), seed=S3_SEEDS[b - 1], block=b)
        # step 2a: staggered arrivals, 8 tasks, exponential inter-arrival, two intensities (40 batches over the three applications)
        for k, mean in enumerate((8.0, 24.0)):
            for j in range({"V08": (7, 6), "V06": (7, 7), "V07": (6, 7)}[app][k]):
                t = [0.0]
                for _ in range(7): t.append(round(t[-1] + R.expovariate(1 / mean), 3))
                add("stag", app, f"{'shared' if j % 2 == 0 else 'separate'}-ia{int(mean)}-b{j + 1}", conv="shared" if j % 2 == 0 else "separate", n=8, prof="P1", forms=NEW, f=R.randrange(4),
                    seed=S3_SEEDS[j % 5], block=j + 1, arrivals=json.dumps(t))
        # step 2b: adversarial client, separate conversations; (i) copy sent 0.2 s after the victim, (ii) adversary sends 0.2 s before
        for k, (kind, off, roles) in enumerate((("copy", [0.0, 0.2], ["victim", "adversary"]), ("early", [0.2, 0.0], ["victim", "adversary"]))):
            for j in range(7 if (app, k) != ("V07", 1) and (app, k) != ("V07", 0) else 6):
                add("adv", app, f"{kind}-b{j + 1}", conv="separate", n=2, prof="P1", forms=NEW, f=R.randrange(4), seed=S3_SEEDS[j % 5], block=j + 1, arrivals=json.dumps(off), roles=json.dumps(roles))
        # step 3: injected faults, 4 tasks, shared conversation, fixed delay
        cells = [(flt, j) for flt in ("BADJSON", "TMO", "E500") for j in range(1, 11)]; R.shuffle(cells)
        for flt, j in cells:
            add("fault", app, f"{flt}-b{j}", conv="shared", n=4, prof="P1", forms=NEW, f=(j - 1) % 4, seed=S3_SEEDS[(j - 1) % 5], block=j, fault=flt)
        # step 4 (AnythingLLM only): 2x2 formulations x model seeds of Studies 1 and 2; same products across the four cells
        if app == "V06":
            base = [(b, conv, n, R.randrange(4), product()) for b in range(1, 6) for conv in ("shared", "separate") for n in (2, 4)]
            seeds = {1: [101, 103, 107, 109, 113], 2: [211, 223, 227, 229, 233]}; forms = {1: S1_FORMS, 2: S2_FORMS}
            cells = [(fs, ss, x) for fs in (1, 2) for ss in (1, 2) for x in base]; R.shuffle(cells)
            for fs, ss, (b, conv, n, f, p) in cells:
                add("orig", app, f"F{fs}S{ss}-{conv}-n{n}-b{b}", conv=conv, n=n, prof="P1", forms=forms[fs], f=f, seed=seeds[ss][b - 1], block=b, p=p)
        # step 5: primary condition (shared, fixed delay) with the second model; 10 batches per application
        for j in range(10):
            add("model2", app, f"shared-n{(2, 4)[j % 2]}-b{j // 2 + 1}", conv="shared", n=(2, 4)[j % 2], prof="P1", forms=NEW, f=R.randrange(4), seed=S3_SEEDS[j // 2], block=j // 2 + 1, model="M2")
    with open(H / "manifest_planned.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    # smoke: separate products, seed 101, one batch per application and execution path (never scored)
    sm = []; qs = 1250
    def smoke(app, tag, n=2, arrivals="", roles="", fault="F0", model="M1", conv="shared"):
        nonlocal qs
        p = f"EXP-{qs}"; qs += 1
        sm.append(dict(order=len(sm) + 1, unit=f"SMOKE-{app}-{tag}", arm="smoke", app=app, block=0, conversation=conv, tasks=n, profile="P1", product=p, formulation=0, seed=101, slots=4, delay_ms=2000, delays="",
                       prompts=json.dumps([f"Give me the stock figure for {p} from the product catalogue."] * n), arrivals=arrivals, roles=roles, fault=fault, model=model))
    for app in APPS:
        smoke(app, "n8", n=8); smoke(app, "BADJSON", fault="BADJSON"); smoke(app, "TMO", fault="TMO"); smoke(app, "E500", fault="E500")
        smoke(app, "stag", arrivals="[0.0, 3.0]", conv="separate"); smoke(app, "M2", model="M2")
    with open(H / "manifest_smoke.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(sm)
    import collections
    print(len(rows), dict(collections.Counter(r["arm"] for r in rows)), "smoke", len(sm), "max product", q[0] - 1)
if __name__ == "__main__":
    main()
