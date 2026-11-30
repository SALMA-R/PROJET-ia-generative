# Guide de démonstration devant le professeur

Durée suggérée : 8 à 12 minutes. Machine Windows, Python 3.13, ports 8003 et 8503.

## Ce qui est démontrable sans modèle

1. Lancer `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1`.
2. Ouvrir http://127.0.0.1:8503 et http://127.0.0.1:8003/docs.
3. Se connecter avec un jeton **pompes** (fichier privé `artifacts/demo-credentials.json`,
   ne pas l'afficher à l'écran ni le copier dans un support).
4. Tableau de bord : compteurs et santé SQL. Dire clairement si Qdrant/Ollama sont absents.
5. Maintenance : `DEMO-P100`, historique MCP, brouillon, refus sans case cochée,
   approbation explicite, ticket créé, seconde approbation idempotente.
6. Compte **compresseurs** : pas d'accès au workflow pompes.

## Ce qui nécessite RAM et services

RAG réel : Qdrant + Ollama + profil léger + au moins 2,2 Gio libres.
Question : « Quelle est la pression nominale de la pompe fictive P-100 ? »
Les 4 bars viennent du PDF **synthétique**. Sans source, le système s'abstient.

## Formulations à éviter

- Ne pas présenter CLIP/VLM/reranker comme validés s'ils sont désactivés.
- Ne pas présenter les 150 fiches comme une campagne expérimentale relue.
- Ne pas prétendre qu'un ticket agit sur un équipement industriel.
- Ne pas afficher de jetons, mots de passe ou liaisons Telegram.

## Preuves à citer

Tests pytest du 25 novembre (183 réussis, 7 ignorés), rapports V1 à V4,
`docs/LIMITES_SECURITE.md`.
