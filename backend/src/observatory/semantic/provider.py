"""OpenAI adapter that says whether a failed request may have been billed."""

from dataclasses import dataclass
from typing import Protocol

import openai


@dataclass
class Embedded:
    vectors: list[list[float]]
    tokens: int
    tokens_per_minute: int | None = None


class NotBilled(Exception):
    """The provider rejected the request: retrying cannot double the cost."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after


class Uncertain(Exception):
    """The outcome is unknown (timeout, dropped connection, server error)."""


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> Embedded: ...


class OpenAIEmbedder:
    def __init__(self, api_key: str, model: str, dimensions: int):
        # Retries are decided by the caller, which records every attempt in the ledger.
        self._client = openai.OpenAI(api_key=api_key, max_retries=0, timeout=120)
        self.model = model
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> Embedded:
        try:
            raw = self._client.embeddings.with_raw_response.create(
                model=self.model, input=texts, dimensions=self.dimensions, encoding_format="float"
            )
        except openai.RateLimitError as exc:
            if exc.code == "insufficient_quota":
                raise NotBilled("Credito OpenAI insufficiente per questo account o progetto.") from exc
            header = exc.response.headers.get("retry-after")
            raise NotBilled("Limite di velocità raggiunto", float(header) if header else 10.0) from exc
        except (openai.APIConnectionError, openai.InternalServerError) as exc:
            raise Uncertain(type(exc).__name__) from exc
        except openai.APIStatusError as exc:
            raise NotBilled(f"OpenAI ha rifiutato la richiesta ({exc.status_code}): {exc.message[:200]}") from exc
        response = raw.parse()
        limit = raw.headers.get("x-ratelimit-limit-tokens")
        return Embedded(
            vectors=[item.embedding for item in sorted(response.data, key=lambda item: item.index)],
            tokens=response.usage.total_tokens,
            tokens_per_minute=int(limit) if limit else None,
        )
