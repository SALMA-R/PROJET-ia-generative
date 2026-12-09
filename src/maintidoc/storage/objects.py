"""Objets privés locaux/MinIO, noms dérivés du contenu ; aucune URL publique."""

import re
from hashlib import sha256
from io import BytesIO

from minio import Minio

from maintidoc.core.errors import Unavailable


class ObjectStore:
    def __init__(self, options):
        self.options = options
        if options.object_backend not in {"local", "minio"}:
            raise ValueError("Backend objets inconnu.")
        self.client = None
        if options.object_backend == "minio":
            if not options.minio_access_key.get_secret_value():
                raise Unavailable("Identifiants MinIO absents.")
            self.client = Minio(
                options.minio_endpoint,
                access_key=options.minio_access_key.get_secret_value(),
                secret_key=options.minio_secret_key.get_secret_value(),
                secure=options.minio_secure,
            )

    def put(self, content):
        key = sha256(content).hexdigest()
        if self.client:
            bucket = self.options.minio_bucket
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)
            self.client.put_object(
                bucket, key, BytesIO(content), len(content), content_type="application/pdf"
            )
        else:
            self.options.object_root.mkdir(parents=True, exist_ok=True)
            path = self.options.object_root / key
            try:
                with path.open("xb") as file:
                    file.write(content)
            except FileExistsError:
                if sha256(path.read_bytes()).hexdigest() != key:
                    raise Unavailable("Objet local altéré.") from None
        return key

    def get(self, key):
        if not re.fullmatch("[a-f0-9]{64}", key):
            raise ValueError("Clé objet invalide.")
        if self.client:
            response = self.client.get_object(self.options.minio_bucket, key)
            try:
                content = response.read(20 * 1024 * 1024 + 1)
            finally:
                response.close()
                response.release_conn()
        else:
            with (self.options.object_root / key).open("rb") as file:
                content = file.read(20 * 1024 * 1024 + 1)
        if len(content) > 20 * 1024 * 1024 or sha256(content).hexdigest() != key:
            raise Unavailable("Intégrité de l'objet non vérifiée.")
        return content
