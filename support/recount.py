"""Offline recounts for the public inputs added after Study 6."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys

from hosted import recount_hosted

if not __debug__:
    raise RuntimeError("Run the checks without -O")

def rows(file):
    with file.open(newline="") as f:
        return list(csv.DictReader(f))

def verify(manifest):
    for line in manifest.read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        file = manifest.parent / name
        assert hashlib.sha256(file.read_bytes()).hexdigest() == expected, file

def run(script, *args):
    subprocess.run([sys.executable, str(script), *map(str, args)], check=True)

def same(output, expected):
    assert output.read_bytes() == expected.read_bytes(), expected
    print("reproduced", expected)

def study7(folder, out):
    arm = folder / "B"
    data = arm / "results"
    verify(arm / "pred/HASHES_predictions.sha256")
    run(arm / "check_catalogue.py")
    run(folder / "tests/test_rules13.py")
    for table in ("calls.csv", "tasks.csv"):
        shutil.copyfile(data / table, out / table)
    run(arm / "tables_B.py", out, arm / "catalogue_B.csv", data / "window_args.csv")
    for name in ("profile_gain.csv", "profile_methods.csv", "profile_tasks.csv"):
        same(out / name, data / name)
    pooled = {r["method"]: r for r in rows(out / "profile_methods.csv") if r["scope"] == "all"}
    for method, correct in (("strict", 206), ("sequential", 140)):
        r = pooled[method]
        assert (r["calls_strong"], int(r["correct"]), r["wrong"]) == ("273", correct, "0")

def study8(folder, out):
    code = folder / "recount"
    data = folder / "results"
    assert len(rows(data / "per_unit.csv")) == 270
    run(code / "rebuild_summary.py", out)
    same(out / "summary.csv", data / "summary.csv")
    run(code / "c1_fault_bounds.py", data / "per_unit.csv", out / "c1_fault_bounds.csv")
    same(out / "c1_fault_bounds.csv", code / "c1_fault_bounds.csv")

def checks(folder, out):
    by_model = defaultdict(list)
    for r in rows(folder / "granite_mistral7b/feasibility_checks.csv"):
        by_model[r["model"]].append(r)
    by_model["qwen2.5_7b"] = rows(folder / "qwen2.5_7b/feasibility_checks.csv")
    llama = folder / "llama3.2_3b_screening"
    records = rows(llama / "screening_checks.csv")
    by_model["llama3.2_3b"] = records
    executed = rows(llama / "manifest_executed_B_screening.csv")
    planned = rows(llama / "manifest_B_screen.csv")
    assert len(executed) == len(planned) == len(records) == 4
    assert {r["unit"] for r in executed} == {r["unit"] for r in planned} == {r["check"] for r in records}
    assert not any(int(r["multi_complete"]) for r in records)
    with (out / "checks.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["model", "checks", "captured", "proposing_replies", "grouped_replies"])
        for model, records in sorted(by_model.items()):
            assert len(records) == (4 if model == "llama3.2_3b" else 6)
            count = "calls_captured" if "calls_captured" in records[0] else "tool_calls_captured"
            totals = [sum(int(r[col]) for r in records) for col in
                      (count, "replies_with_proposals", "replies_with_several_proposals")]
            writer.writerow([model, len(records), *totals])
    same(out / "checks.csv", folder / "checks.csv")
    assert {r["app"] for r in by_model["qwen2.5_7b"] if int(r["multi_complete"])} == {"V07"}
    nemo = folder / "mistral_nemo"
    for src, dst in (("gain_by_app", "by_app"), ("methods", "methods"), ("turn_totals", "turns")):
        assert rows(nemo / (src + ".csv")) == rows(folder.parents[1] / "extensions" / ("nemo_" + dst + ".csv"))
    gains = rows(nemo / "gain_by_app.csv")
    for key in ["N", "correct_sequential", "correct_strict", "wrong_strict"]:
        assert int(gains[0][key]) == sum(int(r[key]) for r in gains[1:]), key
    print("Nemo descriptive aggregates checked against Appendix C and application totals")

def retrospective(folder, out):
    run(folder / "tests/test_enum.py")
    data = folder / "results"
    ref = rows(data / "per_run.csv")
    fields = list(ref[0])[:5]
    grouped = defaultdict(Counter)
    predictions = {"impl_strict": {}, "full": {}}
    for r in rows(data / "per_call.csv"):
        if r["gt_status"] != "strong":
            continue
        key = tuple(r[k] for k in fields)
        c = grouped[key]
        c["N"] += 1
        c["unique"] += r["status"] == "unique"
        c["correct"] += r["is_correct"] == "True"
        c["false_consensus"] += r["is_false_consensus"] == "True"
        c["multiple_origins"] += r["status"] == "multiple"
        c["other_abstention"] += r["status"] not in ("unique", "multiple")
        if r["mode"] in predictions:
            case = (r["dataset"], r["run_id"], r["observed_call_id"])
            pred = predictions[r["mode"]]
            assert case not in pred
            pred[case] = (r["status"], r["predicted_origin"], r["candidate_origin_count"])
    assert predictions["impl_strict"] == predictions["full"]
    assert len(predictions["full"]) == 1909
    print("Strict and enumerator decisions agree on 1,909 corroborated calls")
    with (out / "per_run.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(ref[0])
        for k, c in sorted(grouped.items()):
            writer.writerow([*k, *(c[name] for name in list(ref[0])[5:])])
    same(out / "per_run.csv", data / "per_run.csv")

def study9(folder, out):
    arm = folder / "A"
    data = arm / "results"
    verify(arm / "pred/HASHES_predictions.sha256")
    freeze = json.loads((folder / "FROZEN.json").read_text())
    manifest = (folder / "FROZEN_manifest.txt").read_bytes()
    assert hashlib.sha256(manifest).hexdigest() == freeze["manifest_sha256"]
    frozen = {name: digest for digest, name in
              (line.split(maxsplit=1) for line in manifest.decode().splitlines())}
    for name in ("protocol.md", "A/manifest_A.csv", "model_app.py", "versions.json"):
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == frozen[name]
    same(arm / "manifest_A.csv", folder.parent / "model_checks/qwen2.5_7b/manifest_A.csv")
    planned = rows(arm / "manifest_A.csv")
    executed = rows(folder / "manifest_executed_A.csv")
    batches = {r["unit"]: r for r in rows(data / "batches.csv")}
    assert len(planned) == len(executed) == len(batches) == 60
    assert len({r["unit"] for r in planned}) == 60
    for p, e in zip(planned, executed):
        b = batches[e["unit"]]
        assert p["order"] == e["planned_order"] and e["status"] == "completed"
        assert all(p[k] == e[k] for k in p.keys() & e.keys())
        assert all(b[k] == e[k] for k in b.keys() & e.keys())
    run(folder / "tests/test_rules13.py")
    subprocess.run([sys.executable, str(folder / "score.py"), "--from-scores", str(out)],
                   env=dict(os.environ, RS_SEED="27091"), check=True)
    for name in ("methods", "paired", "task_totals", "slot_uniqueness", "transitions",
                 "discordant", "coverage_risk_curve"):
        same(out / (name + ".csv"), data / (name + ".csv"))
    for name in ("calls", "batches", "tasks", "turns"):
        shutil.copyfile(data / (name + ".csv"), out / (name + ".csv"))
    # Reuse the collection specifications from the source package. The five
    # screening rows have no public call scores and stay out of this comparison.
    apps = [("V07", "Chat UI (PRIMARY)"), ("V06", "AnythingLLM (control)"),
            ("V08", "Flowise (control)")]
    specs = [f"Qwen2.5-7B x {label}|Qwen2.5-7B-Instruct|{app}|collection|{out}|{arm / 'manifest_A.csv'}"
             for app, label in apps]
    result = out / "model_app.csv"
    run(folder / "model_app.py", result, *specs)
    expected = [r for r in rows(folder / "model_app.csv") if r["phase"] == "collection"]
    assert rows(result) == expected and len(expected) == 3
    print("Study 9 collection rows match, including both transfer controls")


def tolerance(folder, out):
    verify(folder / "pred/HASHES.sha256")
    calls = folder.parents[1] / "study6_validation/results/calls.csv"
    run(folder / "scripts/timing_score.py", folder / "pred", calls, out)
    for name in ("timing_sensitivity", "timing_by_application", "timing_overlap", "mechanism"):
        same(out / (name + ".csv"), folder / (name + ".csv"))


if __name__ == "__main__":
    folder, out = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    verify(folder / "SHA256SUMS")
    {"study7_heterogeneous_requests": study7, "study8_restarts": study8,
     "study9_qwen7b_followup": study9, "timing_tolerance": tolerance,
     "study10_independent_lookups": recount_hosted,
     "study11_search_then_lookups": recount_hosted,
     "model_checks": checks, "retrospective_analyses": retrospective}[folder.name](folder, out)
