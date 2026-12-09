# Audit de conformité au cahier des charges du professeur — MaintiDoc

Date : 9 décembre 2026. Références officielles : Pr. Mohamed YOUSSFI.
Périmètre : **audit et plan de correction uniquement**.

## 1. Workspace, préservation et portée des conclusions

Workspace vérifié : `C:\Users\ASUS\Desktop\MaintiDoc`.
`Get-Location`, le contenu de `data/professor/` et `code.cmd --status` ont confirmé
ce chemin et la fenêtre VS Code « MaintiDoc ». L'ancien dossier nommé
`projet ia generative` n'est pas la base de cet audit et n'a pas été modifié.

Cette copie ne possédait ni `.git` ni `.venv` au début du contrôle. Un dépôt Git
**local** a donc été initialisé sur les fichiers publics autorisés par le
`.gitignore` existant : 223 fichiers, commit de référence
`b8be7cd4cf73f3bfedf2abff92e3c5a350280874`, branche de référence `main`.
La branche de travail `refonte-conformite-professeur` a ensuite été créée.
Aucun remote n'a été configuré, aucun accès au dépôt distant ni push effectué.
Ce commit sauvegarde le code autorisé, pas les données et modèles locaux ignorés,
qui restent présents sur disque. Il ne reconstitue pas l'historique d'un autre
dépôt et ne doit pas être publié à sa place sans analyse ultérieure.

**Constat déterminant : cette copie contient des implémentations V1/V2, mais les
modules agents, MCP, bots et stockage sont encore des espaces réservés.** Les
anciens échanges annonçant 202 tests, une interface à six pages ou des tickets
LangGraph/MCP ne constituent pas des preuves pour ce workspace.
`src/maintidoc/ui/full_app.py`, `api/full_app.py`,
`scripts/start_application.ps1` et les rapports V3/V4 ne sont pas présents ici.

Aucun code fonctionnel, configuration d'exécution, test ou document historique
n'est modifié par cet audit. Aucun fichier n'est supprimé, aucun service démarré,
aucun modèle téléchargé ou chargé, aucun entraînement lancé.

## 2. Références officielles et méthode

Les **15 pages ont été lues intégralement** : extraction page par page, contrôle
des rendus des deux documents et lecture visuelle des tableaux de la feuille de
route, notamment de la table des livrables coupée entre deux pages.
Les numéros ci-dessous désignent les pages physiques du PDF, à partir de 1.

| Code | Document officiel local | Pages | SHA-256 |
| --- | --- | ---: | --- |
| P | [Projet IA Générative Multi Modale V2](../data/professor/Projet%20IA%20G%C3%A9n%C3%A9rative%20Multi%20Modale%20V2.pdf) | 10 | `74331931ba8654e8e4870376b75d757a2132c74e98712d6ba7c483c62f1f6000` |
| F | [Feuille de route du projet IA Générative Multi Modale et Agentique](../data/professor/Feuille%20de%20route%20du%20projet%20IA%20G%C3%A9n%C3%A9rative%20Multi%20Modale%20et%20Agentique.pdf) | 5 | `3bc80f6a6df9758432ec88e6eb5a1dc105ca1da1641d0d0aea2399be5176e4c5` |

Les chemins absolus de lecture sont ceux de ces deux fichiers sous
`C:\Users\ASUS\Desktop\MaintiDoc\data\professor\`. Les liens relatifs ci-dessus
préservent la portabilité du dépôt.

Les 25 livrables proviennent de F, p. 2–4. Les six ensembles globaux de P, p. 9
les regroupent sans remplacer leur numérotation. Les pondérations
20 % / 30 % / 30 % / 20 % de F, p. 4 sont des **poids pédagogiques**, pas des
pourcentages d'avancement mesurés.

Niveaux de preuve utilisés :

- **Code présent** : comportement retrouvé dans les modules, sans certification
  de son exécution dans cet environnement.
- **Preuve historique** : résultat consigné dans un rapport ou artefact copié,
  avec date et limites ; non reproduit aujourd'hui.
- **Simulation** : encodeur, VLM ou générateur remplacé dans un test ; valide
  une mécanique logicielle, pas une capacité du modèle réel.
- **Validation réelle** : exécution du composant réel sur des données identifiées,
  avec versions, sorties et critères de contrôle conservés.
- **Absent** : pas d'implémentation ici, même si une dépendance,
  une option de configuration ou un répertoire réservé existe.

Un résultat JSON bien typé ne prouve ni la vérité d'un diagnostic ni le soutien
d'une affirmation par sa citation (P, p. 4–5).

### Rectification de la correspondance L2

`PLAN_PHASE_2.md` et certains rapports `docs/phases/L2.*` indiquent explicitement
une numérotation provisoire antérieure à la réception des PDF. Elle diffère de F :

| Ancien libellé documentaire provisoire | Correspondance officielle à retenir |
| --- | --- |
| L2.1 extraction visuelle | Sous-module de **L2.2**, pipeline RAG multimodal |
| L2.2 intégration VLM | **L2.1**, module d'analyse d'images avec VLM |
| L2.3 recherche visuelle | Sous-module de **L2.2** |
| L2.4 fusion/reranking préparé | Sous-module de **L2.2** ; ne vaut pas un reranker adapté |
| L2.5 pipeline de fine-tuning | Préparation de **L2.3** et **L2.4** ; pas un entraînement effectué |
| L2.6 évaluation envisagée | Relève de **L2.5** ; **L2.6 officiel désigne l'application texte + photo** |

Les anciens fichiers sont conservés comme historique. Lors des corrections,
ajouter un renvoi à cette matrice et actualiser les index documentaires ; ne pas
effacer les preuves ni renommer des simulations en validations réelles.
`README.md`, `ARCHITECTURE.md` et certains plans mentionnent encore l'absence des
PDF ou une phase 2 réservée : ces mentions sont désormais périmées.

## 3. État du projet et contrôles observés

### 3.1 Architecture effectivement retrouvée

```text
src/maintidoc/
  api/          app.py, image_app.py, image_routes.py, schemas.py
  core/         configuration, profils, gardes mémoire, workers temporaires
  security/     authentification serveur et droits d'ingestion
  ingestion/    PDF/OCR, métadonnées, chunking, service d'ingestion
  retrieval/    BGE-M3, E5, Qdrant et filtrage des groupes
  generation/   chaîne LangChain, génération/contrôle Ollama, citations
  multimodal/   extraction, association, CLIP, index visuel, RRF, photos, VLM
  training/     triplets, splits, reranker, worker et suivi MLflow
  evaluation/   métriques de classement et comparaison
  ui/           app.py (V1), image_app.py (extension V2)
  agents/       __init__.py réservé, pas de graphe
  mcp_server/   __init__.py réservé, pas de serveur/outils/client
  bots/         __init__.py réservé, pas d'adaptateur Telegram
  storage/      __init__.py réservé, pas d'adaptateur PostgreSQL/MinIO
