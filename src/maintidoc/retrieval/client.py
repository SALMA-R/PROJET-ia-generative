"""Qdrant serveur ou moteur local réel, opt-in, stockages texte/image séparés."""

from qdrant_client import QdrantClient


def create_qdrant_client(settings, channel="text"):
    if channel not in {"text", "visual"}:
        raise ValueError("Canal vectoriel invalide.")
    if settings.qdrant_local_path is not None:
        path = settings.qdrant_local_path / channel
        path.mkdir(parents=True, exist_ok=True)
        return QdrantClient(path=str(path))
    return QdrantClient(url=settings.qdrant_url, timeout=10, check_compatibility=False)
