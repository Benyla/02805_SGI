"""Week 6 · Written Differently — does Wikipedia write Marvel's women through their
relationships, and its men through their fights?

Three week-6 representations of the same 303 pages, one question:
  1. Gender of each character from the page's own pronouns (she/her vs he/him),
     checked against Wikidata where Wikidata has it.
  2. Term contrast women vs men: log-odds ratio with an informative Dirichlet
     prior (Monroe, Colaresi & Quinn 2008), the statistic behind Scattertext.
     Names are filtered first (words capitalised in most of their uses).
  3. A relationship index per page: relationship words / (relationship + combat
     words). Women vs men, with a plain permutation test and one stratified by
     Louvain community (does it hold inside the same team?) and by page length.
  4. Word2Vec on the Marvel pages (course settings): a she–he axis from 12 word
     pairs. Where do relationship words and combat words fall on it? Five seeds.

Writes week6/written.json for posts/week6.html.
"""
import collections
import math
import re
import sys
from pathlib import Path

import networkx as nx
import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import DATA, all_variants, dump, edges, nodes, pages, paragraphs, split_sentences  # noqa: E402

SEED = 0
N_PERM = 5000
TOKEN = re.compile(r"[A-Za-z][A-Za-z'\-]*")
FEM = {"she", "her", "hers", "herself"}
MASC = {"he", "him", "his", "himself"}

RELATION = {
    # romance
    "married", "marry", "marries", "marriage", "wife", "husband", "girlfriend", "boyfriend", "lover",
    "lovers", "romance", "romantic", "romantically", "kiss", "kissed", "kisses", "love", "loves",
    "loved", "engaged", "fiancée", "fiancé", "fiance", "fiancee", "dating", "dated", "affair", "wedding",
    "spouse", "crush", "relationship", "relationships", "divorce", "divorced", "widow", "widower",
    "pregnant", "pregnancy", "seduce", "seduced", "seduces", "flirt", "flirts", "flirting", "ex-wife",
    "ex-husband", "boyfriends", "girlfriends", "honeymoon", "proposes", "proposed",
    # family
    "mother", "father", "son", "daughter", "sister", "brother", "sibling", "siblings", "twin", "twins",
    "baby", "child", "children", "parents", "family", "cousin", "aunt", "uncle", "niece", "nephew",
    "grandmother", "grandfather", "granddaughter", "grandson", "stepmother", "stepfather", "mom", "dad",
    "motherhood", "fatherhood", "orphan", "orphaned", "adopted", "birth",
}
COMBAT = {
    "fight", "fights", "fought", "fighting", "battle", "battles", "battled", "battling", "combat",
    "weapon", "weapons", "armor", "armour", "attack", "attacks", "attacked", "attacking", "defeat",
    "defeats", "defeated", "kill", "kills", "killed", "killing", "war", "warrior", "warriors", "army",
    "soldier", "soldiers", "military", "mission", "missions", "enemy", "enemies", "villain", "villains",
    "superpowers", "strength", "superhuman", "punch", "punches", "blast", "blasts", "sword", "shield",
    "gun", "guns", "explosion", "destroy", "destroyed", "destroys", "invasion", "assassin", "assault",
    "martial", "fighter", "fighters", "rampage", "slay", "slain", "clash", "clashes", "duel", "victory",
}
# pairs that define the she–he direction in embedding space
GENDER_PAIRS = [("she", "he"), ("her", "his"), ("herself", "himself"), ("woman", "man"), ("women", "men"),
                ("girl", "boy"), ("mother", "father"), ("daughter", "son"), ("sister", "brother"),
                ("queen", "king"), ("female", "male"), ("lady", "lord")]
GENDERED = {w for p in GENDER_PAIRS for w in p} | {"wife", "husband", "girlfriend", "boyfriend", "aunt",
                                                    "uncle", "niece", "nephew", "grandmother", "grandfather",
                                                    "granddaughter", "grandson", "stepmother", "stepfather",
                                                    "mom", "dad", "widow", "widower", "fiancée", "fiancé",
                                                    "girls", "boys", "ladies", "sisters", "brothers", "daughters",
                                                    "sons", "mothers", "fathers", "queens", "kings", "hers",
                                                    "him", "motherhood", "fatherhood", "lords"}


def tokens(text):
    return TOKEN.findall(text)


