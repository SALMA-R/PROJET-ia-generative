# Plan pédagogique — MaintiDoc

**État courant au 23 novembre 2026 :** phases 3 et 4 développées. Voir [les livrables](LIVRABLES_COMPLETS.md), [V3](RAPPORT_VALIDATION_V3.md) et [V4](RAPPORT_VALIDATION_V4.md). Suite globale : 181 réussites, 7 ignorés. Les descriptions ci-dessous conservent l’historique.

**Mise à jour V1 :** phase 1 implémentée ; les six livrables sont sous `docs/phases/`.
La démonstration légère a réussi le 17 novembre ; les réserves restent détaillées
dans [le rapport V1](RAPPORT_VALIDATION_V1.md).
La phase 2 comprend l'[extraction visuelle PDF](phases/L2.1_EXTRACTION_VISUELLE.md)
et la [recherche texte-image/RRF simulée](phases/L2.3_RECHERCHE_VISUELLE.md),
ainsi que le [module VLM optionnel testé en simulation](phases/L2.2_INTEGRATION_VLM.md),
et la [préparation du fine-tuning ciblé du reranker](phases/L2.5_FINETUNING_RERANKER.md),
sans modèle multimodal ni entraînement. Les phases 3 et 4 restent non commencées. Les descriptions de
préparation ci-dessous sont conservées comme feuille de route historique.

## Cadre provisoire

Les PDF du professeur ne sont pas encore disponibles. Ce plan traduit la demande
de l'étudiante ; il doit être confirmé après lecture des consignes officielles.
Aucune fonctionnalité des quatre phases n'est développée pendant la préparation.
Ne pas confondre dépendances résolues, imports réussis et validation fonctionnelle.

## Préparation (étape actuelle)

- Inspecter le dossier et le matériel, identifier Python, pip, Ollama et Docker.
- Créer le paquet `src/maintidoc`, les espaces de travail et `.venv`.
- Centraliser la configuration, isoler les secrets et séparer les dépendances.
- Vérifier le socle léger sans télécharger de modèle ni démarrer d'entraînement.
- Documenter les limites observées et attendre l'instruction pour la phase 1.

## Phase 1 — RAG textuel

1. Lire les PDF du professeur et ajuster les livrables et critères.
2. Ingestion contrôlée : empreinte SHA-256, identifiant et version de document,
   équipement, droits, pagination originale et statut d'extraction.
3. Extraire avec PyMuPDF ; identifier les scans sans texte. OCR optionnel à étudier,
   sans prétendre que PyMuPDF reconnaît automatiquement les scans.
4. Chunking par sections/pages avec recouvrement ; conserver fichier, page (1-based),
   section, chunk, texte et éventuellement coordonnées pour les citations.
5. BGE-M3 dense, dimension 1024, CPU, lots de 1 et entrées limitées initialement
   à 512 tokens. Adapter le chunking au tokenizer pour éviter la troncature silencieuse.
6. Qdrant et LangChain : filtrer les droits **avant** recherche et récupération,
   puis vérifier à nouveau les droits lors de l'ouverture de la source.
7. Génération locale Ollama, contexte borné, références fondées sur les chunks
   réellement récupérés et abstention si aucune preuve suffisante.
8. API FastAPI et interface Streamlit ; identité imposée par le serveur,
   sans faire confiance à un rôle envoyé librement par le client.

Livrables : pipeline d'ingestion, API et interface fonctionnelles, corpus de
démonstration autorisé, premier jeu de questions et protocole d'évaluation.
Acceptation : citation ouvrant la bonne page ; aucun document d'un autre périmètre ;
réponse sans source signalée ou refusée ; ingestion répétée sans duplication ;
mesures de Recall@k, validité des citations, latence et RAM, sans scores préinventés.

## Phase 2 — Multimodalité et fine-tuning

1. Extraire images et rendus de pages, avec correspondance à la page et aux droits.
2. Prévoir `Qwen/Qwen2.5-VL-7B-Instruct` sur matériel adapté, sans téléchargement
   pendant la préparation. Un VLM plus petit pourra être étudié pour ce PC après
   autorisation. Vérifier le français, les schémas et les besoins mémoire avant
   activation. Voir [le plan détaillé](PLAN_PHASE_2.md).
