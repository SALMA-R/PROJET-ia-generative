# Corpus documentaire MaintiDoc

Le manifeste local `manifest.json` décrit **40 PDF synthétiques distincts** :
20 documents de pompes et 20 de compresseurs, dont les deux manuels de
démonstration conservés. Les PDF officiels du professeur sont exclus.

Les contenus sont des supports pédagogiques de deux équipements fictifs,
DEMO-P100 et DEMO-C200. Ils ne sont ni des manuels constructeur authentiques,
ni des procédures d'intervention approuvées, ni des annotations expertisées.
Les références, repères et événements fictifs sont explicitement identifiés.

## Reproduction locale

Depuis la racine du projet, avec les dépendances existantes :

```powershell
.\.venv\Scripts\python.exe scripts/create_demo_pdfs.py
.\.venv\Scripts\python.exe scripts/build_corpus.py
.\.venv\Scripts\python.exe scripts/prepare_corpus.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start_application.ps1 -LocalQdrant
.\.venv\Scripts\python.exe scripts/index_corpus.py
.\.venv\Scripts\python.exe scripts/smoke_corpus.py
```

Le constructeur réutilise les originaux et refuse d'écraser un PDF différent.
Les 38 nouveaux PDF sont déterministes pour les mêmes sources et versions de
bibliothèques. Les deux manuels historiques ne sont pas réécrits. Un manifeste
déjà constitué lie les fichiers à leurs SHA-256 ; une modification de contenu
nécessite une nouvelle version, sans écrasement silencieux.

## Fichiers et métadonnées

- `configs/corpus_synthetique.json` : 38 sujets et contenus sources, versionnés.
- `data/raw/demo/` : deux manuels synthétiques préexistants.
- `data/raw/academic_synthetic/{pompes,compresseurs}/` : 38 nouveaux PDF.
- `data/corpus/manifest.json` : noms, versions, familles, équipements, droits,
  provenance, licences, empreintes et références internes.
- `data/corpus/illustrations/` : originaux des deux panneaux dessinés en PNG.
- `data/processed/corpus-v1/` : passages, tableaux structurés et candidats visuels.
- `data/processed/phase2/` : sources et visuels immuables du pipeline existant.
- `data/private/annotations/corpus-v1/` : vrais passages indexés et propositions
  de triplets à revoir ; aucun exemple marqué vérifié automatiquement.
- `artifacts/corpus/` : preuves d'exécution, journaux et rendus PDF.

Les métadonnées riches de provenance restent dans le manifeste lié par SHA-256.
Le contrat V1 des passages conserve nom, version, famille, groupes et page :
il n'est pas modifié, afin de préserver ses identifiants existants.
L'équipement est également explicité dans le texte et le manifeste.

## Réutilisation

Les 38 textes, tableaux et dessins créés pour ce corpus sont fournis sous
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), crédit :
« MaintiDoc, corpus pédagogique synthétique ». Les deux manuels historiques
restent autorisés pour la démonstration du projet ; leur redistribution
externe n'est pas affirmée. Les originaux et données générées restent ignorés
par Git ; le code et la configuration permettent leur reconstruction.

Les photographies Wikimedia envisagées n'ont **pas été téléchargées** :
le serveur a répondu HTTP 403. Les guides de prise de vue le disent
explicitement. Les panneaux PNG sont des dessins synthétiques, pas des photos.
Aucune photographie industrielle n'est donc comptabilisée.

## Limites d'évaluation

Les schémas fonctionnels et les flux documentaires ne sont pas des plans
industriels certifiés. La classification table/figure utilise les régions des
documents créés, et non une compréhension visuelle par un modèle.
Les vecteurs CLIP ne sont pas calculés : les payloads visuels restent
`embedding_status=pending`, sans vecteurs simulés.

Deux équipements et des pages de même gabarit ne constituent pas un benchmark
industriel diversifié. Grouper toutes les versions et tous les documents
dépendants d'un équipement pour éviter les fuites. Avec les deux seuls groupes
actuels, trois partitions indépendantes entraînement/validation/test ne sont
pas encore possibles. Compléter la diversité, puis faire relire les annotations
par deux personnes distinctes avant tout entraînement.

Voir [le rapport corpus](../../docs/RAPPORT_CORPUS_DOCUMENTAIRE.md) pour les
statistiques calculées, les essais réels et les écarts restant ouverts.
