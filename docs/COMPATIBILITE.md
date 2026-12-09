# Versions et compatibilité

Ce relevé décrit la sélection initiale. Les dépendances de phase 1 sont maintenant
installées, avec ReportLab 5.1.0 pour la génération de démo. Relevé effectif :
`requirements/phase1.lock.txt`. Contrôles : `docs/checks/phase1-validation.json`.
Les statuts ci-dessous restent ceux de la préparation, pas ceux de la V1.

Vérification réalisée le **17 novembre 2026**, depuis Windows x64 et Python 3.13.15.
Les métadonnées ont été consultées sur l'index officiel [PyPI](https://pypi.org/).
`docs/checks/package-metadata.json` conserve le relevé des versions les plus récentes
consultées, **pas une liste de versions toutes retenues** : PyMuPDF 2.1 a notamment
été écarté au profit de 1.27.2, dont les métadonnées ne déclarent pas de dépendance.
Le rapport pip `docs/checks/dependencies-all.json` fait foi pour la sélection résolue.

## Versions directes retenues

| Usage | Paquet / version | État |
| --- | --- | --- |
| Interpréteur | Python 3.13.15 (`>=3.13,<3.14`) | Installé et vérifié |
| Installation | pip 26.2.1, setuptools 84.2.1 pour le build | pip vérifié ; build éditable réussi |
| Configuration | pydantic-settings 2.16.3 | Installé |
| HTTP | httpx 0.28.1 | Installé |
| Développement | pytest 9.2.0, ruff 0.17.5 | Installés ; aucun test métier à ce stade |
| API et UI | FastAPI 0.163.1, Uvicorn 0.54.0, Streamlit 1.67.0 | Résolus, non installés |
| PDF | PyMuPDF 1.27.2 | Résolu, non installé |
| Vecteurs | qdrant-client 1.20.0 | Résolu, non installé |
| RAG | LangChain 1.5.0 | Résolu, non installé |
| Découpage | langchain-text-splitters 1.1.3 | Résolu, non installé |
| Adaptateurs | langchain-huggingface 1.2.3, langchain-qdrant 1.1.0, langchain-ollama 1.1.0 | Résolus, non installés |
| Encodage | sentence-transformers 6.3.0 | Résolu, non installé |
| Modèles | Transformers 5.23.0, torch 2.15.0 | Résolus, non installés |
| Images | Pillow 13.0.0 | Résolu, non installé |
| Évaluations | mlflow-skinny 3.18.0 | Résolu, non installé |
| Agents | LangGraph 1.2.22, MCP SDK 2.3.0 | Résolus, non installés |
| Données | psycopg[binary] 3.3.9, minio 7.2.20 | Résolus, non installés |
| Bot | python-telegram-bot 22.8 | Résolu, non installé |
| Entraînement optionnel | peft 0.21.3, datasets 5.2.0, accelerate 1.16.0 | Résolus, non installés |

## Vérifications de compatibilité effectuées

Une simulation cumulée a réussi avec code de sortie **0** :

```powershell
& .\.venv\Scripts\python.exe -m pip install --dry-run --ignore-installed --only-binary=:all: --report docs\checks\dependencies-all.json -r requirements\phase4.txt -r requirements\training.txt -r requirements\dev.txt
```

Cette résolution vérifie simultanément toutes les phases et l'option entraînement,
les contraintes de versions et la disponibilité de wheels compatibles Windows/Python.
Elle consulte les métadonnées sans installer ces dépendances. Le rapport conserve
les URL et empreintes des distributions sélectionnées, dont une wheel torch
`cp313-cp313-win_amd64` et une wheel PyMuPDF `cp310-abi3-win_amd64` compatible 3.13.

Les contraintes transitives du résultat sont figées dans
`requirements/constraints-all.txt`, chargé par `base.txt` ; une contrainte ne
déclenche pas l'installation d'un paquet. Les dépendances réellement installées
dans le socle sont relevées dans `requirements/prep.lock.txt`.
Pour reproduire ce socle :

```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements\prep.lock.txt -e .
```

Cette réinstallation nécessite l'accès à l'index pour le backend de build
setuptools dans un environnement temporaire isolé. Une simulation de réinstallation
éditable entièrement hors ligne a échoué faute de ce backend dans `.venv` ; cela
n'affecte pas le paquet déjà installé. Le contrôle hors ligne du relevé
`prep.lock.txt` est effectué séparément, sans reconstruire le paquet éditable.

Le SDK MCP 2.x et LangChain 1.x seront développés avec leur documentation
correspondante ; ne pas recopier sans adaptation des exemples de leurs anciennes API.
LangChain dépend de LangGraph transitivement ; cela ne commence pas la phase 3.
L'adaptateur Hugging Face est utilisé sans l'extra `full`, qui impose une autre
plage de sentence-transformers. La combinaison retenue a été acceptée par pip.

Une résolution réussie **ne prouve pas** les imports des paquets non installés,
les performances CPU, le fonctionnement des modèles, les API serveur Qdrant ou
MCP, ni la compatibilité réelle d'un futur checkpoint. Ces vérifications seront
faites dans leur phase, avant d'annoncer une fonctionnalité opérationnelle.

## Modèles et services

- [BGE-M3, fiche officielle BAAI](https://huggingface.co/BAAI/bge-m3) : embeddings
  textuels multilingues, 1 024 dimensions, longueur maximale annoncée 8 192 tokens.
  Limite de départ : 512 tokens et lot de 1 sur CPU. Aucun poids téléchargé.
- LLM candidat : `qwen2.5:3b` via Ollama, quantification et révision à figer lors
  du choix effectif ; vérifier son français et sa fidélité aux sources.
- [SmolVLM2-2.2B-Instruct, fiche officielle](https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct) :
  candidat VLM compact, sans garantie préalable sur les schémas ou le français.
  Encodeur visuel conjoint et reranker restent à choisir sur le corpus.
- [Installation officielle PyTorch](https://pytorch.org/get-started/locally/) :
  privilégier CPU ; aucune prise en charge CUDA présumée sur l'AMD intégrée.
- [FAQ officielle Ollama](https://docs.ollama.com/faq) : le déchargement peut être
  piloté par `keep_alive`. Les paramètres `OLLAMA_*` doivent concerner son serveur,
  et ne sont pas appliqués par le simple chargement de Settings.

Ollama 0.33.2, Docker 29.8.2 et Compose 5.5.1 sont déjà installés. Leurs serveurs
sont inaccessibles au diagnostic. Les versions serveur de Qdrant, PostgreSQL,
MinIO et du serveur MLflow restent à sélectionner et tester ; ne pas assimiler
les versions de leurs clients Python aux versions des serveurs.

La licence de chaque modèle, corpus et dépendance, notamment PyMuPDF, devra être
revue avant diffusion des livrables. Aucun service payant n'est utilisé.
