# MaintiDoc V1 — Profils académique et léger

État : le profil `light` est implémenté et actif dans `.env`.
Le scénario RAG réel a réussi le **17 novembre 2026**. Le contrôle de reprise du
19 novembre confirme la persistance des documents et les services ; la mémoire
libre est toutefois devenue insuffisante pour refaire une inférence aujourd'hui.
Voir `RAPPORT_VALIDATION_V1.md` pour les résultats datés et leurs limites.

## Deux profils conservés

| Paramètre | academic | light |
| --- | --- | --- |
| Embeddings | BAAI/bge-m3 | intfloat/multilingual-e5-small |
| Dimensions | 1024 | 384 |
| Cache local | models/bge-m3 | models/multilingual-e5-small |
| LLM Ollama | qwen2.5:3b | qwen2.5:1.5b, Q4_K_M |
| Collection Qdrant | maintidoc_text_v1 | maintidoc_text_dev_e5_small_v1 |
| Tokens entrée / chunks / recouvrement | 512 / 384 / 64 | 256 / 192 / 32 |
| Passages récupérés | 4 | 2 |
| Contexte / sortie LLM | 4096 / 1000 | 2048 / 600 |
| CPU / lots | CPU / 1 | CPU / 1 |
| Garde avant chargement | 5 Gio libres minimum | 2,2 Gio libres minimum |
| Réserve d'arrêt surveillée en profil léger | Sans changement de la garde académique | 1 Gio libre |

BGE-M3 reste la cible du cahier des charges. Le succès avec E5 ne vaut pas
validation de BGE-M3. Aucun poids académique ni fichier existant n'a été supprimé.
Les caches et collections ne sont jamais mélangés. La configuration refuse une
mauvaise dimension, le cache BGE comme cache léger ou un LLM lourd dans le profil léger.

## Gestion de la mémoire

E5 est chargé dans un processus temporaire. Chaque encodage se termine par la fin
de ce processus, libérant également ses bibliothèques Torch avant Ollama.
Les préfixes `query:` et `passage:` sont ajoutés selon l'opération.
Le tokenizer fonctionne séparément sans charger les poids.

La génération et son contrôle d'appui sont successifs. Ollama utilise le CPU et
`keep_alive=0`. Les processus clients sont surveillés : réserve sous 1 Gio ou délai
dépassé = interruption. Sous Windows, l'arbre du processus appartenant au calcul
est arrêté, y compris l'enfant du lanceur `.venv`. Les applications utilisateur
ne sont pas fermées automatiquement. Aucun téléchargement ne se produit en réponse
à une question.

Les mesures réelles du 17 novembre montrent une réserve minimale d'environ
1,71 Gio durant les premiers encodages et 1,96 Gio durant la première génération.
Ce sont des échantillons de mémoire physique disponible, pas une mesure exacte
ni une garantie du pic privé. Les journaux sont sous `artifacts/memory-*.jsonl`.
Le 19 novembre, la marge a chuté sous 1 Gio après démarrage Docker/WSL : aucune
nouvelle inférence n'a alors été lancée.

## Modèles installés et sources

- E5 : `model.safetensors`, 470 641 600 octets, empreinte vérifiée ; révision
  `614241f622f53c4eeff9890bdc4f31cfecc418b3`.
  Source : https://huggingface.co/intfloat/multilingual-e5-small
- Qwen léger : `qwen2.5:1.5b`, 986 061 892 octets déclarés par Ollama, Q4_K_M.
  Source : https://ollama.com/library/qwen2.5:1.5b

Les téléchargements ont été autorisés puis effectués séquentiellement : environ
1,46 Go de poids, plus les petits fichiers de tokenizer/configuration. Aucun nouveau
paquet Python n'a été nécessaire. Les empreintes et informations officielles sont
conservées dans `docs/checks/light-model-sources.json` et `light-downloads.json`.

Sur une autre machine, le téléchargement est explicite et ne lance pas d'inférence :

```powershell
& .\.venv\Scripts\python.exe scripts\download_light.py --confirm
```

## Choisir un profil

Depuis la racine du projet, ces commandes ne modifient que `MAINTIDOC_PROFILE`
dans `.env`, sans réécrire les secrets. Redémarrer uniquement FastAPI ensuite.

```powershell
# Profil léger
& .\.venv\Scripts\python.exe -m maintidoc.core.profile light

# Retour académique, exigeant au moins 5 Gio libres
& .\.venv\Scripts\python.exe -m maintidoc.core.profile academic
```

Ne pas copier des variables académiques de dimension/cache/collection dans un
profil léger : les valeurs dépendent du profil et sont vérifiées ensemble.
L'interface et `/health` affichent le profil courant. Les réponses de session sont
effacées lors d'un changement de profil ou d'identité.

## Résultats réels de la démonstration

- Deux PDF ingérés, trois passages indexés dans la collection légère.
- Question : « Quelle est la pression nominale de la pompe P-100 ? ».
- Réponse générée en français : « La pression nominale de la pompe fictive P-100
  est de 4 bars. » ; citation exacte du manuel pompe, version 1.0, page 1.
- Téléchargement authentifié de l'original vérifié octet par octet.
- Refus du manuel compresseur pour le technicien pompes : HTTP 404 ; liste filtrée.
- Question sur une température non documentée : abstention `unverified`, sans source.
- Réingestion par le scénario complet : aucun doublon des points.

Le premier essai proposait une citation exacte mais inutile de page 2. La sélection
de preuves a été corrigée puis le scénario complet a réussi avec la seule page 1.
Les citations restent des extraits exacts vérifiés côté serveur ; le choix
sémantique est contrôlé par le LLM et n'est pas une preuve formelle de fidélité.

Reproduire seulement si au moins 2,2 Gio sont disponibles et les services actifs :

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py
```

Le seuil cosine léger de 0,75 est un point de départ vérifié sur ces exemples,
pas un étalonnage scientifique. Aucune équivalence de qualité avec BGE n'est revendiquée.
La phase 2 n'est pas commencée.
