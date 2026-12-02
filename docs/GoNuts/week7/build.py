"""Week 7 · The Shadow Network — can you rebuild Marvel's link network from the
text alone?

Three readers of the 303 pages, each a week-7 tool:
  NER          spaCy en_core_web_sm entities, resolved to characters through an
               alias table built from Wikipedia itself (titles, redirects,
               infobox aliases and real names)
  dictionary   the same alias table matched directly in the text
  embeddings   all-MiniLM-L6-v2 page vectors (mean of ~180-word passages)
Each gives a "shadow" network:
  mention network     A -> B when A's page names B (NER or dictionary)
  co-mention network  A - B when they are named in the same sentence of any page
  semantic network    A - B when they are among each other's 5 nearest pages
We score every unordered pair of characters by each signal and ask how well it
recovers the real hyperlinks (AUC, precision at the size of the real network).
Then the honest test: 17 links were added to Wikipedia between the snapshot
(Aug 2026) and today (Dec 2026). Did the shadow network see them coming?

Writes week7/shadow.json for posts/week7.html.
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

import networkx as nx
import numpy as np
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "week1"))
from common import DATA, all_variants, dump, edges, nodes, pages, paragraphs, split_sentences, variant_regex  # noqa: E402

COMMON_WORDS = {"Storm", "Vision", "Beast", "Shocker", "Rogue", "Justice", "Speed", "Cable", "Bishop", "Angel",
                "Hope", "Nova", "Patriot", "Mercury", "Echo", "Blade", "Domino", "Gravity", "Force", "Box",
                "Dusk", "Solo", "Golem", "Ogre", "Puck", "Bug", "Mania", "Silk", "Leech", "Helix", "Enigma",
                "Kismet", "Magician", "Caretaker", "Guardian", "Nomad", "Paladin", "Redneck", "Ricochet", "Turbo",
                "Silencer", "Silhouette", "Hornet", "Outlaw", "Hybrid", "Inferno", "Gauntlet", "Firebird",
                "Empath", "Shear", "Toxyn", "Vindicator", "Powerhouse", "Gargoyle", "Ares", "Hercules", "Thor",
                "Phoenix", "Marvel", "Captain", "Doctor", "Agent", "Man", "Woman", "Girl", "Boy", "Kid"}


# mantle names whose main holder has no page among the 303 (Clint Barton is "Hawkeye (Clint Barton)")
# a name used inside a comic or film title: "Web of Spider-Man #125", "Spider-Man: Across the Spider-Verse"
TITLE_AFTER = re.compile(r"(?:\s*(?:vol\.?\s*\d+\s*)?#\s*\d|:\s+[A-Z]|\s+(?:Annual|Unlimited|Family|Team-Up|Vol\.)\b)")
AMBIGUOUS = {"Hawkeye", "Ronin", "Ghost Rider", "Captain Marvel", "Spider-Woman", "Human Torch", "White Tiger", "Iron Man", "Marvel Boy", "Nova", "Ms. Marvel", "Yellowjacket"}


def alias_table(N, P):
    """{surface form: node_id}, in priority order: page titles, then Wikipedia's own
    redirects, then infobox aliases and real names. A form claimed by two characters
    within one source is dropped; a later source never overrides an earlier one."""
    ib = json.loads((DATA / "infobox.json").read_text())
    redirects = json.loads((DATA / "redirects.json").read_text())
    title2id = {k.replace("_", " "): k for k in N}
    sources = []
    s1 = collections.defaultdict(set)
    # the page's own title (node id), which can differ from the label in the node file
    # ("Phoenix_Force" is labelled "Phoenix (Guardians of the Galaxy)")
    for k in N:
        t = re.sub(r"\s*\((character|comics|Marvel Comics|characters)\)$", "", k.replace("_", " ")).strip()
        if len(t) >= 4:
            s1[t].add(k)
    for k, vs in all_variants(list(N.values()), P).items():
        for v in vs:
            s1[v].add(k)
    sources.append(s1)
    s2 = collections.defaultdict(set)
    for r, tgt in redirects.items():
        if tgt in title2id and "(" not in r:
            if len(r) >= 4 and r[0].isupper() and r.lower() != r:
                s2[r].add(title2id[tgt])
    sources.append(s2)
    s3 = collections.defaultdict(set)
    for k in N:
        rec = ib.get(k) or {}
        for a in rec.get("aliases", []) + [rec.get("real_name") or ""]:
            a = re.sub(r"<.*?>|\[\d+\]|\(.*?\)|\"", "", a).strip()
            if 4 <= len(a) <= 40 and " " in a and a[0].isupper():
                s3[a].add(k)
    sources.append(s3)
    table = {}
    for src in sources:
        for form, ks in src.items():
            if form in table or form in COMMON_WORDS or form in AMBIGUOUS:
                continue
            if len(ks) == 1:
                table[form] = next(iter(ks))
    return table


def main():
    N = {n["node_id"]: n for n in nodes()}
    for k, n in N.items():   # show the page's real title where the node label disagrees with it
        if k == "Phoenix_Force":
            n["name"] = "Phoenix Force"
    ids = sorted(N)
    idx = {k: i for i, k in enumerate(ids)}
    P = pages()
    E = edges()
    U = nx.Graph()
    U.add_nodes_from(ids)
    U.add_edges_from(E)
    table = alias_table(N, P)
    by_node = collections.defaultdict(list)
    for s, k in table.items():
        by_node[k].append(s)
    rx = {k: variant_regex(v) for k, v in by_node.items()}

    # ---------------------------------------------------- dictionary reader
    sents = {k: [s for p in paragraphs(P[k]) for s in split_sentences(p)] for k in ids}
    para_of = {}
    mention_dict = collections.Counter()       # (A, B) -> mentions of B on A's page
    comention = collections.Counter()          # {B, C} named in one sentence (any page, B, C != page owner)
    dict_mentions = 0
    title_hits = [0]
    dict_surface = collections.Counter()
    for a in ids:
        for s in sents[a]:
            found = []
            for k, r in rx.items():
                hits = [m for m in r.finditer(s) if not TITLE_AFTER.match(s, m.end())]
                title_hits[0] += sum(1 for m in r.finditer(s)) - len(hits)
                if hits:
                    found.append(k)
            for k in found:
                if k != a:
                    mention_dict[(a, k)] += 1
                    dict_mentions += 1
            others = sorted(set(found) - {a})
            if 2 <= len(others) <= 4:              # rosters of 5+ are lists, not relations
                for i in range(len(others)):
                    for j in range(i + 1, len(others)):
                        comention[(others[i], others[j])] += 1

    # ---------------------------------------------------- NER reader
    ner = json.load(gzip.open(HERE / "cache" / "ner.json.gz", "rt", encoding="utf-8"))
    lab_count = collections.Counter()
    lab_resolved = collections.Counter()
    mention_ner = collections.Counter()
    resolved_names = collections.Counter()
    unresolved_person = collections.Counter()
    for a in ids:
        for pi, si, lab, text in ner.get(a, {}).get("ents", []):
            t = re.sub(r"(’s|'s)$", "", text).strip()
            t = re.sub(r"^the\s+", "", t, flags=re.I)
            lab_count[lab] += 1
            k = table.get(t)
            if k:
                lab_resolved[lab] += 1
                resolved_names[(t, lab)] += 1
                if k != a:
                    mention_ner[(a, k)] += 1
            elif lab == "PERSON":
                unresolved_person[t] += 1
    # how NER labels the characters it does find
    char_labels = collections.Counter()
    for (t, lab), c in resolved_names.items():
        char_labels[lab] += c
    tot_char = sum(char_labels.values())

    # ---------------------------------------------------- embeddings
    emb = np.load(HERE / "cache" / "emb.npz")
    eids = list(emb["ids"])
    V = emb["page"][[eids.index(k) for k in ids]]
    S = V @ V.T
    np.fill_diagonal(S, -1)
    knn = set()
    for i in range(len(ids)):
        for j in np.argsort(-S[i])[:5]:
            knn.add(tuple(sorted((ids[i], ids[j]))))

    # ---------------------------------------------------- pair scores and recovery
    pairs = [(ids[i], ids[j]) for i in range(len(ids)) for j in range(i + 1, len(ids))]
    y = np.array([U.has_edge(a, b) for a, b in pairs])
    def both(c, a, b):
        return c.get((a, b), 0) + c.get((b, a), 0)
    scores = {
        "dictionary mentions": np.array([both(mention_dict, a, b) for a, b in pairs], float),
        "NER mentions": np.array([both(mention_ner, a, b) for a, b in pairs], float),
        "co-mentions elsewhere": np.array([comention.get((a, b), 0) for a, b in pairs], float),
        "embedding similarity": np.array([S[idx[a], idx[b]] for a, b in pairs], float),
    }
    m_real = int(y.sum())
    rec = {}
    for name, sc in scores.items():
        jitter = sc + np.random.default_rng(0).random(len(sc)) * 1e-9
        top = np.argsort(-jitter)[:m_real]
        rec[name] = {"auc": float(roc_auc_score(y, sc)), "precision_at_m": float(y[top].mean()),
                     "nonzero": int((sc > 0).sum()) if name != "embedding similarity" else None}
    # the networks themselves
    def net_from(c, k=1):
        return {tuple(sorted(p)) for p, v in c.items() if v >= k}
    nets = {"dictionary mentions": net_from(mention_dict), "NER mentions": net_from(mention_ner),
            "co-mentions elsewhere": net_from(comention, 2), "embedding 5-NN": knn}
    real = {tuple(sorted(e)) for e in E}
    net_stats = {}
    for name, es in nets.items():
        inter = len(es & real)
        net_stats[name] = {"edges": len(es), "shared": inter, "precision": inter / len(es) if es else None,
                           "recall": inter / len(real), "jaccard": inter / len(es | real)}

    # combined score (rank average of the three text signals that don't use the page's own mentions)
    def ranks(v):
        return np.argsort(np.argsort(v)).astype(float) / len(v)
    combo = (ranks(scores["dictionary mentions"]) + ranks(scores["co-mentions elsewhere"]) + ranks(scores["embedding similarity"])) / 3
    rec["all three combined"] = {"auc": float(roc_auc_score(y, combo)),
                                 "precision_at_m": float(y[np.argsort(-combo)[:m_real]].mean()), "nonzero": None}

    # ---------------------------------------------------- shadow-only and link-only edges
    def clean_hit(r, s):
        return any(not TITLE_AFTER.match(s, m.end()) for m in r.finditer(s))

    def example(a, b):
        for page, other in ((a, b), (b, a)):
            for s in sents[page]:
                if rx.get(other) and clean_hit(rx[other], s) and len(s) < 320:
                    return {"page": N[page]["name"], "s": s[:260]}
        return None
    shadow_only = sorted([(both(mention_dict, a, b), a, b) for a, b in pairs if not U.has_edge(a, b) and both(mention_dict, a, b) > 0],
                         reverse=True)
    shadow_top = [{"a": N[a]["name"], "b": N[b]["name"], "mentions": c, "cos": float(S[idx[a], idx[b]]), "ex": example(a, b)}
                  for c, a, b in shadow_only[:14]]
    link_only = [(a, b) for a, b in real if both(mention_dict, a, b) == 0]
    link_only_ex = sorted(link_only, key=lambda e: -(U.degree(e[0]) + U.degree(e[1])))[:10]

    # ---------------------------------------------------- the future: links added since the snapshot
    # links added to Wikipedia after the snapshot, as re-derived by week 1's build
    new_pairs = {tuple(sorted(p)) for p in json.loads((ROOT / "week1" / "new_links.json").read_text())}
    new_pairs = {p for p in new_pairs if not U.has_edge(*p)}
    future = {}
    neg_mask = ~y
    pair_index = {p: i for i, p in enumerate(pairs)}
    for name, sc in list(scores.items()) + [("all three combined", combo)]:
        neg = sc[neg_mask]
        pct = []
        for p in new_pairs:
            v = sc[pair_index[p]]
            pct.append(float((neg < v).mean() + 0.5 * (neg == v).mean()))
        future[name] = {"median_percentile": float(np.median(pct)) if pct else None,
                        "share_above_tie": float(np.mean([x > 0.6 for x in pct])) if pct else None,
                        "share_top10pct": float(np.mean([x >= 0.9 for x in pct])) if pct else None}
    future_pairs = []
    for a, b in sorted(new_pairs):
        i = pair_index[(a, b)]
        pct_by = {}
        for name, sc in list(scores.items()):
            neg = sc[neg_mask]
            pct_by[name] = float((neg < sc[i]).mean() + 0.5 * (neg == sc[i]).mean())
        future_pairs.append({"a": N[a]["name"], "b": N[b]["name"], "pct_by": pct_by, "mentions": int(scores["dictionary mentions"][i]),
                             "comention": int(scores["co-mentions elsewhere"][i]), "cos": float(S[idx[a], idx[b]]),
                             "pct": float((combo[neg_mask] < combo[i]).mean())})

    out = {
        "stats": {
            "nodes": len(N), "edges": len(E), "pairs": len(pairs), "real_pairs": m_real,
            "aliases": len(table), "passages": int(emb["n_passages"]),
            "dict_mentions": dict_mentions, "title_mentions_dropped": title_hits[0], "ner_entities": sum(lab_count.values()),
            "ner_person": lab_count["PERSON"], "ner_resolved": sum(lab_resolved.values()),
            "char_as_person": char_labels["PERSON"] / tot_char, "char_as_org": char_labels["ORG"] / tot_char,
            "char_other": 1 - (char_labels["PERSON"] + char_labels["ORG"]) / tot_char,
            "person_resolved_share": lab_resolved["PERSON"] / lab_count["PERSON"],
            "new_links": len(new_pairs), "link_only": len(link_only),
            "new_named": sum(1 for a, b in new_pairs if scores["dictionary mentions"][pair_index[(a, b)]] > 0),
        },
        "char_labels": char_labels.most_common(8),
        "org_examples": [t for (t, lab), c in resolved_names.most_common() if lab == "ORG"][:12],
        "unresolved_person": unresolved_person.most_common(15),
        "recovery": rec, "nets": net_stats, "shadow_top": shadow_top,
        "link_only_examples": [{"a": N[a]["name"], "b": N[b]["name"]} for a, b in link_only_ex],
        "future": future, "future_pairs": future_pairs,
        "sim_examples": [{"name": N[k]["name"], "nn": [N[ids[j]]["name"] for j in np.argsort(-S[idx[k]])[:5]]}
                         for k in ["Spider-Man", "Storm_(Marvel_Comics)", "Doctor_Strange", "Black_Widow_(Natasha_Romanova)", "Nightmask"] if k in idx],
    }
    # graph for the overlay figure: real pairs, dictionary-shadow pairs
    deg = dict(U.degree())
    keep = [k for k in ids if deg[k] > 0 or any(k in p for p in nets["dictionary mentions"])]
    kidx = {k: i for i, k in enumerate(keep)}
    out["graph"] = {
        "nodes": [{"name": N[k]["name"], "d": deg[k]} for k in keep],
        "real": [[kidx[a], kidx[b]] for a, b in sorted(real) if a in kidx and b in kidx],
        "shadow": [[kidx[a], kidx[b]] for a, b in sorted(nets["dictionary mentions"]) if a in kidx and b in kidx],
    }
    dump(out, HERE / "shadow.json")
    print(json.dumps(out["stats"], indent=0))
    print("labels", out["char_labels"]); print("org ex", out["org_examples"])
    print("recovery", {k: (round(v["auc"], 3), round(v["precision_at_m"], 3)) for k, v in rec.items()})
    print("nets", net_stats)
    print("future", future); print("future pairs", future_pairs)
    print("shadow top", [(s["a"], s["b"], s["mentions"]) for s in shadow_top[:8]])
    print("unresolved person", out["unresolved_person"][:10])


if __name__ == "__main__":
    main()
