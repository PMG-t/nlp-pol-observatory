"""Reproducible, bounded atlas of the published caption embeddings; no paid AI."""
from __future__ import annotations

import hashlib
import json
import logging
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from tempfile import NamedTemporaryFile

import httpx
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from sklearn.cluster import HDBSCAN, KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits

from observatory.analyst.reading import STOPWORDS
from observatory.corpus import queries
from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.corpus.sources import table_urls
from observatory.semantic.service import SemanticUnavailable

logger = logging.getLogger(__name__)
SAMPLE_SIZE = 5000
DISPLAY_LIMIT = 12000
SEED = 42
VERSION = "atlas-2-umap-hdbscan-refine"
TABLE = "post_caption_embeddings"


def project(vectors: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Cluster in a 10D neighborhood representation, not the display coordinates."""
    from umap import UMAP

    if len(vectors) < 20:
        raise ValueError("Almeno 20 caption con embedding validi sono necessarie.")
    with threadpool_limits(limits=2):
        neighbours = min(20, len(vectors) - 1)
        latent = UMAP(n_components=min(10, len(vectors)-2), n_neighbors=neighbours,
                      metric="cosine", random_state=SEED, n_jobs=1, low_memory=True).fit_transform(vectors)
        labels = HDBSCAN(min_cluster_size=max(8, min(35, len(vectors)//30)), min_samples=8,
                         cluster_selection_method="eom").fit_predict(latent)
        coords = UMAP(n_components=2, n_neighbors=neighbours, min_dist=0.15,
                      random_state=SEED, n_jobs=1, low_memory=True).fit_transform(latent)
    return coords.astype(np.float32), labels.astype(np.int32)


def refine_clusters(vectors: np.ndarray, labels: np.ndarray) -> np.ndarray:
    """Refine dominant density clusters in the original normalized vector space.

    EOM can identify one very large density-connected group in political captions.
    Preserve density outliers and small groups; split only a group covering >45% of
    the sample (and >=200 posts). This is an exploratory resolution choice, not
    evidence that an intrinsic number of topics exists.
    """
    refined = labels.copy()
    next_id = max(int(labels.max()) + 1, 0)
    for cluster in sorted(set(labels)):
        if cluster < 0:
            continue
        members = np.flatnonzero(labels == cluster)
        if len(members) < 200 or len(members) <= .45 * len(labels):
            continue
        k = max(4, min(32, round(np.sqrt(len(members) / 10))))
        with threadpool_limits(limits=2):
            sub = KMeans(n_clusters=k, n_init=5, max_iter=100, random_state=SEED).fit_predict(vectors[members])
        # Preserve the ID for the first subcluster; allocate disjoint IDs to others.
        mapping = {0: int(cluster), **{i: next_id+i-1 for i in range(1,k)}}
        refined[members] = np.asarray([mapping[int(i)] for i in sub], dtype=np.int32)
        next_id += k-1
    return refined


def keywords(texts: list[str], labels: np.ndarray) -> dict[str, list[str]]:
    """Suggest descriptive terms, not LLM-generated or validated topic labels."""
    try:
        # Distinctive mean TF-IDF across actual posts. URLs/mentions are excluded.
        import re
        cleaned = [re.sub(r"https?://\S+|@\w+", " ", t.lower()) for t in texts]
        cv = TfidfVectorizer(stop_words=sorted(STOPWORDS), token_pattern=r"(?u)\b[^\W\d_]{3,}\b",
                             ngram_range=(1, 2), min_df=2, max_features=25000, sublinear_tf=True)
        matrix = cv.fit_transform(cleaned)
    except ValueError:
        return {}
    terms = cv.get_feature_names_out()
    baseline = np.asarray(matrix.mean(axis=0)).ravel()
    result = {}
    for cluster in sorted(set(labels)):
        if cluster == -1:
            continue
        scores = np.asarray(matrix[labels == cluster].mean(axis=0)).ravel() - baseline
        result[str(cluster)] = [str(terms[i]) for i in np.argsort(-scores) if scores[i] > 0][:6]
    return result


class AtlasService:
    def __init__(self, root: Path, sample_size: int = SAMPLE_SIZE):
        self.root, self.sample_size = root, sample_size
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None
        self.data: dict | None = None
        self.state = "idle"
        self.phase = "Non ancora costruita"
        self.error: str | None = None
        self.done = self.total = 0

    def folder(self, engine: CorpusEngine) -> Path:
        identity = f"{VERSION}:{engine.core.repo}:{engine.core.revision}:{engine.embeddings.repo}:{engine.embeddings.revision}:{self.sample_size}"
        return self.root / "semantic-atlas" / hashlib.sha256(identity.encode()).hexdigest()[:20]

    def status(self, engine: CorpusEngine) -> dict:
        return {"state": self.state, "phase": self.phase, "error": self.error, "done": self.done,
                "total": self.total, "cached": (self.folder(engine) / "atlas.npz").is_file(), "sample_limit": self.sample_size}

    def start(self, engine: CorpusEngine) -> dict:
        with self.lock:
            if self.state not in ("loading", "ready"):
                self.state, self.phase, self.error = "loading", "Preparazione del campione", None
                self.thread = threading.Thread(target=self._run, args=(engine,), daemon=True, name="semantic-atlas")
                self.thread.start()
        return self.status(engine)

    def _run(self, engine: CorpusEngine) -> None:
        try:
            self.data = self._build(engine)
            self._hierarchy(engine, self.data)
            self.state, self.phase = "ready", "Mappa pronta"
        except Exception as exc:
            logger.exception("Atlas build failed")
            self.state, self.error = "error", f"{type(exc).__name__}: {str(exc)[:350]}"

    def _build(self, engine: CorpusEngine) -> dict:
        folder = self.folder(engine)
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / "atlas.npz"
        if destination.exists():
            self.phase = "Lettura della mappa salvata"
            with np.load(destination, allow_pickle=False) as data:
                return {**json.loads(str(data["meta"])), "ids": data["ids"], "coords": data["coords"],
                        "labels": data["labels"], "vectors": data["vectors"]}
        for stale in folder.glob("*.download"):
            stale.unlink(missing_ok=True)
        cursor = engine.cursor()
        # Hash ordering is independent of party, date, and Parquet layout. Only exact canonical
        # observation IDs are joined; no fallback to another caption in a duplicate group.
        candidates = cursor.execute(
            "SELECT id, caption FROM posts WHERE trim(caption) <> '' ORDER BY md5(id), id LIMIT ?",
            [self.sample_size]).fetchall()
        captions = dict(candidates)
        if not captions:
            raise ValueError("Nessuna caption non vuota.")
        urls = table_urls(engine.embeddings, TABLE)
        # Remote compressed shards are streamed in bounded parallelism only on explicit
        # construction. Temporary full shards are deleted immediately; only sampled rows
        # survive a restart. This avoids hundreds of range requests against small shards.
        self.total, self.done = len(urls), 0
        self.phase = "Lettura selettiva dei vettori Hugging Face"

        def fetch(i: int, url: str):
            part = folder / f"part-{i:04d}.parquet"
            if part.exists():
                return pq.read_table(part)
            read = engine.cursor()
            def select(path: str):
                return read.execute(
                    """SELECT post__id, embedding_model, dataset_version, embeddings_caption
                       FROM read_parquet(?) WHERE list_contains(?::VARCHAR[], post__id)
                       AND embeddings_caption IS NOT NULL""", [path, list(captions)]).to_arrow_table()
            if url.startswith("https://huggingface.co/"):
                # The public companion repository has small (~12 MB) compressed caption shards.
                # No raw post/comment archive is copied and no complete vector table is retained.
                with NamedTemporaryFile(dir=folder, suffix=".download", delete=False) as file:
                    temporary = Path(file.name)
                    try:
                        with httpx.stream("GET", url, follow_redirects=True, timeout=90) as response:
                            response.raise_for_status()
                            for chunk in response.iter_bytes():
                                file.write(chunk)
                        file.close()
                        table = select(str(temporary))
                    finally:
                        file.close()
                        temporary.unlink(missing_ok=True)
            else:
                engine.prepare_remote(read, [url])
                table = select(url)
            tmp = part.with_suffix(".tmp")
            pq.write_table(table, tmp)
            tmp.replace(part)
            return table

        records = []
        # Stable order regardless of completion order. Checkpoint each independently.
        tables = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            jobs = {pool.submit(fetch, i, url): i for i, url in enumerate(urls)}
            for job in as_completed(jobs):
                tables[jobs[job]] = job.result()
                self.done += 1
        for i in sorted(tables):
            records.extend(tables[i].to_pylist())
        # Do not mix model, version or dimensions. Drop ambiguous duplicate IDs rather than
        # silently taking whichever row happens to arrive first.
        by_space = Counter((r["embedding_model"], str(r["dataset_version"]), len(r["embeddings_caption"]))
                           for r in records if r["embedding_model"] and r["embeddings_caption"])
        if not by_space:
            raise ValueError("Nessun embedding trovato per gli ID canonici del campione.")
        model, version, dimension = sorted(by_space, key=lambda k: (-by_space[k], k))[0]
        unique: dict[str, np.ndarray] = {}
        ambiguous: set[str] = set()
        for row in records:
            vector = row["embeddings_caption"]
            if not vector or (row["embedding_model"], str(row["dataset_version"]), len(vector)) != (model, version, dimension):
                continue
            post_id = row["post__id"]
            arr = np.asarray(vector, dtype=np.float32)
            if not np.isfinite(arr).all() or np.linalg.norm(arr) == 0:
                continue
            if post_id in unique and not np.array_equal(arr, unique[post_id]):
                ambiguous.add(post_id)
            unique[post_id] = arr
        ids = sorted(set(unique) - ambiguous)
        if len(ids) < 20:
            raise ValueError("Numero insufficiente di corrispondenze valide nel campione.")
        vectors = normalize(np.stack([unique[i] for i in ids])).astype(np.float32)
        self.phase = "Proiezione UMAP e clustering HDBSCAN"
        coords, labels = project(vectors)
        self.phase = "Articolazione dei gruppi dominanti"
        labels = refine_clusters(vectors, labels)
        self.phase = "Estrazione dei termini caratteristici"
        meta = {"atlas_id": folder.name, "model": model, "dataset_version": version, "dimensions": dimension,
                "snapshot": engine.core.revision, "embedding_snapshot": engine.embeddings.revision,
                "candidate_count": len(captions), "keywords": keywords([captions[i] for i in ids], labels),
                "method": VERSION, "seed": SEED}
        tmp = destination.with_suffix(".tmp")
        with tmp.open("wb") as file:
            np.savez_compressed(file, meta=json.dumps(meta, ensure_ascii=False), ids=np.asarray(ids), coords=coords,
                                labels=labels, vectors=vectors)
        tmp.replace(destination)
        return {**meta, "ids": np.asarray(ids), "coords": coords, "labels": labels, "vectors": vectors}

    def _hierarchy(self, engine: CorpusEngine, data: dict) -> None:
        """Stable second-level clusters, never refitted on a filtered selection."""
        if "sub_labels" in data:
            return
        path = self.folder(engine) / "hierarchy-v1.npz"
        if path.exists():
            with np.load(path, allow_pickle=False) as saved:
                data["sub_labels"] = saved["labels"]
                data["sub_keywords"] = json.loads(str(saved["keywords"]))
            return
        labels = data["labels"]
        sub = np.full(len(labels), -1, dtype=np.int32)
        next_id = 0
        with threadpool_limits(limits=2):
            for root in sorted(set(labels)):
                if root < 0:
                    continue
                members = np.flatnonzero(labels == root)
                k = min(8, max(1, round(np.sqrt(len(members) / 35))))
                if k > 1:
                    local = KMeans(n_clusters=k, n_init=3, random_state=SEED, max_iter=80).fit_predict(data["vectors"][members])
                else:
                    local = np.zeros(len(members), dtype=int)
                sub[members] = local + next_id
                next_id += k
        captions = dict(engine.cursor().execute("SELECT id, coalesce(caption,'') FROM posts").fetchall())
        terms = keywords([captions.get(pid, "") for pid in data["ids"]], sub)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with tmp.open("wb") as file:
            np.savez_compressed(file, labels=sub, keywords=json.dumps(terms, ensure_ascii=False))
        tmp.replace(path)
        data["sub_labels"], data["sub_keywords"] = sub, terms

    def membership(self, cluster: int | None, subcluster: int | None, rectangle: list[float] | None = None) -> set[str]:
        if self.state != "ready" or self.data is None:
            raise SemanticUnavailable("Il livello semantico selezionato non è pronto.")
        data = self.data
        mask = np.ones(len(data["ids"]), dtype=bool)
        if cluster is not None:
            mask &= data["labels"] == cluster
        if subcluster is not None:
            mask &= data["sub_labels"] == subcluster
        if rectangle is not None:
            x,y = data["coords"].T
            mask &= (x >= rectangle[0]) & (x <= rectangle[1]) & (y >= rectangle[2]) & (y <= rectangle[3])
        return set(data["ids"][mask].tolist())

    def query(self, engine: CorpusEngine, filters: FilterSpec, cluster: int | None = None,
              region: list[str] | None = None, focus: str | None = None, page: int = 1,
              subcluster: int | None = None, rectangle: list[float] | None = None,
              allowed_ids: set[str] | None = None) -> dict:
        data = self.data
        if data is None or self.state != "ready":
            raise SemanticUnavailable("Costruisci prima la mappa semantica.")
        if "sub_labels" not in data:
            self._hierarchy(engine, data)
        cursor = engine.cursor()
        ids = data["ids"].tolist()
        where, params = compile_filter(filters)
        # One exact server-side intersection for map, topics, profiles, timeline, and evidence.
        population = cursor.execute(f"SELECT count(*) FROM posts p WHERE {where}", params).fetchone()[0]
        rows = cursor.execute(
            f"""SELECT p.id, p.party, p.profile_id, coalesce(pr.name,p.author),
                        strftime(p.published_at,'%Y-%m-%d')
                 FROM posts p LEFT JOIN profiles pr ON pr.id=p.profile_id
                 WHERE {where} AND p.id IN (SELECT unnest(?::VARCHAR[]))""", [*params, ids]).fetchall()
        positions = {post_id: i for i, post_id in enumerate(ids)}
        matched_count = len(rows)
        allowed = set(region) if region is not None else None
        # Rectangle is evaluated against every indexed post, including non-rendered dots.
        def in_rectangle(i):
            if rectangle is None:
                return True
            x, y = data["coords"][i]
            return rectangle[0] <= x <= rectangle[1] and rectangle[2] <= y <= rectangle[3]
        selected = [(r, positions[r[0]]) for r in rows if (allowed is None or r[0] in allowed)
                    and (allowed_ids is None or r[0] in allowed_ids)
                    and (cluster is None or int(data["labels"][positions[r[0]]]) == cluster)
                    and (subcluster is None or int(data["sub_labels"][positions[r[0]]]) == subcluster)
                    and in_rectangle(positions[r[0]])]
        selected.sort(key=lambda t: t[0][0])
        points = [{"id": r[0], "party": r[1], "profile_id": r[2], "name": r[3], "date": r[4],
                   "cluster": int(data["labels"][i]), "subcluster": int(data["sub_labels"][i]), "x": round(float(data["coords"][i,0]), 5),
                   "y": round(float(data["coords"][i,1]), 5)} for r,i in selected]
        indices = np.asarray([i for _,i in selected], dtype=int)
        groups: dict[int, list[int]] = {}
        for _, i in selected:
            groups.setdefault(int(data["labels"][i]), []).append(i)
        clusters = []
        centroids = {}
        for key, members in groups.items():
            centre = data["vectors"][members].mean(axis=0)
            norm = np.linalg.norm(centre)
            if key != -1 and norm:
                centroids[key] = centre / norm
            term = data["keywords"].get(str(key), [])
            representative = members[int(np.argmax(data["vectors"][members] @ (centre / norm)))] if norm else members[0]
            xy = data["coords"][members].mean(axis=0)
            clusters.append({"id": key, "count": len(members), "keywords": term,
                             "label": "Non assegnati" if key == -1 else " · ".join(term[:3]) or f"Gruppo {key+1}",
                             "representative": ids[representative], "x": float(xy[0]), "y": float(xy[1])})
        clusters.sort(key=lambda c: (c["id"] == -1, -c["count"], c["id"]))
        links = {}
        for key, centre in centroids.items():
            nearest = sorted(((float(centre @ other), k) for k, other in centroids.items() if k != key), reverse=True)[:2]
            for similarity, target in nearest:
                pair = tuple(sorted((key, target)))
                links[pair] = {"source": pair[0], "target": pair[1], "similarity": round(similarity, 4)}
        # Exact aggregates from the full intersection, never the display subset.
        subgroups = Counter((p["cluster"], p["subcluster"]) for p in points if p["subcluster"] >= 0)
        subclusters = [{"id": sid, "parent": parent, "count": n,
                        "label": " · ".join(data["sub_keywords"].get(str(sid), [])[:3]) or f"Sottogruppo {sid+1}"}
                       for (parent, sid), n in sorted(subgroups.items(), key=lambda item: (-item[1], item[0]))]
        party_groups = defaultdict(list)
        profile_groups = {}
        profile_members = defaultdict(list)
        flows = Counter()
        months = Counter()
        for (r, i), p in zip(selected, points):
            party_groups[p["party"]].append(i)
            if p["profile_id"]:
                k = p["profile_id"]
                if k not in profile_groups:
                    profile_groups[k] = {"id": k, "name": p["name"], "party": p["party"], "count": 0}
                profile_groups[k]["count"] += 1
                profile_members[k].append(i)
            flows[(p["party"], p["cluster"])] += 1
            if p["date"]:
                months[(p["date"][:7], p["cluster"])] += 1
        parties = [{"party": party, "count": len(members)} for party, members in
                   sorted(party_groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
        party_centres = {}
        for party, members in party_groups.items():
            centre = data["vectors"][members].mean(axis=0)
            norm = np.linalg.norm(centre)
            if len(members) >= 5 and norm:
                party_centres[party] = centre / norm
        similarities = [{"left": a, "right": b, "similarity": round(float(x @ y), 4)}
                        for a,x in party_centres.items() for b,y in party_centres.items()]
        profile_centres = {}
        for profile in sorted(profile_members, key=lambda p: (-len(profile_members[p]), p))[:20]:
            members = profile_members[profile]
            centre = data["vectors"][members].mean(axis=0)
            norm = np.linalg.norm(centre)
            if len(members) >= 5 and norm:
                profile_centres[profile] = centre / norm
        profile_similarities = [{"left": a, "right": b, "similarity": round(float(x @ y), 4)}
                                for a,x in profile_centres.items() for b,y in profile_centres.items()]
        # Representative evidence per cluster, then remaining posts by stable date/id;
        # if a post is selected, rank only the visible subset in the original vector space.
        evidence = [c["representative"] for c in clusters]
        evidence.extend(p["id"] for p in sorted(points, key=lambda p: (p["date"] or "", p["id"]), reverse=True))
        evidence = list(dict.fromkeys(evidence))
        scores = {}
        if focus is not None and focus in {p["id"] for p in points}:
            sims = data["vectors"][indices] @ data["vectors"][positions[focus]]
            evidence = [ids[indices[j]] for j in np.argsort(-sims, kind="stable") if ids[indices[j]] != focus]
            scores = {ids[i]: round(float(s),4) for i,s in zip(indices,sims)}
        page_ids = evidence[(page-1)*10:page*10]
        items = queries.posts_by_id(engine, page_ids)
        for item in items:
            if item["id"] in scores:
                item["similarity"] = scores[item["id"]]
        rendered = points
        if len(points) > DISPLAY_LIMIT:
            # Stable, order-independent display sampling. All aggregates and region
            # tests retain the full intersection, with the anchor always visible.
            rendered = sorted(points, key=lambda p: hashlib.md5(p["id"].encode()).hexdigest())[:DISPLAY_LIMIT]
            if focus and focus in positions and not any(p["id"] == focus for p in rendered):
                anchored = next((p for p in points if p["id"] == focus), None)
                if anchored:
                    rendered[-1] = anchored
        return {**{k:data[k] for k in ("atlas_id","model","dataset_version","dimensions","snapshot","embedding_snapshot","candidate_count","method","seed")},
                "population": population, "atlas_count": len(ids), "matched_count": matched_count, "selected_count": len(points),
                "bounds": [float(data["coords"][:,0].min()), float(data["coords"][:,0].max()), float(data["coords"][:,1].min()), float(data["coords"][:,1].max())],
                "points": rendered, "clusters": clusters, "links": list(links.values()), "evidence": items,
                "layer": data.get("layer", "caption_sample"), "source_rows": data.get("source_rows", len(ids)),
                "other_space_rows": data.get("other_space_rows", 0), "subclusters": subclusters,
                "parties": parties, "profiles": sorted(profile_groups.values(), key=lambda p: (-p["count"], p["name"])),
                "flows": [{"party": p, "cluster": c, "count": n} for (p,c),n in sorted(flows.items())],
                "months": [{"month": m, "cluster": c, "count": n} for (m,c),n in sorted(months.items())],
                "similarities": similarities, "profile_similarities": profile_similarities,
                "evidence_total": len(evidence), "page": page}
