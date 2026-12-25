"""In-memory canonical projections built from selected columns of the source tables.

Canonical unit: a post attributed to a profile, identified by (shortcode, author).
Comment usernames and texts are never requested from the source.
"""

import duckdb

SENTIMENT_LABELS = ("positive", "neutral", "negative")
HATE_LABELS = ("acceptable", "inappropriate", "offensive", "violent")

_SCORE_COLUMNS = ", ".join(
    [f"sentiment_{label}" for label in SENTIMENT_LABELS]
    + [f"hate_speech_{label}" for label in HATE_LABELS]
)


def dominant(prefix: str, labels: tuple[str, ...]) -> str:
    """SQL expression for the highest-scoring legacy label."""
    columns = [f"{prefix}_{label}" for label in labels]
    greatest = f"greatest({', '.join(columns)})"
    cases = " ".join(f"WHEN {column} = {greatest} THEN '{label}'" for column, label in zip(columns, labels))
    return f"CASE {cases} END"


def _scalar(cursor: duckdb.DuckDBPyConnection, sql: str) -> int:
    return cursor.execute(sql).fetchone()[0]


def _record(cursor: duckdb.DuckDBPyConnection, sql: str) -> dict:
    result = cursor.execute(sql)
    names = [column[0] for column in result.description]
    return dict(zip(names, result.fetchone()))


def build_profiles(cursor: duckdb.DuckDBPyConnection, urls: list[str]) -> int:
    cursor.execute(
        """
        CREATE OR REPLACE TABLE profiles AS
        SELECT _id AS id, trim(nome) AS name, instagram AS handle, nullif(trim(x), '') AS x_handle,
               coalesce(nullif(trim(partito), ''), 'Non indicato') AS party, descriptions AS roles,
               url_name, instagram_posts_count AS source_posts_count
        FROM read_parquet($urls)
        """,
        {"urls": urls},
    )
    return _scalar(cursor, "SELECT count(*) FROM profiles")


def build_posts(cursor: duckdb.DuckDBPyConnection, urls: list[str]) -> tuple[int, dict]:
    cursor.execute(
        f"""
        CREATE OR REPLACE TABLE raw_posts AS
        SELECT _id, uri, author, datetime, caption, topics, {_SCORE_COLUMNS}, comments_ids_count,
               coalesce(nullif(regexp_extract(uri, '/(?:p|reel|tv)/([A-Za-z0-9_-]+)', 1), ''), _id) AS shortcode
        FROM read_parquet($urls)
        """,
        {"urls": urls},
    )
    cursor.execute(
        f"""
        CREATE OR REPLACE TABLE posts AS
        WITH ranked AS (
            SELECT *,
                row_number() OVER (PARTITION BY shortcode, author
                                   ORDER BY comments_ids_count DESC NULLS LAST, _id DESC) AS rank,
                count(*) OVER (PARTITION BY shortcode, author) AS observations,
                list(_id) OVER (PARTITION BY shortcode, author) AS observation_ids,
                min(caption) OVER (PARTITION BY shortcode, author)
                    IS DISTINCT FROM max(caption) OVER (PARTITION BY shortcode, author) AS caption_variants
            FROM raw_posts
        ),
        collaborations AS (
            SELECT shortcode FROM raw_posts GROUP BY shortcode HAVING count(DISTINCT author) > 1
        )
        SELECT r._id AS id, r.shortcode, r.uri, r.author, pr.id AS profile_id,
               coalesce(pr.party, 'Non indicato') AS party, r.datetime AS published_at,
               coalesce(r.caption, '') AS caption,
               strip_accents(lower(coalesce(r.caption, ''))) AS search_text,
               coalesce(r.topics, []) AS topics, {_SCORE_COLUMNS},
               {dominant("sentiment", SENTIMENT_LABELS)} AS sentiment,
               {dominant("hate_speech", HATE_LABELS)} AS hate_label,
               r.comments_ids_count AS source_comment_count, r.observations, r.observation_ids,
               r.caption_variants,
               r.shortcode IN (SELECT shortcode FROM collaborations) AS collaboration
        FROM ranked r
        LEFT JOIN profiles pr ON pr.handle = r.author
        WHERE r.rank = 1
        """
    )
    stats = _record(
        cursor,
        """
        WITH groups AS (
            SELECT count(*) AS n, count(DISTINCT caption) AS captions
            FROM raw_posts GROUP BY shortcode, author
        )
        SELECT
            (SELECT count(*) FROM raw_posts) AS raw_rows,
            (SELECT count(DISTINCT _id) FROM raw_posts) AS distinct_ids,
            (SELECT count(*) FROM posts) AS canonical_posts,
            (SELECT count(DISTINCT shortcode) FROM posts) AS distinct_contents,
            count(*) FILTER (n > 1) AS duplicate_groups,
            coalesce(sum(n) FILTER (n > 1), 0)::BIGINT AS duplicate_rows,
            count(*) FILTER (captions > 1) AS duplicate_groups_caption_differs,
            (SELECT count(DISTINCT shortcode) FROM posts WHERE collaboration) AS collaboration_contents,
            (SELECT count(*) FROM posts WHERE trim(caption) = '') AS empty_captions,
            (SELECT count(*) FROM posts WHERE profile_id IS NULL) AS posts_without_profile,
            (SELECT count(*) FROM profiles p
              WHERE NOT EXISTS (SELECT 1 FROM posts WHERE profile_id = p.id)) AS profiles_without_posts,
            (SELECT count(*) FROM profiles p
              LEFT JOIN (SELECT author, count(*) AS n FROM raw_posts GROUP BY author) a ON a.author = p.handle
              WHERE coalesce(a.n, 0) <> coalesce(p.source_posts_count, 0)) AS profile_post_count_mismatch
        FROM groups
        """,
    )
    cursor.execute("DROP TABLE raw_posts")
    return stats["canonical_posts"], stats


