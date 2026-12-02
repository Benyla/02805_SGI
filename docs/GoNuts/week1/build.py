"""Week 1 · Return to Sender — where on a page do Marvel's links live, and does
that decide whether a link is returned?

For every directed link A -> B in the course snapshot we find where on A's page
it is written:
  lead      the opening paragraphs, before the first section heading
  infobox   the character box (alliances, partners, ...)
  body      any prose section
  see also  the "See also" list
  navbox    not written on the page at all: it comes from a navigation template
            (e.g. {{Avengers}}) that A transcludes, and that template links to B
  unknown   none of the above in today's page (removed since the snapshot, or
            produced by a template we did not fetch)
Links are resolved through Wikipedia's own redirects ("Spidey" -> Spider-Man).
Then: how often is a link of each kind returned (B -> A also exists)? Who are
the hubs once template links are removed? And the stretch goal from the course
page: re-derive a corner of the snapshot from the API and check it.

Writes week1/sender.json for posts/week1.html.
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import DATA, dump, edges, nodes  # noqa: E402
from infobox import infobox_text  # noqa: E402

PRIORITY = ["lead", "body", "infobox", "see also", "gone"]
HATNOTE = re.compile(r"\{\{\s*(?:main|main article|see also|further|details|also|for)\s*\|([^{}]*)\}\}", re.I)
LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def norm(t):
    t = t.replace("_", " ").strip()
    return (t[:1].upper() + t[1:]) if t else t


def main():
    N = {n["node_id"]: n for n in nodes()}
    title2id = {k.replace("_", " "): k for k in N}
    redirects = json.loads((DATA / "redirects.json").read_text())
    wt = json.load(gzip.open(DATA / "wikitext_current.json.gz", "rt", encoding="utf-8"))
    tpl_use = json.loads((DATA / "page_templates.json").read_text())
    tpl_text = json.load(gzip.open(DATA / "template_wikitext.json.gz", "rt", encoding="utf-8"))
    snap_sample = json.load(gzip.open(DATA / "wikitext_snapshot_sample.json.gz", "rt", encoding="utf-8"))
    E = edges()
    Eset = set(E)

    def resolve(t):
        t = norm(t)
        t = redirects.get(t, t)
        return title2id.get(t)

    # which of our characters each navigation template links to
    tpl_targets = {}
    for name, rec in tpl_text.items():
        tgts = {resolve(m.group(1)) for m in LINK.finditer(rec["text"])}
        tgts.discard(None)
        if tgts:
            tpl_targets[name] = tgts
    navboxes = {k for k, v in tpl_targets.items() if len(v) >= 2}

    def locate(text, title):
        """{node_id: set(locations)} for every link on a page's wikitext."""
        loc = collections.defaultdict(set)
        box = infobox_text(text)
        body_text = text.replace(box, " " * len(box)) if box else text
        for m in LINK.finditer(box or ""):
            t = resolve(m.group(1))
            if t:
                loc[t].add("infobox")
        # split into sections by level-2 headings
        parts = re.split(r"(?m)^==\s*([^=].*?)\s*==\s*$", body_text)
        lead = parts[0]
        sections = list(zip(parts[1::2], parts[2::2]))
        for m in LINK.finditer(lead):
            t = resolve(m.group(1))
            if t:
                loc[t].add("lead")
        for head, sec in sections:
            h = head.strip().lower()
            kind = ("see also" if h.startswith("see also") else
                    None if h in ("references", "external links", "notes", "further reading", "bibliography", "sources") else "body")
            if kind is None:
                continue
            for m in LINK.finditer(sec):
                t = resolve(m.group(1))
                if t:
                    loc[t].add(kind)
        for m in HATNOTE.finditer(text):
            for arg in m.group(1).split("|"):
                if "=" in arg:
                    continue
                t = resolve(arg)
                if t:
                    loc[t].add("hatnote")
        for tp in tpl_use.get(title, []):
            if tp in navboxes:
                for t in tpl_targets[tp]:
                    loc[t].add("navbox")
        return loc

    page_loc = {}
    for k in N:
        title = k.replace("_", " ")
        if title in wt:
            page_loc[k] = locate(wt[title]["text"], title)

    # ------------------------------------------------ classify snapshot edges
    where = {}
    for a, b in E:
        locs = page_loc.get(a, {}).get(b, set())
        primary = next((p for p in ("lead", "body", "infobox", "see also") if p in locs), "gone")
        where[(a, b)] = {"primary": primary, "all": sorted(locs), "nav_only": locs == {"navbox"}}
    counts = collections.Counter(w["primary"] for w in where.values())
    nav_any = sum(1 for w in where.values() if "navbox" in w["all"])

    # ------------------------------------------------ reciprocity by location
    recip = {}
    for p in PRIORITY:
        es = [e for e, w in where.items() if w["primary"] == p]
        r = sum(1 for a, b in es if (b, a) in Eset)
        recip[p] = {"n": len(es), "returned": r, "share": r / len(es) if es else None}
    # what reciprocity would degrees alone predict? configuration-model estimate per link:
    # P(B -> A) ~ kout(B) * kin(A) / m, capped at 1
    kout = collections.Counter(a for a, b in E)
    kin = collections.Counter(b for a, b in E)
    m_edges = len(E)
    for p in PRIORITY:
        es = [e for e, w in where.items() if w["primary"] == p]
        exp_ = sum(min(1.0, kout[b] * kin[a] / m_edges) for a, b in es)
        recip[p]["expected"] = exp_ / len(es) if es else None
        recip[p]["ratio"] = (recip[p]["returned"] / exp_) if es and exp_ else None
    # degree-preserving rewiring null for reciprocity by location (keeps each edge's location label)
    import random
    rng = random.Random(3)
    null_share = {p: [] for p in PRIORITY}
    import networkx as nx
    for it in range(50):
        G = nx.DiGraph(E)
        nx.directed_edge_swap(G, nswap=3 * len(E), max_tries=10 ** 6, seed=it)
        # carry location labels: rewired edge inherits the label of the edge it came from is not
        # defined; instead ask how often an edge with the same SOURCE-TARGET degree profile is returned:
        R = set(G.edges())
        for p in PRIORITY:
            es = [e for e, w in where.items() if w["primary"] == p]
            if es:
                # sample as many random rewired edges whose source has the same out-degree class
                pool = list(R)
                null_share[p].append(sum((b, a) in R for a, b in rng.sample(pool, min(len(es), len(pool)))) / len(es))
    for p in PRIORITY:
        if null_share[p]:
            recip[p]["null_rewired"] = sum(null_share[p]) / len(null_share[p])
    # namesakes: lead links often join two holders of one name (Ghost Rider <-> Ghost Rider (Johnny Blaze))
    def toks(k):
        return {t for t in re.findall(r"[A-Za-z]{4,}", N[k]["name"]) if t.lower() not in ("marvel", "comics", "character", "characters")}
    for p in PRIORITY:
        es = [e for e, w in where.items() if w["primary"] == p]
        ns = [e for e in es if toks(e[0]) & toks(e[1])]
        rest = [e for e in es if not (toks(e[0]) & toks(e[1]))]
        recip[p]["namesake"] = len(ns)
        recip[p]["namesake_share"] = len(ns) / len(es) if es else None
        recip[p]["share_no_namesake"] = (sum((b, a) in Eset for a, b in rest) / len(rest)) if rest else None
    # pairs: both directions written in prose (lead/body) vs via navbox
    total_recip = sum(1 for a, b in E if (b, a) in Eset)
    # of returned links: how is the return written?
    ret_how = collections.Counter()
    for (a, b), w in where.items():
        if (b, a) in Eset:
            ret_how[(w["primary"], where[(b, a)]["primary"])] += 1
    prose = {"lead", "body"}
    both_nav = sum(v for (x, y), v in ret_how.items() if x == "navbox" and y == "navbox")
    both_prose = sum(v for (x, y), v in ret_how.items() if x in prose and y in prose)

    # ------------------------------------------------ hubs without templates
    indeg_all = collections.Counter(b for a, b in E)
    indeg_prose = collections.Counter(b for (a, b), w in where.items() if w["primary"] in prose | {"infobox", "see also"})
    indeg_nav = collections.Counter(b for (a, b), w in where.items() if w["primary"] == "gone")
    top_all = [k for k, _ in indeg_all.most_common(15)]
    rank_prose = {k: i + 1 for i, (k, _) in enumerate(sorted(indeg_prose.items(), key=lambda x: -x[1]))}
    hubs = [{"id": k, "name": N[k]["name"], "in": indeg_all[k], "prose": indeg_prose[k], "nav": indeg_nav[k],
             "nav_share": indeg_nav[k] / indeg_all[k], "rank_all": i + 1, "rank_prose": rank_prose.get(k)}
            for i, k in enumerate(top_all)]
    # who rises most once template links are stripped
    rank_all = {k: i + 1 for i, (k, _) in enumerate(indeg_all.most_common())}
    risers = sorted([k for k in rank_prose if rank_all.get(k, 999) - rank_prose[k] > 0 and indeg_prose[k] >= 8],
                    key=lambda k: -(rank_all[k] - rank_prose[k]))[:6]
    fallers = sorted([k for k in top_all[:40] if rank_prose.get(k) and rank_prose[k] - rank_all[k] > 0],
                     key=lambda k: -(rank_prose[k] - rank_all[k]))[:6]
    # which navboxes create the most links
    nav_src = collections.Counter()
    for (a, b), w in where.items():
        if False:
            for tp in tpl_use.get(a.replace("_", " "), []):
                if tp in navboxes and b in tpl_targets[tp]:
                    nav_src[tp] += 1
                    break
    # degree distributions (in) for prose-only vs all
    def dist(c):
        h = collections.Counter(c[k] for k in N)
        return [[k, v] for k, v in sorted(h.items())]

    # ------------------------------------------------ the stretch goal: re-derive and check
    # links in today's page (prose + infobox + see also + navbox) vs the snapshot
    today = {(a, b) for a, locs in page_loc.items() for b, ls in locs.items() if b != a}
    snap_found = sum(1 for e in E if e in today)
    new_today = sorted(e for e in today if e not in Eset)
    written = {"lead", "body", "infobox", "see also"}
    new_prose = [e for e in new_today if page_loc[e[0]][e[1]] & written]
    new_nav = [e for e in new_today if page_loc[e[0]][e[1]] == {"navbox"}]
    (HERE / "new_links.json").write_text(json.dumps(new_prose))   # used by week 7's prediction test
    # drift on the 42 pages where we also have the snapshot revision's wikitext
    drift = {"pages": 0, "snap_links": 0, "cur_links": 0, "added": 0, "removed": 0}
    for title, rec in snap_sample.items():
        k = title.replace(" ", "_")
        if k not in N or title not in wt:
            continue
        old = {b for b in locate(rec["text"], title) if b != k}
        cur = {b for b in page_loc[k] if b != k}
        drift["pages"] += 1
        drift["snap_links"] += len(old)
        drift["cur_links"] += len(cur)
        drift["added"] += len(cur - old)
        drift["removed"] += len(old - cur)
        # how well does the snapshot-revision parse reproduce the course edges of this page?
        drift.setdefault("course_edges", 0)
        drift.setdefault("course_edges_found", 0)
        ce = {b for a, b in E if a == k}
        drift["course_edges"] += len(ce)
        drift["course_edges_found"] += len(ce & old)
    # pages that are now redirects (merged into another article since the snapshot)
    merged = {}
    for k in N:
        t = wt.get(k.replace("_", " "), {}).get("text", "")
        m = re.match(r"\s*#REDIRECT\s*\[\[([^\]]+)\]\]", t, re.I)
        if m:
            merged[k] = {"name": N[k]["name"], "to": m.group(1), "afd": "R from AfD" in t or "AfD" in t,
                         "in": indeg_all[k], "out": sum(1 for a, b in E if a == k)}
    gone_from_merged = sum(1 for (a, b), w in where.items() if w["primary"] == "gone" and a in merged)
    # rendered-HTML check: on the pages we crawled as HTML, are "navbox" links really inside a navbox?
    html_check = {"pages": 0, "nav_edges": 0, "nav_confirmed": 0, "prose_edges": 0, "prose_confirmed": 0}
    import urllib.parse
    cache = HERE / "cache"
    href2id = {}
    for k in N:
        href2id[k] = k
    for t, tgt in redirects.items():
        if tgt in title2id:
            href2id[t.replace(" ", "_")] = title2id[tgt]
    for f in sorted(cache.glob("*.snap.html")) if cache.exists() else []:
        k = urllib.parse.unquote(f.name[:-len(".snap.html")])
        if k not in N:
            continue
        html = f.read_text(encoding="utf-8")
        navs = re.findall(r'<div[^>]*class="[^"]*navbox[^"]*".*?(?=<div[^>]*class="[^"]*navbox|$)', html, flags=re.S)
        nav_html = " ".join(navs)
        nav_links = {href2id.get(urllib.parse.unquote(h)) for h in re.findall(r'href="/wiki/([^"#?]+)', nav_html)}
        head = html.split('class="navbox', 1)[0]
        prose_links = {href2id.get(urllib.parse.unquote(h)) for h in re.findall(r'href="/wiki/([^"#?]+)', head)}
        html_check["pages"] += 1
        for a, b in E:
            if a != k:
                continue
            w = where[(a, b)]["primary"]
            if w == "navbox":
                html_check["nav_edges"] += 1
                html_check["nav_confirmed"] += b in nav_links and b not in prose_links
            elif w in prose:
                html_check["prose_edges"] += 1
                html_check["prose_confirmed"] += b in prose_links

    # ------------------------------------------------ the lead network: who is named in other pages' openings
    lead_in = collections.Counter(b for (a, b), w in where.items() if w["primary"] == "lead")
    lead_out = collections.Counter(a for (a, b), w in where.items() if w["primary"] == "lead")
    lead_top = [{"name": N[k]["name"], "lead_in": c, "in": indeg_all[k]} for k, c in lead_in.most_common(10)]
    lead_pages = sum(1 for k in N if lead_out[k] > 0)
    lead_lead = sum(1 for (a, b), w in where.items() if w["primary"] == "lead" and (b, a) in Eset and where[(b, a)]["primary"] == "lead")

    # ------------------------------------------------ per-character letters for the explorable
    letters = {}
    for k in N:
        out_ = [{"to": b, "w": where[(k, b)]["primary"], "r": (b, k) in Eset} for a, b in E if a == k]
        in_ = [{"from": a, "w": where[(a, k)]["primary"], "r": (k, a) in Eset} for a, b in E if b == k]
        letters[k] = {"out": out_, "in": in_}
    out = {
        "locations": PRIORITY,
        "stats": {
            "nodes": len(N), "edges": len(E), "recip_edges": total_recip, "recip_share": total_recip / len(E),
            "pairs": len({tuple(sorted(e)) for e in E}),
            "recip_pairs": len({tuple(sorted(e)) for e in E if (e[1], e[0]) in Eset}),
            "navboxes": len(navboxes), "nav_any": nav_any, "nav_any_share": nav_any / len(E),
            "both_nav": both_nav, "both_prose": both_prose,
            "snap_found_today": snap_found, "snap_found_share": snap_found / len(E), "new_today": len(new_today), "new_prose": len(new_prose), "new_nav": len(new_nav),
            "nav_multiplier": (len(E) + len(new_nav)) / len(E),
            "redirects": len(redirects),
        },
        "counts": {p: counts.get(p, 0) for p in PRIORITY},
        "recip": recip, "hubs": hubs,
        "risers": [{"name": N[k]["name"], "rank_all": rank_all.get(k), "rank_prose": rank_prose[k], "prose": indeg_prose[k], "in": indeg_all[k]} for k in risers],
        "fallers": [{"name": N[k]["name"], "rank_all": rank_all[k], "rank_prose": rank_prose[k], "prose": indeg_prose[k], "in": indeg_all[k]} for k in fallers],
        "nav_sources": [[t.replace("Template:", ""), c] for t, c in nav_src.most_common(10)],
        "dist_all": dist(indeg_all), "dist_prose": dist(indeg_prose),
        "drift": drift, "html_check": html_check, "lead_top": lead_top,
        "merged": sorted(merged.values(), key=lambda m: -m["in"]),
        "merged_stats": {"pages": len(merged), "gone_from_merged": gone_from_merged,
                         "gone_removed": counts.get("gone", 0) - gone_from_merged,
                         "in_links_to_merged": sum(m["in"] for m in merged.values())},
        "lead_stats": {"pages_with_lead_links": lead_pages, "lead_lead_returned": lead_lead,
                       "mean_lead_out": sum(lead_out.values()) / len(N)},
        "new_examples": [{"from": N[a]["name"], "to": N[b]["name"]} for a, b in new_prose[:12]],
        "names": {k: N[k]["name"] for k in N}, "letters": letters,
    }
    dump(out, HERE / "sender.json")
    print("counts", out["counts"], "nav any", nav_any)
    print("recip", {p: (v["n"], v["share"] and round(v["share"], 2), v.get("expected") and round(v["expected"], 2), v.get("ratio") and round(v["ratio"], 2)) for p, v in recip.items()})
    print("ret_how", ret_how.most_common(8))
    print("hubs", [(h["name"], h["in"], h["prose"], round(h["nav_share"], 2), h["rank_prose"]) for h in hubs[:10]])
    print("risers", out["risers"]); print("fallers", out["fallers"])
    print("nav sources", out["nav_sources"])
    print("found today", snap_found, len(E), "new today", len(new_today))
    print("drift", drift); print("html check", html_check)


if __name__ == "__main__":
    main()
