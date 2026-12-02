"""Shared loaders for the Go Nuts build scripts.

    from common import nodes, edges, graph, pages, name_variants, split_sentences, dump

Everything reads the frozen course files in GoNuts/data/.
"""
import json
import re
import urllib.parse
import zipfile
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def _tsv(path):
    rows = [l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8") if not l.startswith("#")]
    h = rows[0]
    return [dict(zip(h, r)) for r in rows[1:] if r and r[0]]


def nodes():
    """List of dicts: node_id, name, wikidata_id, url, description (303 rows)."""
    return _tsv(DATA / "week1_nodes.tsv")


def edges():
    """List of (source, target) directed wiki-links (1,784)."""
    out = []
    for l in open(DATA / "week1_edges.tsv", encoding="utf-8"):
        if l.startswith("#") or not l.strip():
            continue
        a, b = l.rstrip("\n").split("\t")[:2]
        out.append((a, b))
    return out


def weighted_edges():
    """List of (source, target, weight): repeated links in A's article (week-4 release)."""
    out = []
    for l in open(DATA / "week4_edges_weighted.tsv", encoding="utf-8"):
        if l.startswith("#") or not l.strip():
            continue
        a, b, w = l.rstrip("\n").split("\t")[:3]
        out.append((a, b, int(w)))
    return out


def graph(directed=True):
    """Marvel network with ALL 303 nodes (isolates kept)."""
    G = nx.DiGraph() if directed else nx.Graph()
    for n in nodes():
        G.add_node(n["node_id"], name=n["name"], qid=n["wikidata_id"])
    G.add_edges_from(edges())
    return G


def pages():
    """{node_id: plain text} for the 303 pages."""
    out = {}
    with zipfile.ZipFile(DATA / "marvel_pages.zip") as z:
        for name in z.namelist():
            if not name.endswith(".txt") or name.endswith("README.txt"):
                continue
            nid = urllib.parse.unquote(Path(name).stem)
            out[nid] = z.read(name).decode("utf-8")
    return out


def paragraphs(text):
    """Body paragraphs, dropping the short heading lines the plain-text dump keeps."""
    paras = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        # a heading is a short line with no sentence punctuation at the end
        if len(line) < 80 and not re.search(r"[.!?:\"”)]\s*$", line):
            continue
        paras.append(line)
    return paras


_ABBR = r"(?:Mr|Mrs|Ms|Dr|St|Jr|Sr|vs|Vol|No|Lt|Col|Gen|Capt|Prof|Sgt|Mt|Inc|Co|U\.S|U\.K|e\.g|i\.e|etc)"


def split_sentences(paragraph):
    """Light rule-based splitter that keeps 'Dr. Strange' and 'U.S. Army' intact."""
    protected = re.sub(r"\b(" + _ABBR + r")\.", lambda m: m.group(1) + "<DOT>", paragraph)
    protected = re.sub(r"\b([A-Z])\.(?=\s?[A-Z])", r"\1<DOT>", protected)  # initials: J. Jonah
    parts = re.split(r"(?<=[.!?])[\"”’)]?\s+(?=[\"“(]?[A-Z0-9#])", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]


_DISAMBIG = re.compile(r"\s*\((?:character|comics|Marvel Comics|Marvel|Earth-616|superhero)\)\s*$", re.I)
_QUALIFIER = re.compile(
    r"film|series|Ultimate|Universe|Inhuman|android|Morituri|Guardians|character|comics|"
    r"Marvel|Earth|New |Sidebar|^See |2099|Lyra$|Dania$", re.I)


def _base_and_bracket(title):
    base = _DISAMBIG.sub("", title).strip()
    m = re.match(r"^(.*?)\s*\((.+)\)$", base)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return base, None


def name_variants(node, page_text=None, min_len=3):
    """Surface forms that refer to ONE character, before collisions are resolved.

    - the title without a disambiguator:  'Abomination (character)' -> 'Abomination'
    - a person's name in the title bracket: 'Black Widow (Natasha Romanova)' -> both
      (qualifiers like '(Ultimate Marvel character)' or '(android)' are not names)
    - the first bracketed name in the page's opening line, if it sits right after
      the subject: 'The Abomination (Emil Blonsky) is ...' -> 'Emil Blonsky'
    Use all_variants() for the corpus: it removes names that several characters share.
    """
    base, br = _base_and_bracket(node["name"])
    out = {base}
    if br and not _QUALIFIER.search(br):
        out.add(br)
    if page_text:
        first = page_text.strip().split("\n", 1)[0][:300]
        m = re.match(r"^(?:The\s+)?[^()]{2,60}?\s\(([A-Z][\w.'\- ]{3,40}?)\)", first)
        if m and not re.search(r"\d|Marvel|Comics|born|also|Russian|Earth|See ", m.group(1)):
            out.add(m.group(1).strip().removeprefix("Dr. ").removeprefix("Princess "))
    return {o for o in out if len(o) >= min_len}


def all_variants(node_list, page_map=None):
    """{node_id: [variants]} with collisions resolved.

    A surface form claimed by several characters ('She-Hulk', 'Ghost Rider',
    'Captain Marvel') goes to the character whose de-bracketed title is exactly that
    form; if no character owns it outright, nobody gets it.
    """
    raw = {n["node_id"]: name_variants(n, (page_map or {}).get(n["node_id"])) for n in node_list}
    owners = {}
    for nid, vs in raw.items():
        for v in vs:
            owners.setdefault(v, []).append(nid)
    canonical = {}
    for n in node_list:
        base, br = _base_and_bracket(n["name"])
        if br is None or _QUALIFIER.search(br or ""):
            canonical.setdefault(base, []).append(n["node_id"])
    out = {}
    for nid, vs in raw.items():
        keep = []
        for v in vs:
            if len(owners[v]) == 1:
                keep.append(v)
            elif canonical.get(v) == [nid] or (len(canonical.get(v, [])) > 1 and
                                              nid == min(canonical[v], key=len)):
                keep.append(v)
        out[nid] = sorted(keep, key=len, reverse=True)
    return out


_NEVER = re.compile(r"(?!x)x")


def variant_regex(variants):
    """One compiled, case-sensitive, word-bounded regex for a set of variants."""
    if not variants:
        return _NEVER
    alts = "|".join(re.escape(v) for v in sorted(variants, key=len, reverse=True))
    # not followed by another capitalised word: "Spider-Man Noir" is not "Spider-Man"
    return re.compile(r"(?<![\w-])(?:" + alts + r")(?:'s|’s)?(?![\w-])(?!\s[A-Z][a-z])")


def dump(obj, path):
    path = Path(path)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=_default))
    print(f"wrote {path.relative_to(ROOT)}  ({path.stat().st_size / 1024:.0f} KB)")


def _default(o):
    try:
        import numpy as np
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return round(float(o), 6)
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    if isinstance(o, set):
        return sorted(o)
    raise TypeError(type(o))
