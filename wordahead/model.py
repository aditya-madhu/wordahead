"""Interpolated language model with deterministic prefix lookup."""

import bisect
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path
from .data import words, BREAK, POLICY


class Baseline:
    def __init__(self, counts, meta):
        self.counts = counts
        self.meta = meta
        self.vocab = sorted(counts[""])
        self.totals = {key: sum(row.values()) for key, row in counts.items()}
        self.popular = sorted(self.vocab, key=lambda w: (-counts[""][w], w))

    @classmethod
    def train(cls, corpus, weights=(0.1, 0.3, 0.6)):
        counts = defaultdict(Counter)
        for doc in corpus["docs"]:
            if doc["split"] != "train":
                continue
            for sentence in BREAK.split(doc["text"]):
                a = b = "<s>"
                for w in words(sentence):
                    for key in ("", b, a + " " + b):
                        counts[key][w] += 1
                    a, b = b, w
        meta = dict(
            version=1,
            manifest_sha=corpus["manifest_sha"],
            corpus=corpus["name"],
            weights=weights,
            normalization=POLICY,
            vocabulary=len(counts[""]),
        )
        return cls(dict(counts), meta)

    def ranked_scores(self, left, prefix="", limit=3):
        left = left[-512:]
        prefix = prefix.lower().replace("’", "'")
        a, b = (["<s>", "<s>"] + words(BREAK.split(left)[-1]))[-2:]
        keys = ["", b, a + " " + b]
        if prefix:
            lo = bisect.bisect_left(self.vocab, prefix)
            hi = bisect.bisect_right(self.vocab, prefix + "\uffff")
            pool = self.vocab[lo:hi]
        else:
            pool = set(self.popular[:limit]).union(
                self.counts.get(b, {}), self.counts.get(keys[-1], {})
            )
        rows = [
            (self.counts[k], weight / self.totals[k])
            for k, weight in zip(keys, self.meta["weights"])
            if k in self.counts
        ]
        scored = [
            (w, sum(row.get(w, 0) * factor for row, factor in rows)) for w in pool
        ]
        return sorted(scored, key=lambda pair: (-pair[1], pair[0]))[:limit]

    def rank(self, left, prefix="", limit=3):
        return [w for w, _ in self.ranked_scores(left, prefix, limit)]

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            gzip.compress(
                json.dumps([self.meta, self.counts], sort_keys=True).encode(), mtime=0
            )
        )

    @classmethod
    def load(cls, path):
        meta, counts = json.loads(gzip.decompress(Path(path).read_bytes()))
        if meta["version"] != 1:
            raise ValueError("unsupported model version")
        return cls(counts, meta)
