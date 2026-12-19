"""E5 local avec préfixes distincts et surveillance mémoire en sous-processus."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from maintidoc.core.errors import Unavailable
from maintidoc.core.execution import bounded_timeout, reserve_call
from maintidoc.core.resources import available_memory_gib, require_model_memory
from maintidoc.core.worker import stop_worker
from maintidoc.retrieval.embeddings import BGEEmbeddings


class E5Embeddings(BGEEmbeddings):
    def load(self):
        raise Unavailable("Le profil E5 utilise exclusivement un processus éphémère.")

    def encode_documents(self, texts):
        return self._encode(["passage: " + text for text in texts])

    def encode_query(self, text):
        return self._encode(["query: " + text])[0]

    def encode(self, texts):
        return self.encode_documents(texts)

    def _encode(self, texts):
        if self.cache_status() != "cached":
            raise Unavailable("Cache E5 incomplet ; préparer le profil léger.")
        reserve_call("model")
        timeout = bounded_timeout(self.settings.embedding_timeout_seconds)
        require_model_memory(self.settings.model_min_free_gib)
        import httpx

        try:
            with httpx.Client(timeout=5, trust_env=False) as client:
                response = client.get(self.settings.ollama_base_url + "/api/ps")
                response.raise_for_status()
                if response.json().get("models"):
                    raise Unavailable("Décharger le modèle Ollama avant d'encoder avec E5.")
        except httpx.HTTPError as exc:
            raise Unavailable("Impossible de vérifier le déchargement Ollama.") from exc
        request = {
            "cache": str(self.settings.embedding_cache.resolve()),
            "texts": texts,
            "max_tokens": self.settings.embedding_max_tokens,
            "threads": self.settings.cpu_threads,
        }
        env = dict(
            os.environ,
            HF_HUB_OFFLINE="1",
            TRANSFORMERS_OFFLINE="1",
            PYTHONIOENCODING="utf-8",
            OMP_NUM_THREADS=str(self.settings.cpu_threads),
        )
        process = subprocess.Popen(
            [sys.executable, "-m", "maintidoc.retrieval.e5_worker"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
        )
        start = time.monotonic()
        minimum = available_memory_gib()
        first = True
        try:
            while True:
                free = available_memory_gib()
                if free is not None:
                    minimum = min(minimum, free) if minimum is not None else free
                    if free < self.settings.memory_stop_gib:
                        raise Unavailable("Encodage interrompu : réserve mémoire insuffisante.")
                if time.monotonic() - start > timeout:
                    raise Unavailable("Encodage E5 interrompu : délai dépassé.")
                try:
                    output, error = process.communicate(
                        json.dumps(request) if first else None, timeout=0.25
                    )
                    break
                except subprocess.TimeoutExpired:
                    first = False
            if process.returncode != 0:
                Path("artifacts").mkdir(exist_ok=True)
                Path("artifacts/e5-last-error.log").write_text(error, encoding="utf-8")
                raise Unavailable("Échec de l'encodeur E5 local ; consulter son journal.")
            vectors = json.loads(output)["vectors"]
            if len(vectors) != len(texts) or any(len(v) != 384 for v in vectors):
                raise Unavailable("Vecteurs E5 incohérents.")
            return vectors
        finally:
            if process.poll() is None:
                stop_worker(process)
            Path("artifacts").mkdir(exist_ok=True)
            with Path("artifacts/memory-e5.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(
                    json.dumps({"minimum_free_gib": minimum, "seconds": time.monotonic() - start})
                    + "\n"
                )


def create_embeddings(settings):
    return E5Embeddings(settings) if settings.profile == "light" else BGEEmbeddings(settings)
