# Architecture technique MaintiDoc

Référence principale de l’architecture actuelle. Les modules existants sont conservés.
Le backend est modulaire ; Streamlit et Telegram passent par FastAPI, qui vérifie
l’identité et les groupes. Les modèles ne décident jamais des autorisations.

## Profil local et cible académique

| Composant | Profil léger local | Cible ou adaptateur disponible |
| --- | --- | --- |
| Embeddings | E5-small | BGE-M3, collection séparée |
| Génération | Qwen2.5:1.5b via Ollama | Modèle configurable |
| Recherche | Qdrant persistant local | Serveur Qdrant |
| Métadonnées et maintenance | SQLite | PostgreSQL |
| Fichiers privés | Disque local | MinIO |
| Vision | Désactivée dans le lanceur léger | CLIP multilingue et VLM ; validation réelle restante |

Entrées principales : `src/maintidoc/ui/full_app.py` et
`src/maintidoc/api/full_app.py`. L’interface comporte six pages.
L’extraction PDF précède le découpage, les embeddings et l’indexation Qdrant.
La recherche filtre les groupes avant de transmettre les passages au générateur.
Les citations sont liées aux documents et pages récupérés.

Les noms de modèles et technologies préparées ne constituent pas une preuve
expérimentale. Consulter [les limites](LIMITES_SECURITE.md), [les tests](RAPPORT_TESTS.md)
et [les livrables](LIVRABLES_COMPLETS.md).

## Composants et flux

```mermaid
flowchart TD
  UI[Streamlit français / Telegram privé] --> API[FastAPI complet : identité serveur]
  API --> G[LangGraph : analyse déterministe de la demande]
  G --> R[RAG V1 : E5 ou BGE / Qdrant / fusion hybride lexicale / Ollama]
  G --> V[V2 : photos / CLIP / RRF / reranker / VLM]
  G --> M[Client MCP STDIO → serveur MCP]
  M --> DB[(SQLite démonstration ou PostgreSQL)]
  G --> H[Interruption humaine]
  H --> A[Approbation authentifiée / empreinte / expiration]
  A --> M
  API --> C[Catalogue de métadonnées]
  C --> DB
  C --> O[Objets locaux ou MinIO privés]
  FT[Adaptation reranker hors ligne] --> ML[MLflow : paramètres / artefacts / métriques réelles]
```

Les points d'entrée V1/V2 demeurent utilisables. L'application complète monte V2,
qui monte V1. Les anciens index et modèles ne sont ni migrés ni remplacés.
L'analyse d'intention LangGraph est **déterministe** (question, photo, historique,
brouillon demandé), pas présentée comme un classifieur LLM entraîné. La réponse
documentaire utilise les véritables adaptateurs V1/V2 si leurs ressources existent.
Les nœuds de contrôle, historique, vérification, réponse, brouillon, interruption
et création sont exécutables, pas des outils renvoyant une prétendue réponse IA.

Un checkpointer LangGraph mémoire permet l'interruption dans une exécution. Les
requêtes, réponses, brouillons et décisions métier sont aussi persistés dans SQL.
Après redémarrage, le graphe se reconstruit à partir de cet état, sans relancer la
génération déjà enregistrée, s'arrête au même contrôle humain, puis reprend par
`Command(resume=...)`. Ce n'est pas un checkpointer PostgreSQL LangGraph natif.
Une écriture MCP commise avant panne est récupérée grâce au brouillon unique.

Les transactions SQLite utilisent `BEGIN IMMEDIATE`. PostgreSQL utilise des
verrous de lignes et contraintes uniques. L'autorisation stocke seulement le hash
du jeton aléatoire ; elle lie propriétaire, équipement, contenu exact et expiration.
Le champ unique `draft_id` des tickets est la clé d'idempotence serveur.

Les fichiers sont nommés par SHA-256 dans le stockage objet. Le catalogue porte
les métadonnées et groupes ; l'API vérifie les droits avant lecture. Les écritures
Qdrant et objet/SQL ne forment pas une transaction distribuée : une erreur après
indexation peut nécessiter une réingestion idempotente. Aucun original V1 n'est
supprimé. Aucun accès public MinIO ni lien signé automatique n'est exposé.

Les profils et prompts sont versionnés sous `configs/`, dont `prompts/agent-v1.json`.
Le workflow journalise sa version et son empreinte ; les contraintes de sécurité
sont codées côté serveur et ne dépendent pas de l'obéissance à un prompt.

Sources techniques consultées : [LangGraph interrupt](https://reference.langchain.com/python/langgraph/types/interrupt),
[SDK MCP officiel](https://github.com/modelcontextprotocol/python-sdk),
[Telegram Bot API](https://core.telegram.org/bots/api).

## Annexe : cadrage initial conservé

Le texte suivant décrit la préparation initiale, pas le statut actuel des phases.

### Répartition initiale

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
