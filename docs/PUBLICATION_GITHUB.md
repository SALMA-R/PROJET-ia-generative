# Publication GitHub de MaintiDoc

État au 2 décembre 2026 : dépôt local existant, branche `main`, remote `origin`
vers `https://github.com/SALMA-R/MaintiDoc.git`. Le distant répond « Repository not
found » ; un dépôt privé sans authentification peut produire ce message. Vérifier
son existence et l'authentification avant toute publication.

## Contrôles préalables

```powershell
git status --short
git remote -v
git branch --show-current
& .\.venv\Scripts\python.exe scripts\audit_publication.py
```

Le contrôle inspecte les objets de fichiers de tout l'historique local accessible,
les fichiers suivis et les fichiers publics non commis. Il recherche les jetons
locaux connus, certains formats de clés et les chemins privés. Toute alerte doit
bloquer le push. Ne pas réécrire un historique contenant un secret sans plan de
révocation et accord explicite.

Le clone `PROJET ia generative` est conservé sur disque mais exclu du parent.
Ne pas ajouter de gitlink/sous-module par accident. Ne jamais forcer l'ajout de
`.env`, `.venv`, `data/private`, uploads, modèles, bases, logs et identifiants.
`.gitignore` ne retire pas rétroactivement les fichiers déjà suivis : le contrôle
porte donc aussi sur l'index et l'historique.

## Préparer et relire

```powershell
git add .gitignore .dockerignore .env.example .streamlit/config.toml README.md pyproject.toml src scripts tests docs infra
git diff --cached --stat
git diff --cached --check
git diff --cached
```

Message demandé : `Finalisation de MaintiDoc - Interface professionnelle et validation`.
Consulter `git log -1 --oneline` pour identifier le commit local. La génération
locale de modèles, les bases et les jetons ne doivent pas apparaître dans le commit.

## Push uniquement après confirmation

Rétablir l'accès au dépôt sans transmettre de jeton dans le chat ou dans un remote.
Une fois l'accès disponible et l'accord donné, analyser les références et le contenu
distant avant le push. S'il existe un historique distant non ancêtre du commit local,
s'arrêter pour préparer une intégration conservant les deux historiques.

```powershell
git fetch origin
# Vérifier les branches et l'ascendance avant cette commande :
git push origin main
```

Aucun push automatique, aucun `--force`, aucun remplacement aveugle du dépôt distant.
