# Préparation de publication GitHub

Aucun dépôt distant n'a été créé et aucun fichier n'a été publié. La racine actuelle
ne contient pas de dépôt Git reconnu lors de l'audit du 23 novembre.

Avant publication : relire README, rapports et licences des dépendances ; remplacer
les seules valeurs d'exemple nécessaires, garder les secrets dans les fichiers privés.
`.gitignore` exclut `.env`, jetons, liaisons Telegram réelles, modèles, données,
volumes, logs et expériences. `.dockerignore` exclut aussi les secrets du contexte de build.

```powershell
git init
git status --short
# Ajouter explicitement le code/documentation/configurations publiques :
git add README.md pyproject.toml .gitignore .dockerignore .env.example .github src scripts tests requirements infra docs evaluation configs/prompts configs/telegram-bindings.example.json
git add data models/.gitkeep logs/.gitkeep artifacts/.gitkeep
git diff --cached --stat
git diff --cached
git status --ignored --short
```

Inspecter les rapports JSON : aucune donnée privée ou sortie d'outil contenant un
jeton ne doit être ajoutée. Si un secret a été publié, le révoquer, pas seulement
le masquer dans un commit suivant. Ne pas ajouter `artifacts/`, `.venv/`, `models/`,
`configs/demo-users.json` ou `configs/telegram-bindings.json` de force.

Après validation humaine de l'index : commit et création manuelle d'un dépôt privé
initialement, puis configuration de `origin`. Le push est une publication externe
et nécessite votre décision explicite ; il n'est pas effectué ici.
