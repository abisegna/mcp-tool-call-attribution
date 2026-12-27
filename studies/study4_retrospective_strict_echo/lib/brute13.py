"""Independent exhaustive oracle (no shared code with the matching filter): enumerates every bijection calls->slots and
histories->tasks that satisfies the edge tests, and derives task sets and ranking margins. Labels are never used."""
import itertools, math
def edges(calls, tasks, models, built, use_name=True, eps=0.05, recipients=None):
    slots, hist, _ = built; prop = {e[0]: e for m in models for e in m["emitted"]}
    ids = sorted(slots); E = [[x for x in ids if (not use_name or prop[x][1].endswith(c["name"])) and prop[x][2] == c["args"]
                               and models[slots[x][0]]["end"] <= c["start"] and c["result"] <= models[slots[x][1]]["start"]] for c in calls]
    F = []
    for h in hist:
        first, last = models[slots[h[0]][0]], models[slots[h[-1]][1]]; rep = recipients(tasks, h, last["text"])
        F.append([t for t, k in enumerate(tasks) if k["t0"] - eps <= first["start"] and last["end"] <= k["t1"] + eps and t in rep])
    return ids, E, F
def enumerate_maps(calls, tasks, models, built, recipients, limit=2_000_000):
    """set of complete call->task maps, or None when the enumeration limit is exceeded."""
    ids, E, F = edges(calls, tasks, models, built, recipients=recipients); slots, hist, _ = built
    if len(ids) != len(calls) or len(hist) != len(tasks): return set()
    hist_of = {x: k for k, h in enumerate(hist) for x in h}; count = [0]
    def cs(i, used):
        if i == len(calls): yield (); return
        for x in E[i]:
            if x not in used:
                for rest in cs(i + 1, used | {x}):
                    count[0] += 1
                    if count[0] > limit: raise OverflowError
                    yield (x,) + rest
    hs = [b for b in itertools.product(*F) if len(set(b)) == len(b)]
    out = set()
    try:
        for a in cs(0, frozenset()):
            for b in hs: out.add(tuple(b[hist_of[x]] for x in a))
    except OverflowError: return None
    return out
def cost(calls, tasks, m):
    return sum((round((c["start"] - tasks[t]["t0"]) * 1e6) ** 2 + round((tasks[t]["t1"] - c["result"]) * 1e6) ** 2) / 1e12 for c, t in zip(calls, m))
def margins(calls, tasks, maps):
    """[(best task, margin)] with the frozen tie-break: lowest cost rounded to 9 decimals, then the lexicographically first map."""
    best = min(maps, key=lambda m: (round(cost(calls, tasks, m), 9), m)); cb = cost(calls, tasks, best); out = []
    for i in range(len(calls)):
        alt = [cost(calls, tasks, m) for m in maps if m[i] != best[i]]
        out.append((best[i], min(alt) - cb if alt else math.inf))
    return out
