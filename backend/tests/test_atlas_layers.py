import json
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from observatory.corpus.sources import LocalSource
from observatory.semantic import layers


@pytest.mark.parametrize("layer", list(layers.LAYERS))
def test_all_source_schemas_aggregate_without_mixing_spaces(tmp_path, layer):
    table, vector, comment = layers.LAYERS[layer]
    identity = "comment__id" if comment else "post__id"
    ids = ["c"+str(i) for i in range(5)] if comment else ["post"]*5
    mapping = {cid:"post" for cid in ids} if comment else None
    rows = [{identity:cid,"embedding_model":"m","dataset_version":"v",vector:[1.,0.]} for cid in ids]
    rows.extend([{identity:ids[0],"embedding_model":"other","dataset_version":"v",vector:[0.,0.,1.]},
                 {identity:"orphan","embedding_model":"m","dataset_version":"v",vector:[1.,0.]},
                 {identity:ids[0],"embedding_model":"m","dataset_version":"v",vector:[0.,0.]}])
    file = tmp_path / "shard.parquet"
    pq.write_table(pa.Table.from_pylist(rows), file)
    data = layers.aggregate_shard(str(file),vector,{"post"},mapping)
    spaces = json.loads(str(data["spaces"]))
    assert spaces == [["m","v",2],["other","v",3]]
    assert list(data["ids0"]) == ["post"]
    assert data["counts0"].tolist() == [5]
    assert np.allclose(data["sums0"],[[5,0]])
    assert data["support0"].tolist() == [5 if comment else 0]
    assert "comment__id" not in repr(data)


def test_comment_keyphrase_support_counts_distinct_comments(tmp_path):
    p=tmp_path/"repeat.parquet"
    pq.write_table(pa.Table.from_pylist([
        {"comment__id":"same","embedding_model":"m","dataset_version":"v","keyphrases_embedding":[1.,0.]}
        for _ in range(20)]),p)
    data=layers.aggregate_shard(str(p),"keyphrases_embedding",{"post"},{"same":"post"})
    assert data["counts0"].tolist()==[20]
    assert data["support0"].tolist()==[1]


def test_full_layer_checkpoints_and_coverage(engine,tmp_path,monkeypatch):
    engine.cursor().execute("""INSERT INTO posts BY NAME
      SELECT posts.* REPLACE ('extra-' || i AS id) FROM posts CROSS JOIN range(25) AS t(i) WHERE id='new'""")
    ids=[r[0] for r in engine.cursor().execute("SELECT id FROM posts").fetchall()]
    raw=tmp_path/"sentences.parquet"
    pq.write_table(pa.Table.from_pylist([
        {"post__id":pid,"embedding_model":"m","dataset_version":"v","embeddings_sentences_embedding":v}
        for pid in ids for v in ([1.,0.],[0.,1.])]),raw)
    engine.embeddings=LocalSource({"post_sentence_embeddings":[raw]},revision="test-sentences")
    monkeypatch.setattr(layers,"full_project",lambda v:(v.copy(),np.zeros(len(v),dtype=np.int32)))
    atlas=layers.LayerAtlas(tmp_path,"sentences")
    d=atlas._build(engine)
    assert d["source_rows"]==2*len(ids)
    assert len(d["ids"])==len(ids)
    assert np.allclose(d["vectors"],np.sqrt(.5))
    assert list(atlas.folder(engine).glob("aggregate-*.npz"))
    # Recover after final file is lost: reuse completed shards without source access.
    (atlas.folder(engine)/"atlas.npz").unlink()
    raw.rename(raw.with_suffix(".missing"))
    assert np.array_equal(atlas._build(engine)["vectors"],d["vectors"])
