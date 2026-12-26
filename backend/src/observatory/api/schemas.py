"""Response contracts; the frontend types are generated from the resulting OpenAPI schema."""

from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from observatory.analytics.spec import AnalysisSpec, Cell, ChartSpec
from observatory.corpus.filters import FilterSpec
from observatory.corpus.text import parse_query


class Meta(BaseModel):
    snapshot: str
    unit: str
    population: int
    corpus_population: int
    filtered: bool
    warnings: list[str]


class Segment(BaseModel):
    text: str
    match: bool


class Stage(BaseModel):
    id: str
    label: str
    state: str
    rows: int | None
    bytes_transferred: int | None
    seconds: float | None


class Repository(BaseModel):
    repo: str
    revision: str


class Snapshot(BaseModel):
    core: Repository
    embeddings: Repository


class CorpusStatus(BaseModel):
    state: str
    error: str | None
    stages: list[Stage]
    snapshot: Snapshot


class TimelinePoint(BaseModel):
    month: date
    posts: int


class TopicShare(BaseModel):
    topic: str
    posts: int
    share: float | None
    corpus_share: float | None = None


class LabelCount(BaseModel):
    label: str
    posts: int


class SentimentScores(BaseModel):
    positive: float
    neutral: float
    negative: float


class HateScores(BaseModel):
    acceptable: float
    inappropriate: float
    offensive: float
    violent: float


class SentimentCounts(BaseModel):
    positive: int
    neutral: int
    negative: int


class HateCounts(BaseModel):
    acceptable: int
    inappropriate: int
    offensive: int
    violent: int


class Reactions(BaseModel):
    posts_with_comments: int
    comments: int
    likes_known: int
    likes_sum: int | None
    suppressed: bool
    sentiment: SentimentCounts | None
    hate: HateCounts | None


class Totals(BaseModel):
    posts: int
    contents: int
    active_profiles: int
    parties: int
    first_post: datetime | None
    last_post: datetime | None
    profiles_registered: int


class PartyRow(BaseModel):
    party: str
    posts: int
    active_profiles: int
    share: float | None
    posts_per_profile: float | None


class TopProfile(BaseModel):
    profile_id: str
    name: str
    party: str
    posts: int


class Overview(BaseModel):
    meta: Meta
    totals: Totals
    timeline: list[TimelinePoint]
    parties: list[PartyRow]
    topics: list[TopicShare]
    sentiment: list[LabelCount]
    top_profiles: list[TopProfile]
    reactions: Reactions | None


class PartyFacet(BaseModel):
    party: str
    profiles: int
    posts: int


class TopicFacet(BaseModel):
    topic: str
    posts: int


class Facets(BaseModel):
    parties: list[PartyFacet]
    topics: list[TopicFacet]
    first_post: datetime | None
    last_post: datetime | None
    posts: int


class PostItem(BaseModel):
    id: str
    profile_id: str | None
    name: str
    handle: str
    party: str
    published_at: datetime
    snippet: list[Segment]
    topics: list[str]
    sentiment: str | None
    comments: int | None
    uri: str
    collaboration: bool
    observations: int


class PostPage(BaseModel):
    meta: Meta
    total: int
    page: int
    size: int
    items: list[PostItem]


class Keyphrase(BaseModel):
    keyphrase: str
    score: float


class Collaborator(BaseModel):
    id: str
    name: str


class PostDetail(BaseModel):
    id: str
    shortcode: str
    uri: str
    profile_id: str | None
    name: str
    handle: str
    party: str
    roles: list[str]
    published_at: datetime
    caption: list[Segment]
    topics: list[str]
    sentiment: SentimentScores
    hate: HateScores
    source_comment_count: int | None
    observations: int
    caption_variants: bool
    collaborators: list[Collaborator]
    reactions: Reactions | None
    keyphrases: list[Keyphrase] | None
    snapshot: str


class ProfileRow(BaseModel):
    id: str
    name: str
    handle: str
    party: str
    roles: list[str] | None
    posts: int
    last_post: datetime | None
    comments: int | None


class ProfileList(BaseModel):
    meta: Meta
    items: list[ProfileRow]


class Profile(BaseModel):
    id: str
    name: str
    handle: str
    x_handle: str | None
    party: str
    roles: list[str] | None
    url_name: str | None
    source_posts_count: int | None


class ProfileStats(BaseModel):
    posts: int
    first_post: datetime | None
    last_post: datetime | None


