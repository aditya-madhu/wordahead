from wordahead.candidates import candidates, choose, recent_words
from wordahead.model import Baseline
from wordahead.experiment import evaluate
from wordahead.transformer import Reranker
import json
from pathlib import Path


def test_case_and_limits():
    base = Baseline.load("assets/fixture.json.gz")
    recent = recent_words("I deployed ZoneCast. My first ZoneCast build.")
    assert recent[:3] == ["build", "ZoneCast", "first"]
    pool, _ = candidates(base, "Today use ", "zo", recent, 12, 1)
    assert pool == ["ZoneCast"]
    assert candidates(base, "Today use ", "zo", [], 12, 1)[0] == []
    assert len(recent_words(" ".join(base.vocab * 3))) <= 48
    for cap in (12, 24, 48):
        pool, _ = candidates(base, "the ", "", recent, cap, 1)
        assert len(pool) <= cap and len({w.lower() for w in pool}) == len(pool)
        assert candidates(base, "the ", "", recent, cap, 0)[0] == base.rank(
            "the ", "", cap
        )


def test_failures_only_use_previous_words():
    base = Baseline.load("assets/fixture.json.gz")
    r = evaluate(["Zonely Zonely"], base, None, 12, 1)
    assert r["words"] == 2 and r["misses"]["vocabulary"] == 1
    assert r["saved"] > 0 and r["next_recall"] == 0.5
    assert len(r["failures"]) == sum(r["misses"].values())


def test_deterministic_rerank():
    pool = ["Zoner", "ZoneCast"]
    model = Reranker(None, lambda left, pool: [-10, -2])
    assert choose(pool, model, "Use ") == ["ZoneCast", "Zoner"]


def test_original_documents_separate():
    data = json.loads(Path("data/everyday.json").read_text())
    all_docs = [
        t for domain in data.values() for split in domain.values() for t in split
    ]
    assert len(set(all_docs)) == len(all_docs)
    assert all(
        len(domain["test"]) >= 2 and len(domain["dev"]) >= 2 for domain in data.values()
    )
