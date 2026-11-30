"""Annotations humaines et partitions sans fuite ; ne crée aucun contenu documentaire."""

import json
import random
import re
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, model_validator

from maintidoc.multimodal.schemas import Contract


class Passage(Contract):
    passage_id: str = Field(min_length=1)
    text: str = Field(min_length=1, max_length=10000)
    document_id: str = Field(min_length=1)
    document_group: str = Field(min_length=1)  # Toutes les versions du même manuel/équipement.
    document: str = Field(min_length=1)
    version: str = Field(min_length=1)
    page: int = Field(ge=1)
    equipment_family: str = Field(min_length=1)
    modality: Literal["text", "caption", "ocr"] = "text"
    figure_id: str | None = None
    allowed_groups: tuple[str, ...] = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def nonempty(self):
        if not self.text.strip() or any(not group.strip() for group in self.allowed_groups):
            raise ValueError("Texte et groupes non vides requis.")
        return self


class VerifiedTriplet(Contract):
    example_id: str = Field(min_length=1)
    query_id: str = Field(min_length=1)
    question: str = Field(min_length=3, max_length=2000)
    question_document_ids: tuple[str, ...] = Field(min_length=1)
    query_groups: tuple[str, ...] = Field(min_length=1)
    positive: Passage
    hard_negative: Passage
    negative_rationale: str = Field(min_length=10, max_length=1000)
    annotator: str = Field(min_length=1)
    reviewer: str = Field(min_length=1)
    verified: bool = Field(default=False, strict=True)
    synthetic: bool = Field(strict=True)
    source_permission: str = Field(min_length=3)

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if not normalize(self.question):
            raise ValueError("Question vide.")
        if not self.annotator.strip() or not self.reviewer.strip():
            raise ValueError("Identités des deux personnes requises.")
        if self.annotator == self.reviewer:
            raise ValueError("La seconde vérification exige une autre personne.")
        if self.positive.passage_id == self.hard_negative.passage_id:
            raise ValueError("Un passage ne peut être à la fois positif et négatif.")
        if normalize(self.positive.text) == normalize(self.hard_negative.text):
            raise ValueError("Positif et négatif identiques après normalisation.")
        if self.positive.document_id not in self.question_document_ids:
            raise ValueError("La provenance de la question doit inclure son document positif.")
        for passage in (self.positive, self.hard_negative):
            if not set(passage.allowed_groups).intersection(self.query_groups):
                raise ValueError(
                    "Un passage interdit au rôle de la question ne peut être annoté ici."
                )
        return self


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().casefold())


def read_triplets(path: Path) -> list[VerifiedTriplet]:
    if path.stat().st_size > 30 * 1024 * 1024:
        raise ValueError("Fichier d'annotations trop volumineux.")
    rows = []
    for number, line in enumerate(path.read_text("utf-8-sig").splitlines(), 1):
        if line.strip():
            try:
                rows.append(VerifiedTriplet.model_validate_json(line))
            except ValueError as exc:
                raise ValueError(f"Annotation invalide ligne {number}.") from exc
    return rows


def validate_rows(rows: list[VerifiedTriplet], *, allow_synthetic=False) -> None:
    ids, triples, queries, passages, judgments = set(), set(), {}, {}, {}
    for row in rows:
        if not row.verified or (row.synthetic and not allow_synthetic):
            raise ValueError("Annotations non vérifiées ou synthétiques non autorisées.")
        key = (row.query_id, row.positive.passage_id, row.hard_negative.passage_id)
        if row.example_id in ids or key in triples:
            raise ValueError("Exemple ou triplet dupliqué.")
        ids.add(row.example_id)
        triples.add(key)
        query = (row.question, row.query_groups, row.question_document_ids)
        if row.query_id in queries and queries[row.query_id] != query:
            raise ValueError("Même question avec contenu, provenance ou rôle incohérent.")
        queries[row.query_id] = query
        for passage, grade in ((row.positive, 3), (row.hard_negative, 0)):
            if passage.passage_id in passages and passages[passage.passage_id] != passage:
                raise ValueError("Métadonnées contradictoires pour un passage.")
            passages[passage.passage_id] = passage
            judgment_key = (row.query_id, passage.passage_id)
            if judgment_key in judgments and judgments[judgment_key] != grade:
                raise ValueError("Jugements contradictoires pour la même question.")
            judgments[judgment_key] = grade


