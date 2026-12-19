# MaintiDoc — Assistant documentaire multimodal et agentique pour la maintenance

**Projet intégrateur IA & Data · Salma Riad · 5IAD, EMSI**

MaintiDoc aide les techniciens à retrouver une information technique, vérifier ses sources et préparer une demande de maintenance soumise à une validation humaine explicite.

[Guide utilisateur](docs/GUIDE_UTILISATEUR.md) · [Architecture](docs/ARCHITECTURE.md) · [Documentation](docs/README.md) · [Tests automatisés](https://github.com/SALMA-R/PROJET-ia-generative/actions)

## Présentation du projet

L’application réunit une bibliothèque documentaire, un assistant conversationnel et un espace de suivi de maintenance. Les réponses documentaires s’appuient sur les PDF autorisés ; les citations permettent de retrouver le document et la page d’origine. Un workflow LangGraph coordonne la recherche et les outils MCP, puis suspend la création d’un ticket jusqu’à l’accord de l’utilisateur.

La démonstration locale utilise des équipements **entièrement fictifs**, `DEMO-P100` et `DEMO-C200`. Elle ne pilote aucun système industriel réel. Le parcours textuel léger a été exécuté avec E5-small, Qdrant local et Qwen2.5:1.5b. Les composants multimodaux et d’adaptation du reranker sont développés, mais leur qualité avec de vrais modèles et des photographies industrielles reste à valider.

## Problématique et objectifs

Les manuels dispersés, les historiques isolés et les réponses sans références compliquent la préparation des interventions. MaintiDoc vise à :

- centraliser la consultation des documents techniques en conservant versions, pages et droits d’accès ;
- répondre en français avec des sources vérifiables et s’abstenir lorsque les preuves manquent ;
- relier une demande à l’historique et aux tickets d’un équipement autorisé ;
- préparer un brouillon traçable, puis demander un accord explicite avant toute création ;
- intégrer progressivement photographies, recherche visuelle et évaluation des modèles ;
- permettre une démonstration locale adaptée aux ressources d’un PC Windows de 16 Go.

## Aperçu de l’application

Captures réelles prises le **19 décembre 2026** sur l’application locale, dans Microsoft Edge, sans modification du design. La connexion est capturée avec un champ de jeton vide ; les champs sensibles des vues authentifiées et les tableaux d’activité sont masqués. Les vues authentifiées utilisent un compte de démonstration ; les chiffres décrivent l’état local au moment de la capture et ne constituent pas des mesures de qualité des modèles.

### Connexion

Une page dédiée vérifie l’identité auprès de FastAPI avant d’ouvrir l’espace de travail.

![Page de connexion MaintiDoc, sans jeton renseigné](docs/screenshots/publication/connexion.png)

### Assistant IA

L’espace conversationnel regroupe la question, l’ajout d’une photographie, les sources et le contexte de maintenance. L’analyse photographique est explicitement désactivée dans le profil de démonstration utilisé ici.

![Assistant IA MaintiDoc](docs/screenshots/publication/assistant-ia.png)

### Tableau de bord

Le tableau de bord présente les documents accessibles, les équipements fictifs, les tickets et la disponibilité des services.

![Tableau de bord MaintiDoc](docs/screenshots/publication/tableau-de-bord.png)

### Bibliothèque documentaire

La bibliothèque propose la recherche, la consultation privée et l’importation selon les autorisations du compte connecté.

![Bibliothèque documentaire MaintiDoc](docs/screenshots/publication/bibliotheque-documentaire.png)

### Maintenance et tickets

Le parcours distingue la consultation de l’historique, la préparation du brouillon et l’approbation de sa création.

![Maintenance et tickets MaintiDoc](docs/screenshots/publication/maintenance-et-tickets.png)

### Évaluation et performances

Les résultats logiciels sont séparés des évaluations des modèles. Les métriques du reranker restent affichées « Non évalué » tant qu’aucune expérience conforme n’est disponible.

![Évaluation et performances MaintiDoc](docs/screenshots/publication/evaluation-et-performances.png)

### Paramètres

Cette vue expose l’état des services, le profil actif et les limites des modèles disponibles, sans afficher de secrets.

![Paramètres et état du système MaintiDoc](docs/screenshots/publication/parametres.png)

## Fonctionnalités

| Fonctionnalité | État et périmètre vérifié |
| --- | --- |
| Authentification et droits par groupe | Contrôlés côté FastAPI ; connexion, séparation des groupes et déconnexion testées |
| Ingestion et consultation des PDF | Extraction, découpage, métadonnées, stockage privé et consultation développés et testés |
| RAG textuel et citations | Parcours réel sur la démonstration légère E5-small / Qdrant local / Ollama ; abstention et refus intergroupes vérifiés |
| Corpus pédagogique | 40 PDF synthétiques, 79 pages et 144 passages indexés selon le rapport de corpus ; aucune expertise industrielle revendiquée |
| Interface française | Connexion et six vues de navigation vérifiées dans un navigateur réel |
| Historique et tickets via MCP | Serveur et client SDK réels en STDIO ; données de maintenance fictives |
| Workflow agentique | LangGraph, budgets, brouillons sourcés et interruption pour approbation ; contrôles d’identité, de contenu et d’idempotence testés |
| Photographie, CLIP, VLM, fusion et reranker | Contrats et intégration développés ; essais avec doubles logiciels, qualité des modèles réels non validée |
| Adaptation du reranker | Préparation, entraînement et comparaison implémentés ; aucun entraînement achevé ni checkpoint adapté validé |
| Bot Telegram | SDK et commandes développés ; connexion à un vrai bot restant à tester |
| PostgreSQL, MinIO et Docker Compose | Adaptateurs et configuration disponibles ; déploiement complet restant à valider |

Les preuves et leurs limites sont détaillées dans le [rapport de correction globale](docs/RAPPORT_CORRECTION_GLOBALE.md), le [rapport du corpus](docs/RAPPORT_CORPUS_DOCUMENTAIRE.md) et l’[audit académique](docs/AUDIT_CONFORMITE_PROFESSEUR.md). Les rapports datés conservent les résultats de leur campagne respective.

## Architecture technique

```mermaid
flowchart TD
    U[Technicien ou responsable] --> UI[Interface Streamlit]
    UI --> API[FastAPI : identité et droits]
    TG[Telegram : intégration à valider en réseau] -.-> API
    API --> G[Workflow LangGraph]
    G --> R[RAG textuel LangChain]
    R --> E[E5-small léger ou BGE-M3 académique]
    E --> Q[Qdrant : index et métadonnées]
    R --> O[Ollama : génération locale]
    API --> C[Catalogue et objets privés]
    G --> M[Client MCP SDK]
    M --> S[Serveur MCP STDIO]
    S --> DB[(SQLite ou adaptateur PostgreSQL)]
    G --> D[Brouillon sourcé]
    D --> H{Approbation humaine explicite}
    H -->|Accord lié au contenu| M
    H -->|Refus| X[Annulation sans création]
    G -.-> V[CLIP, VLM, fusion RRF et reranker : validation réelle à compléter]
    T[Pipeline d’adaptation du reranker] -.-> ML[MLflow : suivi des expériences]
```

Le profil local utilise SQLite, des objets privés sur disque et le moteur persistant du SDK Qdrant. Il ne nécessite pas Docker. Les index textuel et visuel ainsi que les caches des profils restent distincts. Aucun ticket n’est créé à partir de la seule réponse d’un modèle.

## Technologies utilisées

| Domaine | Technologies |
| --- | --- |
| Langage et API | Python 3.13, FastAPI, Pydantic, HTTPX |
| Interface | Streamlit, CSS et ressources SVG locales |
| Documents | PyMuPDF ; ReportLab pour les PDF synthétiques |
| Recherche et génération | LangChain, Qdrant, Transformers, PyTorch CPU, Ollama |
| Modèles du profil léger | multilingual-e5-small, Qwen2.5:1.5b |
| Orchestration et outils | LangGraph, SDK MCP, SDK Telegram |
| Données et infrastructure | SQLAlchemy, SQLite ; adaptateurs PostgreSQL et MinIO ; Docker Compose |
| Expérimentation et qualité | MLflow, pytest, Ruff, Playwright, GitHub Actions |

BGE-M3 et Qwen2.5-VL-7B-Instruct restent des cibles académiques. Leur présence dans la configuration ne signifie pas qu’ils ont été exécutés ou validés. Les dépendances sont fixées dans `requirements/` ; les poids des modèles sont conservés hors Git.

## Structure du projet

```text
MaintiDoc/
├── src/maintidoc/
│   ├── api/              # Routes, contrats et contrôles serveur
│   ├── ui/               # Connexion, navigation et six vues
│   ├── ingestion/        # Extraction et découpage des PDF
│   ├── corpus/           # Corpus pédagogique et préparation
│   ├── retrieval/        # Embeddings et index Qdrant
│   ├── generation/       # RAG, preuves et génération Ollama
│   ├── multimodal/       # Figures, CLIP, VLM, fusion et reranker
│   ├── agents/           # Planification et workflow LangGraph
│   ├── mcp_server/       # Client et serveur MCP
│   ├── storage/          # Catalogue, objets et maintenance
│   ├── security/         # Identités et autorisations
│   ├── bots/             # Intégration Telegram
│   ├── training/         # Données et adaptation du reranker
│   └── evaluation/       # Métriques et synthèse des validations
├── configs/              # Exemples et prompts publics
├── scripts/              # Lancement, corpus, contrôles et captures
├── tests/                # Tests logiciels, intégration et sécurité
├── requirements/         # Dépendances et contraintes de versions
├── infra/docker/         # Dockerfile et configurations Compose
├── docs/                 # Guides, rapports et captures réelles
├── evaluation/           # Gabarits de scénarios et résultats logiciels
└── .github/workflows/    # Intégration continue
```

Les documents privés, les bases, les identifiants, les poids, les caches et les journaux restent locaux et sont exclus de la publication.

## Installation et configuration

Prérequis pour la démonstration : **Windows, Python 3.13, Git**, de l’espace disque pour les dépendances et une mémoire suffisante. Le lancement vérifie la RAM disponible. Ollama et les caches des modèles sont nécessaires pour la génération réelle ; la navigation documentaire et MCP ne chargent pas automatiquement de modèle.

Sur une nouvelle machine, depuis PowerShell :

```powershell
git clone https://github.com/SALMA-R/PROJET-ia-generative.git MaintiDoc
Set-Location MaintiDoc
py -3.13 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -c requirements\constraints-all.txt -r requirements\application.txt -r requirements\dev.txt -r requirements\demo.txt -e .
& .\.venv\Scripts\python.exe -m pip check
```

Dans un workspace déjà installé, conserver `.venv` et les caches existants. Initialiser la configuration et les comptes uniquement s’ils sont absents :

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Sur une installation neuve uniquement ; refuse tout écrasement :
& .\.venv\Scripts\python.exe scripts\setup_demo.py
& .\.venv\Scripts\python.exe -m maintidoc.core.profile light
```

Les jetons locaux sont générés sous `artifacts/` et ne doivent jamais être partagés. `.env.example` contient seulement la configuration publique. Pour préparer les deux manuels de démonstration sur un clone neuf :

```powershell
& .\.venv\Scripts\python.exe scripts\create_demo_pdfs.py
& .\.venv\Scripts\python.exe scripts\prepare_demo_catalog.py
```

Ne pas régénérer inutilement les documents déjà présents. La génération des PDF ne constitue pas leur indexation vectorielle. Voir le [guide Windows](docs/INSTALLATION_WINDOWS.md) pour les modèles et le [guide du corpus](data/corpus/README.md) pour la préparation des 40 documents synthétiques. Aucun poids ni PDF privé n’est distribué dans ce dépôt.

## Commandes d’exécution

Depuis la racine du projet :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

| Service | Adresse locale |
| --- | --- |
| Application | http://127.0.0.1:8503 |
| Documentation interactive de l’API | http://127.0.0.1:8003/docs |
| Santé de la maintenance | http://127.0.0.1:8003/maintenance/health |

Le lanceur réutilise les services actifs compatibles, initialise les équipements fictifs et active explicitement les comptes de démonstration en local. Choisir un compte, puis cliquer sur **Se connecter**. Le bot Telegram et les modèles multimodaux restent désactivés dans ce lancement.

Ollama est démarré s’il est installé. Aucun téléchargement de poids ni inférence n’est déclenché par le lanceur. Pour vérifier le RAG avec les modèles locaux déjà présents et une mémoire suffisante :

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py --api http://127.0.0.1:8003 --output artifacts\smoke-v1-verification.json
```

## Résultats réels des tests

La campagne de publication du **19 décembre 2026** est consignée dans le [rapport de publication](docs/RAPPORT_PUBLICATION_20261219.md).

- **pytest : 282 réussites, 0 échec, 7 ignorés et 10 sous-tests réussis**.
- **Ruff : analyse et formatage conformes**.
- **Dépendances : aucune incompatibilité signalée par `pip check`**.
- **Navigateur réel : connexion, six vues, lecture MCP et déconnexion vérifiées**.

Les tests logiciels peuvent employer des modèles simulés. Ils ne prouvent ni la qualité d’un VLM ou de CLIP, ni l’efficacité d’un reranker adapté. Les tests ignorés correspondent notamment aux essais exigeant des modèles, des services ou une activation explicite.

Les validations textuelles réelles antérieures restent documentées : E5-small, Qdrant local, Qwen2.5:1.5b, citations, abstention et séparation des groupes ; le parcours texte/MCP/brouillon a également été exécuté. La campagne de publication vérifie la navigation et MCP, sans relancer d’inférence lourde.

Commandes reproductibles :

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe scripts\audit_publication.py
```

Les captures peuvent être reproduites avec `scripts/capture_publication_ui.py` après installation des dépendances de `requirements/ui-visual.txt`, avec Edge installé et les deux services locaux actifs.

## État d’avancement des quatre phases

| Phase | Réalisations étayées | Travaux restant à valider |
| --- | --- | --- |
| **1 — Socle documentaire et RAG textuel** | Ingestion, métadonnées, index E5/Qdrant local, API, citations, droits et interface ; démonstration textuelle réelle ; corpus synthétique étendu | Expertise et diversification du corpus, OCR sur scans, évaluation représentative et comparaison avec BGE-M3 |
| **2 — Multimodalité et adaptation** | Extraction des visuels, préparation photo, contrats VLM/CLIP, fusion, reranker, préparation et entraînement développés | Inférence réelle sur photographies autorisées, 800 à 1 500 triplets vérifiés, entraînement, checkpoint et comparaison nDCG@5/MRR@10 |
| **3 — Agents et outils métier** | Workflow LangGraph, client/serveur MCP réels, historique fictif, brouillon et approbation humaine avec ACL et idempotence | Démonstration multimodale complète, évaluation des brouillons et robustesse sur des situations représentatives |
| **4 — Intégration, déploiement et évaluation** | Application web intégrée, tests et CI, documentation, adaptateurs et bot développés | Bot Telegram réel, déploiement Docker/PostgreSQL/MinIO, scénarios humains revus et mesures de qualité, latence et ressources |

Aucune phase n’est présentée comme intégralement achevée. La [matrice des 25 livrables](docs/AUDIT_CONFORMITE_PROFESSEUR.md#5-matrice-des-25-livrables-officiels) et le [bilan du corpus](docs/RAPPORT_CORPUS_DOCUMENTAIRE.md) détaillent les preuves datées et les critères encore ouverts.

## Limites et perspectives

Le corpus actuel est pédagogique et synthétique : 40 PDF ne représentent pas 40 manuels constructeur indépendants. Aucun contenu n’est certifié par un expert industriel. Les photographies industrielles autorisées, les scans et un protocole d’annotation humain restent nécessaires.

Les modèles visuels réels, l’adaptation du reranker et la comparaison expérimentale ne sont pas validés. Les quelque 150 scénarios fournis sont des gabarits synthétiques à revoir ; ils ne constituent pas une évaluation achevée. Les quelques temps observés sur la démonstration ne permettent pas de revendiquer un p95 ou une performance générale.

Les prochaines étapes portent sur un corpus autorisé et expertisé, une campagne multimodale sur matériel adapté, des partitions d’apprentissage sans fuite, une comparaison reproductible des modèles et la validation du déploiement complet. Voir les [limites et règles de sécurité](docs/LIMITES_SECURITE.md) et le [guide des expérimentations GPU](docs/GPU_ET_EXPERIMENTATIONS.md).

## Auteure

**Salma Riad — 5IAD, EMSI**

Projet intégrateur en intelligence artificielle générative, multimodale et agentique appliquée à la maintenance.
