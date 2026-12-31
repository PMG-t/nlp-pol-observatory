"""Semantic lab with a fake classifier: no paid calls."""

import json
import os

import pytest
from fastapi.testclient import TestClient

from observatory.lab import classifier as prompts
from observatory.lab.runner import Prices
from observatory.lab.service import LabService, wilson
from observatory.main import create_app
from observatory.semantic.ledger import Ledger
from observatory.semantic.provider import Uncertain

PRICES = Prices(input=1.0, cached_input=0.1, cache_write=1.25, output=4.0)
CRITERION = {"name": "Clima", "criterion": "Il post parla di crisi climatica.", "include": "", "exclude": ""}


class FakeClassifier:
    """Says yes to texts mentioning the climate, quoting the word."""

    def __init__(self, failures: list[Exception] | None = None):
        self.texts: list[str] = []
        self.failures = failures or []

    def classify(self, instructions, payload, max_output_tokens):
        if self.failures:
            raise self.failures.pop(0)
        results = []
        for entry in json.loads(payload):
            self.texts.append(entry["testo"])
            positive = "Clima" in entry["testo"]
            results.append({"n": entry["n"], "etichetta": "si" if positive else "no",
                            "citazione": "Clima" if positive else "", "motivo": "prova"})
        return prompts.Completion(json.dumps({"esiti": results}), input_tokens=100, output_tokens=20)


class FakeSemantic:
    def rank(self, text, restrict, limit):
        return restrict[:limit]


@pytest.fixture
def make_lab(database, engine):
    def build(classifier, budget=1.0):
        ledger = Ledger(database, budget, purposes=("annotation",))
        lab = LabService(database, FakeSemantic(), classifier, ledger, PRICES, "fake-model")
        client = TestClient(create_app(engine=engine, database=database, lab=lab))
        return client, lab

    return build


def _create(client) -> str:
    created = client.post("/api/v1/lab/definitions", json=CRITERION)
    assert created.status_code == 201, created.text
    return created.json()["versions"][0]["id"]


def _start(client, lab, version_id, **extra) -> dict:
    started = client.post("/api/v1/lab/runs", json={"version_id": version_id, **extra})
    assert started.status_code == 201, started.text
    run_id = started.json()["id"]
    lab.wait(run_id)
    return client.get(f"/api/v1/lab/runs/{run_id}").json()


def test_full_run_counts_every_post_and_reuses_annotations(make_lab):
    classifier = FakeClassifier()
    client, lab = make_lab(classifier)
    version = _create(client)

    first = _start(client, lab, version, kind="full")
    assert first["status"] == "completed"
    assert first["counts"]["annotated"] == first["counts"]["posts"] == 4
    assert first["counts"]["si"] == 2 and first["cost_usd"] > 0
    # Two posts share the caption "Clima": the text is sent once.
    assert len(classifier.texts) == 3

    sent = len(classifier.texts)
    again = _start(client, lab, version, kind="full")
    assert again["counts"] == first["counts"] and again["cost_usd"] == 0
    assert len(classifier.texts) == sent


def test_sample_run_estimates_from_random_posts_and_keeps_manual_checks_apart(make_lab):
    client, lab = make_lab(FakeClassifier())
    run = _start(client, lab, _create(client), sample_size=10)
    # Half at random, half suggested by meaning; only the random half feeds the estimate.
    assert run["strata"]["random"]["posts"] == 2 and run["strata"]["candidate"]["posts"] == 2
    assert run["estimate"]["annotated"] == 2
    # A sample mixes random and suggested posts: it cannot be charted by group.
    refused = client.post("/api/v1/query", json={"metric": "label_share", "group_by": "party", "run_id": run["id"]})
    assert refused.status_code == 422

    item = client.get(f"/api/v1/lab/runs/{run['id']}/items").json()["items"][0]
    checked = client.put(
        f"/api/v1/lab/runs/{run['id']}/reviews/{item['post']['id']}", json={"label": "incerto"}
    )
    assert checked.status_code == 204
    after = client.get(f"/api/v1/lab/runs/{run['id']}").json()
    assert after["counts"] == run["counts"]
    assert after["review"]["checked"] == 1 and after["review"]["agreed"] == 0


