"""Server-side spending cap. Every request is recorded before it is sent."""

import uuid
from threading import RLock
from datetime import datetime, timezone

import sqlalchemy as sa

from observatory.analyses.db import Database

usage = sa.table(
    "ai_usage",
    sa.column("id"),
    sa.column("created_at", sa.DateTime(timezone=True)),
    sa.column("purpose"),
    sa.column("space_id"),
    sa.column("tokens"),
    sa.column("cost_usd"),
    sa.column("status"),
)


_reservation_lock = RLock()  # local monolith: serialize check + reservation across services


class BudgetExceeded(RuntimeError):
    pass


class Ledger:
    """Each budget covers only its own purposes."""

    def __init__(
        self,
        database: Database,
        budget_usd: float,
        price_per_million: float = 0.0,
        purposes: tuple[str, ...] = ("corpus", "query"),
        setting: str = "OBS_EMBEDDING_BUDGET_USD",
    ):
        self.database = database
        self.budget_usd = budget_usd
        self.price_per_million = price_per_million
        self.purposes = purposes
        self.setting = setting

    def cost(self, tokens: int) -> float:
        return tokens * self.price_per_million / 1_000_000

    def spent(self) -> float:
        """Includes pending and uncertain requests: they may have been billed."""
        with self.database.transaction() as connection:
            query = sa.select(sa.func.coalesce(sa.func.sum(usage.c.cost_usd), 0)).where(
                usage.c.status != "failed", usage.c.purpose.in_(self.purposes)
            )
            return float(connection.execute(query).scalar_one())

    def reserve(self, purpose: str, space_id: str, estimated_tokens: int, cost: float | None = None) -> str:
        with _reservation_lock:
            return self._reserve(purpose, space_id, estimated_tokens, cost)

    def _reserve(self, purpose, space_id, estimated_tokens, cost):
        estimate = self.cost(estimated_tokens) if cost is None else cost
        spent = self.spent()
        if spent + estimate > self.budget_usd:
            raise BudgetExceeded(
                f"Tetto di spesa raggiunto: spesi {spent:.4f} $ di {self.budget_usd:.2f} $ "
                f"({self.setting} in .env)."
            )
        entry = str(uuid.uuid4())
        with self.database.transaction() as connection:
            connection.execute(
                usage.insert().values(
                    id=entry, created_at=datetime.now(timezone.utc), purpose=purpose, space_id=space_id,
                    tokens=estimated_tokens, cost_usd=estimate, status="pending",
                )
            )
        return entry

    def settle(self, entry: str, status: str, tokens: int | None = None, cost: float | None = None) -> None:
        values: dict = {"status": status}
        if status == "failed":
            values.update(tokens=0, cost_usd=0.0)
        elif tokens is not None:
            values.update(tokens=tokens, cost_usd=self.cost(tokens) if cost is None else cost)
        with self.database.transaction() as connection:
            connection.execute(usage.update().where(usage.c.id == entry).values(values))
