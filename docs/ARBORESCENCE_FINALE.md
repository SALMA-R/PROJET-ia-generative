# Arborescence finale — 3 décembre 2026

Les 334 fichiers publics présents, suivis ou préparés pour Git.
Les dépendances installées, poids, données et secrets privés ne sont pas développés
dans cet arbre. Les profils et livrables historiques utiles sont conservés.

```text
projet ia generative/
├── .github/
│   └── workflows/
│       └── tests.yml
├── .streamlit/
│   └── config.toml
├── .vscode/
│   └── settings.json
├── artifacts/
│   └── .gitkeep
├── configs/
│   ├── prompts/
│   │   └── agent-v1.json
│   ├── phase2.example.json
│   ├── README.md
│   ├── reranker.example.json
│   └── telegram-bindings.example.json
├── data/
│   ├── evaluation/
│   │   └── .gitkeep
│   ├── interim/
│   │   └── .gitkeep
│   ├── processed/
│   │   └── .gitkeep
│   ├── professor/
│   │   └── .gitkeep
│   ├── raw/
│   │   ├── images/
│   │   │   └── .gitkeep
│   │   └── pdfs/
│   │       └── .gitkeep
│   ├── training/
│   │   └── phase2/
│   │       ├── annotations/
│   │       │   └── .gitkeep
│   │       ├── test/
│   │       │   └── .gitkeep
│   │       ├── train/
│   │       │   └── .gitkeep
│   │       ├── validation/
│   │       │   └── .gitkeep
│   │       ├── versions/
│   │       │   └── .gitkeep
│   │       └── README.md
│   ├── volumes/
│   │   └── .gitkeep
│   └── README.md
├── docs/
│   ├── checks/
│   │   ├── .gitkeep
│   │   ├── application-final-20261123.json
│   │   ├── application-initial-20261123.json
│   │   ├── application-services-20261123.json
│   │   ├── application-services-final-20261123.json
│   │   ├── cleanup-archived-files-20261203.json
│   │   ├── cleanup-deleted-20261202.json
│   │   ├── cleanup-dependencies-20261202.json
│   │   ├── cleanup-inventory-archive-20261203.json
│   │   ├── cleanup-public-files-20261203.csv
│   │   ├── cleanup-rag-20261203.json
│   │   ├── cleanup-rag-status-20261203.json
│   │   ├── cleanup-runtime-20261202.json
│   │   ├── cleanup-runtime-20261203.json
│   │   ├── cleanup-summary-20261203.json
│   │   ├── cleanup-test-fixtures-20261203.json
│   │   ├── cleanup-tests-20261203.json
│   │   ├── cleanup-ui-20261203.json
│   │   ├── code-checks.json
│   │   ├── dependencies-all.json
│   │   ├── environment.json
│   │   ├── execution-v1-current.json
│   │   ├── execution-v1-tests.xml
│   │   ├── final-checks.json
│   │   ├── final-validation-20261202.json
│   │   ├── finalisation-v1-current.json
│   │   ├── finalisation-v1-tests.xml
│   │   ├── light-documentation-final.json
│   │   ├── light-downloads.json
│   │   ├── light-e5-probe.json
│   │   ├── light-first-rag-real.json
│   │   ├── light-ingestion-real.json
│   │   ├── light-model-sources.json
│   │   ├── light-resume-2026-11-19.json
│   │   ├── light-unit-tests.xml
│   │   ├── live-ui-20261202.json
│   │   ├── live-ui-realrag-20261202.json
│   │   ├── mlflow-sqlite-real-20261121.json
│   │   ├── models-download-verification.json
│   │   ├── models-official-sources.json
│   │   ├── offline-editable-limitation.json
│   │   ├── package-metadata.json
│   │   ├── phase1-live-startup.json
│   │   ├── phase1-tests.xml
│   │   ├── phase1-validation.json
│   │   ├── phase2-clip-model-sources.json
│   │   ├── phase2-finalisation-20261121.json
│   │   ├── phase2-preparation.json
│   │   ├── phase2-visual-extraction.json
│   │   ├── phase2-visual-search.json
│   │   ├── phase2-visual-tests.json
│   │   ├── phase2-vlm-model-sources.json
│   │   ├── phase2-vlm-validation.json
│   │   ├── powershell-syntax.json
│   │   ├── preparation-audit-before.json
│   │   ├── preparation-audit.json
│   │   ├── profil-leger-checks.json
│   │   ├── profil-leger-proposition.json
│   │   ├── profil-leger-readiness.json
│   │   ├── profil-leger-tests.xml
│   │   ├── publication-audit-20261202.json
│   │   ├── publication-audit-20261203.json
│   │   ├── recontrole-v1-readiness.json
│   │   ├── reranker-model-sources.json
│   │   ├── reranker-preparation.json
│   │   ├── smoke-v1-real-2026-11-17.json
│   │   ├── smoke-v1-real-20261202.json
│   │   ├── smoke-v1-real.json
│   │   ├── uiux-visual-20261202.json
│   │   ├── v2-audit.json
│   │   ├── validation-v1-baseline.xml
│   │   ├── validation-v1-final.json
│   │   ├── validation-v1-model-readiness.json
│   │   ├── validation-v1-runtime.json
│   │   └── validation-v1-tests.xml
│   ├── phases/
│   │   ├── .gitkeep
│   │   ├── DEMO_V1.md
│   │   ├── FICHIERS_V1.md
│   │   ├── L1.1_CADRAGE_ARCHITECTURE.md
│   │   ├── L1.2_INGESTION.md
│   │   ├── L1.3_INDEX_QDRANT.md
│   │   ├── L1.4_API_RAG.md
│   │   ├── L1.5_INTERFACE.md
│   │   ├── L1.6_TESTS.md
│   │   ├── L2.1_EXTRACTION_VISUELLE.md
│   │   ├── L2.2_INTEGRATION_VLM.md
│   │   ├── L2.3_RECHERCHE_VISUELLE.md
│   │   ├── L2.5_FINETUNING_RERANKER.md
│   │   └── README.md
│   ├── screenshots/
│   │   └── uiux/
│   │       ├── connexion.png
│   │       ├── mobile-0.png
│   │       ├── mobile-1.png
│   │       ├── mobile-2.png
│   │       ├── mobile-3.png
│   │       ├── mobile-4.png
│   │       ├── mobile-5.png
│   │       ├── page-0.png
│   │       ├── page-1.png
│   │       ├── page-2.png
│   │       ├── page-3.png
│   │       ├── page-4.png
│   │       ├── page-5.png
│   │       ├── sidebar-1366.png
│   │       └── sidebar-390.png
│   ├── templates/
│   │   ├── reranker_triplet.example.json
│   │   └── RERANKER_TRIPLET.schema.json
│   ├── API_COMPLETE.md
│   ├── ARBORESCENCE.txt
│   ├── ARBORESCENCE_FINALE.md
│   ├── ARCHITECTURE.md
│   ├── ARCHITECTURE_COMPLETE.md
│   ├── AUDIT_FINAL_MAINTIDOC.md
│   ├── AUDIT_FINALISATION_20261125.md
│   ├── AUDIT_PREPARATION.md
│   ├── BILAN_FINAL.md
│   ├── CHECKLIST_FINALISATION.md
│   ├── CHECKLIST_VALIDATION_V1.md
│   ├── COMPATIBILITE.md
│   ├── DEMONSTRATION_COMPLETE.md
│   ├── ENVIRONNEMENT.md
│   ├── FICHIERS_CREES.md
│   ├── FICHIERS_FINALISATION_20261202.md
│   ├── FINALISATION_PHASE_2.md
│   ├── GUIDE_DEMONSTRATION_PROFESSEUR.md
│   ├── GUIDE_UTILISATEUR.md
│   ├── INSTALLATION_WINDOWS.md
│   ├── LIMITES_SECURITE.md
│   ├── LIVRABLES_COMPLETS.md
│   ├── PLAN.md
│   ├── PLAN_PHASE_2.md
│   ├── PROFIL_LEGER_V1.md
│   ├── PUBLICATION_GITHUB.md
│   ├── RAPPORT_CORRECTION_INTERFACE.md
│   ├── RAPPORT_EVALUATION.md
│   ├── RAPPORT_FINAL_MAINTIDOC.md
│   ├── RAPPORT_NETTOYAGE.md
│   ├── RAPPORT_TESTS.md
│   ├── RAPPORT_VALIDATION_V1.md
│   ├── RAPPORT_VALIDATION_V2.md
│   ├── RAPPORT_VALIDATION_V3.md
│   ├── RAPPORT_VALIDATION_V4.md
│   └── README.md
├── evaluation/
│   ├── README.md
│   └── scenarios_template.json
├── infra/
│   └── docker/
│       ├── compose.full.yml
│       ├── compose.qdrant.yml
│       ├── Dockerfile
│       └── README.md
├── logs/
│   └── .gitkeep
├── models/
│   └── .gitkeep
├── notebooks/
│   ├── .gitkeep
│   └── README.md
├── requirements/
│   ├── application-windows.lock.txt
│   ├── application.txt
│   ├── base.txt
│   ├── constraints-all.txt
│   ├── demo.txt
│   ├── dev.txt
│   ├── phase1.lock.txt
│   ├── phase1.txt
│   ├── phase2.txt
│   ├── phase3.txt
│   ├── phase4.txt
│   ├── prep.lock.txt
│   ├── README.md
│   ├── reranker.txt
│   ├── training.txt
│   └── ui-visual.txt
├── scripts/
│   ├── audit_publication.py
│   ├── bootstrap.ps1
│   ├── check_application.py
│   ├── check_environment.py
│   ├── create_demo_pdfs.py
│   ├── download_bge.py
│   ├── download_light.py
│   ├── evaluate_reranker.py
│   ├── ingest_local.py
│   ├── prepare_demo_catalog.py
│   ├── prepare_evaluation.py
│   ├── prepare_reranker_data.py
│   ├── setup_demo.py
│   ├── setup_maintenance.py
│   ├── smoke_agent.py
│   ├── smoke_multimodal_simulated.py
│   ├── smoke_v1.py
│   ├── start_application.ps1
│   ├── train_reranker.py
│   ├── use_profile.ps1
│   ├── validate_live_ui.py
│   ├── validate_v1.py
│   └── visual_uiux.py
├── src/
│   └── maintidoc/
│       ├── agents/
│       │   ├── __init__.py
│       │   └── workflow.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── full_app.py
│       │   ├── image_app.py
│       │   ├── image_routes.py
│       │   └── schemas.py
│       ├── bots/
│       │   ├── __init__.py
│       │   └── telegram.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── application.py
│       │   ├── errors.py
│       │   ├── profile.py
│       │   ├── resources.py
│       │   ├── settings.py
│       │   └── worker.py
│       ├── evaluation/
│       │   ├── __init__.py
│       │   └── ranking.py
│       ├── generation/
│       │   ├── __init__.py
│       │   ├── ollama.py
│       │   ├── ollama_worker.py
│       │   └── rag.py
│       ├── ingestion/
│       │   ├── __init__.py
│       │   ├── chunking.py
│       │   ├── models.py
│       │   ├── pdf.py
│       │   └── service.py
│       ├── mcp_server/
│       │   ├── __init__.py
│       │   ├── client.py
│       │   └── server.py
│       ├── multimodal/
│       │   ├── __init__.py
│       │   ├── association.py
│       │   ├── clip_encoder.py
│       │   ├── clip_worker.py
│       │   ├── contracts.py
│       │   ├── extract_cli.py
│       │   ├── extraction.py
│       │   ├── extraction_models.py
│       │   ├── fusion.py
│       │   ├── image_analysis.py
│       │   ├── library.py
│       │   ├── photos.py
│       │   ├── runtime.py
│       │   ├── schemas.py
│       │   ├── search_models.py
│       │   ├── visual_index.py
│       │   ├── visual_search.py
│       │   ├── vlm.py
│       │   ├── vlm_models.py
│       │   └── vlm_worker.py
│       ├── retrieval/
│       │   ├── __init__.py
│       │   ├── client.py
│       │   ├── e5.py
│       │   ├── e5_worker.py
│       │   ├── embeddings.py
│       │   └── qdrant.py
│       ├── security/
│       │   ├── __init__.py
│       │   └── auth.py
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── catalog.py
│       │   ├── maintenance.py
│       │   └── objects.py
│       ├── training/
│       │   ├── __init__.py
│       │   ├── reranker.py
│       │   ├── reranker_worker.py
│       │   ├── schemas.py
│       │   ├── tracking.py
│       │   └── triplets.py
│       ├── ui/
│       │   ├── assets/
│       │   │   └── theme.css
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── application.py
│       │   ├── client.py
│       │   ├── components.py
│       │   ├── full_app.py
│       │   ├── image_app.py
│       │   ├── pages.py
│       │   ├── presentation.py
│       │   └── theme.py
│       └── __init__.py
├── tests/
│   ├── integration/
│   │   ├── .gitkeep
│   │   └── test_live_services.py
│   ├── phase2_audit/
│   │   └── test_audit_regressions.py
│   ├── phase2_clip_real/
│   │   └── test_clip_real.py
│   ├── phase2_integration/
│   │   └── test_multimodal_web.py
│   ├── phase2_preparation/
│   │   └── test_contracts.py
│   ├── phase2_search/
│   │   └── test_visual_search.py
│   ├── phase2_training/
│   │   └── test_reranker.py
│   ├── phase2_visual/
│   │   ├── fixtures.py
│   │   └── test_extraction.py
│   ├── phase2_vlm/
│   │   ├── helpers.py
│   │   ├── test_analysis.py
│   │   └── test_api_ui.py
│   ├── phase2_vlm_real/
│   │   └── test_vlm_real.py
│   ├── phase3/
│   │   ├── test_api_mcp_e2e.py
│   │   ├── test_maintenance.py
│   │   └── test_mcp_real.py
│   ├── phase4/
│   │   ├── test_dashboard.py
│   │   ├── test_external_data_services.py
│   │   ├── test_local_qdrant.py
│   │   ├── test_pdf_preparation.py
│   │   ├── test_professional_ui.py
│   │   └── test_web_bot_storage.py
│   ├── security/
│   │   ├── .gitkeep
│   │   └── test_access.py
│   ├── unit/
│   │   ├── .gitkeep
│   │   ├── test_documents.py
│   │   ├── test_ollama.py
│   │   ├── test_profiles.py
│   │   ├── test_rag.py
│   │   ├── test_ui.py
│   │   └── test_validation_fixes.py
│   ├── conftest.py
│   └── README.md
├── .dockerignore
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

Conservés localement hors Git : `.venv/`, `.env`, `models/`, `data/private/`,
`data/raw/uploads/`, identifiants, index, logs, archives privées et `PROJET ia generative/`.
Les fichiers `.gitkeep` et README publics de ces dossiers peuvent figurer ci-dessus.
