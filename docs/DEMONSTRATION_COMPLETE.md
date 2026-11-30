# Démonstration reproductible

## Parcours sans IA — démontrer le vrai graphe et MCP

1. Suivre [le guide Windows](INSTALLATION_WINDOWS.md). Lancer l'application complète.
2. Ouvrir `http://127.0.0.1:8503`, utiliser son compte pompes existant.
3. Onglet **Maintenance** : consulter `DEMO-P100`, historique fictif exact via MCP.
4. Préparer un ticket « Inspection fictive » avec une description explicite DEMO.
5. Vérifier `awaiting_approval`, le contenu et l'empreinte ; aucun ticket créé.
6. Annuler et vérifier que la création est refusée. Préparer un autre brouillon.
7. Approuver explicitement le second ; vérifier le ticket dans la liste.
8. Répéter la décision de création : identifiant de ticket inchangé.
9. Essayer le compte compresseurs : aucun accès au workflow du compte pompes.

Scénario CLI, avec jeton lu localement sans affichage :

```powershell
$credentials = Get-Content artifacts\demo-credentials.json -Raw | ConvertFrom-Json
$env:MAINTIDOC_SMOKE_TOKEN = $credentials.technicien_pompes
# Annule le brouillon par défaut ; n'approuve aucun ticket :
& .\.venv\Scripts\python.exe scripts\smoke_agent.py
# Cette option est votre approbation explicite d'un ticket FICTIF au contenu fixé dans le script :
& .\.venv\Scripts\python.exe scripts\smoke_agent.py --approve-demo-ticket
Remove-Item Env:\MAINTIDOC_SMOKE_TOKEN
```

## Parcours RAG réel — prérequis distincts

Qdrant/Ollama disponibles, cache E5-small et Qwen1.5b réellement installés,
profil léger actif, RAM libre supérieure à la garde après démarrage des services.
Les deux PDF synthétiques existants portent les métadonnées pompes/compresseurs.
Avec le backend complet, lancer uniquement lorsque les ressources sont suffisantes :

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py --api http://127.0.0.1:8003
```

Ce script ingère les deux PDF, vérifie la génération, les citations, les ACL et
l'abstention. Il n'a pas été exécuté avec modèle pendant cette reprise.
Question : **« Quelle est la pression nominale de la pompe fictive P-100 ? »**
Vérifier réponse française, citation page 1 et original, refus entre groupes,
abstention sur une température non documentée. Les 4 bars sont une valeur du
manuel synthétique, jamais un diagnostic industriel.

Le résultat du 17 novembre constitue une preuve historique ; la nouvelle exécution
ne doit être déclarée réussie qu'après ses propres contrôles. Ne pas lancer ce
parcours si le garde mémoire refuse le chargement.

## Parcours multimodal réel — non acquis pendant cette reprise

Obtenir l'accord pour CLIP/SmolVLM/reranker, des PDF réellement illustrés et leurs
annotations, puis activer les caches vérifiés, un modèle à la fois. Les deux PDF V1
ne contiennent aucune figure : ne pas présenter leurs rendus de pages comme des
figures extraites. Les tests illustrés actuels emploient des fixtures synthétiques.
La qualité visuelle/française et les métriques doivent ensuite être mesurées.
