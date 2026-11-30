# Fichiers de phase 1

## Crees

- `data/raw/demo/DEMO_compresseur_C200.pdf`
- `data/raw/demo/DEMO_pompe_P100.pdf`
- `data/raw/demo/manifest.json`
- `docs/checks/phase1-install.log`
- `docs/checks/phase1-live-startup.json`
- `docs/checks/phase1-tests.log`
- `docs/checks/phase1-tests.xml`
- `docs/checks/phase1-validation.json`
- `docs/phases/DEMO_V1.md`
- `docs/phases/FICHIERS_V1.md`
- `docs/phases/L1.1_CADRAGE_ARCHITECTURE.md`
- `docs/phases/L1.2_INGESTION.md`
- `docs/phases/L1.3_INDEX_QDRANT.md`
- `docs/phases/L1.4_API_RAG.md`
- `docs/phases/L1.5_INTERFACE.md`
- `docs/phases/L1.6_TESTS.md`
- `infra/docker/compose.qdrant.yml`
- `requirements/demo.txt`
- `requirements/phase1.lock.txt`
- `scripts/create_demo_pdfs.py`
- `scripts/download_bge.py`
- `scripts/ingest_local.py`
- `scripts/setup_demo.py`
- `scripts/smoke_v1.py`
- `src/maintidoc/api/app.py`
- `src/maintidoc/api/schemas.py`
- `src/maintidoc/core/errors.py`
- `src/maintidoc/generation/ollama.py`
- `src/maintidoc/generation/rag.py`
- `src/maintidoc/ingestion/chunking.py`
- `src/maintidoc/ingestion/models.py`
- `src/maintidoc/ingestion/pdf.py`
- `src/maintidoc/ingestion/service.py`
- `src/maintidoc/retrieval/embeddings.py`
- `src/maintidoc/retrieval/qdrant.py`
- `src/maintidoc/security/auth.py`
- `src/maintidoc/ui/app.py`
- `tests/integration/test_live_services.py`
- `tests/security/test_access.py`
- `tests/unit/test_documents.py`
- `tests/unit/test_ollama.py`
- `tests/unit/test_rag.py`
- `tests/unit/test_ui.py`
- `tests/conftest.py`

## Modifies

- `README.md`
- `.env.example`
- `.gitignore`
- `requirements/phase1.txt`
- `src/maintidoc/core/settings.py`
- `docs/PLAN.md`
- `docs/ARCHITECTURE.md`
- `docs/COMPATIBILITE.md`
- `docs/ARBORESCENCE.txt`
- `docs/phases/README.md`
- `infra/docker/README.md`
- `tests/README.md`

## Donnees locales privees

Comptes : `configs/demo-users.json` ; jetons : `artifacts/demo-credentials.json`.
Les valeurs des jetons ne sont jamais reproduites dans ce document. Les deux fichiers sont exclus de Git.
PDF synthetiques et manifeste : `data/raw/demo/` ; rendus verifies : `artifacts/pdf-preview/`.
Aucune fonctionnalite des phases 2 a 4 ajoutee.

## Audit et finalisation de la V1

Ajouts : `docs/RAPPORT_VALIDATION_V1.md`, `src/maintidoc/core/resources.py`,
`scripts/validate_v1.py`, `tests/unit/test_validation_fixes.py` et les preuves
`docs/checks/validation-v1-*`.
Corrections : cache BGE, tokenizer léger, garde mémoire, génération et vérification,
schémas de réponse, interface, tests Qdrant/Streamlit, script de démonstration et
documentation. Aucun module de phase 2, 3 ou 4 développé.

## Profil léger et clôture documentaire

Ajouts applicatifs : `src/maintidoc/core/profile.py`, `core/worker.py`,
`retrieval/e5.py`, `retrieval/e5_worker.py`, `generation/ollama_worker.py`,
`scripts/download_light.py`, `scripts/use_profile.ps1` et `tests/unit/test_profiles.py`.
Les chemins de modules abrégés ci-dessus sont relatifs à `src/maintidoc/`.

Les profils, dimensions, métadonnées, sélection des preuves et affichage du profil
ont été ajoutés dans les modules existants. Le profil académique est conservé.
Documentation : `docs/PROFIL_LEGER_V1.md`, `docs/CHECKLIST_VALIDATION_V1.md`,
rapport actualisé et six livrables synchronisés. Preuves : `docs/checks/light-*`
et `smoke-v1-real*.json`. `.env` choisit le profil léger et reste exclu de Git.
