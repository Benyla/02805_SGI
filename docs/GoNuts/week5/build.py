"""Week 5 · Frenemies — give every Marvel link a sign from the sentence that makes it.

Pipeline (week-5 tools only: tokens, concordance lines, word lists, n-grams):
  1. For each directed link A -> B, pull every sentence on A's page that names B
     (a one-line concordance per edge). Name variants come from the page title and
     the bracketed real name in the target's first sentence.
  2. Drop "roster" sentences that name 5+ characters: they list, they don't relate.
  3. Look for cue words within WINDOW tokens of the mention: hostile (enemy, fought,
     killed ...) vs friendly (ally, teammate, married, sister ...). Each sentence votes
     +1, -1 or 0. A pair's sign is the majority over both pages' sentences.
  4. Structural balance: is the enemy of my enemy my friend? For every triangle
     with three signed edges, ask how often the closing edge is positive, given the
     other two, and compare with 2,000 sign shuffles on the same triangles.
  5. Do enemies sit in different Louvain communities (unsigned network)?
  6. A hand-labelled random sample (handlabels.tsv) measures how often the word list
     gets the sign right.

Writes week5/frenemies.json for posts/week5.html and week5/sample_to_label.tsv.
"""
import collections
import random
import re
import sys
from pathlib import Path

import networkx as nx
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import all_variants, dump, edges, nodes, pages, paragraphs, split_sentences, variant_regex  # noqa: E402

WINDOW = 10        # tokens either side of the mention
ROSTER = 5         # sentences naming this many characters are rosters
SEED = 7
N_SHUFFLE = 2000

# --------------------------------------------------------------- word lists
HOSTILE = {
    "enemy", "enemies", "nemesis", "archenemy", "arch-enemy", "archnemesis", "arch-nemesis",
    "foe", "foes", "villain", "villains", "rival", "rivals", "rivalry", "adversary", "adversaries",
    "opponent", "opponents", "fight", "fights", "fought", "fighting", "battle", "battles", "battled",
    "battling", "attack", "attacks", "attacked", "attacking", "defeat", "defeats", "defeated",
    "kill", "kills", "killed", "killing", "murder", "murders", "murdered", "slay", "slain",
    "betray", "betrays", "betrayed", "kidnap", "kidnaps", "kidnapped", "capture", "captures",
    "captured", "hunt", "hunts", "hunted", "against", "vengeance", "revenge", "imprisoned",
    "manipulated", "possessed", "brainwashed", "stole", "clash", "clashes", "clashed", "confronts",
    "confronted", "assassinate", "assassinated", "nemeses", "torture", "tortured",
}
ALLY = {
    "ally", "allies", "allied", "alliance", "teammate", "teammates", "partner", "partners",
    "partnered", "partnership", "friend", "friends", "friendship", "best", "mentor", "mentors",
    "mentored", "protégé", "protege", "sidekick", "helps", "helped", "help", "aid", "aided",
    "rescue", "rescues", "rescued", "saves", "saved", "save", "joins", "joined", "join", "recruited",
    "recruits", "alongside", "together", "teams", "teamed", "co-founded", "founding", "trained",
    "trains", "student", "comrade", "comrades", "befriends", "befriended", "assist", "assisted",
    "protects", "protected", "member", "members", "leader", "leads", "led", "colleague", "squad",
    "teaming", "team-up", "team-ups", "teams-up", "assistance", "reunite", "reunites", "reunited",
    "re-connects", "reconnects", "aide", "bodyguard", "confidant", "loyal", "guardian",
}
ROMANCE = {
    "married", "marries", "marry", "marriage", "wife", "husband", "girlfriend", "boyfriend",
    "lover", "lovers", "romance", "romantic", "romantically", "kiss", "kissed", "kisses",
    "love", "loves", "loved", "engaged", "fiancée", "fiancee", "fiancé", "dating", "dated",
    "affair", "wedding", "spouse", "crush", "relationship", "relationships", "ex-wife", "ex-husband",
}
FAMILY = {
    "son", "daughter", "father", "mother", "brother", "sister", "sibling", "siblings", "twin",
    "cousin", "uncle", "aunt", "nephew", "niece", "grandfather", "grandmother", "grandson",
    "granddaughter", "half-brother", "half-sister", "stepfather", "stepmother", "parents",
    "clone", "adopted", "dad", "mom",
}
FRIENDLY = ALLY | ROMANCE | FAMILY
CATS_V1 = {"hostile": HOSTILE, "ally": ALLY, "romance": ROMANCE, "family": FAMILY}

