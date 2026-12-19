"""Sélection de device par les workers seulement ; aucun import PyTorch à froid."""


def worker_device(torch, device="cpu", *, minimum_vram_gib=3):
    if device == "cpu":
        return "cpu"
    if device != "cuda" or not torch.cuda.is_available():
        raise RuntimeError("GPU CUDA indisponible ; aucun repli CPU lourd automatique.")
    free, _ = torch.cuda.mem_get_info()
    if free / 1024**3 < minimum_vram_gib:
        raise RuntimeError("VRAM libre insuffisante ; aucun modèle chargé.")
    return "cuda"
