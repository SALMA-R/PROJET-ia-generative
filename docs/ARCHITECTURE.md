# Architecture préparée

Le paquet suit une disposition `src/`, installée en mode éditable dans `.venv`.
Les modules de phase 1 sont désormais implémentés. Les modules des phases 2 à 4
restent réservés. Voir [L1.1](phases/L1.1_CADRAGE_ARCHITECTURE.md) pour l'architecture
réalisée ; la table ci-dessous conserve la répartition initiale des responsabilités.

| Module | Responsabilité future | Phase |
| --- | --- | --- |
| `core` | Configuration typée et services transversaux | Préparation puis toutes |
| `api` | Routes, schémas et dépendances FastAPI | 1 |
| `ui` | Interface Streamlit, appels à l'API | 1 |
| `ingestion` | Extraction PDF, provenance et chunking | 1 |
| `retrieval` | Embeddings, Qdrant et recherche filtrée | 1 puis 2 |
| `generation` | Appels au LLM, contexte et citations | 1 |
| `security` | Identité, rôles et contrôle d'accès | 1 puis 4 |
| `multimodal` | Images, VLM, encodeur conjoint et fusion | 2 |
| `training` | Préparation de données et fine-tuning ciblé | 2 |
| `evaluation` | Métriques et protocoles exécutables | 1 à 4 |
| `agents` | Graphe, interruptions et reprise | 3 |
| `mcp_server` | Outils typés d'historique et de tickets | 3 |
| `storage` | Adaptateurs PostgreSQL et MinIO | 3 |
| `bots` | Adaptateur Telegram vers l'API | 4 |

Flux visé : interface web/bot → API et identité → recherche/agents → adaptateurs
de modèles et stockage. Les clients ne portent ni secrets d'infrastructure ni
autorité de création de ticket. Le modèle propose ; le serveur impose les règles.

Conserver une frontière entre extraction, recherche et génération pour tester
chaque composant, remplacer un modèle et tracer les sources. Une citation doit
contenir l'identité et la version du document, la page et l'extrait prouvé.
Les métadonnées de droits accompagnent textes, images et objets dérivés.

Les interfaces détaillées seront ajoutées au moment de leur utilisation pour
éviter une abstraction prématurée. `tests/` et `evaluation/` accueillent des
vérifications réelles dès que les fonctionnalités correspondantes existent.
