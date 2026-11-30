# Architecture complète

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
