"""Collection visuelle Qdrant dédiée ; ACL et identité d'espace obligatoires."""

from collections.abc import Sequence
from uuid import UUID

from qdrant_client import QdrantClient, models

from maintidoc.core.errors import Unavailable
from maintidoc.multimodal.clip_encoder import normalized_vectors
from maintidoc.multimodal.extraction_models import PreparedVisual
from maintidoc.multimodal.search_models import VisualResult, VisualSpace
from maintidoc.retrieval.qdrant import TextIndex
from maintidoc.security.auth import Principal, require_ingestion


class VisualIndex:
    def __init__(
        self,
        client: QdrantClient,
        space: VisualSpace,
        collection: str = "maintidoc_visual_clip_b32_multilingual_v2",
    ):
        if not collection.startswith("maintidoc_visual_"):
            raise ValueError("Utiliser une collection visuelle distincte des collections V1.")
        self.client, self.space, self.collection = client, space, collection

    def ensure(self) -> None:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config={
                    self.space.vector_name: models.VectorParams(
                        size=self.space.dimension,
                        distance=models.Distance.COSINE,
                    )
                },
            )
            for field in ("allowed_groups", "document_id", "space_fingerprint"):
                self.client.create_payload_index(
                    self.collection,
                    field,
                    field_schema=models.PayloadSchemaType.KEYWORD,
                )
        vectors = self.client.get_collection(self.collection).config.params.vectors
        if not isinstance(vectors, dict) or set(vectors) != {self.space.vector_name}:
            raise Unavailable("Collection visuelle incompatible : identité des modèles différente.")
        params = vectors[self.space.vector_name]
        if params.size != self.space.dimension or params.distance != models.Distance.COSINE:
            raise Unavailable(
                "Collection visuelle incompatible : dimension ou distance différente."
            )

    def upsert(
        self,
        items: Sequence[PreparedVisual],
        vectors: Sequence[Sequence[float]],
        principal: Principal,
        *,
        run_id: str | None = None,
    ) -> None:
        # Autorisation de tout le lot avant création de collection ou écriture.
        for item in items:
            require_ingestion(principal, item.asset.metadata.allowed_groups)
            PreparedVisual.model_validate(item.model_dump())
            if item.method == "page_preview" or item.semantic_status == "page_preview":
                raise ValueError("Les aperçus de pages ne sont pas des figures indexables.")
            UUID(item.asset.asset_id)
        normalized = normalized_vectors(vectors, len(items), self.space.dimension)
        if not items:
            return
        self.ensure()
        self.client.upsert(
            self.collection,
            points=[
                models.PointStruct(
                    id=item.asset.asset_id,
                    vector={self.space.vector_name: vector},
                    payload={
                        **item.qdrant_payload(),
                        "prepared": item.model_dump(mode="json"),
                        "space_fingerprint": self.space.fingerprint,
                        "embedding_status": "ready",
                        "run_id": run_id,
                    },
                )
                for item, vector in zip(items, normalized, strict=True)
            ],
            wait=True,
        )

    def search(
        self,
        vector: Sequence[float],
        *,
        server_groups: Sequence[str],
        limit: int = 10,
    ) -> list[VisualResult]:
        if not server_groups:
            return []
        if not 1 <= limit <= 50:
            raise ValueError("Limite de recherche entre 1 et 50.")
        normalized = normalized_vectors([vector], 1, self.space.dimension)[0]
        if not self.client.collection_exists(self.collection):
            return []
        self.ensure()
        acl = self._filter(server_groups)
        points = self.client.query_points(
            self.collection,
            query=normalized,
            using=self.space.vector_name,
            query_filter=acl,
            limit=limit,
            with_payload=True,
        ).points
        return self._validated_results(points, server_groups)

    def has_authorized_points(self, server_groups: Sequence[str]) -> bool:
        if not server_groups or not self.client.collection_exists(self.collection):
            return False
        self.ensure()
        return (
            self.client.count(
                self.collection,
                count_filter=self._filter(server_groups),
                exact=True,
            ).count
            > 0
        )

    def _filter(self, server_groups: Sequence[str]):
        acl = TextIndex.acl(list(server_groups))
        acl.must.extend(
            [
                models.FieldCondition(
                    key="space_fingerprint",
                    match=models.MatchValue(value=self.space.fingerprint),
                ),
                models.FieldCondition(
                    key="retrieval_eligible", match=models.MatchValue(value=True)
                ),
            ]
        )
        return acl

    def _validated_results(self, points, server_groups):
        results = []
        for point in points:
            payload = point.payload or {}
            try:
                item = PreparedVisual.model_validate(payload["prepared"])
                groups = item.asset.metadata.allowed_groups
                if (
                    set(groups) != set(payload["allowed_groups"])
                    or not set(groups).intersection(server_groups)
                    or str(point.id) != item.asset.asset_id
                    or item.method == "page_preview"
                    or item.semantic_status == "page_preview"
                    or payload["space_fingerprint"] != self.space.fingerprint
                ):
                    continue
                results.append(
                    VisualResult(prepared=item, score=point.score, run_id=payload.get("run_id"))
                )
            except (ValueError, KeyError, TypeError):
                continue  # Un payload invalide ne devient jamais une preuve.
        return results