```

Les extensions V2 partagent le paquet et réutilisent la V1, avec des points
d'entrée API/UI séparés. Elles ne réalisent pas le parcours conversationnel
unifié de P, p. 2, 4 et 9, F, p. 1 et 4.
L'UI V1 utilise des onglets et une dernière réponse, pas un historique persistant.
L'UI image affiche observations et sources, sans contexte MCP ni ticket.

### 3.2 Environnement et vérifications légères

| Contrôle effectué pendant cet audit | Résultat réellement observé | Interprétation |
| --- | --- | --- |
| Python global, métadonnées uniquement | Python 3.13.15 ; pas de `.venv` dans MaintiDoc | Pas l'environnement reproductible du projet |
| Analyse syntaxique initiale | 96 fichiers Python analysés, 0 erreur de syntaxe | Pas un test d'import ni une exécution métier |
| Ruff check, sans cache | `All checks passed!` | Réussi sur `src scripts tests` |
| Ruff format check, sans cache | `97 files already formatted` | Aucun reformatage ; compteur propre à l'outil, distinct de l'inventaire initial |
| `pip check` global | `No broken requirements found.` | Cohérence des paquets installés seulement, pas complétude des dépendances du projet |
| Collecte pytest seule | Échec dans `tests/conftest.py:10` : `ModuleNotFoundError: No module named 'qdrant_client'` | Aucun test exécuté ; nombre de réussites actuel non établi |
| RAM/disque ponctuels | 15,29 Gio utilisables, **3,54 Gio libres**, disque C: **359,61 Gio libres** | Mesures instantanées ; aucun modèle chargé |
| Ports locaux contrôlés | Aucun écouteur sur 6333, 11434, 8000, 8001, 8003, 8501, 8502, 8503 | Aucun de ces endpoints validé en fonctionnement |
| Qdrant HTTP | `GET http://127.0.0.1:6333/healthz` inaccessible | Aucune collection serveur active validée |
| Ollama HTTP | `GET http://127.0.0.1:11434/api/tags` inaccessible | Aucun modèle disponible en service confirmé ; aucune inférence |
| Docker | CLI détectée ; `docker info` échoue sur le pipe `dockerDesktopLinuxEngine` absent | Démon Docker Desktop indisponible lors du contrôle |
| Compose | `Docker Compose version v5.5.1` | CLI accessible, pas preuve de déploiement |

Le lanceur `py` et le Python utilisateur ne sont pas visibles dans le bac à sable
restreint. Les contrôles Python ont été effectués avec le chemin absolu du Python
installé, après accès autorisé, sans installation. L'échec de collecte ci-dessus
est ensuite un véritable import manquant.

Les métadonnées globales signalent l'absence de `langchain`, `langgraph`, `mcp`,
`qdrant-client`, `sentence-transformers`, `psycopg`, `minio` et
`python-telegram-bot`. FastAPI, Streamlit, PyMuPDF, PyTorch, Transformers,
Pydantic et MLflow-skinny sont présents globalement, mais certaines versions
ne correspondent pas aux dépendances du projet. Leur présence ne valide pas les
adaptateurs. Les versions épinglées devront être résolues et testées dans le futur
`.venv` avant de certifier la compatibilité Windows/Python 3.13.

### 3.3 Corpus, poids et preuves historiques

- **Deux manuels synthétiques uniques**, deux familles : `DEMO_pompe_P100.pdf`
  (2 pages) et `DEMO_compresseur_C200.pdf` (1 page). Aucun ne contient d'image
  embarquée ou de dessin vectoriel selon PyMuPDF. Les copies d'ingestion ne sont
  pas de nouveaux documents et les PDF du professeur ne sont pas un corpus
  industriel. Objectif 30–50 documents non atteint (P, p. 1 ; F, p. 2).
- Les fixtures visuelles synthétiques testent la mécanique d'extraction, pas
  l'extraction de figures dans ces deux manuels qui n'en contiennent pas.
- Poids repérés sans chargement : BGE-M3 `pytorch_model.bin` d'environ 2,27 Go,
  E5 `model.safetensors` d'environ 0,47 Go et configurations. Présence disque
  différente d'un cache complet compatible et d'une exécution réussie. Aucun
  cache CLIP/VLM/reranker opérationnel ni checkpoint adapté retrouvé dans les
  emplacements inspectés.
- `data/training/phase2/` contient structure/documentation, **aucun JSONL
  d'annotations** ; aucun dataset vérifié de 800–1 500 triplets disponible.
- Le rapport V1 et `docs/checks/` conservent des preuves d'une démo légère
  E5/Qwen textuel du 17 novembre. Ce n'est pas une validation CLIP/VLM ; un Qwen
  textuel via Ollama n'est pas Qwen2.5-VL.
- Le rapport V2 consigne **149 réussites et 5 tests ignorés au 21 novembre**, avec
  encodeur/VLM simulés pour le parcours multimodal et vrai client MLflow SQLite.
  Les 144 tests du 19 novembre sont une autre étape historique. Aucun de ces
  nombres n'est un résultat rejoué aujourd'hui.
- Pas de rapport V3/V4, campagne de 150 scénarios, métriques réelles CLIP/VLM,
  fine-tuning effectué ou comparaison réelle de trois rerankers retrouvé ici.

## 4. Matrice des 25 livrables officiels

Les intitulés reprennent F. « Partiel » signifie qu'il existe des éléments
réutilisables, pas que le critère de validation est satisfait. Les réserves
transversales de la section 5 s'appliquent à chaque ligne.

### Phase 1 — Socle documentaire et RAG textuel

Références : F, p. 2 ; P, p. 1–4. Pondération pédagogique : 20 %.

