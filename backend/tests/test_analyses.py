"""Saved analyses on SQLite by default; set OBS_TEST_DATABASE_URL to run them on PostgreSQL."""

from fastapi.testclient import TestClient

from observatory.analyses.db import Database
from observatory.main import create_app


def _save(client, **overrides) -> dict:
    payload = {"title": "Lavoro", "kind": "overview", "filters": {"q": "lavor"}} | overrides
    response = client.post("/api/v1/analyses", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_saved_result_is_computed_by_the_server_and_reproducible(engine, database):
    with TestClient(create_app(engine, database)) as client:
        saved = _save(client, result={"data": "inventato"}, population=999)
        assert saved["population"] == 2 and saved["snapshot_core"] == "test"
        assert saved["result"]["membership"]["count"] == 2
        compare = _save(client, kind="compare", filters={}, measure="terms", terms=["clima"])
        assert compare["result"]["data"]["columns"] == ["clima"]
        report = client.post(f"/api/v1/analyses/{compare['id']}/verify").json()
        assert report["reproduced"] and report["stored_result_intact"] and report["differences"] == []
        assert [a["title"] for a in client.get("/api/v1/analyses").json()] == ["Lavoro", "Lavoro"]


def test_evidence_is_read_from_the_corpus(engine, database):
    with TestClient(create_app(engine, database)) as client:
        analysis = _save(client)
        url = f"/api/v1/analyses/{analysis['id']}/evidence"
        cited = client.post(url, json={"post_id": "old", "quotation": "falso"}).json()["evidence"][0]
        assert cited["post_id"] == "new" and cited["quotation"] == "Il lavoro in città (rivisto)"
        assert cited["in_population"]
        assert client.post(url, json={"post_id": "new"}).status_code == 409
        assert client.post(url, json={"post_id": "nope"}).status_code == 404
        outside = client.post(url, json={"post_id": "collab-a", "role": "context"}).json()
        assert outside["evidence_count"] == 2 and not outside["evidence"][1]["in_population"]

        assert client.delete(f"/api/v1/analyses/{analysis['id']}").status_code == 204
        assert client.get(f"/api/v1/analyses/{analysis['id']}").status_code == 404


def test_verification_reports_changed_data(make_engine, database):
    with TestClient(create_app(make_engine(), database)) as client:
        analysis = _save(client)
        client.post(f"/api/v1/analyses/{analysis['id']}/evidence", json={"post_id": "b1"})
    changed = make_engine("changed", bo_caption="Solo sicurezza")
    with TestClient(create_app(changed, database)) as client:
        report = client.post(f"/api/v1/analyses/{analysis['id']}/verify").json()
        assert not report["reproduced"] and not report["same_snapshot"]
        assert "membership" in report["differences"] and report["current_population"] == 1
        check = report["evidence"][0]
        assert check["found"] and not check["text_unchanged"] and not check["in_population"]
        # The saved result itself never changes.
        assert client.get(f"/api/v1/analyses/{analysis['id']}").json()["population"] == 2


def test_database_outage_does_not_stop_exploration(engine):
    offline = Database("postgresql+psycopg://nobody:x@127.0.0.1:1/none")
    with TestClient(create_app(engine, offline)) as client:
        response = client.get("/api/v1/analyses")
        assert response.status_code == 503 and response.json()["code"] == "database_unavailable"
        assert client.get("/api/v1/overview").status_code == 200


def test_chart_can_be_saved_and_verified_before_collected_reactions(engine, database):
    engine.stages["comments"].state = "error"
    engine.error = "Reazioni non disponibili"
    with TestClient(create_app(engine, database)) as client:
        saved = _save(client, kind="query", query={"group_by":"party", "within":[{"dimension":"party", "key":"Partito A"}]})
        assert saved["population"] == 2
        assert client.post(f"/api/v1/analyses/{saved['id']}/verify").json()["reproduced"]
        assert client.post("/api/v1/analyses", json={"title":"Completa", "kind":"overview"}).status_code == 503
