"""Index textuel Qdrant : ACL avant recherche et identifiants idempotents."""

from qdrant_client import QdrantClient, models

from maintidoc.core.errors import Unavailable
from maintidoc.ingestion.models import Chunk, SearchHit


class TextIndex:
    def __init__(self, client: QdrantClient, collection: str, dimension: int = 1024):
        self.client, self.collection = client, collection
        self.dimension = dimension

    def ensure(self):
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(
                    size=self.dimension, distance=models.Distance.COSINE
                ),
            )
            for field in ("allowed_groups", "document_id"):
                self.client.create_payload_index(
                    self.collection, field, field_schema=models.PayloadSchemaType.KEYWORD
                )
        config = self.client.get_collection(self.collection).config.params.vectors
        if not isinstance(config, models.VectorParams) or config.size != self.dimension:
            raise Unavailable(f"Collection incompatible : dimension attendue {self.dimension}.")
        if config.distance != models.Distance.COSINE:
            raise Unavailable("Collection incompatible : distance cosine attendue.")

    @staticmethod
    def acl(groups: list[str], document_id: str | None = None):
        conditions = [
            models.FieldCondition(key="allowed_groups", match=models.MatchAny(any=groups))
        ]
        if document_id:
            conditions.append(
                models.FieldCondition(key="document_id", match=models.MatchValue(value=document_id))
            )
        return models.Filter(must=conditions)

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]):
        if len(chunks) != len(vectors):
            raise ValueError("Nombre de vecteurs incohérent.")
        points = [
            models.PointStruct(
                id=chunk.passage_id,
                vector=vector,
                payload={**chunk.model_dump(), "allowed_groups": chunk.metadata.allowed_groups},
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        # Le même corpus/configuration réutilise les UUID, sans duplication.
        self.client.upsert(self.collection, points=points, wait=True)

    def search(self, vector: list[float], groups: list[str], limit=4, min_score=0.45):
        if not groups:
            return []
        points = self.client.query_points(
            self.collection,
            query=vector,
            query_filter=self.acl(groups),
            limit=limit,
            score_threshold=min_score,
            with_payload=True,
        ).points
        hits = []
        for point in points:
            chunk = Chunk.model_validate(point.payload)
            # Défense supplémentaire : ne jamais transmettre un résultat sans droits.
            if set(chunk.metadata.allowed_groups).intersection(groups):
                hits.append(SearchHit(chunk=chunk, score=point.score))
        return hits

    def documents(self, groups: list[str]):
        if not groups:
            return []
        found, offset = {}, None
        while True:
            points, offset = self.client.scroll(
                self.collection,
                scroll_filter=self.acl(groups),
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for point in points:
                chunk = Chunk.model_validate(point.payload)
                if set(chunk.metadata.allowed_groups).intersection(groups):
                    found[chunk.document_id] = {
                        "document_id": chunk.document_id,
                        **chunk.metadata.model_dump(),
                    }
            if offset is None:
                break
        return sorted(found.values(), key=lambda d: (d["name"], d["version"]))

    def document(self, doc_id: str, groups: list[str]) -> Chunk | None:
        points, _ = self.client.scroll(
            self.collection, scroll_filter=self.acl(groups, doc_id), limit=1, with_payload=True
        )
        if not points:
            return None
        chunk = Chunk.model_validate(points[0].payload)
        return chunk if set(chunk.metadata.allowed_groups).intersection(groups) else None

    def passages(self, doc_id: str, groups: list[str], *, maximum=5000) -> list[Chunk]:
        """Export borné des passages réellement indexés, filtrés avant lecture."""
        if not groups:
            return []
        found, offset = [], None
        while True:
            points, offset = self.client.scroll(
                self.collection,
                scroll_filter=self.acl(groups, doc_id),
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )
            for point in points:
                chunk = Chunk.model_validate(point.payload)
                if chunk.document_id == doc_id and set(chunk.metadata.allowed_groups).intersection(
                    groups
                ):
                    found.append(chunk)
                if len(found) > maximum:
                    raise Unavailable("Export trop volumineux ; réduire le document.")
            if offset is None:
                break
        return sorted(found, key=lambda c: (c.page, c.start, c.passage_id))
