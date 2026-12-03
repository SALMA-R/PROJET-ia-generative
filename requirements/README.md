# Dépendances et profils

Le chemin recommandé pour l’application complète est `application.txt`, complété
par `dev.txt` pour les tests. Les versions sont bornées par `constraints-all.txt`.
Le profil léger change les modèles et leurs collections ; ce n’est pas un second
environnement Python. Aucun de ces fichiers ne télécharge des poids de modèles.

| Fichier | Usage |
| --- | --- |
| `base.txt` et `pyproject.toml` | Configuration, HTTPX, installation éditable du paquet |
| `phase1.txt` | RAG textuel, FastAPI et Streamlit |
| `phase2.txt` | Phase 1, images et client MLflow |
| `phase3.txt` | Phase 2, LangGraph, MCP, SQLAlchemy, PostgreSQL et MinIO |
| `phase4.txt` | Phase 3 ; le bot Telegram réutilise HTTPX |
| `reranker.txt` | Phase 2 et stockage SQL/alembic nécessaire au suivi MLflow local |
| `application.txt` | Assemblage des profils reranker et phase 4 |
| `dev.txt` | pytest et Ruff |
| `demo.txt` | Génération facultative de PDF synthétiques avec ReportLab |
| `ui-visual.txt` | Playwright facultatif ; utilise Edge déjà installé |
| `training.txt` | Ancienne option PEFT/datasets/accelerate, isolée ; inutile pour la boucle actuelle du reranker |
| `*.lock.txt` | Instantanés historiques de reproductibilité, pas des profils à installer simultanément |
| `constraints-all.txt` | Contraintes de versions, y compris options historiques ; n’installe aucun paquet à lui seul |

Les imports directs du bot sont HTTPX : `python-telegram-bot` a été retiré du
profil d’installation actif. Aucune bibliothèque locale n’a été désinstallée.
SQLAlchemy est déclaré explicitement pour la phase 3, qui l’importe directement.
Les dépendances transitives ne sont pas supprimées simplement parce que le code
MaintiDoc ne les importe pas directement.

Depuis la racine du projet :

```powershell
& .\.venv\Scripts\python.exe -m pip install -c requirements\constraints-all.txt -r requirements\application.txt -r requirements\dev.txt
& .\.venv\Scripts\python.exe -m pip check
```

L’installation n’est pas nécessaire sur un environnement déjà compatible.
