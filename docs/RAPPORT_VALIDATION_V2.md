# MaintiDoc — Rapport de validation de la phase 2

Complément du 23 novembre : V2 préservée, raccordée au graphe et incluse dans la suite réussie (181 réussites, 7 ignorés). Aucun modèle acquis ni exécuté. Les réserves restent inchangées ; voir [le bilan global](LIVRABLES_COMPLETS.md).

## Complément du 21 novembre — finalisation logicielle

Après l'audit ci-dessous, le raccordement web CLIP/RRF/reranker/contexte VLM et
l'ouverture autorisée des figures/PDF ont été développés. Le suivi MLflow SQLite
a été réellement vérifié, sans entraînement ni métrique de qualité. Les dépendances
MLflow/SQLAlchemy/Alembic sont désormais installées ; les mentions de leur absence
plus bas décrivent donc l'état antérieur.

Dernier contrôle : **149 réussites, 0 échec, 0 erreur, 5 tests ignorés**,
96 fichiers Python conformes, V1 et versions de ses paquets préservées.
Les tests de parcours utilisent toujours des modèles simulés ; aucun téléchargement
ni entraînement de modèle n'a été effectué. L2.4 est désormais raccordé dans le
backend optionnel mais reste à valider avec CLIP/VLM réels. Voir
[la finalisation et les blocages restants](FINALISATION_PHASE_2.md) et
[les résultats du 21 novembre](checks/phase2-finalisation-20261121.json).

La suite de ce rapport conserve les observations de l'audit initial.

Rapport finalisé le **21 novembre 2026**. Exécutions de tests, mesures et contrôles
de services consignés le **19 novembre 2026**. Les chiffres ci-dessous reprennent
ces preuves ; ils ne constituent pas une nouvelle mesure matérielle du 21 novembre.

## Conclusion de l'audit

**Le socle logiciel de phase 2 passe les tests sans modèles lourds après correction.
La phase 2 n'est pas encore validée fonctionnellement avec des modèles réels.**
Extraction PyMuPDF, préparation Pillow, métadonnées, contrôle d'accès et calculs
de métriques ont été exécutés. CLIP, le VLM, le reranker d'origine et le reranker
adapté n'ont pas été exécutés pendant cet audit. Aucun entraînement, téléchargement,
nouveau serveur ou écriture dans Qdrant distant n'a été lancé.

Les PDF du professeur sont absents de `data/professor/` lors de l'inspection.
Les intitulés L2.1 à L2.6 reprennent donc le [plan existant](PLAN_PHASE_2.md),
provisoirement fondé sur les exigences fournies dans la conversation. La conformité
exacte au document officiel du professeur reste à confirmer lorsqu'il sera fourni.

## Résultats des vérifications exécutées

Preuve principale : [sorties et contrôles JSON](checks/v2-audit.json).
Les sorties JUnit et le contrôle initial se trouvent sous `artifacts/v2-audit/`
(artefacts locaux ignorés par Git).

| Périmètre | Réussis | Échecs | Erreurs | Ignorés |
| --- | ---: | ---: | ---: | ---: |
| V1 : tests unitaires, sécurité et interfaces sans modèles | 64 | 0 | 0 | 3 |
| Phase 2 : extraction, recherche simulée, VLM simulé, préparation FT et audit | 80 | 0 | 0 | 2 |
| **Total : 149 tests collectés, 144 exécutés** | **144** | **0** | **0** | **5** |

Les cinq tests ignorés sont : Qdrant distant, BGE-M3 réel, génération Ollama,
CLIP réel et VLM réel. Leurs indicateurs d'activation ont été explicitement
désactivés dans le processus de test. Ils ne sont pas présentés comme réussis.

| Autre contrôle | Résultat observé |
| --- | --- |
| Ruff sur `src scripts tests` | Code 0 |
| Formatage Ruff sur le projet Python | Code 0 |
| `pip check` | Code 0 pour les distributions actuellement installées |
| Analyse AST | 93 fichiers Python, aucune erreur de syntaxe |
| Extraction CLI des deux manuels, avec aperçus | Code 0, zéro figure et trois aperçus |
| Préflight du reranker sans `--execute` | Code 0 ; blocages explicitement signalés |
| Fichiers V1 protégés | 30 fichiers contrôlés, aucune modification détectée |

Le contrôle initial avait donné 139 réussites et 5 tests ignorés. Cinq nouveaux
tests d'audit ont ensuite reproduit des défauts non couverts par cette suite,
puis ont réussi après correction. Le bilan final ci-dessus inclut ces tests.
Il ne faut pas additionner les exécutions successives pour compter des tests uniques.

## Corrections apportées

1. **Provenance des visuels.** `PreparedVisual` refuse désormais une incohérence
   entre son empreinte et celle de l'asset, un chemin sortant du dossier, une
   référence PDF sans document/page ou un statut d'aperçu contradictoire.
   Le manifeste vérifie document, page, empreinte source, métadonnées/droits,
   unicité des assets et limites de taille du lot.
