"""Week 7, stage A (slow, cached): read every Marvel page with two pretrained models.

  1. spaCy en_core_web_sm NER over every paragraph: all PERSON / ORG / other spans,
     with paragraph and sentence index, so stage B can build co-mention networks
     at two units (sentence, paragraph).
  2. all-MiniLM-L6-v2 page embeddings: pages cut into ~180-word passages along
     sentence boundaries, each passage embedded, page vector = mean of the
     normalised passage vectors (the course's passage rule).

Writes week7/cache/ner.json.gz and week7/cache/emb.npz (git-ignored, ~5 min to rebuild).
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from common import pages, paragraphs, split_sentences  # noqa: E402

CACHE = HERE / "cache"
CACHE.mkdir(exist_ok=True)
CHUNK_WORDS = 180


def ner():
    import spacy
    nlp = spacy.load("en_core_web_sm", disable=["lemmatizer"])
    P = pages()
    out = {}
    for i, (k, text) in enumerate(sorted(P.items())):
        paras = paragraphs(text)
        rows = []
        for pi, doc in enumerate(nlp.pipe(paras, batch_size=64)):
            for si, sent in enumerate(doc.sents):
                for ent in sent.ents:
                    rows.append([pi, si, ent.label_, ent.text])
        out[k] = {"n_paras": len(paras), "ents": rows}
        if i % 25 == 0:
            print("ner", i, k, flush=True)
    with gzip.open(CACHE / "ner.json.gz", "wt", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)


def embed():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    P = pages()
    ids = sorted(P)
    passages, owner = [], []
    for k in ids:
        cur, n = [], 0
        for p in paragraphs(P[k]):
            for s in split_sentences(p):
                w = len(s.split())
                if n + w > CHUNK_WORDS and cur:
                    passages.append(" ".join(cur))
                    owner.append(k)
                    cur, n = [], 0
                cur.append(s)
                n += w
        if cur:
            passages.append(" ".join(cur))
            owner.append(k)
    print("passages", len(passages), flush=True)
    V = model.encode(passages, batch_size=64, show_progress_bar=False, normalize_embeddings=True)
    owner = np.array(owner)
    page_vecs = np.stack([V[owner == k].mean(0) for k in ids])
    page_vecs /= np.linalg.norm(page_vecs, axis=1, keepdims=True)
    np.savez_compressed(CACHE / "emb.npz", ids=np.array(ids), page=page_vecs, n_passages=len(passages))


if __name__ == "__main__":
    which = sys.argv[1:] or ["ner", "embed"]
    if "ner" in which:
        ner()
    if "embed" in which:
        embed()
    print("done")
