# Exécution GPU et expérimentations de MaintiDoc

Procédure préparée le 10 décembre 2026. Aucun téléchargement de poids ni entraînement
n’a été exécuté pendant la correction. Les chemins GPU sont développés, mais leur
exécution CUDA réelle reste non validée sur ce PC Windows équipé de PyTorch CPU.

## Choix matériel et limites

Le cahier des charges P, p. 8 propose un GPU de 24 Go comme hypothèse initiale à
benchmarker. Le worker Qwen académique demande 20 Gio de VRAM libres avant les
poids, au moins 8 Gio de RAM libres côté parent et un contexte borné. Prévoir
plutôt une machine avec 24–32 Go de RAM hôte et assez de disque pour le cache et sa
copie de travail. Ces seuils de refus ne constituent pas une garantie de capacité.

Le modèle cible reste [Qwen2.5-VL-7B-Instruct](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct).
[SmolVLM-500M-Instruct](https://huggingface.co/HuggingFaceTB/SmolVLM-500M-Instruct)
est une alternative de démonstration, pas une validation équivalente du modèle
académique ni de la qualité en français industriel. Le profil CPU léger exige
5 Gio de RAM libres ; il n’est pas activé sur le PC disposant d’environ 3 Gio.

[Colab](https://research.google.com/colaboratory/faq.html) peut fournir un GPU,
mais sa disponibilité et son type ne sont pas garantis. Un GPU T4 de 16 Go ne
satisfait pas le seuil du Qwen académique FP16 retenu. Utiliser une ressource
académique adaptée si le préflight échoue. Aucun service payant n’est requis par
cette procédure. Colab est utilisé pour du calcul interactif et des expériences,
pas pour exposer un serveur web ou un tunnel contournant ses restrictions.

## Exporter uniquement le code autorisé

Dans PowerShell, à la racine MaintiDoc :

```powershell
& .\.venv\Scripts\python.exe scripts\prepare_gpu_bundle.py --output artifacts\maintidoc-gpu-code.zip
```

L’archive contient les sources, scripts, tests, dépendances et prompts publics.
Elle exclut `.env`, `.git`, `.venv`, les jetons, PDF, bases privées, poids et
captures. Vérifier son manifeste avant un transfert manuel. Ne transférer les
annotations, photos et documents autorisés qu’après revue de leur confidentialité.
Aucun téléversement externe n’a été réalisé ici.

## Préflight dans un notebook ou une VM GPU

Après décompression, utiliser la racine du code, puis vérifier :

```python
import sys
import torch

assert sys.version_info[:2] == (3, 13), (
    "Le projet requiert Python 3.13 ; choisir un runtime compatible."
)
assert torch.cuda.is_available(), "CUDA indisponible : arrêt, aucun repli CPU lourd."
print(sys.version, torch.__version__, torch.version.cuda)
print(torch.cuda.get_device_name(0))
print(torch.cuda.mem_get_info())
```

Le runtime Colab disponible peut ne pas respecter Python 3.13 : ne pas contourner
`requires-python`, utiliser alors une VM académique compatible. Faire d’abord un
`pip install --dry-run -r requirements/gpu.txt` ; conserver un PyTorch CUDA
compatible avec le pilote. `requirements/gpu.txt` évite de forcer la roue CPU de
Windows. Après résolution autorisée, installer ce profil et le paquet éditable,
exécuter `pip check`, puis conserver `pip freeze` comme lock du run GPU.
Le lock Windows CPU ne valide pas une installation Linux/CUDA.

La RAM Linux et la limite cgroup v2 sont mesurées. La VRAM est vérifiée dans chaque
worker avant les poids. Les workers sont successifs, hors ligne, sans code distant
et sans repli silencieux de CUDA vers CPU. Les minima de RAM/VRAM interrompent un
run insuffisamment doté.

## Acquisition future, uniquement après accord

Ces commandes ne sont pas exécutées par la présente mission. Examiner d’abord
le plan et les licences des dépôts officiels, les révisions et le volume requis :

```text
python scripts/prepare_phase2_models.py --target vlm-light
python scripts/prepare_phase2_models.py --target vlm-academic
python scripts/prepare_phase2_models.py --target clip-text
python scripts/prepare_phase2_models.py --target clip-image
python scripts/prepare_phase2_models.py --target reranker
```

Sans `--execute`, aucun téléchargement. Après accord explicite, ajouter
`--execute` pour **un seul modèle à la fois**, puis vérifier le manifeste et les
empreintes. Les caches non vides ne sont pas écrasés. L’outil copie seulement les
poids Safetensors et ressources déclaratives ; les modèles s’exécutent ensuite
avec `local_files_only=True` et `trust_remote_code=False`.

## Tests des vrais encodeurs et VLM

Sur le runtime autorisé, avec les caches présents :

```python
import os

os.environ["MAINTIDOC_TEST_DEVICE"] = "cuda"
os.environ["MAINTIDOC_TEST_CLIP"] = "1"
# python -m pytest tests/phase2_clip_real -q
# Puis, séparément :
os.environ["MAINTIDOC_TEST_VLM"] = "1"
os.environ["MAINTIDOC_TEST_VLM_PROFILE"] = "light"  # academic pour le cache Qwen autorisé
# python -m pytest tests/phase2_vlm_real -q
```

Le test CLIP vérifie dimensions et normalisation ; le test VLM examine une
abstention structurée sur une image blanche synthétique. **Ces tests ne valident
pas la qualité sur de vraies photographies industrielles.** Préparer ensuite des
photos autorisées, figures, textes, qrels et attendus revus humainement. Activer
les variables `MAINTIDOC_VLM_DEVICE=cuda`, `MAINTIDOC_MM_CLIP_DEVICE=cuda` et
`MAINTIDOC_MM_RERANKER_DEVICE=cuda` dans un environnement complet autorisé ; les
activations restent explicites. Le pipeline textuel E5/Ollama exige ses services
propres : un test isolé de VLM n’est pas un RAG complet ni un serveur Colab public.

## Adaptation réelle du reranker

Constituer 800 à 1 500 triplets revus à partir de documents autorisés : question,
positif et négatif difficile. Utiliser les contrats `training/triplets.py` ; les
sources/pages/hash/groupes, revue humaine et statut synthétique doivent être
exacts. Préserver les splits par document ou famille et le test final gelé.

```text
python scripts/prepare_reranker_data.py --input data/private/triplets-verifies.jsonl --output data/training/reranker-v1 --split-by document
python scripts/train_reranker.py --dataset data/training/reranker-v1 --output artifacts/reranker-gpu-run1 --device cuda
```

La seconde commande est un **dry-run**, sans entraînement. Après accord de calcul
et préflight réussi uniquement, relancer avec `--execute`. La sortie doit être un
nouveau dossier. La sélection du checkpoint utilise la validation, jamais le test.
Les expériences sont suivies dans MLflow SQLite sous `artifacts/`, sans secrets.

Produire ensuite un benchmark de test revu avec de vrais pools de recherche gelés
(`pool_origin=retrieval`) et correspondance aux passages du corpus partitionné.
Des classements fabriqués ou les seuls triplets ne remplacent pas ce benchmark.

```text
python scripts/evaluate_reranker.py --benchmark data/private/test-recherche-gele.json --dataset data/training/reranker-v1 --allow-inference --original-cache models/mmarco-minilm-reranker --adapted-cache CHEMIN_CHECKPOINT_SELECTIONNE --device cuda --track --output artifacts/evaluation/reranker-comparison.json
```

Remplacer le chemin du checkpoint par celui enregistré dans `selection.json`.
Sans reranker, initial et adapté doivent partager les mêmes candidats autorisés
et jugements. La page Évaluation ne publie les métriques que pour des modèles
réellement exécutés sur un benchmark non synthétique et tenu à l’écart. Tant que
ces conditions ou les données manquent : **Non évalué**.

## Pièces à conserver pour les livrables

Révisions du code et des modèles, locks, provenance du corpus, splits/hash,
checkpoint, run MLflow, qrels, classements, sorties Pydantic et citations vérifiées.
Mesurer nDCG@5/MRR@10, soutien des citations, abstention, p50/p95, RAM/VRAM et temps
GPU sur un jeu déclaré. Un succès logiciel ou un seul smoke n’est pas une mesure
de performance générale. Les 150 gabarits actuels restent à revoir et à exécuter.
