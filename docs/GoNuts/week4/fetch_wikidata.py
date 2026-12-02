"""Week 4: Wikidata labels for the 1,444 philosophers.

Three independent "juries" for the network's communities:
  time    -> birth year (P569)
  place   -> languages spoken/written (P1412), falling back to citizenship (P27)
  thought -> movement (P135), plus "influenced by" (P737) as a lineage check

Writes data/wikidata_philosophers.json. Stdlib only.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from fetch_wikidata import get, item_values, time_value  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"
PROPS = {"P135": "movement", "P1412": "languages", "P27": "citizenship",
         "P737": "influenced_by", "P106": "occupation", "P19": "birthplace"}


def main():
    rows = [l.rstrip("\n").split("\t") for l in open(DATA / "week4_philosophers_nodes.tsv", encoding="utf-8")
            if not l.startswith("#")]
    h = rows[0]
    qids = [r[h.index("wikidata_id")] for r in rows[1:] if r[h.index("wikidata_id")].startswith("Q")]
    people = {}
    for i in range(0, len(qids), 50):
        for q, e in get(qids[i:i + 50]).items():
            cl = e.get("claims", {})
            rec = {name: item_values(cl, pid) for pid, name in PROPS.items()}
            rec["born"] = time_value(cl, "P569")
            rec["died"] = time_value(cl, "P570")
            people[q] = rec
        time.sleep(0.3)
        print(i, flush=True)
    ref = sorted({v for r in people.values() for k in ("movement", "languages", "citizenship") for v in r[k]})
    labels = {}
    for i in range(0, len(ref), 50):
        for q, e in get(ref[i:i + 50], props="labels").items():
            labels[q] = e.get("labels", {}).get("en", {}).get("value")
        time.sleep(0.3)
    (DATA / "wikidata_philosophers.json").write_text(
        json.dumps({"people": people, "labels": labels}, indent=1, ensure_ascii=False))
    n = len(people)
    for k in list(PROPS.values()) + ["born"]:
        print(f"{k:14s} {sum(1 for r in people.values() if r[k])}/{n}")


if __name__ == "__main__":
    main()
