"""Fetch Wikidata claims for every Marvel character (and the items they point to).

Writes data/wikidata_marvel.json:
  {"characters": {Qid: {...claims we use...}}, "labels": {Qid: label}, "dates": {Qid: "YYYY-MM-DD"}}

Uses the wbgetentities API (50 ids per call) with a plain User-Agent, stdlib only,
so it runs without the venv. Re-running overwrites the cache.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
API = "https://www.wikidata.org/w/api.php"
UA = "02805-course-analysis/0.1 (student project; python urllib)"

# properties we keep
PROPS = {
    "P21": "gender",
    "P463": "member_of",        # team membership
    "P4584": "first_appearance",  # comic issue item
    "P170": "creator",
    "P1080": "universe",
    "P31": "instance_of",
    "P2563": "superpower",
    "P1441": "present_in_work",
}


def get(ids, props="claims|labels"):
    q = {"action": "wbgetentities", "ids": "|".join(ids), "props": props,
         "languages": "en", "format": "json"}
    url = API + "?" + urllib.parse.urlencode(q)
    for attempt in range(10):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["entities"]
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After", "0") or 0) or (5 + 10 * attempt)
            print("retry", attempt, e.code, "wait", wait, flush=True)
            time.sleep(wait)
        except Exception as e:  # noqa: BLE001
            print("retry", attempt, e, flush=True)
            time.sleep(5 + 5 * attempt)
    raise RuntimeError("wikidata failed")


def item_values(claims, pid):
    out = []
    for c in claims.get(pid, []):
        dv = c.get("mainsnak", {}).get("datavalue")
        if dv and dv.get("type") == "wikibase-entityid":
            out.append(dv["value"]["id"])
    return out


def time_value(claims, pid):
    for c in claims.get(pid, []):
        dv = c.get("mainsnak", {}).get("datavalue")
        if dv and dv.get("type") == "time":
            t = dv["value"]["time"]  # +1962-08-00T00:00:00Z or -0384-00-00T00:00:00Z
            sign = "-" if t.startswith("-") else ""
            return sign + t[1:11].replace("-00", "-01")
    return None


def main():
    nodes = [l.rstrip("\n").split("\t") for l in open(DATA / "week1_nodes.tsv", encoding="utf-8")
             if not l.startswith("#")]
    header, rows = nodes[0], nodes[1:]
    qids = [r[header.index("wikidata_id")] for r in rows]
    chars = {}
    for i in range(0, len(qids), 50):
        ents = get(qids[i:i + 50])
        for q, e in ents.items():
            cl = e.get("claims", {})
            rec = {name: item_values(cl, pid) for pid, name in PROPS.items()}
            rec["label"] = e.get("labels", {}).get("en", {}).get("value")
            rec["inception"] = time_value(cl, "P571")
            chars[q] = rec
        time.sleep(0.2)
        print("batch", i, flush=True)

    # second hop: labels for everything referenced + publication dates of first appearances
    ref = sorted({v for r in chars.values() for k in PROPS.values() for v in r[k]})
    labels, dates = {}, {}
    for i in range(0, len(ref), 50):
        ents = get(ref[i:i + 50])
        for q, e in ents.items():
            labels[q] = e.get("labels", {}).get("en", {}).get("value")
            d = time_value(e.get("claims", {}), "P577")
            if d:
                dates[q] = d
        time.sleep(0.2)
        print("batch", i, flush=True)
    out = {"characters": chars, "labels": labels, "dates": dates}
    (DATA / "wikidata_marvel.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))

    n = len(chars)
    def cov(k):
        return sum(1 for r in chars.values() if r[k])
    print(f"{n} characters")
    for k in PROPS.values():
        print(f"  {k:18s} {cov(k):4d}")
    fa = sum(1 for r in chars.values() if any(v in dates for v in r["first_appearance"]))
    print(f"  first-appearance with date {fa}")


if __name__ == "__main__":
    main()
