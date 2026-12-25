"""Response contracts; the frontend types are generated from the resulting OpenAPI schema."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel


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
