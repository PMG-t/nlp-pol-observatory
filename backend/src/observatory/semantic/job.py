"""Resumable corpus embedding run: `python -m observatory.semantic.job`."""

import hashlib
import sys
import time
import uuid
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from datetime import datetime, timezone

import sqlalchemy as sa
import tiktoken

from observatory.analyses.db import Database
from observatory.semantic.ledger import BudgetExceeded, Ledger
from observatory.semantic.provider import Embedder, NotBilled, Uncertain
from observatory.semantic.store import ShardStore

MAX_INPUT_TOKENS = 8000
BATCH_TEXTS = 500
BATCH_TOKENS = 100_000
ATTEMPTS = 6

runs = sa.table(
    "embedding_runs",
    *(sa.column(name) for name in ("id", "space_id", "snapshot_core", "status", "total", "done", "tokens", "error")),
    sa.column("started_at", sa.DateTime(timezone=True)),
    sa.column("updated_at", sa.DateTime(timezone=True)),
)


def input_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class Item:
    post_id: str
    text: str
    digest: str
    tokens: int


def prepare(posts: list[tuple[str, str]]) -> list[Item]:
    """Posts with text, in a stable order, with token counts."""
    encoding = tiktoken.get_encoding("cl100k_base")
    items = []
    for post_id, caption in sorted(posts):
        if not caption.strip():
            continue
        tokens = encoding.encode_ordinary(caption)
        text = caption if len(tokens) <= MAX_INPUT_TOKENS else encoding.decode(tokens[:MAX_INPUT_TOKENS])
        items.append(Item(post_id, text, input_hash(caption), min(len(tokens), MAX_INPUT_TOKENS)))
    return items


def batches(items: list[Item]) -> list[list[Item]]:
    result: list[list[Item]] = []
    batch: list[Item] = []
    size = 0
    for item in items:
        if batch and (len(batch) >= BATCH_TEXTS or size + item.tokens > BATCH_TOKENS):
            result.append(batch)
            batch, size = [], 0
        batch.append(item)
        size += item.tokens
    if batch:
        result.append(batch)
    return result


class Pacer:
    """Keeps the tokens sent in any minute below the account limit."""

    def __init__(self, tokens_per_minute: int, clock=time.monotonic, sleep=time.sleep):
        self.limit = tokens_per_minute
        self._clock, self._sleep = clock, sleep
        self._sent: deque[tuple[float, int]] = deque()

    def wait(self, tokens: int) -> None:
        while True:
            now = self._clock()
            while self._sent and now - self._sent[0][0] >= 60:
                self._sent.popleft()
            if not self._sent or sum(t for _, t in self._sent) + tokens <= self.limit * 0.9:
                self._sent.append((now, tokens))
                return
            self._sleep(max(0.5, 60 - (now - self._sent[0][0])))


class _Run:
    def __init__(self, database: Database, space_id: str, snapshot: str, total: int, done: int):
        self.database, self.id = database, str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        with database.transaction() as connection:
            # Only one writer is expected: earlier runs still marked as running were interrupted.
            connection.execute(
                runs.update().where(runs.c.space_id == space_id, runs.c.status == "running").values(status="stopped")
            )
            connection.execute(
                runs.insert().values(
                    id=self.id, space_id=space_id, snapshot_core=snapshot, status="running", total=total,
                    done=done, tokens=0, error=None, started_at=now, updated_at=now,
                )
            )

    def update(self, **values) -> None:
        with self.database.transaction() as connection:
            connection.execute(
                runs.update().where(runs.c.id == self.id).values(updated_at=datetime.now(timezone.utc), **values)
            )


