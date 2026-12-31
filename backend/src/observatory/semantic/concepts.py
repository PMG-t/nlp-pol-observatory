"""Navigation in the original published space of individual sentences/keyphrases.

No generated query vectors, no mixing of model spaces. An anchor is a real
source occurrence; every selection resolves to canonical post IDs. Source
shards are temporary; derived indices are checkpointed independently.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from observatory.corpus.engine import CorpusEngine
from observatory.corpus.filters import FilterSpec, compile_filter
from observatory.corpus.sources import table_urls
from observatory.semantic.layers import local_shard, save_npz, comment_mapping
from observatory.semantic.service import SemanticUnavailable

logger = logging.getLogger(__name__)
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DATASET_VERSION = "0.0.0"
DIMENSIONS = 384
VERSION = "concept-1-occurrence-exact-cosine"
UNITS = {
    "keyphrase": ("post_keyphrase_embeddings", "keyphrases_keyphrase", "keyphrases_embedding", None),
    "sentence": ("post_sentence_embeddings", "embeddings_sentences_sentence", "embeddings_sentences_embedding",
                 "embeddings_sentences_sentence_idx"),
}
KINDS = ("sentiment", "hate_speech")
SENTIMENT = ("positive", "neutral", "negative")
HATE = ("acceptable", "inappropriate", "offensive", "violent")


def norm_text(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", norm_text(text), flags=re.UNICODE))


@dataclass
class UnitShard:
    kind: str
    number: int
    records: list[dict]
    vectors: np.ndarray

    def uid(self, index: int) -> str:
        return f"{self.kind}:{self.number}:{index}"


def build_units(path: str, kind: str, canonical: set[str]) -> tuple[list[dict], np.ndarray, int]:
    _, text_col, vector_col, position = UNITS[kind]
    columns = ["post__id", "embedding_model", "dataset_version", text_col, vector_col]
    if position:
        columns.append(position)
    records, vectors, excluded = [], [], 0
    for batch in pq.ParquetFile(path).iter_batches(columns=columns, batch_size=2048):
        for row in batch.to_pylist():
            if row["post__id"] not in canonical:
                continue
            text = row[text_col]
            raw = row[vector_col]
            if not isinstance(text, str) or not text.strip() or raw is None:
                excluded += 1
                continue
            if (row["embedding_model"], str(row["dataset_version"]), len(raw)) != (MODEL, DATASET_VERSION, DIMENSIONS):
                excluded += 1
                continue
            v = np.asarray(raw, dtype=np.float32)
            n = np.linalg.norm(v)
            if not np.isfinite(v).all() or not np.isfinite(n) or n == 0:
                excluded += 1
                continue
            records.append({"post_id": row["post__id"], "text": text, "normalized": norm_text(text),
                            "position": row[position] if position else None})
            vectors.append(v/n)
    return records, np.stack(vectors) if vectors else np.empty((0, DIMENSIONS), np.float32), excluded


def saliency_rows(path: str, kind: str, canonical: set[str], mapping: dict[str, str] | None = None) -> list:
    """One mean per (post, term, shard). For comments require 5 distinct
    comment IDs *for the term* in the same post/shard. Never persist those IDs.
    Scores are source attributions, not probabilities or token offsets.
    """
    identity = "comment__id" if mapping is not None else "post__id"
    term_col, score_col = f"{kind}_saliency_term", f"{kind}_saliency_score"
    values: dict[tuple[str, str], list] = {}
    for batch in pq.ParquetFile(path).iter_batches(columns=[identity, term_col, score_col, "dataset_version"], batch_size=8192):
        for row in batch.to_pylist():
            ref = row[identity]
            pid = mapping.get(ref) if mapping is not None else ref
            term, score = row[term_col], row[score_col]
            if pid not in canonical or not isinstance(term, str) or not term.strip() or score is None:
                continue
            if str(row["dataset_version"]) != DATASET_VERSION or not np.isfinite(score):
                continue
            word = norm_text(term)
            key = (pid, word)
            item = values.setdefault(key, [0., 0, set() if mapping is not None else None])
            item[0] += float(score)
            item[1] += 1
            if mapping is not None and len(item[2]) < 5:
                item[2].add(ref)
    return [[pid, term, total, count] for (pid, term), (total, count, support) in values.items()
            if mapping is None or len(support) >= 5]


def labels(posts: list[dict]) -> dict:
    s, h = Counter(p["sentiment"] for p in posts), Counter(p["hate"] for p in posts)
    return {"sentiment": {k:s[k] for k in SENTIMENT}, "hate": {k:h[k] for k in HATE},
            "sentiment_unknown": len(posts)-sum(s[k] for k in SENTIMENT),
            "hate_unknown": len(posts)-sum(h[k] for k in HATE)}


class ConceptIndex:
    def __init__(self, root: Path, preview: bool):
        self.root, self.preview = root, preview
        self.lock = threading.Lock()
        self.state, self.phase, self.error = "idle", "Indice non caricato", None
        self.total = self.done = self.excluded = 0
        self.shards: dict[tuple[str,int], UnitShard] = {}
        self.saliency: dict[str, dict[str, dict[str, float]]] = {}
        self.indexed_posts: set[str] = set()
        self.index_id = ""

    def folder(self, engine: CorpusEngine) -> Path:
        identity = f"{VERSION}:{engine.core.repo}:{engine.core.revision}:{engine.embeddings.repo}:{engine.embeddings.revision}"
        return self.root / "concepts" / hashlib.sha256(identity.encode()).hexdigest()[:20]

    def tasks(self, engine: CorpusEngine):
        plan = []
        for kind, (table, *_) in UNITS.items():
            urls = table_urls(engine.embeddings, table)
            plan.extend(("unit",kind,i,url) for i,url in enumerate(urls[:1] if self.preview else urls))
        for kind in KINDS:
            urls = table_urls(engine.core, f"post_{kind}_saliency")
            plan.extend(("saliency",kind,i,url) for i,url in enumerate(urls[:1] if self.preview else urls))
        return plan

    def status(self, engine: CorpusEngine) -> dict:
        marker = self.folder(engine) / ("preview.ready" if self.preview else "full.ready")
        return {"state":self.state,"phase":self.phase,"error":self.error,"done":self.done,"total":self.total,
                "cached":marker.is_file(), "mode":"preview" if self.preview else "full",
                "keyphrases":sum(len(s.records) for s in self.shards.values() if s.kind=="keyphrase"),
                "sentences":sum(len(s.records) for s in self.shards.values() if s.kind=="sentence"),
                "indexed_posts":len(self.indexed_posts)}

    def start(self, engine: CorpusEngine) -> dict:
        with self.lock:
            if self.state not in ("loading","ready"):
                self.state, self.phase, self.error = "loading", "Preparazione", None
                threading.Thread(target=self._run,args=(engine,),daemon=True,name="concept-index").start()
        return self.status(engine)

    def _run(self, engine):
        try:
            self.build(engine)
            self.state,self.phase = "ready","Indice pronto"
        except Exception as exc:
            logger.exception("Concept index failed")
            self.state,self.error = "error", f"{type(exc).__name__}: {str(exc)[:350]}"

    def build(self, engine: CorpusEngine):
        folder = self.folder(engine)
        folder.mkdir(parents=True,exist_ok=True)
        for temp in folder.glob("*.download"):
            temp.unlink(missing_ok=True)
        canonical = {r[0] for r in engine.cursor().execute("SELECT id FROM posts").fetchall()}
        tasks = self.tasks(engine)
        self.total,self.done = len(tasks),0
        shards = {}
        merged = {kind:defaultdict(dict) for kind in KINDS}
        excluded = 0
        for category,kind,i,url in tasks:
            self.phase = f"{'Vettori' if category=='unit' else 'Saliency'} · {kind} · file {i+1}"
            checkpoint = folder / f"{category}-{kind}-{i:03d}.npz"
            if not checkpoint.exists():
                with local_shard(url,folder) as path:
                    if category=="unit":
                        rec,vectors,bad = build_units(path,kind,canonical)
                        save_npz(checkpoint,meta=json.dumps(rec,ensure_ascii=False),vectors=vectors,excluded=bad)
                    else:
                        save_npz(checkpoint,meta=json.dumps(saliency_rows(path,kind,canonical),ensure_ascii=False))
            with np.load(checkpoint,allow_pickle=False) as data:
                rec = json.loads(str(data["meta"]))
                if category=="unit":
                    shards[kind,i] = UnitShard(kind,i,rec,data["vectors"])
                    excluded += int(data["excluded"])
                else:
                    for pid,term,total,count in rec:
                        old = merged[kind][pid].get(term,(0.,0))
                        merged[kind][pid][term] = (old[0]+total,old[1]+count)
            self.done += 1
        self.saliency = {k:{pid:{term:s/n for term,(s,n) in terms.items()} for pid,terms in by_post.items()}
                         for k,by_post in merged.items()}
        self.shards,self.excluded = shards,excluded
        self.indexed_posts = {r["post_id"] for shard in shards.values() for r in shard.records}
        if not self.indexed_posts:
            raise ValueError("Nessuna unità valida collegata ai post canonici.")
        self.index_id = folder.name
        (folder/("preview.ready" if self.preview else "full.ready")).touch()

    def ready(self):
        if self.state != "ready":
            raise SemanticUnavailable("Costruisci prima l'indice dei concetti.")

    def unit(self, uid: str) -> tuple[UnitShard,int]:
        try:
            kind, number, idx = uid.split(":")
            shard = self.shards[kind,int(number)]
            i = int(idx)
            if i < 0 or i >= len(shard.records):
                raise ValueError()
            return shard,i
        except (KeyError,ValueError):
            raise ValueError("Unità non presente nell'indice selezionato.") from None

    def posts(self, engine: CorpusEngine, filters: FilterSpec, hate: str | None = None) -> dict[str,dict]:
        where,params = compile_filter(filters)
        rows = engine.cursor().execute(
            f"""SELECT p.id,p.profile_id,coalesce(pr.name,p.author),p.party,p.sentiment,p.hate_label,
              strftime(p.published_at,'%Y-%m-%d'),p.sentiment_positive,p.sentiment_neutral,p.sentiment_negative,
              p.hate_speech_acceptable,p.hate_speech_inappropriate,p.hate_speech_offensive,p.hate_speech_violent
              FROM posts p LEFT JOIN profiles pr ON p.profile_id=pr.id WHERE {where}""",params).fetchall()
        def valid_label(label, scores):
            return label if all(v is not None and np.isfinite(float(v)) for v in scores) else None
        result = {}
        for r in rows:
            sentiment,h = valid_label(r[4],r[7:10]),valid_label(r[5],r[10:14])
            if hate and h!=hate:
                continue
            result[r[0]] = {"post_id":r[0],"profile_id":r[1],"name":r[2],"party":r[3],"sentiment":sentiment,
                            "hate":h,"date":r[6],"sentiment_scores":dict(zip(SENTIMENT,[float(v) if v is not None and np.isfinite(float(v)) else None for v in r[7:10]])),
                            "hate_scores":dict(zip(HATE,[float(v) if v is not None and np.isfinite(float(v)) else None for v in r[10:14]]))}
        return result

    def search(self, engine, filters, q: str, kind: str, limit: int = 30):
        self.ready()
        allowed = self.posts(engine,filters)
        query = norm_text(q)
        if kind=="sentence" and not query:
            return []
        groups = {}
        for shard in self.shards.values():
            if shard.kind != kind:
                continue
            for i,r in enumerate(shard.records):
                if r["post_id"] not in allowed or query not in r["normalized"]:
                    continue
                group = groups.setdefault(r["normalized"],{"id":shard.uid(i),"text":r["text"],"kind":kind,"posts":set()})
                group["posts"].add(r["post_id"])
        return [{**g,"posts":len(g["posts"])} for g in sorted(groups.values(),
                 key=lambda g:(norm_text(g["text"])!=query,-len(g["posts"]),g["text"]))[:limit]]

    def scores(self, uid: str):
        shard,i = self.unit(uid)
        anchor = shard.vectors[i]
        with threadpool_limits(limits=2):
            return {(s.kind,s.number):np.clip(s.vectors @ anchor,-1.,1.) for s in self.shards.values()}

    def membership(self, uid, threshold, exact, allowed, scores=None) -> set[str]:
        shard,i = self.unit(uid)
        normalized = shard.records[i]["normalized"]
        if scores is None:
            scores = self.scores(uid)
        found = set()
        for key,s in self.shards.items():
            for j in np.flatnonzero(scores[key]>=threshold) if not exact else range(len(s.records)):
                r = s.records[j]
                if r["post_id"] in allowed and (not exact or (s.kind==shard.kind and r["normalized"]==normalized)):
                    found.add(r["post_id"])
        return found

    def query(self, engine, filters, anchor, threshold, exact=False, pins=(), hate=None,
              saliency_filter=None, page=1, evidence_kind="sentence", comment_saliency=None, evidence_scope="similar", allowed_ids=None):
        self.ready()
        posts = self.posts(engine,filters,hate)
        base = set(posts) & self.indexed_posts
        if allowed_ids is not None:
            base &= allowed_ids
        if saliency_filter:
            source,kind,term = saliency_filter
            lookup = self.saliency if source=="post" else comment_saliency
            if lookup is None:
                raise SemanticUnavailable("Costruisci prima le saliency delle reazioni.")
            base &= {pid for pid,terms in lookup[kind].items() if term in terms}
        for pin in pins:
            base &= self.membership(pin["anchor"],pin["threshold"],pin["exact"],base)
        anchor_shard,anchor_i = self.unit(anchor)
        anchor_record = anchor_shard.records[anchor_i]
        scores = self.scores(anchor)
        selected = self.membership(anchor,threshold,exact,base,scores)
        context = [posts[pid] for pid in sorted(selected)]
        # Keep concept anchor even when ordinary filters exclude its source post:
        # it is a fixed search reference, not an extra observation.
        unit_counts = Counter()
        context_counts = Counter()
        related: dict[str,dict] = {}
        co: dict[str,dict] = {}
        evidence = []
        for key,shard in self.shards.items():
            sims = scores[key]
            for i,r in enumerate(shard.records):
                pid = r["post_id"]
                if pid not in selected:
                    continue
                sim = float(sims[i])
                context_counts[shard.kind]+=1
                match = (shard.kind==anchor_shard.kind and r["normalized"]==anchor_record["normalized"]) if exact else sim >= threshold
                if shard.kind=="keyphrase":
                    group = co.setdefault(r["normalized"],{"id":shard.uid(i),"text":r["text"],"similarity":sim,"posts":set(),"occurrences":0})
                    group["posts"].add(pid); group["occurrences"] += 1
                    if sim > group["similarity"]:
                        group.update(id=shard.uid(i),similarity=sim,text=r["text"])
                    if match:
                        group = related.setdefault(r["normalized"],{"id":shard.uid(i),"text":r["text"],"similarity":sim,"posts":set(),"occurrences":0})
                        group["posts"].add(pid); group["occurrences"]+=1
                        if sim>group["similarity"]:
                            group.update(id=shard.uid(i),similarity=sim,text=r["text"])
                if match:
                    unit_counts[shard.kind] += 1
                if shard.kind==evidence_kind and (match or evidence_scope=="context"):
                    evidence.append((sim,shard.kind,shard.number,i,match))
        def summarize(group):
            ids = group["posts"]
            return {**group,"posts":len(ids),**labels([posts[p] for p in ids])}
        related_list = [summarize(g) for g in sorted(related.values(),key=lambda g:(-g["similarity"],-len(g["posts"]),g["text"]))[:35]]
        co_list = [summarize(g) for g in sorted(co.values(),key=lambda g:(-len(g["posts"]),-g["similarity"],g["text"]))[:35]]
        # Small local projection and direct relationships between candidate
        # keyphrases. The anchor stays fixed in the original vector space.
        candidates={g["id"]:g for g in related_list+co_list if g["id"]!=anchor}
        node_ids=[anchor,*candidates]
        vecs=np.stack([self.unit(uid)[0].vectors[self.unit(uid)[1]] for uid in node_ids])
        centered=vecs-vecs[0]
        if len(vecs)>1:
            with threadpool_limits(limits=2):
                _,_,basis=np.linalg.svd(vecs-vecs.mean(axis=0),full_matrices=False)
            xy=centered@basis[:2].T
            if xy.shape[1]<2: xy=np.pad(xy,((0,0),(0,2-xy.shape[1])))
            # Fix arbitrary SVD signs for a stable view.
            for axis in range(2):
                j=int(np.argmax(np.abs(xy[:,axis])))
                if xy[j,axis]<0: xy[:,axis]*=-1
        else:
            xy=np.zeros((1,2))
        positions={uid:{"x":float(x),"y":float(y)} for uid,(x,y) in zip(node_ids,xy)}
        relations={}
        sims=vecs@vecs.T
        for i in range(1,len(node_ids)):
            uid=node_ids[i]
            key=norm_text(candidates[uid]["text"])
            member_posts=co[key]["posts"]
            near=sorted((j for j in range(1,len(node_ids)) if j!=i),key=lambda j:(-float(sims[i,j]),node_ids[j]))[:2]
            for j in near:
                if sims[i,j]>=threshold:
                    a,b=sorted((uid,node_ids[j]))
                    relations[a,b,"similar"]={"source":a,"target":b,"kind":"similar","value":float(np.clip(sims[i,j],-1,1))}
            together=[(len(member_posts & co[norm_text(candidates[node_ids[j]]["text"])]["posts"]),j)
                      for j in range(1,len(node_ids)) if j!=i]
            if together:
                n,j=max(together)
                if n>0:
                    a,b=sorted((uid,node_ids[j]))
                    relations[a,b,"cooccurrence"]={"source":a,"target":b,"kind":"cooccurrence","value":float(n)}
        evidence.sort(key=lambda t:(not t[4],-t[0],t[1],t[2],t[3]))
        items=[]
        for sim,kind,number,i,match in evidence[(page-1)*25:page*25]:
            shard=self.shards[kind,number]; r=shard.records[i]
            item={**posts[r["post_id"]],"id":shard.uid(i),"kind":kind,"text":r["text"],"position":r["position"],"similarity":round(sim,5),"semantic_match":bool(match)}
            normalized=norm_text(r["text"])
            item["saliency"]={k:[{"term":term,"score":score,"in_unit":bool(tokens(term)) and bool(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",normalized))}
                              for term,score in sorted(self.saliency[k].get(r["post_id"],{}).items(),key=lambda t:-abs(t[1]))[:40]]
                              for k in KINDS}
            items.append(item)
        authors=defaultdict(list); parties=defaultdict(list)
        for p in context:
            parties[p["party"]].append(p)
            if p["profile_id"]:
                authors[p["profile_id"]].append(p)
        groups=lambda d,name: [{"id":key,"name":v[0][name],"party":v[0]["party"],"posts":len(v),**labels(v)}
                                for key,v in sorted(d.items(),key=lambda kv:(-len(kv[1]),kv[0]))]
        saliency={}
        coverage={}
        for source,lookup in (("post",self.saliency),("comments",comment_saliency)):
            if lookup is None:
                continue
            for kind in KINDS:
                name=f"{source}_{kind}"
                means=defaultdict(list)
                covered=0
                for pid in selected:
                    terms=lookup[kind].get(pid,{})
                    if terms: covered+=1
                    for term,score in terms.items(): means[term].append(score)
                coverage[name]=covered
                ranked=[{"term":t,"posts":len(v),"score":float(np.mean(v)),"mean_abs":float(np.mean(np.abs(v)))} for t,v in means.items()]
                frequent=sorted(ranked,key=lambda w:(-w["posts"],-w["mean_abs"],w["term"]))[:50]
                intense=sorted(ranked,key=lambda w:(-w["mean_abs"],-w["posts"],w["term"]))[:50]
                saliency[name]=list({w["term"]:w for w in frequent+intense}.values())
        return {"anchor":{"id":anchor,"kind":anchor_shard.kind,"text":anchor_record["text"],"post_id":anchor_record["post_id"]},
                "index_id":self.index_id,"model":MODEL,"dataset_version":DATASET_VERSION,"snapshot":engine.core.revision,
                "embedding_snapshot":engine.embeddings.revision,"mode":"preview" if self.preview else "full",
                "excluded":self.excluded,"scope_posts":len(base),"population":len(posts),"indexed_posts":len(self.indexed_posts),
                "matched_posts":len(selected),"keyphrases":unit_counts["keyphrase"],"sentences":unit_counts["sentence"],
                "context_keyphrases":context_counts["keyphrase"],"context_sentences":context_counts["sentence"],
                "related":related_list,"cooccurring":co_list,"positions":positions,"relations":list(relations.values()),"authors":groups(authors,"name"),"parties":groups(parties,"party"),
                **labels(context),"evidence":items,"evidence_total":len(evidence),"page":page,
                "saliency":saliency,"saliency_coverage":coverage}


class CommentSaliency:
    """Optional privacy-preserving term aggregates, independent of vector index."""
    def __init__(self,root):
        self.root=root
        self.state,self.phase,self.error="idle","Non costruito",None
        self.done=self.total=0
        self.data=None

    def folder(self,engine):
        return ConceptIndex(self.root,False).folder(engine)/"comment-saliency"

    def status(self,engine):
        return {"state":self.state,"phase":self.phase,"error":self.error,"done":self.done,"total":self.total,
                "cached":(self.folder(engine)/"ready").is_file()}

    def start(self,engine):
        if self.state not in ("loading","ready"):
            self.state,self.error="loading",None
            threading.Thread(target=self._run,args=(engine,),daemon=True,name="concept-comment-saliency").start()
        return self.status(engine)

    def _run(self,engine):
        try:
            folder=self.folder(engine); folder.mkdir(parents=True,exist_ok=True)
            for stale in folder.glob("*.download"): stale.unlink(missing_ok=True)
            canonical={r[0] for r in engine.cursor().execute("SELECT id FROM posts").fetchall()}
            plan=[(kind,i,url) for kind in KINDS for i,url in enumerate(table_urls(engine.core,f"comment_{kind}_saliency"))]
            self.total,self.done=len(plan),0
            mapping=None
            if any(not (folder/f"{kind}-{i:03d}.npz").exists() for kind,i,_ in plan):
                self.phase="Join temporaneo commenti → post canonici"
                mapping=comment_mapping(engine,canonical,folder)
            merged={k:defaultdict(dict) for k in KINDS}
            for kind,i,url in plan:
                self.phase=f"Aggregazione commenti · {kind} · file {i+1}"
                part=folder/f"{kind}-{i:03d}.npz"
                if not part.exists():
                    with local_shard(url,folder) as path:
                        save_npz(part,meta=json.dumps(saliency_rows(path,kind,canonical,mapping),ensure_ascii=False))
                with np.load(part,allow_pickle=False) as d:
                    for pid,term,total,count in json.loads(str(d["meta"])):
                        old=merged[kind][pid].get(term,(0.,0));merged[kind][pid][term]=(old[0]+total,old[1]+count)
                self.done+=1
            self.data={k:{pid:{t:s/n for t,(s,n) in terms.items()} for pid,terms in by_post.items()} for k,by_post in merged.items()}
            (folder/"ready").touch()
            self.state,self.phase="ready","Saliency aggregate pronte"
        except Exception as exc:
            logger.exception("Comment saliency failed")
            self.state,self.error="error",f"{type(exc).__name__}: {str(exc)[:350]}"
