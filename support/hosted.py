"""Public checks for the two hosted-model workloads in Table 4."""
import csv
import hashlib
import json
import random
import subprocess
from collections import Counter, defaultdict

APPS = {"Chat UI": "V07", "Flowise": "V08"}


def one(rows, **fields):
    match, = [r for r in rows if all(r[k] == v for k, v in fields.items())]
    return match


def bootstrap(calls, seed, reps):
    """Use the frozen scorer's sorted cell order and paired whole-batch draws."""
    cells = defaultdict(list)
    by_unit = defaultdict(list)
    for row in calls:
        by_unit[row["unit"]].append(row)
    counts = {}
    for unit, batch in sorted(by_unit.items()):
        app = batch[0]["application"]
        cells[app, batch[0]["concurrent_requests"]].append(unit)
        strong = [r for r in batch if r["reference"] == "strong"]
        diff = sum((r["strict"] == "correct") - (r["sequential"] == "correct") for r in strong)
        counts[unit] = diff, len(strong)
    assert len(cells) == 4 and all(len(c) == 10 for c in cells.values())
    rng = random.Random(seed)
    dist = defaultdict(list)
    for _ in range(reps):
        num, den = Counter(), Counter()
        for (app, _level), cell in cells.items():
            for _unit in cell:
                delta, n = counts[rng.choice(cell)]
                num[app] += delta
                den[app] += n
        for app in APPS:
            dist[app].append(100 * num[app] / den[app])
    return {app: (round(v[int(.025 * reps)], 1), round(v[int(.975 * reps) - 1], 1))
            for app, values in dist.items() for v in [sorted(values)]}


def check_mixed(read, freeze):
    calls, req = read("calls_public"), read("requests")
    assert len(req) == 120 and len(calls) == len({r["call"] for r in calls}) == 362
    strong = [r for r in calls if r["reference"] == "strong"]
    assert len(strong) == 354
    assert sum(r["request_class"] == "unverifiable" for r in strong) == 42
    for app, code in APPS.items():
        subset = [r for r in strong if r["application"] == app]
        for n in ("2", "4"):
            group = [r for r in subset if r["concurrent_requests"] == n]
            cell = one(read("concurrency"), application=app, concurrent_requests=n)
            assert len(group) == int(cell["N_strong_calls"])
            assert sum(r["strict"] == "correct" for r in group) == int(cell["correct_strict"])
        for policy in ("strict", "sequential", "rank_strict_forced", "rank_strict_threshold"):
            ref = one(read("methods_by_scope"), scope="app=" + code, method=policy)
            for verdict in ("correct", "wrong"):
                assert sum(r[policy] == verdict for r in subset) == int(ref[verdict])
        exact = [r for r in req if r["app"] == code and r["completion_class"] == "exact_mixed"]
        chain = one(read("chains"), application=app, policy="strict", reads_grouping="any")
        assert len(exact) == int(chain["exact_mixed_requests"])
        assert sum(r["correct_strict"] == "3" for r in exact) == int(chain["whole_chain_attributed"])
        role = one(read("call_roles"), application=app, requests_scope="exact_mixed", call_role="search")
        assert sum(r["role"] == "search" and r["strict"] == "correct"
                   and r["request_class"] == "exact_mixed" for r in subset) == int(role["correct_strict"])
    exact = [r for r in strong if r["request_class"] == "exact_mixed"]
    assert len(exact) == 312
    assert sum(r["strict"] == "correct" for r in exact) == 243
    assert sum(r["role"] == "search" and r["strict"] == "correct" for r in exact) == 84
    assert sum(r["wrong_rank_strict_forced"] != "0" for r in req) == 22
    return bootstrap(calls, freeze["bootstrap_seed"], 10000)


def recount_hosted(folder, out):
    def read(table):
        with (folder / "tables" / (table + ".csv")).open(newline="") as src:
            return list(csv.DictReader(src))

    frozen, = folder.glob("FROZEN*.json")
    freeze = json.loads(frozen.read_text())
    for name, path in [("protocol.md", folder / "protocol.md"),
                       ("phase11/reference11.py", folder.parent / "study3_sequential/reference11.py")]:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == (freeze["files"] | freeze["external_frozen_files_used_unchanged"])[name], name
    mixed = folder.name.startswith("study11_")
    if mixed:
        intervals = check_mixed(read, freeze)
    else:
        subprocess.run(["bash", "reproduce.sh", str(out.resolve())], cwd=folder, check=True)
        with (out / "primary_recomputed.csv").open(newline="") as stream:
            intervals = {r["application"]: (float(r["ci95_low"]), float(r["ci95_high"]))
                         for r in csv.DictReader(stream)}
        assert bootstrap(read("calls_public"), freeze["bootstrap_seed"], 10000) == {
            app: intervals[app] for app in APPS}
    output = []
    for app, code in APPS.items():
        cells = [r for r in read("concurrency") if r["application"] == app]
        assert len(cells) == 2 and {r["concurrent_requests"] for r in cells} == {"2", "4"}
        assert all(int(r["batches_completed"]) == 10 for r in cells)
        primary = one(read("primary"), application=app)
        data = one(read("reconciliation_totals"), application=app)
        tasks = one(read("task_completion"), application=app, completion_class="any")
        turns = one(read("mechanism"), application=app, concurrent_requests="any")
        assert int(turns["groups_returned_completely_in_one_continuation"]) == int(tasks["requests"]) == 60
        for field in ("N_strong_calls", "correct_strict", "wrong_strict", "correct_sequential", "wrong_sequential"):
            assert int(primary[field]) == sum(int(r[field]) for r in cells)
        n = sum(int(r["N_strong_calls"]) for r in cells)
        correct = sum(int(r["correct_strict"]) for r in cells)
        assert n == int(data["reference_strong_corroborated"]) == int(tasks["strong_calls"])
        assert n + int(data["reference_weak"]) == int(primary["calls_all"])
        assert correct == int(tasks["correct_strict"])
        assert primary["wrong_strict"] == primary["correct_sequential"] == primary["wrong_sequential"] == "0"
        rate = round(100 * correct / n, 1)
        assert rate == float(primary["delta_points"])
        for kind in ("forced", "threshold"):
            method = "rank_strict_" + kind
            ref = one(read("methods_by_scope"), scope="app=" + code, method=method)
            row = one(read("abstention"), application=app, policy=method)
            assert row["strict_decisions_changed_or_dropped"] == "0"
            assert int(ref["correct"]) == correct + int(row["added_correct"])
            assert int(ref["wrong"]) == int(row["added_wrong"])
            assert int(row["strict_ambiguous_calls"]) + correct + int(row["calls_outside_model"]) == n
            if kind == "forced":
                added = int(row["added_correct"]), int(row["added_wrong"])
                assert sum(added) == int(row["strict_ambiguous_calls"])
            else:
                assert row["added_correct"] == row["added_wrong"] == "0"
        ci = float(primary["ci95_low"]), float(primary["ci95_high"])
        assert intervals[app] == ci, (app, intervals[app], ci)
        output.append([app, correct, n, rate, *ci,
                       "recomputed", *added])
    with (out / "table4.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["application", "strict_correct", "scored", "coverage_pct", "lo", "hi",
                         "interval_source", "forced_added_correct", "forced_added_wrong"])
        writer.writerows(output)
    print("Table 4 checked", output)