def embed_corpus(
    posts: list[tuple[str, str]],
    *,
    space_id: str,
    snapshot: str,
    embedder: Embedder,
    ledger: Ledger,
    shards: ShardStore,
    database: Database,
    index=None,
    tokens_per_minute: int = 1_000_000,
    workers: int = 4,
    log=print,
    sleep=time.sleep,
) -> dict:
    items = prepare(posts)
    computed = shards.computed()
    pending = [item for item in items if (item.post_id, item.digest) not in computed]
    done = len(items) - len(pending)

    if index is not None:
        # Rebuilds the index from paid-for vectors, e.g. after the database volume is deleted.
        indexed = index.indexed()
        for path in shards.files():
            rows = [row for row in shards.read(path) if (row[0], row[1]) not in indexed]
            if rows:
                index.upsert(rows)

    todo = deque(batches(pending))
    estimate = ledger.cost(sum(item.tokens for item in pending))
    log(f"{len(items)} testi, {done} già calcolati, {len(pending)} da calcolare "
        f"(stima {estimate:.4f} $, speso finora {ledger.spent():.4f} $)")
    run = _Run(database, space_id, snapshot, len(items), done)
    pacer = Pacer(tokens_per_minute, sleep=sleep)
    tokens_used, attempts, stopped, paused = 0, {}, None, False
    started = time.monotonic()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        in_flight: dict = {}
        while todo or in_flight:
            while todo and len(in_flight) < workers and stopped is None:
                batch = todo.popleft()
                size = sum(item.tokens for item in batch)
                try:
                    pacer.wait(size)
                    entry = ledger.reserve("corpus", space_id, size)
                except BudgetExceeded as exc:
                    stopped = str(exc)
                    break
                in_flight[pool.submit(embedder.embed, [item.text for item in batch])] = (batch, entry)
            if not in_flight:
                break
            try:
                finished, _ = wait(in_flight, return_when=FIRST_COMPLETED)
            except KeyboardInterrupt:
                # Requests already sent are paid for: collect and save them before stopping.
                paused, stopped = True, "Interrotto dall'utente"
                log("Arresto richiesto: salvo i blocchi già inviati…")
                continue
            for future in finished:
                batch, entry = in_flight.pop(future)
                key = batch[0].post_id
                try:
                    result = future.result()
                except (NotBilled, Uncertain) as exc:
                    billed = isinstance(exc, Uncertain)
                    ledger.settle(entry, "uncertain" if billed else "failed")
                    attempts[key] = attempts.get(key, 0) + 1
                    delay = getattr(exc, "retry_after", None)
                    if (not billed and delay is None) or attempts[key] >= ATTEMPTS:
                        stopped = stopped or str(exc)
                    else:
                        log(f"nuovo tentativo tra {delay or 2 ** attempts[key]:.0f}s: {exc}")
                        sleep(delay or 2 ** attempts[key])
                        todo.appendleft(batch)
                    continue
                except Exception as exc:  # unexpected: keep what is done and stop
                    ledger.settle(entry, "uncertain")
                    stopped = stopped or f"{type(exc).__name__}: {exc}"
                    continue
                ledger.settle(entry, "ok", result.tokens)
                rows = [(item.post_id, item.digest, vector) for item, vector in zip(batch, result.vectors)]
                shards.write(rows)
                if index is not None:
                    index.upsert(rows)
                done += len(batch)
                tokens_used += result.tokens
                if result.tokens_per_minute:
                    pacer.limit = result.tokens_per_minute
                run.update(done=done, tokens=tokens_used)
                log(f"{done}/{len(items)} · {tokens_used} token · {time.monotonic() - started:.0f}s")

    if done == len(items):
        status = "completed"
    else:
        status = "paused" if paused or not stopped else "partial"
    run.update(status=status, error=stopped, done=done, tokens=tokens_used)
    return {"status": status, "done": done, "total": len(items), "tokens": tokens_used, "error": stopped}


def main() -> int:
    from observatory.config import get_settings
    from observatory.main import build_engine
    from observatory.semantic.service import SemanticService

    settings = get_settings()
    engine = build_engine(settings)
    database = Database(settings.database_url)
    service = SemanticService.from_settings(settings, database)
    if service.embedder is None:
        print("OPENAI_API_KEY mancante in .env")
        return 1
    print("Lettura del corpus dalla sorgente…", flush=True)
    engine.load()
    if not engine.is_ready("posts"):
        print(engine.error)
        return 1
    posts = engine.cursor().execute("SELECT id, caption FROM posts").fetchall()
    try:
        result = embed_corpus(
            posts, space_id=service.space_id, snapshot=engine.core.revision, embedder=service.embedder,
            ledger=service.ledger, shards=service.shards, database=database, index=service.index,
            log=lambda message: print(message, flush=True),
        )
    except KeyboardInterrupt:
        print("Interrotto: i blocchi salvati restano; rilancia per continuare.")
        return 130
    print(result, f"spesa totale registrata: {service.ledger.spent():.4f} $")
    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
