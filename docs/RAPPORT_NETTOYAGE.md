# Nettoyage et organisation de MaintiDoc

Intervention commencée le 2 décembre et finalisée le 3 décembre 2026.
Le projet existant est conservé : aucun module fonctionnel ni test officiel supprimé,
aucune modification du design de l’interface, aucun poids téléchargé ou désinstallé.

## Suppressions vérifiées

**159 fichiers supprimés**, représentant **2 053 842 octets de contenu logique**
(1,96 Mio). La liste exacte de chaque chemin, taille et justification est dans
[le manifeste des suppressions](checks/cleanup-deleted-20261202.json).

| Nature | Fichiers | Justification |
| --- | ---: | --- |
| Caches Python, pytest et Ruff | 132 | Régénérables ; `.venv` exclu de la suppression |
| Copies de captures UI | 15 | Empreintes SHA-256 identiques aux captures conservées dans `docs/screenshots/uiux/` |
| Script et captures de diagnostic | 3 | `artifacts/debug_sidebar.py`, `sidebar-small.png`, `uiux-debug.png` : aucune référence utile détectée |
| Traces de diagnostic navigateur échoué | 5 | Remplacées par la preuve finale ; journaux de tests et preuves expérimentales conservés |
| Message de commit temporaire | 1 | Fichier de message ancien, sans référence |
| Anciens journaux vides | 3 | Aucun contenu, aucune référence ni processus actif associé |

Dix-neuf répertoires de cache devenus vides ont aussi été retirés. Les suppressions
ont été effectuées fichier par fichier avec des chemins absolus vérifiés dans le
workspace, sans `git clean`, sans suppression récursive globale et sans toucher
aux répertoires protégés.

La variation d’espace libre du volume C: mesurée pendant l’opération était
**−251 486 208 octets**. Elle inclut les écritures simultanées de Windows et
d’autres applications : elle ne mesure pas le gain physique propre au nettoyage.
Le volume logique des fichiers réellement supprimés est donné séparément ci-dessus ;
aucun gain NTFS isolé n’est revendiqué.

## Classement et conservation

L’inventaire initial porte sur **56 897 fichiers**, dont **55 114 dans `.venv`**.
Le classement initial distingue 295 fichiers à conserver, 56 425 fichiers locaux
hors publication, 159 fichiers à supprimer et 18 documents à regrouper sans les
supprimer. Le classement exhaustif et les références restent localement sous
`artifacts/cleanup-inventory-20261202.zip` (entrée `cleanup-classification.json`)
pour ne pas publier l’inventaire privé. Les quatre inventaires intermédiaires
créés pendant l’audit ont été regroupés sans perte : 23 765 638 octets deviennent
une archive de 1 285 727 octets. Chaque entrée a été relue et comparée par SHA-256
avant retrait de sa copie non compressée. Cette réduction de 22 479 911 octets
concerne les fichiers temporaires créés pendant l’intervention, pas un gain
supplémentaire sur l’état initial du projet.

À conserver : sources, tests, configurations publiques, dépendances, scripts de
lancement et d’évaluation, corpus de démonstration, livrables et preuves.
À conserver localement hors Git : `.venv`, `.env`, identifiants de démonstration,
modèles, fichiers privés, bases, index Qdrant, journaux et artefacts expérimentaux.
Les `.gitkeep` utiles au suivi des répertoires sont conservés.

## Comptage final observé

Inventaire au point de contrôle après nettoyage, avant le commit final :

| Périmètre | Avant | Après |
| --- | ---: | ---: |
| Workspace entier, internes Git inclus | 56 897 | 56 299 |
| Workspace hors métadonnées Git | 56 419 | 55 786 |
| Environnement `.venv` | 55 114 | 55 114 |
| Fichiers de modèles sous `models/` | 66 | 66 |
| PDF de démonstration et manifeste | 3 | 3 |
| Dépôt distinct `PROJET ia generative/` | 35 | 35 |

