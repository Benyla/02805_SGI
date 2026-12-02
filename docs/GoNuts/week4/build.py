"""Week 4 · Time, Place or Thought? — what do the philosophers' communities follow?

The course's week-4 network: 1,444 philosophers born before 1900, linked when one
Wikipedia article links to another (weights = number of links, summed both ways).

  1. Partition the giant component three ways: Louvain (unweighted), Louvain
     (weighted) and Infomap. Louvain is run with 20 seeds, so every number has a
     seed spread, not one lucky run.
  2. Ask three "juries" which partition they recognise, with adjusted mutual
     information (AMI, chance-corrected: 0 = no better than shuffled labels):
        time    -> the century list a philosopher is on (all nodes)
        place   -> main language they wrote in (Wikidata P1412)
        thought -> philosophical movement (Wikidata P135)
     Each jury is scored on the nodes it has a label for, and again on the common
     subset that has all three, so coverage differences can't decide the verdict.
  3. Time travellers: philosophers sitting in a community whose median birth year
     is centuries away from their own. Who pulls them there?
  4. Inside one century (the 19th), where time is held fixed: does place or
     thought split the communities?

Writes week4/philosophers.json for posts/week4.html.
"""
import collections
import json
import random
import statistics
import sys
from pathlib import Path

import networkx as nx
import numpy as np
from sklearn.metrics import adjusted_mutual_info_score as ami

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import DATA, dump  # noqa: E402

SEEDS = list(range(20))
ERA_ORDER = ["centuries BC", "1st through 10th centuries", "11th through 14th centuries",
             "15th and 16th centuries", "17th century", "18th century", "19th century"]
ERA_SHORT = ["BC", "1st–10th c.", "11th–14th c.", "15th–16th c.", "17th c.", "18th c.", "19th c."]
ERA_MID = [-400, 600, 1250, 1500, 1650, 1750, 1850]   # fallback birth year when Wikidata has none
TRAVEL_YEARS = 500      # (kept for reference)
IQR_MARGIN = 300        # a traveller is born >= 300 years outside their community's middle half
MIN_COMM = 15


def load():
    rows = [l.rstrip("\n").split("\t") for l in open(DATA / "week4_philosophers_nodes.tsv", encoding="utf-8")
            if not l.startswith("#")]
    h = rows[0]
    nodes = {r[0]: dict(zip(h, r)) for r in rows[1:]}
    G = nx.Graph()
    G.add_nodes_from(nodes)
    for l in open(DATA / "week4_philosophers_edges.tsv", encoding="utf-8"):
        if l.startswith("#") or l.startswith("source\t"):
            continue
        a, b, w = l.rstrip("\n").split("\t")
        w = int(w)
        if a == b:
            continue
        if G.has_edge(a, b):
            G[a][b]["weight"] += w
        else:
            G.add_edge(a, b, weight=w)
    return nodes, G


def wikidata_labels(nodes):
    """birth year, main language, main movement per node_id (None when missing)."""
    path = DATA / "wikidata_philosophers.json"
    if not path.exists():
        return {}, {}
    wd = json.loads(path.read_text())
    people, L = wd["people"], wd["labels"]
    lang_freq = collections.Counter(L.get(q) for p in people.values() for q in p["languages"])
    mov_freq = collections.Counter(L.get(q) for p in people.values() for q in p["movement"])
    out = {}
    for nid, n in nodes.items():
        p = people.get(n["wikidata_id"])
        if not p:
            continue
        born = None
        if p.get("born"):
            try:
                neg = p["born"].startswith("-")
                y = int(p["born"].lstrip("+-")[:4])
                # the first fetch dropped the sign of BC dates; the century list is BC-safe
                if neg or n["era"] == "centuries BC":
                    y = -abs(y)
                born = y
            except ValueError:
                pass
        langs = [L.get(q) for q in p["languages"] if L.get(q)]
        # Latin was every European scholar's second language: only use it when it is all we know
        langs_main = [x for x in langs if x != "Latin"] or langs
        lang = max(langs_main, key=lambda x: lang_freq[x]) if langs_main else None
        movs = [L.get(q) for q in p["movement"] if L.get(q)]
        mov = max(movs, key=lambda x: mov_freq[x]) if movs else None
        out[nid] = {"born": born, "lang": lang, "mov": mov,
                    "langs": langs, "movs": movs}
    return out, {"lang_freq": lang_freq, "mov_freq": mov_freq}


