# Vérifications futures

`unit/`, `integration/` et `security/` sont réservés aux futures phases.
Les tests documentaires et d'accès de phase 1 existent maintenant. Les essais
locaux utilisent Qdrant en mémoire et des doublures de modèles ; les essais réels
s'activent explicitement. Voir `docs/phases/L1.6_TESTS.md`. Exécuter `python -m pytest -q`.
