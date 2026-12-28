"""Tests: (1) explicit enumeration and existence tests give the same reachable sets on random bipartite graphs; (2) the independent
enumerator reproduces the frozen strict rule on the development traces; (3) blind scripts never open label files."""
import pathlib, random, re, sys, csv
H = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "scripts")); import enum_e1 as E
def test_reach():
    rnd = random.Random(5)
    for _ in range(400):
        n = rnd.randint(1, 6); adj = [sorted(rnd.sample(range(n), rnd.randint(0, n))) for _ in range(n)]; c = [0]; ms = E.matchings(adj, n, 10**6, c); rs = E.reach_exact(adj, n)
        assert (rs is None) == (not ms); assert rs is None or rs == [{m[i] for m in ms} for i in range(n)]
def test_dev_agreement():
    R = list(csv.DictReader(open(H / "data/observed/study4_dev/sets.csv"))); a = {(r["unit"], r["call_flow"]): (r["class"], r["candidates"]) for r in R if r["mode"] == "impl_strict"}; b = {(r["unit"], r["call_flow"]): (r["class"], r["candidates"]) for r in R if r["mode"] == "full"}
    assert a == b and len(a) == 475
def test_no_leak():
    for f in ("enum_e1.py", "e1_real.py", "e1_witness.py", "e1_synth.py", "e2_censor.py"):
        p = H / "scripts" / f
        if p.exists(): assert not re.search(r"reference|registers|private|gt7|hook|egress|evidence_", p.read_text().split('"""', 2)[2]), f
tests = [test_reach, test_no_leak]
if (H / "data/observed/study4_dev/sets.csv").is_file(): tests.append(test_dev_agreement)
for t in tests: t(); print("ok", t.__name__)
