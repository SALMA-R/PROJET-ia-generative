# Audit de conformité au professeur — version complète récupérée

Date : **9 décembre 2026**. Workspace : `C:\Users\ASUS\Desktop\MaintiDoc`.
Branche : **`refonte-conformite-professeur`**. Aucun push effectué.

## 1. Rectification de la base auditée et récupération

Cet audit remplace les conclusions portant sur la copie incomplète examinée avant
récupération. **LangGraph, MCP, les tickets, Telegram et le stockage ne sont plus
absents du code** : ils ont été récupérés depuis le dépôt officiel
[SALMA-R/PROJET-ia-generative](https://github.com/SALMA-R/PROJET-ia-generative).
Leur existence et leurs validations sont distinguées dans la matrice ci-dessous.

- Référence distante récupérée : `882f0456d72a0a402aec54cdb9330fee054dab0e`.
- État local initial : `b8be7cd`, audit conservé par le commit `d3b68c6`.
- Sauvegarde locale : branche `sauvegarde-locale-avant-recuperation-20261209`.
- Fusion sur la branche de travail : `5b79665`, deux historiques conservés.
- Comparaison avant refonte : 134 fichiers ajoutés/modifiés par rapport à la copie
  initiale ; après fusion, le seul ajout par rapport au distant était cet audit.
- Sauvegarde des 22 fichiers locaux remplacés :
  `artifacts/recovery-20261209/before/`, avec manifeste et empreintes des PDF.
- L'audit initial intégral est conservé dans Git et dans
  `artifacts/recovery-20261209/audit-initial-conserve.md`. Son plan de refonte est
  conservé ; ses constats d'absence de modules décrivent uniquement la copie initiale.
- Aucun reset destructif, aucune suppression, aucun changement dans l'ancien
  dossier `projet ia generative`. `main` distant n'a pas été modifié.

Les deux PDF officiels, les modèles et les données privées sont restés locaux.
Les anciens rapports, captures et preuves expérimentales ont été conservés ; les
nouveaux résultats ne remplacent pas les fichiers historiques de `docs/checks/`.

## 2. Références officielles intégralement lues

**15 pages lues : 10 + 5**, extraction intégrale et contrôle des rendus/tableaux.
Les références P/F utilisent la page physique du PDF, à partir de 1.

| Code | Document | Pages | SHA-256 |
| --- | --- | ---: | --- |
| P | [Projet IA Générative Multi Modale V2](../data/professor/Projet%20IA%20G%C3%A9n%C3%A9rative%20Multi%20Modale%20V2.pdf) | 10 | `74331931ba8654e8e4870376b75d757a2132c74e98712d6ba7c483c62f1f6000` |
| F | [Feuille de route du projet IA Générative Multi Modale et Agentique](../data/professor/Feuille%20de%20route%20du%20projet%20IA%20G%C3%A9n%C3%A9rative%20Multi%20Modale%20et%20Agentique.pdf) | 5 | `3bc80f6a6df9758432ec88e6eb5a1dc105ca1da1641d0d0aea2399be5176e4c5` |

Les deux chemins absolus commencent par
`C:\Users\ASUS\Desktop\MaintiDoc\data\professor\`.
F, p. 2–4 définit les **25 livrables** ; P, p. 9 les regroupe en six ensembles
transversaux. Les pondérations 20/30/30/20 sont des poids pédagogiques,
**pas des taux d'achèvement**. Les quatre versions sont les incréments d'une seule
application (F, p. 4).

La numérotation L2 des anciens plans était provisoire. La correspondance officielle
est désormais celle de la section 5 : L2.1 VLM ; L2.2 pipeline multimodal ; L2.3
dataset ; L2.4 reranker adapté ; L2.5 comparaison ; L2.6 application texte + photo.
Les anciennes notes d'extraction et de recherche visuelle documentent des
sous-modules de L2.2, quel que soit leur nom de fichier historique.

## 3. Environnement restauré et preuves actuelles

Un **nouveau `.venv` isolé**, sans accès aux paquets globaux
(`include-system-site-packages=false`), utilise Python **3.13.15**.
L'installation éditable du projet et les dépendances CPU sont résolues depuis
PyPI et l'index CPU officiel PyTorch, avec `constraints-all.txt` et les profils
`application.txt`, `dev.txt`, `demo.txt`. Aucun poids IA n'a été téléchargé.
L'absence de `qdrant-client` qui bloquait l'audit initial est corrigée.

Versions vérifiées dans le `.venv` : Qdrant-client 1.20.0, LangChain 1.5.0,
LangGraph 1.2.22, MCP 2.3.0, FastAPI 0.163.1, Streamlit 1.67.0, pytest 9.2.0,
Ruff 0.17.5, PyTorch 2.15.0+cpu. Les dépendances de stockage et MLflow sont installées.
La compatibilité est observée pour les parcours exécutés, pas garantie pour les
modèles multimodaux non acquis ni pour un futur environnement GPU.

| Vérification | Résultat observé | Portée exacte |
| --- | --- | --- |
| Suite récupérée, avant refonte | **202 réussis, 0 échec, 7 ignorés**, 10 sous-tests réussis, 112,43 s | Référence reproduite dans MaintiDoc et son `.venv` |
| Suite complète après refonte et ajout de tests | **217 réussis, 0 échec, 7 ignorés**, 10 sous-tests réussis, 163,40 s | Non-régression logicielle ; modèles réels désactivés dans pytest |
| Nouveaux tests ciblés | 15 réussis | 4 cas du contrôle de citations dans le vrai graphe avec fournisseur simulé ; 11 cas UI/aperçu, HTTP simulé |
| Tests existants ciblés après activation | 33 réussis | UI, droits, LangGraph et MCP ; doubles IA clairement identifiés |
| Ruff check / format check | Réussis ; 134 fichiers formatés au dernier contrôle global | Contrôle statique, pas un benchmark |
| `pip check` du `.venv` | `No broken requirements found.` | Environnement installé du projet, pas Python global |
| RAG réel `scripts/smoke_v1.py` | Réussi : indexation des deux PDF, génération française, citations/pages, ACL et absence de source | E5-small réel, Qdrant local réel, Qwen2.5:1.5b réel via Ollama |
| Navigateur, backend réel | Six vues inspectées ; question → réponse/citation + historique MCP ; brouillon → pause → accord explicite → ticket fictif | Aucun faux résultat visuel ; automatisation Windows native Brave |
| Source PDF depuis l'interface | Bouton authentifié vérifié, PDF disponible, page 1 indiquée | Le smoke vérifie aussi les octets du fichier et la citation dans la vraie page |

Les 7 tests ignorés sont Qdrant **serveur**, BGE-M3, Ollama, CLIP, VLM,
PostgreSQL et MinIO. Ils restent ignorés dans la suite ; **le smoke Ollama séparé
ne les transforme pas en réussites pytest**. Qdrant local persistant est testé
séparément et utilisé par l'application. Les durées pytest ne sont ni une latence
utilisateur ni un p95.

Le connecteur navigateur était indisponible ; le navigateur a été contrôlé par
l'outil Windows natif. Captures réellement observées, sans export dans le dépôt :
fenêtre maximisée 1440 × 900 et fenêtre réduite d'environ 730 × 715, avec barre
latérale repliée et colonnes empilées. Les sept résolutions et trois zooms de
l'ancienne demande ne sont pas présentés comme tous vérifiés aujourd'hui.

## 4. Architecture actuelle et fonctionnalités récupérées

```mermaid
flowchart TD
    WEB["Streamlit : navigation, conversation, preuves"] --> API["FastAPI : identité et ACL"]
    BOT["Adaptateur Telegram HTTPX, non connecté"] --> API
    API --> GRAPH["LangGraph : état et interruption humaine"]
    GRAPH --> RAG["LangChain : RAG textuel réel"]
    RAG --> Q["Qdrant local léger ou serveur"]
    RAG --> O["Ollama : génération et vérification"]
    GRAPH --> MM["Extension VLM / CLIP / RRF / reranker, désactivée"]
    GRAPH --> CLIENT["Client MCP SDK réel"]
    CLIENT --> MCP["Serveur MCP STDIO réel, trois outils"]
    MCP --> SQL["SQLite réel ; adaptateur PostgreSQL"]
    API --> FILES["Objets privés locaux ; adaptateur MinIO"]
    GRAPH --> PAUSE["Brouillon exact puis accord explicite"]
    PAUSE --> GRAPH
    TRAIN["Pipeline de reranker, non entraîné"] --> ML["MLflow"]
```

Modules retrouvés : `agents/workflow.py`, `mcp_server/{client,server}.py`,
`storage/{maintenance,catalog,objects}.py`, `bots/telegram.py`, `api/full_app.py`,
`core/application.py`, UI modulaire, Dockerfile/Compose complet, configuration CI,
rapports V3/V4, scénarios et tests V3/V4. La récupération a réutilisé ces fichiers,
sans réécrire les services déjà développés.

## 5. Matrice des 25 livrables officiels

Niveaux : **développé** = code présent ; **simulation** = double explicitement
identifié ; **réel** = composant effectivement exécuté avec preuves ; **partiel** =
critère académique encore incomplet. Une validation de contrats ou de stockage
n'est pas une validation du modèle IA ni de la qualité documentaire générale.

### Phase 1 — 20 % de la pondération

Références : F, p. 2 ; P, p. 1–4.

| Livrable officiel | Code/preuves actuels | État réel et reste à faire |
| --- | --- | --- |
| L1.1 — Note de cadrage et architecture | `docs/ARCHITECTURE.md`, notes L1, présent audit | Développé ; alignement officiel rétabli. Compléter les risques et versions d'exécution de la solution finale |
| L1.2 — Pipeline d’ingestion documentaire | `ingestion/{pdf,chunking,models,service}.py`, préparation et ingestion HTTP des deux manuels | Réel sur PDF natifs synthétiques ; **2 documents au lieu de 30–50**. OCR réel, tableaux et corpus illustré autorisé restent à éprouver |
| L1.3 — Index Qdrant et métadonnées | `retrieval/{qdrant,client,e5,embeddings}.py`, collections distinctes, tests de persistance/ACL, smoke réel | Qdrant local/E5 validés sur la démo ; serveur Qdrant non rejoué. Justifier et évaluer E5 face à BGE-M3 sur un corpus représentatif |
| L1.4 — API FastAPI et chaîne RAG | `api/app.py`, `generation/{rag,ollama}.py`, routes montées dans `full_app.py` | Réel : génération française Qwen1.5b, citation exacte page 1, refus intergroupes et absence de source vérifiés. Qualité générale et OCR non établis |
| L1.5 — Interface de démonstration Streamlit | `ui/{application,pages,conversation,presentation,client}.py` | Réelle : six vues conservées, Assistant principal, sources privées et conversation à trois colonnes ; tests AppTest et navigateur |
| L1.6 — Rapport de tests documentaires et d’accès | Suite 217/7, smoke réel, preuves locales et rapport de récupération | Démonstration légère étayée ; rapport académique à compléter sur corpus 30–50 documents, OCR et protocole évalué |

P, p. 3 autorise BGE-M3 **ou une alternative multilingue comparable**, F, p. 2 cite
BGE-M3. Une démo E5 fonctionnelle ne suffit pas à prouver cette comparabilité.

### Phase 2 — 30 % de la pondération

Références : F, p. 2–3 ; P, p. 3–5.

| Livrable officiel | Code/preuves actuels | État réel et reste à faire |
| --- | --- | --- |
| L2.1 — Module d’analyse d’images avec VLM | `multimodal/{photos,vlm,vlm_worker,image_analysis,schemas,vlm_models}.py` | Développé ; préparation photo et ACL testées, inférence simulée dans les tests. **Aucun vrai VLM validé** ; cible Qwen2.5-VL-7B et alternative SmolVLM configurées mais absentes |
| L2.2 — Pipeline RAG multimodal | Extraction, association, CLIP, index visuel, RRF, reranker et `library.py` raccordés | Tests réels d'extraction sur fixtures et Qdrant, encodeur/VLM simulés ; **CLIP réel non validé**. Les deux manuels n'ont aucune image/dessin, donc aucune figure ne peut y être inventée |
| L2.3 — Jeu de données d’adaptation | `training/triplets.py`, templates et `prepare_reranker_data.py` | Préparation développée ; **aucun JSONL annoté**, pas de corpus de 800–1 500 triplets vérifiés ni splits réels gelés |
| L2.4 — Reranker adapté et versionné | `training/{reranker,reranker_worker,tracking}.py`, `train_reranker.py` | Pipeline avec dry-run, loss/validation/sélection/MLflow ; **aucun entraînement ni checkpoint adapté** |
| L2.5 — Rapport comparatif des métriques | `evaluation/ranking.py`, `evaluate_reranker.py` | nDCG@5/MRR@10 éprouvés sur classements jouets ; pas de comparaison réelle sans/original/adapté ni de qualité finale mesurée |
| L2.6 — Application V2 texte + photographie | Routes photo, `image_app.py`, graphe photo et saisie intégrée à l'Assistant | Logiciel raccordé, schémas/citations/clarifications testés avec doubles ; vrai parcours photographique non validé. UI distingue désactivation/simulation et ne simule pas une analyse |

Qwen2.5-VL-7B est un exemple possible (P, p. 2 ; F, p. 2), conservé comme cible.
Un autre VLM ouvert peut être justifié/évalué ; Qwen textuel via Ollama ne le remplace
pas. Les 800–1 500 triplets et le fine-tuning **effectif** restent requis.

### Phase 3 — 30 % de la pondération

Références : F, p. 3 ; P, p. 2, 4 et 6.

| Livrable officiel | Code/preuves actuels | État réel et reste à faire |
| --- | --- | --- |
| L3.1 — Workflow LangGraph documenté | `agents/workflow.py`, `AgentRequest`, état, `interrupt`/`Command` et reconstruction SQL | Graphe réellement exécuté et testé ; parcours documentaire génératif + historique vérifié depuis l'UI. Reste budget global et scénario avec vrais modèles visuels ; routage déterministe par champs, pas compréhension autonome universelle |
| L3.2 — Serveur MCP de démonstration | `mcp_server/server.py` : trois outils officiels | Serveur SDK/STDIO réel testé interprocessus sur données fictives ; ACL et refus des équipements réels. Ne pas confondre données fictives autorisées et protocole simulé |
| L3.3 — Client MCP intégré | `mcp_server/client.py`, routes équipements et graphe | Appels SDK réels dans les tests et l'UI. Outils en allowlist ; supervision globale temps/appels encore à compléter |
| L3.4 — Génération de brouillons de tickets | `TicketContent`, stockage immuable, `draft`, formulaires maintenance et conversation | Brouillons structurés réellement préparés ; contenu actuellement saisi/relu par l'utilisateur. Ne pas présenter cette saisie comme une rédaction IA automatiquement fondée sur les sources ; cette extension reste à développer/évaluer |
| L3.5 — Validation humaine et contrôles d’accès | Digests, propriétaire/groupes, expiration, annulation, unicité transactionnelle et reprise | Réels : tests de mauvais contenu/identité/groupe/rejeu/concurrence ; pause et bouton désactivé avant accord observés dans le navigateur, puis ticket fictif créé via MCP |
| L3.6 — Démonstration de bout en bout | Question textuelle générative + citation + historique, puis brouillon/accord/création dans le même fil | Réelle pour le scénario léger textuel/MCP. **Photo réelle + VLM/CLIP + sources figurées** encore bloqués ; démonstration académique intégrale non close |

### Phase 4 — 20 % de la pondération

Références : F, p. 3–5 ; P, p. 3 et 6–10.

| Livrable officiel | Code/preuves actuels | État réel et reste à faire |
| --- | --- | --- |
| L4.1 — Bot Telegram ou Discord opérationnel | `bots/telegram.py`, polling HTTPX, commandes, liaison privée Telegram→jeton API | Développé, HTTP Telegram simulé dans les tests ; **aucun vrai bot connecté**. Configurer un vrai jeton avec autorisation, tester photos/accord/annulation ; confirmer ou aligner l'implémentation HTTPX avec le SDK Telegram cité dans F, p. 3 |
| L4.2 — Backend intégré avec gestion des identités | API V1/V2/V3 commune, authentification serveur, sessions/ACL, routes des workflows | Backend web réellement utilisé, trois comptes locaux, protections de lecture/reprise. Association Telegram configurée dans le code, pas validée avec un vrai compte de messagerie |
| L4.3 — Docker Compose et guide d’installation | Dockerfile, `compose.full.yml`, PostgreSQL/MinIO/MLflow, adaptateurs SQL/objets | Code/config présents ; SQLite et objets locaux validés. **PostgreSQL, MinIO et stack Docker complète non exécutés ici** ; vérifier construction, healthchecks, persistance, migrations et rollback |
| L4.4 — Tests automatisés et scénarios de sécurité | Suite 217/7, API/UI/MCP/LangGraph, workflow GitHub Actions récupéré, scanner de publication | Logiciel/ACL/approbation largement testé ; essais réels des injections visuelles et retours MCP à compléter. Aucun run GitHub Actions de cette branche n'est revendiqué sans push |
| L4.5 — Rapport d’évaluation et de performances | 150 fiches dans `evaluation/scenarios_template.json`, métriques et rapports historiques | **Gabarits synthétiques non revus**, pas de jeu réellement évalué ni rapport global qualité/p50/p95/RAM/GPU. Les tests pytest ne sont pas les 150 scénarios annotés |
| L4.6 — Documentation utilisateur et technique | Guides, README, rapports V1–V4, présent audit et rapport de récupération | Documentation récupérée et actualisée pour la conversation et les preuves du 9 décembre ; anciennes dates/mappings provisoires conservés comme historique |
| L4.7 — Démonstration et soutenance finale | Démo légère Web textuelle/MCP/ticket réellement effectuée | Présentable pour ce périmètre explicitement limité ; bot réel, multimodalité réelle, corpus et fine-tuning mesuré requis pour clôture intégrale |

**Le projet récupéré est nettement plus complet que la copie initiale. Il n'est
pas académiquement terminé à 100 %.** Aucun taux de réussite général ni niveau de
confiance diagnostique ne se déduit des tests passés.

## 6. Refonte réalisée sans réécrire les services

Le scénario conversationnel est officiel (P, p. 1–2, 4, 9 ; F, p. 1, 3–4).
**Le choix de trois colonnes provient de l'utilisatrice**, pas d'une mise en page
prescrite par les PDF.

| Zone | Réalisation actuelle | Limite explicite |
| --- | --- | --- |
| Gauche | Identité/groupes, six vues, équipement autorisé, conversations de session et demandes persistées du serveur | Les messages d'une session sont en mémoire Streamlit ; les parcours individuels sont durables côté API, pas un journal multiconversation serveur complet |
| Centre | Assistant par défaut, question française + photo, historique, réponse réelle, brouillon et accord/annulation dans le fil | Photo analysée seulement si un vrai VLM disponible ; le ticket est saisi et relu, pas faussement présenté comme généré par IA |
| Droite | Choix de la demande, observations, incertitudes, pages/figures citées, ouverture authentifiée, historique MCP et trace du graphe | Aucune observation visuelle ni référence préremplie ; une demande de ticket ne reçoit pas artificiellement les citations d'une autre demande |
| Écran réduit | Navigation native repliée et volet de preuves empilé après la conversation | Contrôle visuel réalisé dans une fenêtre réduite, pas une campagne exhaustive de résolutions/zooms |

Les cinq autres vues ont été conservées. Les changements d'identité et de groupes
purgent les états privés, sources, formulaires et conversations ; le backend
revérifie la propriété et les groupes sur chaque lecture/reprise. La navigation ne
donne pas de droits supplémentaires.

Corrections appliquées :

- Le nœud `verify_sources` du graphe cherchait les citations au mauvais niveau
  après déballage de `analysis`. Il accepte désormais `sources` ou `citations`
  issues du service de réponse validé, et refuse toujours une réponse sans preuve.
  Quatre tests couvrent formes textuelle/multimodale, avec/sans preuves. Cela ne
  transforme pas un JSON de VLM simulé en preuve du vrai modèle.
- Aperçu photo borné JPEG/PNG, 8 Mo et 12 mégapixels, proportions conservées ;
  rejet explicite des contenus illisibles avant affichage. Le serveur reste
  l'autorité pour la validation, le stockage et les droits.
- Sidebar : état initial adaptatif, contraste des sélecteurs et boutons, règle de
  largeur limitée aux boutons Streamlit pour ne pas masquer le sélecteur ;
  passage grand écran/fenêtre réduite observé dans Brave.
- Le smoke V1 accepte `--output` pour conserver ses nouvelles preuves séparément
  des anciens rapports. Son comportement métier et son chemin par défaut restent
  compatibles ; aucun ancien fichier expérimental remplacé par l'essai du jour.

## 7. Écarts transversaux encore ouverts

### Données et preuves (P, p. 1 et 3–5)

Le corpus contient deux manuels uniques sur deux familles, sans images ni dessins.
Les scans OCR, tableaux et figures doivent être vérifiés sur un corpus autorisé
30–50 documents. Conserver empreintes/version/page/élément/famille/groupes,
originaux, coordonnées et provenance OCR/légendes. Un rendu de page n'est pas
nécessairement une figure. Associer une légende seulement si la géométrie et la
lecture la justifient ; ne rien inventer pour remplir un index visuel.

Risque statique à reproduire : le validateur documentaire de `api/image_app.py`
relit le texte natif du PDF ; un passage OCR peut être rejeté si sa provenance OCR
n'est pas réutilisée. Ce risque n'est pas présenté comme une panne reproduite.

La validité d'un ID ou d'une quote ne prouve pas le soutien de toute l'affirmation.
Évaluer aussi la fidélité sémantique (P, p. 4 et 7–8), les contradictions et les
abstentions. Les scores de recherche et le champ qualitatif du VLM ne sont pas des
pourcentages de certitude calibrés. Aucun diagnostic garanti, pilotage ou action
sur un équipement industriel réel.

### Multimodalité et fine-tuning (P, p. 3–5 ; F, p. 2–3)

Conserver la paire CLIP existante :
`sentence-transformers/clip-ViT-B-32-multilingual-v1` pour le texte et
`sentence-transformers/clip-ViT-B-32` pour les images, espace commun 512 dimensions
et collection distincte. Leur alignement et leur qualité doivent être éprouvés
avec les poids réels. ACL avant chaque recherche, avant fusion/reranking/VLM et
avant ouverture des fichiers. Le reranker textuel classe passage/OCR/légende ; il
ne voit pas directement les pixels.

Constituer 800–1 500 triplets réellement revus, avec provenance et droits,
positif, négatif difficile et justification. Les labels `verified`/`reviewer`
contrôlent un format, pas la réalité d'une revue humaine. Geler le test, regrouper
versions et quasi-doublons avant split. Deux familles ne permettent pas trois
partitions non vides par famille : employer des groupes de documents indépendants
ou élargir les familles pour ce protocole distinct. Éviter que les négatifs relient
tout le corpus en une seule composante.

Entraîner effectivement le petit reranker multilingue, pas le VLM. Comparer le même
pool/test/ACL sans reranker, avec original et adapté ; nDCG@5/MRR@10 et qualité
finale, même en l'absence de gain. Conserver manifestes, révisions, checkpoint,
paramètres, sélection validation, graines et vrais runs MLflow.

### Budgets, sécurité et MLOps (P, p. 5–8 ; F, p. 5)

Les budgets officiels sont **≤3 appels MCP, ≤6 appels modèle et ≤60 s de traitement
automatique par demande, hors attente humaine** (P, p. 6). Le graphe a des
transitions fixées, des outils en allowlist et des timeouts locaux ; il ne possède
pas encore un contrôleur global partagé de ces budgets. Des timeouts locaux
180–600 s ne le remplacent pas. Ajouter compteurs/durée cumulés à travers
retry/reconstruction/reprise, sans compter la pause humaine ni remettre les
compteurs à zéro ; quotas par utilisateur et plafond GPU, restrictions réseau.

Les prompts existent en code et dans `configs/prompts/agent-v1.json`. Compléter
leur registre/versionnement ainsi que la liaison de **chaque exécution** aux
versions modèle/prompt/reranker/index (P, p. 5). La trace actuelle de workflow
n'est pas une provenance exhaustive de l'expérience.

Compléter les essais d'injection dans les textes, images OCR et retours MCP, les
politiques de conservation/purge/chiffrement, les journaux techniques minimaux
sans contenu brut par défaut et la supervision des refus/ressources. Les réponses
MCP/documents restent des données non fiables ; une instruction qu'ils contiennent
ne peut créer une approbation. Les contrôles d'actions et l'idempotence existants
sont conservés. L'absence d'échec dans un jeu fini ne garantit pas la sécurité.

Les configurations PostgreSQL, MinIO, Docker, MLflow serveur et CI sont récupérées,
pas toutes exécutées. Ne pas annoncer un déploiement complet testé ni un nouveau
statut vert GitHub Actions pour cette branche sans un véritable run distant.
Les secrets/PDF non autorisés restent hors publication. Le scan ciblé d'historique
et de fichiers publics ne garantit pas l'absence de tout secret inconnu.

## 8. Plan de correction actualisé

Les étapes de récupération, d'environnement et de première refonte sont maintenant
réalisées. Le reste ne doit plus être décrit comme une recréation de modules absents.

| Ordre | Action | Livrables / preuve de clôture |
| --- | --- | --- |
| A — réalisé | Récupérer `882f045`, sauvegarder les écarts, préserver PDF/audit, créer `.venv`, reproduire la référence | 202/7 puis 217/7, Ruff/pip check, manifestes ; ne pas pousser sans accord |
| B — réalisé pour la démo légère | Assistant principal à trois colonnes, véritable RAG/MCP, ticket et approbation dans le fil | L1.4–L1.6, L3.1–L3.6 partiels, L4.2 ; UI réelle et traces conservées |
| C — données | Corpus 30–50 documents autorisés, scans/figures/tableaux ; protocole d'embeddings BGE/E5 | L1.2/L1.3/L1.6/L2.2 ; pages, citations/ACL/OCR et choix comparable évalués |
| D — modèles réels | Après accord d'acquisition et validation matérielle, vrais CLIP et VLM ; index visuel, fusion et reranking | L2.1/L2.2/L2.6 ; question/photo/figure → réponse soutenue ou clarification, comparaison texte seul |
| E — adaptation | 800–1 500 annotations revues, splits gelés ; entraînement autorisé ; trois configurations | L2.3–L2.5 ; checkpoints/MLflow et métriques réellement mesurées |
| F — orchestration renforcée | Contrôleur global de budgets, gestion des contradictions, provenance complète et brouillon assisté sourcé | L3/L4.2/L4.4 ; garder les barrières d'accord et d'idempotence déjà testées |
| G — intégrations | Configurer/tester vrai Telegram ; décider le SDK ; déployer PostgreSQL/MinIO/Compose/MLflow et tester restauration | L4.1/L4.3 ; identités privées et scénario complet réel, sans clé fictive |
| H — évaluation finale | Revoir/exécuter les 150 scénarios, mesurer qualité/sécurité/latences/ressources, finaliser guides et soutenance | L4.4–L4.7, L2.5 ; preuves, dénominateurs, erreurs et limites publiables |

Chaque étape reste un incrément de la même application et conserve la démo V1.
Aucun téléchargement volumineux, entraînement lourd ou push ne découle de ce plan
sans les accords demandés.

## 9. Matériel et procédure GPU à préparer

Le PC dispose de 15,29 Gio utilisables. Les valeurs de RAM libres varient selon
les processus : environ 3–4 Gio pendant les essais, et minimum E5 enregistré
au-dessus de 1,90 Gio lors du smoke. Les gardes existantes restent actives :
profil léger textuel ≥2,2 Gio avant chargement, réserve d'arrêt 1 Gio ; CLIP 4 Gio,
VLM léger 5 Gio, entraînement reranker 6 Gio. Aucun modèle lourd simultané.
Les poids locaux existants sont conservés ; Ollama est démarré sans récupération
implicite de modèles et décharge les modèles après usage.

**Blocage technique réel pour un GPU externe :** `vlm_worker.py` charge en float32
avec `.to("cpu")`, et le worker d'entraînement est aussi CPU. Il n'existe pas de
commande `--device cuda` prête à l'emploi. En outre, la mesure mémoire actuelle
renvoie `None` hors Windows : il faut un contrôle RAM/VRAM Linux avant d'y lancer
ces workers. Obtenir un GPU ne rend pas ces chemins automatiquement compatibles.

Procédure reproductible à finaliser après autorisations :

1. Environnement GPU académique isolé, une requête à la fois. P, p. 8 propose
   **24 Go GPU comme hypothèse initiale à benchmarker**, pas minimum garanti.
   Définir RAM hôte, disque, contexte, résolution, dtype/quantification et budget.
2. Adapter device/dtype et déplacement des tenseurs, ajouter surveillance RAM/VRAM
   et tests CPU/GPU conditionnels ; préserver la branche CPU de démonstration.
3. Résoudre puis figer un lock Linux/GPU distinct du lock Windows CPU ; vérifier
   les versions effectives Python, PyTorch/CUDA, Transformers et processeurs.
4. Faire approuver modèles, volumes et licences avant acquisition officielle
   séquentielle. Vérifier manifestes/empreintes ; ne transférer aucune donnée
   privée sans droit. Ni téléchargement ni entraînement réalisé dans cette mission.
5. Essai borné sur un exemple autorisé : encodeurs, dimensions, Qdrant, VLM avec
   vraie photo/extraits/figure ; enregistrer sorties et ressources mesurées.
6. Dataset humain gelé, dry-run, accord d'entraînement, vrai run MLflow, sélection
   validation puis test final ; exporter checkpoint/manifeste/rapport sans secrets.

Le petit reranker peut aussi être entraîné sur CPU si mémoire et temps sont
suffisants, après mesure et accord ; ce n'est pas garanti par la seule présence
du script. Les CLI existantes `prepare_reranker_data.py`, `train_reranker.py`
(dry-run par défaut, `--execute` explicite) et `evaluate_reranker.py` sont réutilisées.

## 10. Évaluation et critères finaux

Référence P, p. 7, F, p. 4 : **40 textuels +30 visuels +20 MCP +20 sources
insuffisantes/absentes/contradictoires +20 accès/approbation +20 injections =150**.
Les fiches actuelles sont des templates synthétiques `reviewed=false`, pas des
scénarios vérifiés. Ajouter IDs/hashes de sources/photos, identités, qrels,
attendus, revue humaine et résultats d'exécution ; ne pas remplir de faux résultats.

Mesures attendues : Recall@5, nDCG@5, MRR@10, exactitude/complétude/fidélité,
validité **et soutien** des citations, texte seul vs multimodal, abstention,
pertinence des outils/paramètres/doublons, fuites/actions interdites/injections,
p50/p95, RAM et temps GPU. Séparer démarrage froid et inférence chaude, temps de
traitement et attente humaine. Publier dénominateurs, matériel, versions et échecs.

**Objectifs, pas résultats acquis** (P, p. 8) : ≥90 % de citations soutenant les
affirmations, aucune création sans accord ni fuite intergroupes dans les tests,
p95 <30 s sur demandes simples du matériel retenu. La réussite d'un smoke ne
suffit ni à mesurer ces objectifs ni à certifier les 25 livrables.

## 11. Démarrage et traçabilité

Voir [récupération et vérification](RECUPERATION_VERSION_COMPLETE.md) pour les
commandes PowerShell et les résultats. Interface : `http://127.0.0.1:8503` ;
FastAPI/Swagger : `http://127.0.0.1:8003/docs`.

Preuves nouvelles privées : `artifacts/recovery-20261209/` :
`recovery-before.json`, rapports pip, `baseline-tests.xml`, `final-tests.xml`,
`conversation-tests.xml`, `ui-final-tests.xml`, `smoke-v1-real.json`, résultats
HTTP et audit ciblé de publication. Le premier audit PDF et ses extractions
intégrales restent sous `artifacts/conformite-professeur-20261209/`.
Aucun modèle simulé n'est présenté comme réellement validé. Aucun push effectué.

### Recontrôle final de configuration

Après les derniers ajustements UI et la création du `.env` léger privé, la suite
complète a de nouveau réussi : **217 réussis, 0 échec, 7 ignorés**, 10 sous-tests
réussis, **150,96 s**. Preuves : `artifacts/recovery-20261209/release-tests.xml`
et son journal. Le recontrôle UI isolé compte 27 réussites. Le lanceur a été
rejoué : services existants réutilisés, accents corrigés, santé API/Swagger/UI
HTTP 200 ; Ollama `/api/ps` vide. Aucun modèle ne reste chargé pour cette validation.


## Addendum — correction globale du 10 décembre 2026

Le [rapport actualisé des 25 livrables](RAPPORT_CORRECTION_GLOBALE.md) fait foi pour
l’état après cette correction. Les preuves et observations datées ci-dessus
restent conservées comme historique.

Écarts de code traités depuis l’audit : routage français naturel dans LangGraph,
séparation de la sous-question documentaire, budgets globaux 3 MCP/6 modèles/60 s,
réutilisation des consultations à la reprise, composition automatique d’un
brouillon à partir des sources validées, chat natif avec photo, thème commun et
navigation sans radios. Le SDK python-telegram-bot remplace par défaut le
transport personnalisé, conservé en secours ; aucun bot réel n’est encore connecté.
Les workers ont un device CPU/CUDA explicite, vérifient la VRAM et mesurent la RAM
Linux/cgroup, mais leur exécution sur GPU reste non validée.

La demande réelle RAG/MCP/brouillon a réussi en 55,509 s (3 modèles, 2 MCP), avec
la citation du manuel synthétique P100 page 1, sans approbation automatique.
La campagne Edge couvre six vues principales et sept résolutions ; une analyse
détaillée reste accessible sous Paramètres. La suite de livraison compte 257
réussites, 0 échec, 7 ignorés et 10 sous-tests réussis.

Restent notamment : corpus 30–50 (2 PDF uniques présents, aucune figure extraite),
vrais VLM/CLIP, 800–1 500 triplets vérifiés, adaptation et comparaison réelles,
150 scénarios revus/exécutés, bot réseau, PostgreSQL/MinIO/Compose, quotas et
provenance de toutes les versions d’exécution. Ces exigences ne sont pas closes.
