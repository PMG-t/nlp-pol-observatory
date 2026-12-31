import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from fastapi.testclient import TestClient

from observatory.corpus.sources import LocalSource
from observatory.main import create_app
from observatory.semantic.concepts import ConceptIndex, MODEL, DATASET_VERSION, DIMENSIONS, saliency_rows, build_units


def write(path,rows):
    pq.write_table(pa.Table.from_pylist(rows),path)
    return path


def vector(x,y=0):
    return [float(x),float(y)]+[0.]*(DIMENSIONS-2)


def test_occurrence_index_and_synchronized_api(engine,database,tmp_path):
    def phrase(pid,text,v):
        return {"post__id":pid,"keyphrases_keyphrase":text,"keyphrases_embedding":v,
                "embedding_model":MODEL,"dataset_version":DATASET_VERSION}
    def sentence(pid,text,v,pos=0):
        return {"post__id":pid,"embeddings_sentences_sentence":text,"embeddings_sentences_embedding":v,
                "embeddings_sentences_sentence_idx":pos,"embedding_model":MODEL,"dataset_version":DATASET_VERSION}
    phrases=write(tmp_path/"phrases.parquet",[
        phrase("new","Lavoro",vector(1)),phrase("b1","Lavoratori",vector(.9,.2)),
        phrase("new","Clima",vector(0,1)),phrase("collab-a","Clima",vector(0,1)),
        phrase("old","Lavoro",vector(1)), # discarded observation
        {**phrase("new","Altro modello",vector(1)),"embedding_model":"incompatible"},
    ])
    sentences=write(tmp_path/"sentences.parquet",[
        sentence("new","Il lavoro in città",vector(.95,.1)),sentence("b1","Tutela del lavoro",vector(.9,.1)),
        sentence("new","Il clima cambia",vector(0,1),1),sentence("collab-a","Ambiente",vector(0,1)),
    ])
    core={}
    for kind in ("sentiment","hate_speech"):
        path=write(tmp_path/f"{kind}.parquet",[
            {"post__id":p,f"{kind}_saliency_term":word,f"{kind}_saliency_score":score,"dataset_version":DATASET_VERSION}
            for p,word,score in [("new","lavoro",.2),("new","lavoro",.4),("b1","tutela",.9),("old","lavoro",1.)]
        ])
        core[f"post_{kind}_saliency"]=[path]
    engine.core=LocalSource(core,revision="concept-core")
    engine.embeddings=LocalSource({"post_keyphrase_embeddings":[phrases],"post_sentence_embeddings":[sentences]},revision="concept-emb")
    service=ConceptIndex(tmp_path,True)
    service.build(engine); service.state="ready"
    app=create_app(engine=engine,database=database);app.state.concepts["preview"]=service
    client=TestClient(app)
    hits=client.post("/api/v1/concepts/search",json={"q":"lavoro"}).json()
    assert len(hits)==1 and hits[0]["posts"]==1
    anchor=hits[0]["id"]
    payload={"anchor":anchor,"threshold":.7}
    r=client.post("/api/v1/concepts/query",json=payload)
    assert r.status_code==200,r.text
    data=r.json()
    assert data["matched_posts"]==2
    assert data["sentences"]==2 and data["context_sentences"]==3
    assert data["keyphrases"]==2 and data["context_keyphrases"]==3
    assert sum(g["posts"] for g in data["parties"])==2
    assert sum(data["sentiment"].values())+data["sentiment_unknown"]==2
    assert {g["text"] for g in data["related"]}=={"Lavoro","Lavoratori"}
    assert "Clima" in {g["text"] for g in data["cooccurring"]}
    assert {item["post_id"] for item in data["evidence"]}=={"new","b1"}
    assert next(item for item in data["evidence"] if item["post_id"]=="new")["saliency"]["sentiment"][0]["in_unit"]
    sal=next(w for w in data["saliency"]["post_sentiment"] if w["term"]=="lavoro")
    assert sal["posts"]==1 and np.isclose(sal["score"],.3)
    scoped=client.post("/api/v1/concepts/query",json={**payload,"filters":{"party":["Partito A"]}}).json()
    assert scoped["matched_posts"]==1 and {e["party"] for e in scoped["evidence"]}=={"Partito A"}
    context=client.post("/api/v1/concepts/query",json={**payload,"evidence_scope":"context"}).json()
    assert context["evidence_total"]==3 and sum(not x["semantic_match"] for x in context["evidence"])==1
    exact=client.post("/api/v1/concepts/query",json={**payload,"exact":True}).json()
    assert exact["matched_posts"]==1
    word=client.post("/api/v1/concepts/query",json={**payload,"saliency_filter":{"kind":"sentiment","term":"tutela"}}).json()
    assert word["matched_posts"]==1 and {e["post_id"] for e in word["evidence"]}=={"b1"}
    clima=next(g["id"] for g in data["cooccurring"] if g["text"]=="Clima")
    cross=client.post("/api/v1/concepts/query",json={"anchor":clima,"threshold":.7,"pins":[{"anchor":anchor,"threshold":.7}]}).json()
    assert cross["matched_posts"]==1 and {e["post_id"] for e in cross["evidence"]}=={"new"}
    assert client.post("/api/v1/concepts/query",json={"anchor":"keyphrase:0:-1"}).status_code==422
    # The investigation uses exact post and unit membership across arbitrary branches.
    def node(id, kind, parents=(), **op):
        return {"id":id,"title":id,"parents":list(parents),"operation":{"kind":kind,**op}}
    root=node("root","source")
    concept=node("concept","concept",["root"],anchor=anchor,threshold=.7)
    sentences=node("sentences","units",["concept"],granularity="sentence")
    context=node("context","units",["concept"],granularity="sentence",context=True)
    branches=[root,concept,sentences,context]
    def canvas(target,nodes=branches):
        response=client.post("/api/v1/investigation/evaluate",json={"nodes":nodes,"target":target})
        assert response.status_code==200,response.text
        return response.json()
    assert canvas("sentences")["unit_count"]==2
    assert canvas("context")["unit_count"]==3
    split=node("split","group",["sentences"],dimension="party",split="hate")
    data=canvas("split",branches+[split])
    assert sum(r["count"] for r in data["rows"])==2
    selection=node("selected","filter",["split"],facets=data["rows"][0]["facets"])
    selected=canvas("selected",branches+[split,selection])
    assert selected["posts"]==data["rows"][0]["posts"]
    assert selected["unit_count"]==data["rows"][0]["count"]
    # The visible next node compiles into a scope filter followed by a group.
    # A click on a cross-tab cell must not group authors outside that cell.
    authors=node("authors","group",["selected"],dimension="profile")
    grouped=canvas("authors",branches+[split,selection,authors])
    assert grouped["posts"]==selected["posts"]
    assert sum(r["count"] for r in grouped["rows"])==selected["unit_count"]
    assert {p["party"] for p in grouped["records"]}=={data["rows"][0]["label"]}

    a=node("a","filter",["root"],facets=[{"dimension":"party","values":["Partito A"]}])
    merged=node("merge","intersection",["concept","a"])
    assert canvas("merge",branches+[a,merged])["posts"]==1
    diff=node("diff","difference",["context","sentences"],granularity="sentence")
    leftover=canvas("diff",branches+[diff])
    assert leftover["unit_count"]==1
    assert leftover["evidence"][0]["text"]=="Il clima cambia"
    key=node("key","units",["selected"],granularity="keyphrase",context=True)
    assert canvas("key",branches+[split,selection,key])["unit_count"]>=1
    exact_node=node("exact","concept",["root"],anchor=anchor,exact=True)
    assert canvas("exact",[root,exact_node])["concept"]["sentences"]==0
    # An anchor selected inside a concept graph can explicitly leave its old scope.
    expanded=node("expanded","expand",["a"],anchor=anchor,exact=True,context=True)
    assert canvas("expanded",[root,a,expanded])["posts"]==canvas("exact",[root,exact_node])["posts"]
    cycle=node("cycle","filter",["cycle"])
    assert client.post("/api/v1/investigation/evaluate",json={"nodes":[cycle],"target":"cycle"}).status_code==422
    assert service.excluded==1
    # Stable anchor IDs and vectors after checkpoint reload, including full-mode reuse.
    full=ConceptIndex(tmp_path,False);full.build(engine);full.state="ready"
    assert full.unit(anchor)[0].records[full.unit(anchor)[1]]["text"]=="Lavoro"
    assert np.array_equal(full.shards["keyphrase",0].vectors,service.shards["keyphrase",0].vectors)


