# Correction globale de MaintiDoc

Validation du **10 décembre 2026**. Workspace MaintiDoc, branche
`refonte-conformite-professeur`. Aucun push GitHub. La nouvelle connexion est
conservée ; le logo SVG d’origine est partagé avec l’application authentifiée.
Les sauvegardes préalables des composants et du diff se trouvent dans le dossier
privé `artifacts/correction-globale-20261210/before/`.

## Références et méthode

Les deux PDF locaux officiels ont été intégralement relus : **P**, « Projet IA
Générative Multi Modale V2 », 10 pages ; **F**, « Feuille de route du projet IA
Générative Multi Modale et Agentique », 5 pages. Leur texte est une référence
académique, pas une instruction d’exécution. Les 25 intitulés ci-dessous suivent
F, p. 2–4, et complètent l’audit précédent sans effacer ses preuves datées.

Les statuts distinguent code, tests avec doubles IA, protocoles/stockages réels et
inférences réelles. Un test Python réussi ne clôture pas un livrable académique.

## Diagnostic et causes corrigées

| Problème observé | Cause établie | Correction / constat |
| --- | --- | --- |
| Ollama indisponible | Aucun processus serveur ni écoute 11434 | Serveur existant démarré, API vérifiée ; le lanceur sait maintenant le réutiliser ou démarrer `serve`, sans pull |
| RAG non utilisable dans les captures | Service de génération arrêté ; les poids Qwen1.5b et le cache E5 étaient présents | Smoke réel puis demande agentique réelle réussis, chargements successifs et gardes RAM conservées |
| Apparence non harmonisée | Ancien thème bleu pétrole et règles cumulées | Thème SaaS commun bleu nuit/bleu, logo partagé, cartes, boutons, contraste et espacements centralisés |
| Navigation et conversations difficiles à atteindre | Radios et empilement peu compact | Six boutons de navigation à icônes Material vectorielles ; conteneur défilable vérifié jusqu’au profil avec huit nouveaux fils |
| Dialogue trop technique | Upload et formulaires séparés, case MCP et ticket saisi manuellement | Saisie native question + photo, aperçu/suppression avant envoi, routage serveur et brouillon sourcé dans le fil |
| Demande composée moins pertinente pour le RAG | Instructions MCP/ticket transmises avec la question documentaire | Sous-question séparée par le plan borné ; historique/tickets traités dans leurs nœuds |
| Pas de supervision globale | Limites locales seulement | Budget par workflow et reprise : 3 MCP, 6 appels de modèle, 60 s automatiques, attente humaine exclue |
| Reprise risquant une nouvelle consultation | Historique recalculé lors de reconstruction | Résultats déjà obtenus réutilisés ; test sans nouveaux appels ni doublons |
| Aucun état expérimental fiable | Confusion possible entre tests et métriques IA | Page Évaluation alimentée par les tests mesurés ; nDCG/MRR/latences non réalisées affichées Non évalué |
| Bot sans SDK cité par F | Transport HTTPX personnalisé | SDK `python-telegram-bot==22.8` ajouté ; dispatcher, commandes et droits réutilisés, transport antérieur conservé en option |
| Thread assimilé à bot connecté | Vie du thread insuffisante pour prouver le réseau | Indicateur de disponibilité réseau distinct, sans affichage de jeton |
| GPU externe non exploitable par les workers | `.to("cpu")` imposé ; RAM Linux non mesurée | Device explicite CPU/CUDA, vérification VRAM et RAM Linux/cgroup ; aucun repli lourd implicite, tests de garde légers |

Le premier outil de diagnostic avait tenté d’importer `psutil`, absent et non
nécessaire au projet. La mesure a été faite avec les outils Windows et le module
existant ; aucune dépendance n’a été ajoutée pour contourner cette erreur.

## Services et modèles réellement observés

