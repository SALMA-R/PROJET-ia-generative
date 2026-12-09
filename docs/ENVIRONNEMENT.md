# Diagnostic initial — 17 novembre 2026

Un audit ultérieur de la préparation, avec correction du chargement de
`.env.example` et exécution de pytest, figure dans
[AUDIT_PREPARATION.md](AUDIT_PREPARATION.md). Les résultats ci-dessous décrivent
le contrôle initial ; le rapport `checks/preparation-audit.json` conserve l'audit.

## Inspection et ressources

Le dossier `C:\Users\ASUS\Desktop\projet ia generative` était vide à l'inspection.
Aucun fichier existant n'a été supprimé. Aucun PDF ni fichier AGENTS.md n'a été trouvé.
Les exigences de la demande sont utilisées provisoirement ; déposer les PDF du
professeur dans `data/professor/` avant l'analyse des consignes de phase 1.

| Élément | Observation réelle |
| --- | --- |
| OS | Windows 11 Famille |
| Terminal | Windows PowerShell 5.1 |
| Python | 3.13.15 x64 ; seul interpréteur listé par `py -0p` |
| pip | 26.2.1 |
| CPU | AMD Ryzen 7 8845HS, 8 cœurs, 16 threads |
| Mémoire utilisable | 15,29 Gio (environ 16 Go installés) |
| Mémoire libre | Environ 1,09 à 1,26 Gio pendant les diagnostics ; valeur fluctuante |
| GPU détecté | AMD Radeon 780M intégrée ; aucune hypothèse d'accélération CUDA |
| Disque C: libre | Environ 375,2 Gio |
| Ollama | Client 0.33.2 installé ; API 127.0.0.1:11434 inaccessible |
| Docker | Client 29.8.2 installé ; moteur Docker Desktop Linux inaccessible |
| Compose | 5.5.1 installé |
| Environnement virtuel | `.venv` créé avec Python 3.13.15 ; paquets système isolés |

## Vérifications réalisées

- Inspection du dossier et recherche de PDF et de consignes locales.
- Versions des exécutables et diagnostic matériel en lecture seule.
- Création de `.venv`, build et installation éditable de `maintidoc==0.1.0`.
- Installation du socle et des outils de développement seulement ; import de la
  configuration, lecture TOML et `pip check` réussis.
- Résolution pip cumulée de toutes les phases avec l'option entraînement : code 0.
  Disponibilité de wheels vérifiée, sans installer les paquets futurs ni modèles.
- Ruff (lint et format) et compilation des 17 fichiers Python : codes 0 après
  correction du formatage et des BOM générés initialement par PowerShell 5.1.
- Parse syntaxique PowerShell et cohérence des fichiers de configuration : voir
  le relevé final dans `docs/checks/final-checks.json`.
- Diagnostic des services : code 1 attendu, car les deux serveurs sont arrêtés.

Les preuves sont conservées dans `docs/checks/`. Aucun test métier n'a été lancé :
aucune des quatre phases n'est implémentée. Aucun score d'évaluation n'est annoncé.

## Erreurs et limites expliquées

1. Le premier diagnostic sous restrictions ne trouvait pas Python et refusait
   les lectures CIM et de certains répertoires. Une vérification autorisée hors
   bac à sable a confirmé les installations. Ce n'était pas une absence de Python.
2. `ollama list` et `/api/version` échouent par refus de connexion : Ollama est
   installé mais aucun serveur n'écoute sur le port local au moment du contrôle.
3. `docker info` échoue sur le pipe `dockerDesktopLinuxEngine` absent : le moteur
   Linux de Docker Desktop n'est pas disponible. Le fonctionnement Docker/WSL2
   ne peut pas être déclaré validé. Le démarrage et le contrôle restent à faire.
4. Le journal de simulation pip peut contenir `NativeCommandError` émis par
   PowerShell 5.1 pour un avis de mise à jour écrit sur stderr ; pip a terminé
   avec code 0 et généré son rapport. Aucune mise à jour globale n'a été effectuée.
5. La mémoire libre est insuffisante pour lancer confortablement les modèles
   prévus. Fermer les applications inutiles et mesurer chaque composant avant
   de démarrer la phase 1. Aucune garantie de latence n'est formulée.
6. Une simulation de reconstruction éditable hors ligne ne disposait pas de
   setuptools dans `.venv` (il est fourni au build dans un environnement isolé).
   Le contrôle a été adapté à son objectif : vérifier hors ligne les versions
   réellement installées via `prep.lock.txt`, sans reconstruire le paquet.

## Relancer les contrôles

Depuis la racine :

```powershell
& .\.venv\Scripts\python.exe scripts\check_environment.py
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m ruff check src scripts
& .\.venv\Scripts\python.exe -m ruff format --check src scripts
& .\.venv\Scripts\python.exe -m compileall -q src scripts

# Après démarrage manuel d'Ollama et Docker Desktop seulement :
& .\.venv\Scripts\python.exe scripts\check_environment.py --services
```

La préparation s'arrête ici. Attendre l'instruction de commencer la phase 1.
