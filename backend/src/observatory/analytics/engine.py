"""Compiles an AnalysisSpec to SQL on the canonical posts and describes the resulting chart."""

from dataclasses import dataclass
from datetime import date

import pyarrow as pa

from observatory.analytics.spec import TIME_DIMENSIONS, AnalysisSpec, Selection
from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.corpus.text import readable

MISSING = "Non indicato"
TITLES = {"month": "Mese", "year": "Anno", "party": "Partito", "profile": "Profilo", "topic": "Tema (legacy)", "sentiment": "Tono (legacy)", "hate_label": "Discorso d’odio (legacy)"}
# Largest categories kept, so that a chart stays readable; the rest is declared in a warning.
GROUP_LIMITS = {"party": 20, "profile": 20, "topic": 15}
SERIES_LIMITS = {"line": 6, "heatmap": 12}
EXPRESSIONS = {
    "month": "strftime(p.published_at, '%Y-%m-01')",
    "year": "CAST(year(p.published_at) AS VARCHAR)",
    "party": f"coalesce(p.party, '{MISSING}')",
    "profile": "p.profile_id",
    "topic": "unnest(list_distinct(p.topics))",
    "sentiment": f"coalesce(p.sentiment, '{MISSING}')",
    "hate_label": f"coalesce(p.hate_label, '{MISSING}')",
}


@dataclass
class LabelSet:
    """Labels of one lab run over its whole scope."""

    name: str
    version: int
    scope: FilterSpec
    snapshot: str
    posts: int
    labels: dict[str, str]
    selection_name: str | None = None


def _selection_where(where: str, params: list, selection: list[Selection]) -> tuple[str, list]:
    clauses, values = [where], list(params)
    for item in selection:
        clauses.append("list_contains(p.topics, ?)" if item.dimension == "topic" else f"{EXPRESSIONS[item.dimension]} = ?")
        values.append(item.key)
    return " AND ".join(f"({clause})" for clause in clauses), values


def _source(engine: CorpusEngine, spec: AnalysisSpec, labels: LabelSet | None):
    """Cursor, FROM, WHERE and parameters of the posts the analysis is about (its denominator)."""
    cursor = engine.cursor()
    filters = spec.filters
    if spec.metric == "match_share":
        # The words and topics define the numerator, not the population.
        filters = filters.model_copy(update={"q": None, "topic": []})
    where, params = compile_filter(filters)
    source = "posts p"
    where, params = _selection_where(where, params, spec.within)
    if spec.run_id:
        if labels is None:
            raise ValueError("Etichette del criterio non disponibili")
        if labels.snapshot != engine.core.revision:
            raise ValueError("Il corpus è cambiato dopo la classificazione: ripeti l'esecuzione")
        cursor.register(
            "lab_labels",
            pa.table(
                {"post_id": list(labels.labels), "label": list(labels.labels.values())},
                schema=pa.schema([("post_id", pa.string()), ("label", pa.string())]),
            ),
        )
        source = "posts p JOIN lab_labels l ON l.post_id = p.id"
        if spec.matched_only:
            where += " AND l.label = 'si'"
    return cursor, source, where, params


def _numerator(spec: AnalysisSpec) -> tuple[str, list]:
    """SQL condition of the posts a share counts."""
    if spec.metric == "label_share":
        return "l.label = 'si'", []
    if spec.metric == "match_share":
        return compile_filter(FilterSpec(q=spec.filters.q, topic=spec.filters.topic))
    return "false", []


def describe_scope(scope: FilterSpec) -> str:
    parts = []
    if scope.party:
        parts.append("partiti " + ", ".join(scope.party))
    if scope.date_from or scope.date_to:
        start = scope.date_from.strftime("%d/%m/%Y") if scope.date_from else "inizio"
        end = scope.date_to.strftime("%d/%m/%Y") if scope.date_to else "fine"
        parts.append(f"periodo {start} – {end}")
    if scope.is_filtered() and not parts:
        parts.append("i filtri scelti")
    return " e ".join(parts) or "tutti i post con testo"


def _time_keys(dimension: str, keys: list[str]) -> list[str]:
    if dimension == "year":
        return [str(year) for year in range(int(min(keys)), int(max(keys)) + 1)]
    first, last = date.fromisoformat(min(keys)), date.fromisoformat(max(keys))
    return [month.isoformat() for month in queries._month_range(first, last)]