class ProfileDetail(BaseModel):
    meta: Meta
    profile: Profile
    stats: ProfileStats
    timeline: list[TimelinePoint]
    topics: list[TopicShare]
    reactions: Reactions | None
    most_commented: list[PostItem]
    recent: list[PostItem]


class CompareGroup(BaseModel):
    group: str
    posts: int
    active_profiles: int
    small_sample: bool


class CompareCell(BaseModel):
    group: str
    column: int
    count: int
    share: float


class CompareBaseline(BaseModel):
    column: int
    count: int
    share: float | None


class CompareMonth(BaseModel):
    month: date
    group: str
    column: int
    posts: int
    count: int


class Comparison(BaseModel):
    meta: Meta
    measure: str
    columns: list[str]
    groups: list[CompareGroup]
    cells: list[CompareCell]
    baseline: list[CompareBaseline]
    timeline: list[CompareMonth]


class SuggestedProfile(BaseModel):
    id: str
    name: str
    handle: str
    party: str


class Suggestions(BaseModel):
    profiles: list[SuggestedProfile]
    parties: list[str]


class Finding(BaseModel):
    id: str
    title: str
    count: int
    detail: str
    treatment: str


class QualityReport(BaseModel):
    snapshot: str
    scope: str
    posts: dict[str, int] | None
    comments: dict[str, int] | None
    findings: list[Finding]
    complete: bool


class Column(BaseModel):
    name: str
    type: str


class Table(BaseModel):
    name: str
    files: int
    bytes: int
    rows: int
    columns: list[Column]
    loaded_columns: list[str]
    access: str
    sample_available: bool


class RepositoryDescription(BaseModel):
    role: str
    repo: str
    revision: str
    tables: list[Table]


class DatasetDescription(BaseModel):
    repositories: list[RepositoryDescription]


class Sample(BaseModel):
    table: str
    columns: list[str]
    rows: list[list[Any]]
    snapshot: str


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Note = Annotated[str, StringConstraints(max_length=4000)]
Term = Annotated[str, StringConstraints(max_length=100)]


class AnalysisCreate(BaseModel):
    title: Title
    note: Note = ""
    kind: Literal["overview", "compare", "query"]
    filters: FilterSpec = Field(default_factory=FilterSpec)
    measure: Literal["topics", "terms"] = "topics"
    terms: list[Term] = Field(default_factory=list, max_length=6)
    # For kind "query": the analysis itself, which carries its own filters.
    query: AnalysisSpec | None = None

    @model_validator(mode="after")
    def check_terms(self) -> "AnalysisCreate":
        if self.kind == "compare" and self.measure == "terms":
            if not any(parse_query(term) for term in self.terms):
                raise ValueError("Indica almeno un criterio da confrontare")
        if (self.kind == "query") != (self.query is not None):
            raise ValueError("Un'analisi costruita richiede la sua specifica, le altre no")
        return self


class AnalysisUpdate(BaseModel):
    title: Title | None = None
    note: Note | None = None


class EvidenceCreate(BaseModel):
    post_id: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    role: Literal["supports", "contests", "context"] = "supports"
    note: Note = ""


class Evidence(BaseModel):
    id: str
    post_id: str
    role: str
    note: str
    snapshot_core: str
    author_name: str
    party: str
    published_at: datetime
    uri: str
    quotation: str
    content_hash: str
    in_population: bool
    created_at: datetime


class AnalysisSummary(BaseModel):
    id: str
    title: str
    note: str
    kind: str
    spec: dict[str, Any]
    snapshot_core: str
    engine_version: str
    result_hash: str
    population: int
    created_at: datetime
    evidence_count: int


class AnalysisDetail(AnalysisSummary):
    snapshot_embeddings: str
    result: dict[str, Any]
    evidence: list[Evidence]


class EvidenceCheck(BaseModel):
    evidence_id: str
    found: bool
    text_unchanged: bool
    in_population: bool


class Verification(BaseModel):
    reproduced: bool
    stored_result_intact: bool
    same_snapshot: bool
    same_engine_version: bool
    current_snapshot: str
    current_population: int
    differences: list[str]
    evidence: list[EvidenceCheck]


class EmbeddingRun(BaseModel):
    status: str
    done: int
    total: int
    error: str | None
    updated_at: datetime