def partition_triplets(rows: list[VerifiedTriplet], mode="document", seed=42):
    """Composantes connexes : question, documents, versions et textes dupliqués liés."""
    if mode not in {"document", "family"}:
        raise ValueError("Partition document ou family attendue.")
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owners = {}
    for i, row in enumerate(rows):
        keys = [("query", row.query_id), ("question", normalize(row.question))]
        keys.extend(("document", d) for d in row.question_document_ids)
        for passage in (row.positive, row.hard_negative):
            keys.extend(
                [
                    ("document", passage.document_id),
                    ("version_group", passage.document_group),
                    ("passage", passage.passage_id),
                    ("text", normalize(passage.text)),
                    ("source_hash", passage.source_sha256),
                ]
            )
            if mode == "family":
                keys.append(("family", passage.equipment_family))
        for key in keys:
            if key in owners:
                parent[find(i)] = find(owners[key])
            else:
                owners[key] = i
    components = defaultdict(list)
    for i, row in enumerate(rows):
        components[find(i)].append(row)
    groups = sorted(components.values(), key=lambda group: min(r.example_id for r in group))
    if len(groups) < 3:
        raise ValueError(
            "Moins de trois groupes indépendants : impossible de créer trois partitions."
        )
    random.Random(seed).shuffle(groups)
    groups.sort(key=len, reverse=True)
    splits = {"train": [], "validation": [], "test": []}
    targets = dict(zip(splits, (0.7 * len(rows), 0.15 * len(rows), 0.15 * len(rows)), strict=True))
    for i, group in enumerate(groups):
        destination = (
            list(splits)[i] if i < 3 else max(splits, key=lambda k: targets[k] - len(splits[k]))
        )
        splits[destination].extend(group)
    return splits


def write_dataset(
    rows, output: Path, *, mode="document", seed=42, allow_small=False, allow_synthetic=False
):
    validate_rows(rows, allow_synthetic=allow_synthetic)
    if not allow_small and not 800 <= len(rows) <= 1500:
        raise ValueError("Le corpus cible doit contenir entre 800 et 1 500 triplets vérifiés.")
    splits = partition_triplets(rows, mode, seed)
    if output.exists():
        raise ValueError("Choisir un nouveau dossier de version ; aucun fichier existant remplacé.")
    output.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "mode": mode,
        "seed": seed,
        "target_examples": [800, 1500],
        "examples": len(rows),
        "synthetic": any(r.synthetic for r in rows),
        "annotation_validation": "declared_human_reviews_not_independently_certified",
        "splits": {},
    }
    for name, records in splits.items():
        content = "".join(row.model_dump_json() + "\n" for row in records)
        (output / f"{name}.jsonl").write_text(content, encoding="utf-8", newline="\n")
        manifest["splits"][name] = {
            "examples": len(records),
            "queries": len({r.query_id for r in records}),
            "sha256": sha256(content.encode()).hexdigest(),
        }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_dataset(directory: Path, *, for_training=False):
    manifest = json.loads((directory / "manifest.json").read_text("utf-8"))
    if manifest.get("schema_version") != 1:
        raise ValueError("Version de manifeste d'entraînement non prise en charge.")
    splits = {}
    for name in ("train", "validation", "test"):
        path = directory / f"{name}.jsonl"
        if path.stat().st_size > 30 * 1024 * 1024:
            raise ValueError("Partition supérieure à la limite de 30 Mio.")
        digest = sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != manifest["splits"][name]["sha256"]:
            raise ValueError("Empreinte de partition différente du manifeste.")
        splits[name] = read_triplets(path)
        if not splits[name] or len(splits[name]) != manifest["splits"][name]["examples"]:
            raise ValueError("Partition vide ou effectif incohérent.")
    rows = [r for part in splits.values() for r in part]
    validate_rows(rows, allow_synthetic=not for_training)
    if manifest["examples"] != len(rows):
        raise ValueError("Effectif du corpus incohérent.")
    # Reconstituer les composantes et vérifier qu'aucune n'est partagée.
    grouped = partition_triplets(rows, manifest["mode"], manifest["seed"])
    if {name: {r.example_id for r in part} for name, part in grouped.items()} != {
        name: {r.example_id for r in part} for name, part in splits.items()
    }:
        raise ValueError("Les partitions ne correspondent pas au regroupement sans fuite.")
    if for_training and (manifest["synthetic"] or not 800 <= len(rows) <= 1500):
        raise ValueError("Entraînement réel réservé au corpus cible vérifié non synthétique.")
    return manifest, splits
