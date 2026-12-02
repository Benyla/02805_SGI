"""Fetch wikitext for the 303 Marvel pages with batched calls only.

Anonymous clients are rate-limited hard on the Wikipedia API (a 429 every few
calls), so everything here is batched 50 titles per call:
  1. today's wikitext of every page                       -> data/wikitext_current.json.gz
  2. the templates each page transcludes                  -> data/page_templates.json
  3. the wikitext of every navbox-like template among them -> data/template_wikitext.json.gz
  4. redirects pointing at each page                      -> data/redirects.json
  5. the snapshot (2026-08-26) wikitext for the pages whose snapshot revision id
     we already know (data/snapshot_revisions.json)      -> data/wikitext_snapshot_sample.json.gz
Re-runnable: finished steps are skipped. Stdlib only.
"""
import gzip
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week1"))
from crawl import call, load_nodes  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"


def batches(xs, n=50):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def query_all(params):
    """Run a query with continuation; yield every page object."""
    cont = {}
    while True:
        r = call({"action": "query", **params, **cont})
        for p in r.get("query", {}).get("pages", []):
            yield p
        if "continue" not in r:
            return
        cont = r["continue"]
        time.sleep(1.5)


def contents(params):
    out = {}
    for p in query_all({"prop": "revisions", "rvprop": "ids|content", "rvslots": "main", **params}):
        if "revisions" in p:
            rv = p["revisions"][0]
            out[p["title"]] = {"revid": rv["revid"], "text": rv["slots"]["main"]["content"]}
    return out


def save_gz(obj, path):
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


def main():
    titles = [n["node_id"].replace("_", " ") for n in load_nodes()]

    cur_path = DATA / "wikitext_current.json.gz"
    if not cur_path.exists():
        cur = {}
        for b in batches(titles):
            cur.update(contents({"titles": "|".join(b)}))
            print("current", len(cur), flush=True)
            time.sleep(2)
        save_gz(cur, cur_path)

    tpl_path = DATA / "page_templates.json"
    if not tpl_path.exists():
        tpl = {}
        for b in batches(titles):
            for p in query_all({"prop": "templates", "titles": "|".join(b), "tllimit": "max", "tlnamespace": 10}):
                tpl.setdefault(p["title"], []).extend(t["title"] for t in p.get("templates", []))
            print("templates", len(tpl), flush=True)
            time.sleep(2)
        tpl_path.write_text(json.dumps(tpl, indent=0, ensure_ascii=False))
    tpl = json.loads(tpl_path.read_text())

    ttext_path = DATA / "template_wikitext.json.gz"
    if not ttext_path.exists():
        # navigation templates: used by 2+ of our pages and not a maintenance/format template
        from collections import Counter
        use = Counter(t for ts in tpl.values() for t in set(ts))
        skip = ("Template:Cite", "Template:Citation", "Template:Infobox", "Template:Main", "Template:Short",
                "Template:Use ", "Template:Reflist", "Template:Comics", "Template:Sfn", "Template:Efn",
                "Template:Navbox", "Template:Portal", "Template:Webarchive", "Template:Authority",
                "Template:Further", "Template:See ", "Template:Redirect", "Template:Notelist", "Template:'",
                "Template:Nowrap", "Template:Pp", "Template:Div col", "Template:Plainlist")
        names = sorted(t for t, c in use.items() if c >= 2 and not t.startswith(skip) and "/" not in t)
        ttext = {}
        for b in batches(names):
            ttext.update(contents({"titles": "|".join(b)}))
            print("template text", len(ttext), "/", len(names), flush=True)
            time.sleep(2)
        save_gz(ttext, ttext_path)

    red_path = DATA / "redirects.json"
    if not red_path.exists():
        redirects = {}
        for b in batches(titles):
            for p in query_all({"prop": "redirects", "titles": "|".join(b), "rdlimit": "max", "rdnamespace": 0}):
                for rd in p.get("redirects", []):
                    redirects[rd["title"]] = p["title"]
            print("redirects", len(redirects), flush=True)
            time.sleep(2)
        red_path.write_text(json.dumps(redirects, indent=0, ensure_ascii=False))

    snap_path = DATA / "wikitext_snapshot_sample.json.gz"
    revs_path = DATA / "snapshot_revisions.json"
    if not snap_path.exists() and revs_path.exists():
        revs = json.loads(revs_path.read_text())
        snap = {}
        for b in batches([str(v) for v in revs.values()]):
            snap.update(contents({"revids": "|".join(b)}))
            time.sleep(2)
        save_gz(snap, snap_path)
        print("snapshot sample", len(snap))
    print("done")


if __name__ == "__main__":
    main()
