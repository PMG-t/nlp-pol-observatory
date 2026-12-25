"""Filter specification shared by every analysis, compiled to parameterised SQL."""

from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from observatory.corpus.text import Term, parse_query


class FilterSpec(BaseModel):
    q: str | None = Field(default=None, max_length=300)
    party: list[str] = Field(default_factory=list, max_length=30)
    profile: list[str] = Field(default_factory=list, max_length=50)
    topic: list[str] = Field(default_factory=list, max_length=30)
    date_from: date | None = None
    date_to: date | None = None
    sentiment: Literal["positive", "neutral", "negative"] | None = None
    min_comments: int | None = Field(default=None, ge=0, le=100_000)

    @model_validator(mode="after")
    def check_period(self) -> "FilterSpec":
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("Periodo non valido: la data iniziale segue quella finale")
        parse_query(self.q)
        return self

    def terms(self) -> list[Term]:
        return parse_query(self.q)

    def is_filtered(self) -> bool:
        return bool(
            self.terms() or self.party or self.profile or self.topic or self.date_from
            or self.date_to or self.sentiment or self.min_comments
        )


def compile_filter(spec: FilterSpec) -> tuple[str, list]:
    """Return a WHERE body over the `posts` table aliased as p."""
    clauses: list[str] = ["true"]
    params: list = []

    for term in spec.terms():
        negation = "NOT " if term.negated else ""
        clauses.append(f"{negation}regexp_matches(p.search_text, ?)")
        params.append(term.pattern)
    for column, values in (("p.party", spec.party), ("p.profile_id", spec.profile)):
        if values:
            clauses.append(f"list_contains(?::VARCHAR[], {column})")
            params.append(values)
    if spec.topic:
        clauses.append("list_has_any(p.topics, ?::VARCHAR[])")
        params.append(spec.topic)
    if spec.date_from:
        clauses.append("p.published_at >= ?")
        params.append(spec.date_from)
    if spec.date_to:
        clauses.append("p.published_at < ?")
        params.append(spec.date_to + timedelta(days=1))
    if spec.sentiment:
        clauses.append("p.sentiment = ?")
        params.append(spec.sentiment)
    if spec.min_comments:
        clauses.append("p.source_comment_count >= ?")
        params.append(spec.min_comments)
    return " AND ".join(clauses), params
