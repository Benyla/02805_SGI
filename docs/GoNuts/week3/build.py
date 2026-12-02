"""Week 3 · Team Hoppers — who holds the Marvel universe together, and is it the
characters who switch teams?

  1. Betweenness on the undirected giant component, and how surprising it is for
     each character's degree: z-score against 100 degree-preserving rewirings.
  2. Team memberships from each page's infobox ("alliances"). Do characters on
     many teams broker more than their degree predicts?
  3. Team homophily: do linked characters share a team more often than if the
     team lists were shuffled among characters?
  4. Removal attack: delete characters in order of degree, betweenness, number of
     teams, or at random, and watch the giant component.

Writes week3/hoppers.json for posts/week3.html.
"""
import collections
import json
import sys
from pathlib import Path

import networkx as nx
import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import DATA, dump, edges, nodes  # noqa: E402

N_NULL = 100
SEED = 5
LINES = 10   # teams drawn as metro lines


def main():
    rng = np.random.default_rng(SEED)
    N = {n["node_id"]: n for n in nodes()}
    ib = json.loads((DATA / "infobox.json").read_text())
    U = nx.Graph()
    U.add_nodes_from(N)
    U.add_edges_from(edges())
    gc = U.subgraph(max(nx.connected_components(U), key=len)).copy()
    order = sorted(gc)
    deg = dict(gc.degree())

    # ---------------------------------------------------- teams
    title2id = {k.replace("_", " "): k for k in N}
    teams = {}
    for k in N:
        ts = set()
        for t in (ib.get(k) or {}).get("teams", []):
            key = (t["target"] or t["label"]).strip()
            if key.replace(" ", "_") in N or key in title2id:
                continue        # a character listed as an 'alliance' is not a team
            ts.add(key)
        teams[k] = ts
    n_teams = {k: len(teams[k]) for k in N}
    has_box = {k for k in N if (ib.get(k) or {}).get("has_infobox")}

    # ---------------------------------------------------- 1. betweenness and its null
    bt = nx.betweenness_centrality(gc, normalized=True)
    null = {k: [] for k in order}
    for i in range(N_NULL):
        R = gc.copy()
        # connected swaps: every rewired copy keeps all 277 characters in one component,
        # so its betweenness is on the same footing as the observed one
        nx.connected_double_edge_swap(R, nswap=5 * R.number_of_edges(), seed=int(rng.integers(1e9)))
        b = nx.betweenness_centrality(R, normalized=True)
        for k in order:
            null[k].append(b.get(k, 0.0))
    z = {}
    for k in order:
        mu, sd = np.mean(null[k]), np.std(null[k])
        z[k] = float((bt[k] - mu) / sd) if sd > 0 else 0.0

    # ---------------------------------------------------- 2. do team hoppers broker?
    with_box = [k for k in order if k in has_box]
    rho_teams_z, p_teams_z = spearmanr([n_teams[k] for k in with_box], [z[k] for k in with_box])
    rho_teams_deg, _ = spearmanr([n_teams[k] for k in with_box], [deg[k] for k in with_box])
    rho_teams_bt, _ = spearmanr([n_teams[k] for k in with_box], [bt[k] for k in with_box])
    groups = collections.OrderedDict([("0", lambda t: t == 0), ("1–2", lambda t: 1 <= t <= 2),
                                      ("3–5", lambda t: 3 <= t <= 5), ("6+", lambda t: t >= 6)])
    by_group = []
    for g, f in groups.items():
        ks = [k for k in with_box if f(n_teams[k])]
        by_group.append({"g": g, "n": len(ks), "z_median": float(np.median([z[k] for k in ks])) if ks else None,
                         "z_mean": float(np.mean([z[k] for k in ks])) if ks else None,
                         "deg_median": float(np.median([deg[k] for k in ks])) if ks else None,
                         "z_pos_share": float(np.mean([z[k] > 2 for k in ks])) if ks else None})
    # partial: does team count predict z beyond degree? rank-regression residual
    from numpy.linalg import lstsq
    def ranks(v):
        return np.argsort(np.argsort(v)).astype(float)
    rt, rd, rz = ranks([n_teams[k] for k in with_box]), ranks([deg[k] for k in with_box]), ranks([z[k] for k in with_box])
    def resid(y, x):
        A = np.vstack([x, np.ones_like(x)]).T
        return y - A @ lstsq(A, y, rcond=None)[0]
    partial = float(np.corrcoef(resid(rt, rd), resid(rz, rd))[0, 1])

    # ---------------------------------------------------- 3. team homophily
    E_gc = list(gc.edges())
    def shared(a, b, T):
        return bool(T[a] & T[b])
    boxed_edges = [(a, b) for a, b in E_gc if teams[a] and teams[b]]
    obs_share = np.mean([shared(a, b, teams) for a, b in boxed_edges])
    keys = [k for k in order if teams[k]]
    nulls = []
    for _ in range(1000):
        perm = dict(zip(keys, rng.permutation([teams[k] for k in keys])))
        nulls.append(np.mean([bool(perm[a] & perm[b]) for a, b in boxed_edges]))
    nulls = np.array(nulls)
    homophily = {"edges": len(boxed_edges), "observed": float(obs_share), "null_mean": float(nulls.mean()),
                 "null_hi": float(np.percentile(nulls, 97.5)), "null_max": float(nulls.max()),
                 "ratio": float(obs_share / nulls.mean())}
    # linked pairs that share NO team: who are the cross-team links?

    # ---------------------------------------------------- 4. removal attack
    def attack(order_list):
        G = gc.copy()
        n0 = G.number_of_nodes()
        out = [1.0]
        for i, k in enumerate(order_list[:60]):
            G.remove_node(k)
            out.append(max((len(c) for c in nx.connected_components(G)), default=0) / n0)
        return out
    by_deg = sorted(order, key=lambda k: -deg[k])
    by_bt = sorted(order, key=lambda k: -bt[k])
    by_z = sorted(order, key=lambda k: -z[k])
    by_team = sorted(order, key=lambda k: (-n_teams[k], -deg[k]))
    rand_curves = [attack(list(rng.permutation(order))) for _ in range(20)]
    curves = {"degree": attack(by_deg), "betweenness": attack(by_bt), "surprise (z)": attack(by_z),
              "teams": attack(by_team), "random": list(np.mean(rand_curves, axis=0))}
    def at(c, n):
        return c[n]
    removal = {k: {"after10": at(v, 10), "after30": at(v, 30), "after60": at(v, 60)} for k, v in curves.items()}

    # ---------------------------------------------------- the metro map: top teams as lines
    team_size = collections.Counter(t for k in order for t in teams[k])
    lines = [t for t, _ in team_size.most_common(LINES)]
    stations = [k for k in order if teams[k] & set(lines)]
    stations.sort(key=lambda k: (-len(teams[k] & set(lines)), -z[k]))
    # ---------------------------------------------------- surprising brokers
    top_z = sorted(order, key=lambda k: -z[k])[:15]
    top_bt = sorted(order, key=lambda k: -bt[k])[:15]
    def detached(k):
        G = gc.copy()
        G.remove_node(k)
        comps = sorted(nx.connected_components(G), key=len, reverse=True)
        lost = [c for c in comps[1:]]
        return sum(len(c) for c in lost), [sorted(N[x]["name"] for x in c) for c in lost][:3]

    def card(k):
        dn, dg = detached(k)
        return {"id": k, "name": N[k]["name"], "deg": deg[k], "bt": bt[k], "z": z[k], "teams": sorted(teams[k]),
                "n_teams": n_teams[k], "null_mean": float(np.mean(null[k])),
                "nbr_top": [N[m]["name"] for m in sorted(gc[k], key=lambda m: -deg[m])[:6]],
                "detached": dn, "detached_groups": dg}
    out = {
        "params": {"null": N_NULL, "lines": LINES, "label_shuffles": 1000},
        "stats": {
            "nodes": len(N), "gc": gc.number_of_nodes(), "gc_edges": gc.number_of_edges(),
            "with_box": len(with_box), "with_teams": sum(1 for k in with_box if n_teams[k] > 0),
            "distinct_teams": len({t for k in N for t in teams[k]}),
            "rho_teams_z": float(rho_teams_z), "p_teams_z": float(p_teams_z), "rho_teams_deg": float(rho_teams_deg),
            "rho_teams_bt": float(rho_teams_bt), "partial": partial,
            "n_z2": sum(1 for k in order if z[k] > 2), "n_zm2": sum(1 for k in order if z[k] < -2),
            "max_teams": max(n_teams.values()),
        },
        "by_group": by_group, "homophily": homophily, "removal": removal, "curves": curves,
        "top_z": [card(k) for k in top_z], "top_bt": [card(k) for k in top_bt],
        "lines": [{"team": t, "size": team_size[t]} for t in lines],
        "stations": [{"id": k, "name": N[k]["name"], "lines": sorted(teams[k] & set(lines)), "z": z[k], "deg": deg[k],
                      "n_teams": n_teams[k]} for k in stations],
        "chars": [{"id": k, "name": N[k]["name"], "deg": deg[k], "bt": bt[k], "z": z[k], "t": n_teams[k],
                   "box": k in has_box} for k in order],
    }
    dump(out, HERE / "hoppers.json")
    s = out["stats"]
    print(s)
    print("groups", by_group)
    print("homophily", homophily)
    print("removal", {k: (round(v["after10"], 2), round(v["after30"], 2), round(v["after60"], 2)) for k, v in removal.items()})
    print("top z", [(c["name"], c["deg"], round(c["z"], 1), c["n_teams"]) for c in out["top_z"][:12]])
    print("lines", out["lines"])
    print("detach", [(c["name"], c["detached"], c["detached_groups"]) for c in out["top_z"][:12]])
    print("detach top bt", [(c["name"], c["detached"]) for c in out["top_bt"][:8]])


if __name__ == "__main__":
    main()
