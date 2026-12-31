"""Lab workflow: versioned criteria, sampling, background runs, results and manual checks."""

import hashlib
import json
import math
import random
import threading
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa

from observatory.analyses.db import Database
from observatory.analytics.engine import LabelSet
from observatory.config import Settings
from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.lab import classifier as prompts
from observatory.lab import runner, store
from observatory.semantic.job import input_hash
from observatory.semantic.ledger import BudgetExceeded, Ledger
from observatory.semantic.service import SemanticService, SemanticUnavailable

SEED = 1
# Typical answer length per post, used only for estimates before any run exists.
EXPECTED_OUTPUT_TOKENS = 50


class LabUnavailable(RuntimeError):
    pass


class LabBusy(RuntimeError):
    pass


class LabNotFound(LookupError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float] | None:
    """95% interval for a proportion from a simple random sample."""
    if not total:
        return None
    share = successes / total
    denominator = 1 + z * z / total
    centre = (share + z * z / (2 * total)) / denominator
    half = z * math.sqrt(share * (1 - share) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def _tally(rows: list[dict]) -> dict:
    counts = {label: 0 for label in prompts.LABELS}
    for row in rows:
        if row["label"]:
            counts[row["label"]] += 1
    annotated = sum(counts.values())
    return {"posts": len(rows), "annotated": annotated, **counts}


class LabService:
    def __init__(
        self,
        database: Database,
        semantic: SemanticService,
        classifier: prompts.Classifier | None,
        ledger: Ledger,
        prices: runner.Prices,
        model: str,
    ):
        self.database = database
        self.semantic = semantic
        self.classifier = classifier
        self.ledger = ledger
        self.prices = prices
        self.model = model
        self._active: dict[str, threading.Event] = {}
        self._threads: dict[str, threading.Thread] = {}
        self._lock = threading.Lock()

    @classmethod
    def from_settings(cls, settings: Settings, database: Database, semantic: SemanticService) -> "LabService":
        key = settings.openai_api_key.get_secret_value() if settings.openai_api_key else ""
        model = settings.obs_annotation_model
        return cls(
            database,
            semantic,
            prompts.OpenAIClassifier(key, model) if key else None,
            Ledger(
                database, settings.obs_annotation_budget_usd, purposes=("annotation",),
                setting="OBS_ANNOTATION_BUDGET_USD",
            ),
            runner.Prices(
                settings.obs_annotation_price_input, settings.obs_annotation_price_cached_input,
                settings.obs_annotation_price_cache_write, settings.obs_annotation_price_output,
            ),
            model,
        )

    # Criteria

    def _add_version(self, definition_id: str, number: int, criterion: dict) -> str:
        version_id = str(uuid.uuid4())
        store.execute(
            self.database,
            store.versions.insert().values(
                id=version_id, definition_id=definition_id, number=number, created_at=_now(), **criterion
            ),
        )
        return version_id

    def create_definition(self, criterion: dict) -> dict:
        definition_id = str(uuid.uuid4())
        store.execute(self.database, store.definitions.insert().values(id=definition_id, created_at=_now()))
        self._add_version(definition_id, 1, criterion)
        return self.definition(definition_id)

    def add_version(self, definition_id: str, criterion: dict) -> dict:
        latest = self.definition(definition_id)["versions"][0]
        if any(latest[key] != value for key, value in criterion.items()):
            self._add_version(definition_id, latest["number"] + 1, criterion)
        return self.definition(definition_id)

    def definitions(self) -> list[dict]:
        latest: dict[str, dict] = {}
        for version in store.rows(self.database, sa.select(store.versions).order_by(store.versions.c.number)):
            latest[version["definition_id"]] = version
        return sorted(latest.values(), key=lambda v: _utc(v["created_at"]), reverse=True)

    def definition(self, definition_id: str) -> dict:
        versions = store.rows(
            self.database,
            sa.select(store.versions).where(store.versions.c.definition_id == definition_id)
            .order_by(store.versions.c.number.desc()),
        )
        if not versions:
            raise LabNotFound("Criterio non trovato")
        numbers = {version["id"]: version["number"] for version in versions}
        runs = store.rows(
            self.database,
            sa.select(store.runs).where(store.runs.c.version_id.in_(numbers)).order_by(store.runs.c.created_at.desc()),
        )
        return {
            "id": definition_id,
            "versions": versions,
            "runs": [self._summary(run, numbers[run["version_id"]]) for run in runs],
        }

    def _version(self, version_id: str) -> dict:
        version = store.one(self.database, sa.select(store.versions).where(store.versions.c.id == version_id))
        if version is None:
            raise LabNotFound("Versione del criterio non trovata")
        return version

    def _config(self, version: dict) -> tuple[dict, str]:
        config = {
            "model": self.model,
            "prompt_version": prompts.PROMPT_VERSION,
            "batch_size": prompts.BATCH_SIZE,
            "criterion": {key: version[key] for key in ("name", "criterion", "include", "exclude")},
        }
        canonical = json.dumps(config, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return config, hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    # Planning and execution

    def _eligible(self, engine: CorpusEngine, scope: FilterSpec, allowed_ids: set[str] | None = None) -> dict[str, str]:
        where, params = compile_filter(scope)
        if allowed_ids is not None:
            where += " AND p.id IN (SELECT unnest(?::VARCHAR[]))"
            params.append(sorted(allowed_ids))
        query = f"SELECT p.id, p.caption FROM posts p WHERE ({where}) AND length(trim(p.caption)) > 0"
        return dict(engine.cursor().execute(query, params).fetchall())

    def _average_cost(self, config_hash: str) -> float | None:
        """Actual cost per text of earlier runs with the same configuration."""
        spent = store.rows(
            self.database, sa.select(store.runs.c.cost_usd).where(store.runs.c.config_hash == config_hash)
        )
        count = store.rows(
            self.database,
            sa.select(sa.func.count().label("n")).select_from(store.annotations)
            .where(store.annotations.c.config_hash == config_hash),
        )[0]["n"]
        total = sum(row["cost_usd"] for row in spent)
        return total / count if count and total else None

    def estimate(self, engine: CorpusEngine, version_id: str, kind: str, scope: FilterSpec, sample_size: int, *, allowed_ids: set[str] | None = None) -> dict:
        version = self._version(version_id)
        config, config_hash = self._config(version)
        eligible = self._eligible(engine, scope, allowed_ids)
        texts = {input_hash(caption): caption for caption in eligible.values()}
        cached = {
            row["input_hash"]
            for row in store.rows(
                self.database,
                sa.select(store.annotations.c.input_hash).where(store.annotations.c.config_hash == config_hash),
            )
        }
        missing = [text for digest, text in texts.items() if digest not in cached]
        if kind == "full":
            posts, to_classify = len(eligible), len(missing)
        else:
            posts = min(sample_size, len(eligible))
            to_classify = min(posts, len(missing))
        per_text = self._average_cost(config_hash)
        if per_text is None and missing:
            probe = random.Random(SEED).sample(missing, min(300, len(missing)))
            caption_tokens = sum(runner.count_tokens(text) for text in probe) / len(probe)
            prompt_tokens = runner.count_tokens(prompts.instructions_for(config["criterion"])) + runner.SCHEMA_TOKENS
            input_tokens = caption_tokens + 10 + prompt_tokens / prompts.BATCH_SIZE
            per_text = (input_tokens * self.prices.input + EXPECTED_OUTPUT_TOKENS * self.prices.output) / 1_000_000
        return {
            "eligible": len(eligible),
            "posts": posts,
            "to_classify": to_classify,
            "estimated_cost_usd": to_classify * (per_text or 0.0),
            "spent_usd": self.ledger.spent(),
            "budget_usd": self.ledger.budget_usd,
            "model": self.model,
            "key_configured": self.classifier is not None,
        }

    def _sample(self, eligible: dict[str, str], version: dict, sample_size: int) -> list[tuple[str, str]]:
        """Half at random (for estimates), half closest in meaning (to check rare positive cases)."""
        ids = sorted(eligible)
        size = min(sample_size, len(ids))
        chooser = random.Random(SEED)
        randomly = chooser.sample(ids, size - size // 2)
        rest = sorted(set(ids) - set(randomly))
        query = f"{version['name']}. {version['criterion']}"[:300]
        try:
            candidates = self.semantic.rank(query, rest, size // 2)
        except (SemanticUnavailable, BudgetExceeded):
            candidates = []
        chosen = [(post_id, "random") for post_id in randomly] + [(post_id, "candidate") for post_id in candidates]
        if len(chosen) < size:
            left = sorted(set(rest) - set(candidates))
            chosen += [(post_id, "random") for post_id in chooser.sample(left, size - len(chosen))]
        return chosen

    def _check_ready(self) -> None:
        if self.classifier is None:
            raise LabUnavailable("Chiave OpenAI non configurata: il laboratorio non può classificare.")
        if self._active:
            raise LabBusy("È già in corso una classificazione: attendi che finisca o fermala.")

    def start(self, engine: CorpusEngine, version_id: str, kind: str, scope: FilterSpec, sample_size: int, *,
              allowed_ids: set[str] | None = None, investigation: dict | None = None) -> dict:
        with self._lock:
            self._check_ready()
            estimate = self.estimate(engine, version_id, kind, scope, sample_size, allowed_ids=allowed_ids)
            if not estimate["eligible"]:
                raise ValueError("Nessun post con testo nell'ambito scelto.")
            if estimate["spent_usd"] + estimate["estimated_cost_usd"] > self.ledger.budget_usd:
                raise BudgetExceeded(
                    f"La stima ({estimate['estimated_cost_usd']:.2f} $) supera il tetto residuo "
                    f"({max(self.ledger.budget_usd - estimate['spent_usd'], 0):.2f} $). "
                    "Alza OBS_ANNOTATION_BUDGET_USD in .env o restringi l'ambito."
                )
            version = self._version(version_id)
            config, config_hash = self._config(version)
            eligible = self._eligible(engine, scope, allowed_ids)
            if kind == "full":
                chosen = [(post_id, "all") for post_id in sorted(eligible)]
            else:
                chosen = self._sample(eligible, version, sample_size)
            run_id = str(uuid.uuid4())
            now = _now()
            with self.database.transaction() as connection:
                connection.execute(
                    store.runs.insert().values(
                        id=run_id, version_id=version_id, kind=kind, scope=json.dumps({**scope.model_dump(mode="json"), **({"investigation": investigation} if investigation else {})}),
                        config=json.dumps(config, ensure_ascii=False), config_hash=config_hash,
                        snapshot_core=engine.core.revision, status="running", error=None, cost_usd=0.0,
                        created_at=now, updated_at=now,
                    )
                )
                connection.execute(
                    store.items.insert(),
                    [
                        {"run_id": run_id, "post_id": post_id, "input_hash": input_hash(eligible[post_id]),
                         "stratum": stratum}
                        for post_id, stratum in chosen
                    ],
                )
            self._launch(engine, run_id)
        return self.run(engine, run_id)

    def _run_row(self, run_id: str) -> dict:
        run = store.one(self.database, sa.select(store.runs).where(store.runs.c.id == run_id))
        if run is None:
            raise LabNotFound("Esecuzione non trovata")
        return run

    def _rows(self, run_id: str) -> list[dict]:
        query = (
            sa.select(
                store.items.c.post_id, store.items.c.input_hash, store.items.c.stratum, store.annotations.c.label,
                store.annotations.c.quote, store.annotations.c.quote_ok, store.annotations.c.reason,
                store.reviews.c.label.label("review"),
            )
            .select_from(store.run_items())
            .where(store.items.c.run_id == run_id)
        )
        return store.rows(self.database, query)

    def _launch(self, engine: CorpusEngine, run_id: str) -> None:
        rows = self._rows(run_id)
        ids = [row["post_id"] for row in rows if not row["label"]]
        captions = engine.cursor().execute(
            "SELECT caption FROM posts WHERE id IN (SELECT unnest(?::VARCHAR[]))", [ids]
        ).fetchall()
        texts = {input_hash(caption): caption for (caption,) in captions}
        stop = threading.Event()

        def work() -> None:
            try:
                runner.execute_run(
                    run_id, texts, database=self.database, classifier=self.classifier, ledger=self.ledger,
                    prices=self.prices, should_stop=stop.is_set,
                )
            except Exception as exc:  # keep the failure visible; completed annotations are already saved
                store.execute(
                    self.database,
                    store.runs.update().where(store.runs.c.id == run_id)
                    .values(status="partial", error=f"{type(exc).__name__}: {exc}", updated_at=_now()),
                )
            finally:
                self._active.pop(run_id, None)

        thread = threading.Thread(target=work, daemon=True, name=f"lab-{run_id[:8]}")
        self._active[run_id] = stop
        self._threads[run_id] = thread
        thread.start()

    def resume(self, engine: CorpusEngine, run_id: str) -> dict:
        with self._lock:
            self._check_ready()
            run = self._run_row(run_id)
            if run["snapshot_core"] != engine.core.revision:
                raise ValueError("Il corpus è cambiato rispetto a questa esecuzione: avviane una nuova.")
            store.execute(
                self.database,
                store.runs.update().where(store.runs.c.id == run_id)
                .values(status="running", error=None, updated_at=_now()),
            )
            self._launch(engine, run_id)
        return self.run(engine, run_id)

    def stop(self, engine: CorpusEngine, run_id: str) -> dict:
        self._run_row(run_id)
        event = self._active.get(run_id)
        if event:
            event.set()
        return self.run(engine, run_id)

    def wait(self, run_id: str, timeout: float = 30) -> None:
        thread = self._threads.get(run_id)
        if thread:
            thread.join(timeout)

    # Results

    def _summary(self, run: dict, version_number: int, rows: list[dict] | None = None) -> dict:
        status, error = run["status"], run["error"]
        if status == "running" and run["id"] not in self._active:
            status, error = "paused", "Interrotta (applicazione chiusa): riprendi per continuare."
        if rows is None:
            rows = self._rows(run["id"])
        return {
            "id": run["id"],
            "version_id": run["version_id"],
            "version_number": version_number,
            "kind": run["kind"],
            "scope": json.loads(run["scope"]),
            "status": status,
            "error": error,
            "cost_usd": run["cost_usd"],
            "created_at": _utc(run["created_at"]),
            "counts": _tally(rows),
        }

    def label_set(self, run_id: str) -> LabelSet:
        """Labels usable for group shares: only runs that covered their whole scope."""
        run = self._run_row(run_id)
        if run["kind"] != "full":
            raise ValueError(
                "Le quote per gruppo richiedono un'esecuzione sull'intero ambito: il campione è scelto apposta "
                "e non è rappresentativo."
            )
        version = self._version(run["version_id"])
        rows = self._rows(run_id)
        return LabelSet(
            name=version["name"],
            version=version["number"],
            scope=FilterSpec.model_validate_json(run["scope"]),
            snapshot=run["snapshot_core"],
            posts=len(rows),
            selection_name=(json.loads(run["scope"]).get("investigation") or {}).get("title"),
            labels={row["post_id"]: row["label"] for row in rows if row["label"]},
        )

    def full_runs(self) -> list[dict]:
        """Runs whose labels can be charted."""
        runs = store.rows(
            self.database,
            sa.select(store.runs).where(store.runs.c.kind == "full").order_by(store.runs.c.created_at.desc()),
        )
        result = []
        for run in runs:
            version = self._version(run["version_id"])
            result.append(
                {**self._summary(run, version["number"]), "name": version["name"],
                 "criterion": version["criterion"], "definition_id": version["definition_id"]}
            )
        return result

    def run(self, engine: CorpusEngine, run_id: str) -> dict:
        run = self._run_row(run_id)
        version = self._version(run["version_id"])
        rows = self._rows(run_id)
        summary = self._summary(run, version["number"], rows)
        random_rows = _tally([row for row in rows if row["stratum"] == "random"])
        estimate = None
        if run["kind"] == "sample" and random_rows["annotated"]:
            low, high = wilson(random_rows["si"], random_rows["annotated"])
            estimate = {
                "positive": random_rows["si"], "annotated": random_rows["annotated"],
                "share": random_rows["si"] / random_rows["annotated"], "low": low, "high": high,
            }
        # One manual check per text, however many posts share it.
        checked = list({row["input_hash"]: row for row in rows if row["review"] and row["label"]}.values())
        yes = [row for row in checked if row["label"] == "si"]
        no = [row for row in checked if row["label"] == "no"]
        return {
            **summary,
            "definition_id": version["definition_id"],
            "criterion": {key: version[key] for key in ("name", "criterion", "include", "exclude")},
            "model": json.loads(run["config"])["model"],
            "snapshot": run["snapshot_core"],
            "strata": {
                name: _tally([row for row in rows if row["stratum"] == name])
                for name in ("random", "candidate", "all") if any(row["stratum"] == name for row in rows)
            },
            "estimate": estimate,
            "unverified_quotes": sum(1 for row in rows if row["label"] and not row["quote_ok"]),
            "review": {
                "checked": len(checked),
                "agreed": sum(row["label"] == row["review"] for row in checked),
                "positive_checked": len(yes),
                "positive_confirmed": sum(row["review"] == "si" for row in yes),
                "negative_checked": len(no),
                "negative_missed": sum(row["review"] == "si" for row in no),
            },
        }

    def run_items(
        self, engine: CorpusEngine, run_id: str, label: str | None, stratum: str | None, page: int, size: int
    ) -> dict:
        self._run_row(run_id)
        order = {"si": 0, "incerto": 1, "no": 2}
        rows = [
            row for row in self._rows(run_id)
            if row["label"] and (not label or row["label"] == label) and (not stratum or row["stratum"] == stratum)
        ]
        # Candidates first so that doubtful and positive cases surface for checking.
        rows.sort(key=lambda row: (order[row["label"]], row["stratum"] == "random", row["post_id"]))
        chosen = rows[(page - 1) * size:page * size]
        posts = {post["id"]: post for post in queries.posts_by_id(engine, [row["post_id"] for row in chosen])}
        return {
            "total": len(rows),
            "page": page,
            "size": size,
            "items": [
                {
                    "post": posts[row["post_id"]],
                    "stratum": row["stratum"],
                    "label": row["label"],
                    "quote": row["quote"],
                    "quote_ok": bool(row["quote_ok"]),
                    "reason": row["reason"],
                    "review": row["review"],
                }
                for row in chosen if row["post_id"] in posts
            ],
        }

    def review(self, run_id: str, post_id: str, label: str | None) -> None:
        run = self._run_row(run_id)
        item = store.one(
            self.database,
            sa.select(store.items.c.input_hash).where(store.items.c.run_id == run_id, store.items.c.post_id == post_id),
        )
        if item is None:
            raise LabNotFound("Post non presente in questa esecuzione")
        key = (
            store.reviews.c.config_hash == run["config_hash"],
            store.reviews.c.input_hash == item["input_hash"],
        )
        with self.database.transaction() as connection:
            connection.execute(store.reviews.delete().where(*key))
            if label:
                connection.execute(
                    store.reviews.insert().values(
                        config_hash=run["config_hash"], input_hash=item["input_hash"], label=label,
                        created_at=_now(),
                    )
                )
