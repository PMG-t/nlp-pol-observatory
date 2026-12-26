"""AI analyst with a fake model: the server validates the plan, computes and checks the comment."""

import json

import pytest
from fastapi.testclient import TestClient

from observatory.analyst.service import AnalystService, numbers
from observatory.llm import Completion, Prices, Refused
from observatory.main import create_app
from observatory.semantic.ledger import Ledger

PRICES = Prices(input=1.0, cached_input=0.1, cache_write=1.25, output=4.0)
PLAN = {
    "answerable": True, "reply": "", "mode": "count", "subject": "", "target": "",
    "metric": "match_share", "group_by": "party", "split_by": "none", "text": "clima", "parties": [],
    "profiles": [], "topics": [], "date_from": "", "date_to": "", "criterion": "",
}


class FakeModel:
    def __init__(self, plan: dict, comment: str = ""):
        self.replies = [plan, {"comment": comment}]
        self.payloads: list[str] = []

    def complete(self, instructions, payload, max_output_tokens, name, schema, effort="none"):
        self.payloads.append(payload)
        return Completion(json.dumps(self.replies[len(self.payloads) - 1]), input_tokens=100, output_tokens=20)


class NoRuns:
    def full_runs(self):
        return []


@pytest.fixture
def ask(engine, database):
    def build(model, budget=1.0):
        analyst = AnalystService(
            database, model, Ledger(database, budget, purposes=("analyst",)), PRICES, "fake", NoRuns()
        )
        client = TestClient(create_app(engine=engine, database=database, lab=NoRuns(), analyst=analyst))
        return client.post("/api/v1/analyst/ask", json={"question": "Chi parla di più di clima?"})

    return build


def test_answer_carries_a_valid_specification_and_a_checked_comment(ask):
    answer = ask(FakeModel(PLAN, "Partito A e Partito B hanno entrambi il 50,0% (1 su 2).")).json()
    assert answer["answerable"] and answer["spec"]["metric"] == "match_share"
    assert answer["spec"]["filters"]["q"] == "clima"
    # The reading of the question is written from the specification, not by the model.
    assert answer["interpretation"] == "Quota di post con il testo «clima» per partito · tutto il periodo"
    assert "«clima»" in answer["caveat"]
    assert answer["comment"].startswith("Partito A") and answer["cost_usd"] > 0


def test_a_comment_with_invented_numbers_is_discarded(ask):
    answer = ask(FakeModel(PLAN, "Partito A arriva al 73%.")).json()
    assert answer["comment"] is None and "scartato" in answer["comment_missing"]


@pytest.mark.parametrize(
    "change",
    [{"parties": ["Partito inventato"]}, {"metric": "label_share", "criterion": "C9"}, {"split_by": "party"}],
)
def test_values_outside_the_catalogue_are_refused(ask, change):
    model = FakeModel({**PLAN, **change})
    answer = ask(model).json()
    assert not answer["answerable"] and answer["spec"] is None and answer["message"]
    assert len(model.payloads) == 1


def test_spending_cap_blocks_before_any_request(ask):
    model = FakeModel(PLAN)
    response = ask(model, budget=0.0)
    assert response.status_code == 503 and response.json()["code"] == "budget_exceeded"
    assert model.payloads == []


class FakeReader(FakeModel):
    """Plans a reading, annotates whatever it is given and writes the summary."""

    def __init__(self, quote: str | None = None, comment: str = "Lette.", mechanism: str = "nessuno"):
        super().__init__({**PLAN, "mode": "read", "text": "clima|salari", "subject": "clima", "target": "il clima"})
        self.quote, self.comment, self.mechanism = quote, comment, mechanism

    def complete(self, instructions, payload, max_output_tokens, name, schema, effort="none"):
        self.payloads.append(payload)
        if name == "piano":
            data = self.replies[0]
        elif name == "lettura":
            data = {
                "esiti": [
                    {
                        "n": post["n"], "pertinente": True, "posizione": "contraria", "frame": ["emergenza"],
                        "meccanismo": self.mechanism, "gruppo": "x",
                        "citazione": self.quote if self.quote is not None else post["testo"][:12],
                    }
                    for post in json.loads(payload)
                ]
            }
        else:
            data = {"comment": self.comment}
        return Completion(json.dumps(data), input_tokens=100, output_tokens=20)


def test_reading_counts_the_annotations_and_hides_the_authors(ask):
    model = FakeReader(mechanism="stereotipo")
    answer = ask(model).json()
    assert answer["answerable"] and answer["spec"]["filters"]["q"] == "clima|salari"
    reading = answer["reading"]
    read = sum(group["read"] for group in reading["groups"])
    assert read > 0 and len(reading["flagged"]) == read
    assert all(group["stance"]["contraria"] == group["flagged"] == group["read"] for group in reading["groups"])
    assert "Partito" not in model.payloads[1] and f"letti {read} post su {read}" in answer["interpretation"]
    assert answer["comment"] == "Lette."


def test_quotes_that_are_not_in_the_post_flag_nothing(ask):
    reading = ask(FakeReader(quote="parole mai scritte", mechanism="insulto")).json()["reading"]
    assert reading["flagged"] == [] and reading["unverified"] > 0


def test_a_summary_with_an_invented_quotation_is_discarded(ask):
    answer = ask(FakeReader(comment="Scrivono «una frase che nessuno ha mai scritto».")).json()
    assert answer["comment"] is None and "citava" in answer["comment_missing"]


def test_a_refused_summary_is_rewritten_without_quotations(ask):
    class Filtered(FakeReader):
        def complete(self, instructions, payload, max_output_tokens, name, schema, effort="none"):
            if name == "commento" and "citazioni_di_esempio" in payload:
                raise Refused("bloccata")
            return super().complete(instructions, payload, max_output_tokens, name, schema, effort)

    answer = ask(Filtered()).json()
    assert answer["comment"] == "Lette." and answer["comment_missing"] is None


def test_italian_numbers():
    assert numbers("26.133 post, il 2,6% nel 2025") == {26133.0, 2.6, 2025.0}