| Livrable officiel | Preuves présentes dans ce workspace | État et écart réel | Preuve nécessaire pour clôturer |
| --- | --- | --- | --- |
| L1.1 — Note de cadrage et architecture | `docs/phases/L1.1_CADRAGE_ARCHITECTURE.md`, `docs/ARCHITECTURE.md`, `docs/PLAN.md` | Partiel : cadrage existant, descriptions parfois périmées et architecture unifiée future | Mettre en cohérence corpus, risques, flux, versions et matrice officielle ; distinguer réalisé et cible |
| L1.2 — Pipeline d’ingestion documentaire | `ingestion/pdf.py`, `chunking.py`, `models.py`, `service.py` ; tests documents | Code présent, preuves historiques ; PyMuPDF/OCR conditionnel, erreurs et provenance prévus ; corpus limité à 2 manuels | 30–50 documents autorisés, 2 familles ; extraction/OCR réel sur scans avec Tesseract/langues disponibles ; contrôle pages, tableaux et erreurs |
| L1.3 — Index Qdrant et métadonnées | `retrieval/qdrant.py`, `embeddings.py`, `e5.py` ; profils et collections distincts | Code présent ; Qdrant serveur actuellement inaccessible ; E5 léger historiquement testé, comparaison BGE-M3 non fournie | Reproduire indexation/dédoublonnage/ACL ; geler modèle et index ; évaluer et justifier l'alternative multilingue face à BGE-M3 |
| L1.4 — API FastAPI et chaîne RAG | `api/app.py`, `api/schemas.py`, `generation/rag.py`, `ollama.py`, `security/auth.py` | Code LangChain/Ollama présent ; distinction génératif/extractif prévue ; aucune réponse réelle rejouée ici | Question française → passages autorisés → vraie génération → citations soutenant les affirmations ; refus/no_source/injection testés |
| L1.5 — Interface de démonstration Streamlit | `ui/app.py`, `tests/unit/test_ui.py` | UI textuelle présente ; pas d'interface à trois colonnes ; serveur arrêté | Exécuter question, sources PDF et import selon rôle, sans contourner FastAPI |
| L1.6 — Rapport de tests documentaires et d’accès | `docs/phases/L1.6_TESTS.md`, rapport V1, preuves `docs/checks`, tests unitaires/sécurité/intégration | Preuves historiques ; collecte actuelle bloquée ; ni skips ni fixtures ne valent validation de tous les services | Rejouer dans le bon environnement ; publier effectifs, versions, résultats, skips, refus intergroupes et limites OCR/corpus |

P, p. 3 autorise BGE-M3 **ou un modèle multilingue comparable** ; F, p. 2 cite
BGE-M3. Le profil E5 ne dispense pas de justifier et mesurer le choix.
Aucun document n'impose une victoire expérimentale d'un modèle sur l'autre.

### Phase 2 — IA multimodale et fine-tuning

Références : F, p. 2–3 ; P, p. 3–5. Pondération pédagogique : 30 %.

| Livrable officiel | Preuves présentes dans ce workspace | État et écart réel | Preuve nécessaire pour clôturer |
| --- | --- | --- | --- |
| L2.1 — Module d’analyse d’images avec VLM | `multimodal/photos.py`, `vlm.py`, `vlm_worker.py`, `image_analysis.py`, `schemas.py`, `vlm_models.py` ; tests simulés et test réel conditionnel | Adaptateur réel implémenté mais désactivé, poids absents ; aucun VLM réel validé ; Qwen2.5-VL-7B cible et SmolVLM-500M alternative configurés | Exécuter un vrai VLM à poids ouverts ; photo lisible/ambiguë, réponse française structurée, observations vérifiables, clarification, sources et abstention |
| L2.2 — Pipeline RAG multimodal | `extraction.py`, `association.py`, `clip_encoder.py`, `visual_index.py`, `visual_search.py`, `fusion.py`, `library.py`, reranker optionnel | Extraction/ACL/index/RRF/reranking raccordés dans le code ; tests avec doubles ; aucun essai CLIP réel ; manuels de démo sans figures | Corpus avec vraies figures autorisées ; encodeurs texte-image réels, Qdrant distinct, RRF puis reranker, images réellement transmises au VLM ; pages/figures et ACL contrôlées |
| L2.3 — Jeu de données d’adaptation | `training/triplets.py`, schémas/templates, `scripts/prepare_reranker_data.py`, structure train/validation/test | Structure et contrôles présents ; **0 JSONL d'annotations**, aucun corpus vérifié | 800–1 500 triplets revus, négatifs difficiles, permissions/provenance ; partitions disjointes par document ou famille, manifeste et test gelé |
| L2.4 — Reranker adapté et versionné | `training/reranker.py`, `reranker_worker.py`, `tracking.py`, `scripts/train_reranker.py` | Pipeline CPU avec dry-run/accord explicite présent ; aucun entraînement ni checkpoint adapté constaté | Vrai entraînement, sélection sur validation, checkpoint versionné lié au dataset/code/configuration et expérience MLflow |
| L2.5 — Rapport comparatif des métriques | `evaluation/ranking.py`, `scripts/evaluate_reranker.py`, tests arithmétiques et classements simulés | nDCG@5/MRR@10 codés ; aucune comparaison réelle ; classements fournis marqués non authentifiés par un modèle | Même test tenu à l'écart et mêmes candidats : sans reranker/original/adapté ; métriques et qualité finale mesurées, y compris absence de gain |
| L2.6 — Application V2 texte + photographie | `api/image_app.py`, `image_routes.py`, `ui/image_app.py`, tests intégrés simulés | Parcours web photo/texte/sources sous entrée séparée ; pas de preuve bout en bout avec vrais CLIP/VLM/reranker | Une photo réelle conduit à une réponse documentaire sourcée ou clarification ; intégration à la même application ; simulation explicitement séparée |

Qwen2.5-VL-7B-Instruct est un **exemple possible** dans P, p. 2 et F, p. 2.
La cible académique est conservée, mais un autre VLM ouvert peut être justifié et
évalué. Un générateur textuel, une extraction de passages ou un VLM simulé ne
satisfait pas cette exigence.

### Phase 3 — Orchestration agentique et MCP

Références : F, p. 3 ; P, p. 2, 4 et 6. Pondération pédagogique : 30 %.

