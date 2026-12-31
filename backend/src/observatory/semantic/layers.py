"""Full, independently versioned maps of each published embedding table.

Only post-level derived vectors are retained. The source rows are streamed one
shard at a time; per-shard atomic checkpoints allow resuming after shutdown.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile

import httpx
import numpy as np
import pyarrow.parquet as pq
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits

from observatory.corpus.engine import CorpusEngine
from observatory.corpus.sources import table_urls
from observatory.semantic.atlas import AtlasService, SEED, keywords, project, refine_clusters

LAYERS = {
    "caption_full": ("post_caption_embeddings", "embeddings_caption", False),
    "sentences": ("post_sentence_embeddings", "embeddings_sentences_embedding", False),
    "keyphrases": ("post_keyphrase_embeddings", "keyphrases_embedding", False),
    "comments": ("comment_embeddings", "embeddings", True),
    "comment_keyphrases": ("comment_keyphrase_embeddings", "keyphrases_embedding", True),
}
VERSION = "layer-2-post-centroid-anchored-umap"
MIN_COMMENT_SUPPORT = 5


@contextmanager
def local_shard(url: str, folder: Path):
    if not url.startswith("https://"):
        yield url
        return
    with NamedTemporaryFile(dir=folder, suffix=".download", delete=False) as file:
        path = Path(file.name)
        try:
            with httpx.stream("GET", url, follow_redirects=True, timeout=120) as response:
                response.raise_for_status()
                for chunk in response.iter_bytes():
                    file.write(chunk)
            file.close()
            yield str(path)
        finally:
            file.close()
            path.unlink(missing_ok=True)


def save_npz(path: Path, **arrays):
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as file:
        np.savez_compressed(file, **arrays)
    temporary.replace(path)


def comment_mapping(engine: CorpusEngine, allowed: set[str], folder: Path) -> dict[str, str]:
    """Ephemeral exact comment -> canonical post join; conflicting IDs excluded."""
    result: dict[str, str] = {}
    conflicts: set[str] = set()
    for url in table_urls(engine.core, "comments"):
        with local_shard(url, folder) as path:
            for batch in pq.ParquetFile(path).iter_batches(columns=["_id", "post_info__id"], batch_size=65536):
                ids, posts = (batch.column(i).to_pylist() for i in range(2))
                for cid, pid in zip(ids, posts):
                    if not cid or not pid:
                        continue
                    if cid in result and result[cid] != pid:
                        conflicts.add(cid)
                    result[cid] = pid
    return {cid: pid for cid, pid in result.items() if pid in allowed and cid not in conflicts}


def aggregate_shard(path: str, vector_column: str, allowed: set[str],
                    comments: dict[str, str] | None) -> dict:
    """Aggregate normalized valid rows, never mixing incompatible vector spaces.

    Support for comments is a conservative distinct-comment lower bound: the
    maximum distinct count within any single shard, not a sum across shards.
    IDs used to calculate support never enter checkpoints.
    """
    identity = "comment__id" if comments is not None else "post__id"
    groups: dict[tuple, dict[str, list]] = defaultdict(dict)
    witnesses: dict[tuple, dict[str, set]] = defaultdict(dict)
    phrases: dict[tuple, dict[str, set]] = defaultdict(dict)
    parquet = pq.ParquetFile(path)
    # Only public post keyphrases are retained for topic naming, never comment text.
    phrase_column = "keyphrases_keyphrase" if comments is None and vector_column == "keyphrases_embedding" and "keyphrases_keyphrase" in parquet.schema_arrow.names else None
    columns = [identity, "embedding_model", "dataset_version", vector_column]
    if phrase_column:
        columns.append(phrase_column)
    for batch in parquet.iter_batches(columns=columns, batch_size=2048):
        for row in batch.to_pylist():
            source_id = row[identity]
            pid = comments.get(source_id) if comments is not None else source_id
            if pid not in allowed or not row["embedding_model"] or not row[vector_column]:
                continue
            vector = np.asarray(row[vector_column], dtype=np.float32)
            if vector.ndim != 1 or not np.isfinite(vector).all():
                continue
            norm = np.linalg.norm(vector)
            if not np.isfinite(norm) or norm == 0:
                continue
            space = (row["embedding_model"], str(row["dataset_version"]), len(vector))
            entry = groups[space].get(pid)
            if entry is None:
                groups[space][pid] = [vector / norm, 1]
            else:
                entry[0] += vector / norm
                entry[1] += 1
            if phrase_column and row[phrase_column]:
                terms = phrases[space].setdefault(pid, set())
                if len(terms) < 32:
                    terms.add(str(row[phrase_column])[:160])
            if comments is not None:
                support = witnesses[space].setdefault(pid, set())
                # A threshold, not a detailed count; memory bounded per post.
                if len(support) < MIN_COMMENT_SUPPORT:
                    support.add(source_id)
    arrays = {}
    spaces = sorted(groups)
    arrays["spaces"] = np.asarray(json.dumps(spaces))
    for i, space in enumerate(spaces):
        entries = groups[space]
        ids = sorted(entries)
        arrays[f"ids{i}"] = np.asarray(ids)
        arrays[f"sums{i}"] = np.stack([entries[pid][0] for pid in ids])
        arrays[f"counts{i}"] = np.asarray([entries[pid][1] for pid in ids], dtype=np.int64)
        arrays[f"support{i}"] = np.asarray([len(witnesses[space].get(pid, ())) for pid in ids], dtype=np.int32)
        if phrase_column:
            arrays[f"phrases{i}"] = np.asarray([" ".join(sorted(phrases[space].get(pid, ()))) for pid in ids])
    return arrays


def full_project(vectors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Fit the display UMAP on fixed anchors; cluster all normalized vectors."""
    if len(vectors) <= 5000:
        coords, labels = project(vectors)
        return coords, refine_clusters(vectors, labels)
    from umap import UMAP
    with threadpool_limits(limits=2):
        rng = np.random.default_rng(SEED)
        anchors = np.sort(rng.choice(len(vectors), 5000, replace=False))
        mapper = UMAP(n_components=2, n_neighbors=20, min_dist=.15, metric="cosine",
                      random_state=SEED, transform_seed=SEED, n_jobs=1, low_memory=True)
        coords = np.empty((len(vectors), 2), dtype=np.float32)
        coords[anchors] = mapper.fit_transform(vectors[anchors])
        rest = np.setdiff1d(np.arange(len(vectors)), anchors)
        for start in range(0, len(rest), 4096):
            idx = rest[start:start+4096]
            coords[idx] = mapper.transform(vectors[idx])
        k = min(64, max(24, round(np.sqrt(len(vectors) / 25))))
        labels = MiniBatchKMeans(n_clusters=k, n_init=3, random_state=SEED,
                                 batch_size=2048).fit_predict(vectors)
    return coords, labels.astype(np.int32)


