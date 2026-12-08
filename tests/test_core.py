import json
from pathlib import Path
import pytest
from wordahead.data import prepare, body, words
from wordahead.model import Baseline
from wordahead.bench import simulate, metrics, savings, passages
from wordahead.transformer import Reranker, candidate_ids


@pytest.fixture
def corpus():
    return prepare("data/fixture.json")


@pytest.fixture
def base(corpus):
    return Baseline.train(corpus)


def test_normalization():
    text = "heading\n*** START OF THE PROJECT GUTENBERG EBOOK TEST ***\n“I’ll   re-read\n42 pages.”\n*** END OF THIS PROJECT GUTENBERG EBOOK TEST ***\nfooter"
    assert body(text, True) == '"I\'ll re-read 42 pages."'
    assert words(body(text, True)) == ["i'll", "re", "read", "pages"]


def test_markers():
    for text in ["hello", "*** START OF THE PROJECT GUTENBERG EBOOK X ***\nhi"]:
        with pytest.raises(ValueError, match="ambiguous"):
            body(text, True)


def test_manifest(corpus):
    for doc in corpus["docs"]:
        assert all(
            doc[k]
            for k in ("title", "author", "id", "url", "date", "split", "content_sha")
        )
    assert corpus["stats"]["test"]["training_token_coverage"] < 1


@pytest.mark.parametrize("field", ["work", "duplicate"])
def test_leakage(tmp_path, field):
    spec = json.loads(Path("data/fixture.json").read_text())
    for d in spec["works"]:
        d["path"] = str((Path("data") / d["path"]).resolve())
    if field == "work":
        spec["works"][-1]["work"] = spec["works"][0]["work"]
    else:
        spec["works"][-1]["path"] = spec["works"][0]["path"]
    f = tmp_path / "manifest"
    f.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="leakage"):
        prepare(f)


def test_rank_and_counts(base):
    assert base.counts["the little"]["gate"] == 3
    assert base.rank("the little ", "ga") == ["gate", "garden"]
    assert base.rank("unseen planet ") == base.popular[:3]
    assert base.rank("the little. ") == base.rank("")
    assert base.rank("", "zzzz") == []
    assert Baseline({"": {"b": 2, "a": 2}}, {"weights": [1, 0, 0]}).rank("unknown") == [
        "a",
        "b",
    ]


def test_versioned_roundtrip(base, tmp_path):
    p = tmp_path / "model.gz"
    base.save(p)
    other = Baseline.load(p)
    assert other.meta["version"] == 1 and other.rank("the little ") == base.rank(
        "the little "
    )


def test_reranking(base):
    calls = []

    def score(left, pool):
        calls.append(pool)
        return range(len(pool))

    r = Reranker(base, score)
    assert r.rank("the little ", "ga") == ["garden", "gate"]
    assert all(w.isalpha() for w in calls[0])
    assert r.rank("", "zzzz") == []

    class Tokens:
        def encode(self, text, add_special_tokens):
            assert text == " ferryman"
            return [321, 12]

    assert candidate_ids(Tokens(), "the ", "ferryman") == [321, 12]


def test_metrics_and_simulation():
    class Fixed:
        def rank(self, left, prefix):
            return ["boat"] if prefix.lower() in ("", "b", "bo") else []

    # One Tab vs four letters, then all punctuation and spaces are typed.
    assert simulate("boat, boat!", Fixed()) == (11, 2, 6)
    assert simulate("Boat.", Fixed()) == (5, 1, 2)
    assert savings("boat", "bo") == 1
    row = metrics([(1, 1, 1, 1, False, 0.1), (0, 0, 1, 0, True, 0.2)])
    assert (
        row["top1"] == 0.5
        and row["coverage"] == 1
        and row["oov"] == 1
        and row["p95_ms"] == 0.2
    )


def test_passage_limits(corpus):
    window = list(passages(corpus, "test", 4))
    assert len(window) == 1 and len(words(window[0])) == 4


def test_author_isolation_and_ambiguous_records(tmp_path):
    from wordahead.data import AmbiguousCorpus

    spec = json.loads(Path("data/fixture.json").read_text())
    spec["fixture"] = False
    for item in spec["works"]:
        file = tmp_path / (item["id"] + ".txt")
        content = (Path("data") / item["path"]).read_text()
        file.write_text(
            "*** START OF THE PROJECT GUTENBERG EBOOK "
            + item["id"]
            + " ***\n"
            + content
            + "\n*** END OF THIS PROJECT GUTENBERG EBOOK X ***\n"
        )
        item["path"] = file.name
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match="split leakage"):
        prepare(manifest)
    for item in spec["works"]:
        item["author"] = item["id"]
    manifest.write_text(json.dumps(spec))
    (tmp_path / "clock.txt").write_text("A book with uncertain boundaries.")
    with pytest.raises(AmbiguousCorpus) as err:
        prepare(manifest)
    assert err.value.issues[0]["id"] == "clock"
