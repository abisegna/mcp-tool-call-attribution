"""DOCUMENTED REIMPLEMENTATION of CrossTrace intra-service (cross-thread) correlation: Phan et al., arXiv:2508.11342v1,
Algorithm 1 and Eqs. (1)-(5). No authors' code was found. Choices marked [U] are not specified in the paper.
crosstrace.py EVENTS OUT_JSON   (run with venv_tw: numpy, scipy, scikit-learn)"""
import itertools, json, math, pathlib, sys, time
import numpy as np
from scipy import stats
from sklearn.mixture import GaussianMixture
DELTA, D_CERT = 4.0, 0.2                                                     # paper values
VARIANTS = {"ct_mcp_end": ("end", "mcp"), "ct_mcp_res": ("result", "mcp"), "ct_role_end": ("end", "role"), "ct_role_res": ("result", "role"),
            "ct_pool_end": ("end", "pool"), "ct_pool_res": ("result", "pool")}

def spans(events, end_field, roles):
    ing = [(e["id"], e["start"], e["end"]) for e in events if e["kind"] == "ingress"]
    mcp = [(e["id"], e["start"], e[end_field]) for e in events if e["kind"] == "mcp" and e[end_field] is not None]
    if roles == "mcp": return ing, [mcp]
    model = [e for e in events if e["kind"] == "model" and e["end"] is not None]
    pick = lambda after: [(e["id"], e["start"], e["end"]) for e in model if roles == "pool" or e["after_tool"] == after]
    return ing, [pick(False), mcp, pick(True)]                                # call graph: model -> tool -> model

def delays(i, chain):
    d = [chain[0][1] - i[1]]
    d += [b[1] - a[2] for a, b in zip(chain, chain[1:])]
    return d + [i[2] - chain[-1][2]]

def structural(i, layers):
    inside = [[e for e in L if e[1] >= i[1] and e[2] <= i[2]] for L in layers]
    for chain in itertools.product(*inside):
        if len({c[0] for c in chain}) == len(chain) and min(delays(i, chain)) >= 0: yield chain

def means(ing, layers, roles):
    if roles != "pool":                                                       # Eq. (2): difference of averages
        a = lambda xs, k: float(np.mean([x[k] for x in xs]))
        mu = [a(layers[0], 1) - a(ing, 1)]
        mu += [a(layers[k + 1], 1) - a(layers[k], 2) for k in range(len(layers) - 1)]
        return mu + [a(ing, 2) - a(layers[-1], 2)]
    all_d = [delays(i, c) for i in ing for c in structural(i, layers)]          # ADAPTATION: one pool, Eq. (2) is undefined per role
    return [float(np.mean(col)) for col in zip(*all_d)] if all_d else None

def fit(x):
    """[U] normal / log-normal / exponential by maximum likelihood, kept if Kolmogorov-Smirnov p >= 0.05, lowest BIC; else GMM
    with 1..20 components by BIC (the paper also names Anderson-Darling and chi-square without a decision rule)."""
    x = np.asarray(x, float); best = None
    for dist, kw in ((stats.norm, {}), (stats.lognorm, {"floc": 0}), (stats.expon, {"floc": 0})):
        if dist is not stats.norm and x.min() <= 0: continue
        if len(np.unique(x)) < 2: break
        p = dist.fit(x, **kw)
        if stats.kstest(x, dist.cdf, args=p).pvalue < 0.05: continue
        bic = (len(p) - len(kw)) * math.log(len(x)) - 2 * dist.logpdf(x, *p).sum()
        if best is None or bic < best[0]: best = (bic, lambda v, d=dist, p=p: float(d.logpdf(v, *p)))
    if best: return best[1]
    X = x.reshape(-1, 1); models = [GaussianMixture(n, random_state=0).fit(X) for n in range(1, min(20, len(np.unique(x))) + 1)]
    g = min(models, key=lambda m: m.bic(X))
    return lambda v, g=g: float(g.score_samples([[v]])[0])

def means_per_batch(batch_of, ing, layers, roles):
    """Eq. (2) inside each batch, averaged with ingress-count weights (Phase 10, deviation 5c); pooled variant unchanged."""
    if roles == "pool": return means(ing, layers, roles)
    res, w = [], []
    for b in sorted({batch_of[i[0]] for i in ing}):
        I = [i for i in ing if batch_of[i[0]] == b]; L = [[e for e in l if batch_of[e[0]] == b] for l in layers]
        if all(L): res.append(means(I, L, roles)); w.append(len(I))
    return [float(x) for x in np.average(np.array(res), axis=0, weights=w)] if res else None

