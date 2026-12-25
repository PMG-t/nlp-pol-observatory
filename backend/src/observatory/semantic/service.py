"""Semantic retrieval over one vector space. Results are a ranking, never a prevalence count."""

from datetime import datetime, timezone

import sqlalchemy as sa

from observatory.analyses.db import Database
from observatory.config import Settings
from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.semantic.job import input_hash, runs
from observatory.semantic.ledger import Ledger
from observatory.semantic.provider import Embedder, NotBilled, OpenAIEmbedder, Uncertain
from observatory.semantic.store import ShardStore, VectorIndex, literal

# A run that stops reporting for this long was interrupted (for example by a shutdown).
STALE_AFTER_SECONDS = 600


class SemanticUnavailable(RuntimeError):
    pass


class SemanticService:
    def __init__(self, space_id: str, embedder: Embedder | None, ledger: Ledger, index: VectorIndex, shards: ShardStore):
        self.space_id = space_id
        self.embedder = embedder
        self.ledger = ledger
        self.index = index
        self.shards = shards

    @classmethod
    def from_settings(cls, settings: Settings, database: Database) -> "SemanticService":
        space_id = f"openai:{settings.obs_embedding_model}:{settings.obs_embedding_dimensions}"
        key = settings.openai_api_key.get_secret_value() if settings.openai_api_key else ""
        embedder = (
            OpenAIEmbedder(key, settings.obs_embedding_model, settings.obs_embedding_dimensions) if key else None
        )
        return cls(
            space_id,
            embedder,
            Ledger(database, settings.obs_embedding_budget_usd, settings.obs_embedding_price_per_million),
            VectorIndex(database, space_id),
            ShardStore(settings.data_root, space_id),
        )

    def status(self) -> dict:
        embedded = self.index.count()
        with self.ledger.database.transaction() as connection:
            run = connection.execute(
                sa.select(runs).where(runs.c.space_id == self.space_id).order_by(runs.c.started_at.desc()).limit(1)
            ).mappings().first()
        current = None
        if run is not None:
            current = {key: run[key] for key in ("status", "done", "total", "error", "updated_at")}
            updated = run["updated_at"]
            updated = updated if updated.tzinfo else updated.replace(tzinfo=timezone.utc)
            if run["status"] == "running" and (datetime.now(timezone.utc) - updated).total_seconds() > STALE_AFTER_SECONDS:
                current["status"] = "stopped"
        return {
            "space": self.space_id,
            "embedded": embedded,
            "key_configured": self.embedder is not None,
            "spent_usd": self.ledger.spent(),
            "budget_usd": self.ledger.budget_usd,
            "run": current,
        }

    def _query_vector(self, text: str) -> str:
        digest = input_hash(text)
        database = self.ledger.database
        with database.transaction() as connection:
            cached = connection.execute(
                sa.text("SELECT embedding FROM query_embeddings WHERE space_id = :s AND query_hash = :h"),
                {"s": self.space_id, "h": digest},
            ).scalar_one_or_none()
        if cached:
            return cached
        if self.embedder is None:
            raise SemanticUnavailable("Chiave OpenAI non configurata: la ricerca per significato non è disponibile.")
        # A short query has fewer tokens than characters, so this never underestimates.
        entry = self.ledger.reserve("query", self.space_id, len(text) + 1)
        try:
            result = self.embedder.embed([text])
        except NotBilled as exc:
            self.ledger.settle(entry, "failed")
            raise SemanticUnavailable(str(exc)) from exc
        except Uncertain as exc:
            self.ledger.settle(entry, "uncertain")
            raise SemanticUnavailable(f"OpenAI non ha risposto ({exc}). Riprova tra poco.") from exc
        self.ledger.settle(entry, "ok", result.tokens)
        vector = literal(result.vectors[0])
        with database.transaction() as connection:
            connection.execute(
                sa.text("INSERT INTO query_embeddings (space_id, query_hash, embedding) VALUES (:s, :h, :e)"),
                {"s": self.space_id, "h": digest, "e": vector},
            )
        return vector

    def _ranked(
        self, engine: CorpusEngine, spec: FilterSpec, vector: str, limit: int, exclude: str | None = None
    ) -> dict:
        cursor = engine.cursor()
        # Words are what the vector already represents: filters restrict, the query ranks.
        spec = spec.model_copy(update={"q": None})
        where, params = compile_filter(spec)
        eligible = [row[0] for row in cursor.execute(f"SELECT p.id FROM posts p WHERE {where}", params).fetchall()]
        restrict = eligible if spec.is_filtered() else None
        hits = self.index.nearest(vector, limit + (1 if exclude else 0), restrict)
        scores = {post_id: score for post_id, score in hits if post_id != exclude}
        ids = list(scores)[:limit]
        items = queries.posts_by_id(engine, ids)
        for item in items:
            item["similarity"] = scores[item["id"]]
        embedded = self.index.count()
        return {
            "space": self.space_id,
            "snapshot": engine.core.revision,
            "eligible": len(eligible),
            "embedded_in_corpus": embedded,
            "method": "somiglianza coseno esatta tra il testo cercato e le caption",
            "items": items,
        }

    def search(self, engine: CorpusEngine, text: str, spec: FilterSpec, limit: int) -> dict:
        if not self.index.count():
            raise SemanticUnavailable("Nessun embedding calcolato: esegui __scripts__\\embed.cmd.")
        return self._ranked(engine, spec, self._query_vector(text.strip()), limit)

    def rank(self, text: str, restrict: list[str], limit: int) -> list[str]:
        """Post ids closest in meaning to the text; empty when nothing has been embedded."""
        if not restrict or not self.index.count():
            return []
        return [post_id for post_id, _ in self.index.nearest(self._query_vector(text), limit, restrict)]

    def similar(self, engine: CorpusEngine, post_id: str, limit: int) -> dict:
        vector = self.index.vector_of(post_id)
        if vector is None:
            raise SemanticUnavailable("Per questo post non è disponibile un embedding (testo vuoto o non ancora calcolato).")
        return self._ranked(engine, FilterSpec(), vector, limit, exclude=post_id)
