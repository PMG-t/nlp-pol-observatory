"""AnalysisSpec results, chart description, points and saved queries on the synthetic corpus."""

import pytest
from fastapi.testclient import TestClient

from observatory.analytics.engine import LabelSet
from observatory.corpus.filters import FilterSpec
from observatory.main import create_app


class FakeLab:
    """Ada's posts are labelled; only the climate one is positive."""

    def __init__(self, engine):
        rows = engine.cursor().execute("SELECT id, caption, author FROM posts WHERE author = 'ada'").fetchall()
        self.labels = {post_id: ("si" if caption == "Clima" else "no") for post_id, caption, _ in rows}

    def label_set(self, run_id):
        return LabelSet("Clima", 1, FilterSpec(), "test", len(self.labels), self.labels)


@pytest.fixture
def client(engine, database):
    return TestClient(create_app(engine=engine, database=database, lab=FakeLab(engine)))


def _query(client, **spec) -> dict:
    response = client.post("/api/v1/query", json=spec)
    assert response.status_code == 200, response.text
    return response.json()


def _values(result) -> dict:
    return {(cell["x"], cell["series"]): cell["value"] for cell in result["cells"]}


def test_counts_by_group_and_posts_behind_a_point(client):
    result = _query(client, group_by="party")
    assert result["chart"]["kind"] == "bar" and result["meta"]["population"] == 4
    assert _values(result) == {("Partito A", None): 2, ("Partito B", None): 2}

    spec = {"group_by": "party", "split_by": "month"}
    lines = _query(client, **spec)
    # Time always becomes the horizontal axis.
    assert lines["chart"]["kind"] == "line" and lines["chart"]["x"]["dimension"] == "month"
    point = client.post(
        "/api/v1/query/posts",
        json={"spec": spec, "selection": [{"dimension": "month", "key": "2025-01-01"},
                                          {"dimension": "party", "key": "Partito B"}]},
    ).json()
    assert point["total"] == 2 and {item["party"] for item in point["items"]} == {"Partito B"}


def test_shares_keep_their_denominator_and_show_missing_data_as_missing(client):
    spec = {"metric": "label_share", "group_by": "party", "run_id": "run"}
    result = _query(client, **spec)
    # Party B has no classified post: it does not appear as zero.
    assert [value["key"] for value in result["chart"]["x"]["values"]] == ["Partito A"]
    cell = result["cells"][0]
    assert (cell["value"], cell["count"], cell["total"], cell["small"]) == (0.5, 1, 2, True)
    positive = client.post(
        "/api/v1/query/posts", json={"spec": spec, "selection": [{"dimension": "party", "key": "Partito A"}]}
    ).json()
    assert positive["total"] == 1


def test_match_share_keeps_all_posts_in_the_denominator(client):
    spec = {"metric": "match_share", "group_by": "party", "filters": {"q": "clima"}}
    result = _query(client, **spec)
    assert result["meta"]["population"] == 4 and result["chart"]["y"]["format"] == "percent"
    assert {(c["x"], c["count"], c["total"]) for c in result["cells"]} == {("Partito A", 1, 2), ("Partito B", 1, 2)}
    point = client.post(
        "/api/v1/query/posts", json={"spec": spec, "selection": [{"dimension": "party", "key": "Partito B"}]}
    ).json()
    assert point["total"] == 1
    assert client.post("/api/v1/query", json={"metric": "match_share", "group_by": "party"}).status_code == 422


@pytest.mark.parametrize(
    "spec",
    [
        {"group_by": "party", "split_by": "party"},
        {"group_by": "month", "split_by": "year"},
        {"group_by": "party", "metric": "label_share"},
        {"group_by": "party", "run_id": "run"},
    ],
)
def test_meaningless_specifications_are_refused(client, spec):
    assert client.post("/api/v1/query", json=spec).status_code == 422


def test_a_saved_query_is_reproducible_and_checks_evidence(client, engine):
    created = client.post(
        "/api/v1/analyses",
        json={"title": "Clima per partito", "kind": "query",
              "query": {"metric": "label_share", "group_by": "party", "run_id": "run"}},
    )
    assert created.status_code == 201, created.text
    analysis = created.json()
    assert analysis["population"] == 2 and analysis["result"]["data"]["cells"][0]["count"] == 1

    unclassified = engine.cursor().execute("SELECT id FROM posts WHERE author = 'bo' LIMIT 1").fetchone()[0]
    cited = client.post(f"/api/v1/analyses/{analysis['id']}/evidence", json={"post_id": unclassified}).json()
    assert cited["evidence"][0]["in_population"] is False
    assert client.post(f"/api/v1/analyses/{analysis['id']}/verify").json()["reproduced"] is True


def test_linked_scopes_are_intersections_and_evidence_agrees(client, engine):
    # Two distinct overlapping topics; filtering on both is AND, not the existing facet OR.
    engine.cursor().execute("UPDATE posts SET topics = ['Politics','Labour'] WHERE id='new'")
    engine.cursor().execute("UPDATE posts SET topics = ['Labour'] WHERE id='b1'")
    scope = [{"dimension": "topic", "key": "Politics"}, {"dimension": "topic", "key": "Labour"}]
    result = _query(client, group_by="party", within=scope)
    assert result["meta"]["population"] == 1 and result["meta"]["filtered"]
    assert _values(result) == {("Partito A", None): 1}
    for dimension in ("profile", "month", "sentiment", "hate_label"):
        result = _query(client, group_by=dimension, within=scope)
        assert result["meta"]["population"] == 1 and sum(_values(result).values()) == 1
    posts = client.post("/api/v1/query/posts", json={"spec": {"group_by": "party", "within": scope}, "selection": []}).json()
    assert posts["total"] == 1 and posts["items"][0]["id"] == "new"
    # An additional conflicting selection has no matches; never silently replaces the old scope.
    assert _query(client, group_by="party", within=[*scope, {"dimension":"party", "key":"Partito B"}])["meta"]["population"] == 0


def test_linked_lab_numerator_can_be_saved_and_evidence_verified(client):
    spec = {"metric":"posts", "run_id":"run", "matched_only":True, "group_by":"sentiment",
            "within":[{"dimension":"party", "key":"Partito A"}]}
    result = _query(client, **spec)
    assert result["meta"]["population"] == 1 and _values(result) == {("negative", None): 1}
    evidence = client.post("/api/v1/query/posts", json={"spec":spec,"selection":[]}).json()
    assert evidence["total"] == 1 and evidence["items"][0]["id"] == "collab-a"
    saved = client.post("/api/v1/analyses", json={"title":"Dettaglio", "kind":"query", "query":spec})
    assert saved.status_code == 201, saved.text
    aid = saved.json()["id"]
    cited = client.post(f"/api/v1/analyses/{aid}/evidence", json={"post_id":"new"}).json()
    assert cited["evidence"][0]["in_population"] is False
    verified=client.post(f"/api/v1/analyses/{aid}/verify").json()
    assert verified["reproduced"] and verified["evidence"][0]["in_population"] is False


def test_unchanged_legacy_spec_preserves_serialization(client):
    from observatory.analytics.spec import AnalysisSpec
    old = AnalysisSpec(group_by="party").persisted()
    assert set(old) == {"metric", "group_by", "split_by", "filters", "run_id"}
    assert client.post("/api/v1/query", json={"group_by":"party", "matched_only":True}).status_code == 422
