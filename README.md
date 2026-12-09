# MaintiDoc

**Assistant documentaire multimodal et agentique pour la maintenance**

Projet intégrateur IA & Data : aider un technicien à retrouver une information
technique vérifiable, consulter l'historique d'un équipement et préparer une
demande de maintenance soumise à une approbation humaine explicite.

Reprise du **9 décembre 2026** : version complète `882f045` récupérée, environnement
isolé restauré et Assistant principal à trois colonnes. Voir le
[rapport de récupération et de refonte](docs/RECUPERATION_VERSION_COMPLETE.md) et
[l'audit officiel des 25 livrables](docs/AUDIT_CONFORMITE_PROFESSEUR.md).
Aucun push de cette refonte sans accord.

## Problématique et objectifs

Les manuels sont dispersés, les références difficiles à retrouver et les décisions
de maintenance doivent rester traçables. MaintiDoc relie documents, recherche et
workflow métier en conservant les droits d'accès et les pages sources.

- Interroger les PDF autorisés en français et consulter les citations.
- Préparer les photographies et la recherche multimodale, sans masquer les limites des modèles.
- Consulter les historiques et tickets via un véritable serveur MCP.
- Interrompre le workflow LangGraph avant toute création de ticket.
- Proposer une démonstration locale adaptée à un PC Windows de 16 Go.

## Fonctionnalités et statut

| Fonction | État |
| --- | --- |
| PDF : extraction, métadonnées, consultation privée | Implémenté et testé ; préparation possible sans modèle |
| RAG textuel E5-small / Ollama / Qdrant | Profil léger réel ; modèle et services nécessaires |
| Citations et groupes d'accès | Contrôlés côté serveur, tests automatisés |
| Interface française | Assistant principal à trois colonnes, six vues conservées, sources et approbation dans la conversation |
| LangGraph et MCP | Workflow réel, historique fictif, interruption, approbation et idempotence |
| CLIP, RRF, VLM, reranker | Intégrés ; qualité avec modèles multimodaux réels non validée |
| Fine-tuning | Pipeline et métriques développés ; annotations et entraînement restants |
| Telegram | Commandes développées ; essai réseau conditionné à un vrai jeton |
| PostgreSQL / MinIO / Docker | Adaptateurs et configuration disponibles ; déploiement complet non validé |

Les équipements `DEMO-P100` et `DEMO-C200` et leurs manuels sont **synthétiques**.
Aucune action n'est reliée à un équipement industriel réel. Les simulations des
tests ne sont jamais présentées comme une validation des modèles.

## Architecture

```mermaid
flowchart TD
    U[Streamlit / Telegram] --> A[FastAPI : identité et droits]
    A --> G[LangGraph]
    G --> R[RAG textuel : LangChain]
    R --> Q[Qdrant serveur ou moteur local]
    R --> O[Ollama : génération locale]
    G --> V[CLIP / RRF / reranker / VLM optionnels]
    G --> M[Client MCP → serveur MCP STDIO]
    M --> D[(SQLite ou PostgreSQL)]
    G --> H[Interruption : validation humaine]
    H --> M
    A --> F[Catalogue et objets privés / MinIO]
    T[Adaptation du reranker] --> L[MLflow]
```

Le mode Qdrant local est un moteur persistant réel du SDK, avec répertoires texte
et visuel distincts. Il évite le démarrage de Docker pour la démonstration.
Le serveur Docker reste le mode par défaut hors option locale ; ses données ne
sont pas migrées automatiquement.

## Technologies

Python 3.13, FastAPI, Pydantic, Streamlit, PyMuPDF, LangChain, LangGraph, MCP,
Qdrant, Ollama, Transformers, PyTorch CPU, SQLAlchemy, PostgreSQL, MinIO et MLflow.
Les versions sont fixées dans `requirements/` ; aucune clé d'API payante requise.

BGE-M3 et Qwen2.5-VL-7B-Instruct restent les cibles académiques. Le profil textuel
léger utilise E5-small et Qwen2.5:1.5b ; les collections et caches sont séparés.

## Structure

```text
src/maintidoc/
  api/            API V1, multimodale et complète
  ui/             application, six pages, client HTTP et thème local
  ingestion/      PDF, extraction et découpage
  retrieval/      embeddings et Qdrant
  generation/     chaîne RAG et Ollama
  multimodal/     figures, CLIP, fusion et VLM
  agents/         workflow LangGraph et validation humaine
  mcp_server/     client et serveur MCP
  storage/        catalogue, objets et maintenance
  training/       données et adaptation du reranker
scripts/          lancement, démonstration, contrôles
tests/           tests unitaires, intégration et sécurité
configs/          exemples publics et prompts versionnés
infra/docker/     Dockerfiles et Compose
docs/            guides, rapports et preuves de contrôle
evaluation/      gabarits synthétiques non relus
```

## Prérequis et installation Windows

Depuis la racine existante, conserver l'environnement `.venv` s'il est présent.
Sur une nouvelle machine seulement : Python 3.13 et un environnement virtuel.

```powershell
# Uniquement si .venv n'existe pas :
py -3.13 -m venv .venv
# Installation des bibliothèques, aucun poids de modèle :
& .\.venv\Scripts\python.exe -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -c requirements\constraints-all.txt -r requirements\application.txt -r requirements\dev.txt -r requirements\demo.txt -e .
& .\.venv\Scripts\python.exe -m pip check
```

PyTorch représente une dépendance volumineuse. Sur ce PC, il est déjà installé
avec le support CPU. Ne pas réinstaller inutilement les bibliothèques ni les poids.

Copier `.env.example` vers `.env` seulement si `.env` est absent. Les secrets
restent vides dans l'exemple. Sur un clone neuf, initialiser les comptes avec
`scripts/setup_demo.py` ; ce script refuse d'écraser les identifiants existants.
Les jetons privés sont conservés sous `artifacts/`, hors Git.

## Lancement de la démonstration

```powershell
# Active le profil léger sans écraser les autres paramètres privés :
& .\.venv\Scripts\python.exe -m maintidoc.core.profile light
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

- Interface : **http://127.0.0.1:8503**
- API et Swagger : **http://127.0.0.1:8003/docs**
- Santé applicative : **http://127.0.0.1:8003/maintenance/health**

Le lanceur contrôle la mémoire, initialise les équipements fictifs et réutilise
les services actifs. Il active les comptes de démonstration **localement et
explicitement**, désactive les modèles multimodaux et le démarrage automatique du
bot. Sans ce lanceur, le chargement assisté des comptes est désactivé par défaut
(`MAINTIDOC_UI_DEMO_LOGIN=false`). Les droits restent vérifiés par FastAPI.

Pour préparer les deux PDF de démonstration existants sans IA :

```powershell
& .\.venv\Scripts\python.exe scripts\prepare_demo_catalog.py
```

Sur un clone dépourvu des deux PDF et du manifeste, les générer une fois avec
`scripts/create_demo_pdfs.py`. Ne pas régénérer les manuels déjà présents.

### RAG réel avec les modèles locaux déjà installés

Vérifier la mémoire et la présence du cache E5-small. Si Ollama n'est pas déjà
actif, le lancer dans un terminal dédié :

```powershell
$env:OLLAMA_NUM_PARALLEL='1'
$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:OLLAMA_KEEP_ALIVE='0'
ollama serve
```

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py --api http://127.0.0.1:8003 --output artifacts\smoke-v1-verification.json
```

Le scénario ingère les deux PDF, vérifie la génération française, les citations,
les accès et l'abstention. Les modèles sont chargés successivement et protégés
par des gardes mémoire. Aucun téléchargement de poids n'est automatique.

## Tests et validation

Sur un clone neuf, générer d’abord les deux manuels synthétiques avec
`& .\.venv\Scripts\python.exe scripts\create_demo_pdfs.py`. Le workflow GitHub Actions
effectue cette préparation avant pytest ; les PDF générés restent exclus de Git.
Les dépendances de génération sont dans `requirements/demo.txt` (ReportLab).

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe scripts\audit_publication.py
```

Dernière vérification du 9 décembre 2026 dans le `.venv` MaintiDoc :
**217 réussites, 0 échec, 7 ignorés et 10 sous-tests réussis**. La référence récupérée
202/7 a d'abord été reproduite avant refonte. Après les derniers ajustements visuels,
27 tests UI ont de nouveau réussi. Les skips ne sont pas des réussites.

Le RAG léger réel a réussi séparément : E5-small, Qdrant local, Qwen2.5:1.5b,
citation exacte page 1, refus intergroupes et information absente. Dans Brave,
les six vues et le parcours conversation → réponse/citation/historique MCP →
brouillon → accord explicite → ticket fictif ont été vérifiés. Les tests AppTest
utilisent des réponses HTTP simulées ; les modèles CLIP/VLM et le fine-tuning
restent non validés. Voir les [preuves et limites](docs/RECUPERATION_VERSION_COMPLETE.md).

La [correction UI/UX](docs/RAPPORT_CORRECTION_INTERFACE.md) documente la revue
réelle dans Edge, les captures masquées et les contrôles responsive des six pages.

## Aperçu réel de l’interface

![Tableau de bord MaintiDoc — données synthétiques](docs/screenshots/uiux/page-0.png)

Cette capture historique précède la refonte conversationnelle du 9 décembre.
Les champs de jeton sont masqués dans les captures. Le
[rapport des tests](docs/RAPPORT_TESTS.md) distingue les simulations des essais réels.

## Sécurité et limites

- Aucun ticket sans approbation explicite liée au propriétaire et au contenu exact.
- PDF, figures, photographies et états de workflow soumis aux droits serveur.
- Secrets, données privées, poids et bases locales exclus de Git et du contexte Docker.
- Le modèle académique VLM 7B n'est pas validé sur ce PC de 16 Go.
- Aucun fine-tuning achevé ni comparaison expérimentale de rerankers revendiquée.
- Les 150 fiches d'évaluation sont des gabarits **synthétiques et non relus**.
- Telegram, PostgreSQL, MinIO et Docker nécessitent des essais réels séparés.
- Les deux PDF officiels ont été lus intégralement ; la matrice des 25 livrables
  distingue les preuves réelles, les simulations et les exigences encore ouvertes.

## Guides

- [Sommaire de la documentation](docs/README.md)
- [Architecture technique](docs/ARCHITECTURE.md)
- [Guide utilisateur](docs/GUIDE_UTILISATEUR.md)
- [Démonstration devant le professeur](docs/GUIDE_DEMONSTRATION_PROFESSEUR.md)
- [Installation Windows](docs/INSTALLATION_WINDOWS.md)
- [API complète](docs/API_COMPLETE.md)
- [Traçabilité des livrables](docs/LIVRABLES_COMPLETS.md)
- [Limites et sécurité](docs/LIMITES_SECURITE.md)
- [Publication GitHub](docs/PUBLICATION_GITHUB.md)

Dépôt cible : https://github.com/SALMA-R/PROJET-ia-generative.git. Publication uniquement après
contrôle de l'index Git, de l'historique et confirmation explicite du push.
