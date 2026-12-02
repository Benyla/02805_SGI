"""Week 2 · Old Money — is the Marvel universe rich-get-richer?

Barabási–Albert says hubs exist because newcomers link to whoever is already
popular. Usually you can only look at the final degree distribution and squint.
Marvel lets us do better: every character has a debut year (infobox), so we can
replay the universe in publication order and *measure* the attachment rule.

  1. Old money: who holds the in-links, by debut decade? (in-degree vs age)
  2. The attachment kernel (Jeong, Néda & Barabási 2003): for every link from a
     newer character to an older one, how many in-links did the target already
     have from characters that debuted before the newcomer? Compare with how many
     such targets were available: r(k) = observed / expected-under-uniform. Linear
     preferential attachment gives r(k) ∝ k; random attachment gives r(k) = 1.
  3. Nulls: (a) random debut order (same links, shuffled years) — how much "PA"
     you measure just because hubs are hubs; (b) uniform attachment — newcomers
     link to random older characters; (c) BA-style growth in real debut order.
  4. Time arrow: links are written by today's editors, not in 1962. How many
     point forward in time (an old page linking a newer character)?

Writes week2/oldmoney.json for posts/week2.html.
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import DATA, dump, edges, nodes  # noqa: E402

SEED = 11
N_NULL = 500
TRACK = 10   # characters shown in the ticker


def kernel(year, E, rng=None, kmax=40):
    """Attachment ratio r(k) from newer->older links, processing debut years in order.

    For each debut year t: existing = characters with debut < t; k_i(t) = in-links
    i has received from characters with debut < t. Every link from a character
    debuting in year t to an existing one is an 'attachment event'.
    Returns (k values, observed counts, expected counts under uniform choice).
    """
    by_year = collections.defaultdict(list)
    for n, y in year.items():
        by_year[y].append(n)
    out_links = collections.defaultdict(list)
    for a, b in E:
        if a in year and b in year:
            out_links[a].append(b)
    indeg = collections.Counter()
    existing = []
    obs = np.zeros(kmax + 1)
    exp = np.zeros(kmax + 1)
    for t in sorted(by_year):
        if existing:
            ks = np.array([min(indeg[i], kmax) for i in existing])
            hist = np.bincount(ks, minlength=kmax + 1)
            ex_set = set(existing)
            for a in by_year[t]:
                targets = [b for b in out_links[a] if b in ex_set]
                for b in targets:
                    obs[min(indeg[b], kmax)] += 1
                exp += hist * (len(targets) / len(existing))
        # links among this year's arrivals and to the past count from now on
        for a in by_year[t]:
            for b in out_links[a]:
                if year[b] <= t:
                    indeg[b] += 1
        existing.extend(by_year[t])
    return obs, exp


def fit_alpha(obs, exp, kmin=1, kmax=30):
    """Fit r(k) ~ k^alpha on log-log for k >= kmin with expected >= 1 (cumulative to tame noise)."""
    ks = np.arange(len(obs))
    # cumulative kernel (Jeong et al.): kappa(k) = sum_{k'<k} r(k')
    r = np.where(exp > 0, obs / np.maximum(exp, 1e-12), np.nan)
    mask = (ks >= kmin) & (ks <= kmax) & (exp >= 1)
    if mask.sum() < 4:
        return float("nan"), r
    x, yv = np.log(ks[mask]), np.log(np.maximum(r[mask], 1e-3))
    w = np.sqrt(exp[mask])
    A = np.vstack([x, np.ones_like(x)]).T * w[:, None]
    alpha = np.linalg.lstsq(A, yv * w, rcond=None)[0][0]
    return float(alpha), r


def main():
    rng = np.random.default_rng(SEED)
    ib = json.loads((DATA / "infobox.json").read_text())
    N = {n["node_id"]: n for n in nodes()}
    E = edges()
    year = {k: ib[k]["debut_year"] for k in N if ib.get(k) and ib[k]["debut_year"]}
    indeg = collections.Counter(b for a, b in E)
    dated = sorted(year)

    # ---------------------------------------------------- 1. old money
    rho, p_rho = spearmanr([year[k] for k in dated], [indeg[k] for k in dated])
    decades = collections.defaultdict(lambda: {"n": 0, "in": 0})
    for k in dated:
        d = (year[k] // 10) * 10
        decades[d]["n"] += 1
        decades[d]["in"] += indeg[k]
    tot_n, tot_in = len(dated), sum(indeg[k] for k in dated)
    dec_out = [{"decade": d, "n": v["n"], "in": v["in"], "share_chars": v["n"] / tot_n,
                "share_in": v["in"] / tot_in, "ratio": (v["in"] / tot_in) / (v["n"] / tot_n)}
               for d, v in sorted(decades.items())]
    sixties = next(d for d in dec_out if d["decade"] == 1960)

    # ---------------------------------------------------- 4. time arrow
    back = sum(1 for a, b in E if a in year and b in year and year[a] > year[b])
    fwd = sum(1 for a, b in E if a in year and b in year and year[a] < year[b])
    same = sum(1 for a, b in E if a in year and b in year and year[a] == year[b])
    fwd_examples = sorted([(year[b] - year[a], a, b) for a, b in E if a in year and b in year and year[a] < year[b]],
                          reverse=True)[:6]

    # ---------------------------------------------------- 2. the kernel
    obs, exp = kernel(year, E)
    alpha, r = fit_alpha(obs, exp)

    # ---------------------------------------------------- 3. nulls
    years_list = [year[k] for k in dated]
    a_shuffle = []
    for _ in range(N_NULL):
        perm = dict(zip(dated, rng.permutation(years_list)))
        o, e = kernel(perm, E)
        a_shuffle.append(fit_alpha(o, e)[0])
    # uniform attachment: each newer->older link re-targeted to a random older character
    def rewired(pa):
        by_year = collections.defaultdict(list)
        for n, y in year.items():
            by_year[y].append(n)
        out = []
        existing = []
        indeg_t = collections.Counter()
        for t in sorted(by_year):
            for a in by_year[t]:
                n_back = sum(1 for b in (bb for aa, bb in E if aa == a) if b in year and year[b] < t)
                if existing and n_back:
                    if pa:
                        w = np.array([indeg_t[i] + 1 for i in existing], float)
                        w /= w.sum()
                        picks = rng.choice(len(existing), size=min(n_back, len(existing)), replace=False, p=w)
                    else:
                        picks = rng.choice(len(existing), size=min(n_back, len(existing)), replace=False)
                    for j in picks:
                        out.append((a, existing[j]))
            for a in by_year[t]:
                for b in [bb for aa, bb in out if aa == a]:
                    indeg_t[b] += 1
            existing.extend(by_year[t])
        return out
    sims = {"uniform": [], "pa": []}
    sim_rho = {"uniform": [], "pa": []}
    sim_top_share = {"uniform": [], "pa": []}
    real_back = [(a, b) for a, b in E if a in year and b in year and year[a] > year[b]]
    ideg_back = collections.Counter(b for a, b in real_back)
    top10_share_real = sum(sorted((ideg_back[k] for k in dated), reverse=True)[:10]) / len(real_back)
    for kind in ("uniform", "pa"):
        for _ in range(60):
            Es = rewired(kind == "pa")
            o, e = kernel(year, Es)
            sims[kind].append(fit_alpha(o, e)[0])
            ideg = collections.Counter(b for a, b in Es)
            sim_rho[kind].append(spearmanr([year[k] for k in dated], [ideg[k] for k in dated])[0])
            sim_top_share[kind].append(sum(sorted((ideg[k] for k in dated), reverse=True)[:10]) / max(1, len(Es)))
    rho_back = spearmanr([year[k] for k in dated], [ideg_back[k] for k in dated])[0]

    def band(xs):
        xs = np.array([x for x in xs if np.isfinite(x)])
        return {"mean": float(xs.mean()), "lo": float(np.percentile(xs, 2.5)), "hi": float(np.percentile(xs, 97.5))}

    # ---------------------------------------------------- the ticker: in-degree "price" over time
    # price(i, y) = in-links to i from characters that debuted in or before year y
    years_axis = list(range(min(year.values()), max(year.values()) + 1))
    final_top = sorted(dated, key=lambda k: -indeg[k])[:TRACK]
    price = {}
    for k in final_top:
        src_years = sorted(year[a] for a, b in E if b == k and a in year)
        price[k] = [int(np.searchsorted(src_years, y, side="right")) for y in years_axis]
    # per-year snapshot for the replay: who was richest at the end of each decade
    leaders = []
    for y in range(1945, 2026, 5):
        best = sorted([k for k in dated if year[k] <= y],
                      key=lambda k: -sum(1 for a, b in E if b == k and a in year and year[a] <= y))[:5]
        leaders.append({"year": y, "top": [{"name": N[k]["name"], "debut": year[k],
                                           "k": sum(1 for a, b in E if b == k and a in year and year[a] <= y)} for k in best]})

    ks = list(range(len(obs)))
    out = {
        "params": {"null": N_NULL, "sims": 60, "seed": SEED},
        "stats": {
            "nodes": len(N), "dated": len(dated), "undated": len(N) - len(dated),
            "first_year": min(year.values()), "last_year": max(year.values()),
            "rho": float(rho), "p_rho": float(p_rho),
            "sixties_n": sixties["n"], "sixties_share_chars": sixties["share_chars"], "sixties_share_in": sixties["share_in"],
            "sixties_ratio": sixties["ratio"],
            "links_dated": back + fwd + same, "back": back, "fwd": fwd, "same": same,
            "fwd_share": fwd / (back + fwd + same),
            "events": int(obs.sum()), "alpha": alpha,
            "rho_back": float(rho_back), "top10_share_real": top10_share_real,
        },
        "nulls": {"shuffle": band(a_shuffle), "uniform": band(sims["uniform"]), "pa": band(sims["pa"]),
                  "rho_uniform": band(sim_rho["uniform"]), "rho_pa": band(sim_rho["pa"]),
                  "top10_uniform": band(sim_top_share["uniform"]), "top10_pa": band(sim_top_share["pa"]),
                  "shuffle_p": float((np.sum(np.array(a_shuffle) >= alpha) + 1) / (len(a_shuffle) + 1))},
        "kernel": [{"k": k, "obs": float(obs[k]), "exp": float(exp[k]),
                    "r": (float(obs[k] / exp[k]) if exp[k] > 0 else None)} for k in ks if exp[k] > 0],
        "decades": dec_out,
        "fwd_examples": [{"gap": g, "from": N[a]["name"], "from_year": year[a], "to": N[b]["name"], "to_year": year[b]}
                         for g, a, b in fwd_examples],
        "ticker": {"years": years_axis, "series": [{"id": k, "name": N[k]["name"], "debut": year[k], "final": indeg[k],
                                                     "price": price[k]} for k in final_top]},
        "leaders": leaders,
        "characters": [{"id": k, "name": N[k]["name"], "y": year[k], "in": indeg[k],
                        "debut": ib[k]["debut"][:90]} for k in dated],
    }
    dump(out, HERE / "oldmoney.json")
    s = out["stats"]
    print(f"dated {s['dated']}/{s['nodes']}  rho {s['rho']:.3f} (p {s['p_rho']:.1e})  60s {s['sixties_n']} chars {s['sixties_share_chars']:.2f} -> {s['sixties_share_in']:.2f} of in-links")
    print(f"links back {back} fwd {fwd} same {same}; events {s['events']}; alpha {alpha:.2f}")
    print("nulls", {k: (round(v['mean'], 2), round(v['lo'], 2), round(v['hi'], 2)) for k, v in out['nulls'].items() if isinstance(v, dict)}, "shuffle p", out["nulls"]["shuffle_p"])
    print("rho_back", rho_back, "top10 real", top10_share_real)
    print("kernel", [(d['k'], round(d['r'], 2)) for d in out['kernel'][:16]])
    print("leaders", [(l['year'], [t['name'] for t in l['top'][:3]]) for l in leaders[::3]])


if __name__ == "__main__":
    main()
