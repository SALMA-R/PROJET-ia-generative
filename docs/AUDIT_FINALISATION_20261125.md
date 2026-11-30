# Audit de reprise — 25 novembre 2026

Le workspace existant a été conservé. Aucun projet n'a été recréé.

## Phases

| Phase | Logiciel | Validation expérimentale |
| --- | --- | --- |
| V1 RAG | Complet (PDF, chunks, embeddings, Qdrant, citations) | Démonstration légère réelle historique du 17 novembre ; non relancée le 25 (RAM ~2,09 Gio, Qdrant/Ollama absents) |
| V2 multimodal | Complet en simulation ; CLIP/VLM/reranker gated | Non exécuté (modèles non autorisés / désactivés) |
| V3 agent/MCP/HITL | Complet sur équipements fictifs | Tests pytest réels SQLite/MCP le 25 novembre |
| V4 UI/API/Telegram/infra | Complet en local SQLite | API+UI lancées si RAM ≥ 1,5 Gio ; PostgreSQL/MinIO/Docker/Telegram réseau non validés |

## Modules fonctionnels vérifiés par tests

Ingestion PDF, chunking, RAG avec citations refusant les inventions, hybride
lexical+dense, ACL, LangGraph, MCP (`get_equipment_history`, `get_open_tickets`,
`create_ticket`), approbation humaine, idempotence, catalogue, objets, bot
(commandes simulées), tableau de bord Streamlit (AppTest).

## Incomplet / simulé / conditionnel

- Inférence BGE-M3, CLIP, Qwen2.5-VL-7B, SmolVLM, reranker réel.
- Fine-tuning.
- Telegram réseau (aucun jeton créé).
- PostgreSQL, MinIO, Compose complet.
- 150 scénarios d'évaluation : fiches **synthétiques non relues**, pas des
  métriques expérimentales.
- PDF originaux du professeur toujours absents de `data/professor`.

## Modifications Codex antérieures

Conservées : V1/V2, graphe LangGraph, MCP, FastAPI 8003, Streamlit, lanceur
Windows, rapports V3/V4. Cette reprise n'a pas remplacé ces modules.
