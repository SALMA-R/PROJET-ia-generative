"""Tests opt-in réels, ignorés si les services ne sont pas configurés."""

import os
from uuid import uuid4

import pytest

from maintidoc.core.application import ApplicationOptions
from maintidoc.storage.maintenance import MaintenanceStore
from maintidoc.storage.objects import ObjectStore


@pytest.mark.skipif(
    not os.getenv("MAINTIDOC_TEST_POSTGRES_URL"), reason="PostgreSQL réel non configuré"
)
def test_real_postgres_transaction():
    # Utiliser une base de tests dédiée, jamais une base contenant un équipement réel.
    store = MaintenanceStore(os.environ["MAINTIDOC_TEST_POSTGRES_URL"])
    from sqlalchemy import text

    with store.engine.connect() as c:
        assert c.execute(text("SELECT 1")).scalar() == 1
    store.engine.dispose()


@pytest.mark.skipif(os.getenv("MAINTIDOC_TEST_MINIO") != "1", reason="MinIO réel non configuré")
def test_real_minio_integrity():
    options = ApplicationOptions(object_backend="minio")
    objects = ObjectStore(options)
    content = ("DEMO stockage de test " + uuid4().hex).encode()
    key = objects.put(content)
    assert objects.get(key) == content
