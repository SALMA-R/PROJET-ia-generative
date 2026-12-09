# Récupération de la version complète et refonte conversationnelle

Date : 9 décembre 2026. Travail limité au workspace **MaintiDoc**.
Branche locale : `refonte-conformite-professeur`. **Aucun push effectué.**

## Récupération et conservation

Le dépôt officiel est `https://github.com/SALMA-R/PROJET-ia-generative.git`.
`origin/main` a été récupéré au commit
`882f0456d72a0a402aec54cdb9330fee054dab0e`, sans checkout destructif.
La sauvegarde locale `d3b68c6` et la branche
`sauvegarde-locale-avant-recuperation-20261209` conservent l'audit et le code initial.
La fusion `5b79665` conserve les deux historiques.

La comparaison comptait 134 fichiers ajoutés/modifiés par rapport à la copie
incomplète ; 22 fichiers locaux remplacés ont été copiés avant fusion sous
`artifacts/recovery-20261209/before/`. La version restaurée correspondait au distant,
avec le rapport d'audit local en plus. Les deux PDF officiels, le corpus, les
modèles et les données privées sont préservés. L'ancien dossier n'a pas été modifié.
L'audit initial est conservé dans Git et dans `audit-initial-conserve.md` sous les
artefacts privés ; [l'audit actuel des 25 livrables](AUDIT_CONFORMITE_PROFESSEUR.md)
reflète la version complète et les références exactes aux pages des deux PDF.

## Modules réellement récupérés

| Ensemble | Fichiers principaux | Validation actuelle |
| --- | --- | --- |
| Orchestration | `agents/workflow.py`, `core/application.py` | Vrai LangGraph, interruption/reprise et état métier SQL ; tests et navigateur |
| MCP | `mcp_server/client.py`, `server.py` | SDK réel, processus STDIO, historique/tickets/création et autorisations serveur |
| Maintenance | `storage/maintenance.py` | SQLite transactionnel, accord exact/utilisateur, expiration, annulation et idempotence |
| Catalogue et fichiers | `storage/catalog.py`, `objects.py` | Métadonnées SQL et objets privés réels ; adaptateurs PostgreSQL/MinIO non rejoués |
| API intégrée | `api/full_app.py` | Routes V1/V2 conservées, identité, équipement, workflows, décisions et santé |
| Telegram | `bots/telegram.py` | Adaptateur HTTPX/commandes récupérés ; HTTP simulé dans les tests, aucun bot réellement contacté |
| Interface | `ui/application.py`, `pages.py`, client/composants/styles | Six vues conservées ; assistant principal refondu |
| Infrastructure/qualité | Dockerfile, Compose complet, workflow CI, tests V3/V4 et rapports | Sources/configurations conservées ; pas de nouveau déploiement Docker ou run GitHub Actions revendiqué |

## Environnement restauré

Un `.venv` isolé Python **3.13.15**, `include-system-site-packages=false`, a été
créé. Les validations utilisent son interpréteur, pas les paquets globaux.
Dépendances installées avec les contraintes existantes : Qdrant-client 1.20.0,
LangChain 1.5.0, LangGraph 1.2.22, MCP 2.3.0, FastAPI 0.163.1, Streamlit 1.67.0,
PyTorch 2.15.0+cpu, pytest 9.2.0, Ruff 0.17.5 et les dépendances SQL/objets/MLflow.
Aucun poids IA nouveau n'a été téléchargé.

Modèles textuels conservés : BGE-M3 et E5-small sur disque. Ollama a confirmé
`qwen2.5:1.5b`, `qwen2.5:3b`, `qwen3-embedding:0.6b`. Seuls E5-small et Qwen1.5b
ont été utilisés pour le RAG léger, successivement. CLIP, VLM et reranker restent
désactivés. Leur présence dans le code n'est pas une validation réelle.

## Refonte réalisée

- Assistant IA comme vue principale ; navigation, équipement autorisé et
  conversations à gauche, question/photo et dialogue au centre, preuves à droite.
- Sources PDF, pages/figures si réellement disponibles, observations et incertitudes
  distinctes, historique MCP et trace du workflow ; changement de demande sélectionnable.
- Brouillon dans la conversation, contenu exact prévisualisé, case d'accord
  explicite, boutons approuver/annuler ; aucun appel de création avant l'accord.
- Les conversations de session sont privées et purgées au changement d'identité.
  Les parcours individuels sont conservés côté API et peuvent être rouverts.
  Ne pas confondre cette persistance avec un stockage serveur complet des conversations.
- Aperçu JPEG/PNG borné ; photo illisible refusée. Si le VLM manque, aucun faux
  diagnostic n'apparaît et la soumission photographique est bloquée dans l'UI.
- Navigation adaptative, contraste et largeur des boutons corrigés après inspection
  réelle : une règle trop générale masquait la valeur du sélecteur d'équipement.
- Le contrôle LangGraph des citations multimodales lit désormais `citations` au
  bon niveau après déballage de `analysis`, tout en refusant l'absence de preuve.
- `smoke_v1.py --output` permet de conserver les preuves historiques intactes.
- Encodage UTF-8 explicite dans `start_application.ps1` : accents des sorties
  Python correctement transmis sous Windows PowerShell, sans modifier les services.

Le titre et la description d'un ticket sont saisis/revus par l'utilisateur. Cette
préparation structurée n'est pas présentée comme une rédaction IA autonome.

## Résultats réellement observés

| Contrôle | Résultat |
| --- | --- |
| Référence récupérée avant refonte | **202 réussis, 0 échec, 7 ignorés**, 10 sous-tests réussis, 112,43 s |
| Suite complète après modifications | **217 réussis, 0 échec, 7 ignorés**, 10 sous-tests réussis, 163,40 s |
| Nouveaux tests seuls | 15 réussis : 4 cas de preuve dans le graphe, 11 cas UI/aperçu |
| UI après derniers ajustements | 27 réussis, 106,81 s ; HTTP simulé dans AppTest |
| Ruff check / format check / pip check | Réussis dans le `.venv` |
| Smoke RAG réel | Réussi, deux PDF indexés dans Qdrant local ; pas de simulation de l'encodeur ou du générateur |
| Citations | Réponse de pression P100 : 4 bars, `DEMO_pompe_P100.pdf`, page 1 ; quote présente dans le PDF, fichier téléchargé identique |
| Droits et absence d'information | Documents filtrés ; PDF compresseur refusé au compte pompes ; aucun contenu interne interdit divulgué ; source insuffisante → no_source/unverified, sans citation |
| Parcours UI réel | Question → LangGraph → RAG génératif → MCP historique → réponse sourcée ; puis brouillon, pause, accord et ticket fictif créé dans le fil |
| Approbation/idempotence | Bouton désactivé avant consentement ; un ticket fictif créé après accord de test ; répétition de décision renvoie le même ticket sans doublon |
| Annulation et identités | Annulation sans nouveau ticket ; lecture du workflow d'un autre propriétaire et document d'un autre groupe refusées ; trois comptes contrôlés par HTTP |
| Photo sans VLM | Upload/lecture privée/ACL réels, faux JPEG refusé HTTP 400 ; analyse désactivée → réponse structurée unverified, aucune citation et aucune inférence |
| Secret/publication | Scan ciblé de 374 blobs d'historique/index et fichiers publics : aucune anomalie détectée ; aucun push |

Un premier contrôle HTTP local attendait à tort un HTTP 503 pour un VLM désactivé.
Le contrat existant de `ImageAnalysisService` renvoie **HTTP 200 avec statut
`unverified`, mode `disabled`, incertitude `model_unavailable` et aucune citation**.
Le contrôle a été rectifié pour vérifier ce contrat, sans changer le backend ni
masquer une erreur dans les tests officiels. HTTP 200 ne signifie pas que le VLM
fonctionne.

Les tests ignorés demeurent ignorés : Qdrant serveur, BGE-M3, Ollama, CLIP, VLM,
PostgreSQL et MinIO. Le smoke Ollama séparé est une preuve distincte, pas une
requalification des skips. Les tests unitaires IA utilisent des doubles explicités.

Le navigateur intégré étant indisponible, Brave a été contrôlé par automatisation
Windows native. Les six vues, le résultat RAG/MCP, le téléchargement PDF et
l'approbation ont été observés. Fenêtre 1440 × 900 et fenêtre réduite d'environ
730 × 715 vérifiées ; les captures ont été vues par l'outil, pas exportées dans le
dépôt pour éviter d'inclure l'environnement du navigateur. Aucune campagne
exhaustive de résolutions/zooms n'est revendiquée.

## Ressources et limites

RAM utilisable : environ 15,29 Gio ; valeurs disponibles variables durant la
mission. Le minimum enregistré par E5 pendant le smoke est supérieur à **1,90 Gio**.
Garde initiale légère 2,2 Gio et arrêt à 1 Gio conservés, petits lots/CPU et
chargement successif. Aucun processus personnel n'a été fermé.

Docker Desktop n'était pas démarré ; Qdrant **local réel** est utilisé sans Docker.
Ollama, FastAPI et Streamlit sont démarrés. Un seul écouteur par port applicatif ;
les processus lanceurs Python et leurs enfants ne sont pas des doublons de services.
Les index de payload Qdrant local n'accélèrent pas la recherche comme sur le
serveur ; le filtrage reste appliqué et testé.

À terminer académiquement : corpus autorisé 30–50 documents, OCR réel/figures,
évaluation E5/BGE-M3, vrais CLIP/VLM, 800–1 500 triplets revus, fine-tuning effectif
et métriques comparatives, budgets globaux 3 MCP/6 modèle/60 s, vrai Telegram,
PostgreSQL/MinIO/Compose et 150 scénarios revus/évalués.
Les workers VLM/entraînement sont actuellement CPU ; avant GPU externe, ajouter
sélection device/dtype et contrôle RAM/VRAM Linux, geler les compatibilités puis
benchmarker. Le GPU 24 Go de P, p. 8 est une hypothèse, pas une garantie.
Voir le [plan actualisé](AUDIT_CONFORMITE_PROFESSEUR.md#9-matériel-et-procédure-gpu-à-préparer).

## Commandes PowerShell reproductibles

Depuis le workspace MaintiDoc, environnement existant conservé :

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m maintidoc.core.profile light
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

Le lanceur réutilise les ports actifs et ne télécharge aucun modèle. Les comptes
locaux sont proposés dans Connexion ; les vrais jetons privés ne sont jamais à
copier dans Git ou dans ce rapport.

- Interface : **http://127.0.0.1:8503**
- API / Swagger : **http://127.0.0.1:8003/docs**
- Santé : **http://127.0.0.1:8003/maintenance/health**

Ollama, uniquement s'il n'est pas déjà actif, dans un terminal séparé :

```powershell
$env:OLLAMA_NUM_PARALLEL='1'
$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:OLLAMA_KEEP_ALIVE='0'
ollama serve
```

Contrôles sans chargement de poids :

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m pip check
```

RAG réel **seulement après vérification RAM et présence des modèles** :

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py `
  --api http://127.0.0.1:8003 `
  --output artifacts\smoke-v1-verification.json
```

Question de démonstration : **Quelle est la pression nominale de la pompe P-100 ?**
Sélectionner DEMO-P100 et cocher l'historique MCP pour le scénario intégré. Sans
VLM réel, ne pas présenter une photo comme analysée. Pour le ticket, saisir le
contenu exact dans l'expander de conversation, relire puis approuver ou annuler.

## Traçabilité et fichiers modifiés

Les nouvelles preuves sont privées sous `artifacts/recovery-20261209/` : rapports
pip, JUnit/logs, smoke réel, `live-validation.json`, audit de publication et
manifestes de récupération. Elles ne contiennent pas les jetons d'authentification.

Fichiers fonctionnels modifiés : `ui/application.py`, `ui/pages.py`,
`ui/assets/theme.css`, nouveau `ui/conversation.py`, contrôle de citations dans
`agents/workflow.py`, option de sortie de `scripts/smoke_v1.py` et encodage
de `scripts/start_application.ps1`.
Tests ajoutés : `tests/phase3/test_multimodal_evidence.py`,
`tests/phase4/test_conversation.py`. Documentation actualisée, anciens rapports
conservés. `.env`, `.venv`, modèles, bases, uploads, credentials et PDF officiels
restent exclus de Git. Le scan ciblé ne garantit pas l'absence de tout secret inconnu.

Aucune publication GitHub n'est autorisée par cette mission. La branche principale
distante n'a pas été modifiée et les modifications de refonte restent locales.
### Recontrôle final de configuration

Après les derniers ajustements UI et la création du `.env` léger privé, la suite
complète a de nouveau réussi : **217 réussis, 0 échec, 7 ignorés**, 10 sous-tests
réussis, **150,96 s**. Preuves : `artifacts/recovery-20261209/release-tests.xml`
et son journal. Le recontrôle UI isolé compte 27 réussites. Le lanceur a été
rejoué : services existants réutilisés, accents corrigés, santé API/Swagger/UI
HTTP 200 ; Ollama `/api/ps` vide. Aucun modèle ne reste chargé pour cette validation.
