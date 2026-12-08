import pytest
from fastapi.testclient import TestClient
from wordahead.api import app
from wordahead.model import Baseline


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("WORDAHEAD_MODEL", "assets/fixture.json.gz")
    monkeypatch.setenv("WORDAHEAD_DISABLE_TRANSFORMER", "1")

    def unexpected(*args):
        raise AssertionError("startup attempted to train")

    monkeypatch.setattr(Baseline, "train", unexpected)
    with TestClient(app) as c:
        yield c


def test_contract(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/models").json()["models"] == {
        "ngram": True,
        "transformer": False,
    }
    for prefix, mode in [("", "next"), ("ga", "prefix"), ("zzzz", "prefix")]:
        r = client.post(
            "/api/predict", json={"context": "the little ", "prefix": prefix}
        ).json()
        assert r["mode"] == mode and r["model"] == "ngram" and r["inference_ms"] >= 0
        assert len(r["suggestions"]) <= 3 and all(
            w.startswith(prefix) for w in r["suggestions"]
        )
        if prefix == "zzzz":
            assert not r["suggestions"]
    assert client.post("/api/predict", json={"model": "transformer"}).status_code == 503


@pytest.mark.parametrize(
    "body",
    [
        {"model": "other"},
        {"context": "x" * 513},
        {"prefix": "two words"},
        {"count": 200},
    ],
)
def test_invalid(client, body):
    assert client.post("/api/predict", json=body).status_code == 422


def test_size(client):
    assert client.post("/api/predict", content=b"x" * 9000).status_code == 413
