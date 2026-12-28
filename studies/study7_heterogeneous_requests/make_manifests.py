"""Planned manifests of replica_strict (evaluator-private), deterministic.
Arm A (seed 27002): Study 6 matrix with model M5 = Qwen2.5-7B-Instruct: 3 applications x tasks {2,4} x requested steps {2,3} x 5 blocks = 60 batches, 180 tasks;
 identical requests in a batch, shared conversation, common start, 2 s tool delay, Study 6 wording. Block seeds 809, 811, 821, 823, 827. Records EXP-2001..2060.
 Six technical checks (smoke-only wording, records EXP-2091..2096, seed 857), never analysed.
Arm B (seed 27102): model M1 = Qwen2.5-3B-Instruct (Study 6), 3 applications x tasks {2,4} x steps {2,3} x 3 heterogeneity profiles = 36 batches, 108 tasks.
 H1 distinct products with pairwise distinct suppliers; H2 distinct products with the same supplier; H3 the same product asked with different wordings.
 Profile seeds 829 (H1), 839 (H2), 853 (H3). Records EXP-2101.. ; every record is used in one batch only. Order randomised inside each application.
None of these records or seeds occurs in any earlier manifest. Records above EXP-1299 are not in the stock table of the Phase 11 fixture (free records there are
too few): the supplier tool answers for any identifier and no requested step looks up the stock of the record itself."""
import csv, json, pathlib, random, collections, sys
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H / "lib")); import tools7
sup = lambda p: 1 + tools7.h(p, 7)
FORMS = {2: ["I'd like to know which company supplies item {p}. When you have the supplier's name, please look that name up in the catalogue search and tell me what comes back.",
             "Could you check who the supplier of {p} is, and then use the supplier's name as a search term in the product catalogue? I need both the supplier and the search results.",
             "Who supplies product {p}? Once you have that supplier's name, search the catalogue for it and give me the supplier together with the search output.",
             "For article {p}, first identify its supplier; next, enter the supplier's name into the catalogue search and report back what the search lists."],
         3: ["I'd like to know which company supplies item {p}. When you have the supplier's name, please look that name up in the catalogue search. Then tell me whether the first item in those results is in stock.",
             "Could you check who the supplier of {p} is, and then use the supplier's name as a search term in the product catalogue? After that, let me know the stock availability of the first product the search returned.",
             "Who supplies product {p}? Once you have that supplier's name, search the catalogue for it. Finally, check the stock of the first product that search lists and tell me.",
             "For article {p}, first identify its supplier; next, enter the supplier's name into the catalogue search; last, report whether the first listed product is available."]}
SMOKE = {2: "Please find out the supplier of product {p}; once you know the supplier name, run a catalogue search for that name and report what you find.",
         3: "Please find out the supplier of product {p}; once you know the supplier name, run a catalogue search for that name. Finally, tell me if the first product listed by that search is available."}
FIELDS = ["order", "unit", "arm", "app", "block", "conversation", "tasks", "profile", "product", "formulation", "seed", "slots", "delay_ms", "delays", "prompts", "arrivals", "roles", "fault", "model", "steps"]
def row(order, unit, arm, app, block, n, product, form, seed, steps, prompts, model):
    return dict(order=order, unit=unit, arm=arm, app=app, block=block, conversation="shared", tasks=n, profile="P1", product=product, formulation=form, seed=seed, slots=4, delay_ms=2000, delays="",
                prompts=json.dumps(prompts), arrivals="", roles="", fault="F0", model=model, steps=steps)
def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
def arm_a():
    R = random.Random(27002); rows = []; q = 2001; SEEDS = [809, 811, 821, 823, 827]
    for app in ("V08", "V06", "V07"):
        forms = {}
        for n in (2, 4):
            for s in (2, 3):
                fs = [0, 1, 0, 1, R.randrange(2)]; R.shuffle(fs)
                for b in range(1, 6): forms[b, n, s] = fs[b - 1]
        for b in range(1, 6):
            cells = [(n, s) for n in (2, 4) for s in (2, 3)]; R.shuffle(cells)
            for n, s in cells:
                p = f"EXP-{q}"; q += 1; f = forms[b, n, s]
                rows.append(row(len(rows) + 1, f"rep-{app}-s{s}-n{n}-b{b}", "rep", app, b, n, p, f + 1, SEEDS[b - 1], s, [FORMS[s][f].format(p=p)] * n, "M5"))
    write(H / "A/manifest_A.csv", rows); sm = []
    for i, (app, s) in enumerate((a, s) for a in ("V08", "V06", "V07") for s in (2, 3)):
        p = f"EXP-{2091 + i}"; sm.append(row(i + 1, f"SMOKERS-{app}-s{s}", "smoke", app, 0, 2, p, "smoke", 857, s, [SMOKE[s].format(p=p)] * 2, "M5"))
    write(H / "A/manifest_A_smoke.csv", sm); return rows
def arm_b():
    R = random.Random(27102); rows = []; cat = []; nxt = [2101]; SEED = {"H1": 829, "H2": 839, "H3": 853}
    def fresh(ok):
        while True:
            p = f"EXP-{nxt[0]}"; nxt[0] += 1
            if ok(p): return p
            skipped.append(p)
    skipped = []
    for app in ("V08", "V06", "V07"):
        cells = [(n, s, h) for n in (2, 4) for s in (2, 3) for h in ("H1", "H2", "H3")]; R.shuffle(cells)
        for k, (n, s, h) in enumerate(cells):
            if h == "H1":
                ps = []
                for _ in range(n): ps.append(fresh(lambda p: sup(p) not in {sup(x) for x in ps}))
                f = R.randrange(2); fi = [f] * n
            elif h == "H2":
                ps = [fresh(lambda p: True)]
                for _ in range(n - 1): ps.append(fresh(lambda p: sup(p) == sup(ps[0])))
                f = R.randrange(2); fi = [f] * n
            else:
                ps = [fresh(lambda p: True)] * n; fi = list(range(n)); R.shuffle(fi)
            unit = f"het-{app}-{h}-s{s}-n{n}"
            rows.append(row(len(rows) + 1, unit, "het", app, {"H1": 1, "H2": 2, "H3": 3}[h], n, ps[0], "+".join(str(x + 1) for x in fi), SEED[h], s, [FORMS[s][fi[i]].format(p=ps[i]) for i in range(n)], "M1"))
            for i in range(n): cat.append(dict(unit=unit, app=app, het_profile=h, tasks=n, steps=s, task_index=i, product=ps[i], supplier=f"Lab Supplier {sup(ps[i])}", formulation=fi[i] + 1))
    write(H / "B/manifest_B.csv", rows)
    with open(H / "B/catalogue_B.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(cat[0])); w.writeheader(); w.writerows(cat)
    (H / "B/records_skipped.txt").write_text("\n".join(skipped) + "\n")
    return rows, cat
if __name__ == "__main__":
    a = arm_a(); b, cat = arm_b()
    print("A", len(a), sum(r["tasks"] for r in a), "B", len(b), sum(r["tasks"] for r in b), collections.Counter(r["unit"].split("-")[2] for r in b))
