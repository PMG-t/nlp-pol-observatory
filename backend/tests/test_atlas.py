"""Contract tests: all semantic panels and citations operate on the exact same subset."""
import numpy as np
from fastapi.testclient import TestClient

from observatory.main import create_app
from observatory.semantic.atlas import AtlasService, keywords


def ready_atlas(tmp_path):
    atlas = AtlasService(tmp_path)
    atlas.state = "ready"
    atlas.data = {
        "atlas_id": "test", "model": "fixture", "dataset_version": "test", "dimensions": 2,
        "snapshot": "test", "embedding_snapshot": "test", "candidate_count": 4,
        "method": "test", "seed": 42, "keywords": {"0": ["lavoro"], "1": ["clima"]},
        "ids": np.array(["new", "b1", "collab-a", "collab-b"]),
        "coords": np.array([[0, 0], [1, 1], [2, 2], [3, 3]], dtype=float),
        "vectors": np.array([[1, 0], [0.8, 0.6], [0, 1], [0, 1]], dtype=float),
        "labels": np.array([0, 0, 1, 1]),
    }
    return atlas


def test_atlas_scope_is_single_intersection(engine, database, tmp_path):
    app = create_app(engine=engine, database=database)
    app.state.atlas = ready_atlas(tmp_path)
    client = TestClient(app)
    url = "/api/v1/semantic/atlas/query"
    all_data = client.post(url, json={}).json()
    assert all_data["selected_count"] == 4
    assert sum(c["count"] for c in all_data["clusters"]) == 4
    assert len(all_data["links"]) == 1
    filtered = client.post(url, json={"filters": {"party": ["Partito A"]}}).json()
    assert filtered["population"] == filtered["matched_count"] == filtered["selected_count"] == 2
    assert {p["party"] for p in filtered["points"] + filtered["evidence"]} == {"Partito A"}
    assert sum(c["count"] for c in filtered["clusters"]) == 2
    assert filtered["bounds"] == all_data["bounds"]
    subset = client.post(url, json={"filters": {"party": ["Partito A"]}, "cluster": 0,
                                    "region": ["new", "b1", "old"]}).json()
    assert [p["id"] for p in subset["points"]] == ["new"]
    assert [p["id"] for p in subset["evidence"]] == ["new"]
    assert not subset["links"]
    empty = client.post(url, json={"filters": {"party": ["Partito B"]}, "region": ["new"]}).json()
    assert empty["selected_count"] == 0 and not empty["points"] and not empty["evidence"]
    assert empty["population"] == 2


def test_focus_ranks_only_visible_original_vectors(engine, tmp_path):
    atlas = ready_atlas(tmp_path)
    from observatory.corpus.filters import FilterSpec
    r = atlas.query(engine, FilterSpec(party=["Partito A"]), focus="new")
    assert [p["id"] for p in r["evidence"]] == ["collab-a"]
    assert r["evidence"][0]["similarity"] == 0
    assert r["selected_count"] == 2
    # ID outside scope must not serve as a hidden anchor.
    other = atlas.query(engine, FilterSpec(party=["Partito A"]), focus="b1")
    assert {p["id"] for p in other["evidence"]} == {"new", "collab-a"}


def test_keyword_names_derive_from_cluster_text():
    terms = keywords(["lavoro fabbrica", "lavoro fabbrica", "clima ambiente", "clima ambiente"],
                     np.array([0,0,1,1]))
    assert "lavoro" in terms["0"] and "ambiente" in terms["1"]


def test_atlas_build_uses_canonical_ids_and_reloads_checkpoint(engine, tmp_path, monkeypatch):
    import pyarrow as pa
    import pyarrow.parquet as pq
    from observatory.corpus.sources import LocalSource
    from observatory.semantic import atlas as module

    cursor = engine.cursor()
    cursor.execute("""INSERT INTO posts BY NAME
        SELECT posts.* REPLACE ('extra-' || i AS id, 'test caption lavoro' AS caption)
        FROM posts CROSS JOIN range(25) AS t(i) WHERE id = 'new'""")
    ids = [row[0] for row in cursor.execute("SELECT id FROM posts ORDER BY id").fetchall()]
    # 'old' is a non-canonical observation. The alternate space and conflicting duplicate
    # must not silently become part of the projected sample.
    records = [{"post__id": pid, "embedding_model": "one", "dataset_version": "v1",
                "embeddings_caption": [1.0, float(i+1)]} for i,pid in enumerate(ids)]
    records.extend([
        {"post__id": "old", "embedding_model": "one", "dataset_version": "v1", "embeddings_caption": [1., 1.]},
        {"post__id": "new", "embedding_model": "one", "dataset_version": "v1", "embeddings_caption": [9., 9.]},
        {"post__id": "b1", "embedding_model": "two", "dataset_version": "v1", "embeddings_caption": [1., 1., 1.]}
    ])
    shard = tmp_path / "vectors.parquet"
    pq.write_table(pa.Table.from_pylist(records), shard)
    engine.embeddings = LocalSource({"post_caption_embeddings":[shard]}, revision="vectors-test")
    monkeypatch.setattr(module, "project", lambda vectors: (vectors.copy(), np.zeros(len(vectors), dtype=np.int32)))
    atlas = AtlasService(tmp_path, sample_size=40)
    built = atlas._build(engine)
    assert "old" not in built["ids"] and "new" not in built["ids"]
    assert "b1" in built["ids"] and built["model"] == "one"
    assert len(built["ids"]) == len(ids)-1
    assert atlas.status(engine)["cached"]
    assert list(atlas.folder(engine).glob("part-*.parquet"))
    monkeypatch.setattr(module, "project", lambda _: (_ for _ in ()).throw(AssertionError("cache not reused")))
    assert np.array_equal(atlas._build(engine)["coords"], built["coords"])