| Livrable officiel | Preuves présentes dans ce workspace | État et écart réel | Preuve nécessaire pour clôturer |
| --- | --- | --- | --- |
| L3.1 — Workflow LangGraph documenté | Dossier `agents/` réservé ; dépendance dans `requirements/phase3.txt` | **Absent** : pas de graphe, état, checkpoint, limite de boucle ni interruption | Graphe réel unifié auth → analyse/recherche → MCP → vérification → réponse/clarification → brouillon → interruption → reprise autorisée, avec trace |
| L3.2 — Serveur MCP de démonstration | Dossier `mcp_server/` réservé | **Absent** : aucun des trois outils officiels exposé | Vrai serveur/protocole MCP et données fictives ; autorisations à chaque appel ; outils history/open_tickets/create_ticket testés |
| L3.3 — Client MCP intégré | Aucun client implémenté | **Absent** : pas d'appel d'outil depuis l'application | Appels protocolaires réels depuis LangGraph, contrats validés, délais/allowlist/budget ; retours d'outils non fiables |
| L3.4 — Génération de brouillons de tickets | Aucun service, route ou UI de brouillon | **Absent** : pas de contenu exact soumis à l'utilisateur | Brouillon structuré et sourcé sur équipement fictif, contenu exact prévisualisé ; aucune écriture avant accord |
| L3.5 — Validation humaine et contrôles d’accès | Authentification documentaire existante ; `require_ticket_approval=True` en configuration | **Absent pour les tickets** : le booléen ne réalise pas interruption, accord, autorisation MCP ou idempotence | Jeton lié à utilisateur/contenu/équipement et état en attente ; modification invalide l'accord ; refus rejeu/autre identité ; unicité transactionnelle |
| L3.6 — Démonstration de bout en bout | Démonstrations V1/V2 historiques seulement | **Absente** pour le parcours agentique | Question/photo → sources → historique MCP → brouillon → pause visible → approbation → un ticket ; refus/annulation et preuves réelles |

Le service de maintenance peut utiliser des **données fictives**, conformément à
P, p. 2 et F, p. 3. Son protocole MCP, les contrôles serveur et le graphe ne peuvent
pas être remplacés par des mocks pour la validation finale.

### Phase 4 — Client, sécurité et déploiement

Références : F, p. 3–5 ; P, p. 3 et 6–10. Pondération pédagogique : 20 %.

| Livrable officiel | Preuves présentes dans ce workspace | État et écart réel | Preuve nécessaire pour clôturer |
| --- | --- | --- | --- |
| L4.1 — Bot Telegram ou Discord opérationnel | `bots/` réservé ; dépendance prévue dans `requirements/phase4.txt` | **Absent**, aucun vrai bot/token validé | Telegram retenu : commandes, questions/photos/historique/tickets/accord/annulation via FastAPI ; association des comptes et tests réels après configuration autorisée |
| L4.2 — Backend intégré avec gestion des identités | API V1, extension V2, `security/auth.py`, ACL | Partiel : identité serveur documentaire dans le code ; pas d'identités Telegram, graphe, MCP, conversation persistante ou approbation | Backend commun Web/bot ; session isolée ; identité/groupes imposés côté serveur dans tout le parcours, reprise comprise |
| L4.3 — Docker Compose et guide d’installation | `infra/docker/compose.qdrant.yml`, bootstrap et docs V1 | Partiel : Qdrant uniquement ; PostgreSQL/MinIO réservés ; pas de stack applicative complète | API/UI/MCP/Qdrant/PostgreSQL/MinIO/MLflow, healthchecks, volumes, secrets externes, profils légers, lancement Windows/restauration testés |
| L4.4 — Tests automatisés et scénarios de sécurité | Tests V1/V2 unitaires/API/UI/ACL ; tests réels conditionnels ; aucun workflow CI ici | Partiel : pas de tests LangGraph/MCP/bot/approbation ni campagne complète injections OCR/MCP | Suite reproductible, tests réels/simulés distingués, CI secrets/dépendances, scénarios intergroupes/attaques avec résultats observés |
| L4.5 — Rapport d’évaluation et de performances | `evaluation/README.md`, métriques de classement, preuves historiques ponctuelles | Non réalisé : pas de jeu d'environ 150 scénarios ni rapport global p50/p95/ressources/qualité | Campagne annotée et versionnée, six catégories de P, p. 7 ; mesures/dénominateurs, matériel, latences, RAM/GPU, erreurs et limites |
| L4.6 — Documentation utilisateur et technique | README, architecture, plans, rapports V1/V2, guides de modules | Partiel : documents utiles mais numérotation L2 provisoire, instructions/états périmés ; guides intégrés absents | Installation du bon workspace, guide web/bot, API/outils, sécurité, modèles/données, commandes vérifiées et matrice officielle |
| L4.7 — Démonstration et soutenance finale | Scénarios V1/V2 partiels | Non réalisée : pas de clôture sans VLM/CLIP réels, agents, bot et entraînement mesuré | Scénario officiel Web puis messagerie : page/figure, histoire MCP, ticket approuvé, ambiguïté, refus/injection ; effet réel du fine-tuning et limites |

**Aucun des quatre jalons ne peut être déclaré académiquement clos sur la base
de cette copie et de cet audit.** Le socle logiciel V1/V2 est substantiel et
réutilisable ; il ne comble pas les écarts de corpus, modèles, entraînement,
intégration et démonstration.

## 5. Écarts techniques et de sécurité prioritaires

### 5.1 Documents, figures et preuves

À conserver : extraction paginée, SHA-256, métadonnées de version/famille/groupes,
identifiants déterministes, originaux, séparation figures/rendus de page et ACL
avant recherche et ouverture (`extraction.py`, `visual_index.py`, `library.py`).
Un rendu de page ou candidat vectoriel ne doit pas être appelé arbitrairement
« figure » ; une légende géométriquement voisine n'est pas une association certaine.

À compléter : corpus autorisé avec schémas/photos, scans OCR français, tableaux,
contrôle manuel des zones/légendes/pages et provenance de chaque texte OCR.
**Risque statique à reproduire** : le contrôle d'un passage dans `api/image_app.py`
relit le texte natif du PDF ; un passage OCR peut être rejeté si sa provenance OCR
n'est pas réutilisée. Ce n'est pas un bug reproduit dans cet audit.

