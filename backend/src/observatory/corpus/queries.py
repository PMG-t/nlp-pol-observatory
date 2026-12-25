"""Deterministic analyses over the canonical projections. All numbers come from SQL."""

from datetime import date

from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.corpus.projections import HATE_LABELS, SENTIMENT_LABELS
from observatory.corpus.sources import table_urls
from observatory.corpus.text import parse_query, segments

UNIT = "post attribuito a un profilo (deduplicato per shortcode e autore)"
SMALL_SAMPLE = 30
MIN_COMMENTS_FOR_DISTRIBUTION = 10
PILOT_YEAR = 2025


def _rows(cursor, sql: str, params: list | None = None) -> list[dict]:
    result = cursor.execute(sql, params or [])
    names = [column[0] for column in result.description]
    return [dict(zip(names, row)) for row in result.fetchall()]


def _one(cursor, sql: str, params: list | None = None) -> dict:
    return _rows(cursor, sql, params)[0]


def _meta(engine: CorpusEngine, cursor, spec: FilterSpec, population: int) -> dict:
    coverage = _one(
        cursor,
        "SELECT count(*) AS posts, count(*) FILTER (year(published_at) = ?) AS pilot FROM posts",
        [PILOT_YEAR],
    )
    warnings = []
    outside_pilot = (spec.date_from is None or spec.date_from.year < PILOT_YEAR) and (
        spec.date_to is None or spec.date_to.year >= PILOT_YEAR
    )
    if coverage["posts"] and outside_pilot:
        share = round(100 * coverage["pilot"] / coverage["posts"])
        warnings.append(
            f"Il {share}% dei post del corpus è del {PILOT_YEAR}: l'andamento negli anni riflette "
            "soprattutto la raccolta, non l'attività politica."
        )
    if 0 < population < SMALL_SAMPLE:
        warnings.append(f"Selezione piccola (n = {population}): evitare generalizzazioni.")
    return {
        "snapshot": engine.core.revision,
        "unit": UNIT,
        "population": population,
        "corpus_population": coverage["posts"],
        "filtered": spec.is_filtered(),
        "warnings": warnings,
    }


selection_meta = _meta


def _month_range(first: date, last: date) -> list[date]:
    months, year, month = [], first.year, first.month
    while (year, month) <= (last.year, last.month):
        months.append(date(year, month, 1))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def _timeline(cursor, where: str, params: list) -> list[dict]:
    rows = _rows(
        cursor,
        f"SELECT date_trunc('month', p.published_at)::DATE AS month, count(*) AS posts "
        f"FROM posts p WHERE {where} GROUP BY 1 ORDER BY 1",
        params,
    )
    if not rows:
        return []
    counts = {row["month"]: row["posts"] for row in rows}
    return [{"month": m, "posts": counts.get(m, 0)} for m in _month_range(rows[0]["month"], rows[-1]["month"])]


def _topics(cursor, where: str, params: list, population: int) -> list[dict]:
    rows = _rows(
        cursor,
        f"SELECT topic, count(*) AS posts FROM (SELECT unnest(p.topics) AS topic FROM posts p WHERE {where}) "
        "GROUP BY topic ORDER BY posts DESC, topic",
        params,
    )
    for row in rows:
        row["share"] = row["posts"] / population if population else None
    return rows


def _reactions(engine: CorpusEngine, cursor, where: str, params: list) -> dict | None:
    if not engine.is_ready("comments"):
        return None
    sums = ", ".join(
        [f"coalesce(sum(s.sentiment_{label}), 0)::BIGINT AS sentiment_{label}" for label in SENTIMENT_LABELS]
        + [f"coalesce(sum(s.hate_{label}), 0)::BIGINT AS hate_{label}" for label in HATE_LABELS]
    )
    row = _one(
        cursor,
        f"""
        SELECT count(*) AS posts, count(s.post_id) AS posts_with_comments,
               coalesce(sum(s.comments), 0)::BIGINT AS comments,
               coalesce(sum(s.likes_known), 0)::BIGINT AS likes_known,
               sum(s.likes_sum)::BIGINT AS likes_sum, {sums}
        FROM posts p LEFT JOIN comment_stats s ON s.post_id = p.id
        WHERE {where}
        """,
        params,
    )
    suppressed = row["comments"] < MIN_COMMENTS_FOR_DISTRIBUTION
    return {
        "posts_with_comments": row["posts_with_comments"],
        "comments": row["comments"],
        "likes_known": row["likes_known"],
        "likes_sum": row["likes_sum"],
        "suppressed": suppressed,
        "sentiment": None if suppressed else {l: row[f"sentiment_{l}"] for l in SENTIMENT_LABELS},
        "hate": None if suppressed else {l: row[f"hate_{l}"] for l in HATE_LABELS},
    }


