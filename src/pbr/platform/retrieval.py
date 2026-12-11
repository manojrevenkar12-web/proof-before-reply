"""Hybrid retrieval over the help centre: BM25 over words plus cosine over hashed character trigrams, German-aware.

With a tenant's version, articles that do not apply to it are filtered out; if no article for a topic applies yet
(the help centre lags a release), the closest one is returned and marked stale so the answer gets proved, not trusted.
"""

from __future__ import annotations

import math
import re
import zlib
from collections import Counter

import numpy as np

from pbr.world.procedures import Article

WORD = re.compile(r"[a-zäöüß0-9]+(?:-[a-z0-9]+)?", re.I)
STOP = {"der", "die", "das", "und", "ich", "wie", "wir", "für", "mit", "the", "and", "how", "do", "we", "our", "for", "with", "ist", "ein", "eine", "an", "a", "to", "in", "is"}
DIM = 512


def words(text: str) -> list[str]:
    out = []
    for w in WORD.findall(text.lower()):
        if w in STOP:
            continue
        for suf in ("ungen", "ung", "en", "er", "es", "e", "s"):  # a light German/English stemmer
            if len(w) > 5 and w.endswith(suf):
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def embed(text: str) -> np.ndarray:
    v = np.zeros(DIM)
    t = " ".join(words(text))
    for i in range(len(t) - 2):
        v[zlib.crc32(t[i : i + 3].encode()) % DIM] += 1.0
    n = np.linalg.norm(v)
    return v / n if n else v


class Index:
    def __init__(self, articles: list[Article]):
        self.arts = articles
        self.bags = [Counter(words(a.title + " " + a.body)) for a in articles]
        self.vecs = [embed(a.title + " " + a.body) for a in articles]
        self.df = Counter(w for b in self.bags for w in set(b))
        self.avg = sum(sum(b.values()) for b in self.bags) / max(1, len(self.bags))

    def search(self, query: str, product: str, week: int, version: str | None = None, lang: str | None = None, k: int = 4) -> list[dict]:
        q, qv = words(query), embed(query)
        n = len(self.arts)
        hits = []
        for i, a in enumerate(self.arts):
            if a.product != product or a.published_week > week or (lang and a.lang != lang):
                continue
            b, dl, bm = self.bags[i], sum(self.bags[i].values()), 0.0
            for w in set(q):
                f = b.get(w, 0)
                if f:
                    idf = math.log(1 + (n - self.df[w] + 0.5) / (self.df[w] + 0.5))
                    bm += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * dl / self.avg))
            hits.append((bm, float(qv @ self.vecs[i]), a))
        if not hits:
            return []
        top = max(h[0] for h in hits) or 1.0
        ranked = sorted(hits, key=lambda h: -(0.6 * h[0] / top + 0.4 * h[1]))
        out = []
        for _bm, _cos, a in ranked:
            applies = version is None or version in a.versions
            if version is not None and not applies and any(x.block == a.block and version in x.versions for _, _, x in ranked):
                continue  # a newer article for this topic applies; drop the stale one
            out.append({"id": a.id, "block": a.block, "title": a.title, "versions": a.versions, "stale": version is not None and not applies, "body": a.body, "steps": a.steps})
            if len(out) == k:
                break
        return out
