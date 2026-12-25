"""Canonical vectors are Parquet shards; the pgvector table is a serving index rebuilt from them."""

import os
import uuid
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import sqlalchemy as sa

from observatory.analyses.db import Database

SCHEMA = pa.schema(
    [("post_id", pa.string()), ("input_hash", pa.string()), ("embedding", pa.list_(pa.float32()))]
)


def literal(vector: list[float]) -> str:
    return "[" + ",".join(f"{value:.8g}" for value in vector) + "]"


class ShardStore:
    """One file per completed batch: the checkpoint that survives a shutdown."""

    def __init__(self, root: Path, space_id: str):
        self.folder = root / "embeddings" / space_id.replace(":", "_")

    def write(self, rows: list[tuple[str, str, list[float]]]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        post_ids, hashes, vectors = zip(*rows)
        table = pa.table(
            {"post_id": list(post_ids), "input_hash": list(hashes), "embedding": list(vectors)}, schema=SCHEMA
        )
        target = self.folder / f"part-{uuid.uuid4().hex}.parquet"
        temporary = target.with_suffix(".tmp")
        pq.write_table(table, temporary)
        os.replace(temporary, target)

    def files(self) -> list[Path]:
        return sorted(self.folder.glob("part-*.parquet")) if self.folder.is_dir() else []

    def computed(self) -> set[tuple[str, str]]:
        done: set[tuple[str, str]] = set()
        for path in self.files():
            table = pq.read_table(path, columns=["post_id", "input_hash"])
            done.update(zip(table["post_id"].to_pylist(), table["input_hash"].to_pylist()))
        return done

    def read(self, path: Path) -> list[tuple[str, str, list[float]]]:
        table = pq.read_table(path)
        return list(zip(*(table[name].to_pylist() for name in SCHEMA.names)))


class VectorIndex:
    def __init__(self, database: Database, space_id: str):
        self.database = database
        self.space_id = space_id

    def upsert(self, rows: list[tuple[str, str, list[float]]]) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                sa.text("DELETE FROM embeddings WHERE space_id = :space AND post_id = ANY(:ids)"),
                {"space": self.space_id, "ids": [row[0] for row in rows]},
            )
            raw = connection.connection.driver_connection
            with raw.cursor() as cursor:
                with cursor.copy("COPY embeddings (space_id, post_id, input_hash, embedding) FROM STDIN") as copy:
                    for post_id, input_hash, vector in rows:
                        copy.write_row((self.space_id, post_id, input_hash, literal(vector)))

    def indexed(self) -> set[tuple[str, str]]:
        with self.database.transaction() as connection:
            rows = connection.execute(
                sa.text("SELECT post_id, input_hash FROM embeddings WHERE space_id = :space"),
                {"space": self.space_id},
            )
            return {(row[0], row[1]) for row in rows}

    def count(self) -> int:
        with self.database.transaction() as connection:
            return connection.execute(
                sa.text("SELECT count(*) FROM embeddings WHERE space_id = :space"), {"space": self.space_id}
            ).scalar_one()

    def vector_of(self, post_id: str) -> str | None:
        with self.database.transaction() as connection:
            return connection.execute(
                sa.text("SELECT embedding::text FROM embeddings WHERE space_id = :space AND post_id = :post"),
                {"space": self.space_id, "post": post_id},
            ).scalar_one_or_none()

    def nearest(self, vector: str, limit: int, post_ids: list[str] | None = None) -> list[tuple[str, float]]:
        """Exact cosine search, restricted to the given posts when filters are active."""
        restriction = "" if post_ids is None else "AND post_id = ANY(:ids) "
        parameters = {"space": self.space_id, "vector": vector, "limit": limit}
        if post_ids is not None:
            parameters["ids"] = post_ids
        query = sa.text(
            "SELECT post_id, 1 - (embedding <=> CAST(:vector AS vector)) FROM embeddings "
            f"WHERE space_id = :space {restriction}"
            "ORDER BY embedding <=> CAST(:vector AS vector), post_id LIMIT :limit"
        )
        with self.database.transaction() as connection:
            return [(row[0], float(row[1])) for row in connection.execute(query, parameters)]
