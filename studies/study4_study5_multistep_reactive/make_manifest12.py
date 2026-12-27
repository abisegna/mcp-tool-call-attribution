"""Phase 12 planned manifests (evaluator-private). Deterministic.
12B: 3 applications x tasks {2,4} x requested calls {2,3} x 5 blocks = 60 batches, 180 tasks; shared conversation, common start,
fixed 2 s tool delay; block seeds 401, 409, 419, 421, 431; order randomised within application with seed 12002.
Records EXP-1000..1059 exist in the Phase 11 fixture and were never used before. Same record and same text for all tasks of a batch."""
import csv, itertools, json, pathlib, random
H = pathlib.Path(__file__).resolve().parent
SEEDS = [401, 409, 419, 421, 431]
FORMS = {2: ["Find the supplier of product {p} in the product catalogue. Then search the catalogue for that supplier's name and tell me which products match.",
             "Who supplies product {p}? Once you know the supplier, run a catalogue search with the supplier's name as the search text and list the matching products."],
         3: ["Find the supplier of product {p} in the product catalogue. Then search the catalogue for that supplier's name and tell me which products match. Finally look up the stock availability of the first matching product and report it.",
             "Who supplies product {p}? Once you know the supplier, run a catalogue search with the supplier's name as the search text and list the matching products. After that, check the stock availability of the first product in that list and report it."]}
# Each later call needs the result of the previous one (design changed after the first smokes: see deviations.md, D1).
EXPECT = ["lookup_supplier", "search_products", "lookup_product"]
FIELDS = ["order", "unit", "arm", "app", "block", "conversation", "tasks", "profile", "product", "formulation", "seed", "slots", "delay_ms", "delays", "prompts", "arrivals", "roles", "fault", "model", "steps"]
def row(order, unit, arm, app, block, n, product, f, seed, steps):
    return dict(order=order, unit=unit, arm=arm, app=app, block=block, conversation="shared", tasks=n, profile="P1", product=product, formulation=f + 1, seed=seed, slots=4, delay_ms=2000, delays="",
                prompts=json.dumps([FORMS[steps][f].format(p=product)] * n), arrivals="", roles="", fault="F0", model="M1", steps=steps)
def main():
    R = random.Random(12002); rows = []; q = 1000
    for app in ("V08", "V06", "V07"):
        cells = [(b, n, s) for b in range(1, 6) for n in (2, 4) for s in (2, 3)]
        forms = {}
        for n in (2, 4):
            for s in (2, 3):
                fs = [0, 1, 0, 1, R.randrange(2)]; R.shuffle(fs)
                for b in range(1, 6): forms[b, n, s] = fs[b - 1]
        R.shuffle(cells)
        for b, n, s in cells:
            rows.append(row(len(rows) + 1, f"multi-{app}-s{s}-n{n}-b{b}", "multi", app, b, n, f"EXP-{q}", forms[b, n, s], SEEDS[b - 1], s)); q += 1
    with open(H / "manifest12B.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    sm = []
    for i, app in enumerate(("V08", "V06", "V07")):
        for s in (2, 3):
            sm.append(row(len(sm) + 1, f"SMOKE12B-{app}-s{s}", "smoke", app, 0, 2, f"EXP-{1280 + len(sm)}", (i + s) % 2, 997, s))
    with open(H / "manifest12B_smoke.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(sm)
    import collections
    print(len(rows), sum(r["tasks"] for r in rows), collections.Counter((r["app"], r["steps"], r["formulation"]) for r in rows))
if __name__ == "__main__": main()

# ---------------------------------------------------------------- 12C
"""12C: 3 applications x {shared, separate} x 5 blocks = 30 pairs = 60 batches, 240 tasks. One record per pair (EXP-1100..1129).
Time unit rescaled per application (deviations D2): T = median time to the first client-visible response content with two
concurrent tasks in Study 3 (fixed delay): AnythingLLM 70 s, Chat UI 31 s, Flowise 54 s. Focal delays = {0.25,0.75,1.25,1.75,2.25} x T
(a random permutation over the five blocks of each application x conversation stratum), maximum wait = 1 x T, reaction 0.20 s.
Control copy time = a derangement of the stratum's focal delays + 0.20 s. Seed 12003: pair order, delays, derangement, member order."""
T_UNIT = {"V06": 70.0, "V07": 31.0, "V08": 54.0}; FRACTIONS = [0.25, 0.75, 1.25, 1.75, 2.25]; SEEDS_C = [433, 439, 443, 449, 457]
CTX = "Please check the stock availability of product {p} in the product catalogue."
FOCAL = "How many units of product {p} are currently available according to the product catalogue?"
FIELDS_C = FIELDS + ["pair", "member", "treatment", "focal_delay", "copy_time", "wait_max"]
def pair_rows(order, name, arm, app, conv, block, product, seed, focal, copy, first):
    out = []
    for k, tr in enumerate(first):
        out.append(dict(order=order + k, unit=f"{name}-m{k + 1}", arm=arm, app=app, block=block, conversation=conv, tasks=4, profile="P1", product=product, formulation=1, seed=seed, slots=4, delay_ms=2000, delays="",
                        prompts=json.dumps([CTX.format(p=product)] * 2 + [FOCAL.format(p=product)] * 2), arrivals="", roles=json.dumps(["p_context", "o_context", "focal", "p_copy"]), fault="F0", model="M1", steps=1,
                        pair=name, member=k + 1, treatment=tr, focal_delay=focal, copy_time=copy, wait_max=T_UNIT[app]))
    return out
def main_c():
    R = random.Random(12003); rows = []; q = 1100
    for app in ("V08", "V06", "V07"):
        pairs = []
        firsts = ["control", "adaptive"] * 5; R.shuffle(firsts)
        for conv in ("shared", "separate"):
            d = [f * T_UNIT[app] for f in FRACTIONS]; R.shuffle(d)
            while True:
                c = d[:]; R.shuffle(c)
                if all(x != y for x, y in zip(c, d)): break
            for b in range(1, 6): pairs.append((conv, b, d[b - 1], round(c[b - 1] + 0.20, 2)))
        R.shuffle(pairs)
        for (conv, b, fd, ct), fst in zip(pairs, firsts):
            rows += pair_rows(len(rows) + 1, f"pair-{app}-{conv}-b{b}", "pair", app, conv, b, f"EXP-{q}", SEEDS_C[b - 1], fd, ct, [fst, "adaptive" if fst == "control" else "control"]); q += 1
    with open(H / "manifest12C.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS_C); w.writeheader(); w.writerows(rows)
    sm = []
    for i, app in enumerate(("V08", "V06", "V07")):
        for tag, frac in (("early", 0.25), ("late", 2.25)):
            r = pair_rows(len(sm) + 1, f"SMOKE12C-{app}-{tag}", "smokepair", app, "shared", 0, f"EXP-{1290 + len(sm)}", 997, frac * T_UNIT[app], 0.2, ["adaptive"])[0]
            r["unit"] = f"SMOKE12C-{app}-{tag}"; sm.append(r)
    r = pair_rows(7, "SMOKE12C-V08-control", "smokepair", "V08", "separate", 0, "EXP-1297", 997, 0.75 * 54, 13.7, ["control"])[0]; r["unit"] = "SMOKE12C-V08-control"; sm.append(r)
    with open(H / "manifest12C_smoke.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS_C); w.writeheader(); w.writerows(sm)
    import collections
    print("12C", len(rows), sum(r["tasks"] for r in rows), collections.Counter((r["app"], r["member"], r["treatment"]) for r in rows))
if __name__ == "__main__": main_c()