def test_comment_saliency_requires_distinct_comment_support(tmp_path):
    records=[]
    for i in range(5):
        records.append({"comment__id":f"c{i}","sentiment_saliency_term":"comune","sentiment_saliency_score":.2,"dataset_version":DATASET_VERSION})
    records.extend({"comment__id":"c0","sentiment_saliency_term":"raro","sentiment_saliency_score":.8,"dataset_version":DATASET_VERSION} for _ in range(20))
    path=write(tmp_path/"comment.parquet",records)
    values=saliency_rows(str(path),"sentiment",{"post"}, {f"c{i}":"post" for i in range(5)})
    assert len(values)==1 and values[0][:2]==["post","comune"]
    assert values[0][3]==5 and "c0" not in repr(values)


def test_canvas_source_is_sql_only_and_busy_is_explicit(engine, database, monkeypatch):
    from observatory.investigation.engine import Investigation
    app = create_app(engine=engine, database=database)
    client = TestClient(app)
    def unexpected(*args):
        raise AssertionError("A plain source must not materialize the whole corpus.")
    monkeypatch.setattr(Investigation, "source", unexpected)
    monkeypatch.setattr(Investigation, "metadata", unexpected)
    payload = {"nodes":[{"id":"root","operation":{"kind":"source",
                "filters":{"party":["Partito A"]}}}],"target":"root"}
    r = client.post("/api/v1/investigation/evaluate", json=payload)
    assert r.status_code == 200,r.text
    data = r.json()
    assert data["posts"] == 2 and data["rows"][0]["count"] == 2
    assert {p["party"] for p in data["records"]} == {"Partito A"}
    app.state.investigation_lock.acquire()
    try:
        busy = client.post("/api/v1/investigation/evaluate", json=payload)
        assert busy.status_code == 409 and busy.json()["code"] == "canvas_busy"
    finally:
        app.state.investigation_lock.release()
    assert client.post("/api/v1/investigation/evaluate", json={**payload,"page":2}).json()["records"] == []