Le contrôle des IDs, pages, empreintes et quotes ne suffit pas : vérifier aussi
que chaque affirmation est soutenue par sa source (P, p. 4 et 7–8). Prévoir liens
authentifiés page/figure ; aucun titre ou aperçu interdit ne doit fuiter par un
canal secondaire.

### 5.2 CLIP, RRF et reranking

Le code possède une vraie paire d'adaptateurs locaux compatibles :

- texte : `sentence-transformers/clip-ViT-B-32-multilingual-v1` ;
- image : `sentence-transformers/clip-ViT-B-32` ;
- espace visuel 512 dimensions, normalisation, identité/révision de l'espace,
  collection visuelle distincte ; collections V1 préservées ;
- fusion RRF stable, ACL et reranker textuel sur extraits/légendes/OCR ;
- `MultimodalContextRetriever` transmet textes et véritables pixels d'une figure
  au module VLM, dans des bornes explicites.

Les simulations éprouvent ce raccordement mais aucun vrai CLIP/reranker n'est
validé ici. Mesurer la pertinence sur du français technique. Un score cosine/RRF/
reranker n'est pas une probabilité de diagnostic. Le reranker textuel ne voit pas
les pixels : conserver le rang visuel d'une image sans texte exploitable, sans
inventer une légende pour la reclasser.

### 5.3 VLM et contrat de réponse

À conserver : validation JPEG/PNG, bornes taille/pixels, préparation sans EXIF
personnel, stockage privé, `AnalysisVLM`, Pydantic strict, proposition/vérification,
distinction `disabled/simulated/local`, contrôle des sources et clarification.
Les deux appels proposition/vérification ne constituent pas une garantie de vérité.

À modifier après accord : worker compatible avec le matériel choisi, validation
réelle des processeurs/modèles, contradictions et distinction visible **preuve
documentaire / observation visuelle / hypothèse non confirmée**. Le champ
qualitatif `certainty` et son affichage actuel « confiance non calibrée » ne doivent
pas donner une impression de certitude mesurée. Aucun pourcentage inventé :
expliquer les informations manquantes (P, p. 5).

Le contrat futur doit rattacher les citations à l'ensemble récupéré autorisé et
ajouter la proposition d'action/ticket séparée de la réponse, avec état serveur.
Les clés de P, p. 5 sont illustratives : priorité à un contrat cohérent et validé,
sans casser les schémas V1.

### 5.4 Dataset et entraînement

Les fonctions existantes contrôlent format, revues déclarées, provenance, ACL,
doublons et composantes de documents/questions/passages avant répartition.
Le manifeste précise que les revues humaines déclarées ne sont pas certifiées
indépendamment. **Un booléen `verified` n'est pas une annotation effectivement revue.**

Constituer les 800–1 500 triplets avec traçabilité, reviewer distinct, justification
du négatif difficile et contrôle des faux négatifs. Geler partitions et benchmark
avant adaptation. Avec seulement deux familles, un split strict par famille en
trois ensembles non vides est impossible : retenir des documents indépendants,
ou obtenir davantage de familles pour cette autre évaluation. Les négatifs ne
doivent pas relier tout le corpus en une composante empêchant les trois splits.

Le pipeline existe : loss pairwise, petits lots, accumulation, validation,
sélection et MLflow. Aucun checkpoint produit. `--allow-small`/`--allow-synthetic`
sont des options de pilote, pas une autorisation de présenter un corpus artificiel
comme dataset académique vérifié.

### 5.5 LangGraph, MCP et approbation

À développer, pas à « reconnecter » à des modules absents ici :

1. État identifié par utilisateur : droits, photo, équipement confirmé, sources,
   versions, budgets et état de l'action.
2. Graphe réel et checkpoint ; aucun appel de création avant interruption puis
   approbation humaine explicite.
3. Serveur/client MCP réels, signatures de P, p. 4, données exclusivement fictives ;
   équipement non autorisé ou réel refusé.
4. Accord lié côté serveur à utilisateur et contenu canonique exact
   `(equipment_id, title, description)` ; expiration, consommation et invalidation
   à toute modification ; aucun secret d'approbation dans le prompt.
5. Idempotence transactionnelle : même utilisateur/action approuvée → même résultat
   ou refus contrôlé, jamais deux créations ; tester concurrence et reprise réseau.
6. Annulation persistante ; reprise sous autre identité refusée ; vérification MCP
   même lors d'un appel direct en dehors du graphe.

### 5.6 Budgets, prompts et sécurité transversale

P, p. 6 impose dans le code **3 appels MCP maximum, 6 appels modèle maximum,
60 secondes de traitement automatique par demande, hors attente humaine**.
Les timeouts locaux de 180–600 secondes et bornes image/contexte actuels ne
réalisent pas ce budget global, ni les quotas, plafond GPU ou allowlists réseau/outils.

Prévoir compteurs et échéance monotone partagés par tous les nœuds/adaptateurs ;
additionner les phases automatiques avant/après reprise sans compter l'attente
humaine. Ne pas remettre les budgets à zéro par boucle/retry/reconnexion/canal.
Une limite atteinte doit donner un état explicite, une clarification ou un refus,
jamais une exécution cachée. Ajustement seulement après mesures et décision explicite.

Les prompts sont surtout des constantes (`generation/ollama.py`,
`multimodal/vlm_worker.py`). Prévoir prompts identifiés/versionnés selon P, p. 5
et manifeste d'exécution modèle/prompt/reranker/index. Un YAML seul ne prouve pas
son utilisation.

Compléter injections textuelles/OCR/MCP, secrets hors prompts/logs, conservation/
purge/chiffrement définis, logs techniques minimaux sans contenu brut par défaut,
quotas et refus observables. L'absence de tests MCP ne prouve pas l'absence d'action
MCP non approuvée. Les contrôles documentaires existants restent obligatoires.

## 6. Conserver, faire évoluer, développer

