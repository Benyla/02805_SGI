"""Parse the comics-character infobox of every Marvel page (today's wikitext).

    python docs/GoNuts/tools/infobox.py   -> data/infobox.json

Per node_id: debut (raw), debut_year, teams (from 'alliances'), partners,
aliases, real_name, creators. Teams are normalised to the link target when the
entry is a wiki-link ("[[Avengers (comics)|Avengers]]" -> "Avengers (comics)")
and to plain text otherwise.

Infoboxes come from the current revision (Dec 2026), not the Aug 2026 snapshot:
debut dates and team lists rarely change, and the batched current fetch was
the only route the API rate limits allowed.
"""
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "tools"))


def infobox_text(wt):
    m = re.search(r"\{\{\s*Infobox", wt, re.I)
    if not m:
        return ""
    i, depth = m.start(), 0
    while i < len(wt) - 1:
        two = wt[i:i + 2]
        if two == "{{":
            depth += 1
            i += 2
            continue
        if two == "}}":
            depth -= 1
            i += 2
            if depth == 0:
                return wt[m.start():i]
            continue
        i += 1
    return wt[m.start():]


def fields(box):
    """Top-level |name = value pairs (nested templates and links kept intact)."""
    out, depth, cur, buf = {}, 0, None, []
    i = 0
    s = box[2:-2] if box.endswith("}}") else box[2:]
    parts, start = [], 0
    while i < len(s):
        two = s[i:i + 2]
        if two in ("{{", "[["):
            depth += 1
            i += 2
            continue
        if two in ("}}", "]]"):
            depth -= 1
            i += 2
            continue
        if s[i] == "|" and depth == 0:
            parts.append(s[start:i])
            start = i + 1
        i += 1
    parts.append(s[start:])
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            out[k.strip().lower()] = v.strip()
    return out


def strip_refs(v):
    v = re.sub(r"<ref[^>]*/>", "", v)
    v = re.sub(r"<ref[^>]*>.*?</ref>", "", v, flags=re.S)
    return re.sub(r"<!--.*?-->", "", v, flags=re.S)


def list_items(v):
    """Items of a {{ubl|..}}/{{plainlist|..}}/bullet/<br> list, each as (target, label)."""
    v = strip_refs(v)
    v = re.sub(r"\{\{\s*(ubl|unbulleted list|plainlist|plain list|flatlist|hlist|bulleted list)\s*\|", "", v, flags=re.I)
    v = v.replace("}}", "")
    raw = re.split(r"\n\s*\*|<br\s*/?>|\|(?![^\[]*\]\])", v)
    items = []
    for it in raw:
        it = it.strip(" *\n'")
        if not it:
            continue
        m = re.search(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]", it)
        if m:
            items.append((m.group(1).strip(), (m.group(2) or m.group(1)).strip()))
        else:
            txt = re.sub(r"\(.*?\)|''+", "", it).strip()
            if 2 < len(txt) < 60:
                items.append((None, txt))
    return items


def main():
    wt = json.load(gzip.open(DATA / "wikitext_current.json.gz", "rt", encoding="utf-8"))
    from common import nodes
    out = {}
    for n in nodes():
        title = n["node_id"].replace("_", " ")
        page = wt.get(title)
        if not page:
            continue
        box = infobox_text(page["text"])
        f = fields(box) if box else {}
        debut = strip_refs(f.get("debut", "") or f.get("first", ""))
        years = re.findall(r"\b(19[3-9]\d|20[0-2]\d)\b", debut)
        teams = list_items(f.get("alliances", "")) if f.get("alliances") else []
        out[n["node_id"]] = {
            "has_infobox": bool(box),
            "debut": re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", debut).replace("''", "").strip()[:160],
            "debut_year": int(years[0]) if years else None,
            "teams": [{"target": t, "label": l} for t, l in teams],
            "partners": [{"target": t, "label": l} for t, l in list_items(f.get("partners", ""))] if f.get("partners") else [],
            "aliases": [l for _, l in list_items(f.get("aliases", ""))] if f.get("aliases") else [],
            "real_name": re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", strip_refs(f.get("real_name", "") or f.get("alter_ego", "") or f.get("full_name", ""))).replace("''", "").strip(),
            "creators": [l for _, l in list_items(f.get("creators", ""))] if f.get("creators") else [],
            "hero": bool(f.get("hero")), "villain": bool(f.get("villain")),
        }
    (DATA / "infobox.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    n = len(out)
    print(f"{n} pages; infobox {sum(v['has_infobox'] for v in out.values())}; "
          f"debut_year {sum(v['debut_year'] is not None for v in out.values())}; "
          f"teams {sum(bool(v['teams']) for v in out.values())}; aliases {sum(bool(v['aliases']) for v in out.values())}")


if __name__ == "__main__":
    main()