# Version 2: only words that NAME a relationship ("his wife", "archenemy", "teammate").
# Version 1's action verbs (battled, helped, saved) mostly described a third character
# in the same sentence; a relationship noun next to a name rarely does.
HOSTILE_N = {
    "enemy", "enemies", "nemesis", "nemeses", "archenemy", "arch-enemy", "archenemies", "archnemesis",
    "arch-nemesis", "foe", "foes", "archfoe", "arch-foe", "adversary", "adversaries", "rival", "rivals",
    "antagonist", "antagonists", "villain", "villains", "killer", "murderer", "captor", "captors",
    "tormentor", "assassin",
}
ALLY_N = {
    "ally", "allies", "teammate", "teammates", "partner", "partners", "friend", "friends",
    "mentor", "mentors", "protégé", "protege", "sidekick", "sidekicks", "comrade", "comrades",
    "colleague", "colleagues", "student", "pupil", "bodyguard", "confidant", "confidante", "teacher",
}
ROMANCE_N = {
    "wife", "husband", "girlfriend", "boyfriend", "lover", "lovers", "fiancée", "fiancee", "fiancé",
    "spouse", "ex-wife", "ex-husband", "married", "widow", "widower",
}
FAMILY_N = {
    "son", "daughter", "father", "mother", "brother", "sister", "sibling", "siblings", "twin", "cousin",
    "uncle", "aunt", "nephew", "niece", "grandfather", "grandmother", "grandson", "granddaughter",
    "half-brother", "half-sister", "stepfather", "stepmother", "stepson", "stepdaughter", "children",
    "parents", "dad", "mom",
}
CATS_V2 = {"hostile": HOSTILE_N, "ally": ALLY_N, "romance": ROMANCE_N, "family": FAMILY_N}
WINDOW_V2 = 4      # chosen on the dev set (see README)

CATS = CATS_V1
INSTRUMENTS = {"loud": (CATS_V1, WINDOW), "strict": (CATS_V2, WINDOW_V2)}
TOKEN = re.compile(r"[A-Za-zÀ-ÿ'’\-]+")


def cue_hits(sentence, span, cats=None, window=None):
    """Cue words within WINDOW tokens of the character span (start, end)."""
    # cue words must be written in lower case: capitalised "Foes", "Nemesis" or "Friends"
    # are titles and names ("Lethal Foes", "Doctor Nemesis"), not relationships
    toks = [((m.group(0).strip("'’") if m.group(0) == m.group(0).lower() else "§"), m.start())
            for m in TOKEN.finditer(sentence)]
    if not toks:
        return {}
    # token index of the mention
    idx = [i for i, (_, s) in enumerate(toks) if span[0] <= s < span[1]]
    if not idx:
        idx = [min(range(len(toks)), key=lambda i: abs(toks[i][1] - span[0]))]
    cats = cats or CATS
    window = window if window is not None else (WINDOW_V2 if cats is CATS_V2 else WINDOW)
    lo, hi = max(0, idx[0] - window), min(len(toks), idx[-1] + window + 1)
    window = [t for t, _ in toks[lo:hi]]
    hits = {}
    for cat, words in cats.items():
        found = [w for w in window if w in words]
        if found:
            hits[cat] = found
    return hits


def vote(hits):
    h = len(hits.get("hostile", []))
    f = sum(len(hits.get(c, [])) for c in ("ally", "romance", "family"))
    return 1 if f > h else (-1 if h > f else 0)