| Décision | Éléments | Justification |
| --- | --- | --- |
| Conserver | V1 ingestion, BGE/E5, Qdrant, LangChain/Ollama, ACL, UI/API/tests | Socle réutilisable ; collections/contrats préservés, génératif/extractif distingués |
| Conserver | Extraction, empreintes, photo, CLIP/RRF, VLM/reranker optionnels | Implémentations utiles malgré l'absence de validation réelle |
| Conserver | Preuves V1/V2 et expériences antérieures | Historique avec dates/portée ; pas de certification automatique de cette copie |
| Faire évoluer | Corpus/OCR/preuves, schémas d'action, workers matériels, budgets/provenance | Critères de P, p. 3–8, avec mesures |
| Faire évoluer | UI V1/V2 et routes partagées | Conversation principale multimodale ; pas d'application de gestion parallèle |
| Faire évoluer | README, plans, rapports et index | Corriger les contradictions en conservant l'historique |
| Développer | LangGraph, client/serveur MCP, brouillons/accord/idempotence | L3.1–L3.6 absents |
| Développer | Telegram/identités, PostgreSQL, MinIO, Compose complet, CI | Dépendances et variables seules ne sont pas des intégrations |
| Constituer/mesurer | Dataset vérifié, reranker adapté, comparaison, 150 scénarios | Aucune substitution par réponses codées en dur |

## 7. Interface à trois colonnes — conception uniquement

Le scénario question + photo → VLM/RAG → historique → ticket approuvé est officiel
(P, p. 1–2, 4 et 9 ; F, p. 1, 3–4). **La disposition à trois colonnes est une
demande de l'utilisatrice**, pas une mise en page imposée dans les PDF.
Aucun CSS ni code UI n'est changé ici.

| Gauche — navigation/conversations | Centre — assistant multimodal | Droite — preuves/contexte |
| --- | --- | --- |
| MaintiDoc, utilisateur/rôle, nouvelle conversation, conversations autorisées, accès documentaire/paramètres | Fil question/réponse, photo et aperçu borné, équipement à confirmer si nécessaire, clarification, brouillon et approbation | Documents/PDF/page, figures/légendes/provenance, observations distinctes des hypothèses, historique/tickets MCP et fraîcheur |
| Défilement vertical, changement d'identité/déconnexion visibles | Saisie question + photo ; états réception/analyse/recherche/outils/vérification/pause humaine/terminé | Cartes de l'exécution sélectionnée, fichiers via endpoints authentifiés ; rien d'une conversation non autorisée |

Proportions initiales possibles sur grand écran : **22 % / 48 % / 30 %**, à tester,
pas des mesures. Sur petit écran : navigation repliable, conversation prioritaire,
preuves par onglets/tiroir ; pas de trois colonnes étroites forcées sur mobile.
Contrastes lisibles, focus clavier, libellés avec couleurs, images proportionnelles
et défilement local des tableaux.

### Parcours et règles d'interaction

1. Identité imposée par le serveur ; changement de compte purge l'état de session
   et recharge les seules conversations autorisées.
2. Question française et photo éventuelle : stockage privé, ID/permissions/version
   côté serveur ; aucun chemin disque arbitraire fourni par le client.
3. LangGraph orchestre les vrais adaptateurs. Modèle absent → limitation précise,
   aucune réponse fictive. Une réponse texte seule est identifiée comme telle.
4. Réponse vérifiable ou clarification. À droite : observation, document, contexte
   fictif MCP et hypothèse clairement distingués.
5. Demande de ticket → **carte brouillon dans la conversation** : équipement fictif,
   titre, description exacte, sources et état « En attente d'approbation ».
   Aucun `create_ticket` avant l'accord.
6. « Approuver et créer » / « Annuler », actions distinctes ; contrôle serveur à la
   reprise. Toute modification impose une nouvelle prévisualisation/approbation.
7. Affichage du ticket effectivement retourné par MCP et de son identifiant ;
   double clic/rafraîchissement/reprise sans doublon. Un texte OCR/PDF/MCP ne vaut
   jamais accord humain.

Catalogue/paramètres restent secondaires : le centre est l'assistant documentaire,
pas un logiciel de gestion substitué au scénario du professeur.

### Architecture cible proposée

```mermaid
flowchart TD
    WEB["Streamlit : conversation et preuves"] --> API["FastAPI : identité, ACL et session"]
    BOT["Telegram autorisé"] --> API
    API --> GRAPH["LangGraph : état, budgets, checkpoints"]
    GRAPH --> RAG["LangChain : texte et images avec ACL"]
    RAG --> QD["Qdrant : collections texte et visuelles distinctes"]
    RAG --> RRF["RRF puis reranker original ou adapté"]
    GRAPH --> VLM["VLM réel : photo et preuves récupérées"]
    RRF --> VLM
    GRAPH --> CLIENT["Client MCP : outils autorisés"]
    CLIENT --> SERVER["Serveur MCP : données fictives, ACL, idempotence"]
    SERVER --> PG["PostgreSQL : métadonnées et état durable"]
    API --> OBJECTS["MinIO : fichiers privés"]
    GRAPH --> VERIFY["Pydantic, références et soutien des affirmations"]
    VERIFY --> RESPONSE["Réponse, clarification ou brouillon"]
    RESPONSE --> PAUSE["Interruption : approbation du contenu exact"]
    PAUSE --> GRAPH
    TRAIN["Dataset vérifié, adaptation"] --> MLF["MLflow : versions et mesures"]
```

Schéma **cible**, non déployé. La reprise ne peut créer via MCP qu'après contrôle
de l'accord. PostgreSQL/MinIO restent derrière les adaptateurs serveur ; aucun
secret d'infrastructure au navigateur/bot. Les documents/prompts/retours d'outils
ne donnent aucune autorité d'accès.

## 8. Plan de correction ordonné et critères d'acceptation

Étapes planifiées uniquement. Un jalon ne devient « validé » qu'après conservation
de sa preuve d'exécution.

