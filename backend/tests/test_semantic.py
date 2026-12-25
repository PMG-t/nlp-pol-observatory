"""Embedding job and semantic search with a fake provider: no paid calls."""

import os

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from observatory.main import create_app
from observatory.semantic.job import Pacer, embed_corpus
from observatory.semantic.ledger import Ledger
from observatory.semantic.provider import Embedded, NotBilled, Uncertain
from observatory.semantic.service import SemanticService
from observatory.semantic.store import ShardStore, VectorIndex

SPACE = "test:fake:3"
POSTGRES = os.environ.get("OBS_TEST_DATABASE_URL")
POSTS = [("a", "lavoro e salari"), ("b", "clima e alluvioni"), ("c", "  ")]


class FakeEmbedder:
    """Three axes: work, climate, anything else."""

    def __init__(self, failures: list[Exception] | None = None):
        self.calls: list[list[str]] = []
        self.failures = failures or []

    def embed(self, texts):
        self.calls.append(texts)
        if self.failures:
            raise self.failures.pop(0)
        vectors = [[float("lavor" in t.lower()), float("clima" in t.lower()), 0.1] for t in texts]
        return Embedded(vectors, tokens=10 * len(texts))


def _run(tmp_path, database, embedder, budget=1.0, index=None):
    return embed_corpus(
        POSTS, space_id=SPACE, snapshot="test", embedder=embedder, ledger=Ledger(database, budget, 1000.0),
        shards=ShardStore(tmp_path, SPACE), database=database, index=index, log=lambda _: None,
        sleep=lambda _: None,
    )


def test_completed_batches_are_never_paid_twice(tmp_path, database):
    first, second = FakeEmbedder(), FakeEmbedder()
    assert _run(tmp_path, database, first) == {
        "status": "completed", "done": 2, "total": 2, "tokens": 20, "error": None
    }
    assert _run(tmp_path, database, second)["status"] == "completed"
    assert second.calls == []


def test_budget_is_enforced_before_any_request(tmp_path, database):
    embedder = FakeEmbedder()
    result = _run(tmp_path, database, embedder, budget=0.0)
    assert result["status"] == "partial" and "Tetto" in result["error"]
    assert embedder.calls == []


def test_uncertain_requests_count_against_the_budget(tmp_path, database):
    result = _run(tmp_path, database, FakeEmbedder([Uncertain("timeout")]))
    ledger = Ledger(database, 1.0, 1000.0)
    assert result["status"] == "completed"
    # The retried batch is recorded twice: the lost attempt may have been billed.
    assert ledger.spent() > ledger.cost(result["tokens"])


def test_rejected_requests_cost_nothing_and_stop(tmp_path, database):
    embedder = FakeEmbedder([NotBilled("chiave non valida")])
    result = _run(tmp_path, database, embedder)
    assert result["status"] == "partial" and len(embedder.calls) == 1
    assert Ledger(database, 1.0, 1000.0).spent() == 0


def test_pacer_waits_for_the_minute_window():
    now, waits = [0.0], []

    def sleep(seconds):
        waits.append(seconds)
        now[0] += seconds

    pacer = Pacer(1000, clock=lambda: now[0], sleep=sleep)
    pacer.wait(600)
    pacer.wait(600)
    assert waits == [60]


@pytest.mark.skipif(not POSTGRES, reason="vector search needs PostgreSQL with pgvector")
def test_search_ranks_filters_and_caches_queries(engine, tmp_path, database):
    embedder = FakeEmbedder()
    index, shards = VectorIndex(database, SPACE), ShardStore(tmp_path, SPACE)
    posts = engine.cursor().execute("SELECT id, caption FROM posts").fetchall()
    service = SemanticService(SPACE, embedder, Ledger(database, 1.0, 0.02), index, shards)
    embed_corpus(
        posts, space_id=SPACE, snapshot="test", embedder=embedder, ledger=service.ledger, shards=shards,
        database=database, index=index, log=lambda _: None,
    )
    with TestClient(create_app(engine, database, service)) as client:
        found = client.post("/api/v1/semantic/search", json={"q": "clima"}).json()
        assert {item["id"] for item in found["items"][:2]} == {"collab-a", "collab-b"}
        filtered = client.post("/api/v1/semantic/search", json={"q": "clima", "filters": {"party": ["Partito A"]}})
        assert filtered.json()["eligible"] == 2 and filtered.json()["items"][0]["id"] == "collab-a"
        calls = len(embedder.calls)
        client.post("/api/v1/semantic/search", json={"q": "clima"})
        assert len(embedder.calls) == calls
        similar = client.get("/api/v1/semantic/similar/collab-a").json()["items"]
        assert similar[0]["id"] == "collab-b" and "collab-a" not in {item["id"] for item in similar}

    # The index is rebuilt from the stored vectors without calling the provider again.
    with database.transaction() as connection:
        connection.execute(sa.text("DELETE FROM embeddings"))
    calls = len(embedder.calls)
    embed_corpus(
        posts, space_id=SPACE, snapshot="test", embedder=embedder, ledger=service.ledger, shards=shards,
        database=database, index=index, log=lambda _: None,
    )
    assert index.count() == len(posts) and len(embedder.calls) == calls
