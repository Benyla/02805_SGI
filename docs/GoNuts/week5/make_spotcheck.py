"""Build week5/spotcheck.html: a blind, click-through labelling page for a human
spot-check of the AI-made labels in handlabels.tsv.

    python docs/GoNuts/week5/make_spotcheck.py

30 sentences are drawn from the 100 test sentences with a fixed seed and embedded
in the page, so it works when opened straight from disk (no server). The AI's
labels are embedded too but only shown after the last answer. The page downloads
handlabels_human.tsv (same columns as handlabels.tsv); put it in week5/ and rerun
build.py to get the human-vs-AI agreement on the post.
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import nodes  # noqa: E402

N_SAMPLE = 30
SEED = 31


def main():
    names = {n["node_id"]: n["name"] for n in nodes()}
    rows = []
    for l in open(HERE / "handlabels.tsv", encoding="utf-8"):
        if l.startswith("source\t") or not l.strip():
            continue
        a, b, g, s = l.rstrip("\n").split("\t")[:4]
        rows.append({"a": a, "b": b, "an": names.get(a, a), "bn": names.get(b, b), "ai": int(g), "s": s})
    sample = random.Random(SEED).sample(rows, N_SAMPLE)
    html = (HERE / "spotcheck_template.html").read_text(encoding="utf-8")
    html = html.replace("/*__DATA__*/[]", json.dumps(sample, ensure_ascii=False))
    (HERE / "spotcheck.html").write_text(html, encoding="utf-8")
    print(f"wrote week5/spotcheck.html with {len(sample)} sentences")


if __name__ == "__main__":
    main()