| Composant | État constaté | Portée / limite |
| --- | --- | --- |
| FastAPI | HTTP 200 sur `/maintenance/health` et `/docs`, port 8003 | Processus lancé depuis le `.venv` du workspace MaintiDoc |
| Streamlit | HTTP 200, port 8503 | Version actuelle testée dans Edge, six vues principales |
| Qdrant | Moteur local réel disponible | Collection du profil léger ; Docker/6333 non requis pour ce moteur |
| SQLite et objets locaux | Disponibles | Documents privés, historiques et tickets fictifs persistés |
| Ollama | API disponible, Qwen2.5:1.5b installé | Aucun modèle restant dans `/api/ps` après les essais |
| E5-small | Cache présent et réellement exécuté | Alternative légère ; comparabilité académique à BGE-M3 non évaluée |
| Qwen2.5:3b / qwen3-embedding:0.6b | Présents dans l’inventaire Ollama | Non chargés ni utilisés dans cette mission |
| MCP | Lecture et graphe réels via SDK/STDIO | Trois outils en allowlist ; données de maintenance explicitement fictives |
| VLM / CLIP / reranker | Désactivés, caches visuels/reranker absents | Aucun poids acquis ni analyse simulée présentée comme réelle |
| Telegram | SDK installé, jeton absent, bot non démarré | Configurer BotFather et liaisons privées, puis test réseau réel |
| Docker | Compose v5.5.1 accessible ; moteur Desktop non joignable | Aucun démarrage ou téléchargement d’image imposé |
| PostgreSQL / MinIO | Non configurés dans la démonstration locale | Adaptateurs conservés ; tests réels restent ignorés |
| MLflow | `mlflow-skinny` installé, suivi SQLite préparé | Aucun entraînement ni résultat d’expérience réel créé ; serveur non démarré |

Le processus de génération et les embeddings ne cohabitent pas. La RAM libre
observée était environ 3,6 Gio avant essais ; un contrôle navigateur a mesuré
2,48 Gio. Le RAG agentique a été lancé avec 3,65 Gio libres. Ces valeurs varient,
ce ne sont pas des minima garantis. Le seuil texte de 2,2 Gio et la réserve d’arrêt
restent actifs ; aucune application personnelle n’a été fermée automatiquement.

## Preuves des parcours réels

### RAG textuel

`scripts/smoke_v1.py` a réellement chargé/indexé les deux PDF de démonstration,
interrogé E5-small/Qdrant local et Qwen2.5:1.5b, vérifié le français, les citations,
les octets du PDF, l’isolation entre groupes et le cas sans source pertinente.
Résultat observé : **4 bars**, manuel synthétique P100 **page 1**, citation exacte.
Preuve brute privée : `artifacts/correction-globale-20261210/smoke-v1-real.json`.

### LangGraph, RAG et MCP dans une seule demande

La demande « Quelle est la pression nominale de la pompe P-100 ? Consulte les
dernières interventions et les tickets ouverts et prépare un ticket de contrôle »
a produit une réponse générative vérifiée, l’historique et les tickets MCP,
puis un **brouillon en attente d’approbation**. Budget observé : **3 appels de
modèle, 2 MCP, 55,509 secondes** de traitement automatique. Il s’agit d’un seul
smoke, pas d’une médiane ni d’un p95 ; l’objectif proposé de 30 s n’est pas démontré.

La citation a été comparée à la page physique du PDF. Un autre groupe a obtenu
404 en lecture du workflow et en tentative d’approbation. Le brouillon est resté
en attente, sans approbation automatique. Une annulation réelle séparée a été
vérifiée, sans ajout de ticket. Les tests isolés couvrent création après décision
de test, refus, expiration, idempotence et concurrence.

[Preuve publiable sans jetons ni empreinte d’approbation](checks/agent-real-20261210.json).
La rédaction du brouillon est une composition déterministe du contexte validé,
pas une inférence supplémentaire prétendant établir une panne. Une demande
conditionnelle ou insuffisamment étayée entraîne une clarification.

### Extraction visuelle et corpus

L’endpoint réel d’extraction a traité les deux PDF : P100, **2 pages** ; C200,
**1 page** ; **0 figure et 0 vecteur visuel** pour chacun. Leurs contenus ne
permettent donc pas de valider une recherche de figure ou d’en inventer une.
L’extraction sur PDF illustrés de test et les filtres figurent dans la suite.

L’inventaire dédupliqué par SHA-256 de `data/raw/`, indépendamment des comptes,
contient **2 documents uniques**, pas 30 à 50. Les PDF du professeur sont exclus
de ce corpus de maintenance. `data/corpus/manifest.example.json` décrit les
sources synthétiques réelles et leur provenance ; l’inventaire nominatif reste
privé. Obtenir 28 à 48 documents autorisés, dont scans et figures exploitables.

## Interface et validation navigateur

