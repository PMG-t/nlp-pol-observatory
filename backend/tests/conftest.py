"""Small synthetic Parquet corpus for technical tests only (never exposed as results)."""

import os
from pathlib import Path

import duckdb
import pytest
import sqlalchemy as sa

from observatory.analyses.db import Database
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.sources import LocalSource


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
def make_engine(tmp_path: Path):
    def build(revision: str = "test", bo_caption: str = "Sicurezza e lavoratori") -> CorpusEngine:
        folder = tmp_path / revision
        folder.mkdir()
        profiles = _write(
            folder / "profiles.parquet",
            "SELECT * FROM (VALUES "
            "('p1', 'Ada Uno', 'ada', NULL::VARCHAR, 'Partito A', ['Deputata'], 'ada', 0), "
            "('p2', 'Bo Due', 'bo', NULL::VARCHAR, 'Partito B', ['Deputato'], 'bo', 0)) "
            "t(_id, nome, instagram, x, partito, descriptions, url_name, instagram_posts_count)",
        )
        posts = _write(
            folder / "posts.parquet",
            " UNION ALL ".join(
                [
                    _post("old", "AAA", "ada", 1, "Il lavoro in città", 2),
                    _post("new", "AAA", "ada", 1, "Il lavoro in città (rivisto)", 12),
                    _post("b1", "BBB", "bo", 2, bo_caption, 3),
                    _post("collab-b", "CCC", "bo", 3, "Clima", 0),
                    _post("collab-a", "CCC", "ada", 3, "Clima", 0),
                ]
            ),
        )
        comments = _write(
            folder / "comments.parquet",
            " UNION ALL ".join([_comments("new", 12, "1"), _comments("old", 2), _comments("b1", 3),
                                _comments("missing-post", 1)]),
        )
        source = LocalSource(
            {"profiles": [profiles], "posts": [posts], "comments": [comments]}, revision=revision
        )
        engine = CorpusEngine(source, source)
        engine.load()
        assert engine.status()["state"] == "ready", engine.error
        return engine

    return build


@pytest.fixture
def engine(make_engine) -> CorpusEngine:
    return make_engine()


@pytest.fixture
def database(tmp_path) -> Database:
    """SQLite by default; OBS_TEST_DATABASE_URL points to a disposable PostgreSQL database."""
    url = os.environ.get("OBS_TEST_DATABASE_URL")
    if url:
        engine = sa.create_engine(url)
        assert "test" in engine.url.database, "Refusing to wipe a database whose name lacks 'test'"
        with engine.begin() as connection:
            connection.execute(sa.text("DROP SCHEMA public CASCADE"))
            connection.execute(sa.text("CREATE SCHEMA public"))
        engine.dispose()
    return Database(url or f"sqlite:///{(tmp_path / 'registry.db').as_posix()}")
