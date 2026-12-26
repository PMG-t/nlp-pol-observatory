"""AnalysisSpec (the question), AnalysisResult (server numbers) and ChartSpec (how to draw them)."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from observatory.corpus.filters import FilterSpec

Dimension = Literal["month", "year", "party", "profile", "topic", "sentiment", "hate_label"]
TIME_DIMENSIONS = ("month", "year")


class Selection(BaseModel):
    dimension: Dimension
    key: str = Field(max_length=200)


class AnalysisSpec(BaseModel):
    """What to measure, how to group it and on which posts. Never carries numbers."""

    # match_share: share of each group's posts that match the text or topic filter.
    metric: Literal["posts", "comments", "label_share", "match_share"] = "posts"
    group_by: Dimension
    split_by: Dimension | None = None
    filters: FilterSpec = Field(default_factory=FilterSpec)
    # Lab run whose labels are measured (label_share only).
    run_id: str | None = Field(default=None, max_length=36)

    # Exact AND constraints inherited from graphical drill-downs. Unlike topic filters (OR),
    # successive topic selections require each selected topic.
    within: list[Selection] = Field(default_factory=list, max_length=12)
    # Retain only positive annotations when inspecting the numerator of a lab share.
    matched_only: bool = False

    def persisted(self) -> dict:
        """Keep the old serialized shape for unchanged specs (frozen result hashes)."""
        return self.model_dump(mode="json", exclude={k for k, omit in (("within", not self.within), ("matched_only", not self.matched_only)) if omit})

    @model_validator(mode="after")
    def check_combination(self) -> "AnalysisSpec":
        if self.split_by == self.group_by:
            raise ValueError("Raggruppamento e suddivisione devono essere diversi")
        if self.split_by == "profile":
            raise ValueError("I profili sono troppi per una suddivisione: usali come raggruppamento")
        if {self.group_by, self.split_by} == {"month", "year"}:
            raise ValueError("Scegli mese oppure anno, non entrambi")
        if (self.metric == "label_share" or self.matched_only) != bool(self.run_id):
            raise ValueError("Le quote di un criterio richiedono un'esecuzione del Laboratorio, le altre misure no")
        if self.matched_only and self.metric not in ("posts", "comments"):
            raise ValueError("Il dettaglio delle annotazioni richiede una misura di conteggio")
        if self.metric == "match_share":
            if not (self.filters.terms() or self.filters.topic):
                raise ValueError("Per una quota indica le parole da cercare o un tema")
            if "topic" in (self.group_by, self.split_by) and self.filters.topic:
                raise ValueError("Non si può raggruppare per tema la quota di un tema")
        return self


class Category(BaseModel):
    key: str
    label: str
    # Posts behind this category: the denominator for shares.
    posts: int


class Axis(BaseModel):
    dimension: Dimension
    title: str
    values: list[Category]


class ValueAxis(BaseModel):
    title: str
    format: Literal["int", "percent"]


class ChartSpec(BaseModel):
    """Library independent: a renderer draws it and computes nothing."""

    kind: Literal["bar", "line", "heatmap"]
    x: Axis
    series: Axis | None
    y: ValueAxis


class Cell(BaseModel):
    x: str
    series: str | None
    # None means no data, which is not zero.
    value: float | None
    count: int
    total: int | None
    small: bool


class PointQuery(BaseModel):
    spec: AnalysisSpec
    selection: list[Selection] = Field(max_length=2)
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=50)