def _categories(engine: CorpusEngine, dimension: str, totals: dict[str, int], limit: int | None):
    """Axis values in display order, and how many were left out."""
    if not totals:
        return [], 0
    if dimension in TIME_DIMENSIONS:
        keys, dropped = _time_keys(dimension, list(totals)), 0
    else:
        keys = sorted(totals, key=lambda key: (-totals[key], key))
        dropped = max(len(keys) - limit, 0) if limit else 0
        keys = keys[:limit]
    names = {
        "sentiment": {"positive": "Positivo", "neutral": "Neutro", "negative": "Negativo"},
        "hate_label": {"acceptable": "Accettabile", "inappropriate": "Inappropriato", "offensive": "Offensivo", "violent": "Violento"},
    }.get(dimension, {})
    if dimension == "profile":
        names = dict(engine.cursor().execute("SELECT id, name FROM profiles").fetchall())
    return [{"key": key, "label": names.get(key, key), "posts": totals.get(key, 0)} for key in keys], dropped


def compute(engine: CorpusEngine, spec: AnalysisSpec, labels: LabelSet | None = None) -> dict:
    cursor, source, where, params = _source(engine, spec, labels)
    # A time dimension always goes on the horizontal axis.
    dimensions = [spec.group_by] + ([spec.split_by] if spec.split_by else [])
    dimensions.sort(key=lambda dimension: dimension not in TIME_DIMENSIONS)
    x, series = dimensions[0], dimensions[1] if len(dimensions) > 1 else None

    match, match_params = _numerator(spec)
    columns = f"{EXPRESSIONS[x]} AS x, " + (f"{EXPRESSIONS[series]}" if series else "NULL") + " AS s"
    rows = cursor.execute(
        f"""
        SELECT x, s, count(*) AS posts, coalesce(sum(comments), 0)::BIGINT AS comments,
               count(*) FILTER (matched) AS positive
        FROM (SELECT {columns}, coalesce(p.source_comment_count, 0) AS comments, ({match}) AS matched
              FROM {source} WHERE {where}) AS base
        GROUP BY x, s
        """,
        [*match_params, *params],
    ).fetchall()
    population = cursor.execute(f"SELECT count(*) FROM {source} WHERE {where}", params).fetchone()[0]

    warnings = []
    undated = sum(row[2] for row in rows if row[0] is None or (series and row[1] is None))
    rows = [row for row in rows if row[0] is not None and (not series or row[1] is not None)]
    if undated:
        warnings.append(f"{undated} post senza il dato richiesto non compaiono nel grafico.")

    x_totals: dict[str, int] = {}
    series_totals: dict[str, int] = {}
    for x_key, s_key, posts, _, _ in rows:
        x_totals[x_key] = x_totals.get(x_key, 0) + posts
        if series:
            series_totals[s_key] = series_totals.get(s_key, 0) + posts

    kind = "heatmap" if series and x not in TIME_DIMENSIONS else "line" if series else "bar"
    x_values, x_dropped = _categories(engine, x, x_totals, GROUP_LIMITS.get(x))
    series_values, series_dropped = (
        _categories(engine, series, series_totals, SERIES_LIMITS[kind]) if series else ([], 0)
    )
    if x_dropped:
        warnings.append(f"Mostrati i primi {len(x_values)} per numero di post ({x_dropped} esclusi dal grafico).")
    if series_dropped:
        warnings.append(f"Mostrate le {len(series_values)} serie con più post ({series_dropped} escluse).")

    found = {(row[0], row[1]): row for row in rows}
    cells = []
    for x_value in x_values:
        for series_value in series_values or [{"key": None}]:
            row = found.get((x_value["key"], series_value["key"]))
            posts, comments, positive = (row[2], row[3], row[4]) if row else (0, 0, 0)
            total = None
            if spec.metric == "posts":
                value, count = posts, posts
            elif spec.metric == "comments":
                value, count = comments, comments
            else:
                value, count, total = (positive / posts if posts else None), positive, posts
            cells.append(
                {
                    "x": x_value["key"], "series": series_value["key"], "value": value, "count": count,
                    "total": total, "small": total is not None and 0 < total < queries.SMALL_SAMPLE,
                }
            )

    measure, denominator = "Numero di post", "post che soddisfano i filtri"
    if spec.metric == "comments":
        measure = "Commenti dichiarati"
        warnings.append("Commenti dichiarati dalla sorgente: misurano il volume, non il consenso.")
    elif spec.metric == "match_share":
        wanted = []
        if spec.filters.q:
            wanted.append(f"il testo «{readable(spec.filters.q)}»")
        if spec.filters.topic:
            wanted.append("i temi legacy " + ", ".join(spec.filters.topic))
        measure = "Quota di post con " + " e ".join(wanted)
        denominator = "tutti i post del gruppo nel perimetro"
        warnings.append("La quota misura le parole o i temi scelti, non posizioni o intenzioni.")
    elif spec.metric == "label_share":
        measure = f"Quota di post «{labels.name}» (versione {labels.version})"
        denominator = "post classificati del gruppo, incerti compresi"
        warnings.append("Etichette attribuite da un modello, non validate: risultato esplorativo.")
        warnings.append(f"Il criterio è stato classificato su: {labels.selection_name or describe_scope(labels.scope)}.")
        if len(labels.labels) < labels.posts:
            warnings.append(f"Classificazione incompleta: {len(labels.labels)} post su {labels.posts}.")
    small = sum(cell["small"] for cell in cells)
    if small:
        warnings.append(f"Quote calcolate su meno di {queries.SMALL_SAMPLE} post: {small}. Confronto poco affidabile.")
    if spec.within:
        warnings.append("Perimetro ristretto dalle selezioni grafiche: tutte le condizioni sono applicate insieme.")
    if spec.matched_only:
        warnings.append(f"Solo post classificati «sì» dal criterio {labels.name} v{labels.version}; classificazione esplorativa non validata.")
    if any(d in ("sentiment", "hate_label") for d in dimensions):
        warnings.append("Etichette legacy automatiche non validate: non sono un giudizio sul soggetto politico.")
    if "topic" in dimensions:
        warnings.append("Temi legacy non validati: un post può averne più di uno, quindi le barre non si sommano.")

    meta = queries.selection_meta(engine, engine.cursor(), spec.filters, population)
    meta["warnings"] = warnings + meta["warnings"]
    if spec.within or spec.matched_only:
        meta["filtered"] = True
    title = f"{measure} per " + " e ".join(TITLES[d].split(" (")[0].lower() for d in dimensions)

    def axis(dimension: str, values: list[dict]) -> dict:
        return {"dimension": dimension, "title": TITLES[dimension], "values": values}

    return {
        "spec": spec.persisted(),
        "meta": meta,
        "title": title,
        "denominator": denominator,
        "chart": {
            "kind": kind,
            "x": axis(x, x_values),
            "series": axis(series, series_values) if series else None,
            "y": {"title": measure, "format": "percent" if spec.metric.endswith("_share") else "int"},
        },
        "cells": cells,
    }


