"""Physical description of both source repositories, read from file manifests and Parquet footers."""

from datetime import datetime

from observatory.corpus.engine import CorpusEngine
from observatory.corpus.sources import CorpusSource, table_urls

# Columns materialised locally (in memory). Every other column stays remote.
LOADED_COLUMNS = {
    "profiles": ["_id", "nome", "instagram", "x", "partito", "descriptions", "url_name", "instagram_posts_count"],
    "posts": ["_id", "uri", "author", "datetime", "caption", "topics", "sentiment_*", "hate_speech_*",
              "comments_ids_count"],
    "comments": ["post_info__id", "datetime", "post_info_datetime", "likes", "sentiment_*", "hate_speech_*"],
}
ON_DEMAND = {"post_keyphrases": "lettura puntuale nell'anteprima di un post"}
# Comment tables hold third-party data; embedding samples would transfer large vector columns.
SAMPLE_TABLES = {"profiles", "posts", "post_keyphrases", "post_sentiment_saliency", "post_hate_speech_saliency"}
SAMPLE_ROWS = 8


def _describe_source(engine: CorpusEngine, source: CorpusSource, role: str) -> dict:
    cursor = engine.cursor()
    files = source.files()
    engine.prepare_remote(cursor, [f.url for f in files])
    tables = []
    for name in sorted({f.table for f in files}):
        urls = table_urls(source, name)
        rows = cursor.execute("SELECT sum(num_rows)::BIGINT FROM parquet_file_metadata(?)", [urls]).fetchone()[0]
        schema = cursor.execute("DESCRIBE SELECT * FROM read_parquet(?)", [urls[:1]]).fetchall()
        core = role == "core"
        tables.append(
            {
                "name": name,
                "files": len(urls),
                "bytes": sum(f.size for f in files if f.table == name),
                "rows": rows,
                "columns": [{"name": column[0], "type": column[1]} for column in schema],
                "loaded_columns": LOADED_COLUMNS.get(name, []) if core else [],
                "access": "memoria" if core and name in LOADED_COLUMNS else
                          ("su richiesta" if core and name in ON_DEMAND else "solo remoto"),
                "sample_available": core and name in SAMPLE_TABLES,
            }
        )
    return {"role": role, "repo": source.repo, "revision": source.revision, "tables": tables}


def describe(engine: CorpusEngine) -> dict:
    if engine.dataset_cache is None:
        engine.dataset_cache = {
            "repositories": [
                _describe_source(engine, engine.core, "core"),
                _describe_source(engine, engine.embeddings, "embeddings"),
            ]
        }
    return engine.dataset_cache


def sample(engine: CorpusEngine, table: str) -> dict:
    if table not in SAMPLE_TABLES:
        raise PermissionError("Campione non disponibile per questa tabella")
    cursor = engine.cursor()
    urls = table_urls(engine.core, table)
    engine.prepare_remote(cursor, urls)
    result = cursor.execute(f"SELECT * FROM read_parquet(?) LIMIT {SAMPLE_ROWS}", [urls[:1]])
    columns = [column[0] for column in result.description]
    rows = [
        [value.isoformat() if isinstance(value, datetime) else value for value in row]
        for row in result.fetchall()
    ]
    return {"table": table, "columns": columns, "rows": rows, "snapshot": engine.core.revision}
