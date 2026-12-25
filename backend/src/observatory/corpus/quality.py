"""Quality report computed while building the projections (full scan of the pinned revision)."""

from observatory.corpus.engine import CorpusEngine


def _fmt(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def report(engine: CorpusEngine) -> dict:
    posts = engine.quality.get("posts")
    comments = engine.quality.get("comments")
    findings = []
    if posts:
        findings += [
            {
                "id": "duplicate_observations",
                "title": "Ri-osservazioni dello stesso post",
                "count": posts["duplicate_rows"],
                "detail": f"{_fmt(posts['duplicate_groups'])} gruppi con stesso shortcode e autore; "
                          f"{_fmt(posts['duplicate_groups_caption_differs'])} con caption diverse.",
                "treatment": "Un solo record canonico: l'osservazione con più commenti, poi la più recente.",
            },
            {
                "id": "collaborations",
                "title": "Contenuti in collaborazione",
                "count": posts["collaboration_contents"],
                "detail": "Stesso contenuto pubblicato da più profili del corpus.",
                "treatment": "Attribuito a ciascun profilo e segnalato.",
            },
            {
                "id": "empty_captions",
                "title": "Post senza testo",
                "count": posts["empty_captions"],
                "detail": "Caption vuota.",
                "treatment": "Inclusi nei conteggi; non possono soddisfare ricerche testuali.",
            },
            {
                "id": "profile_post_count",
                "title": "Campo instagram_posts_count incoerente",
                "count": posts["profile_post_count_mismatch"],
                "detail": "Profili in cui il campo non coincide con i record presenti nella tabella posts.",
                "treatment": "Il campo non è usato: i conteggi derivano dai record effettivi.",
            },
            {
                "id": "inactive_profiles",
                "title": "Profili senza post",
                "count": posts["profiles_without_posts"],
                "detail": "Censiti ma senza contenuti nel corpus.",
                "treatment": "Mostrati con zero post nel corpus, non come inattività accertata.",
            },
        ]
    if comments:
        findings += [
            {
                "id": "orphan_comments",
                "title": "Commenti senza post",
                "count": comments["orphans"],
                "detail": "Riferimento a un post assente.",
                "treatment": "Esclusi dalle reazioni aggregate.",
            },
            {
                "id": "discarded_observation_comments",
                "title": "Commenti di osservazioni duplicate",
                "count": comments["in_discarded_observations"],
                "detail": "Legati a ri-osservazioni non canoniche, in gran parte copie degli stessi commenti.",
                "treatment": "Esclusi per evitare doppi conteggi.",
            },
            {
                "id": "likes_missing",
                "title": "Like ai commenti mancanti",
                "count": comments["likes_missing"],
                "detail": f"Su {_fmt(comments['raw_rows'])} commenti nella sorgente.",
                "treatment": "Trattati come dato mancante, mai come zero.",
            },
            {
                "id": "comment_before_post",
                "title": "Commenti datati prima del post",
                "count": comments["before_post"],
                "detail": "Probabile disallineamento di fuso orario.",
                "treatment": "Nessun calcolo di latenza.",
            },
            {
                "id": "post_time_mismatch",
                "title": "Orario del post discordante nei commenti",
                "count": comments["post_time_mismatch"],
                "detail": "post_info_datetime differisce di oltre un minuto da posts.datetime.",
                "treatment": "Si usa l'orario della tabella posts; il fuso non è verificato.",
            },
        ]
    return {
        "snapshot": engine.core.revision,
        "scope": "scansione completa delle colonne caricate",
        "posts": posts,
        "comments": comments,
        "findings": findings,
        "complete": posts is not None and comments is not None,
    }