def overview(engine: CorpusEngine, spec: FilterSpec) -> dict:
    cursor = engine.cursor()
    where, params = compile_filter(spec)
    totals = _one(
        cursor,
        f"""
        SELECT count(*) AS posts, count(DISTINCT p.shortcode) AS contents,
               count(DISTINCT p.profile_id) AS active_profiles, count(DISTINCT p.party) AS parties,
               min(p.published_at) AS first_post, max(p.published_at) AS last_post
        FROM posts p WHERE {where}
        """,
        params,
    )
    totals["profiles_registered"] = _one(cursor, "SELECT count(*) AS n FROM profiles")["n"]
    population = totals["posts"]
    parties = _rows(
        cursor,
        f"""
        SELECT p.party, count(*) AS posts, count(DISTINCT p.profile_id) AS active_profiles
        FROM posts p WHERE {where} GROUP BY p.party ORDER BY posts DESC, p.party
        """,
        params,
    )
    for row in parties:
        row["share"] = row["posts"] / population if population else None
        row["posts_per_profile"] = row["posts"] / row["active_profiles"] if row["active_profiles"] else None
    return {
        "meta": _meta(engine, cursor, spec, population),
        "totals": totals,
        "timeline": _timeline(cursor, where, params),
        "parties": parties,
        "topics": _topics(cursor, where, params, population),
        "sentiment": _rows(
            cursor,
            f"SELECT p.sentiment AS label, count(*) AS posts FROM posts p WHERE {where} GROUP BY 1 ORDER BY 1",
            params,
        ),
        "top_profiles": _rows(
            cursor,
            f"""
            SELECT pr.id AS profile_id, pr.name, pr.party, count(*) AS posts
            FROM posts p JOIN profiles pr ON pr.id = p.profile_id
            WHERE {where} GROUP BY ALL ORDER BY posts DESC, pr.name LIMIT 10
            """,
            params,
        ),
        "reactions": _reactions(engine, cursor, where, params),
    }


def facets(engine: CorpusEngine) -> dict:
    cursor = engine.cursor()
    return {
        "parties": _rows(
            cursor,
            """
            SELECT pr.party, count(DISTINCT pr.id) AS profiles, count(p.id) AS posts
            FROM profiles pr LEFT JOIN posts p ON p.profile_id = pr.id
            GROUP BY pr.party ORDER BY posts DESC, pr.party
            """,
        ),
        "topics": _rows(
            cursor,
            "SELECT topic, count(*) AS posts FROM (SELECT unnest(topics) AS topic FROM posts) "
            "GROUP BY topic ORDER BY posts DESC",
        ),
        **_one(cursor, "SELECT min(published_at) AS first_post, max(published_at) AS last_post, "
                       "count(*) AS posts FROM posts"),
    }


_SORTS = {
    "recent": "p.published_at DESC, p.id",
    "oldest": "p.published_at ASC, p.id",
    "comments": "p.source_comment_count DESC NULLS LAST, p.published_at DESC, p.id",
}


