# Rapport du corpus documentaire MaintiDoc

Date : 10 décembre 2026. Workspace : MaintiDoc. Branche :
`refonte-conformite-professeur`. Aucun push, aucun entraînement et aucun
téléchargement de modèle dans cette mission.

## 1. Références et périmètre

Les deux PDF officiels ont été relus intégralement (10 et 5 pages).

- **P** : `data/professor/Projet IA Générative Multi Modale V2.pdf`,
  pages physiques 1–2 : 30–50 documents autorisés, deux familles, documents
  synthétiques ou réutilisés avec autorisation.
- **P, p. 3–4** : texte, tableaux, pages, figures, OCR si nécessaire ; identifiant,
  version, page, élément, équipement et droits ; citations vérifiables.
- **P, p. 4** : 800–1 500 exemples vérifiés, séparation des données et comparaison
  du reranker ; avoir des PDF ne valide pas ces exigences.
- **F** : `data/professor/Feuille de route du projet IA Générative Multi Modale et Agentique.pdf`,
  p. 2 : corpus, ingestion, indexation et critère de réponse sourcée ;
  p. 2–4 : les 25 livrables ; p. 5 : contraintes transversales.

Les PDF du professeur restent des références de cadrage et ne sont jamais
inclus dans le corpus industriel ni envoyés au modèle.

## 2. Constitution et provenance

Au départ : **deux PDF synthétiques uniques**, plus leurs copies d'importation.
Les deux fichiers originaux sont conservés octet pour octet.

Ajout : **38 PDF pédagogiques distincts**, générés à partir de
`configs/corpus_synthetique.json` avec ReportLab. Le manifeste local
`data/corpus/manifest.json` relie chaque PDF à son empreinte SHA-256.

Les documents concernent les équipements **fictifs** DEMO-P100 et DEMO-C200 :
fiches de repères, suivi du filtre, préparation documentaire de consignation,
observations, relevés, schémas simplifiés, panneaux, historiques fictifs,
dictionnaires de données, modèles de brouillons et cas de clarification.
Ce sont des fiches courtes de démonstration, pas 40 manuels constructeur
indépendants. Les flux documentaires sont des illustrations, pas des schémas
de montage certifiés. Le contenu n'est **pas validé par un expert industriel**.

Les valeurs historiques 4 bars/P100, 200 heures/filtre P100 et 7 bars/C200,
ainsi que le code fictif COBALT-742, ne sont pas remplacés. Aucune tolérance,
température admissible ou procédure réelle non fournie n'est inventée.
Les nouveaux repères et événements sont explicitement fictifs.
Un test vérifie la présence des faits sources dans les PDF générés et
l'existence des références internes ; cela ne constitue pas une expertise.