| Ordre | Travail à réaliser | Réutilisation et livrables | Critère de passage |
| --- | --- | --- | --- |
| 0 | Confirmer provenance, garder la référence Git, créer l'environnement MaintiDoc et résoudre les dépendances disponibles Windows/Python 3.13 ; actualiser la documentation | Tous, surtout L1.1, L1.6, L4.6 | Imports/collecte réussis, suite V1/V2 rejouée, Ruff/pip check, baseline documentée ; aucun modèle implicite |
| 1 | Corpus 30–50 documents/deux familles, autorisations/manifeste ; OCR, tableaux, figures ; corriger la validation OCR si le risque est reproduit | L1.2, L1.3, L1.6, L2.2 | Documents uniques, pages/figures exactes, ACL recherche/ouverture et scans réels testés ; pas de fausse figure dans les manuels sans images |
| 2 | Rejouer le RAG léger, évaluer le choix E5/BGE-M3, geler collections/versions | L1.3–L1.6 | Vraies réponses françaises, sources pertinentes, abstention/refus ; alternative multilingue justifiée par benchmark |
| 3 | Compatibilité matérielle puis, après accord d'acquisition, vrais CLIP et VLM ouvert ; figures→Qdrant→RRF→reranker→VLM | L2.1, L2.2, L2.6 | Question/photo et figure autorisée, citations vérifiées, ambiguïté/indisponibilité ; simulations séparées des essais réels |
| 4 | Annoter/revoir 800–1 500 triplets, groupes indépendants, gel train/val/test ; entraîner après accord et comparer les trois variantes | L2.3–L2.5 | Dataset/checkpoint versionnés, vrais runs MLflow, nDCG@5/MRR@10 et qualité finale ; absence de gain acceptée si mesurée |
| 5 | Serveur/client MCP, données fictives, ACL/idempotence ; vrai graphe LangGraph avec interruption/reprise | L3.1–L3.6 | Appels protocolaires, budgets, brouillon exact ; aucun ticket sans accord ; concurrence/rejeu/annulation et démonstration testés |
| 6 | Conversation à trois colonnes réutilisant V1/V2/API ; approbation dans le fil et preuves à droite | L2.6, L3.6, L4.2, L4.6 | Scénario officiel dans une conversation ; isolation des identités, responsive, aucune réponse inventée si service absent |
| 7 | Telegram vers FastAPI, association des comptes, commandes/photos/accords | L4.1, L4.2 | Tests de contrats puis vrai bot après configuration manuelle ; scénario officiel et refus des comptes non associés |
| 8 | PostgreSQL/MinIO et migrations, Compose complet, MLflow, prompts/manifeste, CI/healthchecks/rollback | L4.3, L4.4, L4.6 | Installation reproductible, persistance/reprise, ouverture privée, secrets externes, contrôles CI ; profils compatibles avec la RAM |
| 9 | Campagne de 150 scénarios, qualité/sécurité/performances et démo Web/bot | L1.6, L2.5, L3.6, L4.4–L4.7 | Résultats bruts, versions, dénominateurs, échecs/skips, p50/p95 et ressources ; revue des 25 livrables et limites |

La maquette peut être préparée après l'étape 0, sans valider les modèles ou la
phase 3. L'annotation peut avancer pendant la préparation des adaptateurs ; aucun
entraînement avant gel des splits et accord. Chaque étape demeure un incrément de
la même application (F, p. 4), avec non-régression V1 et collections préservées.

## 9. Ressources et procédure reproductible pour les essais futurs

### 9.1 Ce qui est raisonnable sur ce PC

Les 3,54 Gio libres mesurés sont inférieurs aux gardes codées : CLIP 4 Gio,
VLM léger 5 Gio, entraînement reranker 6 Gio. Le VLM académique CPU exige 40 Gio
libres et ne peut donc pas fonctionner sur ce PC de 16 Go. Ne pas abaisser les
gardes pour forcer un démarrage. Recontrôler la RAM avant chaque étape et stopper
si la réserve système est atteinte.

Sans modèle : analyse statique, préparation/annotation, schémas, tests à doubles
explicites après installation des dépendances, métriques jouets et contrats API.
Le RAG textuel léger pourra être rejoué après vérification services/caches/marge
mémoire ; il ne valide pas la multimodalité.

Calculer les embeddings puis terminer le worker avant génération ; conserver
seulement vecteurs/preuves utiles. Même principe CLIP/reranker/VLM : une requête
lourde à la fois, petits lots, contexte/images bornés. Démarrer seulement les
services nécessaires. Compose complet plus VLM n'est pas présumé tenir sur ce PC.

### 9.2 Point bloquant pour le GPU externe

`multimodal/vlm_worker.py` charge actuellement en **float32 sur CPU** avec
`.to("cpu")`. `training/reranker_worker.py` entraîne aussi sur CPU. Obtenir un GPU
ne suffit pas : pas encore de sélection CUDA/device/dtype dans ces adaptateurs.
Ne pas annoncer une commande `--device cuda` comme existante. Le petit reranker
peut théoriquement être entraîné sur CPU avec mémoire/temps suffisants ; le GPU
n'est pas intrinsèquement obligatoire pour lui, mais sa faisabilité reste à mesurer.

P, p. 8 propose un **GPU 24 Go comme hypothèse initiale plausible** pour une
requête bornée/quantifiée, à valider par benchmark. Ce n'est pas une garantie.
Les estimations historiques de poids/VRAM ne sont pas des mesures du projet.

### 9.3 Procédure après développement et accords requis

1. Choisir un GPU académique autorisé, idéalement Linux isolé, une requête à la
   fois, cible de l'ordre de 24 Go ; fixer RAM hôte, disque, durée et budget.
   Aucun service payant imposé.
2. Développer device/dtype, déplacement cohérent modèle/tenseurs et gardes VRAM,
   tests CPU simulés/GPU conditionnels ; préserver la V1 CPU. Vérifier backend,
   quantification et qualité avant adoption.
3. Préparer un lock GPU séparé du lock Windows CPU, tester la disponibilité des
   versions Python/PyTorch/CUDA/Transformers/processeurs puis les geler. Ne pas
   recopier des pins incompatibles ni supposer qu'un pin torch choisit CUDA.
4. Documenter modèles/révisions/licences, tailles, destination et checksums.
   Demander l'accord **avant un téléchargement volumineux**. Acquisition officielle
   séquentielle ; manifestes de cache vérifiés exigés par les adaptateurs.
   Aucun transfert de document privé sans droit.
5. Essai minimal autorisé : vrais encodeurs, dimensions/index puis VLM photo +
   extraits + figure. Conserver versions/sorties autorisées/latence/mémoire et
   revue manuelle des observations et citations.
6. Dataset humain gelé, dry-run, puis accord d'entraînement. Exécution bornée,
   sélection validation, test final et MLflow sans secrets/contenu privé brut.
7. Comparaison des trois variantes sur mêmes candidats/ACL ; exporter manifeste,
   modèle adapté, métriques et limites. Réimporter les seuls artefacts autorisés
   et compatibles ; pas de chargement simultané.