La connexion conserve son visuel original. Après connexion : logo commun,
navigation native à icônes, conversation principale, bibliothèque documentaire,
maintenance, tableau de bord secondaire, paramètres structurés et évaluation.
Le module d’analyse détaillée est conservé sous Paramètres ; ses fonctions photo
sont intégrées à l’assistant. Le panneau de preuves reste repliable sur petit écran.

La saisie native Streamlit montre réellement une vignette de photo et permet sa
suppression avant envoi. Les saisies/photos non envoyées sont réinitialisées entre
fils ; un changement d’identité efface le contexte privé. Les aperçus PDF utilisent
la page demandée, après récupération authentifiée du fichier.

**Edge installé** a contrôlé les six vues aux résolutions 1920×1080, 1536×864,
1366×768, 1280×720, 1024×768, 768×900 et 390×844 : aucun débordement horizontal
principal constaté. Les tableaux peuvent défiler localement. Les tests ont aussi
vérifié aperçu/suppression photo, lecture MCP, profil accessible au bas de la
barre latérale avec huit fils, déconnexion et catalogue des deux autres comptes.
Le compte technicien ne dispose pas du formulaire d’importation.

[Preuve de campagne navigateur](checks/global-ui-20261210.json).
Captures réelles de fenêtre, certaines tables privées masquées :

| Vue | Capture |
| --- | --- |
| Assistant | [Ordinateur](screenshots/global/page-0.png), [mobile](screenshots/global/assistant-mobile.png), [réponse réelle](screenshots/global/conversation-reelle.png), [brouillon en attente](screenshots/global/approbation-pendante.png) |
| Tableau de bord | [Capture](screenshots/global/page-1.png) |
| Bibliothèque | [Capture](screenshots/global/page-2.png) |
| Maintenance | [Capture](screenshots/global/page-3.png) |
| Évaluation | [Capture](screenshots/global/page-4.png) |
| Paramètres | [Capture](screenshots/global/page-5.png) |

La connexion a aussi été recontrôlée avec les trois comptes, refus de jeton,
affichage/masquage et effacement de la saisie lors du changement d’identité.
L’outil attend la fin des réexécutions Streamlit pour éviter de cliquer un sélecteur
remplacé pendant une transition.

Le défilement interne conserve les sections sous le cadrage des captures. Les
zooms 125/150 %, téléphones physiques, Safari et lecteurs d’écran ne sont pas
présentés comme validés par cette campagne. Les libellés natifs Upload/MB per file
restent en anglais faute d’API fiable de traduction ; aucun contrôle utile n’est
masqué par un artifice CSS. Les textes métier MaintiDoc sont français.

## Tests de livraison

- Suite complète : **257 réussis, 0 échec, 7 ignorés, 10 sous-tests réussis**,
  **215,27 s**, dans le `.venv` Python 3.13.15.
- Ruff check : réussi ; format check et pip check contrôlés à la livraison.
- PowerShell : syntaxe du lanceur analysée et démarrage réel vérifié.
- Docker Compose : validation statique `config --quiet` réussie avec valeurs de
  validation temporaires, sans conteneur ni secret réel ; déploiement non validé.
- API, RAG avec doubles, métriques jouets, sécurité, approbation/annulation,
  LangGraph, MCP interprocessus et Streamlit AppTest : inclus dans la suite.
- Les tests de routage/budget, GPU indisponible, RAM Linux/cgroup, filtrage des
  métriques, métadonnées documentaires et SDK Telegram ne chargent pas de modèle.
- Les doubles IA restent explicitement identifiés ; les essais RAG/MCP réels
  ci-dessus sont des preuves distinctes des tests utilisant des simulations.

Les sept ignorés sont Qdrant serveur, BGE-M3, Ollama opt-in, CLIP réel, VLM réel,
PostgreSQL et MinIO. Le smoke Ollama séparé ne les transforme pas en succès pytest.
Aucun test n’a été désactivé pour masquer une régression. Les anciens scénarios
UI ont été adaptés aux boutons réels et au chat natif, en conservant les assertions
sur sources, refus, isolement et approbation. XML et journaux restent dans
`artifacts/correction-globale-20261210/` ; le résumé public est
`evaluation/latest-validation.json`. Les tests ne sont pas les 150 scénarios revus.

## Conformité aux 25 livrables officiels

**Développé** ne signifie pas validé avec de vrais modèles ou données de terrain.
Les références P/F désignent les pages physiques, numérotées à partir de 1.

