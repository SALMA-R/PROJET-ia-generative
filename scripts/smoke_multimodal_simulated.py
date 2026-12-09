"""Vérification de RRF sur rangs inventés, pas une évaluation de pertinence CLIP."""

import json

from maintidoc.multimodal.fusion import reciprocal_rank_fusion
from maintidoc.multimodal.search_models import RetrievalEvidence
from maintidoc.security.auth import Principal


def main():
    def item(key, group="pompes"):
        return RetrievalEvidence(
            key=key,
            modality="text",
            document_id="SIMULATED",
            document="SIMULATED.pdf",
            version="test",
            page=1,
            equipment_family=group,
            allowed_groups=(group,),
            text="Donnée simulée, aucun passage documentaire réel.",
        )

    a, b, c, forbidden = item("a"), item("b"), item("c"), item("secret", "compresseurs")
    principal = Principal(name="SIMULATED-reader", groups=["pompes"])
    results = reciprocal_rank_fusion(
        {"text": [forbidden, a, a, b], "visual": [b, c, a]},
        principal,
    )
    assert [hit.evidence.key for hit in results] == ["b", "a", "c"]
    assert all(hit.evidence.key != "secret" for hit in results)
    print(
        json.dumps(
            {
                "mode": "SIMULATED_RRF_ONLY_NO_CLIP",
                "k": 60,
                "results": [
                    {
                        "key": hit.evidence.key,
                        "rrf_score": hit.rrf_score,
                        "ranks": hit.channel_ranks,
                    }
                    for hit in results
                ],
                "duplicate_boost": False,
                "forbidden_result_returned": False,
                "quality_evaluation": None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