def point_posts(
    engine: CorpusEngine, spec: AnalysisSpec, selection: list[Selection], page: int, size: int,
    labels: LabelSet | None = None,
) -> dict:
    """The posts counted by one bar, point or cell (for shares: the positive ones)."""
    cursor, source, where, params = _source(engine, spec, labels)
    condition, values = _selection_where(where, params, selection)
    if spec.metric.endswith("_share"):
        match, match_params = _numerator(spec)
        condition += f" AND ({match})"
        values += match_params
    total = cursor.execute(f"SELECT count(*) FROM {source} WHERE {condition}", values).fetchone()[0]
    order = "p.source_comment_count DESC NULLS LAST" if spec.metric == "comments" else "p.published_at DESC NULLS LAST"
    ids = [
        row[0]
        for row in cursor.execute(
            f"SELECT p.id FROM {source} WHERE {condition} ORDER BY {order}, p.id LIMIT ? OFFSET ?",
            [*values, size, (page - 1) * size],
        ).fetchall()
    ]
    return {"total": total, "page": page, "size": size, "items": queries.posts_by_id(engine, ids)}


def membership(engine: CorpusEngine, spec: AnalysisSpec, labels: LabelSet | None = None) -> dict:
    """Exact set of posts (and labels) behind a saved result."""
    cursor, source, where, params = _source(engine, spec, labels)
    item, item_params = "p.id", []
    if spec.metric.endswith("_share"):
        match, item_params = _numerator(spec)
        item = f"p.id || ':' || CAST(coalesce(({match}), false) AS VARCHAR)"
    count, digest = cursor.execute(
        f"SELECT count(*), sha256(coalesce(string_agg({item}, ',' ORDER BY p.id), '')) FROM {source} WHERE {where}",
        [*item_params, *params],
    ).fetchone()
    return {"count": count, "hash": digest, "completeness": "exact"}


def population_contains(engine: CorpusEngine, spec: AnalysisSpec, post_id: str, labels: LabelSet | None = None) -> bool:
    cursor, source, where, params = _source(engine, spec, labels)
    return bool(cursor.execute(f"SELECT count(*) FROM {source} WHERE ({where}) AND p.id = ?", [*params, post_id]).fetchone()[0])
