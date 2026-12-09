"""Catalogue de métadonnées, indépendant des collections vectorielles V1."""

from sqlalchemy import JSON, Column, MetaData, String, Table, insert, select, update

from maintidoc.core.errors import Forbidden, NotFound

schema = MetaData()
documents = Table(
    "document_catalog",
    schema,
    Column("id", String(64), primary_key=True),
    Column("data", JSON, nullable=False),
)


class DocumentCatalog:
    def __init__(self, store):
        self.store = store
        schema.create_all(store.engine)

    def put(self, document_id, metadata, object_key, index_status="indexed"):
        value = {
            "document_id": document_id,
            "metadata": metadata,
            "object_key": object_key,
            "index_status": index_status,
        }
        with self.store.transaction() as c:
            old = (
                c.execute(select(documents).where(documents.c.id == document_id)).mappings().first()
            )
            if old is None:
                c.execute(insert(documents).values(id=document_id, data=value))
            else:
                if old["data"]["metadata"] != metadata or old["data"]["object_key"] != object_key:
                    raise Forbidden("Les métadonnées du document existant sont incompatibles.")
                if index_status == "indexed":
                    c.execute(
                        update(documents).where(documents.c.id == document_id).values(data=value)
                    )

    def list(self, user):
        with self.store.engine.connect() as c:
            return [
                r.data
                for r in c.execute(select(documents))
                if set(r.data["metadata"]["allowed_groups"]).intersection(user.groups)
            ]

    def get(self, document_id, user):
        for item in self.list(user):
            if item["document_id"] == document_id:
                return item
        raise NotFound("Document introuvable.")