def gender_from_pronouns(text):
    t = [w.lower() for w in tokens(text)]
    f = sum(1 for w in t if w in FEM)
    m = sum(1 for w in t if w in MASC)
    if f + m < 10:
        return None, f, m
    share = f / (f + m)
    if share >= 0.7:
        return "f", f, m
    if share <= 0.3:
        return "m", f, m
    return None, f, m


def log_odds(c1, c2, prior):
    """Monroe et al. (2008) log-odds with informative Dirichlet prior. Returns {w: (delta, z)}."""
    n1, n2, a0 = sum(c1.values()), sum(c2.values()), sum(prior.values())
    out = {}
    for w, a in prior.items():
        y1, y2 = c1.get(w, 0), c2.get(w, 0)
        if y1 + y2 == 0:
            continue
        l1 = math.log((y1 + a) / (n1 + a0 - y1 - a))
        l2 = math.log((y2 + a) / (n2 + a0 - y2 - a))
        var = 1 / (y1 + a) + 1 / (y2 + a)
        out[w] = (l1 - l2, (l1 - l2) / math.sqrt(var))
    return out


def main():
    rng = np.random.default_rng(SEED)
    P = pages()
    N = {n["node_id"]: n for n in nodes()}
    ids = sorted(N)

    # ---------------------------------------------------- 1. gender
    import json
    wd = json.loads((DATA / "wikidata_marvel.json").read_text())
    wd_gender = {}
    for q, rec in wd["characters"].items():
        if rec["gender"]:
            lab = wd["labels"].get(rec["gender"][0], "")
            wd_gender[q] = "f" if lab in ("female", "trans woman") else "m" if lab in ("male", "male organism", "trans man") else None
    gender, pron = {}, {}
    for k in ids:
        g, f, m = gender_from_pronouns(P[k])
        gender[k], pron[k] = g, (f, m)
    both = [k for k in ids if gender[k] and wd_gender.get(N[k]["wikidata_id"])]
    pron_decided = sum(1 for k in ids if gender[k])
    # pages about many men (Shuri, Mayday Parker) miss the 70% bar; Wikidata fills those
    filled = []
    for k in ids:
        if gender[k] is None and wd_gender.get(N[k]["wikidata_id"]):
            gender[k] = wd_gender[N[k]["wikidata_id"]]
            filled.append(N[k]["name"])
    agree = sum(gender[k] == wd_gender[N[k]["wikidata_id"]] for k in both)
    disagree = [{"name": N[k]["name"], "pron": gender[k], "wd": wd_gender[N[k]["wikidata_id"]],
                 "f": pron[k][0], "m": pron[k][1]} for k in both if gender[k] != wd_gender[N[k]["wikidata_id"]]]
    undecided = [N[k]["name"] for k in ids if gender[k] is None]
    W = [k for k in ids if gender[k] == "f"]
    M = [k for k in ids if gender[k] == "m"]

    # ---------------------------------------------------- names out
    caps, total = collections.Counter(), collections.Counter()
    for k in ids:
        for w in tokens(P[k]):
            total[w.lower()] += 1
            if w[0].isupper():
                caps[w.lower()] += 1
    names = {w for w, n in total.items() if n >= 3 and caps[w] / n > 0.8}
    variants = all_variants(list(N.values()), P)
    for vs in variants.values():
        for v in vs:
            names.update(t.lower() for t in tokens(v))
    stop = set(ENGLISH_STOP_WORDS) | FEM | MASC | {"she's", "he's", "she'd", "he'd", "she'll", "he'll"}

    def content_tokens(text):
        # contractions ("it's", "she's", "character's") are dropped: they leak pronouns and possessives
        return [w for w in (t.lower() for t in tokens(text))
                if w not in stop and w not in names and len(w) > 2 and "'" not in w and "’" not in w]

    doc = {k: content_tokens(P[k]) for k in ids}

    # ---------------------------------------------------- 2. log-odds women vs men
    cW = collections.Counter(w for k in W for w in doc[k])
    cM = collections.Counter(w for k in M for w in doc[k])
    prior_c = collections.Counter(w for k in ids for w in doc[k])
    prior = {w: n * 0.01 for w, n in prior_c.items() if n >= 10}  # scaled corpus counts
    lo = log_odds(cW, cM, prior)
    # document frequency within each group, so one long page can't carry a word
    dfW = collections.Counter(w for k in W for w in set(doc[k]))
    dfM = collections.Counter(w for k in M for w in set(doc[k]))
    words = []
    for w, (d, z) in lo.items():
        tot = cW.get(w, 0) + cM.get(w, 0)
        if tot < 15:
            continue
        words.append({"w": w, "z": round(z, 2), "d": round(d, 3), "nW": cW.get(w, 0), "nM": cM.get(w, 0),
                      "dfW": dfW.get(w, 0), "dfM": dfM.get(w, 0),
                      "rel": w in RELATION, "cmb": w in COMBAT, "gen": w in GENDERED})
    words.sort(key=lambda x: -x["z"])
    top_f = [x for x in words if x["z"] > 0][:30]
    top_m = sorted([x for x in words if x["z"] < 0], key=lambda x: x["z"])[:30]
    # how many of the top-30 per side are relationship words, combat words, gendered words
    def mix(lst):
        return {"rel": sum(x["rel"] for x in lst), "cmb": sum(x["cmb"] for x in lst), "gen": sum(x["gen"] for x in lst)}

    # example sentences for the most distinctive words (concordance, from the group that uses it most)
    sents = {k: [s for p in paragraphs(P[k]) for s in split_sentences(p)] for k in ids}
    def examples(w, group, n=2):
        out = []
        pat = re.compile(r"\b" + re.escape(w) + r"\b", re.I)
        for k in group:
            for s in sents[k]:
                if pat.search(s) and 40 < len(s) < 260:
                    out.append({"who": N[k]["name"], "s": s})
                    break
            if len(out) >= n:
                break
        return out
    for x in top_f[:15]:
        x["ex"] = examples(x["w"], sorted(W, key=lambda k: -doc[k].count(x["w"])))
    for x in top_m[:15]:
        x["ex"] = examples(x["w"], sorted(M, key=lambda k: -doc[k].count(x["w"])))

    # ---------------------------------------------------- 3. relationship index per page
    REL_NEUTRAL = RELATION - GENDERED      # no wife/husband/mother/sister...: they'd track the character's own gender
    ROMANCE_ONLY = {"married", "marry", "marries", "marriage", "romance", "romantic", "romantically", "kiss",
                    "kissed", "kisses", "love", "loves", "loved", "engaged", "dating", "dated", "affair",
                    "wedding", "spouse", "crush", "relationship", "relationships", "divorce", "divorced",
                    "seduce", "seduced", "seduces", "flirt", "flirts", "flirting", "honeymoon"}
    AMBIG = {"son", "birth", "child", "children", "family", "engaged", "proposed", "shield", "mission", "missions",
             "strength", "superpowers", "superhuman"}

    def index(k, rel=None, cmb=None):
        rel, cmb = rel or REL_NEUTRAL, cmb or COMBAT
        t = [w.lower() for w in tokens(P[k])]
        r = sum(1 for w in t if w in rel)
        c = sum(1 for w in t if w in cmb)
        return r, c, len(t)
    idx = {k: index(k) for k in ids}
    rel_share = {k: (r / (r + c) if r + c >= 10 else None) for k, (r, c, n) in idx.items()}
    # the same comparison with other word lists (sensitivity)
    def gap_for(rel, cmb):
        sh = {}
        for k in W + M:
            r, c, _ = index(k, rel, cmb)
            sh[k] = r / (r + c) if r + c >= 10 else None
        w_ = [sh[k] for k in W if sh[k] is not None]
        m_ = [sh[k] for k in M if sh[k] is not None]
        return {"W": float(np.mean(w_)), "M": float(np.mean(m_)), "gap": float(np.mean(w_) - np.mean(m_)),
                "nW": len(w_), "nM": len(m_)}
    variants = {
        "neutral": gap_for(REL_NEUTRAL, COMBAT),
        "with_gendered_kin": gap_for(RELATION, COMBAT),
        "romance_only": gap_for(ROMANCE_ONLY, COMBAT),
        "no_ambiguous": gap_for(REL_NEUTRAL - AMBIG, COMBAT - AMBIG),
    }
    # drop-one-word sensitivity on the neutral lists: the smallest gap you can get
    drop = []
    for w in sorted(REL_NEUTRAL | COMBAT):
        g = gap_for(REL_NEUTRAL - {w}, COMBAT - {w})["gap"]
        drop.append((g, w))
    drop.sort()
    variants["drop_one_min"] = {"gap": drop[0][0], "word": drop[0][1]}
    variants["drop_one_max"] = {"gap": drop[-1][0], "word": drop[-1][1]}
    gW = [k for k in W if rel_share[k] is not None]
    gM = [k for k in M if rel_share[k] is not None]
    obs = np.mean([rel_share[k] for k in gW]) - np.mean([rel_share[k] for k in gM])
    vals = np.array([rel_share[k] for k in gW + gM])
    lab = np.array([1] * len(gW) + [0] * len(gM))

    def perm_test(strata):
        null = []
        for _ in range(N_PERM):
            l2 = lab.copy()
            for s in set(strata):
                ix = np.where(np.array(strata) == s)[0]
                l2[ix] = rng.permutation(l2[ix])
            null.append(vals[l2 == 1].mean() - vals[l2 == 0].mean())
        null = np.array(null)
        return {"null_lo": float(np.percentile(null, 2.5)), "null_hi": float(np.percentile(null, 97.5)),
                "p": float((np.sum(np.abs(null) >= abs(obs)) + 1) / (N_PERM + 1))}

    U = nx.Graph()
    U.add_nodes_from(ids)
    U.add_edges_from(edges())
    comm = nx.community.louvain_communities(U, seed=7)
    cid = {n: i for i, c in enumerate(sorted(comm, key=len, reverse=True)) for n in c}
    group = gW + gM
    lengths = np.array([idx[k][2] for k in group])
    terc = list(np.digitize(lengths, np.percentile(lengths, [33.3, 66.7])))
    tests = {"plain": perm_test([0] * len(group)),
             "community": perm_test([cid[k] for k in group]),
             "length": perm_test(terc)}
    # how many women vs men per community (the stratified test only uses mixed communities)
    mixed = sum(1 for c in set(cid[k] for k in group)
                if any(cid[k] == c for k in gW) and any(cid[k] == c for k in gM))
    # per-community gap for the communities with 3+ of each
    comm_gaps = []
    for c in sorted(set(cid[k] for k in group)):
        w_ = [rel_share[k] for k in gW if cid[k] == c]
        m_ = [rel_share[k] for k in gM if cid[k] == c]
        if len(w_) >= 3 and len(m_) >= 3:
            members = sorted([k for k in group if cid[k] == c], key=lambda k: -U.degree(k))
            comm_gaps.append({"c": c, "hub": N[members[0]]["name"], "nW": len(w_), "nM": len(m_),
                              "w": float(np.mean(w_)), "m": float(np.mean(m_)), "gap": float(np.mean(w_) - np.mean(m_))})

    # ---------------------------------------------------- 4. word2vec gender axis
    from gensim.models import Word2Vec
    corpus = [[w.lower() for w in tokens(s)] for k in ids for s in sents[k]]
    axis_rel = sorted(w for w in RELATION if w not in GENDERED)
    axis_cmb = sorted(COMBAT)
    seeds_out = []
    word_pos = collections.defaultdict(list)
    for seed in range(5):
        model = Word2Vec(corpus, vector_size=100, window=5, min_count=5, sg=1, seed=seed, workers=1, epochs=10)
        kv = model.wv
        diffs = [kv[a] - kv[b] for a, b in GENDER_PAIRS if a in kv and b in kv]
        g = np.mean(diffs, axis=0)
        g /= np.linalg.norm(g)

        def proj(w):
            v = kv[w]
            return float(v @ g / np.linalg.norm(v))
        rel = [proj(w) for w in axis_rel if w in kv]
        cmb = [proj(w) for w in axis_cmb if w in kv]
        gp = np.mean([kv[a] - kv[b] for a, b in [("she", "he"), ("her", "his"), ("herself", "himself")]], axis=0)
        gp /= np.linalg.norm(gp)
        pp = lambda w: float(kv[w] @ gp / np.linalg.norm(kv[w]))
        gap_pron = float(np.mean([pp(w) for w in axis_rel if w in kv]) - np.mean([pp(w) for w in axis_cmb if w in kv]))
        seeds_out.append({"seed": seed, "gap_pronoun_axis": gap_pron, "rel_mean": float(np.mean(rel)), "cmb_mean": float(np.mean(cmb)),
                          "gap": float(np.mean(rel) - np.mean(cmb)), "n_rel": len(rel), "n_cmb": len(cmb),
                          "pairs_used": len(diffs)})
        for w in set(axis_rel + axis_cmb) | {"powers", "telepathy", "beauty", "intelligence", "leader",
                                              "scientist", "genius", "seductive", "emotional", "costume",
                                              "agent", "spy", "doctor", "nurse", "teacher", "student"}:
            if w in kv:
                word_pos[w].append(proj(w))
    # robustness: retrain (seed 0) without the 30 longest pages
    longest = set(sorted(ids, key=lambda k: -len(P[k]))[:30])
    corpus_short = [[w.lower() for w in tokens(s)] for k in ids if k not in longest for s in sents[k]]
    kv = Word2Vec(corpus_short, vector_size=100, window=5, min_count=5, sg=1, seed=0, workers=1, epochs=10).wv
    g = np.mean([kv[a] - kv[b] for a, b in GENDER_PAIRS if a in kv and b in kv], axis=0)
    g /= np.linalg.norm(g)
    pr = lambda w: float(kv[w] @ g / np.linalg.norm(kv[w]))
    gap_short = float(np.mean([pr(w) for w in axis_rel if w in kv]) - np.mean([pr(w) for w in axis_cmb if w in kv]))
    # the extremes of the relationship index, for the "what we checked" note
    ranked = [k for k in gW + gM if rel_share[k] is not None]
    high_m = sorted([k for k in gM], key=lambda k: -rel_share[k])[:5]
    low_w = sorted([k for k in gW], key=lambda k: rel_share[k])[:5]
    duel = [{"who": N[k]["name"], "s": s[:220]} for k in ids for s in sents[k] if re.search(r"\bduel", s, re.I)]

    pos = [{"w": w, "x": float(np.mean(v)), "sd": float(np.std(v)), "rel": w in RELATION, "cmb": w in COMBAT}
           for w, v in word_pos.items() if len(v) == 5]
    pos.sort(key=lambda d: d["x"])
    gaps = [s["gap"] for s in seeds_out]

    # ---------------------------------------------------- the "named after a man" sidebar
    derivative = re.compile(r"^(She-|Lady |Ms\. |Miss |Spider-(Woman|Girl)|.*-Woman\b|.*Girl\b|Captain Marvel)")
    deriv = [N[k]["name"] for k in W if derivative.search(N[k]["name"])]

    # ---------------------------------------------------- markedness: is gender itself a topic?
    def mentions(k, words):
        t = {w.lower() for w in tokens(P[k])}
        return bool(t & words)
    marked = {
        "W_female": sum(mentions(k, {"female", "females"}) for k in W) / len(W),
        "M_male": sum(mentions(k, {"male", "males"}) for k in M) / len(M),
        "W_women": sum(mentions(k, {"woman", "women"}) for k in W) / len(W),
        "M_men": sum(mentions(k, {"man", "men"}) for k in M) / len(M),
    }
    # pages that put the character on a ranked list ("ranked", "list of the best ...")
    rank_pat = re.compile(r"\b(ranked|ranking|list of|\blist\b)", re.I)
    female_rank = re.compile(r"(female|women|woman|heroine)[^.]{0,80}\b(list|ranked|best|greatest)|\b(list|ranked|best|greatest)[^.]{0,80}(female|women|woman|heroine)", re.I)
    marked["W_ranked_as_woman"] = sum(1 for k in W if female_rank.search(P[k])) / len(W)
    # (no male counterpart: "\\bman\\b" matches inside "Spider-Man", so the comparison would be junk)
    rank_ex = []
    for k in W:
        m = female_rank.search(P[k])
        if m:
            for s in sents[k]:
                if female_rank.search(s) and len(s) < 260:
                    rank_ex.append({"who": N[k]["name"], "s": s})
                    break
        if len(rank_ex) >= 4:
            break

    # ---------------------------------------------------- per-character payload
    chars = [{"id": k, "name": N[k]["name"], "g": gender[k], "wd": wd_gender.get(N[k]["wikidata_id"]),
              "f": pron[k][0], "m": pron[k][1], "r": idx[k][0], "c": idx[k][1], "n": idx[k][2],
              "share": rel_share[k], "comm": cid[k]} for k in ids]
    out = {
        "params": {"perm": N_PERM, "seed": SEED, "w2v": "skip-gram, 100 dims, window 5, min_count 5, 10 epochs, 5 seeds",
                   "n_rel_words": len(RELATION), "n_cmb_words": len(COMBAT), "n_pairs": len(GENDER_PAIRS)},
        "stats": {
            "chars": len(ids), "pron_decided": pron_decided, "wd_filled": len(filled), "women": len(W), "men": len(M), "undecided": len(undecided),
            "women_share": len(W) / (len(W) + len(M)),
            "wd_checked": len(both), "wd_agree": agree, "wd_agree_share": agree / len(both) if both else None,
            "wd_with_gender": sum(1 for k in ids if wd_gender.get(N[k]["wikidata_id"])),
            "names_filtered": len(names), "tokens_W": sum(cW.values()), "tokens_M": sum(cM.values()),
            "vocab": len(words), "derivative_women": len(deriv),
            "index_W": len(gW), "index_M": len(gM),
            "mean_W": float(np.mean([rel_share[k] for k in gW])), "mean_M": float(np.mean([rel_share[k] for k in gM])),
            "median_W": float(np.median([rel_share[k] for k in gW])), "median_M": float(np.median([rel_share[k] for k in gM])),
            "gap": float(obs), "mixed_communities": mixed,
            "len_W": float(np.median([idx[k][2] for k in W])), "len_M": float(np.median([idx[k][2] for k in M])),
            "w2v_gap_mean": float(np.mean(gaps)), "w2v_gap_min": float(min(gaps)), "w2v_gap_max": float(max(gaps)),
            "w2v_gap_short": gap_short, "n_duel": len(duel),
            "n_rel_neutral": len(REL_NEUTRAL), "w2v_n_rel": seeds_out[0]["n_rel"], "w2v_n_cmb": seeds_out[0]["n_cmb"],
            "w2v_gap_pron_min": min(x["gap_pronoun_axis"] for x in seeds_out),
            "w2v_gap_pron_max": max(x["gap_pronoun_axis"] for x in seeds_out),
            "decided": len(W) + len(M),
            "n_duel_game": sum(1 for d in duel if "Marvel Duel" in d["s"]),
            "w2v_rel_mean": float(np.mean([s["rel_mean"] for s in seeds_out])),
            "w2v_cmb_mean": float(np.mean([s["cmb_mean"] for s in seeds_out])),
        },
        "marked": marked, "rank_examples": rank_ex, "duel": duel,
        "high_m": [{"name": N[k]["name"], "share": rel_share[k], "r": idx[k][0], "c": idx[k][1]} for k in high_m],
        "low_w": [{"name": N[k]["name"], "share": rel_share[k], "r": idx[k][0], "c": idx[k][1]} for k in low_w],
        "variants": variants, "tests": tests, "comm_gaps": comm_gaps, "disagree": disagree, "undecided_names": undecided[:40], "filled_names": filled,
        "mix_top30": {"f": mix(top_f), "m": mix(top_m)},
        "top_f": top_f, "top_m": top_m, "words": [x for x in words if x["nW"] + x["nM"] >= 40],
        "w2v_seeds": seeds_out, "w2v_words": pos, "derivative": deriv, "chars": chars,
        "lexicon": {"relation": sorted(RELATION), "combat": sorted(COMBAT)},
    }
    dump(out, HERE / "written.json")
    s = out["stats"]
    print(f"women {s['women']} men {s['men']} undecided {s['undecided']}; wikidata agree {agree}/{len(both)}")
    print("disagree", disagree[:6])
    print("top f", [x["w"] for x in top_f[:25]])
    print("top m", [x["w"] for x in top_m[:25]])
    print("mix", out["mix_top30"])
    print(f"index W {s['mean_W']:.3f} M {s['mean_M']:.3f} gap {s['gap']:.3f}", tests)
    print("comm gaps", [(c["hub"], c["nW"], c["nM"], round(c["gap"], 3)) for c in comm_gaps])
    print("w2v", [round(g, 3) for g in gaps], "rel", s["w2v_rel_mean"], "cmb", s["w2v_cmb_mean"])
    print("w2v words", [(p["w"], round(p["x"], 3)) for p in pos[:8]], "...", [(p["w"], round(p["x"], 3)) for p in pos[-8:]])
    print("derivative", deriv)
    print("marked", marked)
    print("variants", variants)
    print("pron axis", [round(x["gap_pronoun_axis"], 3) for x in seeds_out])
    print(rank_ex)


if __name__ == "__main__":
    main()
