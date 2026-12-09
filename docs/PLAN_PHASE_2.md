# Phase 2 — RAG multimodal et fine-tuning : plan et suivi

**9 décembre 2026 — Références officielles disponibles :** les deux PDF ont été lus
intégralement. La numérotation L2 historique ci-dessous était provisoire : utiliser
[l’audit officiel actualisé](AUDIT_CONFORMITE_PROFESSEUR.md) pour L2.1 VLM, L2.2 RAG
multimodal, L2.3 dataset, L2.4 modèle adapté, L2.5 comparaison, L2.6 application.
Les modules sont récupérés de `882f045` ; CLIP/VLM réels et fine-tuning restent
non validés. Ce plan historique et ses preuves sont conservés.

**23 novembre 2026 :** V2 préservée dans l’application complète et le graphe. Suite globale : 181 réussites, 7 ignorés. Aucun modèle acquis ni entraînement lancé ; voir [les livrables](LIVRABLES_COMPLETS.md).

**Reprise du 21 novembre pour finalisation :**
[raccordement web et suivi MLflow](FINALISATION_PHASE_2.md) réalisés ;
149 tests réussis, 5 ignorés, aucune régression V1 détectée. Le parcours complet
est testé avec encodeur/VLM simulés et MLflow SQLite avec son vrai client.
Les modèles réels et le corpus annoté restent nécessaires à la clôture académique.

**Audit finalisé le 21 novembre 2026 :** [rapport de validation V2](RAPPORT_VALIDATION_V2.md).
Les tests consignés le 19 novembre comptent 144 réussites (64 V1, 80 phase 2),
aucun échec et 5 tests réels/distants ignorés. L'audit logiciel sans modèles réussit ;
la validation avec modèles réels et le fine-tuning restent à réaliser.

Date : 19 novembre 2026. Modules développés : [extraction visuelle PDF](phases/L2.1_EXTRACTION_VISUELLE.md)
et [recherche visuelle/RRF testée avec encodeur simulé](phases/L2.3_RECHERCHE_VISUELLE.md).
Le [module VLM et photo privée](phases/L2.2_INTEGRATION_VLM.md) est aussi développé,
avec tests simulés et points d'entrée web optionnels, modèles réels désactivés.
Le [pipeline de fine-tuning ciblé du reranker](phases/L2.5_FINETUNING_RERANKER.md)
est préparé, avec métriques et tests légers, sans données réelles constituées ni entraînement.
Le reste demeure en
préparation : contrats, configuration désactivée, protocole et emplacements de données.
Aucun modèle téléchargé/chargé, aucune collection serveur modifiée, aucun entraînement
lancé. Les tests de recherche créent uniquement des collections temporaires en mémoire.
Les PDF du professeur restent absents de `data/professor/` ; les quatre PDF trouvés
sont les deux manuels synthétiques et leurs copies d'ingestion. La correspondance
L2.1–L2.6 ci-dessous est provisoire, à confirmer avec les consignes officielles.

## 1. État de départ et préservation de la V1

Le [rapport V1](RAPPORT_VALIDATION_V1.md) valide une démonstration légère sur deux
PDF, avec preuves du 17 novembre ; il conserve des réserves sur BGE-M3, l'OCR,
la suite complète après corrections et l'usage industriel. Rien ici ne lève ces réserves.

| Module existant | Réutilisation prévue |
| --- | --- |
| `ingestion/pdf.py`, `chunking.py`, `service.py` | Extraction paginée, empreintes et idempotence ; ajouter ultérieurement une voie visuelle indépendante |
| `ingestion/models.py` | Métadonnées de version, équipement, groupes ; contrats V1 inchangés |
| `retrieval/embeddings.py`, `e5.py`, `qdrant.py` | BGE-M3 académique ou E5 léger pour le texte ; filtrage Qdrant préalable à toute transmission |
| `generation/rag.py`, `ollama.py` | Réponse fondée, citation contrôlée, abstention ; future branche multimodale séparée |
| `core/resources.py`, `worker.py`, `settings.py` | Gardes mémoire et processus temporaires à réutiliser après mesure propre à chaque modèle |
| `security/auth.py`, `api/app.py`, `api/schemas.py` | Identité serveur, droits d'ingestion et de lecture ; routes et réponses V1 préservées |
| `ui/app.py` | Interface HTTP FastAPI ; ajout visuel ultérieur sous option explicite |