class SemanticStatus(BaseModel):
    space: str
    embedded: int
    key_configured: bool
    spent_usd: float
    budget_usd: float
    run: EmbeddingRun | None


class SemanticQuery(BaseModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]
    filters: FilterSpec = Field(default_factory=FilterSpec)
    limit: int = Field(default=30, ge=1, le=100)


class RankedPost(PostItem):
    similarity: float


class SemanticResults(BaseModel):
    space: str
    snapshot: str
    eligible: int
    embedded_in_corpus: int
    method: str
    items: list[RankedPost]


Label = Literal["si", "no", "incerto"]
Rule = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1500)]


class Criterion(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    criterion: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=1500)]
    include: Rule = ""
    exclude: Rule = ""


class CriterionVersion(Criterion):
    id: str
    definition_id: str
    number: int
    created_at: datetime


class LabRequest(BaseModel):
    version_id: str
    kind: Literal["sample", "full"] = "sample"
    filters: FilterSpec = Field(default_factory=FilterSpec)
    sample_size: int = Field(default=200, ge=10, le=1000)


class LabEstimate(BaseModel):
    eligible: int
    posts: int
    to_classify: int
    estimated_cost_usd: float
    spent_usd: float
    budget_usd: float
    model: str
    key_configured: bool


class Tally(BaseModel):
    posts: int
    annotated: int
    si: int
    no: int
    incerto: int


class RunSummary(BaseModel):
    id: str
    version_id: str
    version_number: int
    kind: str
    scope: dict[str, Any]
    status: str
    error: str | None
    cost_usd: float
    created_at: datetime
    counts: Tally


class Definition(BaseModel):
    id: str
    versions: list[CriterionVersion]
    runs: list[RunSummary]


class ShareEstimate(BaseModel):
    positive: int
    annotated: int
    share: float
    low: float
    high: float


class ReviewSummary(BaseModel):
    checked: int
    agreed: int
    positive_checked: int
    positive_confirmed: int
    negative_checked: int
    negative_missed: int


class LabRun(RunSummary):
    definition_id: str
    criterion: Criterion
    model: str
    snapshot: str
    strata: dict[str, Tally]
    estimate: ShareEstimate | None
    unverified_quotes: int
    review: ReviewSummary


class FullRun(RunSummary):
    name: str
    definition_id: str


class AnalysisResult(BaseModel):
    spec: AnalysisSpec
    meta: Meta
    title: str
    denominator: str
    chart: ChartSpec
    cells: list[Cell]


class PointPosts(BaseModel):
    total: int
    page: int
    size: int
    items: list[PostItem]


class LabItem(BaseModel):
    post: PostItem
    stratum: str
    label: Label
    quote: str
    quote_ok: bool
    reason: str
    review: Label | None


class LabItems(BaseModel):
    total: int
    page: int
    size: int
    items: list[LabItem]


class Confirmation(BaseModel):
    confirm: Literal[True]


class ReviewUpdate(BaseModel):
    label: Label | None


class Question(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]
    # The analysis and questions a follow-up refers to.
    previous: AnalysisSpec | None = None
    history: list[Annotated[str, StringConstraints(max_length=500)]] = Field(default_factory=list, max_length=4)


class AnalystStatus(BaseModel):
    model: str
    key_configured: bool
    spent_usd: float
    budget_usd: float


class WordCount(BaseModel):
    word: str
    count: int


class FrameCount(BaseModel):
    name: str
    count: int


class StanceCounts(BaseModel):
    favorevole: int
    contraria: int
    mista: int
    non_espressa: int


class ReadingGroup(BaseModel):
    name: str
    matching: int
    read: int
    relevant: int
    stance: StanceCounts
    frames: list[FrameCount]
    words: list[WordCount]
    flagged: int


class Evidence(BaseModel):
    post_id: str
    group: str
    date: str
    quote: str


class Flagged(Evidence):
    mechanism: str
    target: str


class Example(Evidence):
    stance: str


class Reading(BaseModel):
    subject: str
    target: str
    groups: list[ReadingGroup]
    flagged: list[Flagged]
    examples: list[Example]
    other_posts: int
    unread: int
    unverified: int


class Answer(AnalystStatus):
    question: str
    answerable: bool
    message: str
    interpretation: str
    caveat: str
    spec: AnalysisSpec | None
    reading: Reading | None = None
    comment: str | None
    comment_missing: str | None
    cost_usd: float
