"""Moteur Qdrant local réel sur disque, sans modèle d'embeddings."""

from qdrant_client import models

from maintidoc.core.settings import Settings
from maintidoc.retrieval.client import create_qdrant_client


def test_persistent_local_qdrant_and_separate_visual_storage(tmp_path):
    settings = Settings(_env_file=None, qdrant_local_path=tmp_path)
    client = create_qdrant_client(settings)
    client.create_collection(
        "actual_test", vectors_config=models.VectorParams(size=2, distance=models.Distance.COSINE)
    )
    client.upsert(
        "actual_test", [models.PointStruct(id=1, vector=[1.0, 0.0], payload={"group": "pompes"})]
    )
    visual = create_qdrant_client(settings, "visual")
    assert visual.get_collections().collections == []
    visual.close()
    client.close()
    client = create_qdrant_client(settings)
    assert client.count("actual_test").count == 1
    denied = client.query_points(
        "actual_test",
        query=[1.0, 0.0],
        query_filter=models.Filter(
            must=[models.FieldCondition(key="group", match=models.MatchValue(value="compresseurs"))]
        ),
    )
    assert denied.points == []
    client.close()


def test_server_remains_default():
    assert Settings(_env_file=None).qdrant_local_path is None