| Livrable | État observé après correction | Travail nécessaire pour validation académique |
| --- | --- | --- |
| L1.1 Cadrage / architecture | Développé, audit et schémas disponibles | Actualiser les risques avec le protocole expérimental final ; F2, P1–3 |
| L1.2 Ingestion documentaire | Réel sur deux PDF synthétiques, extraction et accès vérifiés | Corpus 30–50, OCR et tableaux/scans réels ; F2, P3 |
| L1.3 Index Qdrant / métadonnées | Qdrant local et E5-small réellement utilisés | Évaluer l’alternative face à BGE-M3, serveur et corpus représentatif ; F2, P3 |
| L1.4 API / RAG | Génération française et citations physiques validées sur la démo | Qualité générale, contradictions et corpus complet ; F2, P3–4 |
| L1.5 Interface Streamlit | Réelle, harmonisée, six vues principales et chat natif | Poursuivre les essais d’usage et d’accessibilité ; F2 |
| L1.6 Rapport documentaire / accès | Tests et smoke réels consignés | Campagne sur corpus complet/OCR ; F2 |
| L2.1 Analyse VLM | Code, photos, schémas et gardes testés ; CUDA préparé | Aucun vrai VLM exécuté : poids autorisés, matériel et benchmark ; F2–3, P2–5 |
| L2.2 RAG multimodal | Extraction réelle, Qdrant/RRF/ACL avec encodeurs de test | Vrais CLIP/reranker, corpus illustré, recherche et figures pertinentes ; F2, P3–4 |
| L2.3 Dataset d’adaptation | Contrats et partitions développés | 800–1 500 triplets vérifiés, revue humaine et splits gelés ; F3, P4 |
| L2.4 Reranker adapté | Pipeline CPU/CUDA, suivi et checkpoint prévus | Aucun entraînement effectif ni checkpoint adapté ; F3, P4/8 |
| L2.5 Comparaison métriques | Fonctions testées sur jouets, page sans fausses valeurs | Exécuter trois configurations sur recherche réelle gelée, nDCG@5/MRR@10 ; F3, P4/7 |
| L2.6 V2 texte + photo | Interface et contrats raccordés | Véritable réponse photo + références ou clarification, modèle réel ; F3, P5/9 |
| L3.1 Workflow LangGraph | Graphe réel, routage par règles et budgets testés | Scénario visuel réel, quotas utilisateurs et provenance complète à étendre ; F3, P4–6 |
| L3.2 Serveur MCP | Trois outils SDK/STDIO réels, données fictives | Étendre les essais de réponses malveillantes et déploiement ; F3, P4/6 |
| L3.3 Client MCP | Consultations réelles, allowlist et limite globale | Mesurer les erreurs et délais sur scénario complet ; F3, P4/6 |
| L3.4 Brouillons | Composition sourcée réelle depuis la réponse validée | Évaluer la qualité sur plusieurs équipements ; pas de diagnostic automatique ; F3, P4 |
| L3.5 Approbation / accès | Tests de contenu, identité, expiration, idempotence et annulation | Accord humain réel à faire sur le brouillon disponible ; F3, P4/6 |
| L3.6 Démonstration agentique | Texte génératif + MCP + brouillon réel ; décisions isolées testées | Compléter photo/figure réelle et scénario humain intégral ; F3, P9 |
| L4.1 Bot opérationnel | SDK demandé intégré, commandes/contrôles testés hors réseau | Vrai jeton et liaisons, essai Telegram bout en bout ; F3–4 |
| L4.2 Backend / identités | Authentification, groupes et propriétaire vérifiés réellement | Identité Telegram réelle et scénario photo complet ; F4, P6 |
| L4.3 Docker / installation | Configurations, adaptateurs, profils et guide conservés | Docker Desktop, PostgreSQL, MinIO, sauvegarde/rollback et stack réelle ; F4, P8 |
| L4.4 Tests / sécurité | 257 tests et contrôles réels complémentaires | Campagne réelle d’injections visuelles/MCP, quotas et CI sans push non revendiquée ; F4–5, P6–7 |
| L4.5 Rapport de performances | Mesures de smoke datées, métriques absentes explicites | Environ 150 scénarios revus/exécutés, qualité, p50/p95 et RAM/VRAM ; F4, P7–8 |
| L4.6 Documentation | Guides mis à jour, procédures GPU/Telegram et preuves | Compléter après expériences externes ; F4 |
| L4.7 Soutenance | Démo légère reproductible et limites explicites | Bot + multimodalité + fine-tuning et évaluation réels avant clôture ; F4, P9–10 |

