"""Structured OpenAI responses with their cost. Used by the lab and the analyst."""

from dataclasses import dataclass

import openai
import tiktoken

from observatory.semantic.provider import NotBilled, Uncertain


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    cached_tokens: int = 0
    cache_write_tokens: int = 0


@dataclass
class Prices:
    """US dollars per million tokens."""

    input: float
    cached_input: float
    cache_write: float
    output: float

    def cost(self, completion: Completion) -> float:
        plain = completion.input_tokens - completion.cached_tokens - completion.cache_write_tokens
        return (
            max(plain, 0) * self.input + completion.cached_tokens * self.cached_input
            + completion.cache_write_tokens * self.cache_write + completion.output_tokens * self.output
        ) / 1_000_000

    def ceiling(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * max(self.input, self.cache_write) + output_tokens * self.output) / 1_000_000


def count_tokens(text: str) -> int:
    return len(tiktoken.get_encoding("o200k_base").encode_ordinary(text))


class Refused(NotBilled):
    """The provider's content rules rejected this particular input."""


class OpenAIStructured:
    def __init__(self, api_key: str, model: str):
        # Retries are decided by the caller, which records every attempt in the ledger.
        self._client = openai.OpenAI(api_key=api_key, max_retries=0, timeout=90)
        self.model = model

    def complete(
        self, instructions: str, payload: str, max_output_tokens: int, name: str, schema: dict, effort: str = "none"
    ) -> Completion:
        try:
            response = self._client.responses.create(
                model=self.model,
                instructions=instructions,
                input=payload,
                reasoning={"effort": effort},
                max_output_tokens=max_output_tokens,
                store=False,
                text={"format": {"type": "json_schema", "name": name, "schema": schema, "strict": True}},
            )
        except openai.RateLimitError as exc:
            if exc.code == "insufficient_quota":
                raise NotBilled("Credito OpenAI insufficiente per questo account o progetto.") from exc
            header = exc.response.headers.get("retry-after")
            raise NotBilled("Limite di velocità raggiunto", float(header) if header else 10.0) from exc
        except (openai.APIConnectionError, openai.InternalServerError) as exc:
            raise Uncertain(type(exc).__name__) from exc
        except openai.APIStatusError as exc:
            if exc.status_code == 400 and exc.code == "invalid_prompt":
                raise Refused("OpenAI ha bloccato la richiesta per le proprie regole d'uso.") from exc
            raise NotBilled(f"OpenAI ha rifiutato la richiesta ({exc.status_code}): {exc.message[:200]}") from exc
        usage = response.usage
        details = usage.input_tokens_details
        return Completion(
            text=response.output_text,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cached_tokens=getattr(details, "cached_tokens", 0) or 0,
            cache_write_tokens=getattr(details, "cache_write_tokens", 0) or 0,
        )
