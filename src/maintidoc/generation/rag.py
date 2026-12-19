"""Chaîne LangChain avec preuves vérifiées côté serveur avant toute citation."""

import json
import re
from collections.abc import Callable
from functools import partial

from langchain_core.runnables import RunnableLambda

from maintidoc.api.schemas import Answer, Source
from maintidoc.ingestion.models import SearchHit


def restore_exact_quote(proposed: str, text: str) -> str:
    """Retrouve le texte original si seuls les espaces de mise en page diffèrent.

    Aucun changement de mot, nombre, ponctuation ou casse n'est accepté.
    La citation renvoyée reste une sous-chaîne exacte du passage récupéré.
    """
    if not isinstance(proposed, str) or not 20 <= len(proposed) <= 1200:
        raise ValueError("Citation de taille ou type invalide")
    if proposed in text:
        return proposed
    tokens = proposed.split()
    if not tokens:
        raise ValueError("Citation vide")
    pattern = r"\s+".join(re.escape(token) for token in tokens)
    match = re.search(pattern, text)
    if match is None or len(match.group()) > 1200:
        raise ValueError("Citation absente du passage")
    return match.group()


QUANTITY = re.compile(
    r"(?<![\w-])(\d+(?:[.,]\d+)?)\s*"
    r"(°\s*[cf]|degr[ée]s?\s*(?:celsius|fahrenheit)|bars?|pascals?|kpa|mpa|"
    r"heures?|secondes?|minutes?|mm|cm|kg|hz|kw|volts?|amp[èe]res?|%)"
    r"(?![a-z])",
    re.IGNORECASE,
)


def quantities(text: str) -> set[tuple[str, str]]:
    """Associe une valeur à son unité ; P-100 ne prouve jamais 100 °C."""
    return {
        (number.replace(",", "."), re.sub(r"\s+", "", unit.casefold()).rstrip("s"))
        for number, unit in QUANTITY.findall(text)
    }


def grounded_answer(
    raw: str, hits: list[SearchHit], verifier: Callable[[str, list[str]], bool | dict] | None = None
) -> Answer:
    by_id = {hit.chunk.passage_id: hit.chunk for hit in hits}
    sources = []
    try:
        proposed = json.loads(raw)
        evidence = proposed["evidence"]
        if not isinstance(evidence, list) or len(evidence) > 4:
            raise ValueError("Format de preuve invalide")
        seen = set()
        for item in evidence:
            chunk = by_id[item["passage_id"]]
            quote = restore_exact_quote(item["quote"], chunk.text)
            if (
                not isinstance(quote, str)
                or not 20 <= len(quote) <= 1200
                or quote not in chunk.text
            ):
                raise ValueError("Citation non vérifiée")
            if (chunk.passage_id, quote) in seen:
                continue
            seen.add((chunk.passage_id, quote))
            sources.append(
                Source(
                    number=len(sources) + 1,
                    document_id=chunk.document_id,
                    passage_id=chunk.passage_id,
                    document=chunk.metadata.name,
                    version=chunk.metadata.version,
                    page=chunk.page,
                    quote=quote,
                    url=f"/documents/{chunk.document_id}/file#page={chunk.page}",
                )
            )
    except (ValueError, KeyError, TypeError):
        return Answer(
            status="unverified", answer="La réponse n'a pas pu être vérifiée. Reformulez."
        )
    if not sources:
        return Answer(status="no_source", answer="Aucun passage ne permet de répondre avec preuve.")
    generated = proposed.get("answer")
    if generated is not None:
        quotes = [source.quote for source in sources]
        numbers = set(re.findall(r"\d+(?:[.,]\d+)?", str(generated)))
        proven_numbers = set(re.findall(r"\d+(?:[.,]\d+)?", " ".join(quotes)))
        if (
            not isinstance(generated, str)
            or not 5 <= len(generated) <= 2000
            or re.search(r"\[\d+\]", generated)
            or not numbers.issubset(proven_numbers)
            or not quantities(generated).issubset(quantities(" ".join(quotes)))
            or verifier is None
        ):
            return Answer(
                status="unverified",
                answer="La réponse générée n'a pas pu être "
                "étayée. Reformulez ou consultez les documents.",
            )
        verdict = verifier(generated, quotes)
        if isinstance(verdict, dict):
            used = verdict.get("used_quotes")
            if (
                verdict.get("supported") is not True
                or not isinstance(used, list)
                or not used
                or any(type(i) is not int or not 1 <= i <= len(sources) for i in used)
            ):
                return Answer(
                    status="unverified", answer="Les preuves sélectionnées sont invalides."
                )
            sources = [sources[i - 1] for i in dict.fromkeys(used)]
            for number, source in enumerate(sources, 1):
                source.number = number
            retained_numbers = set(
                re.findall(r"\d+(?:[.,]\d+)?", " ".join(s.quote for s in sources))
            )
            if not numbers.issubset(retained_numbers) or not quantities(generated).issubset(
                quantities(" ".join(s.quote for s in sources))
            ):
                return Answer(
                    status="unverified", answer="Une valeur de la réponse n'est pas étayée."
                )
        elif verdict is not True:
            return Answer(
                status="unverified", answer="La réponse n'est pas étayée par les sources."
            )
        refs = " ".join(f"[{source.number}]" for source in sources)
        return Answer(
            status="answered", mode="generative", answer=f"{generated}\n\n{refs}", sources=sources
        )
    # Compatibilité explicite du mode extractif ; aucune synthèse prétendue.
    answer = "Passages documentaires pertinents :\n\n" + "\n\n".join(
        f"[{source.number}] « {source.quote} »" for source in sources
    )
    return Answer(status="answered", mode="extractive", answer=answer, sources=sources)


