# Jeux du reranker — emplacements réservés

Préparation uniquement : **aucun jeu réel annoté n'a encore été constitué**.
Le pipeline ciblé de triplets et les commandes sont documentés dans
[L2.5](../../../docs/phases/L2.5_FINETUNING_RERANKER.md).
Les annotations vérifiées iront dans `annotations/verified.jsonl`, les versions
gelées sous `versions/v001/{train,validation,test}.jsonl` avec leur manifeste.
Le format d'entraînement actuel est `VerifiedTriplet` ; l'ancien contrat
`RankingExample` et les dossiers ci-dessous restent disponibles sans modification.
Les dossiers `train/`, `validation/` et `test/` accueilleront chacun `records.jsonl`.
Chaque ligne devra respecter `maintidoc.training.schemas.RankingExample`.
Les données privées sont exclues de Git ; seuls ce README et les `.gitkeep` sont suivis.

Le futur `manifest.json` indiquera : version, licence/autorisation, SHA-256 des
fichiers, effectifs réellement obtenus par partition et modalité, graine, méthode
de partition, groupes de fuite, version d'annotation et date de gel du test.
Ne jamais écrire des effectifs ou empreintes fictifs pour compléter le manifeste.

Regrouper d'abord toutes les versions d'un manuel, ses figures, ses équipements
et les questions associées. Répartir les groupes, puis générer les négatifs dans
chaque partition. Une question et tous ses candidats restent ensemble.
Vérifier `validate_splits` et effectuer une recherche de quasi-doublons ; ce
validateur ne détecte pas seul les paraphrases ni les versions mal identifiées.

Échelle : 0 hors sujet, 1 contexte partiel insuffisant, 2 pertinent, 3 preuve
directe. Les négatifs difficiles restent autorisés pour le rôle simulé. Les
refus ACL appartiennent à une batterie de sécurité distincte, jamais à des
passages interdits fournis au reranker ou au VLM.

Deux petits PDF synthétiques ne suffisent pas à produire trois partitions
indépendantes et un benchmark crédible. Collecter un corpus autorisé plus large
et annoter manuellement avant tout entraînement ou publication de métriques.
