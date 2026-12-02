"""Fetch the wikitext of all 303 Marvel pages, as of the snapshot date and today.

The rendered-HTML route (week1/crawl.py) is rate-limited to ~1 page/minute for
anonymous clients, so this script uses the cheap calls instead:
  1. per title: the last revision id on or before 2026-08-26 (tiny query, 1/s)
  2. batched by 50 revision ids: the snapshot wikitext
  3. batched by 50 titles: today's wikitext
  4. batched by 50 titles: redirects that point at each page
Writes data/wikitext_snapshot.json.gz, data/wikitext_current.json.gz, data/redirects.json.
Stdlib only.
"""
import gzip
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week1"))
from crawl import SNAPSHOT, call, load_nodes  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
REVS = DATA / "snapshot_revisions.json"


def main():
    nodes = load_nodes()
    titles = [n["node_id"].replace("_", " ") for n in nodes]
    revs = json.loads(REVS.read_text()) if REVS.exists() else {}
    # reuse revision ids the HTML crawl already found
    old = Path(__file__).resolve().parents[1] / "week1" / "cache" / "revisions.json"
    if old.exists():
        for k, v in json.loads(old.read_text()).items():
            revs.setdefault(k.replace("_", " "), v["snap_rev"])
    for i, t in enumerate(titles):
        if t in revs:
            continue
        r = call({"action": "query", "prop": "revisions", "titles": t, "rvlimit": 1,
                  "rvstart": SNAPSHOT, "rvdir": "older", "rvprop": "ids"})
        revs[t] = r["query"]["pages"][0]["revisions"][0]["revid"]
        if i % 20 == 0:
            REVS.write_text(json.dumps(revs, indent=0))
            print("revid", i, flush=True)
        time.sleep(0.8)
    REVS.write_text(json.dumps(revs, indent=0))

    def content(params):
        r = call({"action": "query", "prop": "revisions", "rvprop": "ids|content",
                  "rvslots": "main", **params})
        out = {}
        for p in r["query"]["pages"]:
            rv = p["revisions"][0]
            out[p["title"]] = {"revid": rv["revid"], "text": rv["slots"]["main"]["content"]}
        return out

    snap, cur = {}, {}
    ids = [str(revs[t]) for t in titles]
    for i in range(0, len(ids), 50):
        snap.update(content({"revids": "|".join(ids[i:i + 50])}))
        print("snapshot batch", i, flush=True)
        time.sleep(2)
    for i in range(0, len(titles), 50):
        cur.update(content({"titles": "|".join(titles[i:i + 50])}))
        print("current batch", i, flush=True)
        time.sleep(2)
    with gzip.open(DATA / "wikitext_snapshot.json.gz", "wt", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False)
    with gzip.open(DATA / "wikitext_current.json.gz", "wt", encoding="utf-8") as f:
        json.dump(cur, f, ensure_ascii=False)

    redirects = {}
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
            time.sleep(1)
        time.sleep(1)
    (DATA / "redirects.json").write_text(json.dumps(redirects, indent=0, ensure_ascii=False))
    print(f"snapshot {len(snap)}, current {len(cur)}, redirects {len(redirects)}")


if __name__ == "__main__":
    main()