Aucun fichier protégé manquant, aucune erreur d’inventaire. Les journaux de
contrôle, archives et nouvelles synthèses expliquent que la différence du total
ne soit pas le seul nombre de suppressions. Les objets internes Git évolueront
encore lors du commit ; le comptage hors métadonnées Git est le plus comparable.
Le volume logique hors métadonnées Git est passé de 4 619 051 811 à 4 606 622 795
octets au point de mesure, soit une réduction nette mesurée de **12 429 016 octets**
(environ **11,85 Mio**), nouveaux rapports et archives compris. Ce n’est pas une
mesure isolée des clusters physiques NTFS libérés.

- [Synthèse des comptages et protections](checks/cleanup-summary-20261203.json).
- [Classement des 334 fichiers publics](checks/cleanup-public-files-20261203.csv).
- [Liste exacte des 514 copies de travail regroupées](checks/cleanup-archived-files-20261203.json).
- [Arborescence finale complète du dépôt public](ARBORESCENCE_FINALE.md).

Les données de démonstration, les originaux, les index et les tickets existants
n’ont pas été supprimés. Les preuves d’échecs de modèles, d’entraînement ou de
tests n’ont pas été assimilées à des traces de débogage UI.

Quinze anciens dossiers de fixtures pytest contenaient **510 fichiers temporaires**
générés par les tests (bases SQLite, faux caches, PDF de test). Ils ont été regroupés
sans perte dans `artifacts/cleanup-test-fixtures-20261203.zip` : 12 603 876 octets
de copies de travail deviennent une archive de 528 786 octets. Chaque fichier a
été relu depuis l’archive et vérifié par SHA-256 avant retrait des anciens dossiers.
Les sources des tests, leurs logs et leurs XML restent en place. Aucun dossier de
preuves visuelles ou de résultats de modèles n’est concerné.
Voir [les racines et tailles](checks/cleanup-test-fixtures-20261203.json) ; la liste
exacte des fichiers regroupés se trouve aussi dans le `MANIFEST.json` de l’archive.

## Dépôt imbriqué protégé

`PROJET ia generative/` contient un dépôt Git indépendant, sans modification ni
fichier non suivi lors du contrôle. Son seul fichier suivi est `.gitattributes`,
avec `* text=auto`, et son commit est `db1e30f` (`Initial commit`). Le dépôt
principal ne possède pas ce fichier à la racine. Son distant est
`SALMA-R/PROJET-ia-generative`, différent de `SALMA-R/MaintiDoc`.

Il ne s’agit donc pas d’une copie complète de MaintiDoc démontrée comme redondante.
Son fichier et son historique sont distincts : **aucune suppression effectuée**.
Le dossier reste explicitement exclu de Git et de Docker. Une éventuelle décision
d’archivage doit d’abord préserver son historique et son fichier propre ; aucune
suppression de ce dépôt n’est proposée dans ce nettoyage.

## Documentation consolidée

- [Sommaire principal](README.md) : guides actuels, livrables et historique séparés.
- [Architecture](ARCHITECTURE.md) : contenu de l’architecture complète regroupé,
  avec cadrage initial conservé en annexe. L’ancien nom reste un lien compatible.
- [Installation Windows](INSTALLATION_WINDOWS.md) : nom existant conservé,
  lancement local sans Docker mis en avant, alternative serveur séparée.
- [Tests](RAPPORT_TESTS.md) : résultats actuels et historique de référence distingués.
- README racine : liens principaux, capture réelle et commandes vérifiées.

Tous les rapports V1 à V4, audits, preuves sous `checks/`, plans et livrables
académiques sont conservés. Aucun accord de suppression d’ancien rapport n’a été
présumé. Les noms `INSTALLATION_WINDOWS.md` et `LIMITES_SECURITE.md` sont réutilisés
au lieu de créer des guides équivalents supplémentaires.

## Dépendances et publication