def test_spending_cap_blocks_a_run_before_any_request(make_lab):
    classifier = FakeClassifier()
    client, _ = make_lab(classifier, budget=0.0)
    response = client.post("/api/v1/lab/runs", json={"version_id": _create(client)})
    assert response.status_code == 503 and response.json()["code"] == "budget_exceeded"
    assert classifier.texts == []


def test_uncertain_requests_are_not_retried_until_resumed(make_lab):
    classifier = FakeClassifier([Uncertain("timeout")])
    client, lab = make_lab(classifier)
    run = _start(client, lab, _create(client), kind="full")
    assert run["status"] == "partial" and run["counts"]["annotated"] == 0
    assert classifier.texts == []
    assert lab.ledger.spent() > 0

    assert client.post(f"/api/v1/lab/runs/{run['id']}/resume", json={"confirm": True}).status_code == 200
    lab.wait(run["id"])
    assert client.get(f"/api/v1/lab/runs/{run['id']}").json()["status"] == "completed"


def test_resume_needs_a_json_body_and_editing_creates_a_version(make_lab):
    client, _ = make_lab(FakeClassifier())
    definition = client.post("/api/v1/lab/definitions", json=CRITERION).json()
    url = f"/api/v1/lab/definitions/{definition['id']}/versions"
    assert len(client.post(url, json=CRITERION).json()["versions"]) == 1
    changed = client.post(url, json={**CRITERION, "exclude": "Clima politico."}).json()
    assert [v["number"] for v in changed["versions"]] == [2, 1]
    assert client.post("/api/v1/lab/runs/missing/resume").status_code == 422


def test_invalid_quotes_and_missing_entries_are_detected():
    raw = json.dumps({"esiti": [
        {"n": 1, "etichetta": "si", "citazione": "“la siccità”", "motivo": ""},
        {"n": 2, "etichetta": "si", "citazione": "frase inventata", "motivo": ""},
        {"n": 9, "etichetta": "no", "citazione": "", "motivo": ""},
    ]})
    verdicts = prompts.parse(raw, ["Contro la  siccità", "Altro testo", "Terzo"])
    assert verdicts[0].quote_ok and not verdicts[1].quote_ok and set(verdicts) == {0, 1}
    assert prompts.parse("non json", ["a"]) == {}


def test_wilson_interval():
    low, high = wilson(2, 100)
    assert 0.005 < low < 0.02 < high < 0.08
    assert wilson(0, 0) is None


def test_canvas_lab_exact_scope_and_confirmation(make_lab):
    classifier = FakeClassifier()
    client, lab = make_lab(classifier)
    version = _create(client)
    nodes = [{"id":"root","title":"Corpus","operation":{"kind":"source"}},
             {"id":"selected","title":"Un post","parents":["root"],
              "operation":{"kind":"filter","facets":[{"dimension":"post","values":["new"]}]}}]
    payload = {"nodes":nodes,"target":"selected","version_id":version}
    estimate = client.post("/api/v1/investigation/lab/estimate",json=payload)
    assert estimate.status_code==200,estimate.text
    data=estimate.json()
    assert data["eligible"]==1
    assert client.post("/api/v1/investigation/lab/start",json={**payload,"confirmation":"wrong"}).status_code==422
    started=client.post("/api/v1/investigation/lab/start",json={**payload,"confirmation":data["confirmation"]})
    assert started.status_code==200,started.text
    run=started.json()["id"]
    lab.wait(run)
    assert lab.label_set(run).selection_name=="Canvas · Un post"
    assert set(lab.label_set(run).labels)=={"new"}
    annotated={"id":"annotation","parents":["root"],"operation":{"kind":"lab","run_id":run}}
    result=client.post("/api/v1/investigation/evaluate",json={"nodes":[*nodes,annotated],"target":"annotation"})
    assert result.status_code==200,result.text
    assert next(r for r in result.json()["rows"] if r["key"]=="unknown")["posts"]==3
