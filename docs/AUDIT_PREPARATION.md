# Audit de préparation — 17 novembre 2026

Contrôle réalisé avant la phase 1, sans démarrer les services, installer de
dépendances supplémentaires, télécharger de modèles ou développer de fonctionnalité.
Les relevés bruts sont dans `checks/preparation-audit-before.json` et
`checks/preparation-audit.json`. Les autres rapports de préparation sont historiques.

## Correction effectuée

Le chargement de `.env.example` échouait avec deux erreurs `literal_error` :
`MAINTIDOC_EMBEDDING_DIMENSION=1024` et
`MAINTIDOC_REQUIRE_TICKET_APPROVAL=true` arrivaient comme chaînes de caractères
dans des champs respectivement `Literal[1024]` et `Literal[True]`.

Deux validateurs de configuration convertissent désormais uniquement les valeurs
textuelles attendues. La dimension reste imposée à 1024 et l'approbation humaine
reste obligatoire. Le script de diagnostic vérifie désormais aussi la présence
et le chargement de `.env.example`, pour détecter ce problème à l'avenir.

Contrôles directs après correction : le fichier exemple est accepté ; les valeurs
`false`, `0`, `no` et `False` pour l'approbation sont refusées, ainsi que `768`
comme chaîne ou entier pour la dimension. Ce sont des vérifications ponctuelles,
pas des tests pytest ajoutés au projet.

## Résultats

| Vérification | Résultat réel | Action nécessaire |
| --- | --- | --- |
| `.venv` | OK : Python 3.13.15 64 bits, préfixe isolé, pip local | Aucune |
| Dépendances installées | `pip check` : code 0 ; aucune incompatibilité Python ou contrainte détectée | Aucune |
| Relevé des versions installées | Simulation hors ligne de `prep.lock.txt` : code 0 | Aucune |
| Paquet MaintiDoc | Import des 17 modules Python réussi | Aucune |
| Syntaxe Python | `compileall` : code 0 | Aucune |
| Ruff | Lint et format : codes 0 | Aucune |
| Pytest | Code 5, 0 test collecté | Ajouter les tests avec les futures fonctionnalités ; aucun résultat de test réussi revendiqué |
| `.env.example` | Chargement corrigé et vérifié, aucune clé inconnue | Aucune ; `.env` local facultatif et actuellement absent |
| Secrets | Les quatre champs sensibles sont vides ; aucune URL avec identifiants ni clé privée | Aucune |
| Structure | 55 fichiers/dossiers requis contrôlés : aucun absent | Aucune |
| VS Code / PowerShell | JSON VS Code valide ; script bootstrap sans erreur de syntaxe | Aucune |
| Protection Git | Règles `.venv`, `.env` et caches présentes | Aucune ; aucun dépôt Git initialisé pour cet audit |
| Ollama | Client 0.33.2 accessible ; API locale refusée, WinError 10061 | Démarrer Ollama puis revérifier `/api/version` |
| Docker Desktop | Client 29.8.2 accessible ; contexte `desktop-linux` présent, moteur Linux inaccessible | Démarrer Docker Desktop et attendre le moteur, puis `docker info` |
| Docker Compose | `docker compose version` : code 0, version 5.5.1 | Exécution de conteneurs à vérifier une fois le moteur disponible |
| PDF du professeur | Aucun trouvé | Déposer les consignes dans `data/professor/` |
| Mémoire | Environ 1,2 Gio libre sur 15,29 Gio utilisables au début de l'audit ; valeur fluctuante | Libérer de la RAM avant modèles et services |
| Dépendances futures | Instantané de 149 distributions cohérent avec contraintes et tags Windows/Python | Imports, modèles et performances à vérifier dans chaque phase |

Le diagnostic simple termine avec code 0. Le diagnostic `--services` termine
avec code 1 tant que Docker et Ollama restent inaccessibles. L'absence de processus
Docker/Ollama détectés est cohérente avec ces refus ; aucun serveur n'a été lancé.

## Relancer

Depuis la racine, dans PowerShell :

```powershell
& .\.venv\Scripts\python.exe scripts\check_environment.py
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m ruff check src scripts
& .\.venv\Scripts\python.exe -m ruff format --check src scripts
& .\.venv\Scripts\python.exe -m compileall -q src scripts
& .\.venv\Scripts\python.exe -m pytest

# Après démarrage manuel des applications Ollama et Docker Desktop :
Invoke-RestMethod -Uri http://127.0.0.1:11434/api/version
docker info
docker compose version
& .\.venv\Scripts\python.exe scripts\check_environment.py --services
```

La phase 1 reste non commencée. Aucune fonctionnalité prévue n'a été modifiée.
