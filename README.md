# MaintiDoc — assistant documentaire multimodal et agentique

**État au 25 novembre 2026 : application complète développée, validation partielle
selon les composants.** 183 tests réussis, 7 ignorés, aucun échec ; les simulations
ne constituent pas une validation des modèles multimodaux. Reprise documentée dans
[l'audit du 25 novembre](docs/AUDIT_FINALISATION_20261125.md) et
[le rapport de tests](docs/RAPPORT_TESTS.md).

- [Lancer sur Windows](docs/INSTALLATION_WINDOWS.md) · [Guide utilisateur](docs/GUIDE_UTILISATEUR.md)
- [Architecture complète](docs/ARCHITECTURE_COMPLETE.md) · [API](docs/API_COMPLETE.md)
- [Démonstration reproductible](docs/DEMONSTRATION_COMPLETE.md)
- [Livrables et statuts](docs/LIVRABLES_COMPLETS.md) · [Évaluation](docs/RAPPORT_EVALUATION.md)
- [Rapport V3](docs/RAPPORT_VALIDATION_V3.md) · [Rapport V4](docs/RAPPORT_VALIDATION_V4.md)
- [Limites et sécurité](docs/LIMITES_SECURITE.md) · [Publication GitHub](docs/PUBLICATION_GITHUB.md)
- [Guide devant le professeur](docs/GUIDE_DEMONSTRATION_PROFESSEUR.md) · [Rapport de tests](docs/RAPPORT_TESTS.md)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1
```

Interface **http://127.0.0.1:8503**, API **http://127.0.0.1:8003**. Ce lanceur
ne démarre ni Docker ni un modèle IA et vérifie les services avant de les doubler.
Le parcours tickets fonctionne sans modèle ; le RAG nécessite Qdrant/Ollama et
une marge RAM suffisante. Avec environ 2,19 Gio libres après interfaces, aucune
inférence n'a été relancée. Aucun modèle supplémentaire acquis.

V1 : démonstration légère réelle historique. V2 : intégrée, tests multimodaux
simulés, modèles/annotations et entraînement restants. V3 : graphe LangGraph/MCP
et approbations réellement testés sur données fictives. V4 : UI/API locales
démarrées ; Telegram réseau, PostgreSQL/MinIO et conteneurs restent à valider.
Les consignes PDF originales du professeur sont toujours absentes.

## Référence V1 et commandes historiques

Les constats de services actifs ci-dessous concernent les contrôles datés de V1,
pas l'état actuel du PC. Les points d'entrée V1 et son profil léger sont conservés.

Assistant local de maintenance : ingestion PDF, recherche textuelle BGE-M3/Qdrant,
chaîne LangChain/Ollama, citations vérifiées, API FastAPI et interface Streamlit.

**Phase 1 : profil léger implémenté, scénario RAG réel réussi le 17 novembre 2026.**
Le [rapport de validation actuel](docs/RAPPORT_VALIDATION_V1.md) distingue les
contrôles réussis, les services démarrés et les essais bloqués par la RAM/les poids.
Le [profil léger](docs/PROFIL_LEGER_V1.md) utilise E5-small et Qwen2.5:1.5b,
avec cache et collection séparés. BGE-M3 reste la cible académique, toujours disponible.
Le contrôle du 19 novembre confirme les services et l'index ; une nouvelle inférence
reste conditionnée à la RAM disponible (minimum 2,2 Gio pour le profil léger).
Les PDF du professeur sont absents : le cadrage reste provisoire. La phase 2 est
[commencée](docs/PLAN_PHASE_2.md) avec l'[extraction visuelle PDF](docs/phases/L2.1_EXTRACTION_VISUELLE.md)
et la [recherche texte-image/RRF testée avec encodeur simulé](docs/phases/L2.3_RECHERCHE_VISUELLE.md),
ainsi que le [module VLM et photo privée testé en simulation](docs/phases/L2.2_INTEGRATION_VLM.md),
et le [pipeline de fine-tuning du reranker préparé sans entraînement](docs/phases/L2.5_FINETUNING_RERANKER.md),
sans modèle téléchargé ni entraînement. Les phases 3 et 4 ne sont pas commencées.
Aucun poids n'est téléchargé automatiquement.

Le [raccordement logiciel de phase 2](docs/FINALISATION_PHASE_2.md) est terminé et
testé en simulation ; MLflow SQLite est vérifié réellement. Les modèles et le corpus
annoté restent à acquérir/valider avant de déclarer la phase 2 achevée académiquement.

L'[audit de phase 2](docs/RAPPORT_VALIDATION_V2.md), finalisé le 21 novembre,
consigne 144 tests réussis et 5 ignorés lors des contrôles du 19 novembre.
La validation des modèles multimodaux réels et du fine-tuning reste ouverte.

## Installation Windows / PowerShell

Depuis la racine actuelle, sans créer de deuxième projet :

```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements\dev.txt -r requirements\phase1.txt
# Facultatif : génération des deux manuels fictifs
& .\.venv\Scripts\python.exe -m pip install -r requirements\demo.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
# Activer le profil léger validé, sans télécharger ni charger de modèle :
& .\.venv\Scripts\python.exe -m maintidoc.core.profile light
```

Python 3.13.15 x64 est utilisé. Les imports de PyTorch **2.15.0+cpu**, Transformers
5.23.0 et sentence-transformers 6.3.0 ont été vérifiés. L'interpréteur VS Code est
`.venv\Scripts\python.exe`. Les rapports de préparation restent historiques.

## Comptes et corpus de démonstration

```powershell
& .\.venv\Scripts\python.exe scripts\setup_demo.py
& .\.venv\Scripts\python.exe scripts\create_demo_pdfs.py
```

Les comptes et PDF ont déjà été créés pendant le développement. Les scripts ne les
remplacent pas ; setup_demo signale leur présence. Les jetons privés sont dans
`artifacts/demo-credentials.json` ; ne pas les publier. L'API lit leurs empreintes
et les groupes depuis `configs/demo-users.json`. Les deux fichiers sont exclus de Git.

Comptes : responsable_pompes (ingestion), technicien_pompes (lecture),
responsable_compresseurs (ingestion). Aucun groupe universel implicite.
Les PDF de `data/raw/demo/` sont synthétiques et sans validité industrielle.
Déposer les consignes du professeur dans `data/professor/`.

## Services et modèles locaux

L'audit actuel a démarré Docker, Qdrant et Ollama. FastAPI et Streamlit sont aussi
actifs sur les ports prévus ; les modèles légers sont installés. Pour un redémarrage,
démarrer Docker Desktop et attendre son moteur Linux :

```powershell
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe" -WindowStyle Hidden
docker info
docker compose -f infra\docker\compose.qdrant.yml up -d
Invoke-RestMethod -Uri http://127.0.0.1:6333/collections
```

Dans un terminal dédié, si Ollama n'est pas déjà lancé :

```powershell
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_KEEP_ALIVE = '0'
ollama serve
```

**Les modèles légers sont déjà installés sur cette machine.** Sur une autre
installation, leur téléchargement séquentiel explicite est :

```powershell
& .\.venv\Scripts\python.exe scripts\download_light.py --confirm
```

Le profil académique ci-dessous reste optionnel pour les essais BGE : ses poids
ont été téléchargés et vérifiés, mais son inférence n'est pas encore validée.
Les commandes servent à préparer une autre machine ou reprendre le cache.
BGE-M3 pèse environ 2,3 Go ; le LLM ajoute plusieurs Go de disque/RAM. La machine
possède 15,29 Gio utilisables et environ 2 Gio libres au début de cette phase.
Libérer plusieurs Gio avant ces commandes. BGE est déchargé avant Ollama ;
ce profil CPU ne garantit pas une faible latence.

```powershell
& .\.venv\Scripts\python.exe scripts\download_bge.py --confirm
ollama pull qwen2.5:3b
ollama list
Invoke-RestMethod -Uri http://127.0.0.1:11434/api/tags
```

## Lancer la V1

Terminal API, un seul worker et depuis la racine :

```powershell
& .\.venv\Scripts\python.exe -m uvicorn maintidoc.api.app:app --host 127.0.0.1 --port 8000
```

Terminal interface :

```powershell
& .\.venv\Scripts\python.exe -m streamlit run src\maintidoc\ui\app.py --server.address 127.0.0.1 --server.port 8501 --server.maxUploadSize 20 --browser.gatherUsageStats false
```

Ouvrir http://127.0.0.1:8501 et saisir un jeton personnel. Swagger est disponible
sur http://127.0.0.1:8000/docs ; /health indique les dépendances manquantes.
Suivre [le scénario de démonstration](docs/phases/DEMO_V1.md).

Pour charger un PDF de data/raw via l'API avec saisie masquée du jeton :

```powershell
& .\.venv\Scripts\python.exe scripts\ingest_local.py data\raw\demo\DEMO_pompe_P100.pdf --group pompes --family pompes --synthetic
```

Le chemin génératif prépare une réponse française et un second contrôle d'appui
par Ollama ; les citations sont validées exactement par le serveur. Le profil léger
a été validé avec les deux PDF synthétiques ; le profil BGE reste à valider. Le mode extractif historique est explicitement
étiqueté et n'est pas présenté comme une synthèse générative.
Une réingestion identique ne multiplie pas les points. Les versions sont immuables :
une nouvelle ACL ne révoque pas automatiquement un snapshot antérieur.

## Vérifications

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m compileall -q src scripts tests
& .\.venv\Scripts\python.exe -m pytest -q
```

Les tests locaux utilisent Qdrant en mémoire et des doublures de modèles.
Le vrai serveur Qdrant a aussi été testé avec de petits vecteurs déterministes ;
ce test ne valide pas les embeddings BGE. La garde académique reste de 5 Gio ;
le profil léger exige 2,2 Gio et surveille une réserve d'arrêt de 1 Gio. E5 est
isolé dans un processus temporaire avant les appels successifs à Ollama.
Les tests des services/poids réels sont ignorés par défaut : voir L1.6.
L'OCR préparé nécessite Tesseract et ses langues : voir L1.2.

## Six livrables

- [L1.1 — Cadrage et architecture](docs/phases/L1.1_CADRAGE_ARCHITECTURE.md)
- [L1.2 — Ingestion documentaire](docs/phases/L1.2_INGESTION.md)
- [L1.3 — Index Qdrant et métadonnées](docs/phases/L1.3_INDEX_QDRANT.md)
- [L1.4 — API et chaîne RAG](docs/phases/L1.4_API_RAG.md)
- [L1.5 — Interface Streamlit](docs/phases/L1.5_INTERFACE.md)
- [L1.6 — Tests documentaires et d'accès](docs/phases/L1.6_TESTS.md)

Voir [le plan pédagogique](docs/PLAN.md), [l'audit](docs/AUDIT_PREPARATION.md)
et [les fichiers V1](docs/phases/FICHIERS_V1.md).
La [checklist V1](docs/CHECKLIST_VALIDATION_V1.md) sépare les vérifications acquises
des essais restant à effectuer. Une démonstration réussie ne vaut pas validation industrielle.
Cette démonstration doit rester locale : pas de déploiement public ni de diagnostic
industriel autonome. L'authentification de production est réservée à la phase 4.