Les nouveaux modules ne sont importés ni par les points d'entrée API ni par
Streamlit V1. L'application image optionnelle possède ses propres points d'entrée.
`configs/phase2.example.json` est un **exemple documentaire non consommé** par
`Settings`. `enabled`, téléchargements et entraînement y sont désactivés.
Les deux révisions CLIP sont maintenant renseignées après consultation des métadonnées
officielles ; les autres révisions nulles devront être vérifiées avant acquisition
autorisée. Aucun téléchargement implicite au démarrage.

## 2. Architecture cible

```mermaid
flowchart TD
    D[PDF / photos autorisés] --> V[Validation serveur et ACL]
    V --> T[Extraction texte / OCR local]
    V --> I[Figures / schémas / rendus de pages]
    T --> E[BGE-M3 ou E5 selon profil V1]
    E --> QT[Collection textuelle V1 conservée]
    I --> C[Encodeur image CLIP]
    C --> QI[Collection visuelle V2 distincte]
    I --> VM[VLM optionnel, exécution séparée]
    VM --> O[Observations / légendes dérivées et incertitudes]
    O --> QD[Index textuel dérivé V2 distinct]
    Q[Question française / photo] --> R[Recherches avec ACL sur chaque canal]
    QT --> R
    QI --> R
    QD --> R
    R --> F[Fusion RRF / déduplication]
    F --> RR[Reranker textuel sur preuves autorisées]
    RR --> G[Génération française bornée]
    G --> P[Contrôle des preuves et citations par le serveur]
    P --> A[Réponse / clarification / abstention]
```

Ce diagramme décrit le développement futur, pas une chaîne déjà opérationnelle.
Les branches ne supposent pas de chargement simultané : calculer, persister les
résultats nécessaires, terminer le worker, puis charger le modèle suivant.

### Acquisition et provenance visuelle

- Extraire images embarquées et légendes avec PyMuPDF ; un schéma vectoriel peut
  exiger un rendu de page ou un découpage, car il n'est pas forcément une image.
- Bornes initiales : un PDF à la fois, une page/image par lot, 20 Mio/100 pages
  comme la V1, aperçu à résolution limitée, contrôle explicite du nombre de pixels.
  Pillow : orientation EXIF appliquée, image décodée et réencodée, métadonnées
  personnelles retirées, formats JPEG/PNG uniquement, limites anti-décompression.
- Conserver SHA-256 original et dérivé, document/version, page 1-based, coordonnées
  normalisées après orientation, méthode/version d'extraction, famille, groupes.
  ID déterministe incluant empreinte, région, prétraitement et révision modèle.
- Une photo autonome possède sa propre identité et ses droits serveur ; ne pas
  inventer une page de PDF. `AssetMetadata` accepte son nom d'image, en conservant
  la validation des groupes de la V1. Aucun chemin disque client exposé.
- Stockage local sous `data/processed/phase2/` ; accès via futures routes
  authentifiées. MinIO et les services des phases suivantes ne sont pas nécessaires.

### Analyse VLM

Cible : [Qwen/Qwen2.5-VL-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct),
poids ouverts sous Apache-2.0. Son adaptateur utilisera Transformers, un processeur
compatible et un cache local vérifié. La classe de chargement et les opérateurs
vision devront être testés avec les versions réellement retenues avant activation.
`qwen-vl-utils` est optionnel selon le chemin de prétraitement retenu ; aucune
installation depuis Git ni modification de Transformers V1 n'est prévue ici.

Une sortie distingue : observation visible, texte OCR, hypothèse et donnée
documentaire. Une description VLM est une donnée dérivée, jamais une citation
exacte du manuel ni une instruction système. Demander une autre vue/référence si
image floue, repère illisible, équipement ambigu ou preuve insuffisante. Interdire
un diagnostic assuré tiré d'une simple ressemblance visuelle.

### Recherche texte-image

