"""Worker réel futur : imports lourds uniquement après activation explicite du parent."""

import json
import os
import sys


def main():
    if os.environ.get("HF_HUB_OFFLINE") != "1":
        raise RuntimeError("Le worker CLIP exige le mode hors ligne.")
    request = json.load(sys.stdin)
    import torch
    from PIL import Image, ImageOps
    from sentence_transformers import SentenceTransformer

    from maintidoc.core.hardware import worker_device

    device = worker_device(torch, request.get("device", "cpu"), minimum_vram_gib=3)
    torch.set_num_threads(request["threads"])
    model = SentenceTransformer(
        request["cache"],
        device=device,
        local_files_only=True,
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True},
    )
    if model.get_sentence_embedding_dimension() != 512:
        raise ValueError("Dimension CLIP inattendue.")
    if request["modality"] == "text":
        text = request["input"]
        tokens = model.tokenizer(text, truncation=False)["input_ids"]
        if len(tokens) > model.max_seq_length:
            raise ValueError(
                "Question trop longue ; reformuler au lieu de tronquer silencieusement."
            )
        inputs = [text]
    elif request["modality"] == "image":
        with Image.open(request["input"]) as source:
            if source.width * source.height > 1_000_000:
                raise ValueError("Image trop grande ; utiliser le PNG préparé.")
            if source.format != "PNG":
                raise ValueError("Le worker utilise uniquement les PNG préparés.")
            inputs = [ImageOps.exif_transpose(source).convert("RGB")]
    else:
        raise ValueError("Modalité inconnue.")
    with torch.inference_mode():
        vectors = model.encode(
            inputs, batch_size=1, normalize_embeddings=True, show_progress_bar=False
        )
    print(json.dumps({"vectors": vectors.tolist()}))


if __name__ == "__main__":
    main()
