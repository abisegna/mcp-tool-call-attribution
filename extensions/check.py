"""Recount Appendix C from derived records using the Python standard library."""
import csv
from pathlib import Path

def read(stem):
    with Path(__file__).with_name(stem + ".csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows or any(None in r or None in r.values() for r in rows):
        raise ValueError(stem)
    return rows

def total(rows, field):
    return sum(int(r[field]) for r in rows)

def check(condition, message):
    if not condition:
        raise ValueError(message)

abl = read("ablation")
full = [r for r in abl if r["scope"] == "all" and r["mode"] == "full"]
check(total(full, "N") == 1909, "C.1 sample size")
print("C.1  Calls across the four samples:", total(full, "N"))
loss = {r["condition"]: r for r in read("evidence_loss")}
for r in loss.values():
    check(int(r["calls"]) == sum(int(r[k]) for k in ("correct","false_consensus","withheld")), r)
random_views = [loss[k] for k in ("C3a","C3b","C3c","C3d")]
check(total(random_views,"views") == 16808 and total(random_views,"false_consensus")==0, "C.2 random")
check(int(loss["C3e"]["false_consensus"]) == 264, "C.2 paired")
print("C.2  Random views:", total(random_views,"views"), "Wrong links in constructed paired loss:", loss["C3e"]["false_consensus"])
for r in read("trusted_links"):
    check(int(r["ambiguous"]) == sum(int(r[k]) for k in ("proposal_only_resolved","initial_only_resolved","both_needed")), r)
    print("C.3  Study",r["study"],"coverage (%)",r["http_pct"],r["proposal_pct"],r["both_pct"])
clock = read("clock_sensitivity")
check(all(0 <= float(r[k]) <= 100 for r in clock for k in ("study3_pct","study6_pct")), "clock")
print("C.3  Study 6, backend ahead 100 ms (%):",next(r["study6_pct"] for r in clock if r["setting"]=="backend_ahead" and r["ms"]=="100"))
batches = read("restart_batches")
faults = [r for r in batches if r["fault"] != "none"]
check(len(batches)==270 and len(faults)==240 and all(r["fault_injected"]=="True" for r in faults), "C.4 sample")
for r in read("restart_summary"):
    if r["by"] not in ("fault","condition"):
        continue
    part = [b for b in batches if b["fault"] == r["level"]]
    if r["by"]=="condition":
        part = faults if r["level"]=="all faults" else [b for b in batches if b["fault"]=="none"]
    check(len(part)==int(r["batches"]) and sum(int(b["client_errors"])==0 for b in part)==int(r["batches_silent_to_clients"]),r)
    for k,j in (("correct","correct"),("false_consensus","false_consensus"),("ref_strong","scored_calls"),("withheld","withheld")):
        check(total(part,k)==int(r[j]),r)
    print("C.4 ", r["level"],total(part,"correct"),"/",total(part,"ref_strong"),"wrong",total(part,"false_consensus"))
for name,subset in [("scored", [b for b in faults if int(b["ref_strong"])]),("deciding", [b for b in faults if int(b["correct"])+int(b["false_consensus"])])]:
    check(total(subset,"false_consensus")==0,name)
    print(f"C.4  {name} batches: {len(subset)}, one-sided 95% upper bound: {100*(1-.05**(1/len(subset))):.1f}%")
by_app = read("nemo_by_app")
turns = read("nemo_turns")
methods = read("nemo_methods")
for r in by_app:
    if r["scope"]=="all":
        continue
    a = r["scope"].split("=")[1]
    grouped = next(t["replies_with_several_proposals"] for t in turns if t["app"]==a)
    m = next(t for t in methods if t["scope"]==r["scope"] and t["method"]=="strict")
    check((r["N"],r["correct_strict"],r["wrong_strict"])==(m["N"],m["correct"],m["wrong"]),a)
    print("C.5 ",a,"grouped replies",grouped,"correct",m["correct"],"/",m["N"],"wrong",m["wrong"])
