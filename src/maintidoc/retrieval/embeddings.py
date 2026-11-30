"""BGE-M3 CPU, cache local uniquement ; chargement explicite et paresseux."""

import gc
from threading import RLock

from maintidoc.core.errors import MaintiDocError, Unavailable
from maintidoc.core.resources import require_model_memory
from maintidoc.core.settings import Settings


class LocalTokenizer:
    """Tokenizer BGE rapide, utilisable sans importer ou charger les poids."""

    def __init__(self, path):
        from tokenizers import Tokenizer

        self.backend = Tokenizer.from_file(str(path))
        self.backend.no_truncation()
        self.backend.no_padding()

    def __call__(self, text, add_special_tokens=False, **kwargs):
        return {
            "offset_mapping": self.backend.encode(
                text, add_special_tokens=add_special_tokens
            ).offsets
        }

    def encode(self, text, add_special_tokens=True):
        return self.backend.encode(text, add_special_tokens=add_special_tokens).ids


class BGEEmbeddings:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model = None
        self._tokenizer = None
        self.lock = RLock()

    def cache_status(self) -> str:
        cache = self.settings.embedding_cache
        if not (cache / "config.json").is_file():
            return "model_missing"
        weights = list(cache.glob("*.safetensors")) + list(cache.glob("pytorch_model*.bin"))
        if not weights or any(p.stat().st_size < 1024 * 1024 for p in weights):
            return "weights_missing"
        if not (cache / "tokenizer.json").is_file():
            return "tokenizer_missing"
        return "cached"

    def load(self):
        with self.lock:
            if self.model is None:
                if self.cache_status() != "cached":
                    raise Unavailable(
                        "BGE-M3 : cache local incomplet (poids/tokenizer). "
                        "Exécuter scripts/download_bge.py --confirm."
                    )
                require_model_memory(self.settings.model_min_free_gib)
                try:
                    from sentence_transformers import SentenceTransformer

                    self.model = SentenceTransformer(
                        str(self.settings.embedding_cache),
                        device="cpu",
                        local_files_only=True,
                    )
                    self.model.max_seq_length = self.settings.embedding_max_tokens
                except Exception as exc:
                    self.model = None
                    raise Unavailable(
                        "Impossible de charger BGE-M3 depuis le cache local."
                    ) from exc
            return self.model

    @property
    def tokenizer(self):
        with self.lock:
            if self._tokenizer is None:
                path = self.settings.embedding_cache / "tokenizer.json"
                if not path.is_file():
                    raise Unavailable("Tokenizer BGE-M3 absent du cache local.")
                self._tokenizer = LocalTokenizer(path)
            return self._tokenizer

    def encode(self, texts: list[str]) -> list[list[float]]:
        with self.lock:
            model = self.load()
            for text in texts:
                if (
                    len(model.tokenizer.encode(text, add_special_tokens=True))
                    > model.max_seq_length
                ):
                    raise MaintiDocError(
                        "Entrée trop longue pour BGE-M3 ; réduire la question/chunk."
                    )
            return model.encode(
                texts,
                batch_size=self.settings.embedding_batch_size,
                normalize_embeddings=True,
                show_progress_bar=False,
            ).tolist()

    def unload(self):
        with self.lock:
            self.model = None
            self._tokenizer = None
            gc.collect()
