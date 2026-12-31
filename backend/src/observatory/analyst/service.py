"""Question → validated AnalysisSpec → server result → checked answer.

Quantitative questions are computed on the data; questions about how something is said are answered
by reading a sample of the matching posts.
"""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from pydantic import ValidationError

from observatory.analyses.db import Database
from observatory.analyst import prompt, reading
from observatory.analytics import engine as analytics
from observatory.analytics.spec import AnalysisSpec
from observatory.config import Settings
from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec
from observatory.corpus.text import readable
from observatory.lab.classifier import verbatim
from observatory.llm import Completion, OpenAIStructured, Prices, Refused, count_tokens
from observatory.semantic.ledger import BudgetExceeded, Ledger
from observatory.semantic.provider import NotBilled, Uncertain

# Beyond this the comment would rest on a partial table.
MAX_COMMENT_CELLS = 150
SCHEMA_TOKENS = 500
PARALLEL_READS = 6
NUMBER = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")
QUOTED = re.compile(r"«([^»]+)»|“([^”]+)”|\"([^\"]+)\"")
MONTHS = (
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre",
    "novembre", "dicembre",
)


class AnalystUnavailable(RuntimeError):
    pass


class AnalystRefused(AnalystUnavailable):
    pass


class Model(Protocol):
    def complete(
        self, instructions: str, payload: str, max_output_tokens: int, name: str, schema: dict, effort: str = "none"
    ) -> Completion: ...


def numbers(text: str) -> set[float]:
    """Numbers written the Italian way: 26.133 and 2,6."""
    return {float(match.replace(".", "").replace(",", ".")) for match in NUMBER.findall(text)}


