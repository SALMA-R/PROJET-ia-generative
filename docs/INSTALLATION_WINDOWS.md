# Installation et lancement Windows

Depuis la racine existante `projet ia generative`, Python 3.13. Ne pas recréer
le projet ni supprimer `.venv`. Les commandes ci-dessous ne téléchargent aucun poids.

```powershell
& .\.venv\Scripts\python.exe --version
& .\.venv\Scripts\python.exe -m pip check
# Seulement si les dépendances applicatives manquent :
& .\.venv\Scripts\python.exe -m pip install -c requirements\constraints-all.txt -r requirements\application.txt
& .\.venv\Scripts\python.exe scripts\check_application.py
```

Les contraintes conservent les versions résolues ; les dépendances nouvellement
installées le 23 novembre figurent dans le rapport V4. Aucun service payant requis.
Si l'activation PowerShell est bloquée, utiliser directement `python.exe` comme ici.

## Démonstration des tickets sans modèle ni Docker

Les identifiants existants sont conservés. Sur une nouvelle installation seulement,
si `configs/demo-users.json` ET `artifacts/demo-credentials.json` sont absents :

```powershell
& .\.venv\Scripts\python.exe scripts\setup_demo.py
```

Le script refuse tout écrasement. Copier `.env.example` vers `.env` seulement
si `.env` n'existe pas. Ne jamais publier les jetons.

Sur un clone neuf seulement, si les deux PDF ET le manifeste de démonstration
n'existent pas encore, générer le corpus synthétique avec
`& .\.venv\Scripts\python.exe scripts\create_demo_pdfs.py`. Sur ce PC les trois
fichiers sont déjà présents : ne pas les régénérer.

