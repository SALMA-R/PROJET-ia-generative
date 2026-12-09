"""Encodeur éphémère : la fin du processus libère aussi les bibliothèques Torch."""

import contextlib
import json
import sys


def main():
    request = json.load(sys.stdin)
    with contextlib.redirect_stdout(sys.stderr):
        import torch
        from sentence_transformers import SentenceTransformer

        torch.set_num_threads(request["threads"])
        model = SentenceTransformer(request["cache"], device="cpu", local_files_only=True)
        model.max_seq_length = request["max_tokens"]
        tokenizer = model.tokenizer
        if any(len(tokenizer.encode(t)) > request["max_tokens"] for t in request["texts"]):
            raise ValueError("Texte trop long pour le profil E5")
        vectors = model.encode(
            request["texts"], batch_size=1, normalize_embeddings=True, show_progress_bar=False
        ).tolist()
    print(json.dumps({"vectors": vectors}))


if __name__ == "__main__":
    main()
