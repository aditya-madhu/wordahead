"""Engine-only evaluation and an exact-text sequential acceptance simulation."""

from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import os
import math
import platform
import statistics
import sys
from collections import defaultdict
from time import perf_counter
from .data import WORD
from .model import Baseline
from . import transformer


def passages(corpus, split, limit):
    for doc in corpus["docs"]:
        if doc["split"] != split:
            continue
        text = doc["text"]
        tokens = list(WORD.finditer(text))
        if len(tokens) <= limit:
            yield text
            continue
        # Contiguous interior passage, starting at a word boundary, empty initial context.
        i = (len(tokens) - limit) // 2
        yield text[tokens[i].start() : tokens[i + limit - 1].end()]


def savings(word, prefix):
    return max(0, len(word) - len(prefix) - 1)


def simulate(text, engine):
    saved = accepted = 0
    for m in WORD.finditer(text):
        word = m.group()
        left = text[max(0, m.start() - 512) : m.start()]
        for k in range(len(word) - 1):
            if k == 0 and left and not left[-1].isspace():
                continue
            pred = engine.rank(left, word[:k])
            if (
                pred
                and word[:k] + pred[0][k:] == word
                and pred[0].startswith(word[:k].lower())
            ):
                saved += savings(word, word[:k])
                accepted += 1
                break
    return len(text), accepted, saved


def metrics(rows):
    n = len(rows)
    if not n:
        return dict(
            n=0,
            top1=0,
            top3=0,
            coverage=0,
            recall=0,
            oov=0,
            oov_top3=0,
            p50_ms=0,
            p95_ms=0,
        )
    times = sorted(r[5] for r in rows)
    return dict(
        n=n,
        top1=sum(r[0] for r in rows) / n,
        top3=sum(r[1] for r in rows) / n,
        coverage=sum(r[2] for r in rows) / n,
        recall=sum(r[3] for r in rows) / n,
        oov=sum(r[4] for r in rows),
        oov_top3=sum(r[4] and r[1] for r in rows),
        p50_ms=statistics.median(times),
        p95_ms=times[math.ceil(0.95 * n) - 1],
    )


def evaluate(engine, base, texts, load_ms):
    groups = defaultdict(list)
    failures = []
    vocab = set(base.vocab)
    engine.rank("the ", "")
    keys = accepted = saved = 0
    for text in texts:
        for match in WORD.finditer(text):
            word = match.group().lower()
            left = text[max(0, match.start() - 512) : match.start()]
            for k in range(min(4, len(word))):
                prefix = word[:k]
                pool = base.rank(left, prefix, transformer.CAP)
                start = perf_counter()
                pred = engine.rank(left, prefix)
                ms = (perf_counter() - start) * 1000
                row = (
                    pred[:1] == [word],
                    word in pred,
                    bool(pred),
                    word in pool,
                    word not in vocab,
                    ms,
                )
                groups["next" if not k else f"prefix {k}"].append(row)
                if not k and word not in pred and len(failures) < 5:
                    failures.append(
                        dict(context=left[-48:], target=word, predicted=pred)
                    )
        count, hits, delta = simulate(text, engine)
        keys += count
        accepted += hits
        saved += delta
    whole = [row for group in groups.values() for row in group]
    return dict(
        metrics={k: metrics(v) for k, v in {"all": whole, **groups}.items()},
        load_ms=load_ms,
        keys=keys,
        accepted=accepted,
        saved=saved,
        failures=failures,
    )


def run(corpus, model, limit, required=False):
    start = perf_counter()
    base = Baseline.load(model)
    cold = (perf_counter() - start) * 1000
    if base.meta["manifest_sha"] != corpus["manifest_sha"]:
        raise ValueError("model/corpus manifest mismatch")
    texts = list(passages(corpus, "test", limit))
    result = dict(
        source=corpus["name"],
        fixture=corpus["fixture"],
        split="test",
        subset=f"Centered contiguous passage, up to {limit} words per test work",
        manifest_sha=corpus["manifest_sha"],
        test_ids=[d["id"] for d in corpus["docs"] if d["split"] == "test"],
        stats=corpus["stats"],
        model=base.meta,
        platform=platform.platform(),
        processor=platform.processor() or platform.machine(),
        python=sys.version.split()[0],
        checkpoint=transformer.MODEL,
        revision=transformer.REV,
        candidate_cap=transformer.CAP,
        context_tokens=64,
        models={"ngram": evaluate(base, base, texts, cold)},
        unavailable=[],
    )
    try:
        start = perf_counter()
        reranker = transformer.load(base)
        extra = (perf_counter() - start) * 1000
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        if required:
            raise
        result["unavailable"].append(
            f"Transformer reranker ({type(exc).__name__}; no measurement)"
        )
    else:
        result["models"]["transformer"] = evaluate(reranker, base, texts, cold + extra)
    return describe(result)


def describe(result):
    """Attach runtime information and an explicit interactive latency budget."""
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                result["processor"] = line.partition(":")[2].strip()
                break
    result["cpu_threads_cap"] = min(4, os.cpu_count() or 1)
    result["packages"] = {}
    for package in ("torch", "transformers"):
        try:
            result["packages"][package] = version(package)
        except PackageNotFoundError:
            pass
    models = result["models"]
    responsive = [k for k, v in models.items() if v["metrics"]["all"]["p95_ms"] <= 100]
    if responsive:
        default = min(
            responsive,
            key=lambda k: (-models[k]["saved"], models[k]["metrics"]["all"]["p95_ms"]),
        )
    else:
        default = min(models, key=lambda k: models[k]["metrics"]["all"]["p95_ms"])
    name = {"ngram": "N-gram baseline", "transformer": "Transformer reranker"}[default]
    result["conclusion"] = (
        f"Demo default: {name}. Choose the greatest simulated savings among engines with warm p95 at or below 100 ms; if neither qualifies, choose the faster engine."
        if len(models) > 1
        else "Use the n-gram baseline for the demo. Only the baseline was measured."
    )
    return result


def report(r):
    lines = [
        "# WordAhead benchmark",
        "",
        r["source"] + " — " + r["subset"],
        "",
        r["conclusion"],
        "",
        f"Test work IDs: {r['test_ids']}. {r['platform']}, {r['processor']}, Python {r['python']}.",
        "",
    ]
    for name, run in r["models"].items():
        lines += [
            "",
            "## "
            + (
                {"ngram": "N-gram baseline", "transformer": "Transformer reranker"}[
                    name
                ]
            ),
            "",
            f"Saved {run['saved']} of {run['keys']} character actions with {run['accepted']} acceptances. Cold load {run['load_ms']:.2f} ms.",
            "",
            "| Task | Eligible | Top 1 | Top 3 | Coverage | Candidate recall | OOV hits / OOV | p50 ms | p95 ms |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for task, v in run["metrics"].items():
            lines.append(
                f"| {task} | {v['n']} | {v['top1']:.1%} | {v['top3']:.1%} | {v['coverage']:.1%} | {v['recall']:.1%} | {v['oov_top3']}/{v['oov']} | {v['p50_ms']:.3f} | {v['p95_ms']:.3f} |"
            )
        lines += ["", "### Missed next words", ""] + [
            f"- After {f['context']!r}, target **{f['target']}**, suggestions {', '.join(f['predicted'])}."
            for f in run["failures"]
        ]
    return "\n".join(
        lines
        + [
            "",
            *r["unavailable"],
            "",
            "Reproduce with the commands in README.md. See docs/notes.md for the evaluation protocol.",
            "",
        ]
    )