```powershell
# Lanceur avec garde RAM, réutilisation des ports et journaux sans fenêtre supplémentaire :
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

Interface : **http://127.0.0.1:8503** ; backend : **http://127.0.0.1:8003**.
Les modèles multimodaux sont désactivés par ce lanceur. SQLite et les objets locaux
ne remplacent pas la validation PostgreSQL/MinIO : c'est un mode de démonstration.
L’option `-LocalQdrant` utilise le moteur Qdrant persistant local ; Docker n’est
pas nécessaire pour ce parcours. Omettre cette option sélectionne la configuration
serveur, qui doit être prête séparément.

Alternative manuelle, un terminal par application (ne pas doubler le lanceur) :

```powershell
& .\.venv\Scripts\python.exe scripts\setup_maintenance.py
$env:MAINTIDOC_VLM_ENABLED='false'
$env:MAINTIDOC_MM_CLIP_ENABLED='false'
$env:MAINTIDOC_MM_RERANKER_ENABLED='false'
$env:MAINTIDOC_QDRANT_LOCAL_PATH='data/private/qdrant-demo'
& .\.venv\Scripts\python.exe -m uvicorn maintidoc.api.full_app:app --host 127.0.0.1 --port 8003 --workers 1
```

```powershell
$env:MAINTIDOC_APP_API_URL='http://127.0.0.1:8003'
$env:MAINTIDOC_UI_DEMO_LOGIN='true'
& .\.venv\Scripts\python.exe -m streamlit run src\maintidoc\ui\full_app.py --server.address 127.0.0.1 --server.port 8503 --server.headless true --browser.gatherUsageStats false
```

## RAG textuel réel, uniquement après vérification RAM

Le profil léger V1 conserve E5-small/Qwen2.5:1.5b. La garde requiert au moins
2,2 Gio avant chaque chargement ; Docker/WSL peut consommer cette marge après
démarrage. Fermer les applications inutilisées après sauvegarde, éventuellement
redémarrer Windows. Ne pas fermer automatiquement de processus système.

```powershell
# Alternative facultative au moteur Qdrant local, avec marge RAM suffisante :
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe" -WindowStyle Hidden
docker info
docker compose -f infra\docker\compose.qdrant.yml up -d
Invoke-RestMethod http://127.0.0.1:6333/collections
```

Dans un autre terminal, seulement si Ollama ne répond pas déjà :

```powershell
$env:OLLAMA_NUM_PARALLEL='1'
$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:OLLAMA_KEEP_ALIVE='0'
ollama serve
```

```powershell
ollama list
& .\.venv\Scripts\python.exe scripts\check_application.py
# Lire l'aide des scripts existants avant sélection des comptes/options :
& .\.venv\Scripts\python.exe scripts\smoke_v1.py --help
& .\.venv\Scripts\python.exe scripts\ingest_local.py --help
# Seulement si les ressources et services sont prêts :
# & .\.venv\Scripts\python.exe scripts\smoke_v1.py --api http://127.0.0.1:8003
```

Ne lancer aucune commande de téléchargement sans accord. Les collections E5 et
BGE-M3 restent distinctes. V1 historique : API 8000/UI 8501 ; V2 optionnelle :
8001/8502 ; application complète : 8003/8503. Un seul backend est recommandé.

## PostgreSQL, MinIO, Qdrant et conteneurs

Ne pas démarrer ce profil avec 2 Gio libres. Prévoir plusieurs Gio pour Docker
en plus des applications et modèles ; une machine plus grande est préférable.
Le Compose complet emploie des **volumes distincts** du Compose V1 : pas de
migration automatique de ses index ni de copie des fichiers vers MinIO.

Renseigner dans `.env` trois valeurs privées : `MAINTIDOC_DB_PASSWORD`,
`MAINTIDOC_MINIO_USER`, `MAINTIDOC_MINIO_PASSWORD`. Utiliser un mot de passe
aléatoire alphanumérique pour éviter les caractères réservés dans l'URI PostgreSQL.

```powershell
docker compose --env-file .env -f infra\docker\compose.full.yml --profile data config --quiet
docker compose --env-file .env -f infra\docker\compose.full.yml --profile data up -d
```

Pour connecter le backend Windows à ces services, définir avant son démarrage :

```powershell
# Remplacer le marqueur uniquement par votre valeur privée :
$env:MAINTIDOC_APP_DATABASE_URL='postgresql+psycopg://maintidoc:VOTRE_SECRET@127.0.0.1:5432/maintidoc'
$env:MAINTIDOC_APP_OBJECT_BACKEND='minio'
$env:MAINTIDOC_APP_MINIO_ENDPOINT='127.0.0.1:9000'
# Définir également MAINTIDOC_APP_MINIO_ACCESS_KEY et MAINTIDOC_APP_MINIO_SECRET_KEY.
& .\.venv\Scripts\python.exe scripts\setup_maintenance.py
```

Ces marqueurs ne sont pas des identifiants opérationnels. Pour conteneuriser les
applications : profil `app`, commande `up -d --build` après examen des volumes et
ressources. Cela télécharge des images et installe les dépendances, pas des modèles.
Profil optionnel `tracking` pour l'interface MLflow, port 5000. Le client MLflow
SQLite de la phase 2 fonctionne indépendamment de ce serveur.

La construction Linux et les conteneurs n'ont pas été validés lors du développement
du 23 novembre. Ne pas les présenter comme une recette de production testée.
Le registre MinIO est Quay ; vérifier les digests et mises à jour avant déploiement.

## Telegram

Créer soi-même un bot auprès de BotFather. Copier sans écrasement
`configs/telegram-bindings.example.json` vers `configs/telegram-bindings.json` et
associer un identifiant Telegram NUMÉRIQUE à un jeton MaintiDoc personnel existant.
Ce fichier est privé et ignoré par Git. Définir le véritable jeton dans
`MAINTIDOC_APP_TELEGRAM_TOKEN` dans `.env`. Sans ce jeton, FastAPI et Streamlit
continuent normalement (`GET /telegram/status` l'indique). Pour activer le polling
intégré à l'API, ajouter aussi `MAINTIDOC_APP_TELEGRAM_ENABLE=true`. Alternative :

```powershell
& .\.venv\Scripts\python.exe -m maintidoc.bots.telegram
```

Un seul poller par bot. Conversations privées uniquement. Aucun bot n'a été
contacté pendant les tests locaux ; les tests réseau nécessitent ces identifiants.

## Tests reproductibles sans modèle

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m pip check
```

Les tests réels optionnels sont ignorés par défaut. Pour PostgreSQL/MinIO, utiliser
uniquement une base/bucket de TEST et activer les variables décrites dans
`tests/phase4/test_external_data_services.py` ; ces tests écrivent des données fictives.