def lexical_overlap(question: str, text: str) -> float:
    query_terms = {token.lower() for token in re.findall(r"\w{3,}", question, flags=re.UNICODE)}
    if not query_terms:
        return 0.0
    document_terms = {token.lower() for token in re.findall(r"\w{3,}", text, flags=re.UNICODE)}
    return len(query_terms & document_terms) / len(query_terms)


def hybrid_select(question: str, hits: list[SearchHit], limit: int) -> list[SearchHit]:
    """Fusion dense + lexicale (RRF) sans modèle supplémentaire."""
    if not hits or limit < 1:
        return []
    lexical = sorted(
        hits,
        key=lambda hit: (
            -lexical_overlap(question, hit.chunk.text),
            -hit.score,
            hit.chunk.passage_id,
        ),
    )
    fused: dict[str, float] = {}
    by_id: dict[str, SearchHit] = {}
    constant = 60
    for rank, hit in enumerate(hits, 1):
        by_id[hit.chunk.passage_id] = hit
        fused[hit.chunk.passage_id] = fused.get(hit.chunk.passage_id, 0.0) + 1 / (constant + rank)
    for rank, hit in enumerate(lexical, 1):
        fused[hit.chunk.passage_id] = fused.get(hit.chunk.passage_id, 0.0) + 1 / (constant + rank)
    return sorted(
        by_id.values(),
        key=lambda hit: (
            -fused[hit.chunk.passage_id],
            -lexical_overlap(question, hit.chunk.text),
            -hit.score,
            hit.chunk.passage_id,
        ),
    )[:limit]


FRENCH_QUERY_STOP = {
    "quelle",
    "quelles",
    "quel",
    "quels",
    "est",
    "sont",
    "les",
    "des",
    "une",
    "pour",
    "dans",
    "sur",
    "avec",
    "que",
    "qui",
    "quoi",
    "comment",
    "peux",
    "pouvez",
    "vous",
    "moi",
    "donne",
    "donner",
    "indique",
    "indiquer",
    "dit",
    "document",
    "documentation",
    "manuel",
    "demonstration",
    "démonstration",
    "synthétique",
    "synthetique",
    "fictive",
    "fictif",
    "pompe",
    "pompes",
    "compresseur",
    "compresseurs",
    "equipment",
    "équipement",
}


def topic_supported(question: str, text: str) -> bool:
    """Garde d'abstention lexicale, pas un jugement sémantique certifié.

    Les noms d'équipements et mots de liaison seuls ne prouvent pas le sujet.
    Les synonymes sans terme commun peuvent provoquer une abstention prudente.
    """
    question = re.sub(r"\b(?:demo-)?[pc]-?\d+\b", " ", question, flags=re.I)
    terms = {t.casefold() for t in re.findall(r"[^\W\d_]{3,}", question)} - FRENCH_QUERY_STOP
    return not terms or bool(
        terms.intersection(t.casefold() for t in re.findall(r"[^\W\d_]{3,}", text))
    )


class RAGChain:
    def __init__(self, index, embeddings, generator, settings):
        self.index, self.embeddings = index, embeddings
        self.generator, self.settings = generator, settings
        self.chain = RunnableLambda(self.retrieve) | RunnableLambda(self.answer)

    def retrieve(self, request: dict):
        try:
            self.index.ensure()
            hits = []
            if self.index.documents(request["groups"]):
                if hasattr(self.embeddings, "encode_query"):
                    vector = self.embeddings.encode_query(request["question"])
                else:
                    vector = self.embeddings.encode([request["question"]])[0]
                limit = self.settings.retrieval_k
                hits = hybrid_select(
                    request["question"],
                    self.index.search(
                        vector,
                        request["groups"],
                        min(limit * 2, 8),
                        self.settings.retrieval_min_score,
                    ),
                    limit,
                )
        finally:
            # Le LLM est chargé après déchargement de BGE-M3.
            self.embeddings.unload()
        return {**request, "hits": hits}

    def answer(self, request: dict) -> Answer:
        hits = [
            hit for hit in request["hits"] if topic_supported(request["question"], hit.chunk.text)
        ]
        if not hits:
            return Answer(status="no_source", answer="Aucune source autorisée pertinente trouvée.")
        passages = json.dumps(
            [{"passage_id": h.chunk.passage_id, "text": h.chunk.text} for h in hits],
            ensure_ascii=False,
        )
        verifier = None
        if hasattr(self.generator, "verify"):
            verifier = partial(self.generator.verify, request["question"])
        return grounded_answer(self.generator.invoke(request["question"], passages), hits, verifier)

    def invoke(self, question: str, groups: list[str]) -> Answer:
        if len(question.strip()) < 10:
            return Answer(
                status="clarification", answer="Précisez l'équipement et l'information recherchée."
            )
        return self.chain.invoke({"question": question, "groups": groups})