def build_comment_stats(cursor: duckdb.DuckDBPyConnection, urls: list[str]) -> tuple[int, dict]:
    cursor.execute(
        f"""
        CREATE OR REPLACE TABLE raw_comments AS
        SELECT post_info__id AS post_ref, datetime, post_info_datetime, likes, {_SCORE_COLUMNS}
        FROM read_parquet($urls)
        """,
        {"urls": urls},
    )
    sentiment = dominant("c.sentiment", SENTIMENT_LABELS)
    hate = dominant("c.hate_speech", HATE_LABELS)
    label_counts = ",\n".join(
        [f"count(*) FILTER (({sentiment}) = '{label}') AS sentiment_{label}" for label in SENTIMENT_LABELS]
        + [f"count(*) FILTER (({hate}) = '{label}') AS hate_{label}" for label in HATE_LABELS]
    )
    cursor.execute(
        f"""
        CREATE OR REPLACE TABLE comment_stats AS
        SELECT p.id AS post_id, count(*) AS comments, count(c.likes) AS likes_known,
               sum(c.likes)::BIGINT AS likes_sum, {label_counts}
        FROM raw_comments c
        JOIN posts p ON p.id = c.post_ref
        GROUP BY p.id
        """
    )
    stats = _record(
        cursor,
        """
        WITH refs AS (SELECT unnest(observation_ids) AS ref, id, published_at FROM posts)
        SELECT
            count(*) AS raw_rows,
            count(*) FILTER (r.ref IS NULL) AS orphans,
            count(*) FILTER (r.ref IS NOT NULL AND r.ref <> r.id) AS in_discarded_observations,
            count(*) FILTER (c.likes IS NULL) AS likes_missing,
            count(*) FILTER (c.datetime < r.published_at) AS before_post,
            count(*) FILTER (abs(date_diff('second', r.published_at, c.post_info_datetime)) > 60)
                AS post_time_mismatch,
            (SELECT coalesce(sum(comments), 0)::BIGINT FROM comment_stats) AS canonical_comments,
            (SELECT count(*) FROM comment_stats) AS posts_with_comments
        FROM raw_comments c
        LEFT JOIN refs r ON r.ref = c.post_ref
        """,
    )
    cursor.execute("DROP TABLE raw_comments")
    return stats["canonical_comments"], stats