2. **Intégrité avant indexation.** L'indexation d'une extraction recontrôle
   l'empreinte du PDF original avant tout encodage. Les objets transmis directement
   à l'index sont revalidés. La lecture d'un visuel vérifie aussi l'identité du
   manifeste et borne la lecture du PNG à 8 Mio.
3. **Verdicts VLM stricts.** `image_readable` et `supported` exigent de vrais
   booléens JSON ; les chaînes `"true"`, `"yes"` et le nombre `1` sont refusés.
   Une sortie mal formée ne devient plus un verdict positif par coercition.
4. **Baseline comparable.** Les classements importés doivent conserver exactement
   l'ordre gelé pour `without_reranker`. Une baseline réordonnée est refusée.
   Les rapports distinguent classements fournis, non authentifiés comme sorties
   de modèles, et inférence de modèles locaux. Le test gelé doit être évalué en
   entier, avec les mêmes questions et rôles, et non un sous-ensemble choisi.
5. **Mémoire lors du chargement des données.** Le chargeur refuse une partition
   dépassant 30 Mio avant lecture intégrale ; les empreintes sont calculées par
   blocs. La version du manifeste d'entraînement est contrôlée.

Tests ajoutés : `tests/phase2_audit/test_audit_regressions.py`.
Les fixtures de recherche ont été corrigées pour déclarer des empreintes cohérentes,
et les tests existants vérifient aussi le refus d'un PDF source altéré et d'un
sous-ensemble du test. Aucun contrôle d'accès n'a été désactivé pour faire passer les tests.

Une commande isolée de lecture a échoué au lancement Windows avec le code
`-1073741502` ; les lectures PowerShell suivantes ont fonctionné. Ce problème de
lancement n'est pas compté comme échec de test et sa cause n'a pas été attribuée
à la RAM sans preuve. Les résultats complets des tests avaient déjà été enregistrés.

## État réel des six livrables

| Livrable du plan | Développé | Testé avec simulation / sans modèle | Validé avec un modèle réel | Restant à réaliser |
| --- | --- | --- | --- | --- |
| **L2.1 — Corpus visuel et extraction** | Extraction bitmap, candidats vectoriels, rendus, métadonnées, originaux et associations géométriques | Oui : PyMuPDF réellement exécuté sur les manuels et des PDF de fixture ; pas d'IA simulant l'extraction | Sans objet pour l'extracteur ; aucun modèle nécessaire | Corpus technique réellement illustré, cas inline/masques/cropbox complexes, revue des associations et faux candidats |
| **L2.2 — VLM et réponses structurées** | Photos privées, préparation Pillow, adaptateur local désactivé, schémas et routes/UI optionnelles | Oui : VLM simulé, FastAPI TestClient, Streamlit AppTest et HTTP simulé | **Non** | Télécharger après accord, tester le modèle/processeur, le français, les observations, abstentions, citations et injections visuelles |
| **L2.3 — Recherche CLIP texte-image** | Adaptateur différé, identité des deux tours, index visuel séparé, requête textuelle et ACL | Oui : encodeur simulé et Qdrant en mémoire | **Non** | Acquisition autorisée, vrais vecteurs 512D, indexation et recherche sur serveur Qdrant avec corpus illustré |
| **L2.4 — Fusion et RAG multimodal** | RRF pondérée, déduplication, contrôle des droits et extension de reranking ; intégration globale partielle | Oui : rangs et scorers simulés | **Non** | Brancher CLIP/RRF et pixels des figures au backend web VLM, ouvrir les figures autorisées et tester le parcours génératif complet |
| **L2.5 — Fine-tuning ciblé / MLflow** | Formats de triplets, partitions, cache hors ligne, scripts, boucle CPU et suivi préparés | Oui : données synthétiques temporaires, préflight, client MLflow simulé ; **pas de boucle d'apprentissage exécutée** | **Non** | 800–1 500 triplets vérifiés, cache d'origine, dépendances MLflow/SQLite, entraînement et checkpoint adapté |
| **L2.6 — Évaluation comparative** | nDCG@5, MRR@10, pool fixe, trois configurations, contrôles du test tenu à l'écart | Oui : classements jouets calculables, contrôle des pools et rôles | **Non** | Benchmark réel gelé, modèles original/adapté, mesures de qualité, latence/RAM et rapport avant/après |

### Extraction effectivement observée

| PDF existant | Pages | Images/figures détectées | Aperçus demandés |
| --- | ---: | ---: | ---: |
| `DEMO_pompe_P100.pdf` | 2 | 0 | 2 |
| `DEMO_compresseur_C200.pdf` | 1 | 0 | 1 |

Ces manuels sont textuels ; un aperçu de leur page ne devient pas une figure
technique indexable. Les essais positifs bitmap/vectoriel utilisent des PDF de
fixture distincts, explicitement synthétiques. Aucune figure n'a été ajoutée aux manuels.

## Non-régression V1 et services

Les tests V1 ont réellement été relancés sans modèles : 64 réussites.
Les empreintes de 30 fichiers protégés (code V1, configuration active, identifiants
privés et manuels de démonstration) sont identiques avant/après l'audit. Les
empreintes privées restent sous `artifacts/`, non publiées dans ce rapport.