Le [modèle multilingue CLIP](https://huggingface.co/sentence-transformers/clip-ViT-B-32-multilingual-v1)
encode le **texte**, notamment français. Les pixels passent par
`sentence-transformers/clip-ViT-B-32` : la fiche officielle décrit cet alignement.
Dimension attendue : 512, à vérifier sur un petit échantillon après autorisation.
Normalisation L2 et cosine. Ne pas encoder des images avec BGE-M3/E5 ni avec la
seule tour textuelle CLIP ; Qwen-VL n'est pas l'indexeur vectoriel choisi.

Collection cible : `maintidoc_visual_clip_b32_multilingual_v2`. Les collections
textuelles V1 1024/384 restent intactes. Une future collection
`maintidoc_visual_descriptions_<profil>_v2` isolera OCR/légendes/observations,
avec dimension et modèle du profil textuel. Identité d'espace = paire de modèles,
révisions, dimension et prétraitement : refuser une collection incompatible même
si sa dimension correspond. Chaque canal filtre `allowed_groups` dans Qdrant,
puis recontrôle les droits avant fusion, reranking, génération et ouverture source.

### Fusion et reranking

Fusion prévue par RRF pondérée : `score(d) = somme_c w_c / (60 + rang_c(d))`,
rangs commençant à 1 ; absence dans un canal = contribution nulle.
Top-10 par canal, poids initiaux égaux, déduplication par identité de preuve
(document/page/région ou passage), départage stable par identifiant. Ce sont des
paramètres de départ, non des valeurs optimisées. Ne pas additionner directement
des scores cosine provenant d'espaces différents.

Candidat : [cross-encoder/mmarco-mMiniLMv2-L12-H384-v1](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1),
environ 0,1 milliard de paramètres, entraîné pour le classement multilingue.
Il classe des paires question/texte : passage, OCR ou légende avec provenance.
Il ne voit pas les pixels. Une image sans texte exploitable conserve son rang
visuel et son statut explicite ; ne pas fabriquer une légende factuelle pour la classer.
Tester le classement des termes industriels français avant de retenir ce modèle.
Limiter le reranking à 10 candidats, 256 tokens, lot de 1 et 4 preuves finales.
Définir une politique de troncature préservant question et portion pertinente.

## 3. Contrats Pydantic préparés

`multimodal/schemas.py` fournit `VisualAsset`, `Region`, `MultimodalCitation`,
`VisualObservation`, `Uncertainty`, `Clarification` et `MultimodalAnswer`.
Les coordonnées sont bornées, les pages positives, les champs inconnus refusés.
Une citation textuelle exige passage/texte/page ; une observation visuelle n'est
pas présentée comme citation verbatim. Pas de probabilité de confiance inventée.

Ces schémas vérifient la structure, **pas la vérité ni les droits** : le futur
validateur serveur devra résoudre chaque ID parmi les résultats autorisés,
vérifier extrait exact, page/région et empreinte, numéroter les sources et construire
les liens. Les textes des PDF, OCR, légendes et instructions visibles dans les
images sont non fiables : aucun ne peut remplacer les instructions système.
Tester injection textuelle/visuelle, citations forgées et accès par ID deviné.

## 4. Fine-tuning ciblé : pipeline à développer

1. Réunir un corpus autorisé de manuels, photos, schémas et questions françaises.
   Les deux PDF fictifs V1 servent de fixtures, pas de benchmark d'apprentissage.
2. Annoter les paires question/candidat de 0 à 3, avec double lecture d'un
   sous-ensemble, désaccords arbitrés et traçabilité. Prévoir questions visuelles,
   textuelles, ambiguës et sans réponse ; annoter explicitement les qrels vides.
3. Grouper versions, équipements apparentés, figures et quasi-doublons **avant**
   séparation. Objectif initial 70/15/15 par groupe, adapté aux effectifs réels ;
   garder question et candidats ensemble. Un split par famille tenue à l'écart
   mesure la généralisation ; le distinguer du split par équipement au sein
   d'une famille. Ne jamais promettre les deux avec un corpus trop petit.
4. Construire les négatifs simples et difficiles uniquement dans leur partition,
   depuis les recherches autorisées. Contrôler les faux négatifs manuellement.
   `RankingExample` et `validate_splits` préparent cette validation ; compléter
   ensuite par détection de quasi-doublons et contrôle des groupes attribués.
5. Geler manifeste et test. Mesurer le reranker pré-entraîné sans adaptation.
6. Entraîner uniquement le petit reranker, jamais Qwen-VL : triplets vérifiés,
   loss pairwise `softplus(score_négatif - score_positif)`, AdamW, lr initial 2e-5,
   1–3 époques, batch 1, accumulation 8, longueur 256, graine 42. Paramètres
   provisoires à ajuster sur validation uniquement. PEFT/LoRA est une expérience
   optionnelle après vérification des modules ciblés, pas une obligation.
7. Sélectionner le checkpoint sur nDCG@5 validation, arrêt anticipé, puis évaluer
   une fois le test gelé. Comparer même corpus/candidats/ACL avant et après.
8. Tracer avec MLflow local : commits code/modèles, empreintes données, splits,
   paramètres, graines, environnement, métriques, RAM/latence et artefacts.
   Ne pas journaliser les documents privés ou jetons par défaut.

Emplacements préparés : `data/training/phase2/{train,validation,test}/`.
Ils sont vides ; aucun effectif, label réel ni résultat d'entraînement n'est annoncé.
Le [README du corpus](../data/training/phase2/README.md) définit le manifeste attendu.
À développer ensuite : validation JSONL, préparation des splits, entraînement,
évaluation et export ; aucun script d'entraînement exécutable n'est livré ici.

## 5. Évaluation à implémenter

- nDCG@5 : DCG = somme des `(2^grade - 1) / log2(rang + 1)` jusqu'à 5 ; IDCG
  calculé sur les jugements pertinents de référence triés, et non sur les seuls
  candidats récupérés. nDCG = DCG/IDCG ; IDCG nul traité séparément.
- MRR@10 : inverse du rang du premier candidat de grade >= 2 parmi les 10,
  sinon 0. Dédupliquer les identifiants avant calcul ; candidat non jugé = 0
  avec taux de couverture des jugements publié pour rendre cette limite visible.
- Moyenne macro sur un ensemble **fixe** de questions répondables, mêmes qrels,
  même granularité de preuve (passage ou région) et même rôle autorisé pour chaque
  variante. Les requêtes sans preuve admissible sont évaluées séparément en
  abstention ; publier leur nombre et la règle d'exclusion du dénominateur.
- Comparer : texte V1, CLIP seul, fusion, fusion+reranker initial, puis adapté.
  Résultats par modalité/famille, couverture de candidats, validité des citations,
  refus ACL, abstention, latence et mémoire. Fournir effectifs et, si possible,
  intervalles bootstrap par question ; aucune amélioration présupposée.

**Aucune valeur nDCG/MRR n'a été mesurée.** Des tests futurs utiliseront des
classements jouets calculables à la main, sans les présenter comme performances.

## 6. Dépendances, compatibilité et matériel

Socle conservé : Python 3.13.15, torch 2.15.0+cpu, Transformers 5.23.0,
sentence-transformers 6.3.0, PyMuPDF 1.27.2, Qdrant-client 1.20.0, Pillow 13.0.0.
Les fichiers existants `requirements/phase2.txt` (Pillow, MLflow-skinny 3.18.0) et
`requirements/training.txt` (PEFT 0.21.3, datasets 5.2.0, accelerate 1.16.0)
restent inchangés ; **aucun paquet installé pendant cette préparation**.
Les résolutions historiques ne prouvent pas l'exécution des nouveaux modèles.

Avant activation : dry-run pip sur Windows/Python 3.13 avec contraintes existantes,
`pip check`, imports ciblés, classes processeur/VLM, encodeurs CLIP et CrossEncoder,
puis petit passage réel hors ligne. Vérifier les révisions et licences. Ne pas
installer `flash-attn`, bitsandbytes ou CUDA sur cette machine CPU par défaut.
Si un environnement GPU académique exige une autre version Python/CUDA, documenter
son lock séparé sans altérer `.venv` ni les dépendances V1.

Mesure locale du 19 novembre pendant cette préparation : **2,28 Gio disponibles
sur 15,29 Gio utilisables**, disque C: **364,91 Gio libres**. Mesure ponctuelle,
pas une garantie de mémoire future. Aucun modèle exécuté pour ces contrôles.

| Étape | Budget prévisionnel, à mesurer avant usage |
| --- | --- |
| Préparation actuelle, tests de contrats | Pydantic/stdlib uniquement ; aucun poids |
| CLIP texte et image | Poids de l'ordre de 1–2 Go au total selon format ; viser 4–6 Gio libres pour essais CPU séquentiels, lot 1 |
| Petit reranker | Environ 0,4–0,6 Go de poids FP32 ; prévoir 2–4 Gio de travail selon séquence, essais isolés avec marge système |
| Fine-tuning du reranker | États d'optimiseur et activations supplémentaires ; GPU académique 8–12 Go VRAM conseillé pour pilote, non garanti ; CPU Windows à évaluer sur mini-lot seulement après accord |
| Qwen2.5-VL-7B | Ordre de grandeur 14–17 Go pour poids 16 bits seuls ; viser GPU 24 Go et RAM hôte 32 Go pour expérimentation bornée, à confirmer selon résolution/contexte |

Ces budgets sont des estimations d'ingénierie, **pas des benchmarks ni des minima
garantis**. Le VLM 7B en 16 bits n'est pas une cible réaliste sur ce PC de 16 Go
avec Windows et Docker. Une quantification nécessite une validation distincte
(backend Windows, qualité, licence, mémoire) ; elle n'est ni téléchargée ni promise.
Un petit VLM à poids ouverts pourra être étudié ultérieurement avec autorisation,
sans supprimer la cible Qwen-VL. Aucun service payant requis.

Réutiliser les gardes V1 : vérifier la RAM juste avant chaque chargement, conserver
au moins 1 Gio de réserve d'arrêt et fixer un seuil propre au modèle après mesure.
Avec la marge actuelle, rester sur contrats, annotations et tests sans modèles.
À terme : un seul worker de modèle, déchargement vérifié, une image, contexte
borné, timeout et suivi RAM. Ne jamais fermer automatiquement des applications.

## 7. Tests et étapes d'acceptation

Préparation : tests unitaires légers des schémas, provenance/page/région, photo
autonome, abstention, champs inattendus, grades, fuites et doublons des splits.
Ces contrôles ne sont pas une validation fonctionnelle du RAG multimodal.

Développement futur, dans l'ordre :

1. Extraction : photo orientée, figure bitmap, schéma vectoriel rendu, PDF vide,
   empreintes et idempotence, limites taille/pixels, droits hérités sans élargissement.
2. CLIP/Qdrant : dimension et alignement réels, révision incompatible refusée,
   recherche française et photo-image, groupes absents/interdits, aucun mélange V1.
3. Fusion/reranker : RRF déterministe, déduplication, canal indisponible,
   reranking texte seul, troncature et conservation de la provenance/ACL.
4. VLM : image floue/contradictoire, repères lisibles, injection visuelle, réponse
   française, clarification, absence de modèle et arrêt mémoire, aucune citation forgée.
5. Données/FT : splits sans fuite, dataset insuffisant refusé, test gelé, baseline
   avant adaptation, reprise du checkpoint, métriques sur exemples calculés à la main.
6. Intégration/API/UI optionnelles : source ouvrant la bonne région/page, ACL
   recontrôlée, messages d'indisponibilité ; régression V1 unitaires et
   `scripts/smoke_v1.py` seulement si marge mémoire et services disponibles.

Commandes sans chargement de modèle, depuis la racine PowerShell :

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests\phase2_preparation -v
& .\.venv\Scripts\python.exe -m ruff check src\maintidoc\multimodal src\maintidoc\training tests\phase2_preparation
& .\.venv\Scripts\python.exe -m ruff format --check src\maintidoc\multimodal src\maintidoc\training tests\phase2_preparation
# Diagnostic des distributions installées, sans import des modèles :
& .\.venv\Scripts\python.exe -m pip check
```

Ne pas installer les exigences d'entraînement pour exécuter ces tests de contrats.
Le bilan réel des contrôles de cette préparation sera enregistré dans
`docs/checks/phase2-preparation.json`.

### Résultats réellement observés le 19 novembre

| Contrôle exécuté | Résultat |
| --- | --- |
| Tests `unittest` des contrats et partitions | 8 tests, tous réussis |
| Ruff sur `src`, `scripts`, `tests` | Code 0, aucune erreur |
| Format des modules et tests préparatoires | 6 fichiers conformes, code 0 |
| Analyse AST du code projet | 56 fichiers Python, aucune erreur de syntaxe |
| `pip check` dans `.venv` | Aucune dépendance cassée déclarée |
| JSON de configuration | Valide ; activation, téléchargements et entraînement désactivés |
| Liens locaux README/plan global/plan phase 2/README du corpus | Aucune cible manquante |

Les versions installées ont été lues via leurs métadonnées sans importer PyTorch.
Aucune suite V1 complète ni aucun smoke RAG n'a été relancé. Les tests de contrats
ne démontrent ni compatibilité d'inférence des modèles proposés ni non-régression
fonctionnelle complète. Aucun résultat multimodal ou score nDCG/MRR n'est disponible.

## 8. Livrables et ordre de réalisation

### Suivi de la préparation du fine-tuning ciblé

Le pipeline de triplets, partitionnement et entraînement CPU hors ligne est
implémenté mais **aucun entraînement n'est lancé**. Les fonctions nDCG@5/MRR@10,
la comparaison à trois configurations sur pool fixe et l'interface MLflow locale
sont testées avec fixtures et clients simulés. Corpus cible de 800–1 500 exemples
vérifiés et cache du reranker absents ; MLflow/SQLAlchemy/Alembic non installés.
Le préflight sans modèle confirme ces blocages et la RAM inférieure aux 6 Gio requis.

Résultat observé : **19 nouveaux tests + 56 régressions légères réussis**, soit
75 réussites ; 2 tests de modèles réels ignorés. Ruff, formatage, `pip check`,
92 fichiers Python et liens locaux conformes. Aucun résultat expérimental
d'adaptation disponible. Voir [L2.5/L2.6](phases/L2.5_FINETUNING_RERANKER.md)
et [les contrôles](checks/reranker-preparation.json).

### Suivi du module VLM et photo privée

22 nouveaux tests réussis : préparation Pillow, propriétaire, formats/limites,
citations exactes et rejet des références inventées, absence de diagnostic en
clarification, figure de fixture, HTTP et UI avec VLM simulé. Les 34 tests légers
antérieurs repassent : **56 réussites**, et 2 tests de modèles réels ignorés
volontairement. Ruff, formatage, `pip check`, syntaxe de 83 fichiers et liens locaux
conformes. Preuves : [contrôles VLM](checks/phase2-vlm-validation.json).

Les nouvelles entrées web sont optionnelles, VLM désactivé par défaut, sans modification
des entrées V1. Aucun serveur supplémentaire démarré, aucun poids téléchargé et
aucune inférence réelle. SmolVLM-500M est une alternative à évaluer, pas un remplacement
de Qwen2.5-VL-7B. Le [rapport L2.2](phases/L2.2_INTEGRATION_VLM.md) précise les ressources,
les limites et les étapes restantes. Aucun résultat de qualité multimodale validé.

### Suivi du module de recherche visuelle

34 tests légers réussis (17 recherche/CLIP simulé, 9 extraction, 8 contrats) ;
1 test réel CLIP ignoré volontairement. Ruff, formatage, `pip check` et analyse
syntaxique de 71 fichiers conformes. La fusion RRF simulée retourne `b, a, c`,
sans preuve privée ni contribution doublée. Les deux manuels existants n'apportent
aucun point visuel car leurs seuls dérivés sont des aperçus de pages textuelles.

La paire CLIP proposée représente environ 1,15 Go de fichiers sélectionnés,
selon les métadonnées officielles consultées, mais n'est pas installée.
La collection visuelle est implémentée et testée avec le backend Qdrant en mémoire ;
aucune collection Docker n'a été créée ou modifiée. Le vrai modèle et le serveur
restent à valider ensemble après autorisation et disponibilité d'au moins 4 Gio.
Voir [le rapport L2.3](phases/L2.3_RECHERCHE_VISUELLE.md) et
[les résultats bruts](checks/phase2-visual-search.json).

| Livrable provisoire | Contenu cible | État au terme de cette préparation |
| --- | --- | --- |
| L2.1 | Corpus visuel, provenance et extraction figures/photos/schémas | Extraction PDF développée et testée sur démos/fixtures ; corpus technique illustré à valider |
| L2.2 | Adaptateur VLM, observations, incertitudes et clarification | Photos privées, chaîne contrôlée, routes/UI optionnelles développées et testées avec VLM simulé ; aucun VLM réel validé |
| L2.3 | Index visuel CLIP multilingue et recherche texte-image | Adaptateur hors ligne et index développés ; tests avec faux encodeur/Qdrant en mémoire ; CLIP réel non validé |
| L2.4 | Fusion, reranking et RAG multimodal avec citations | RRF et extension de reranking testées sur données simulées ; aucune intégration générative V1 |
| L2.5 | Données partitionnées, fine-tuning du petit reranker, suivi MLflow | Scripts et pipeline hors ligne préparés, contrats/partitions testés ; corpus réel, cache et entraînement absents |
| L2.6 | Évaluations nDCG@5/MRR@10, accès, citations et rapport comparatif | Fonctions et comparaison à trois configurations testées sur fixtures ; aucun score expérimental de modèle réel |

Ordre : confirmer les PDF du professeur → constituer le corpus et les annotations
→ extraction/provenance → CLIP isolé → fusion et baseline reranker → VLM sur
matériel adapté → intégration optionnelle → adaptation du reranker → évaluation
gelée et non-régression V1. Chaque téléchargement et entraînement ultérieur fera
l'objet d'une autorisation ; aucune phase 3/4 n'est amorcée ici.
