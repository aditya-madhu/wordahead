"""Compare candidate pools on disjoint development and held-out documents."""

import argparse
import json
import math
import platform
import hashlib
from pathlib import Path
from time import perf_counter
from .candidates import candidates, choose, recent_words
from .model import Baseline
from .data import WORD, prepare
from .transformer import load, REV

CONFIGS = [("12", 12, 0), ("24", 24, 0), ("48", 48, 0), ("12 + draft", 12, None)]


def evaluate(texts, base, reranker, cap, reserve, adaptive=False):
    keys = saved = accepted = hits = eligible = 0
    failures = dict(vocabulary=0, pool=0, ranking=0)
    times = []
    changed = 0
    examples = []
    for doc_index, text in enumerate(texts):
        keys += len(text)
        for m in WORD.finditer(text):
            word = m.group()
            left = text[: m.start()]
            recent = recent_words(left) if reserve else []
            used = False
            for k in range(len(word)):
                if k and used:
                    break
                prefix = word[:k]
                start = perf_counter()
                pool, uncertain = candidates(
                    base, left[-512:], prefix, recent, cap, reserve
                )
                top = choose(
                    pool,
                    reranker if not adaptive or uncertain and len(pool) > 1 else None,
                    left,
                )
                times.append((perf_counter() - start) * 1000)
                if k == 0:
                    eligible += 1
                    true = word.lower()
                    listed = true in [w.lower() for w in pool]
                    hits += listed
                    if true not in [w.lower() for w in top]:
                        if true not in base.counts[""] and true not in [
                            w.lower() for w in recent
                        ]:
                            reason = "vocabulary"
                        elif not listed:
                            reason = "pool"
                        else:
                            reason = "ranking"
                        failures[reason] += 1
                        examples.append(
                            dict(
                                document=doc_index,
                                offset=m.start(),
                                target=word,
                                reason=reason,
                                suggestions=top,
                            )
                        )
                    changed += pool[:1] != top[:1]
                if k == 0 and left and not left[-1].isspace():
                    continue
                if top and prefix + top[0][k:] == word and len(word) - k > 1:
                    saved += len(word) - k - 1
                    accepted += 1
                    used = True
    return dict(
        words=eligible,
        keys=keys,
        saved=saved,
        accepted=accepted,
        per1000=1000 * saved / keys,
        next_recall=hits / eligible,
        misses=failures,
        next_top3=1 - sum(failures.values()) / eligible,
        p95_ms=sorted(times)[math.ceil(0.95 * len(times)) - 1],
        calls=len(times),
        changed_top1=changed,
        failures=examples,
    )


def documents():
    data = json.loads(Path("data/everyday.json").read_text())
    corpus = prepare("data/gutenberg.json")
    data["fiction"] = {}
    for split in ("dev", "test"):
        text = next(d["text"] for d in corpus["docs"] if d["split"] == split)
        tokens = list(WORD.finditer(text))
        windows = []
        for fraction in (0.25, 0.50, 0.75):
            i = int(fraction * len(tokens))
            windows.append(text[tokens[i].start() : tokens[i + 16].end()])
        data["fiction"][split] = windows
    return data


def adaptive_rows(data, base, engine, reserve):
    return [
        dict(
            engine="Adaptive (settled)",
            config="12 + draft",
            domain=domain,
            **evaluate(splits["test"], base, engine, 12, reserve, adaptive=True),
        )
        for domain, splits in data.items()
    ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", default="runs/experiment.json")
    p.add_argument("--baseline-only", action="store_true")
    a = p.parse_args()
    base = Baseline.load("assets/gutenberg-demo.json.gz")
    data = documents()
    dev = [text for domain in data.values() for text in domain["dev"]]
    trials = {r: evaluate(dev, base, None, 12, r)["saved"] for r in (1, 2, 3)}
    reserve = max(trials, key=trials.get)
    engines = {"N-gram": None}
    if not a.baseline_only:
        engines["Transformer"] = load(base)
    rows = []
    for engine, model in engines.items():
        choose(["river", "tree"], model, "the ")
        for label, cap, slots in CONFIGS:
            for domain, splits in data.items():
                row = evaluate(
                    splits["test"],
                    base,
                    model,
                    cap,
                    reserve if slots is None else slots,
                )
                rows.append(dict(engine=engine, config=label, domain=domain, **row))
            print(engine, label, flush=True)
    if "Transformer" in engines:
        rows.extend(adaptive_rows(data, base, engines["Transformer"], reserve))
    out = dict(
        revision=REV,
        base_manifest=base.meta["manifest_sha"],
        sample_sha256=hashlib.sha256(
            json.dumps(data, sort_keys=True).encode()
        ).hexdigest(),
        platform=platform.platform(),
        reserve=reserve,
        dev_savings=trials,
        rows=rows,
        documents={
            d: {k: len(v) for k, v in splits.items()} for d, splits in data.items()
        },
    )
    dest = Path(a.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