Les inclusions des profils ont été regroupées : application → phase 4 et reranker ;
reranker → phase 2. SQLAlchemy est déclaré explicitement pour la phase 3.
`python-telegram-bot` est retiré du profil actif, le bot utilisant HTTPX directement.
Les options d’entraînement et les instantanés de versions historiques sont conservés
et expliqués dans [requirements/README.md](../requirements/README.md).
Aucune bibliothèque locale n’a été installée ou désinstallée.

Les versions installées satisfont les **29 vérifications** des profils actifs et
du paquet, sans téléchargement : [preuve](checks/cleanup-dependencies-20261202.json).
`.gitignore` protège aussi les caches supplémentaires, sauvegardes d’éditeur,
poids de modèles et journaux de bases. Les exclusions préexistantes des données
privées, identifiants, modèles et du dépôt imbriqué sont conservées.

## Vérifications et bilan final

La suite finale du 3 décembre a donné **202 réussites, 0 échec et 7 tests ignorés**,
plus 10 sous-tests réussis, en **112,58 s**, code 0. Le contrôle intermédiaire
du 2 décembre avait aussi donné 202 réussites en 60,19 s. Ruff check, Ruff format et
pip check sont conformes. Les tests d’approbation utilisent un transport MCP réel
et des bases SQLite de test, sans modifier les tickets de démonstration.
[Synthèse des tests](checks/cleanup-tests-20261203.json).

Les résultats de la reprise du 3 décembre, le comptage final et les contrôles de
publication sont détaillés dans la synthèse associée et le rapport de tests.
Le premier essai RAG de reprise n’avait pas été lancé : l’approbation automatique
avait échoué sur une limite d’utilisation. Il n’est pas compté comme un test exécuté.

Le 3 décembre, le scénario `smoke_v1.py` a ensuite **réussi réellement** : E5-small,
Qdrant local et Qwen2.5:1.5b via Ollama, sans téléchargement. La réponse sur la
pompe P-100 indique 4 bars, avec citation du manuel synthétique en page 1.
Les contrôles d’accès et le cas sans information documentée ont passé ; ce dernier
retourne `unverified` et aucune source. La RAM mesurée avant le scénario était de
5,43 Gio ; les modèles ont été chargés successivement par les adaptateurs existants.
Voir [la preuve RAG](checks/cleanup-rag-20261203.json) et
[son statut d’exécution](checks/cleanup-rag-status-20261203.json).
Les six pages, le PDF autorisé et le changement de compte ont aussi passé le
contrôle avec l’API réelle, code 0 : [preuve](checks/cleanup-ui-20261203.json).
Les deux historiques MCP répondent en HTTP 200 et les tickets existants sont
conservés : [état réel des services](checks/cleanup-runtime-20261203.json).

Une erreur de calcul PowerShell sur la collection des tailles avait laissé le
total vide dans le manifeste initial ; la somme a été recalculée à partir des
entrées conservées. Une erreur d’affichage CP1252 de la collecte pytest a été
corrigée en UTF-8. Ces erreurs d’outillage n’ont modifié ni l’application ni les tests.

Pour lancer l’application :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

Interface : <http://127.0.0.1:8503> ; API : <http://127.0.0.1:8003/docs>.
Le lanceur contrôle la mémoire et réutilise les ports actifs. Docker n’est pas lancé.

Commit demandé : `Nettoyage final et organisation du projet MaintiDoc`.
**Aucun push autorisé ou effectué par cette intervention.**

## Contrôle Git avant commit

Le contrôle du 3 décembre a inspecté 355 blobs de l’historique accessible et de
l’index, pour 334 fichiers suivis : **aucune anomalie détectée**. Il recherche les
jetons connus et des formats de clés ; il ne garantit pas l’absence de tout secret
inconnu. Les fichiers privés sont ignorés et aucun poids volumineux ni dépôt
imbriqué n’est indexé. [Rapport du contrôle](checks/publication-audit-20261203.json).
Le commit reste local ; aucun push n’est exécuté. Les anciens rapports académiques
restent conservés et leur suppression éventuelle demanderait un accord distinct.