def louvain(G, seed, weight=None):
    return nx.community.louvain_communities(G, weight=weight, seed=seed)


def infomap_partition(G, seed=1):
    import infomap
    im = infomap.Infomap(f"--two-level --silent --seed {seed} --num-trials 10")
    idx = {n: i for i, n in enumerate(G)}
    rev = {i: n for n, i in idx.items()}
    for a, b in G.edges():
        im.add_link(idx[a], idx[b])
    im.run()
    comm = collections.defaultdict(set)
    for node in im.tree:
        if node.is_leaf:
            comm[node.module_id].add(rev[node.node_id])
    return list(comm.values())


def as_labels(parts, order):
    lab = {}
    for i, c in enumerate(sorted(parts, key=len, reverse=True)):
        for n in c:
            lab[n] = i
    return [lab[n] for n in order]


def main():
    nodes, G = load()
    gc = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    order = sorted(gc)
    wd, freqs = wikidata_labels(nodes)
    era = {n: ERA_ORDER.index(nodes[n]["era"]) for n in order}
    born = {n: (wd.get(n, {}).get("born") if wd.get(n, {}).get("born") is not None
                and abs(wd[n]["born"] - ERA_MID[era[n]]) < 700 else ERA_MID[era[n]]) for n in order}
    has_wd_born = sum(1 for n in order if wd.get(n, {}).get("born") is not None)
    lang = {n: wd.get(n, {}).get("lang") for n in order}
    mov = {n: wd.get(n, {}).get("mov") for n in order}
    subf = {n: (nodes[n]["subfields"].split(";")[0].strip() or None) for n in order}

    # ---------------------------------------------------- partitions
    runs = {"louvain": [], "louvain_w": []}
    for s in SEEDS:
        runs["louvain"].append(louvain(gc, s))
        runs["louvain_w"].append(louvain(gc, s, "weight"))
    best = {k: max(v, key=lambda p: nx.community.modularity(gc, p, weight=None if k == "louvain" else "weight"))
            for k, v in runs.items()}
    infomap_parts = infomap_partition(gc)
    methods = {"louvain": best["louvain"], "louvain_w": best["louvain_w"], "infomap": infomap_parts}
    method_names = {"louvain": "Louvain", "louvain_w": "Louvain, weighted", "infomap": "Infomap"}

    def nmi_between(p1, p2):
        from sklearn.metrics import normalized_mutual_info_score as nmi
        return nmi(as_labels(p1, order), as_labels(p2, order))

    stability = {k: float(np.mean([nmi_between(a, b) for i, a in enumerate(v) for b in v[i + 1:]])) for k, v in runs.items()}
    agreement = {f"{a}|{b}": nmi_between(methods[a], methods[b]) for a in methods for b in methods if a < b}

    # ---------------------------------------------------- juries
    juries = {"time": era, "place": lang, "thought": mov}
    common = [n for n in order if lang[n] and mov[n]]

    def jury_score(parts, jury, subset=None):
        sub = [n for n in (subset or order) if jury[n] is not None]
        pl = dict(zip(order, as_labels(parts, order)))
        return ami([jury[n] for n in sub], [pl[n] for n in sub]), len(sub)

    scores = {}
    for m, parts in methods.items():
        scores[m] = {}
        for j, lab in juries.items():
            a_all, n_all = jury_score(parts, lab)
            a_com, n_com = jury_score(parts, lab, common)
            scores[m][j] = {"ami": a_all, "n": n_all, "ami_common": a_com, "n_common": n_com}
    # seed spread for Louvain
    seed_spread = {}
    for m in ("louvain", "louvain_w"):
        seed_spread[m] = {}
        for j, lab in juries.items():
            vals = [jury_score(p, lab)[0] for p in runs[m]]
            vals_c = [jury_score(p, lab, common)[0] for p in runs[m]]
            seed_spread[m][j] = {"min": min(vals), "max": max(vals), "mean": float(np.mean(vals)),
                                 "min_common": min(vals_c), "max_common": max(vals_c)}
    # null: Louvain on degree-preserving rewired copies of the network -> AMI with each jury
    null_ami = {j: [] for j in juries}
    for s_ in range(10):
        R = gc.copy()
        nx.double_edge_swap(R, nswap=10 * R.number_of_edges(), max_tries=10 ** 7, seed=s_)
        pr = louvain(R, s_)
        for j, lab in juries.items():
            null_ami[j].append(jury_score(pr, lab, common)[0])
    null_out = {j: {"mean": float(np.mean(v)), "max": float(np.max(v))} for j, v in null_ami.items()}
    # granularity-fair juries: every jury cut to its 7 most common labels (eras have 7)
    def topk(lab, k=7):
        cnt = collections.Counter(lab[n] for n in common if lab[n] is not None)
        keep = {x for x, _ in cnt.most_common(k)}
        return {n: (lab[n] if lab[n] in keep else None) for n in order}
    birth_bins = {n: int(np.searchsorted(np.percentile([born[m] for m in common], [100 / 7 * i for i in range(1, 7)]), born[n])) for n in order}
    fair = {}
    for j, lab in (("time", era), ("time_bins", birth_bins), ("place", topk(lang)), ("thought", topk(mov))):
        sub = [n for n in common if lab[n] is not None]
        fair[j] = {"ami": jury_score(methods["louvain"], lab, sub)[0], "n": len(sub),
                   "k": len({lab[n] for n in sub})}
    # Infomap seed range
    im_runs = [infomap_partition(gc, seed=s_) for s_ in range(1, 11)]
    seed_spread["infomap"] = {}
    for j, lab in juries.items():
        vals_c = [jury_score(p, lab, common)[0] for p in im_runs]
        vals = [jury_score(p, lab)[0] for p in im_runs]
        seed_spread["infomap"][j] = {"min": min(vals), "max": max(vals), "mean": float(np.mean(vals)),
                                     "min_common": min(vals_c), "max_common": max(vals_c)}

    # how much do the juries agree with each other? (on the common subset)
    jury_vs_jury = {f"{a}|{b}": ami([juries[a][n] for n in common], [juries[b][n] for n in common])
                    for a in juries for b in juries if a < b}

    # ---------------------------------------------------- inside the 19th century
    c19 = [n for n in order if era[n] == 6]
    pl = dict(zip(order, as_labels(methods["louvain"], order)))
    inside19 = {}
    for j, lab in (("place", lang), ("thought", mov), ("subfield", subf)):
        sub = [n for n in c19 if lab[n]]
        inside19[j] = {"ami": ami([lab[n] for n in sub], [pl[n] for n in sub]) if sub else None, "n": len(sub)}

    # ---------------------------------------------------- communities and travellers
    part = sorted(methods["louvain"], key=len, reverse=True)
    cid = {n: i for i, c in enumerate(part) for n in c}
    strength = dict(gc.degree(weight="weight"))
    comms = []
    for i, c in enumerate(part):
        years = sorted(born[n] for n in c)
        med = statistics.median(years)
        top = sorted(c, key=lambda n: -strength[n])[:8]
        lang_c = collections.Counter(lang[n] for n in c if lang[n])
        mov_c = collections.Counter(mov[n] for n in c if mov[n])
        era_c = collections.Counter(era[n] for n in c)
        comms.append({"id": i, "size": len(c), "median": med,
                      "q1": float(np.percentile(years, 25)), "q3": float(np.percentile(years, 75)),
                      "top": [nodes[n]["name"] for n in top], "hub": nodes[top[0]]["name"],
                      "langs": lang_c.most_common(4), "movs": mov_c.most_common(4),
                      "eras": [era_c.get(k, 0) for k in range(7)],
                      "lang_cov": sum(lang_c.values()), "mov_cov": sum(mov_c.values())})
    big = {c["id"] for c in comms if c["size"] >= MIN_COMM}
    travellers = []
    for n in order:
        c = comms[cid[n]]
        if c["id"] not in big:
            continue
        gap = born[n] - c["median"]
        outside_iqr = born[n] < c["q1"] - IQR_MARGIN or born[n] > c["q3"] + IQR_MARGIN
        n_inside = sum(1 for m in gc[n] if cid[m] == cid[n])
        is_hub = nodes[n]["name"] == c["hub"]
        if outside_iqr and gc.degree(n) >= 3 and n_inside >= 2 and not is_hub:
            inside = [(m, gc[n][m]["weight"]) for m in gc[n] if cid[m] == cid[n]]
            outside = [(m, gc[n][m]["weight"]) for m in gc[n] if cid[m] != cid[n]]
            travellers.append({
                "id": n, "name": nodes[n]["name"], "born": born[n], "era": ERA_SHORT[era[n]],
                "comm": c["id"], "comm_hub": c["hub"], "comm_median": c["median"], "gap": gap,
                "deg": gc.degree(n), "inside": len(inside), "outside": len(outside),
                "pulled_by": [{"name": nodes[m]["name"], "born": born[m], "w": w}
                              for m, w in sorted(inside, key=lambda x: -x[1])[:5]],
                "desc": nodes[n]["description"][:220],
            })
    travellers.sort(key=lambda t: -abs(t["gap"]))
    anchors = [{"name": c["hub"], "comm": c["id"], "median": c["median"],
                "born": born[next(n for n in part[c["id"]] if nodes[n]["name"] == c["hub"])]} for c in comms if c["id"] in big]
    # how many famous ancients get dragged forward vs moderns pulled back
    trav_back = sum(1 for t in travellers if t["gap"] < 0)
    trav_fwd = sum(1 for t in travellers if t["gap"] > 0)

    # ---------------------------------------------------- per-node payload for the river figure
    node_out = [{"id": n, "name": nodes[n]["name"], "c": cid[n], "y": born[n], "e": era[n],
                 "l": lang[n], "m": mov[n], "s": strength[n], "d": gc.degree(n),
                 "wd": wd.get(n, {}).get("born") is not None} for n in order]
    q = {k: nx.community.modularity(gc, p, weight=None if k != "louvain_w" else "weight") for k, p in methods.items()}
    lang_top = collections.Counter(lang[n] for n in order if lang[n]).most_common(10)
    out = {
        "params": {"seeds": len(SEEDS), "iqr_margin": IQR_MARGIN, "min_comm": MIN_COMM, "null_rewires": 10, "infomap_seeds": 10},
        "stats": {
            "nodes": len(nodes), "gc_nodes": gc.number_of_nodes(), "gc_edges": gc.number_of_edges(),
            "gc_weight": int(sum(w for _, _, w in gc.edges(data="weight"))),
            "with_born": has_wd_born, "with_lang": sum(1 for n in order if lang[n]),
            "with_mov": sum(1 for n in order if mov[n]), "common": len(common),
            "with_born_share": has_wd_born / len(order),
            "with_lang_share": sum(1 for n in order if lang[n]) / len(order),
            "with_mov_share": sum(1 for n in order if mov[n]) / len(order),
            "n19": len(c19), "travellers": len(travellers), "trav_back": trav_back, "trav_fwd": trav_fwd,
            "n_langs": len({lang[n] for n in order if lang[n]}), "n_movs": len({mov[n] for n in order if mov[n]}),
        },
        "methods": {k: {"name": method_names[k], "n_comm": len(p), "q": q[k],
                        "n_big": sum(1 for c in p if len(c) >= MIN_COMM),
                        "stability": stability.get(k)} for k, p in methods.items()},
        "null_rewired": null_out, "fair": fair, "anchors": anchors,
        "aristotle_inside": next((sum(1 for m in gc[n] if cid[m] == cid[n]) for n in order if nodes[n]["name"] == "Aristotle"), None),
        "agreement": agreement, "scores": scores, "seed_spread": seed_spread,
        "jury_vs_jury": jury_vs_jury, "inside19": inside19,
        "communities": comms, "travellers": travellers, "era_short": ERA_SHORT,
        "lang_top": lang_top, "nodes": node_out,
    }
    dump(out, HERE / "philosophers.json")
    print("methods", {k: (v["n_comm"], round(v["q"], 3), v["stability"] and round(v["stability"], 3)) for k, v in out["methods"].items()})
    print("coverage", {k: out["stats"][k] for k in ("with_born", "with_lang", "with_mov", "common")})
    for m, s in scores.items():
        print(m, {j: (round(v["ami"], 3), v["n"], round(v["ami_common"], 3)) for j, v in s.items()})
    print("jury vs jury", {k: round(v, 3) for k, v in jury_vs_jury.items()})
    print("inside 19th", inside19)
    print("null", null_out); print("fair", fair); print("infomap spread", seed_spread["infomap"])
    print("travellers", len(travellers), [(t["name"], t["born"], t["comm_hub"], round(t["comm_median"])) for t in travellers[:12]])


if __name__ == "__main__":
    main()
