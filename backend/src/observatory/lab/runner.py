"""Executes one classification run. Safe to repeat: annotated texts are never sent again."""

import json
import time
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

import sqlalchemy as sa
import tiktoken

from observatory.analyses.db import Database
from observatory.lab import classifier as prompts
from observatory.lab import store
from observatory.semantic.ledger import BudgetExceeded, Ledger
from observatory.semantic.provider import NotBilled, Uncertain

WORKERS = 8
ATTEMPTS = 5
MAX_UNCERTAIN = 3
SCHEMA_TOKENS = 200


@dataclass
class Prices:
    """US dollars per million tokens."""

    input: float
    cached_input: float
    cache_write: float
    output: float

    def cost(self, completion: prompts.Completion) -> float:
        plain = completion.input_tokens - completion.cached_tokens - completion.cache_write_tokens
        return (
            max(plain, 0) * self.input + completion.cached_tokens * self.cached_input
            + completion.cache_write_tokens * self.cache_write + completion.output_tokens * self.output
        ) / 1_000_000

    def ceiling(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * max(self.input, self.cache_write) + output_tokens * self.output) / 1_000_000


def count_tokens(text: str) -> int:
    return len(tiktoken.get_encoding("o200k_base").encode_ordinary(text))


def pending_hashes(database: Database, run_id: str) -> list[str]:
    query = (
        sa.select(store.items.c.input_hash)
        .select_from(store.run_items())
        .where(store.items.c.run_id == run_id, store.annotations.c.label.is_(None))
        .distinct()
        .order_by(store.items.c.input_hash)
    )
    return [row["input_hash"] for row in store.rows(database, query)]


def execute_run(
    run_id: str,
    texts: dict[str, str],
    *,
    database: Database,
    classifier: prompts.Classifier,
    ledger: Ledger,
    prices: Prices,
    should_stop: Callable[[], bool] = lambda: False,
    workers: int = WORKERS,
    sleep=time.sleep,
) -> None:
    run = store.one(database, sa.select(store.runs).where(store.runs.c.id == run_id))
    config = json.loads(run["config"])
    instructions = prompts.instructions_for(config["criterion"])
    fixed_tokens = count_tokens(instructions) + SCHEMA_TOKENS
    pending = [digest for digest in pending_hashes(database, run_id) if digest in texts]
    size = config["batch_size"]
    todo = deque(pending[start:start + size] for start in range(0, len(pending), size))
    cost, lost, uncertain_in_a_row, attempts = run["cost_usd"], 0, 0, {}
    stopped: str | None = None
    paused = False

    def update(**values) -> None:
        store.execute(
            database,
            store.runs.update().where(store.runs.c.id == run_id)
            .values(updated_at=datetime.now(timezone.utc), **values),
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        in_flight: dict = {}
        while todo or in_flight:
            while todo and len(in_flight) < workers and stopped is None:
                if should_stop():
                    paused, stopped = True, "Interrotto dall'utente."
                    break
                batch = todo.popleft()
                payload = prompts.payload_for([texts[digest] for digest in batch])
                input_tokens = fixed_tokens + count_tokens(payload)
                output_limit = prompts.OUTPUT_TOKENS_PER_POST * len(batch)
                try:
                    entry = ledger.reserve(
                        "annotation", f"lab:{config['model']}", input_tokens + output_limit,
                        cost=prices.ceiling(input_tokens, output_limit),
                    )
                except BudgetExceeded as exc:
                    stopped = str(exc)
                    break
                future = pool.submit(classifier.classify, instructions, payload, output_limit)
                in_flight[future] = (batch, entry)
            if not in_flight:
                break
            finished, _ = wait(in_flight, return_when=FIRST_COMPLETED)
            for future in finished:
                batch, entry = in_flight.pop(future)
                try:
                    completion = future.result()
                except NotBilled as exc:
                    ledger.settle(entry, "failed")
                    attempts[batch[0]] = attempts.get(batch[0], 0) + 1
                    if exc.retry_after is None or attempts[batch[0]] >= ATTEMPTS:
                        stopped = stopped or str(exc)
                    else:
                        sleep(exc.retry_after)
                        todo.appendleft(batch)
                    continue
                except Uncertain as exc:
                    # It may have been billed: no automatic retry, the user decides by resuming.
                    ledger.settle(entry, "uncertain")
                    lost += len(batch)
                    uncertain_in_a_row += 1
                    if uncertain_in_a_row >= MAX_UNCERTAIN:
                        stopped = stopped or f"OpenAI non risponde in modo affidabile ({exc})."
                    continue
                except Exception as exc:  # unexpected: keep what is done and stop
                    ledger.settle(entry, "uncertain")
                    stopped = stopped or f"{type(exc).__name__}: {exc}"
                    continue
                uncertain_in_a_row = 0
                spent = prices.cost(completion)
                ledger.settle(entry, "ok", completion.input_tokens + completion.output_tokens, cost=spent)
                cost += spent
                verdicts = prompts.parse(completion.text, [texts[digest] for digest in batch])
                lost += len(batch) - len(verdicts)
                now = datetime.now(timezone.utc)
                new = [
                    {
                        "config_hash": run["config_hash"], "input_hash": batch[index], "label": verdict.label,
                        "quote": verdict.quote, "quote_ok": verdict.quote_ok, "reason": verdict.reason,
                        "run_id": run_id, "created_at": now,
                    }
                    for index, verdict in verdicts.items()
                ]
                if new:
                    store.execute(database, store.annotations.insert(), new)
                update(cost_usd=cost)

    remaining = len(pending_hashes(database, run_id))
    if not remaining:
        status, error = "completed", None
    elif paused:
        status, error = "paused", stopped
    else:
        status = "partial"
        error = stopped or f"{lost} testi senza esito valido: riprendi per riprovare (può ripetere un costo)."
    update(status=status, error=error, cost_usd=cost)