def _integer(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _month(key: str) -> str:
    return f"{MONTHS[int(key[5:7]) - 1]} {key[:4]}"


def table_of(result: dict) -> list[str]:
    """The result as the lines the model is allowed to quote."""
    chart = result["chart"]
    names = {value["key"]: value["label"] for value in chart["x"]["values"]}
    series = {value["key"]: value["label"] for value in chart["series"]["values"]} if chart["series"] else {}
    lines = []
    for cell in result["cells"]:
        if cell["value"] is None:
            continue
        name = _month(cell["x"]) if chart["x"]["dimension"] == "month" else names[cell["x"]]
        if cell["series"] is not None:
            name += f" · {series[cell['series']]}"
        if cell["total"] is None:
            lines.append(f"{name}: {_integer(cell['count'])}")
        else:
            share = f"{100 * cell['value']:.1f}".replace(".", ",")
            flag = " *" if cell["small"] else ""
            lines.append(f"{name}: {share}% ({_integer(cell['count'])} su {_integer(cell['total'])}){flag}")
    return lines


def _filter_parts(spec: AnalysisSpec, profiles: list[str], classified: str = "") -> list[str]:
    filters = spec.filters
    parts = []
    if filters.party:
        parts.append("solo " + ", ".join(filters.party))
    if profiles:
        parts.append("solo " + ", ".join(profiles))
    if filters.topic and spec.metric != "match_share":
        parts.append("temi legacy " + ", ".join(filters.topic))
    start = filters.date_from.strftime("%d/%m/%Y") if filters.date_from else None
    end = filters.date_to.strftime("%d/%m/%Y") if filters.date_to else None
    if start and end:
        parts.append(f"dal {start} al {end}")
    elif start or end:
        parts.append(f"dal {start}" if start else f"fino al {end}")
    elif not classified:
        parts.append("tutto il periodo")
    if classified:
        parts.append(f"classificati solo: {classified}")
    return parts


def describe(spec: AnalysisSpec, title: str, profiles: list[str], classified: str = "") -> str:
    """What was actually computed, written from the specification and never by the model."""
    parts = [title]
    if spec.metric != "match_share" and spec.filters.q:
        parts.append(f"con il testo «{readable(spec.filters.q)}»")
    return " · ".join(parts + _filter_parts(spec, profiles, classified))


def describe_reading(spec: AnalysisSpec, profiles: list[str], selection: dict) -> str:
    q = spec.filters.q
    read = sum(len(sample) for _, _, sample in selection["groups"])
    matching = sum(count for _, count, _ in selection["groups"]) + selection["other_posts"]
    by = "profilo" if spec.group_by == "profile" else "partito"
    title = f"Lettura dei post con il testo «{readable(q)}»" if q else "Lettura dei post"
    coverage = f"letti {_integer(read)} post su {_integer(matching)} (al massimo {reading.PER_GROUP} per {by}, a caso)"
    return " · ".join([title, *_filter_parts(spec, profiles), coverage])


def limit_of(spec: AnalysisSpec) -> str:
    if spec.metric != "match_share":
        return ""
    if spec.filters.q:
        return (
            f"Conta solo i post in cui compare «{readable(spec.filters.q)}» (come inizio di parola): altri modi "
            "di dirlo restano fuori. Per misurare il tema crea un criterio nel Laboratorio."
        )
    return "I temi della sorgente sono etichette automatiche non validate."


READING_LIMIT = (
    "Posizione, frame e segnalazioni sono annotazioni automatiche non validate su un campione: indizi da "
    "controllare sui post, non verdetti."
)


class AnalystService:
    def __init__(self, database: Database, model_client: Model | None, ledger: Ledger, prices: Prices, model: str, lab):
        self.database = database
        self.client = model_client
        self.ledger = ledger
        self.prices = prices
        self.model = model
        self.lab = lab

    @classmethod
    def from_settings(cls, settings: Settings, database: Database, lab) -> "AnalystService":
        key = settings.openai_api_key.get_secret_value() if settings.openai_api_key else ""
        model = settings.obs_analyst_model
        return cls(
            database,
            OpenAIStructured(key, model) if key else None,
            Ledger(database, settings.obs_analyst_budget_usd, purposes=("analyst",),
                   setting="OBS_ANALYST_BUDGET_USD"),
            Prices(
                settings.obs_analyst_price_input, settings.obs_analyst_price_cached_input,
                settings.obs_analyst_price_cache_write, settings.obs_analyst_price_output,
            ),
            model,
            lab,
        )

    def status(self) -> dict:
        return {
            "model": self.model,
            "key_configured": self.client is not None,
            "spent_usd": self.ledger.spent(),
            "budget_usd": self.ledger.budget_usd,
        }

    def _reserve(self, instructions: str, payload: str, limit: int) -> str:
        tokens = count_tokens(instructions) + count_tokens(payload) + SCHEMA_TOKENS
        return self.ledger.reserve(
            "analyst", f"analyst:{self.model}", tokens + limit, cost=self.prices.ceiling(tokens, limit)
        )

    def _send(self, instructions: str, payload: str, name: str, schema: dict, limit: int, effort: str):
        """The completion, or the error to settle: safe to run in a worker thread."""
        try:
            return self.client.complete(instructions, payload, limit, name, schema, effort)
        except (NotBilled, Uncertain) as exc:
            return exc

    def _settle(self, entry: str, outcome) -> tuple[dict | None, float]:
        if isinstance(outcome, NotBilled):
            self.ledger.settle(entry, "failed")
            raise (AnalystRefused if isinstance(outcome, Refused) else AnalystUnavailable)(str(outcome))
        if isinstance(outcome, Uncertain):
            self.ledger.settle(entry, "uncertain")
            raise AnalystUnavailable(f"OpenAI non ha risposto ({outcome}). Riprova tra poco.")
        cost = self.prices.cost(outcome)
        self.ledger.settle(entry, "ok", outcome.input_tokens + outcome.output_tokens, cost=cost)
        try:
            return json.loads(outcome.text), cost
        except json.JSONDecodeError:
            return None, cost

    def _call(self, instructions: str, payload: str, name: str, schema: dict, limit: int, effort: str):
        """One paid request: reserved in the ledger before it is sent, never retried blindly."""
        entry = self._reserve(instructions, payload, limit)
        return self._settle(entry, self._send(instructions, payload, name, schema, limit, effort))

    def _catalog(self, engine: CorpusEngine) -> tuple[dict, dict[str, dict]]:
        facets = queries.facets(engine)
        profiles = dict(engine.cursor().execute("SELECT name, id FROM profiles").fetchall())
        runs = {
            f"C{index}": run
            for index, run in enumerate((r for r in self.lab.full_runs() if r["counts"]["annotated"]), 1)
        }
        catalog = {
            "periodo_corpus": [str(facets["first_post"])[:10], str(facets["last_post"])[:10]],
            "parties": [party["party"] for party in facets["parties"]],
            "topics": [topic["topic"] for topic in facets["topics"]],
            "profiles": sorted(profiles),
            "criteri_laboratorio": [
                {
                    "codice": code, "nome": run["name"], "definizione": run["criterion"],
                    "classificato_su": analytics.describe_scope(FilterSpec(**run["scope"])),
                }
                for code, run in runs.items()
            ],
        }
        return catalog, {"runs": runs, "profiles": profiles}

    def _spec(self, plan: dict, catalog: dict, known: dict) -> AnalysisSpec:
        """Nothing the model wrote is used unless it exists in the catalogue."""
        unknown = [party for party in plan["parties"] if party not in catalog["parties"]]
        unknown += [topic for topic in plan["topics"] if topic not in catalog["topics"]]
        unknown += [name for name in plan["profiles"] if name not in known["profiles"]]
        if unknown:
            raise ValueError("Valori non presenti nel catalogo: " + ", ".join(unknown))
        run_id = None
        if plan["metric"] == "label_share":
            if plan["criterion"] not in known["runs"]:
                raise ValueError("Il criterio richiesto non esiste nel Laboratorio")
            run_id = known["runs"][plan["criterion"]]["id"]
        return AnalysisSpec(
            metric=plan["metric"],
            group_by=plan["group_by"],
            split_by=None if plan["split_by"] == "none" else plan["split_by"],
            run_id=run_id,
            filters=FilterSpec(
                q=plan["text"].strip() or None,
                party=plan["parties"],
                profile=[known["profiles"][name] for name in plan["profiles"]],
                topic=plan["topics"],
                date_from=plan["date_from"] or None,
                date_to=plan["date_to"] or None,
            ),
        )

    def _comment(self, question: str, interpretation: str, result: dict) -> tuple[str | None, str | None, float]:
        """(comment, reason it is missing, cost)."""
        lines = table_of(result)
        if not lines:
            return None, "Nessun dato da commentare.", 0.0
        if len(result["cells"]) > MAX_COMMENT_CELLS:
            return None, "Troppi punti per un commento affidabile: guarda il grafico o restringi la domanda.", 0.0
        payload = json.dumps(
            {
                "domanda": question, "analisi": interpretation, "misura": result["chart"]["y"]["title"],
                "denominatore": result["denominator"], "dati": lines, "avvisi": result["meta"]["warnings"],
            },
            ensure_ascii=False,
        )
        try:
            return self._written(prompt.COMMENT_INSTRUCTIONS, payload, 400, "none")
        except AnalystRefused as exc:
            return None, str(exc), 0.0

    def _written(self, instructions: str, payload: str, limit: int, effort: str, quotes: list[str] | None = None):
        """A text by the model, kept only if its numbers and quotations are in what it was given."""
        try:
            data, cost = self._call(instructions, payload, "commento", prompt.COMMENT_SCHEMA, limit, effort)
        except AnalystRefused:
            raise
        except (AnalystUnavailable, BudgetExceeded) as exc:
            return None, str(exc), 0.0
        comment = str((data or {}).get("comment", "")).strip()
        if not comment:
            return None, "Il modello non ha prodotto un commento.", cost
        if not numbers(comment) <= numbers(payload):
            return None, "Commento scartato: conteneva numeri che non sono nei dati.", cost
        if quotes is not None:
            cited = ["".join(groups) for groups in QUOTED.findall(comment)]
            # Single words may be quoted freely; longer quotations must come from a post.
            if any(len(c.split()) > 3 and not any(verbatim(c, quote) for quote in quotes) for c in cited):
                return None, "Commento scartato: citava parole che non sono nei post.", cost
        return comment, None, cost

    def _read(self, engine: CorpusEngine, spec: AnalysisSpec, subject: str, target: str) -> tuple[dict | None, dict, float]:
        """(reading, selection, cost): every request is reserved before the first one is sent."""
        selection = reading.select(engine, spec.filters, spec.group_by)
        chunks = reading.batches(selection)
        if not chunks:
            return None, selection, 0.0
        instructions = reading.instructions(subject, target)
        jobs = [
            (reading.payload(chunk), reading.REASONING_TOKENS + reading.OUTPUT_TOKENS_PER_POST * len(chunk))
            for chunk in chunks
        ]
        entries: list[str] = []
        try:
            for payload, limit in jobs:
                entries.append(self._reserve(instructions, payload, limit))
        except BudgetExceeded:
            for entry in entries:
                self.ledger.settle(entry, "failed")
            raise
        with ThreadPoolExecutor(PARALLEL_READS) as pool:
            outcomes = list(
                pool.map(
                    lambda job: self._send(instructions, job[0], "lettura", reading.SCHEMA, job[1], "low"), jobs
                )
            )
        verdicts: dict[str, dict] = {}
        errors: list[AnalystUnavailable] = []
        cost = 0.0
        for entry, chunk, outcome in zip(entries, chunks, outcomes):
            try:
                data, spent = self._settle(entry, outcome)
            except AnalystUnavailable as exc:
                errors.append(exc)
                continue
            cost += spent
            verdicts.update(reading.parse(data, chunk))
        if not verdicts:
            raise errors[0] if errors else AnalystUnavailable("Il modello non ha restituito annotazioni utilizzabili.")
        return reading.summarise(selection, verdicts, subject, target), selection, cost

    def ask(
        self, engine: CorpusEngine, question: str, previous: AnalysisSpec | None = None,
        history: list[str] | None = None,
    ) -> dict:
        if self.client is None:
            raise AnalystUnavailable("Chiave OpenAI non configurata: l'analista non è disponibile.")
        catalog, known = self._catalog(engine)
        context = None
        if previous is not None:
            codes = {run["id"]: code for code, run in known["runs"].items()}
            names = {profile_id: name for name, profile_id in known["profiles"].items()}
            context = previous.model_dump(mode="json", exclude_none=True)
            context["filters"]["profile"] = [names.get(i, i) for i in previous.filters.profile]
            context["criterion"] = codes.get(context.pop("run_id", None), "")
        payload = json.dumps(
            {
                "catalogo": catalog, "domande_precedenti": history or [], "analisi_precedente": context,
                "domanda": question,
            },
            ensure_ascii=False,
        )
        plan, cost = self._call(prompt.PLAN_INSTRUCTIONS, payload, "piano", prompt.PLAN_SCHEMA, 2000, "low")

        answer = {
            "question": question, "answerable": False, "message": "", "interpretation": "", "caveat": "",
            "spec": None, "reading": None, "comment": None, "comment_missing": None,
        }
        try:
            if plan is None:
                raise ValueError("risposta incompleta del modello")
            if not plan["answerable"]:
                answer["message"] = plan["reply"] or "Non posso rispondere con le analisi disponibili."
            elif plan["mode"] == "read":
                cost += self._answer_by_reading(engine, question, history or [], plan, catalog, known, answer)
            else:
                spec = self._spec(plan, catalog, known)
                labels = self.lab.label_set(spec.run_id) if spec.run_id else None
                result = analytics.compute(engine, spec, labels)
                answer["answerable"], answer["spec"] = True, spec
                answer["interpretation"] = describe(
                    spec, result["title"], plan["profiles"],
                    (labels.selection_name or analytics.describe_scope(labels.scope)) if labels else "",
                )
                answer["caveat"] = limit_of(spec)
                if not result["meta"]["population"]:
                    answer["message"] = "Nessun post corrisponde a questa richiesta."
                else:
                    answer["comment"], answer["comment_missing"], extra = self._comment(
                        question, answer["interpretation"], result
                    )
                    cost += extra
        except (ValueError, ValidationError, KeyError) as exc:
            reason = exc.errors()[0]["msg"] if isinstance(exc, ValidationError) else str(exc)
            answer["message"] = f"Non sono riuscito a tradurre la domanda in un'analisi valida ({reason}). Riformulala."
        return {**answer, "cost_usd": cost, **self.status()}

    def _answer_by_reading(self, engine, question, history, plan, catalog, known, answer: dict) -> float:
        spec = self._spec(
            {
                **plan,
                "metric": "match_share" if plan["text"].strip() or plan["topics"] else "posts",
                "group_by": "profile" if plan["group_by"] == "profile" else "party",
                "split_by": "none",
            },
            catalog, known,
        )
        subject = plan["subject"].strip() or "il contenuto dei post"
        target = plan["target"].strip() or subject
        result, selection, cost = self._read(engine, spec, subject, target)
        answer["spec"] = spec
        if result is None:
            answer["message"] = "Nessun post corrisponde a questa richiesta."
            return cost
        answer["answerable"], answer["reading"] = True, result
        answer["interpretation"] = describe_reading(spec, plan["profiles"], selection)
        answer["caveat"] = READING_LIMIT
        material = reading.digest(result)
        quotes = [item["quote"] for item in [*result["flagged"], *result["examples"]]]
        without_quotes = {k: v for k, v in material.items() if k not in ("segnalazioni", "citazioni_di_esempio")}
        extra = 0.0
        # Offensive quotations can trip the provider's filter: then the summary is written from the counts alone.
        for data, allowed in ((material, quotes), (without_quotes, [])):
            payload = json.dumps(
                {"domande_precedenti": history, "domanda": question, "lettura": data}, ensure_ascii=False
            )
            try:
                answer["comment"], answer["comment_missing"], extra = self._written(
                    prompt.READING_INSTRUCTIONS, payload, 8000, "low", allowed
                )
                break
            except AnalystRefused as exc:
                answer["comment_missing"] = f"Sintesi non disponibile: {exc}"
        return cost + extra