# Validation V4 — application, bot et infrastructure

Date : **23 novembre 2026**.

| Composant | État effectivement observé |
| --- | --- |
| API complète 8003 | Démarrée, `/maintenance/health` HTTP 200 |
| Streamlit 8503 | Démarré, `/_stcore/health` HTTP 200 |
| Tableau de bord à cinq onglets | Rendu AppTest exécuté, HTTP simulé dans ce test |
| Communication API/LangGraph/MCP/SQL | Parcours HTTP réel et tests interprocessus réussis |
| RAG V1 réel pendant cette reprise | Non exécuté ; preuve historique conservée |
| VLM/CLIP/reranker réels | Non exécutés, modèles absents/non autorisés |
| Telegram | Adaptateur et commandes testés avec HTTP simulé ; aucun bot contacté |
| Catalogue SQL et objets locaux | Écriture/lecture/intégrité/ACL testées |
| PostgreSQL et MinIO réels | Non validés, tests ignorés faute de services configurés |
| Docker Compose complet | Configuration validée (`config --quiet`, code 0), images non construites |
| MLflow | Client SQLite validé antérieurement ; serveur conteneur non testé |
| Évaluation 150 scénarios | 150 fiches synthétiques non relues préparées, pas de métriques IA |
| GitHub | Fichiers/guide préparés, aucun dépôt distant ni publication |

## Tests

**181 tests réussis, 0 échec, 0 erreur, 7 ignorés ; 10 sous-tests réussis.**
Sept tests ignorés : Qdrant distant, BGE-M3, Ollama, CLIP, VLM, PostgreSQL, MinIO.
Ruff, formatage et `pip check` réussis. Les tests passent aussi pour V1/V2 ;
cela ne constitue pas une nouvelle inférence des modèles.

Contrôle statique final : 116 fichiers Python analysés, aucun lien Markdown local
manquant, 30 fichiers protégés V1 inchangés et aucune version antérieure modifiée.
Le contrôle des jetons de démonstration connus ne détecte aucune fuite dans les
fichiers publiables ; ce contrôle ciblé n'est pas un audit général de secrets.
Un workflow GitHub Actions Windows est préparé sous `.github/workflows/tests.yml`,
sans avoir été exécuté sur GitHub.

Preuves : [synthèse finale](checks/application-final-20261123.json),
[services observés](checks/application-services-final-20261123.json),
JUnit et log sous `artifacts/tests-release-20261123.*`.

Les premiers essais ont trouvé les erreurs MCP décrites dans V3, un chemin AppTest
relatif à corriger et un délai de rendu de 3 secondes trop court. Délai de test
porté à 20 secondes, sans modifier le comportement de l'application. Le premier
démarrage Streamlit attendait une adresse e-mail : ajout de `--server.headless true`,
désactivation des statistiques et vérification HTTP dans le lanceur. Les journaux
initiaux sont conservés ; les essais échoués ne sont pas présentés comme réussis.

`smoke_v1.py` et `ingest_local.py` acceptent désormais `--api`, avec leur adresse
V1 par défaut conservée. L'aide du smoke est traitée avant toute garde/charge IA.

## Dépendances réellement ajoutées

MCP 2.3.0, mcp-types 2.3.0, Psycopg/psycopg-binary 3.3.9, MinIO 7.2.20,
PyJWT 2.15.1, pywin32 312, sse-starlette 3.7.0, argon2-cffi 25.1.0,
argon2-cffi-bindings 26.2.0, pycryptodome 4.5.0. Onze paquets ajoutés.
LangGraph 1.2.22 et SQLAlchemy 2.1.9 étaient présents.
Installation contrainte par le gel des paquets antérieurs ; aucun modèle téléchargé.

## Ressources et état final

RAM initiale : 1,91 Gio libres ; une mesure avant services a relevé 2,67 Gio ;
après démarrage des interfaces : environ **2,19 Gio**. Disque : environ 361,96 Gio
libres. Instantanés, pas mesures de pic. Aucun processus consommateur fermé.
Le moteur Docker, Qdrant, Ollama et MinIO étaient inaccessibles lors du contrôle.
Un seul écouteur par port 8003 et 8503 ; les applications existantes sont réutilisées.

Ne pas démarrer les modèles ou toute la pile Docker dans cet état. La marge est
inférieure au seuil léger V1 de 2,2 Gio, avant même démarrage de Docker/WSL.
Consulter [les commandes Windows](INSTALLATION_WINDOWS.md) et
[la démonstration](DEMONSTRATION_COMPLETE.md).

## Blocages de clôture intégrale

Accord de téléchargement CLIP/SmolVLM/reranker, RAM adaptée ; corpus illustré
autorisé ; 800–1 500 triplets vérifiés et tests indépendants ; entraînement autorisé
sur ressources adaptées ; identifiants et essai Telegram ; services PostgreSQL/MinIO
et conteneurs réellement exécutés ; revue des 150 scénarios et mesures réelles ;
consignes originales du professeur. La V4 n'est pas déclarée validée en production.