3. Construire une recherche texte-image avec un encodeur conjoint CLIP/SigLIP
   à sélectionner sur exemples français. BGE-M3 encode le texte et les légendes,
   **pas les pixels**. Un VLM de génération ne remplace pas cet encodeur.
4. Séparer les collections/vecteurs textuels et visuels, leur dimension et leur
   modèle/version ; fusionner des rangs (RRF) avant reranking d'un petit top-k.
5. Comparer recherche textuelle, visuelle et fusion ; valider les citations par
   page/figure. Décharger un modèle avant d'en charger un autre.
6. Fine-tuning ciblé : d'abord petit reranker ou encodeur via PEFT, après définition
   des annotations et d'une baseline. Séparer entraînement/validation/test par
   document et équipement pour éviter les fuites. Aucun entraînement VLM complet
   supposé faisable sur cette machine. Si nécessaire, réduire la cible ou utiliser
   un GPU académique gratuit autorisé, avec accord sur les données.
7. Tracer paramètres, versions de données, métriques et artefacts avec MLflow.

Acceptation : comparaison avant/après sur le même test tenu à l'écart ; gains ou
absence de gains rapportés honnêtement ; droits conservés ; budget RAM mesuré.

## Phase 3 — Orchestration agentique et MCP

1. Graphe LangGraph : classification, recherche, historique, rédaction de réponse
   ou de brouillon de ticket, interruption pour validation, exécution et audit.
2. Serveur MCP avec schémas stricts : lire l'historique, préparer un ticket,
   approuver via une action humaine authentifiée, puis créer un ticket.
3. Historique et tickets dans PostgreSQL ; objets et pièces jointes dans MinIO
   selon besoin. Aucun accès SQL arbitraire offert au modèle.
4. Brouillon immuable et empreinte liée à l'approbation ; modification = nouvelle
   approbation. Associer utilisateur, équipement, expiration et décision.
5. Vérifier l'approbation et les droits côté serveur au moment de l'écriture ;
   une phrase du LLM, un champ de prompt ou une réponse d'outil ne vaut pas accord.
6. Persister l'état et gérer idempotence, reprise, rejet et expiration ; auditer
   les décisions en protégeant les secrets et données personnelles.

Acceptation : lecture d'historique exacte ; zéro écriture sans accord explicite ;
refus sans droits ; rejet et expiration respectés ; reprise sans double ticket.

## Phase 4 — Bot, sécurité et déploiement

1. Telegram retenu provisoirement ; polling local pour éviter un tunnel public
   pendant le développement. Revalider le choix si le professeur impose Discord.
2. Relier l'identité du bot à une identité autorisée du système ; accord explicite
   visible et authentifié, jamais déduit d'un identifiant librement déclaré.
3. Authentification, rôles technicien/superviseur/administrateur, quotas, validation
   de fichiers, taille/type, noms de fichiers sûrs et traitement des prompts hostiles.
4. Docker Compose par profils ; versions et digests fixés, secrets externes,
   ports locaux, volumes persistants, healthchecks et sauvegarde/restauration testées.
5. Tests unitaires des règles métier, intégration Qdrant/PostgreSQL/MCP, tests de
   sécurité et parcours de bout en bout, puis mesures de mémoire et latence.
6. README de lancement, documentation API, schéma d'architecture, rapport académique,
   tableau de traçabilité exigences/tests, limites et scénario de soutenance.

Acceptation : lancement reproductible, authentification web et bot, démonstration
des refus et de l'accord humain, citations vérifiables, résultats réels documentés.

## Stratégie matérielle et décisions à confirmer

CPU uniquement au départ. Windows et les applications occupent déjà une grande
partie de la mémoire ; conserver plusieurs Gio de marge. Commencer avec Qdrant
seul, puis ajouter les services progressivement. Ne pas charger BGE-M3, le LLM,
le VLM et le reranker simultanément. Le budget de 16 Go est une contrainte de
conception, pas une garantie de performance ; mesurer avant d'augmenter le contexte.

Avant les phases concernées : consignes PDF, corpus autorisé, identité et périmètres
d'accès, schéma d'historique, VLM/encodeur visuel, protocole de fine-tuning, bot,
versions d'images et ressources pour l'entraînement restent à confirmer.