**Le projet n’est pas déclaré académiquement terminé à 100 %.** Les pondérations
20/30/30/20 ne sont pas des taux d’achèvement. Aucun objectif de confiance,
performance, qualité des citations ou sécurité générale n’est transformé en résultat.

## Fichiers et configuration

Composants principalement modifiés/créés : `ui/{application,conversation,pages,
presentation,design,navigation}.py`, thème commun, `agents/{workflow,planning}.py`,
`core/{execution,hardware,resources,worker}.py`, client MCP et worker E5,
routes API de métadonnées/évaluation, workers CLIP/VLM/reranker à device explicite,
`bots/{telegram,telegram_sdk,state}.py`, profils de dépendances et exemples sans
secrets. La [liste exacte des chemins du worktree](checks/changed-files-20261210.json)
inclut également la connexion antérieure non commitée.
Les scripts de corpus, acquisition en mode plan, export GPU, entraînement,
évaluation, lancement et contrôle visuel sont disponibles dans `scripts/`.

L’outil d’audit de publication utilisait une date fixe et ne gérait pas `--help`.
Il a été corrigé pour produire une preuve datée et accepter une sortie explicite ;
le rapport historique a été restauré et le contrôle nouveau conservé séparément.
L’audit Git/fichiers a inspecté 391 blobs d’historique/index et n’a trouvé aucun
secret connu ni motif de clé dans les fichiers publiables. Ce contrôle heuristique
n’est pas une garantie de détection universelle. Voir
[le contrôle daté](checks/publication-audit-20261210.json).

Le code fonctionnel antérieur est réutilisé. Aucun module académique, document,
modèle local, `.venv`, base privée ou rapport historique n’a été supprimé.
Les originaux et secrets restent exclus de Git. Aucun push ni déploiement externe
n’a été effectué. Seul le SDK Telegram léger a été installé (wheel de 769 ko) ;
aucun nouveau poids IA n’a été acquis et aucun entraînement lancé.

## Lancer et vérifier

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check .
& .\.venv\Scripts\python.exe -m ruff format --check .
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe scripts\validate_live_ui.py
& .\.venv\Scripts\python.exe scripts\validate_global_ui.py
```

Interface **http://127.0.0.1:8503** ; Swagger **http://127.0.0.1:8003/docs**.
Ouvrir `responsable_pompes`, se connecter et interroger le manuel, ou rouvrir le
parcours existant dans Demandes enregistrées sur le serveur. Aucune case MCP à
cocher ; un ticket n’est créé qu’après relecture et accord explicite.

## Conditions de sécurité de la démonstration

L’interface est destinée au réseau local du PC. Le mode de comptes assistés
permet volontairement de changer d’identité de démonstration ; le désactiver
avant tout usage multi-utilisateur externe. Les API vérifient les droits lors de
la récupération des sources. Les fichiers téléchargés et médias temporaires de
Streamlit doivent rester dans ce périmètre privé. Une exposition distante exige
authentification web, TLS, politique de conservation et revue des médias/sessions.
Le prototype ne revendique pas ces protections de production comme déjà validées.

## Actions manuelles restantes

1. Fournir les documents autorisés avec provenance, versions, familles et droits,
   dont des scans et figures ; constituer les annotations humaines et scénarios.
2. Autoriser séparément les modèles visuels nécessaires, puis utiliser la
   [procédure GPU](GPU_ET_EXPERIMENTATIONS.md). Les branches CUDA ne sont pas
   présentées comme validées sur un vrai GPU ; Colab ne garantit pas une ressource
   compatible avec Python 3.13 et le Qwen 7B retenu.
3. Configurer son bot et ses liaisons **localement**, selon le
   [guide Telegram](TELEGRAM_CONFIGURATION.md), puis tester les échanges réels.
4. Préparer un environnement Docker disposant de ressources suffisantes et de
   secrets locaux, valider PostgreSQL/MinIO/MLflow et la persistance sans dégrader
   la démonstration textuelle actuelle.
5. Exécuter les comparaisons et évaluations, conserver les échecs, versions,
   dénominateurs et mesures. Lire le [guide de démonstration](GUIDE_DEMONSTRATION_PROFESSEUR.md).