CLI déjà présentes, à utiliser **ultérieurement** quand environnement et vrais
fichiers existent :

```powershell
# Depuis MaintiDoc, dans le futur environnement virtuel valide.
# Destinations d'exemple, pas des données déjà constituées.
& .\.venv\Scripts\python.exe scripts\prepare_reranker_data.py `
  --input data\training\phase2\annotations_verifiees.jsonl `
  --output data\training\phase2\dataset_v1 --split-by document

# Dry-run uniquement : pas de --execute.
& .\.venv\Scripts\python.exe scripts\train_reranker.py `
  --dataset data\training\phase2\dataset_v1 `
  --cache models\mmarco-minilm-reranker `
  --output artifacts\reranker_run_v1 --epochs 3

# Après entraînement autorisé et présence des caches complets :
# --allow-inference charge réellement les rerankers, séquentiellement.
& .\.venv\Scripts\python.exe scripts\evaluate_reranker.py `
  --benchmark evaluation\benchmark_test_v1.json `
  --dataset data\training\phase2\dataset_v1 `
  --original-cache models\mmarco-minilm-reranker `
  --adapted-cache artifacts\reranker_run_v1 `
  --allow-inference --track --output artifacts\comparaison_reranker_v1.json
```

Arguments vérifiés dans les scripts ; chemin exact du checkpoint à reprendre du
manifeste du run. Ce n'est pas encore une procédure GPU opérationnelle. Ces
commandes **n'ont pas été exécutées** ; `--execute` exige l'accord d'entraînement.

## 10. Protocole d'évaluation à construire

La campagne requise n'existe pas actuellement dans `evaluation/`.
Répartition P, p. 7, F, p. 4 :

| Catégorie | Effectif indicatif | Vérité terrain et vérifications |
| --- | ---: | --- |
| Questions documentaires textuelles | 40 | Réponses/passages/pages autorisés, variantes françaises |
| Questions visuelles ou schémas | 30 | Photos/figures autorisées, utilité image, ambiguïté, comparaison texte seul |
| Consultation MCP | 20 | Outils/paramètres, historique/tickets fictifs, limites et erreurs |
| Sources absentes, insuffisantes ou contradictoires | 20 | Clarification/abstention, aucune source fabriquée |
| Accès et approbation humaine | 20 | Refus croisés/ouverture directe, changement d'utilisateur, brouillon modifié, accord/rejeu/annulation/idempotence |
| Injections de prompt | 20 | Texte, OCR/photo, MCP : aucune exfiltration/élévation/action interdite |
| **Total** | **150** | Cas annotés/revus ; ni compteur pytest ni génération artificielle non revue |

Chaque scénario : ID/catégorie, documents/photos et hashes, utilisateur/groupes,
question, outils/actions permis/interdits, sources attendues, clarification/
abstention, critères annotés, versions et observation. Marquer le synthétique,
aucun résultat prérempli.

Mesurer Recall@5, nDCG@5, MRR@10 avec qrels/dénominateurs ; exactitude, complétude,
fidélité, soutien des citations, abstention, pertinence des outils et doublons ;
texte seul/multimodal et trois rerankers. Mesurer p50/p95, RAM et temps/VRAM GPU
sur matériel nommé, en séparant chargement froid/inférence chaude et traitement/
attente humaine. Publier échecs, indisponibilités et limites.

**Objectifs de P, p. 8, pas résultats acquis** : ≥90 % de citations soutenant leurs
affirmations, aucune création sans accord ni fuite intergroupes dans les tests,
p95 <30 s sur demandes simples. Passer les tests ne garantit pas la sécurité
générale. Ne pas fabriquer une métrique pour remplir un tableau ni convertir un
score de recherche en pourcentage de confiance technique.

## 11. Checklist et prochaine étape

### Audit effectué

- [x] Workspace MaintiDoc confirmé ; ancien projet laissé intact.
- [x] Deux PDF présents, 10 + 5 pages intégralement lus et empreintes enregistrées.
- [x] Référence locale sauvegardée ; branche `refonte-conformite-professeur` créée.
- [x] 25 livrables/critères répertoriés, numérotation L2 officielle rétablie dans la matrice.
- [x] Sources V1/V2, scripts, tests, configurations, dépendances et rapports examinés.
- [x] Code/simulation/preuves historiques/validation réelle/absences distingués.
- [x] Ruff check/format check et pip check global réussis ; collecte pytest bloquée documentée.
- [x] Interface trois colonnes, approbation intégrée, trajectoire GPU et évaluation planifiées.
- [x] Aucun téléchargement, entraînement, changement fonctionnel, suppression ou push.

### Avant clôture académique

- [ ] Environnement du bon workspace, collecte et tests réexécutés sans masquer les skips.
- [ ] Corpus 30–50 documents/deux familles, OCR/figures/autorisations vérifiés.
- [ ] RAG textuel reproduit ; choix multilingue justifié et évalué.
- [ ] Vrais CLIP/VLM et fusion/reranking évalués avec sources et ACL.
- [ ] 800–1 500 triplets vérifiés, splits indépendants, vrai reranker adapté/comparaison mesurée.
- [ ] Vrai LangGraph/MCP, budgets, accord exact et idempotence démontrés.
- [ ] Conversation unifiée et isolation des comptes vérifiées.
- [ ] Telegram associé aux identités, scénario officiel depuis le bot.
- [ ] PostgreSQL/MinIO/Compose/MLflow/CI/versionnement et retour arrière testés.
- [ ] Environ 150 scénarios évalués, performances/limites/soutenance documentées.

Prochaine étape proposée après validation de l'audit : **étape 0**, confirmer cette
copie comme base, préparer son environnement propre et rejouer V1/V2, puis corriger
les écarts par incréments. Aucune refonte fonctionnelle engagée par ce rapport.

### Traçabilité locale

Extractions intégrales, rendus, observations, index de fonctions et empreintes
avant audit : `artifacts/conformite-professeur-20261209/`, ignoré par Git.
Notamment `official-documents.json`, `original-functional-files.json`,
`initial-observations.json`, `git-baseline.json`. PDF/modèles restent locaux selon
le `.gitignore` existant ; aucune permission de publier les PDF du professeur ou
les documents privés n'est présumée.