def test_dominant_groups_are_refined_without_reassigning_noise():
    from observatory.semantic.atlas import refine_clusters
    rng = np.random.default_rng(42)
    vectors = rng.normal(size=(500, 8))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    labels = np.array([0]*460 + [1]*20 + [-1]*20)
    refined = refine_clusters(vectors, labels)
    assert len(set(refined[:460])) > 2
    assert (refined[460:480] == 1).all()
    assert (refined[480:] == -1).all()
    assert np.array_equal(refined, refine_clusters(vectors, labels))


def test_advanced_views_sum_same_scope(engine, database, tmp_path):
    app = create_app(engine=engine, database=database)
    app.state.atlas = ready_atlas(tmp_path)
    client = TestClient(app)
    url = "/api/v1/semantic/atlas/query"
    data = client.post(url, json={"rectangle": [0, 2, 0, 2]}).json()
    assert data["selected_count"] == 3
    for name in ("clusters", "parties", "profiles", "flows", "months", "subclusters"):
        assert sum(x["count"] for x in data[name]) == 3, name
    sub = data["subclusters"][0]
    child = client.post(url, json={"cluster": sub["parent"], "subcluster": sub["id"]}).json()
    assert all(p["subcluster"] == sub["id"] for p in child["points"])
    assert child["selected_count"] == sub["count"]
    assert client.post(url, json={"rectangle":[3,1,0,1]}).status_code == 422
    # A previous layer is a real post-ID intersection, not a filter on coincidental label IDs.
    other = ready_atlas(tmp_path / "other")
    other.data["layer"] = "sentences"
    other.data["labels"] = np.array([4,5,4,5])
    other._hierarchy(engine, other.data)
    app.state.atlas_layers["sentences"] = other
    cross = client.post(url, json={"layer":"sentences", "constraints":[{"layer":"caption_sample","cluster":0}]}).json()
    assert {p["id"] for p in cross["points"]} == {"new","b1"}
    assert {p["cluster"] for p in cross["points"]} == {4,5}


def test_display_limit_does_not_change_aggregates_or_region(engine, tmp_path, monkeypatch):
    from observatory.semantic import atlas as module
    from observatory.corpus.filters import FilterSpec
    atlas = ready_atlas(tmp_path)
    monkeypatch.setattr(module, "DISPLAY_LIMIT", 1)
    result = atlas.query(engine, FilterSpec())
    assert len(result["points"]) == 1
    assert result["selected_count"] == sum(x["count"] for x in result["flows"]) == 4
    unseen = next(i for i in atlas.data["ids"] if i != result["points"][0]["id"])
    x,y = atlas.data["coords"][list(atlas.data["ids"]).index(unseen)]
    selected = atlas.query(engine, FilterSpec(), rectangle=[x-.01,x+.01,y-.01,y+.01])
    assert [p["id"] for p in selected["points"]] == [unseen]


def test_canvas_atlas_and_cluster_branch(engine,database,tmp_path):
    app=create_app(engine=engine,database=database)
    app.state.atlas=ready_atlas(tmp_path)
    app.state.atlas._hierarchy(engine,app.state.atlas.data)
    client=TestClient(app)
    nodes=[{"id":"root","operation":{"kind":"source","filters":{"party":["Partito A"]}}},
           {"id":"atlas","parents":["root"],"operation":{"kind":"atlas"}},
           {"id":"theme","parents":["atlas"],"operation":{"kind":"filter",
               "facets":[{"dimension":"cluster","values":["0"]}]}}]
    resp=client.post("/api/v1/investigation/evaluate",json={"nodes":nodes,"target":"atlas"})
    assert resp.status_code==200,resp.text
    result=resp.json()
    assert result["posts"]==result["atlas"]["selected_count"]==2
    assert {p["party"] for p in result["atlas"]["points"]}=={"Partito A"}
    resp=client.post("/api/v1/investigation/evaluate",json={"nodes":nodes,"target":"theme"})
    assert resp.status_code==200,resp.text
    assert resp.json()["posts"]==1
    assert {p["id"] for p in resp.json()["records"]}=={"new"}
