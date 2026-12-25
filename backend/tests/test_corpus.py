"""Corpus engine behaviour on small synthetic Parquet fixtures (never exposed as results)."""

from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec
from observatory.corpus.sources import LocalSource
from observatory.corpus.text import parse_query, segments
from observatory.main import create_app


def _write(path: Path, sql: str) -> Path:
    duckdb.connect().execute(f"COPY ({sql}) TO '{path.as_posix()}' (FORMAT parquet)")
    return path


def _post(pid, code, author, day, caption, comments) -> str:
    return (
        f"SELECT '{pid}' AS _id, 'https://www.instagram.com/{author}/p/{code}/' AS uri, '{author}' AS author, "
        f"TIMESTAMP '2025-01-{day:02d} 10:00:00' AS datetime, '{caption}' AS caption, ['Politics'] AS topics, "
        "0.1 AS sentiment_positive, 0.1 AS sentiment_neutral, 0.8 AS sentiment_negative, "
        "0.9 AS hate_speech_acceptable, 0.05 AS hate_speech_inappropriate, 0.03 AS hate_speech_offensive, "
        f"0.02 AS hate_speech_violent, {comments}::BIGINT AS comments_ids_count"
    )


def _comments(post_ref: str, count: int, likes: str = "NULL") -> str:
    return (
        f"SELECT '{post_ref}' AS post_info__id, TIMESTAMP '2025-02-01 00:00:00' AS datetime, "
        f"TIMESTAMP '2025-01-01 10:00:00' AS post_info_datetime, {likes}::BIGINT AS likes, "
        "0.7 AS sentiment_positive, 0.2 AS sentiment_neutral, 0.1 AS sentiment_negative, "
        "0.9 AS hate_speech_acceptable, 0.05 AS hate_speech_inappropriate, 0.03 AS hate_speech_offensive, "
        f"0.02 AS hate_speech_violent FROM range({count})"
    )


@pytest.fixture
def engine(tmp_path: Path) -> CorpusEngine:
    profiles = _write(
        tmp_path / "profiles.parquet",
        "SELECT * FROM (VALUES "
        "('p1', 'Ada Uno', 'ada', NULL::VARCHAR, 'Partito A', ['Deputata'], 'ada', 0), "
        "('p2', 'Bo Due', 'bo', NULL::VARCHAR, 'Partito B', ['Deputato'], 'bo', 0)) "
        "t(_id, nome, instagram, x, partito, descriptions, url_name, instagram_posts_count)",
    )
    posts = _write(
        tmp_path / "posts.parquet",
        " UNION ALL ".join(
            [
                _post("old", "AAA", "ada", 1, "Il lavoro in città", 2),
                _post("new", "AAA", "ada", 1, "Il lavoro in città (rivisto)", 12),
                _post("b1", "BBB", "bo", 2, "Sicurezza e lavoratori", 3),
                _post("collab-b", "CCC", "bo", 3, "Clima", 0),
                _post("collab-a", "CCC", "ada", 3, "Clima", 0),
            ]
        ),
    )
    comments = _write(
        tmp_path / "comments.parquet",
        " UNION ALL ".join([_comments("new", 12, "1"), _comments("old", 2), _comments("b1", 3),
                            _comments("missing-post", 1)]),
    )
    source = LocalSource({"profiles": [profiles], "posts": [posts], "comments": [comments]}, revision="test")
    engine = CorpusEngine(source, source)
    engine.load()
    assert engine.status()["state"] == "ready", engine.error
    return engine


def test_reobservations_are_counted_once_with_their_comments(engine):
    quality = engine.quality
    assert quality["posts"]["canonical_posts"] == 4
    assert quality["posts"]["duplicate_rows"] == 2
    assert quality["posts"]["collaboration_contents"] == 1
    assert quality["comments"] | {"orphans": 1, "in_discarded_observations": 2, "canonical_comments": 15} == quality["comments"]
    detail = queries.post_detail(engine, "old", None)
    assert detail["id"] == "new" and detail["observations"] == 2 and detail["caption_variants"]
    assert detail["reactions"]["comments"] == 12


def test_missing_likes_stay_missing_and_small_groups_are_suppressed(engine):
    reactions = queries.post_detail(engine, "b1", None)["reactions"]
    assert reactions["likes_known"] == 0 and reactions["likes_sum"] is None
    assert reactions["suppressed"] and reactions["sentiment"] is None


@pytest.mark.parametrize(
    "query, expected",
    [("citta", {"new"}), ("lavor", {"new", "b1"}), ('"lavoro"', {"new"}), ("lavor -sicurezza", {"new"}),
     ("(.*)", set())],
)
def test_lexical_criterion(engine, query, expected):
    result = queries.search_posts(engine, FilterSpec(q=query), "recent", 1, 25)
    assert {item["id"] for item in result["items"]} == expected
    assert result["total"] == len(expected)


def test_highlight_keeps_original_characters():
    parts = segments("🇮🇹 La città è viva", parse_query("citta"))
    assert [p["text"] for p in parts if p["match"]] == ["città"]
    assert "".join(p["text"] for p in parts) == "🇮🇹 La città è viva"


def test_compare_uses_party_denominators(engine):
    result = queries.compare(engine, FilterSpec(), "terms", ["clima"])
    shares = {cell["group"]: (cell["count"], cell["share"]) for cell in result["cells"]}
    assert shares == {"Partito A": (1, 0.5), "Partito B": (1, 0.5)}
    assert all(group["small_sample"] for group in result["groups"])


def test_api_contract_and_privacy(engine):
    with TestClient(create_app(engine)) as client:
        overview = client.get("/api/v1/overview", params={"party": "Partito B"}).json()
        assert overview["totals"]["posts"] == 2 and overview["meta"]["snapshot"] == "test"
        invalid = client.get("/api/v1/posts", params={"date_from": "2025-02-01", "date_to": "2025-01-01"})
        assert invalid.status_code == 422
        assert client.get("/api/v1/corpus/dataset/comments/sample").status_code == 403
        assert client.get("/api/v1/posts/nope").status_code == 404


def test_failed_load_is_reported_and_only_retried_explicitly(tmp_path):
    empty = LocalSource({})
    failing = CorpusEngine(empty, empty)
    failing.load()
    with TestClient(create_app(failing)) as client:
        assert client.get("/api/v1/corpus/status").json()["state"] == "error"
        assert client.get("/api/v1/overview").json()["code"] == "corpus_error"
