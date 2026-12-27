#!/usr/bin/env python
"""In-memory checks of the decision core. No services."""
import random, sys
sys.dont_write_bytecode = True
from methods import decide, solutions
T = lambda a, b: {"t0": a, "t1": b, "flow": f"{a}-{b}"}
K = lambda s, o: {"start": s, "out": o}
M = lambda s, o: {"start": s, "out": o}
# two symmetric assignments stay ambiguous
calls, tasks = [K(5, 6), K(5, 6)], [T(0, 10), T(0, 10)]
models = [M(1, 2), M(1, 2), M(7, 8), M(7, 8)]
for lv in ("L", "G", "T"):
    assert [d[0] for d in decide(lv, calls, tasks, models)] == ["ambiguous", "ambiguous"], lv
# a global constraint breaks a local tie
calls, tasks = [K(1, 2), K(5, 6)], [T(0, 3), T(0, 10)]
assert [d[0] for d in decide("L", calls, tasks, [])] == ["ambiguous", "assigned"]
assert [d[:2] for d in decide("G", calls, tasks, [])] == [("assigned", 0), ("assigned", 1)]
# no solution never yields certainty
assert [d[0] for d in decide("G", [K(20, 21), K(1, 2)], [T(0, 3), T(0, 10)], [])] == ["incoherent", "incoherent"]
assert decide("T", [K(5, 6)], [T(0, 10)], [])[0][0] == "incoherent"
assert decide("G", [K(1, 2)], [T(0, 3), T(0, 3)], [])[0][0] == "one_to_one_violated"
# row order invariance with equal timestamps, and nesting: adding constraints adds no candidate
R = random.Random(1)
for _ in range(300):
    n = R.choice((2, 3, 4))
    tasks = [T(R.randint(0, 2), R.randint(8, 12)) for _ in range(n)]; calls = [K(c, c + R.randint(0, 1)) for c in (R.randint(2, 7) for _ in range(n))]
    models = [M(s, s + R.randint(0, 2)) for s in (R.randint(0, 9) for _ in range(2 * n))]
    g = set(solutions("G", calls, tasks, models)); t = set(solutions("T", calls, tasks, models))
    m = set(solutions("M", calls, tasks, models, lambda i, ch, tk: (i + sum(ch) + tk) % 3 != 0))
    assert m <= t <= g
    for i, d in enumerate(decide("G", calls, tasks, models)):
        assert d[0] != "assigned" or decide("L", calls, tasks, models)[i][2] >= 1
    p = list(range(len(models))); R.shuffle(p)
    assert set(solutions("T", calls, tasks, [models[i] for i in p])) == t
    q = list(range(n)); R.shuffle(q)
    assert set(tuple(s[q.index(i)] for i in range(n)) for s in solutions("T", [calls[i] for i in q], tasks, models)) == t
print("all checks passed")
