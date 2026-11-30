# Finalisation de la phase 2 — état au 21 novembre 2026

## Réalisé pendant cette reprise

Le raccordement logiciel auparavant manquant est développé :

- `multimodal/library.py` : bibliothèque PDF visuelle, ingestion autorisée,
  ouverture des figures et des originaux avec contrôle des droits et empreintes ;
- `multimodal/runtime.py` : activation explicite des canaux CLIP et reranker ;
- `api/image_app.py` : branchement recherche textuelle vérifiée + CLIP + RRF +
  reranker optionnel vers le contexte du VLM ; calculs successifs, sans coexistence
  volontaire des modèles dans un même worker ;
- `api/image_routes.py` : préparation/indexation de PDF illustrés et routes de
  consultation des figures et PDF sources ;
- `ui/image_app.py` : upload documentaire pour les comptes autorisés, affichage
  des sources, consultation authentifiée des figures et téléchargement des PDF ;
- conservation des réponses pendant les clics Streamlit, effacement après
  changement de jeton, de groupes ou de configuration ; refus des URL de source
  externes pour éviter d'y transmettre le jeton ;
- provenance d'extraction `run_id` conservée dans les points visuels et résultats ;
- URLs des citations construites par le serveur à partir des sources vérifiées.

Une indexation demandée alors que CLIP est désactivé retourne `pending` et un
avertissement : le PDF est préparé mais aucun vecteur n'est prétendu créé.
Les aperçus de pages restent exclus de l'index visuel. L'indexation textuelle du
PDF utilise les fonctionnalités V1 existantes, dans son interface dédiée.

Les nouveaux tests `tests/phase2_integration/test_multimodal_web.py` exécutent le
parcours PDF synthétique illustré → index en mémoire → recherche → VLM simulé →
citation → ouverture authentifiée de l'image/PDF. Ils vérifient aussi le refus
entre groupes, l'intégrité et les clics/reruns Streamlit avec HTTP simulé.
**Ces tests ne mesurent pas la compréhension d'un modèle réel.**

## MLflow réellement validé, sans entraînement

Installés : MLflow-skinny 3.18.0, SQLAlchemy 2.1.9, Alembic 1.20.1 et leurs
dépendances, soit 22 nouveaux paquets. Les versions déjà présentes sont inchangées.
`pip check` est conforme. Aucun modèle n'a été téléchargé par cette installation.

Un test réel de journalisation a créé une base SQLite locale et un run terminé
`FINISHED`, avec des paramètres de contrôle et **aucune métrique de qualité**.
Ce run n'est ni un entraînement ni une évaluation de modèle.
Preuve : [MLflow SQLite réel](checks/mlflow-sqlite-real-20261121.json).
La base de contrôle est sous `artifacts/` et distincte des futurs runs d'entraînement.

## Résultats réellement observés

Preuve complète : [contrôles de finalisation](checks/phase2-finalisation-20261121.json).

| Contrôle | Résultat |
| --- | --- |
| Tests collectés | 154 |
| Tests réussis | **149 : 64 V1 + 85 phase 2** |
| Échecs / erreurs | **0 / 0** |
| Tests ignorés volontairement | 5 : Qdrant distant, BGE, Ollama, CLIP et VLM réels |
| Ruff / formatage / pip check | Codes 0 |
| Syntaxe Python | 96 fichiers conformes |
| Code/configuration active V1 et manuels protégés | Aucune modification détectée |
| Paquets déjà installés avant MLflow | Versions préservées |
| Entraînements et inférences de modèles pendant cette reprise | Aucun |

Le préflight d'entraînement reste bloqué par les données et le cache absents,
ainsi que le budget RAM. La mesure finale est de 5,15 Gio libres environ, sous le
seuil configuré de 6 Gio pour le fine-tuning. Le disque C: offrait 363,74 Gio libres
au début de la reprise. Ce sont des instantanés, pas des mesures de pic.

## Utiliser le module web sans modèle

Les points d'entrée V1 demeurent inchangés. Ces commandes optionnelles démarrent
le module image avec tous les nouveaux modèles désactivés ; elles n'ont pas été
lancées pendant les vérifications et les ports doivent être disponibles.

```powershell
# Terminal 1, depuis la racine existante :
$env:MAINTIDOC_VLM_ENABLED = 'false'
$env:MAINTIDOC_MM_CLIP_ENABLED = 'false'
$env:MAINTIDOC_MM_RERANKER_ENABLED = 'false'
& .\.venv\Scripts\python.exe -m uvicorn maintidoc.api.image_app:app --host 127.0.0.1 --port 8001 --workers 1
```

```powershell
# Terminal 2 :
& .\.venv\Scripts\python.exe -m streamlit run src\maintidoc\ui\image_app.py --server.address 127.0.0.1 --server.port 8502
```

Interface prévue : `http://127.0.0.1:8502`. Backend : `http://127.0.0.1:8001`.
Employer les jetons locaux existants, jamais les publier. En mode désactivé,
l'application prépare les fichiers et affiche l'indisponibilité du VLM ; elle
ne prétend pas avoir analysé la photo avec une IA.

Pour les futurs essais réels, le profil alternatif est `MAINTIDOC_VLM_PROFILE=light`.
Les paramètres `MAINTIDOC_VLM_ENABLED`, `MAINTIDOC_MM_CLIP_ENABLED` et
`MAINTIDOC_MM_RERANKER_ENABLED` restent à `false` jusqu'à acquisition autorisée,
validation des caches et vérification des ressources. Pour un reranker adapté,
configurer le chemin du checkpoint et `MAINTIDOC_MM_RERANKER_ADAPTED=true`.
Qwen2.5-VL-7B reste la cible académique et n'est pas remplacé par ce profil.

## Ce qui empêche encore la clôture académique

1. **Autorisation explicite des acquisitions et inférences** : CLIP multilingue
   avec sa tour image (~1,15 Go), SmolVLM-500M (~1,02 Go), reranker (~471 Mo),
   environ **2,64 Go au total**, séquentiellement. Aucun accord n'est déduit d'un
   délai écoulé. Qwen-VL-7B est exclu de cette demande de téléchargement local.
2. **Corpus autorisé** : les PDF du professeur et les documents techniques illustrés
   restent absents des emplacements prévus. Les deux démos V1 sont purement textuelles.
3. **Annotations vérifiées** : les 800–1 500 triplets, leurs relectures et le test
   indépendant ne sont pas fournis. Ils ne sont pas remplacés par un corpus fictif
   présenté comme réel. Aucun checkpoint adapté n'existe.
4. **Tests réels et ressources** : vérifier CLIP et SmolVLM séparément, puis le
   parcours complet. Libérer au moins 6 Gio pour le pilote d'entraînement ; suivre
   ensuite les commandes [L2.5](phases/L2.5_FINETUNING_RERANKER.md) après autorisation.
5. **Conformité finale** : mesurer les trois configurations sur le même test gelé,
   documenter français, abstention, droits, citations, RAM/latence et résultats,
   puis confirmer les livrables avec le cahier des charges officiel.

Les questions sur les téléchargements et le corpus ont été posées. Sans ces
éléments, **l'intégration logicielle peut être livrée, mais la phase 2 complète ne
peut pas être déclarée validée**. Aucune phase 3 n'est commencée.
