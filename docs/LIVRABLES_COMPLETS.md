# Traçabilité L1.1 à L4.7

> **Mise à jour du 9 décembre 2026 : ce tableau est une archive provisoire.**
> Les PDF officiels sont désormais disponibles et ont été lus intégralement.
> Les intitulés historiques L2/L3/L4 ci-dessous ne sont pas la numérotation officielle.
> La référence actuelle est [l'audit des 25 livrables](AUDIT_CONFORMITE_PROFESSEUR.md#5-matrice-des-25-livrables-officiels),
> établi sur la version complète récupérée et les validations du 9 décembre.

État au 23 novembre 2026. **Les PDF du professeur ne sont pas présents.** Les
intitulés L3/L4 ci-dessous sont une correspondance de travail avec la demande de
l'étudiante, pas une transcription certifiée de la feuille du professeur Youssfi.

| Livrable | Réalisation / preuve | État réel |
| --- | --- | --- |
| L1.1 Cadrage/architecture | docs/phases/L1.1, architecture complète | Documenté, cadrage officiel à confirmer |
| L1.2 Ingestion | ingestion PDF/chunking/OCR optionnel | Tests légers et ingestion historique réelle ; OCR à valider |
| L1.3 Index/métadonnées | Qdrant E5/BGE séparés, ACL | Profil léger réel historique ; BGE non validé en inférence |
| L1.4 API/RAG | LangChain/Ollama/FastAPI | V1 légère réelle historique ; régression légère réussie |
| L1.5 Interface | UI V1 conservée, tableau de bord complet | AppTest et serveur HTTP ; navigation navigateur complète à vérifier |
| L1.6 Tests | rapport V1, suite actuelle | Validé dans le périmètre de démonstration déclaré |
| L2.1 Extraction | PyMuPDF, originaux, empreintes, ACL | Exécuté sur fixtures et démos ; démos sans figure |
| L2.2 VLM | Qwen cible / SmolVLM alternatif, photos, citations | Développé, tests simulés ; modèle réel absent |
| L2.3 Recherche visuelle | CLIP multilingue, collection séparée | Développé, encodeur simulé ; CLIP réel non testé |
| L2.4 Fusion/intégration | RRF/reranker/contexte/UI/API | Parcours simulé testé ; qualité réelle à mesurer |
| L2.5 Fine-tuning | triplets, séparation, entraînement, MLflow | Pipeline et client MLflow testés ; données/entraînement absents |
| L2.6 Évaluation | nDCG@5, MRR@10, comparaison gelée | Calculs testés ; résultats expérimentaux non disponibles |
| L3.1 Orchestration | agents/workflow.py | LangGraph réel exécuté ; routage déterministe |
| L3.2 MCP | serveur/client STDIO | Trois outils réellement appelés |
| L3.3 Historique/tickets | SQLAlchemy SQLite/PostgreSQL | SQLite réel ; PostgreSQL restant |
| L3.4 Validation humaine | interrupt/reprise/empreinte | Tests réels de contrôle et création fictive après accord |
| L3.5 Sécurité | ACL, révocation, annulation, expiration, unicité | Tests de politiques et concurrence réussis |
| L3.6 Tests/documentation | rapport V3, smoke_agent | Parcours API/MCP réel ; RAG/VLM combinés dépendants V2 |
| L4.1 Application web | cinq onglets français | Serveur actif et AppTest ; vérification visuelle humaine restante |
| L4.2 Bot Telegram | huit commandes, identités privées | Code et HTTP simulé testés ; réseau/jeton manquants |
| L4.3 Infrastructure | PostgreSQL/MinIO/Qdrant, Compose | Adaptateurs locaux/config testés ; services réels non exécutés |
| L4.4 Sécurité | authentification, sources, approbation | Démonstration locale testée ; pas audit production |
| L4.5 MLOps | MLflow, prompts/config versionnés | Client SQLite réel historique ; serveur et entraînement restants |
| L4.6 Évaluation | 150 fiches, rapport d'évaluation | Gabarits non relus ; campagne qualité restante |
| L4.7 Livraison | guides, README, tests, publication | Préparé ; pas publié sur GitHub, conformité finale à confirmer |

Le statut « développé » n'est jamais assimilé à une validation d'un modèle réel.