class LayerAtlas(AtlasService):
    def __init__(self, root: Path, layer: str):
        super().__init__(root, sample_size=0)
        self.layer = layer

    def folder(self, engine: CorpusEngine) -> Path:
        key = f"{VERSION}:{self.layer}:{engine.core.repo}:{engine.core.revision}:{engine.embeddings.repo}:{engine.embeddings.revision}"
        return self.root / "semantic-atlas" / hashlib.sha256(key.encode()).hexdigest()[:20]

    def _build(self, engine: CorpusEngine) -> dict:
        folder = self.folder(engine)
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / "atlas.npz"
        if destination.exists():
            return super()._build(engine)
        for stale in folder.glob("*.download"):
            stale.unlink(missing_ok=True)
        table, vector_column, is_comment = LAYERS[self.layer]
        self.phase = "Preparazione dei post canonici"
        captions = dict(engine.cursor().execute("SELECT id, coalesce(caption,'') FROM posts ORDER BY id").fetchall())
        allowed = set(captions)
        if self.layer == "caption_full":
            allowed = {pid for pid in allowed if captions[pid].strip()}
        urls = table_urls(engine.embeddings, table)
        parts = [folder / f"aggregate-{i:04d}.npz" for i in range(len(urls))]
        self.total, self.done = len(parts), sum(p.exists() for p in parts)
        mapping = None
        if is_comment and self.done < self.total:
            self.phase = "Collegamento temporaneo commenti → post canonici"
            mapping = comment_mapping(engine, allowed, folder)
        self.phase = "Aggregazione incrementale dei vettori pubblicati"
        for url, part in zip(urls, parts):
            if part.exists():
                continue
            with local_shard(url, folder) as path:
                save_npz(part, **aggregate_shard(path, vector_column, allowed, mapping))
            self.done += 1
        del mapping
        self.phase = "Verifica degli spazi vettoriali"
        totals: dict[tuple, int] = defaultdict(int)
        for part in parts:
            with np.load(part, allow_pickle=False) as data:
                for i, space in enumerate(json.loads(str(data["spaces"]))):
                    totals[tuple(space)] += int(data[f"counts{i}"].sum())
        if not totals:
            raise ValueError("Nessun vettore valido collegato ai post canonici.")
        space = sorted(totals, key=lambda s: (-totals[s], s))[0]
        self.phase = "Costruzione dei baricentri per post"
        ids = sorted(allowed)
        lookup = {pid:i for i,pid in enumerate(ids)}
        sums = np.zeros((len(ids), space[2]), dtype=np.float32)
        counts = np.zeros(len(ids), dtype=np.int64)
        support = np.zeros(len(ids), dtype=np.int32)
        phrase_texts: dict[str, list[str]] = defaultdict(list)
        for part in parts:
            with np.load(part, allow_pickle=False) as data:
                for i, candidate in enumerate(json.loads(str(data["spaces"]))):
                    if tuple(candidate) != space:
                        continue
                    idx = np.array([lookup[pid] for pid in data[f"ids{i}"]], dtype=int)
                    sums[idx] += data[f"sums{i}"]
                    counts[idx] += data[f"counts{i}"]
                    support[idx] = np.maximum(support[idx], data[f"support{i}"])
                    if f"phrases{i}" in data:
                        for pid, terms in zip(data[f"ids{i}"], data[f"phrases{i}"]):
                            if terms:
                                phrase_texts[str(pid)].append(str(terms))
        valid = (counts > 0) & (np.linalg.norm(sums, axis=1) > 0)
        if self.layer == "caption_full":
            valid &= counts == 1  # ambiguous/multiple caption vectors excluded conservatively
        if is_comment:
            valid &= support >= MIN_COMMENT_SUPPORT
        kept = np.asarray(ids)[valid]
        vectors = normalize(sums[valid]).astype(np.float32)
        if len(kept) < 20:
            raise ValueError("Meno di 20 post con vettori validi e supporto sufficiente.")
        self.phase = "Proiezione e clustering dei post"
        coords, labels = full_project(vectors)
        self.phase = "Termini caratteristici dei gruppi"
        naming_texts = [" ".join(phrase_texts.get(str(i), [])) or captions[i] for i in kept]
        meta = {"atlas_id": folder.name, "model": space[0], "dataset_version": space[1], "dimensions": space[2],
                "snapshot": engine.core.revision, "embedding_snapshot": engine.embeddings.revision,
                "candidate_count": len(allowed), "keywords": keywords(naming_texts, labels),
                "method": VERSION, "seed": SEED, "source_rows": int(counts[valid].sum()),
                "other_space_rows": int(sum(totals.values())-totals[space]), "layer": self.layer}
        save_npz(destination, meta=json.dumps(meta, ensure_ascii=False), ids=kept, coords=coords,
                 labels=labels, vectors=vectors)
        # Derived per-shard aggregates are retained to support checkpoint reuse;
        # no raw vectors/identifiers of individual commenters are persisted.
        return {**meta, "ids": kept, "coords": coords, "labels": labels, "vectors": vectors}