**Photographies : limitation non résolue.** Deux fichiers réutilisables ont été
identifiés sur Wikimedia Commons : pompe monobloc sous CC BY-SA 4.0 et
compresseur sous CC0. Les requêtes de téléchargement ont reçu HTTP 403
(politique d'accès automatisé). Aucun contournement n'a été effectué.
Aucune de ces photographies n'est présente sur disque ni comptée comme intégrée.
Les deux guides photo expliquent cette absence ; les deux PNG de panneaux sont
des **dessins synthétiques**, jamais des photographies.

Références envisagées, non intégrées :
[Pompe](https://commons.wikimedia.org/wiki/File:Centrifugal_monoblock_pump.jpg),
[compresseur](https://commons.wikimedia.org/wiki/File:Compressorstation.jpg).
L'ajout ultérieur de vraies photos autorisées demeure nécessaire pour un corpus
multimodal représentatif.

## 3. Statistiques calculées

| Famille | PDF uniques | Pages | Tableaux extraits | Figures extraites | Passages indexés |
|---|---:|---:|---:|---:|---:|
| pompes | 20 | 40 | 19 | 19 | 75 |
| compresseurs | 20 | 39 | 19 | 19 | 69 |
| **Total** | **40** | **79** | **38** | **38** | **144** |

Autres mesures : **76 candidats visuels** (38 tableaux et 38 figures), **38 associations de légendes**, **0 photographie acquise**, **0 vecteur CLIP**, **0 document expertisé** et **0 exemple de fine-tuning vérifié**.

Les 76 objets visuels ne sont pas 76 figures : les régions déclarées des PDF
créés permettent de distinguer les 38 tableaux des 38 figures. L'extracteur
générique les conserve comme candidats non classifiés ; le bilan les classe
par géométrie connue du générateur, sans prétendre utiliser un modèle visuel.
Les associations de légendes sont géométriques ; les passages associés sont
ceux du document et de la page réellement extraits.

Les tableaux sont enregistrés en cellules, Markdown, page et coordonnées sous
`data/processed/corpus-v1/tables.jsonl`. Le texte tabulaire est aussi inclus
dans le pipeline V1. Toutes les pages ont du texte natif : **aucun essai OCR
réel sur document scanné n'a été réalisé dans cette campagne**.

Les 79 pages ont été rendues en PNG et les dix planches contact inspectées.
Le contrôle des boîtes de texte n'a trouvé aucun débordement. Ce contrôle ne
certifie pas l'accessibilité ni la qualité technique de documents industriels.

## 4. Métadonnées, droits et indexation

Le manifeste conserve nom, version, famille, équipement fictif, provenance,
licence, permission de publication, SHA-256, pages, références et état de revue.
Les 38 contenus créés sont sous CC BY 4.0, crédit « MaintiDoc, corpus pédagogique
synthétique ». La redistribution des deux anciens manuels n'est pas présumée :
ils restent locaux et autorisés pour la démonstration du projet.

Les passages V1 conservent leur contrat existant (document, version, page,
passage, famille, groupes, empreinte et identité de l'encodeur). Les données de
provenance supplémentaires sont liées par SHA-256 dans le manifeste, plutôt
que d'altérer les identifiants V1 déjà utilisés.

Indexation par le **vrai encodeur local E5-small**, CPU et petits lots,
via `POST /catalog/ingest`, puis Qdrant local, collection
`maintidoc_text_dev_e5_small_v1`, dimension 384. Pas de FAISS ni de remplacement
de Qdrant. BGE-M3 reste le profil académique, non exécuté ici.
Chaque worker E5 se termine avant la génération Ollama ; les gardes mémoire
(2,2 Gio avant chargement, arrêt sous la réserve configurée) sont conservées.

La route authentifiée `GET /catalog/documents/{id}/passages` exporte les passages
effectivement stockés, sans vecteurs. Elle applique les ACL Qdrant avant lecture,
contrôle le catalogue, borne l'export et revérifie les groupes après lecture.
Le script compare l'intégralité des identifiants exportés aux passages préparés,
ainsi que leurs empreintes et les octets du PDF téléchargé.

Les trois identités de démonstration ont été contrôlées côté API :
responsable_pompes, technicien_pompes, responsable_compresseurs.
Chacune accède à 20 documents de sa famille. Les PDF, métadonnées, passages et
figures de l'autre groupe sont refusés. Les données fictives ne sont pas
synchronisées avec des interventions MCP réelles.

Pour CLIP : `visual-index-pending.jsonl` contient les payloads avec document,
page, figure, droits, coordonnées, légende, provenance et chemin préparé.
Ils portent `embedding_status=pending`. **Aucun vecteur fictif, aucun CLIP
chargé et aucune recherche visuelle réelle validée**.

## 5. Corrections nécessaires pendant l'intégration

1. **Citations et retours à la ligne.** Le premier smoke réel a échoué :
   Qwen avait remplacé un retour à la ligne du PDF par un espace dans une citation.
   Le serveur refusait toute la réponse. Il restaure maintenant la sous-chaîne
   originale uniquement quand les mots, nombres, ponctuation et casse sont
   identiques et que seuls les espaces diffèrent. La citation livrée reste
   littéralement présente dans le passage. Les citations inventées sont refusées ;
   le vérificateur de soutien reste obligatoire.
2. **Boutons des figures dans la bibliothèque.** Le numéro local d'une figure
   peut se répéter entre PDF. La clé de bouton inclut maintenant le document,
   évitant les collisions Streamlit lorsqu'on ouvre plusieurs métadonnées.
   Le libellé « Visuel extrait » n'affirme pas qu'un candidat est une figure
   sémantiquement reconnue. Le design existant est conservé.
3. **Tests reproductibles.** Les nouveaux tests créent leurs PDF de base dans
   un dossier temporaire ; ils ne dépendent pas des données locales ignorées
   par Git. Une recherche ambiguë de titre commun à deux familles dans le
   nouveau test de cohérence a été corrigée pour vérifier aussi la famille.
4. **Construction non destructive.** Le générateur refuse les écrasements
   incompatibles et les doublons de contenu. La clarification des deux guides
   photo a été faite avant indexation, en sauvegardant les premières versions
   générées dans les artefacts privés.

## 6. Questions et tests réellement exécutés

Les essais locaux de cette campagne ne sont pas consolidés dans un bilan public
de qualité. Aucun taux de réussite ni mesure de latence sur les 40 documents
n’est donc revendiqué ici. Les preuves textuelles antérieures sont décrites dans
le rapport de correction globale. La campagne de publication du 19 décembre
vérifie séparément les tests logiciels, la navigation et MCP ; voir le
[rapport de publication](RAPPORT_PUBLICATION_20261219.md).

Les sorties réelles et les échecs initiaux restent dans `artifacts/corpus/`.
Les résultats synthétiques des tests unitaires ne sont pas des résultats de
modèles réels. Les essais RAG utilisent E5-small et Qwen2.5:1.5b locaux, sans
téléchargement. Les quelques latences observées ne constituent pas un p95 ni
une évaluation représentative du corpus entier.

## 7. Préparation du reranker et prévention des fuites

Les vrais passages indexés sont exportés sous
`data/private/annotations/corpus-v1/passages.jsonl`.
38 propositions sont fournies dans `triplets-a-revoir.jsonl` au format existant :
question, positif, candidat négatif du même équipement, provenance, page,
droits, identités de revue à renseigner, `synthetic=true`, `verified=false`.

Ce sont des **propositions automatiques** ; leur pertinence et la difficulté
des négatifs ne sont pas certifiées. Le validateur d'entraînement les refuse
tant qu'elles ne sont pas revues. **Zéro exemple vérifié**, pas 800–1 500.
Ne pas changer mécaniquement les booléens pour contourner la revue.

Le groupe de fuite est l'équipement (toutes ses versions et documents liés).
Les deux seuls équipements actuels donnent deux groupes : une partition
indépendante train/validation/test à trois groupes n'est pas possible.
Ajouter des équipements et contextes autorisés suffisamment diversifiés,
faire annoter et relire par deux personnes distinctes, contrôler les négatifs,
puis figer les partitions avec le pipeline existant. Ne pas répartir au hasard
les passages de ces mêmes notices dans les trois ensembles.

## 8. Situation des 25 livrables

La table suivante actualise les preuves corpus sans effacer les rapports
antérieurs. « Développé » ne signifie pas « validé avec un modèle réel ».
P et F renvoient aux pages physiques définies en section 1.

| Livrable | État et preuve actuelle | Reste à valider / références |
|---|---|---|
| L1.1 | Cadrage/architecture conservés, manifeste de corpus ajouté. | Diversifier les situations et faire revoir les contenus ; F2, P1–3. |
| L1.2 | 40 PDF synthétiques, 79 pages, 38 tableaux et 38 figures réellement extraits. | Photographies industrielles autorisées, scans et OCR réel restent à tester ; F2, P3. |
| L1.3 | 144 passages E5-small réellement stockés dans Qdrant local ; métadonnées et ACL contrôlées. | Comparaison évaluée E5/BGE-M3 et serveur Qdrant ; F2, P3. |
| L1.4 | API/RAG réels ; corrections des preuves et résultats détaillés en section 6. | Évaluer la fidélité sur un jeu humain représentatif, dont contradictions ; F2, P3–4. |
| L1.5 | Bibliothèque raccordée au corpus ; correction des clés de visuels, design conservé. | Poursuivre les essais d'usage ; F2. |
| L1.6 | Rapport, nouvelles régressions et exports d'index vérifiables. | Campagne OCR, expertises et qualité documentaire ; F2. |
| L2.1 | VLM et gardes conservés, tests simulés antérieurs. | Aucun modèle VLM réel exécuté ici ; acquisition autorisée et matériel ; F2–3, P2–5. |
| L2.2 | Extraction réelle sur le corpus ; 76 payloads visuels préparés, 38 légendes associées. | CLIP/reranker réels, recherche/fusion évaluées et photos ; F2, P3–4. |
| L2.3 | 144 vrais passages exportés, 38 propositions de triplets non vérifiées. | 800–1 500 exemples revus, diversité et partitions sans fuite ; F3, P4. |
| L2.4 | Pipeline d'adaptation conservé, aucun entraînement lancé. | Exécution réelle, checkpoint et versionnement ; F3, P4/8. |
| L2.5 | Fonctions de métriques existantes, aucune métrique expérimentale ajoutée. | Trois configurations et nDCG@5/MRR@10 réels sur test gelé ; F3, P4/7. |
| L2.6 | Interface texte/photo et contrats préservés, sources de corpus disponibles. | Vraie analyse photo, figure pertinente, clarification avec VLM ; F3, P5/9. |
| L3.1 | LangGraph et budgets antérieurement testés, non remplacés. | Parcours visuel réel, quotas et provenance complète ; F3, P4–6. |
| L3.2 | Serveur MCP et données fictives conservés. | Étendre tests d'outils malveillants et déploiement ; F3, P4/6. |
| L3.3 | Client MCP réel conservé. | Mesures sur parcours multimodal complet ; F3, P4/6. |
| L3.4 | Brouillon sourcé existant, historiques PDF clairement distincts de MCP. | Qualité des brouillons sur davantage d'équipements ; F3, P4. |
| L3.5 | Approbation humaine/ACL/idempotence préservées, suite réexécutée. | Démonstration humaine intégrale représentative ; F3, P4/6. |
| L3.6 | Preuves antérieures texte+MCP+brouillon conservées. | Compléter photo/figure et validation humaine réelle ; F3, P9. |
| L4.1 | Module Telegram et commandes conservés, aucun réseau simulé comme réel. | Jeton privé, association d'identités et essai bout en bout ; F3–4. |
| L4.2 | Backend et identités réelles, trois comptes contrôlés sur le corpus. | Parcours photo et Telegram réels ; F4, P6. |
| L4.3 | Docker/PG/MinIO et guides conservés ; exécution locale légère utilisée. | Stack réelle, sauvegarde/retour arrière ; F4, P8. |
| L4.4 | Tests de non-régression et nouveaux contrôles corpus décrits en section 6. | Injections visuelles/MCP réelles et quotas ; F4–5, P6–7. |
| L4.5 | Quelques essais RAG chronométrés, sans métrique générale inventée. | 150 scénarios revus, qualité, p50/p95 et ressources ; F4, P7–8. |
| L4.6 | Rapport corpus, manifestes, commandes et guide d'annotation actualisés. | Compléter après expériences externes ; F4. |
| L4.7 | Démonstration documentaire élargie, synthétique et honnête sur ses limites. | Multimodalité réelle, bot, adaptation/évaluation et soutenance ; F4, P9–10. |

## 9. Reproduction sous PowerShell

```powershell
# Depuis la racine du workspace MaintiDoc
.\.venv\Scripts\python.exe scripts/create_demo_pdfs.py
.\.venv\Scripts\python.exe scripts/build_corpus.py
.\.venv\Scripts\python.exe scripts/prepare_corpus.py

powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start_application.ps1 -LocalQdrant
.\.venv\Scripts\python.exe scripts/index_corpus.py
.\.venv\Scripts\python.exe scripts/smoke_corpus.py

.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/validate_corpus_ui.py
```

Les commandes d'indexation et de smoke nécessitent la RAM disponible et Ollama
démarré, E5-small et Qwen2.5:1.5b déjà présents. Elles n'acquièrent aucun poids.
Le corpus local Qdrant doit être ouvert par **un seul backend** ; ne pas lancer
un autre client local concurrent sur le même répertoire.

Interface : http://127.0.0.1:8503 ; Swagger : http://127.0.0.1:8003/docs.
Question de démonstration :
« Que signifie le voyant orange VO-P100 du panneau fictif P-100 ? »

Pour revenir aux deux manuels initiaux uniquement, sélectionner une collection
de démonstration distincte par configuration après arrêt du backend ; aucun
document ni ancien artefact n'a été supprimé dans cette mission.

## 10. État final et limites

FINAL_PENDING

Fichiers principaux ajoutés : `configs/corpus_synthetique.json`,
`src/maintidoc/corpus/{build,validation,annotations}.py`,
`scripts/{build_corpus,prepare_corpus,index_corpus,smoke_corpus,validate_corpus_ui}.py`,
`tests/unit/test_corpus.py` et ce rapport.
Fichiers adaptés : export sécurisé Qdrant/API, vérification des citations,
clés des visuels dans la bibliothèque, tests RAG, README du corpus et audit.
Aucune dépendance supplémentaire installée.

Les PDF industriels, manifestes locaux, annotations, copies d'importation et
preuves privées restent exclus de Git selon les règles existantes. Les PDF du
professeur et les secrets ne sont pas publiés. Le code et les configurations
publiques permettent de reconstruire le corpus. Aucun push effectué.
