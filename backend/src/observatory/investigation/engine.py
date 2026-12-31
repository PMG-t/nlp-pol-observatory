"""Composable, server-side selections. Canvas edges are data dependencies, not navigation."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import sqrt
import logging
from time import perf_counter
from typing import Literal

import numpy as np
from pydantic import BaseModel, Field

from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.corpus.queries import posts_by_id
from observatory.semantic.concepts import norm_text

logger = logging.getLogger("uvicorn.error")

Dimension = Literal["party", "profile", "topic", "month", "sentiment", "hate", "keyphrase",
                    "sentence", "saliency_sentiment", "saliency_hate", "comment_sentiment",
                    "comment_hate", "post", "cluster", "subcluster", "annotation"]
Mode = Literal["preview", "full"]
Granularity = Literal["post", "sentence", "keyphrase"]
Layer = Literal["caption_sample", "caption_full", "sentences", "keyphrases", "comments", "comment_keyphrases"]


class Facet(BaseModel):
    dimension: Dimension
    values: list[str] = Field(min_length=1, max_length=500)
    mode: Mode = "preview"
    layer: Layer = "caption_sample"
    run_id: str | None = None


class Operation(BaseModel):
    kind: Literal["source", "filter", "concept", "units", "group", "atlas", "similarity",
                  "union", "intersection", "difference", "compare", "expand", "lab"]
    filters: FilterSpec = Field(default_factory=FilterSpec)
    facets: list[Facet] = Field(default_factory=list, max_length=12)
    mode: Mode = "preview"
    granularity: Granularity = "post"
    context: bool = False
    dimension: Dimension = "topic"
    split: Dimension | None = None
    anchor: str | None = None
    threshold: float = Field(default=.65, ge=-1, le=1)
    exact: bool = False
    layer: Layer = "caption_sample"
    rectangle: list[float] | None = Field(default=None, min_length=4, max_length=4)
    run_id: str | None = None
    limit: int = Field(default=30, ge=5, le=250)


class Node(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    parents: list[str] = Field(default_factory=list, max_length=12)
    operation: Operation
    title: str = Field(default="", max_length=200)


class GraphRequest(BaseModel):
    nodes: list[Node] = Field(min_length=1, max_length=100)
    target: str
    page: int = Field(default=1, ge=1, le=100000)


class Row(BaseModel):
    key: str
    label: str
    split_key: str | None = None
    split_label: str | None = None
    count: int
    posts: int
    value: float | None = None
    facets: list[Facet] = Field(default_factory=list)
    parent: str | None = None
    anchor: str | None = None


@dataclass
class Scope:
    posts: set[str]
    mode: Mode = "preview"
    kind: Granularity = "post"
    # None means all context units; a set is an exact selection, including empty.
    units: set[str] | None = None
    # Retain exact matches across switches of granularity.
    matches: dict[str, set[str]] | None = None

    def restrict(self, ids: set[str]) -> "Scope":
        return Scope(self.posts & ids, self.mode, self.kind, self.units, self.matches)


class Investigation:
    def __init__(self, engine, state, graph: GraphRequest):
        self.engine, self.state, self.graph = engine, state, graph
        self.nodes = {n.id: n for n in graph.nodes}
        if len(self.nodes) != len(graph.nodes):
            raise ValueError("ID di nodo duplicato.")
        self.memo: dict[str, Scope] = {}
        self.visiting: set[str] = set()
        self._metadata = {}
        self._unit_cache = {}
        self._annotation_cache = {}
        self._facet_cache = {}

    def index(self, mode):
        index = self.state.concepts[mode]
        index.ready()
        return index

    def atlas(self, layer):
        return self.state.atlas if layer == "caption_sample" else self.state.atlas_layers[layer]

    def source(self, filters):
        where, params = compile_filter(filters)
        started = perf_counter()
        logger.info("Canvas: selezione sorgente")
        with self.engine.cursor() as cursor:
            result = {r[0] for r in cursor.execute(
                f"SELECT p.id FROM posts p WHERE {where}", params).fetchall()}
        logger.info("Canvas: sorgente pronta (%d post, %.2fs)", len(result), perf_counter()-started)
        return result

    def metadata(self, ids):
        missing = ids - self._metadata.keys()
        if missing:
            started = perf_counter()
            logger.info("Canvas: proiezione metadati (%d post)",len(missing))
            # On Windows, binding a Python list with tens of thousands of strings
            # to DuckDB can be disproportionately expensive. Read the local,
            # already projected table for large selections; filter by exact ID
            # in Python. Never bind a corpus-sized list as a SQL parameter.
            small = len(missing) <= 1000
            where = "WHERE p.id IN (SELECT unnest(?::VARCHAR[]))" if small else ""
            params = [sorted(missing)] if small else []
            with self.engine.cursor() as cursor:
                rows = cursor.execute(f"""SELECT p.id,p.profile_id,coalesce(pr.name,p.author),
                    p.party,p.topics,strftime(p.published_at,'%Y-%m'),p.sentiment,p.hate_label,
                    p.sentiment_positive,p.sentiment_neutral,p.sentiment_negative,
                    p.hate_speech_acceptable,p.hate_speech_inappropriate,p.hate_speech_offensive,p.hate_speech_violent
                    FROM posts p LEFT JOIN profiles pr ON p.profile_id=pr.id {where}""", params).fetchall()
            for r in rows:
                if r[0] not in missing:
                    continue
                known = lambda vals: all(v is not None and np.isfinite(float(v)) for v in vals)
                self._metadata[r[0]] = dict(profile=r[1], name=r[2], party=r[3], topic=r[4] or [],
                    month=r[5], sentiment=r[6] if known(r[8:11]) else None,
                    hate=r[7] if known(r[11:15]) else None)
            logger.info("Canvas: metadati pronti (%.2fs)",perf_counter()-started)
        return self._metadata

    def units(self, scope, kind, context=False):
        index = self.index(scope.mode)
        selected = None if context else (scope.units if scope.kind == kind else (scope.matches or {}).get(kind))
        for shard in index.shards.values():
            if shard.kind != kind:
                continue
            for i, record in enumerate(shard.records):
                uid = shard.uid(i)
                if record["post_id"] in scope.posts and (selected is None or uid in selected):
                    yield uid, record

    def unit_lookup(self, scope, dimension):
        # Index only the requested selection, never load new raw files.
        key = (id(scope), dimension)
        self._scope_refs = getattr(self, "_scope_refs", {})
        self._scope_refs[id(scope)] = scope
        if key not in self._unit_cache:
            by_post = defaultdict(dict)
            for uid, record in self.units(scope, dimension):
                by_post[record["post_id"]][record["normalized"]] = record["text"]
            self._unit_cache[key] = by_post
        return self._unit_cache[key]

    def annotations(self, run_id):
        if not run_id:
            raise ValueError("Seleziona un'esecuzione del Laboratorio.")
        if run_id not in self._annotation_cache:
            labels = self.state.lab.label_set(run_id)
            if labels.snapshot != self.engine.core.revision:
                raise ValueError("Annotazioni di una revisione differente del corpus.")
            self._annotation_cache[run_id] = labels.labels
        return self._annotation_cache[run_id]

    def values(self, scope, pid, dim, op, record=None):
        meta = self._metadata[pid]
        if dim == "post":
            return [(pid, pid)]
        if dim == "profile":
            return [(meta["profile"] or "unknown", meta["name"] or "Non disponibile")]
        if dim == "topic":
            return [(str(t), str(t)) for t in dict.fromkeys(meta["topic"])] or [("unknown", "Non disponibile")]
        if dim in ("keyphrase", "sentence"):
            if record and scope.kind == dim:
                return [(record["normalized"], record["text"])]
            return list(self.unit_lookup(scope, dim).get(pid, {}).items())
        if dim in ("cluster", "subcluster"):
            key = (op.layer, dim)
            if key not in self._facet_cache:
                atlas = self.atlas(op.layer)
                atlas.membership(None, None)
                data = atlas.data
                col = "labels" if dim == "cluster" else "sub_labels"
                self._facet_cache[key] = dict(zip(data["ids"].tolist(), data[col].tolist()))
            value = self._facet_cache[key].get(pid)
            if value is None:
                return []
            terms = self.atlas(op.layer).data["keywords" if dim == "cluster" else "sub_keywords"].get(str(value), [])
            label = "Non assegnati" if value == -1 else " · ".join(terms[:3]) or f"Gruppo {value}"
            return [(str(value),label)]
        if dim == "annotation":
            label = self.annotations(op.run_id).get(pid)
            return [(label, label)] if label else [("unknown", "Non annotato")]
        if dim.startswith(("saliency_", "comment_")):
            kind = "sentiment" if dim.endswith("sentiment") else "hate_speech"
            if dim.startswith("comment_"):
                lookup = self.state.comment_saliency.data
                if lookup is None:
                    from observatory.semantic.service import SemanticUnavailable
                    raise SemanticUnavailable("Costruisci prima le saliency delle reazioni.")
            else:
                lookup = self.index(scope.mode).saliency
            return [(term, term) for term in lookup[kind].get(pid, {})]
        value = meta.get(dim)
        return [(str(value), str(value))] if value is not None else [("unknown", "Non disponibile")]

    def facet(self, scope, f):
        if f.dimension == "post":
            return scope.restrict(set(f.values))
        if f.dimension in ("party", "profile", "month"):
            # Scalar facets require no metadata projection, even for the full root.
            expressions = {"party":"p.party","profile":"nullif(p.profile_id,'')",
                           "month":"strftime(p.published_at,'%Y-%m')"}
            expression = expressions[f.dimension]
            with self.engine.cursor() as cursor:
                ids = {r[0] for r in cursor.execute(
                    f"SELECT p.id FROM posts p WHERE coalesce({expression},'unknown') IN "
                    "(SELECT unnest(?::VARCHAR[]))", [f.values]).fetchall()}
            return scope.restrict(ids)
        if f.dimension in ("keyphrase", "sentence"):
            if scope.mode != f.mode and (scope.kind != "post" or scope.matches):
                raise ValueError("Espandi esplicitamente al contesto prima di cambiare indice.")
            scope = Scope(scope.posts, f.mode, scope.kind, scope.units, scope.matches)
            wanted = set(f.values)
            matched = [(uid, r["post_id"]) for uid, r in self.units(scope, f.dimension)
                       if r["normalized"] in wanted]
            ids = {pid for _, pid in matched}
            units = {uid for uid, _ in matched}
            matches = dict(scope.matches or {})
            matches[f.dimension] = units
            if scope.kind == f.dimension:
                return Scope(ids, f.mode, scope.kind, units, matches)
            return Scope(ids, f.mode, scope.kind, scope.units, matches)
        self.metadata(scope.posts)
        op = Operation(kind="filter", mode=f.mode, layer=f.layer, run_id=f.run_id)
        scope = Scope(scope.posts, scope.mode, scope.kind, scope.units, scope.matches)
        wanted = set(f.values)
        return scope.restrict({pid for pid in scope.posts if any(
            key in wanted for key, _ in self.values(scope, pid, f.dimension, op))})

    def evaluate(self, nid):
        if nid in self.memo:
            return self.memo[nid]
        if nid in self.visiting or nid not in self.nodes:
            raise ValueError("Grafo ciclico o riferimento a un nodo mancante.")
        self.visiting.add(nid)
        node = self.nodes[nid]
        op = node.operation
        parents = [self.evaluate(p) for p in node.parents]
        if op.kind == "source":
            if parents:
                raise ValueError("Una sorgente non può avere genitori.")
            scope = Scope(self.source(op.filters), op.mode)
        elif op.kind in ("union", "intersection", "difference", "compare"):
            if len(parents) < 2:
                raise ValueError("Seleziona almeno due nodi.")
            ids = set(parents[0].posts)
            for parent in parents[1:]:
                if op.kind == "intersection": ids &= parent.posts
                elif op.kind == "difference": ids -= parent.posts
                else: ids |= parent.posts
            # Explicit post-level convergence: optional unit-level on common index.
            if op.granularity != "post" and op.kind != "compare":
                if any(p.mode != op.mode for p in parents):
                    raise ValueError("La convergenza di unità richiede lo stesso indice.")
                sets = [{u for u, _ in self.units(p, op.granularity)} for p in parents]
                units = set(sets[0])
                for other in sets[1:]:
                    if op.kind == "intersection": units &= other
                    elif op.kind == "difference": units -= other
                    else: units |= other
                idx = self.index(op.mode)
                ids = {s.records[i]["post_id"] for u in units for s,i in [idx.unit(u)]}
                scope = Scope(ids, op.mode, op.granularity, units, {op.granularity: units})
            else:
                scope = Scope(ids, op.mode)
        else:
            if len(parents) != 1:
                raise ValueError("L'operazione richiede esattamente un nodo di partenza.")
            parent = parents[0]
            scope = parent
            if op.kind == "expand":
                # Explicitly leave the previous post population, keeping selected facets.
                scope = Scope(self.source(op.filters), op.mode)
                if op.anchor:
                    parent = scope
            if op.kind == "concept" or (op.kind == "expand" and op.anchor):
                if not op.anchor:
                    raise ValueError("Scegli un concetto reale dall'indice.")
                idx = self.index(op.mode)
                anchor, i = idx.unit(op.anchor)
                normalized = anchor.records[i]["normalized"]
                scores = None if op.exact else idx.scores(op.anchor)
                found = defaultdict(set)
                posts_by_kind = defaultdict(set)
                if parent.mode != op.mode and not op.context and (parent.kind != "post" or parent.matches):
                    raise ValueError("Cambiare indice richiede un nuovo contesto di post.")
                for key, shard in idx.shards.items():
                    prior = None if op.context else (parent.units if parent.kind == shard.kind else (parent.matches or {}).get(shard.kind))
                    for j in range(len(shard.records)) if op.exact else np.flatnonzero(scores[key] >= op.threshold):
                        r = shard.records[j]
                        uid = shard.uid(j)
                        if r["post_id"] not in parent.posts or (prior is not None and uid not in prior):
                            continue
                        if op.exact and (shard.kind != anchor.kind or r["normalized"] != normalized):
                            continue
                        found[shard.kind].add(uid)
                        posts_by_kind[shard.kind].add(r["post_id"])
                ids = set().union(*posts_by_kind.values()) if posts_by_kind else set()
                kind = op.granularity
                if kind != "post":
                    ids = posts_by_kind[kind]
                scope = Scope(ids, op.mode, kind, None if kind == "post" else found[kind],
                              {k: found[k] for k in ("sentence", "keyphrase")})
            elif op.kind == "units":
                if op.granularity == "post":
                    mode = op.mode if "mode" in op.model_fields_set else parent.mode
                    if parent.mode != mode and parent.matches and not op.context:
                        raise ValueError("Per cambiare indice scegli tutto il contesto dei post.")
                    scope = Scope(parent.posts, mode, matches=parent.matches if parent.mode == mode and not op.context else None)
                else:
                    if parent.mode != op.mode and not op.context:
                        raise ValueError("Per cambiare indice scegli 'tutte le unità dei post'.")
                    source = Scope(parent.posts, op.mode, parent.kind, parent.units, parent.matches)
                    rows = list(self.units(source, op.granularity, op.context))
                    units = {uid for uid, _ in rows}
                    scope = Scope({r["post_id"] for _, r in rows}, op.mode, op.granularity, units,
                                  {**(parent.matches or {}), op.granularity: units} if parent.mode == op.mode else {op.granularity: units})
            elif op.kind == "atlas":
                if op.rectangle is not None:
                    a,b,c,d = op.rectangle
                    if not all(np.isfinite(op.rectangle)) or a>b or c>d:
                        raise ValueError("Regione non valida.")
                scope = parent.restrict(self.atlas(op.layer).membership(None, None, op.rectangle))
            elif op.kind == "lab":
                self.annotations(op.run_id)
            elif op.kind == "similarity":
                # Similarity uses available keyphrases; no synthetic zero vectors.
                coverage = {r["post_id"] for _, r in self.units(parent, "keyphrase", True)}
                scope = parent.restrict(coverage)
            if op.kind == "expand" and not op.anchor and not op.facets and not op.filters.is_filtered():
                raise ValueError("Espansione: specifica almeno un criterio.")
        for facet in op.facets:
            scope = self.facet(scope, facet)
        self.memo[nid] = scope
        self.visiting.remove(nid)
        return scope

    def group(self, scope, op):
        self.metadata(scope.posts)
        counts, posts, labels = Counter(), defaultdict(set), {}
        def add(pid, record=None):
            left = self.values(scope, pid, op.dimension, op, record)
            right = self.values(scope, pid, op.split, op, record) if op.split else [(None,None)]
            for k, label in left:
                for s, slabel in right:
                    key = (k,s)
                    counts[key] += 1
                    posts[key].add(pid)
                    labels[key] = (label,slabel)
        if scope.kind == "post":
            for pid in scope.posts:
                # A cross-tab of units counts actual occurrences when explicitly selected
                # as the unit of analysis; otherwise each post contributes once per cell.
                add(pid)
        else:
            for _, r in self.units(scope, scope.kind):
                add(r["post_id"], r)
        def facet(dim, k):
            return Facet(dimension=dim, values=[k], mode=scope.mode, layer=op.layer, run_id=op.run_id)
        ordered = sorted(counts, key=lambda k: (-counts[k], k[0], k[1] or ""))
        anchor_dim = op.dimension if op.dimension in ("keyphrase","sentence") else op.split if op.split in ("keyphrase","sentence") else None
        anchors = {}
        if anchor_dim:
            for uid,record in self.units(scope,anchor_dim):
                anchors.setdefault(record["normalized"],uid)
        rows = [Row(key=k, label=labels[k,s][0], split_key=s, split_label=labels[k,s][1],
                    count=counts[k,s], posts=len(posts[k,s]),
                    anchor=anchors.get(k if anchor_dim==op.dimension else s),
                    facets=[facet(op.dimension,k)] + ([facet(op.split,s)] if op.split else []))
                for k,s in ordered[:op.limit]]
        return rows, len(ordered)

    def similarity(self, scope, op):
        self.metadata(scope.posts)
        vectors = defaultdict(Counter)
        members = defaultdict(set)
        labels = {}
        for _, record in self.units(scope, "keyphrase", True):
            pid = record["post_id"]
            for key, label in self.values(scope, pid, op.dimension, op):
                vectors[key][record["normalized"]] += 1
                members[key].add(pid)
                labels[key] = label
        keys = sorted(vectors, key=lambda k: (-len(members[k]),k))[:min(op.limit,30)]
        norms = {k:sqrt(sum(v*v for v in vectors[k].values())) for k in keys}
        rows = []
        for i,k in enumerate(keys):
            for s in keys[i+1:]:
                dot = sum(v*vectors[s].get(term,0) for term,v in vectors[k].items())
                rows.append(Row(key=k,label=labels[k],split_key=s,split_label=labels[s],
                    count=len(members[k]|members[s]),posts=len(members[k]|members[s]),
                    value=dot/(norms[k]*norms[s]),
                    facets=[Facet(dimension=op.dimension,values=[k,s],mode=scope.mode,layer=op.layer)]))
        return sorted(rows,key=lambda row: -row.value), len(vectors)

    def source_result(self, op: Operation) -> dict:
        where, params = compile_filter(op.filters)
        started = perf_counter()
        logger.info("Canvas: aggregazione SQL sorgente")
        page = self.graph.page
        with self.engine.cursor() as cursor:
            groups = cursor.execute(f"""SELECT p.party,count(*) FROM posts p
                WHERE {where} GROUP BY p.party
                ORDER BY count(*) DESC, coalesce(p.party,'unknown')""", params).fetchall()
            ids = [r[0] for r in cursor.execute(f"""SELECT p.id FROM posts p
                WHERE {where} ORDER BY p.id LIMIT 15 OFFSET ?""",
                [*params,(page-1)*15]).fetchall()]
        population = sum(n for _,n in groups)
        rows = [Row(key=str(party) if party is not None else "unknown",
                    label=str(party) if party is not None else "Non disponibile",
                    count=n, posts=n, facets=[Facet(dimension="party",
                    values=[str(party) if party is not None else "unknown"],mode=op.mode)])
                for party,n in groups[:15]]
        logger.info("Canvas: aggregazione SQL pronta (%d post, %.2fs)",population,perf_counter()-started)
        records = posts_by_id(self.engine,ids)
        logger.info("Canvas: evidenze sorgente pronte (%.2fs)",perf_counter()-started)
        return {"posts":population,"unit_count":None,"granularity":"post","mode":op.mode,
                "rows":rows,"total_groups":len(groups),"evidence":[],"records":records,
                "atlas":None,"concept":None,"snapshot":self.engine.core.revision,"page":page,
                "coverage":population,"parent_posts":[]}

    def result(self):
        node = self.nodes.get(self.graph.target)
        if node is None:
            raise ValueError("Nodo di destinazione non presente.")
        op = node.operation
        if op.kind == "source" and not node.parents and not op.facets:
            return self.source_result(op)
        scope = self.evaluate(self.graph.target)
        logger.info("Canvas: selezione pronta (%d post), calcolo %s",len(scope.posts),op.kind)
        rows, total, atlas, concept = [], 0, None, None
        if op.kind in ("group", "lab"):
            group_op = op.model_copy(update={"dimension":"annotation"}) if op.kind == "lab" else op
            rows,total = self.group(scope,group_op)
        elif op.kind == "similarity":
            rows,total = self.similarity(scope,op)
        elif op.kind == "compare":
            for p in node.parents:
                s = self.memo[p]; rows.append(Row(key=p,label=self.nodes[p].title or p,count=len(s.posts),posts=len(s.posts),parent=p))
            total = len(rows)
        elif op.kind == "atlas":
            atlas = self.atlas(op.layer).query(self.engine,FilterSpec(),allowed_ids=scope.posts)
        elif op.kind == "concept":
            concept = self.index(op.mode).query(self.engine,FilterSpec(),op.anchor,op.threshold,op.exact,
                evidence_kind="sentence",allowed_ids=scope.posts)
            rows,total = self.group(scope,op.model_copy(update={"dimension":"keyphrase","split":"hate","limit":40}))
        else:
            rows,total = self.group(scope,op.model_copy(update={"dimension":"party","split":None,"limit":15}))
        page = self.graph.page
        unit_count = None
        evidence = []
        if scope.kind != "post":
            self.metadata(scope.posts)
            unit_count = 0
            for uid,r in self.units(scope,scope.kind):
                unit_count += 1
                if (page-1)*15 < unit_count <= page*15:
                    meta = self._metadata[r["post_id"]]
                    evidence.append({"id":uid,"post_id":r["post_id"],"text":r["text"],"name":meta["name"],
                                     "party":meta["party"],"hate":meta["hate"],"sentiment":meta["sentiment"]})
        logger.info("Canvas: aggregazioni pronte, lettura evidenze")
        posts = posts_by_id(self.engine,sorted(scope.posts)[(page-1)*15:page*15])
        return {"posts":len(scope.posts),"unit_count":unit_count,"granularity":scope.kind,"mode":scope.mode,
                "rows":rows,"total_groups":total,"evidence":evidence,"records":posts,"atlas":atlas,"concept":concept,
                "snapshot":self.engine.core.revision,"page":page,
                "coverage":len(scope.posts),"parent_posts":[len(self.memo[p].posts) for p in node.parents]}
