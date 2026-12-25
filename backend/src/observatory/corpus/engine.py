"""DuckDB engine reading pinned remote Parquet and keeping only selective projections in memory."""

import logging
import threading
import time
from dataclasses import asdict, dataclass
from typing import Callable

import duckdb

from observatory.corpus import projections
from observatory.corpus.sources import CorpusSource, table_urls

logger = logging.getLogger(__name__)


@dataclass
class Stage:
    id: str
    label: str
    state: str = "pending"
    rows: int | None = None
    bytes_transferred: int | None = None
    seconds: float | None = None


class CorpusNotReady(RuntimeError):
    def __init__(self, stage: str, state: str, error: str | None):
        super().__init__(f"Dati non ancora disponibili: fase '{stage}' ({state})")
        self.stage = stage
        self.state = state
        self.error = error


class CorpusEngine:
    def __init__(
        self,
        core: CorpusSource,
        embeddings: CorpusSource,
        *,
        memory_limit: str = "4GB",
        hf_token: str | None = None,
    ):
        self.core = core
        self.embeddings = embeddings
        self._memory_limit = memory_limit
        self._hf_token = hf_token
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._connection: duckdb.DuckDBPyConnection | None = None
        self.stages = {
            stage.id: stage
            for stage in (
                Stage("profiles", "Profili"),
                Stage("posts", "Post: metadati e caption"),
                Stage("comments", "Reazioni aggregate, senza testi né autori"),
            )
        }
        self.error: str | None = None
        self.quality: dict[str, dict] = {}
        self.keyphrase_cache: dict[str, list[dict]] = {}
        self.dataset_cache: dict | None = None

    def cursor(self) -> duckdb.DuckDBPyConnection:
        with self._lock:
            if self._connection is None:
                self._connection = self._open()
            return self._connection.cursor()

    def _open(self) -> duckdb.DuckDBPyConnection:
        connection = duckdb.connect(config={"memory_limit": self._memory_limit})
        connection.execute("SET parquet_metadata_cache = true")
        # Source URLs are pinned to a commit, so cached blocks never need revalidation.
        connection.execute("SET validate_external_file_cache = 'NO_VALIDATION'")
        return connection

    def prepare_remote(self, cursor: duckdb.DuckDBPyConnection, urls: list[str]) -> bool:
        """Enable HTTP access when needed; returns False for local files."""
        if not any(url.startswith("https://") for url in urls):
            return False
        cursor.execute("INSTALL httpfs; LOAD httpfs")
        if self._hf_token:
            token = self._hf_token.replace("'", "''")
            cursor.execute(
                f"CREATE OR REPLACE SECRET hf (TYPE http, BEARER_TOKEN '{token}', "
                "SCOPE 'https://huggingface.co')"
            )
        return True

    def start(self, *, retry: bool = False) -> None:
        """Load projections in the background once; a failed load restarts only on explicit retry."""
        with self._lock:
            running = self._thread is not None and self._thread.is_alive()
            loaded = all(stage.state == "ready" for stage in self.stages.values())
            if running or loaded or (self.error and not retry):
                return
            self.error = None
            for stage in self.stages.values():
                if stage.state != "ready":
                    stage.state = "pending"
            self._thread = threading.Thread(target=self.load, name="corpus-loader", daemon=True)
            self._thread.start()

    def load(self) -> None:
        builders: dict[str, Callable] = {
            "profiles": lambda c, urls: (projections.build_profiles(c, urls), None),
            "posts": projections.build_posts,
            "comments": projections.build_comment_stats,
        }
        current = "profiles"
        try:
            cursor = self.cursor()
            for current, build in builders.items():
                stage = self.stages[current]
                if stage.state == "ready":
                    continue
                stage.state = "loading"
                started = time.perf_counter()
                urls = table_urls(self.core, current)
                remote = self.prepare_remote(cursor, urls)
                if remote:
                    cursor.execute("CALL enable_logging('HTTP')")
                    cursor.execute("CALL truncate_duckdb_logs()")
                rows, stats = build(cursor, urls)
                if remote:
                    stage.bytes_transferred = cursor.execute(
                        "SELECT coalesce(sum(TRY_CAST(response.headers['content-length'] AS BIGINT)), 0) "
                        "FROM duckdb_logs_parsed('HTTP') WHERE request.type = 'GET'"
                    ).fetchone()[0]
                    cursor.execute("CALL disable_logging()")
                stage.seconds = round(time.perf_counter() - started, 2)
                stage.rows = rows
                if stats is not None:
                    self.quality[current] = stats
                stage.state = "ready"
        except Exception as exc:  # reported to the UI, which offers a retry
            logger.exception("Corpus loading failed at stage %s", current)
            self.stages[current].state = "error"
            self.error = f"{type(exc).__name__}: {str(exc)[:400]}"

    def require(self, stage: str) -> None:
        if self.stages[stage].state != "ready":
            self.start()
            raise CorpusNotReady(stage, self.stages[stage].state, self.error)

    def is_ready(self, stage: str) -> bool:
        return self.stages[stage].state == "ready"

    def status(self) -> dict:
        if self.error:
            state = "error"
        elif all(stage.state == "ready" for stage in self.stages.values()):
            state = "ready"
        elif self.is_ready("posts"):
            state = "partial"
        else:
            state = "loading"
        return {
            "state": state,
            "error": self.error,
            "stages": [asdict(stage) for stage in self.stages.values()],
            "snapshot": {
                "core": {"repo": self.core.repo, "revision": self.core.revision},
                "embeddings": {"repo": self.embeddings.repo, "revision": self.embeddings.revision},
            },
        }