Profil observé : `light`, E5 `intfloat/multilingual-e5-small`, collection
`maintidoc_text_dev_e5_small_v1`. Le profil académique et sa collection restent conservés.

Contrôles HTTP en lecture seule du 19 novembre :

| Service | Adresse | Observation |
| --- | --- | --- |
| FastAPI V1 | `http://127.0.0.1:8000/health` | 200, santé `ok`, profil léger |
| Streamlit V1 | `http://127.0.0.1:8501/_stcore/health` | 200 |
| Qdrant | `http://127.0.0.1:6333/collections` | 200, collections textuelles légère et académique présentes |
| Ollama | `http://127.0.0.1:11434/api/ps` | 200, aucun modèle chargé |
| Modèles Ollama déclarés | `/api/tags` | `qwen2.5:1.5b`, `qwen2.5:3b` ; modèles textuels, pas des VLM |

Ces services n'ont pas été redémarrés. Leur état n'a pas été revérifié le 21 novembre.
Le smoke génératif réel V1 n'a pas été relancé : son succès antérieur et ses limites
restent décrits dans le [rapport V1](RAPPORT_VALIDATION_V1.md).

## Limites empêchant une validation complète

- Caches CLIP, Qwen-VL, SmolVLM et reranker absents des emplacements configurés
  lors du contrôle. Aucun modèle adapté n'existe.
- MLflow-skinny, SQLAlchemy et Alembic absents. `pip check` valide uniquement
  l'environnement installé, pas l'exécution de ces dépendances futures.
- Pas de corpus réel annoté de 800–1 500 triplets ni de benchmark test gradué gelé.
- Les figures sans texte ne deviennent pas des entrées artificielles du reranker.
  La comparaison ciblée porte sur passages/OCR/légendes vérifiées.
- La vérification sémantique VLM est probabiliste ; les tests simulés ne valident
  ni les diagnostics, ni la résistance réelle aux injections, ni l'absence d'hallucinations.
- L'API image utilise par défaut le retriever textuel V1. La connexion web complète
  avec CLIP/RRF et l'ouverture des figures restent à terminer.
- Les cas PDF difficiles et malveillants ne sont pas entièrement couverts.
  Les bornes actuelles ne constituent pas une isolation complète du décodeur.
- La compatibilité des processeurs/modèles et le budget de contexte devront être
  vérifiés réellement ; la présence statique des classes Transformers ne suffit pas.

## Ressources pour les prochains essais réels

Mesures du 19 novembre : environ 3,92 Gio libres avant les tests et 3,88 Gio après,
365,17 Gio libres sur C:. Ce ne sont ni une mesure de pic ni une mesure actuelle.
Les budgets suivants sont des seuils/estimations, **pas des benchmarks validés**.

| Essai | Acquisition prévue après autorisation | Ressources / contraintes |
| --- | --- | --- |
| CLIP multilingue + tour image | Environ 1,15 Go sélectionnés | Au moins 4 Gio libres, viser 4–6 ; CPU, tours successives |
| SmolVLM-500M local | Environ 1,02 Go de poids | Au moins 5 Gio libres ; CPU/FP32, image/contexte bornés ; français non validé |
| Reranker d'origine | Environ 471 Mo de poids | 4 Gio libres pour inférence isolée |
| Fine-tuning du reranker | Même base + données/dépendances | Au moins 6 Gio libres, réserve 1,5 ; plusieurs Go de disque pour checkpoints |
| Qwen2.5-VL-7B académique | Environ 16,58 Go de poids | Chemin CPU/FP32 configuré à 40 Gio libres, incompatible avec ce PC de 16 Go ; futur GPU 16 bits à étudier, ordre de grandeur 24 Go VRAM / 32 Go RAM hôte |

Un seul modèle à la fois. Mesurer la RAM juste avant chaque chargement et éviter
les requêtes concurrentes d'autres instances V1. Les budgets GPU et quantifiés
ne sont pas validés ni implémentés automatiquement sur ce PC.

## Prochaines actions recommandées

1. Confirmer les livrables avec les PDF officiels du professeur et réunir un corpus
   autorisé contenant réellement photos, schémas et légendes.
2. Constituer et faire vérifier les triplets ; geler les groupes et le test avant
   toute adaptation. Ne pas compléter artificiellement le nombre d'exemples.
3. Après accord explicite et RAM disponible, acquérir un modèle à la fois,
   vérifier révision/empreintes, puis tester CLIP et le petit VLM séparément.
4. Valider Qdrant distant et le parcours photo + recherche + figures + réponse,
   avec contrôles d'accès et sources consultables dans le navigateur.
5. Installer la pile minimale du reranker après vérification de compatibilité,
   valider MLflow SQLite, puis autoriser un pilote d'entraînement.
6. Comparer sans reranker, origine et adapté sur le même test gelé ; publier les
   résultats obtenus, y compris une absence de gain ou une régression.

**Décision : audit logiciel sans modèles réussi ; validation académique complète
de la phase 2 encore ouverte. Aucune phase 3 commencée pendant cet audit.**
