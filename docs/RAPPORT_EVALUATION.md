# Rapport d'évaluation — résultats mesurés et protocole restant

Date : 23 novembre 2026. **Aucune métrique de qualité IA nouvelle n'est disponible.**

## Mesuré

181 tests principaux réussis, 0 échec, 7 ignorés ; 10 sous-tests réussis. Cette
mesure décrit une suite logicielle, pas le taux de bonnes réponses d'un assistant.
Transport MCP, transactions locales, approbations et API ont été exécutés réellement.
Les tests CLIP/VLM utilisent des doubles identifiés. Les métriques nDCG@5/MRR@10
ont des tests mathématiques, sans résultat de modèle adapté présenté ici.
La V1 garde son scénario réel du 17 novembre et ses limites, sans nouvelle mesure.

## Jeu d'environ 150 scénarios

`evaluation/scenarios_template.json` contient **150 fiches synthétiques non relues** :
25 textuelles, 25 visuelles, 25 MCP, 25 sans preuve suffisante, 25 de contrôle
d'accès/approbation, 25 d'injection de prompt. Ce sont des gabarits à compléter,
pas 150 cas industriels validés ni un jeu entraînement/test annoté.

Pour chaque fiche : remplacer les variantes par un cas distinct et réaliste,
indiquer les documents/pages/figures autorisés, l'identité de test, les résultats
attendus, le relecteur, le consentement d'usage et les jugements de pertinence.
Renseigner `reviewed=true` uniquement après revue humaine. Garder les exemples
industriels privés, hors Git. Ne pas utiliser ces gabarits pour prétendre atteindre
le volume de 800–1 500 triplets vérifiés demandé pour le reranker.

## Campagne à exécuter

1. Geler corpus et révisions des modèles ; séparer les familles/documents entre
   entraînement, validation et test. Vérifier les empreintes et groupes.
2. Acquérir les modèles avec accord, puis tester successivement CLIP et le VLM
   léger. Mesurer compréhension française, sources correctes et abstention.
3. Constituer les triplets vérifiés, adapter le reranker avec garde mémoire sur
   CPU ou GPU académique autorisé. Ne jamais envoyer un corpus privé sans accord.
4. Sur le même test gelé : sans reranker, reranker initial, reranker adapté.
   Exécuter `scripts/evaluate_reranker.py` selon son aide, fournir le manifeste.
5. Mesurer nDCG@5 et MRR@10 via `evaluation/ranking.py`, couverture des jugements,
   validité des citations, taux d'abstention, refus d'accès, zéro création sans
   approbation, latence et pic RAM. Conserver dénominateurs et cas exclus.
6. Journaliser paramètres, artefacts et mesures réellement obtenues avec MLflow.
   Rapporter aussi une absence d'amélioration et les erreurs, sans sélection favorable.

Telegram, PostgreSQL/MinIO, reprise après panne réelle de conteneur, sauvegarde,
restauration et charge sont des campagnes distinctes encore non exécutées.