def _post_items(cursor, where: str, params: list, order: str, limit: int, offset: int, terms) -> list[dict]:
    rows = _rows(
        cursor,
        f"""
        SELECT p.id, p.profile_id, coalesce(pr.name, p.author) AS name, p.author AS handle, p.party,
               p.published_at, p.caption, p.topics, p.sentiment, p.source_comment_count AS comments,
               p.uri, p.collaboration, p.observations
        FROM posts p LEFT JOIN profiles pr ON pr.id = p.profile_id
        WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    )
    for row in rows:
        row["snippet"] = segments(row.pop("caption"), terms)
    return rows


def posts_by_id(engine: CorpusEngine, ids: list[str]) -> list[dict]:
    """List items for the given posts, in the given order."""
    if not ids:
        return []
    items = _post_items(engine.cursor(), "list_contains(?::VARCHAR[], p.id)", [ids], "p.id", len(ids), 0, [])
    position = {post_id: index for index, post_id in enumerate(ids)}
    return sorted(items, key=lambda item: position[item["id"]])


def search_posts(engine: CorpusEngine, spec: FilterSpec, sort: str, page: int, size: int) -> dict:
    cursor = engine.cursor()
    where, params = compile_filter(spec)
    total = _one(cursor, f"SELECT count(*) AS n FROM posts p WHERE {where}", params)["n"]
    return {
        "meta": _meta(engine, cursor, spec, total),
        "total": total,
        "page": page,
        "size": size,
        "items": _post_items(cursor, where, params, _SORTS[sort], size, (page - 1) * size, spec.terms()),
    }


def _keyphrases(engine: CorpusEngine, cursor, post_id: str) -> list[dict] | None:
    if post_id not in engine.keyphrase_cache:
        try:
            urls = table_urls(engine.core, "post_keyphrases")
            engine.prepare_remote(cursor, urls)
            engine.keyphrase_cache[post_id] = _rows(
                cursor,
                "SELECT keyphrases_keyphrase AS keyphrase, keyphrases_score AS score "
                "FROM read_parquet(?) WHERE post__id = ? ORDER BY score DESC, keyphrases_rank LIMIT 12",
                [urls, post_id],
            )
        except Exception:  # optional enrichment: the preview stays usable and reports it as unavailable
            return None
    return engine.keyphrase_cache[post_id]


def post_detail(engine: CorpusEngine, post_id: str, q: str | None) -> dict | None:
    cursor = engine.cursor()
    rows = _rows(
        cursor,
        """
        SELECT p.*, coalesce(pr.name, p.author) AS name, pr.roles
        FROM posts p LEFT JOIN profiles pr ON pr.id = p.profile_id
        WHERE p.id = ? OR list_contains(p.observation_ids, ?) LIMIT 1
        """,
        [post_id, post_id],
    )
    if not rows:
        return None
    row = rows[0]
    collaborators = _rows(
        cursor,
        "SELECT p.id, coalesce(pr.name, p.author) AS name FROM posts p "
        "LEFT JOIN profiles pr ON pr.id = p.profile_id WHERE p.shortcode = ? AND p.id <> ?",
        [row["shortcode"], row["id"]],
    )
    reactions = _reactions(engine, cursor, "p.id = ?", [row["id"]])
    return {
        "id": row["id"],
        "shortcode": row["shortcode"],
        "uri": row["uri"],
        "profile_id": row["profile_id"],
        "name": row["name"],
        "handle": row["author"],
        "party": row["party"],
        "roles": row["roles"] or [],
        "published_at": row["published_at"],
        "caption": segments(row["caption"], parse_query(q), width=None),
        "topics": row["topics"],
        "sentiment": {l: row[f"sentiment_{l}"] for l in SENTIMENT_LABELS},
        "hate": {l: row[f"hate_speech_{l}"] for l in HATE_LABELS},
        "source_comment_count": row["source_comment_count"],
        "observations": row["observations"],
        "caption_variants": row["caption_variants"],
        "collaborators": collaborators,
        "reactions": reactions,
        "keyphrases": _keyphrases(engine, cursor, row["id"]),
        "snapshot": engine.core.revision,
    }


def list_profiles(engine: CorpusEngine, date_from: date | None, date_to: date | None) -> dict:
    cursor = engine.cursor()
    spec = FilterSpec(date_from=date_from, date_to=date_to)
    where, params = compile_filter(spec)
    comments = "sum(s.comments)::BIGINT" if engine.is_ready("comments") else "NULL::BIGINT"
    join = "LEFT JOIN comment_stats s ON s.post_id = p.id" if engine.is_ready("comments") else ""
    items = _rows(
        cursor,
        f"""
        WITH stats AS (
            SELECT p.profile_id, count(*) AS posts, max(p.published_at) AS last_post, {comments} AS comments
            FROM posts p {join} WHERE {where} GROUP BY p.profile_id
        )
        SELECT pr.id, pr.name, pr.handle, pr.party, pr.roles,
               coalesce(stats.posts, 0) AS posts, stats.last_post, stats.comments
        FROM profiles pr LEFT JOIN stats ON stats.profile_id = pr.id
        ORDER BY posts DESC, pr.name
        """,
        params,
    )
    return {"meta": _meta(engine, cursor, spec, sum(i["posts"] for i in items)), "items": items}


def profile_detail(engine: CorpusEngine, profile_id: str, date_from: date | None, date_to: date | None) -> dict | None:
    cursor = engine.cursor()
    profiles = _rows(cursor, "SELECT * FROM profiles WHERE id = ?", [profile_id])
    if not profiles:
        return None
    spec = FilterSpec(profile=[profile_id], date_from=date_from, date_to=date_to)
    where, params = compile_filter(spec)
    baseline_where, baseline_params = compile_filter(FilterSpec(date_from=date_from, date_to=date_to))
    stats = _one(
        cursor,
        f"SELECT count(*) AS posts, min(p.published_at) AS first_post, max(p.published_at) AS last_post "
        f"FROM posts p WHERE {where}",
        params,
    )
    baseline_total = _one(cursor, f"SELECT count(*) AS n FROM posts p WHERE {baseline_where}", baseline_params)["n"]
    baseline = {t["topic"]: t["share"] for t in _topics(cursor, baseline_where, baseline_params, baseline_total)}
    topics = _topics(cursor, where, params, stats["posts"])
    for topic in topics:
        topic["corpus_share"] = baseline.get(topic["topic"])
    return {
        "meta": _meta(engine, cursor, spec, stats["posts"]),
        "profile": profiles[0],
        "stats": stats,
        "timeline": _timeline(cursor, where, params),
        "topics": topics,
        "reactions": _reactions(engine, cursor, where, params),
        "most_commented": _post_items(cursor, where, params, _SORTS["comments"], 5, 0, []),
        "recent": _post_items(cursor, where, params, _SORTS["recent"], 5, 0, []),
    }


def compare(engine: CorpusEngine, spec: FilterSpec, measure: str, terms: list[str]) -> dict:
    """Share of each party's posts carrying a legacy topic or matching a lexical criterion."""
    cursor = engine.cursor()
    where, params = compile_filter(spec)
    groups = _rows(
        cursor,
        f"""
        SELECT p.party AS group, count(*) AS posts, count(DISTINCT p.profile_id) AS active_profiles
        FROM posts p WHERE {where} GROUP BY 1 ORDER BY posts DESC, 1
        """,
        params,
    )
    population = sum(g["posts"] for g in groups)

    if measure == "topics":
        columns = [t["topic"] for t in _topics(cursor, where, params, population)[:10]]
        matches = [("list_contains(p.topics, ?)", [topic]) for topic in columns]
    else:
        columns, matches = [], []
        for label in terms:
            parsed = parse_query(label)
            if not parsed:
                continue
            columns.append(label.strip())
            clause = " AND ".join(
                f"{'NOT ' if t.negated else ''}regexp_matches(p.search_text, ?)" for t in parsed
            )
            matches.append((f"({clause})", [t.pattern for t in parsed]))

    cells, baseline, timeline = [], [], []
    for index, (clause, clause_params) in enumerate(matches):
        counts = {
            row["group"]: row["n"]
            for row in _rows(
                cursor,
                f"SELECT p.party AS group, count(*) FILTER ({clause}) AS n FROM posts p WHERE {where} GROUP BY 1",
                [*clause_params, *params],
            )
        }
        for group in groups:
            count = counts.get(group["group"], 0)
            cells.append({"group": group["group"], "column": index, "count": count, "share": count / group["posts"]})
        total = sum(counts.values())
        baseline.append({"column": index, "count": total, "share": total / population if population else None})
        if measure == "terms":
            timeline.extend(
                {**row, "column": index}
                for row in _rows(
                    cursor,
                    f"""
                    SELECT date_trunc('month', p.published_at)::DATE AS month, p.party AS group,
                           count(*) AS posts, count(*) FILTER ({clause}) AS count
                    FROM posts p WHERE {where} GROUP BY 1, 2 ORDER BY 1, 2
                    """,
                    [*clause_params, *params],
                )
            )
    for group in groups:
        group["small_sample"] = group["posts"] < SMALL_SAMPLE
    return {
        "meta": _meta(engine, cursor, spec, population),
        "measure": measure,
        "columns": columns,
        "groups": groups,
        "cells": cells,
        "baseline": baseline,
        "timeline": timeline,
    }


def suggest(engine: CorpusEngine, query: str) -> dict:
    cursor = engine.cursor()
    needle = query.strip()
    return {
        "profiles": _rows(
            cursor,
            """
            SELECT id, name, handle, party FROM profiles
            WHERE contains(strip_accents(lower(name)), strip_accents(lower(?)))
               OR contains(lower(handle), lower(?))
            ORDER BY name LIMIT 8
            """,
            [needle, needle.lstrip("@")],
        ),
        "parties": [
            row["party"]
            for row in _rows(
                cursor,
                "SELECT DISTINCT party FROM profiles "
                "WHERE contains(strip_accents(lower(party)), strip_accents(lower(?))) ORDER BY 1 LIMIT 5",
                [needle],
            )
        ],
    }