def run(events, variant, batch_of):
    t0 = time.time(); end_field, roles = VARIANTS[variant]; ing, layers = spans(events, end_field, roles)
    ing.sort(key=lambda i: (i[1], i[0]))
    mu = means_per_batch(batch_of, ing, layers, roles)
    if mu is None: return {"error": "no structurally valid candidate"}
    cands = {}                                                                # Step 1: adaptive thresholds, Eq. (1)
    for i in ing:
        cands[i[0]] = [c for c in structural(i, layers) if all(d <= DELTA * m for d, m in zip(delays(i, c), mu))]
    cds = lambda i, c: sum(abs(d - m) / m for d, m in zip(delays(i, c), mu) if m > 0)        # Eq. (3)
    ranked = {i[0]: sorted(cands[i[0]], key=lambda c: (cds(i, c), [x[0] for x in c])) for i in ing}   # [U] ties: opaque id
    top_use = {}
    for i in ing:
        if ranked[i[0]]:
            for s in ranked[i[0]][0]: top_use.setdefault(s[0], set()).add(i[0])
    high = []                                                                 # Step 2, Eq. (4)
    for i in ing:
        r = ranked[i[0]]
        if not r or any(len(top_use[s[0]]) > 1 for s in r[0]): continue
        if len(r) == 1: high.append(i); continue
        c0, c1 = cds(i, r[0]), cds(i, r[1])
        if c0 == 0 and c1 > 0 or c0 > 0 and (c1 - c0) / c0 >= D_CERT: high.append(i)
    base = high if len(high) >= 2 else [i for i in ing if ranked[i[0]]]        # [U] fall back when the high-certainty set is too small
    models = [fit(col) for col in zip(*[delays(i, ranked[i[0]][0]) for i in base])]           # Step 3
    pds = {i[0]: sorted(((sum(f(d) for f, d in zip(models, delays(i, c))), c) for c in cands[i[0]]), key=lambda z: (-z[0], [x[0] for x in z[1]])) for i in ing}   # Eq. (5)
    margin = lambda k: pds[k][0][0] - pds[k][1][0] if len(pds[k]) > 1 else float("inf")
    order = sorted((k for k in pds if pds[k]), key=lambda k: (-margin(k), k))                 # Step 4
    chosen, used = {}, {}
    for k in order:
        score, c = pds[k][0]
        clash = sorted({used[s[0]] for s in c if s[0] in used})
        if not clash:
            chosen[k] = c; used.update({s[0]: k for s in c}); continue
        group = clash + [k]                                                    # [U] conflict group: the holders of the top choice
        taken = {s for s, h in used.items() if h not in group}
        options = [[z for z in pds[g] if not {s[0] for s in z[1]} & taken] + [(None, ())] for g in group]
        best = None
        if math.prod(len(o) for o in options) <= 2_000_000:
            for combo in itertools.product(*options):
                ids = [s[0] for z in combo for s in z[1]]
                if len(ids) != len(set(ids)): continue
                key = (sum(z[0] is not None for z in combo), sum(z[0] for z in combo if z[0] is not None))     # [U] most served, then highest total
                if best is None or key > best[0]: best = (key, combo)
        if best is None: continue
        for g in group:
            for s in [s for s, h in used.items() if h == g]: del used[s]
            chosen.pop(g, None)
        for g, z in zip(group, best[1]):
            if z[1]: chosen[g] = z[1]; used.update({s[0]: g for s in z[1]})
    pos = 0 if roles == "mcp" else 1
    return {"ingress_to_mcp": {k: c[pos][0] for k, c in chosen.items()},
            "candidates": {k: {"cands": [(s, [x[0] for x in c]) for s, c in v[:20]], "chosen": [x[0] for x in chosen.get(k, ())]} for k, v in pds.items()},
            "mcp_position": pos, "high_certainty": len(high), "mu_us": mu, "seconds": round(time.time() - t0, 3)}

if __name__ == "__main__":
    data = json.loads(pathlib.Path(sys.argv[1]).read_text()); out = {}
    for app in sorted({b["app"] for b in data}):
        ev = [e for b in data if b["app"] == app for e in b["events"]]
        batch_of = {e["id"]: b["batch"] for b in data if b["app"] == app for e in b["events"]}
        for v in VARIANTS:
            try: out[f"{app}|{v}"] = run(ev, v, batch_of)
            except Exception as e: out[f"{app}|{v}"] = {"error": f"{type(e).__name__}: {e}"}
            r = out[f"{app}|{v}"]; print(app, v, r.get("error") or f"assigned {len(r['ingress_to_mcp'])} high {r['high_certainty']} in {r['seconds']} s", flush=True)
    pathlib.Path(sys.argv[2]).write_text(json.dumps(out))
