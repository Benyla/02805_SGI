"""Week 1 crawl: re-derive the Marvel snapshot from the Wikipedia API and record
WHERE on each page every link sits.

For each of the 303 characters:
  1. find the last revision on or before the snapshot date (2026-08-26),
  2. fetch the rendered HTML of that revision (action=parse&oldid=...),
  3. also fetch the current revision (for the drift section),
and save raw HTML to week1/cache/ (git-ignored). Then resolve redirects that
point at any of the 303 pages, so a link to "Peter Parker" counts as Spider-Man.

Stdlib only. Polite: one request at a time, User-Agent set, short sleeps.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
CACHE = HERE / "cache"
CACHE.mkdir(exist_ok=True)
API = "https://en.wikipedia.org/w/api.php"
UA = "02805-course-analysis/0.1 (student project; python urllib)"
SNAPSHOT = "2026-08-26T23:59:59Z"


def call(params):
    params = {**params, "format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(12):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After", "0") or 0) + 5 * (attempt + 1)
            print("  retry", attempt, e.code, "wait", wait, flush=True)
            time.sleep(wait)
        except Exception as e:  # noqa: BLE001
            print("  retry", attempt, e, flush=True)
            time.sleep(5 + 5 * attempt)
    raise RuntimeError(url)


def load_nodes():
    lines = [l.rstrip("\n").split("\t") for l in open(DATA / "week1_nodes.tsv", encoding="utf-8")
             if not l.startswith("#")]
    h = lines[0]
    return [dict(zip(h, r)) for r in lines[1:]]


def fetch_one(nid, meta_old):
    title = nid.replace("_", " ")
    safe = urllib.parse.quote(nid, safe="")
    m = meta_old.get(nid)
    if m is None:
        r = call({"action": "query", "prop": "revisions", "titles": title,
                  "rvlimit": 1, "rvstart": SNAPSHOT, "rvdir": "older",
                  "rvprop": "ids|timestamp"})
        rev = r["query"]["pages"][0]["revisions"][0]
        cur = call({"action": "query", "prop": "revisions", "titles": title,
                    "rvlimit": 1, "rvprop": "ids|timestamp"})["query"]["pages"][0]["revisions"][0]
        m = {"snap_rev": rev["revid"], "snap_ts": rev["timestamp"],
             "cur_rev": cur["revid"], "cur_ts": cur["timestamp"]}
    for kind in ("snap",):  # current links come from prop=links in build.py (cheap, batched)
        f = CACHE / f"{safe}.{kind}.html"
        if f.exists():
            continue
        if kind == "cur" and m["cur_rev"] == m["snap_rev"]:
            continue  # unchanged since snapshot
        r = call({"action": "parse", "oldid": m[f"{kind}_rev"], "prop": "text"})
        f.write_text(r["parse"]["text"], encoding="utf-8")
        time.sleep(1.0)
    return nid, m


def main():
    from concurrent.futures import ThreadPoolExecutor, as_completed
    nodes = load_nodes()
    meta_path = CACHE / "revisions.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    with ThreadPoolExecutor(max_workers=1) as ex:
        futs = [ex.submit(fetch_one, n["node_id"], meta) for n in nodes]
        for i, f in enumerate(as_completed(futs)):
            nid, m = f.result()
            meta[nid] = m
            if i % 10 == 0:
                meta_path.write_text(json.dumps(meta, indent=1))
                print(f"{i}/{len(nodes)}", flush=True)
    meta_path.write_text(json.dumps(meta, indent=1))

    # redirects that point at our pages
    red_path = CACHE / "redirects.json"
    if not red_path.exists():
        redirects = {}
        titles = [n["node_id"].replace("_", " ") for n in nodes]
        for j in range(0, len(titles), 50):
            cont = {}
            while True:
                r = call({"action": "query", "prop": "redirects", "titles": "|".join(titles[j:j + 50]),
                          "rdlimit": "max", "rdnamespace": 0, **cont})
                for p in r["query"]["pages"]:
                    for rd in p.get("redirects", []):
                        redirects[rd["title"]] = p["title"]
                if "continue" not in r:
                    break
                cont = r["continue"]
        red_path.write_text(json.dumps(redirects, indent=1, ensure_ascii=False))
    print("done")


if __name__ == "__main__":
    main()