def main():
    P = pages()
    N = {n["node_id"]: n for n in nodes()}
    E = edges()
    variants = all_variants(list(N.values()), P)
    regex = {k: variant_regex(v) for k, v in variants.items()}
    sents = {k: [s for p in paragraphs(P[k]) for s in split_sentences(p)] for k in N}

    def n_named(s):
        return sum(1 for r in regex.values() if r.search(s))

    # ------------------------------------------------ 1. one concordance line per edge
    rows, edges_with_sentence, roster_only, roster_sentences = [], 0, 0, 0
    for a, b in E:
        found = [(i, s, regex[b].search(s)) for i, s in enumerate(sents[a])]
        found = [f for f in found if f[2]]
        edges_with_sentence += bool(found)
        kept = 0
        for i, s, m in found:
            k = n_named(s)
            if k >= ROSTER:
                roster_sentences += 1
                continue
            kept += 1
            r = {"a": a, "b": b, "s": s, "span": m.span(), "named": k}
            for name, (cats, w) in INSTRUMENTS.items():
                h = cue_hits(s, m.span(), cats, w)
                r[name] = {"hits": h, "vote": vote(h)}
            rows.append(r)
        roster_only += bool(found) and not kept

    U = nx.Graph()
    U.add_nodes_from(N)
    U.add_edges_from(E)
    comm = nx.community.louvain_communities(U, seed=SEED)
    cid = {n: i for i, c in enumerate(sorted(comm, key=len, reverse=True)) for n in c}
    deg = dict(U.degree())
    nrng = np.random.default_rng(SEED)

    # ------------------------------------------------ 2-5. the same analysis per instrument
    def analyse(inst):
        votes = collections.defaultdict(lambda: [0, 0, 0])
        for r in rows:
            v = r[inst]["vote"]
            votes[tuple(sorted((r["a"], r["b"])))][0 if v > 0 else 1 if v < 0 else 2] += 1
        sign = {}
        for u, v in U.edges():
            p, m, _ = votes.get(tuple(sorted((u, v))), [0, 0, 0])
            sign[tuple(sorted((u, v)))] = 1 if p > m else (-1 if m > p else 0)
        signed = {k: s for k, s in sign.items() if s}
        edge_list = sorted(signed)
        base = np.array([signed[e] for e in edge_list])
        eidx = {e: i for i, e in enumerate(edge_list)}
        S = nx.Graph(edge_list)
        tri = [(tuple(sorted((u, v))), tuple(sorted((u, w))), tuple(sorted((v, w))))
               for u, v in S.edges() for w in set(S[u]) & set(S[v]) if u < v < w or (v < u and u < w and False)]
        tri = list({tuple(sorted(t)) for t in tri})
        tri_idx = np.array([[eidx[e] for e in t] for t in tri]).reshape(-1, 3)

        def census(sg):
            if not len(tri_idx):
                return np.zeros(4, int)
            return np.bincount((sg[tri_idx] < 0).sum(1), minlength=4)

        def closing(sg):
            out = {}
            sv = sg[tri_idx] if len(tri_idx) else np.zeros((0, 3))
            for name in ("pp", "pn", "nn"):
                num = den = 0
                for c in range(3):
                    o = sv[:, [j for j in range(3) if j != c]]
                    mask = {"pp": (o[:, 0] > 0) & (o[:, 1] > 0), "nn": (o[:, 0] < 0) & (o[:, 1] < 0),
                            "pn": o.sum(1) == 0}[name]
                    den += mask.sum()
                    num += (sv[mask, c] > 0).sum()
                out[name] = (num / den if den else float("nan"), int(den))
            return out

        def within(sg):
            res = {}
            for sgn in (1, -1):
                es = [e for e, x in zip(edge_list, sg) if x == sgn]
                res[sgn] = sum(cid[a] == cid[b] for a, b in es) / len(es) if es else float("nan")
            return res

        obs_c, obs_cl, obs_w = census(base), closing(base), within(base)

        # community-aware null: shuffle signs only among links of the same kind
        # (inside one community vs between two), so the null keeps "friends live
        # together" and asks whether triangles add anything beyond that
        inside = np.array([cid[a] == cid[b] for a, b in edge_list])
        def strat_perm():
            sg = base.copy()
            for mask in (inside, ~inside):
                idx = np.where(mask)[0]
                sg[idx] = nrng.permutation(base[idx])
            return sg
        ncl_s = {k: [] for k in ("pp", "pn", "nn")}
        for _ in range(N_SHUFFLE):
            c = closing(strat_perm())
            for k in ncl_s:
                ncl_s[k].append(c[k][0])
        nc, ncl, nw = [], {k: [] for k in ("pp", "pn", "nn")}, []
        for _ in range(N_SHUFFLE):
            sg = nrng.permutation(base)
            nc.append(census(sg))
            c = closing(sg)
            for k in ncl:
                ncl[k].append(c[k][0])
            nw.append(within(sg)[-1])
        nc = np.array(nc)
        labels = ["+++", "++−", "+−−", "−−−"]
        triads = [{"type": lab, "balanced": lab in ("+++", "+−−"), "observed": int(obs_c[i]),
                   "null_mean": float(nc[:, i].mean()), "null_lo": float(np.percentile(nc[:, i], 2.5)),
                   "null_hi": float(np.percentile(nc[:, i], 97.5))} for i, lab in enumerate(labels)]
        close = {}
        for k, (p, den) in obs_cl.items():
            arr = np.array(ncl[k], float)
            arr = arr[~np.isnan(arr)]
            mu = float(arr.mean()) if len(arr) else None
            close[k] = {"p_pos": None if np.isnan(p) else float(p), "n": den, "null_mean": mu,
                        "null_lo": float(np.percentile(arr, 2.5)) if len(arr) else None,
                        "null_hi": float(np.percentile(arr, 97.5)) if len(arr) else None,
                        "p_value": (float((np.sum(np.abs(arr - mu) >= abs(p - mu)) + 1) / (len(arr) + 1))
                                    if den and len(arr) else None)}
            a2 = np.array(ncl_s[k], float)
            a2 = a2[~np.isnan(a2)]
            if len(a2) and den:
                m2 = float(a2.mean())
                close[k].update({"cnull_mean": m2, "cnull_lo": float(np.percentile(a2, 2.5)),
                                 "cnull_hi": float(np.percentile(a2, 97.5)),
                                 "cp_value": float((np.sum(np.abs(a2 - m2) >= abs(p - m2)) + 1) / (len(a2) + 1))})
        tot = obs_c.sum()
        bal_null = (nc[:, 0] + nc[:, 2]) / np.maximum(nc.sum(1), 1)
        nw = np.array(nw, float)
        n_pos, n_neg = int((base > 0).sum()), int((base < 0).sum())
        examples = collections.defaultdict(list)
        for t in sorted(tri, key=lambda t: -sum(deg[x] for e in t for x in e)):
            k = labels[sum(1 for e in t if signed[e] < 0)]
            if len(examples[k]) < 5:
                examples[k].append({"nodes": sorted({x for e in t for x in e}),
                                    "edges": [[e[0], e[1], signed[e]] for e in t]})
        ppp = collections.Counter()
        for t in tri:
            if all(signed[e] > 0 for e in t):
                ppp.update({x for e in t for x in e})
        n_ppp = sum(1 for t in tri if all(signed[e] > 0 for e in t))
        return sign, votes, {
            "ppp_n": n_ppp,
            "ppp_top": [{"id": k, "name": N[k]["name"], "n": c} for k, c in ppp.most_common(8)],
            "pos": n_pos, "neg": n_neg, "unsigned": U.number_of_edges() - n_pos - n_neg,
            "neg_share": n_neg / max(1, n_pos + n_neg),
            "sentences_with_cue": sum(1 for r in rows if r[inst]["vote"]),
            "triangles": int(tot), "triads": triads, "closing": close, "examples": examples,
            "balance": {"observed": float((obs_c[0] + obs_c[2]) / tot) if tot else None,
                        "null_mean": float(bal_null.mean()),
                        "null_lo": float(np.percentile(bal_null, 2.5)),
                        "null_hi": float(np.percentile(bal_null, 97.5))},
            "community": {"within_pos": obs_w[1], "within_neg": obs_w[-1],
                          "null_neg_mean": float(np.nanmean(nw)),
                          "null_neg_lo": float(np.nanpercentile(nw, 2.5)),
                          "null_neg_hi": float(np.nanpercentile(nw, 97.5))},
        }

    results, signs, votes_by = {}, {}, {}
    for inst in INSTRUMENTS:
        signs[inst], votes_by[inst], results[inst] = analyse(inst)

    # ------------------------------------------------ 6. validation against hand labels
    def score_file(path, inst):
        cats, w = INSTRUMENTS[inst]
        conf, items = collections.Counter(), []
        for l in open(path, encoding="utf-8"):
            if l.startswith("source\t") or not l.strip():
                continue
            a, b, g, s_ = l.rstrip("\n").split("\t")[:4]
            m = regex[b].search(s_)
            h = cue_hits(s_, m.span(), cats, w) if m else {}
            pred = vote(h)
            conf[(int(g), pred)] += 1
            items.append({"a": a, "b": b, "gold": int(g), "pred": pred, "s": s_,
                          "cues": sorted({x for ws in h.values() for x in ws})})
        n = sum(conf.values())

        def prec(c):
            p = sum(v for (g, pp), v in conf.items() if pp == c)
            return conf[(c, c)] / p if p else None

        def rec(c):
            t = sum(v for (g, pp), v in conf.items() if g == c)
            return conf[(c, c)] / t if t else None
        def wilson(k, m, z=1.96):
            if not m:
                return None
            p = k / m
            d = 1 + z * z / m
            c = (p + z * z / (2 * m)) / d
            h = z * np.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / d
            return [float(c - h), float(c + h)]
        pp_n = sum(v for (g, p), v in conf.items() if p == 1)
        pn_n = sum(v for (g, p), v in conf.items() if p == -1)
        gold_counts = [sum(v for (g, p), v in conf.items() if g == c) for c in (-1, 0, 1)]
        return {"n": n, "accuracy": sum(conf[(c, c)] for c in (-1, 0, 1)) / n,
                "baseline": max(gold_counts) / n, "baseline_label": ["foe", "neither", "friend"][int(np.argmax(gold_counts))],
                "pos_right": conf[(1, 1)], "pos_n": pp_n, "neg_right": conf[(-1, -1)], "neg_n": pn_n,
                "precision_pos_ci": wilson(conf[(1, 1)], pp_n), "precision_neg_ci": wilson(conf[(-1, -1)], pn_n),
                "precision_neg": prec(-1), "recall_neg": rec(-1),
                "precision_pos": prec(1), "recall_pos": rec(1),
                "pred_neg": sum(v for (g, p), v in conf.items() if p == -1),
                "pred_pos": sum(v for (g, p), v in conf.items() if p == 1),
                "confusion": [[conf[(g, p)] for p in (-1, 0, 1)] for g in (-1, 0, 1)]}, items

    sets = {"dev": "handlabels_dev.tsv", "test": "handlabels.tsv", "strict_sample": "handlabels_strict.tsv"}
    validation = {inst: {k: score_file(HERE / f, inst)[0] for k, f in sets.items() if (HERE / f).exists()}
                  for inst in INSTRUMENTS}
    # pooled precision over everything we labelled (each set drawn at random from a different pool)
    pooled = {}
    for inst in INSTRUMENTS:
        conf = np.zeros((3, 3), int)
        for k in sets:
            if k in validation[inst]:
                conf += np.array(validation[inst][k]["confusion"])
        pooled[inst] = {"precision_neg": conf[0, 0] / conf[:, 0].sum() if conf[:, 0].sum() else None,
                        "precision_pos": conf[2, 2] / conf[:, 2].sum() if conf[:, 2].sum() else None,
                        "n_neg": int(conf[:, 0].sum()), "n_pos": int(conf[:, 2].sum()),
                        "wrong_sign_neg": int(conf[2, 0]), "none_neg": int(conf[1, 0]),
                        "wrong_sign_pos": int(conf[0, 2]), "none_pos": int(conf[1, 2]),
                        "n": int(conf.sum())}
    # the "label it yourself" game: every hand-labelled sentence with both verdicts
    game = []
    for k, f in sets.items():
        if not (HERE / f).exists():
            continue
        _, loud_items = score_file(HERE / f, "loud")
        _, strict_items = score_file(HERE / f, "strict")
        for li, si in zip(loud_items, strict_items):
            game.append({"a": N[li["a"]]["name"], "b": N[li["b"]]["name"], "s": li["s"], "gold": li["gold"],
                         "loud": li["pred"], "strict": si["pred"],
                         "cues": sorted(set(li["cues"]) | set(si["cues"])), "set": k})

    # ------------------------------------------------ human spot-check of the AI labels (optional)
    human = None
    hpath = HERE / "handlabels_human.tsv"
    if hpath.exists():
        ai = {}
        for l in open(HERE / "handlabels.tsv", encoding="utf-8"):
            if not l.startswith("source\t") and l.strip():
                a, b, g, s_ = l.rstrip("\n").split("\t")[:4]
                ai[s_] = int(g)
        pairs_h = []
        for l in open(hpath, encoding="utf-8"):
            if not l.startswith("source\t") and l.strip():
                a, b, g, s_ = l.rstrip("\n").split("\t")[:4]
                if s_ in ai and g.strip() in ("-1", "0", "1"):
                    pairs_h.append((int(g), ai[s_]))
        if pairs_h:
            n_h = len(pairs_h)
            po = sum(h == a for h, a in pairs_h) / n_h
            pe = sum((sum(h == c for h, _ in pairs_h) / n_h) * (sum(a == c for _, a in pairs_h) / n_h) for c in (-1, 0, 1))
            human = {"n": n_h, "agreement": po, "kappa": (po - pe) / (1 - pe) if pe < 1 else 1.0,
                     "loud": score_file(hpath, "loud")[0], "strict": score_file(hpath, "strict")[0]}

    # ------------------------------------------------ what the cues are (loud)
    cue_count = {c: collections.Counter() for c in CATS_V1}
    for r in rows:
        for c, ws in r["loud"]["hits"].items():
            cue_count[c].update(ws)
    top_cues = {c: cue_count[c].most_common(10) for c in CATS_V1}
    # most common hostile words that fired in sentences we labelled "no relation"
    false_hostile = collections.Counter()
    for gitem in game:
        if gitem["gold"] == 0 and gitem["loud"] == -1:
            false_hostile.update(w for w in gitem["cues"] if w in HOSTILE)

    # ------------------------------------------------ explorable payload (pairs)
    pair_rows = collections.defaultdict(list)
    for r in rows:
        pair_rows[tuple(sorted((r["a"], r["b"])))].append(r)

    def snip(r):
        s, (x, y) = r["s"], r["span"]
        lo, hi = max(0, x - 150), min(len(s), y + 150)
        return {"from": r["a"], "t": ("…" if lo else "") + s[lo:hi] + ("…" if hi < len(s) else ""),
                "l": r["loud"]["vote"], "s": r["strict"]["vote"],
                "cues": sorted({w for inst in INSTRUMENTS for ws in r[inst]["hits"].values() for w in ws})}
    pairs_out = []
    for u, v in U.edges():
        key = tuple(sorted((u, v)))
        rs = sorted(pair_rows.get(key, []), key=lambda r: (r["loud"]["vote"] == 0, len(r["s"])))
        pairs_out.append({"u": key[0], "v": key[1], "l": signs["loud"][key], "s": signs["strict"][key],
                          "n": len(rs), "ex": [snip(r) for r in rs[:3]]})
    nodes_out = [{"id": k, "name": N[k]["name"], "c": cid[k], "deg": deg[k]} for k in N]

    out = {
        "params": {"window_loud": WINDOW, "window_strict": WINDOW_V2, "roster": ROSTER,
                   "shuffles": N_SHUFFLE, "seed": SEED},
        "stats": {
            "nodes": len(N), "edges": len(E), "pairs": U.number_of_edges(),
            "edges_with_sentence": edges_with_sentence,
            "edges_with_sentence_share": edges_with_sentence / len(E),
            "edges_without_sentence": len(E) - edges_with_sentence,
            "roster_only": roster_only, "roster_sentences": roster_sentences,
            "sentences": sum(map(len, sents.values())), "edge_sentences": len(rows),
            "communities": len(comm), "modularity": float(nx.community.modularity(U, comm)),
            "labelled": len(game),
        },
        "results": results, "validation": validation, "pooled": pooled, "human_check": human,
        "top_cues": top_cues, "false_hostile": false_hostile.most_common(10),
        "lexicon": {"loud": {c: sorted(w) for c, w in CATS_V1.items()},
                    "strict": {c: sorted(w) for c, w in CATS_V2.items()}},
        "game": game, "nodes": nodes_out, "pairs": pairs_out,
    }
    dump(out, HERE / "frenemies.json")
    s = out["stats"]
    print(f"edges with sentence {s['edges_with_sentence']}/{s['edges']}, roster-only {s['roster_only']}")
    for inst, r in results.items():
        print(inst, "+", r["pos"], "−", r["neg"], "triangles", r["triangles"],
              {k: (v["p_pos"] and round(v["p_pos"], 3), v["n"], v["null_mean"] and round(v["null_mean"], 3),
                   v["p_value"], v.get("cnull_mean") and round(v["cnull_mean"], 3), v.get("cp_value")) for k, v in r["closing"].items()},
              "within_neg", round(r["community"]["within_neg"], 3),
              (round(r["community"]["null_neg_lo"], 3), round(r["community"]["null_neg_hi"], 3)))
    for inst, v in pooled.items():
        print("pooled", inst, v)


if __name__ == "__main__":
    main()
