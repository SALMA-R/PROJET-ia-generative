# Refonte professionnelle de la connexion MaintiDoc

Validation du 10 décembre 2026, branche `refonte-conformite-professeur`.
Travail effectué exclusivement dans le workspace MaintiDoc ; aucun push GitHub.

## Périmètre et corrections

L’ancien accueil affichait une connexion large et des éléments de navigation
avant une validation explicite de l’identité. Il est remplacé par une page dédiée :

- À gauche, identité MaintiDoc sur dégradé bleu nuit, titre, quatre fonctionnalités,
  illustration industrielle et pied de page. Cette partie occupe 45 % sur ordinateur.
- À droite, formulaire centré sur fond blanc, limité à 420 px : compte, jeton masqué,
  bouton « Se connecter », erreurs françaises et configuration avancée repliable.
- Sur mobile, identité compacte et formulaire unique. Les styles de connexion sont
  isolés des styles de l’assistant ; aucune refonte de ses trois colonnes.
- La barre latérale n’est construite qu’après une authentification acceptée.
- L’adresse API mal formée produit un message lisible et ne fait plus planter la connexion.
- Les valeurs initiales Streamlit ne concurrencent plus l’état de session, évitant
  l’avertissement de valeur par défaut dupliquée pendant la redirection.

L’illustration `login-industrial.svg`, le logo et les pictogrammes sont des dessins
vectoriels originaux réalisés pour le projet, sans image tierce téléchargée.
L’illustration est décorative : elle ne représente aucune analyse ni mesure réelle.
Les fichiers SVG sont inclus dans les données du paquet Python.

## Authentification et sessions

Le sélecteur de démonstration remplit le champ masqué à partir du fichier privé
existant. Il n’accorde aucun droit. Le clic « Se connecter » appelle le véritable
endpoint FastAPI `/me` avec le jeton ; une réponse d’identité cohérente est requise.
La session reconnue est liée à l’adresse API et à l’empreinte du jeton.

L’identité est recontrôlée à chaque réexécution de l’interface. Refus, déconnexion
ou changement de compte effacent les photographies, conversations, sources et
brouillons privés de la session. Un changement de droits invalide également le
contexte. Les autorisations métier restent contrôlées par le backend existant.
Une connexion réussie ouvre directement l’assistant multimodal à trois colonnes.

Le jeton reste masqué par défaut ; le bouton œil natif fonctionne. Les captures
publiables ont été prises avant toute saisie ou sélection de compte.
Le texte « Accès protégé · droits vérifiés côté serveur » décrit l’authentification,
pas un chiffrement TLS : la démonstration reste sur HTTP local.

## Résultats réellement observés

| Vérification | Résultat |
| --- | --- |
| Suite complète `pytest -q` | 231 réussis, 0 échec, 7 ignorés, 10 sous-tests réussis ; 206,23 s |
| Nouveaux tests de connexion | 14 cas, inclus dans les 231 ; HTTP simulé explicitement |
| `ruff check .` | Réussi |
| `ruff format --check .` | Réussi, 195 fichiers Python conformes |
| `pip check` dans `.venv` | Aucune dépendance cassée |
| Edge installé, authentification FastAPI réelle | Réussi pour les trois comptes DEMO |
| Jeton invalide dans Edge | Refus en français, aucune navigation privée |
| Bouton afficher/masquer du jeton | Vérifié dans Edge |
| Déconnexion réelle | Retour à la connexion, jeton vidé |
| Changement réel pompes → compresseurs | Nouvelle authentification et suppression de la question non envoyée |
| Six pages avec AppTest et HTTP local réel | Affichage sans exception, source PDF autorisée et isolation documentaire vérifiées |
| HTTP Streamlit, Swagger, santé maintenance | 200 ; mode Qdrant déclaré `local` |
| Navigateur visible | Page ouverte et inspectée dans Brave, version ordinateur et fenêtre compacte |

Les nouveaux tests AppTest couvrent : absence de navigation avant validation,
jeton saisi mais non soumis, trois comptes de démonstration, refus, champ vide,
indisponibilité ou réponse incorrecte du service d’identité, déconnexion,
changement de groupe, révocation et deux adresses API mal formées.
Les anciennes fixtures cliquent désormais sur « Se connecter » ; leurs assertions
métier et de sécurité sont conservées. Le test d’effacement exige maintenant
l’absence complète du dictionnaire de conversations de l’ancienne identité.

Les sept tests ignorés concernent le serveur Qdrant distant, BGE-M3, l’inférence
Ollama, CLIP réel, VLM réel, PostgreSQL et MinIO. Ils ne sont pas comptés comme
réussis. Le test Qdrant distant ignoré ne remet pas en cause le fonctionnement du
moteur Qdrant local utilisé par l’application.

L’avertissement AppTest « missing ScriptRunContext » est lié à l’exécution de son
lanceur hors session navigateur. Ce n’est pas une exception de l’application.
Aucun test n’a été supprimé ou désactivé pour obtenir ce résultat.

## Responsive et captures réelles

Edge a vérifié les dimensions suivantes, sans débordement horizontal ni vertical
de la page initiale, avec le champ et le bouton entièrement dans la fenêtre :

| Largeur × hauteur | Formulaire |
| --- | --- |
| 1920 × 1080 | 420 px |
| 1536 × 864 | 420 px |
| 1440 × 900 | 420 px |
| 1366 × 768 | 420 px |
| 1280 × 720 | 420 px |
| 1024 × 768 | 420 px |
| 768 × 900 | 420 px, identité compacte |
| 390 × 844 | 346 px, identité compacte |

La configuration avancée ouverte et les messages d’erreur peuvent naturellement
allonger la page : le défilement reste autorisé. Aucun `overflow: hidden` global
ne masque les champs. Les téléphones physiques et Safari ne sont pas certifiés
par ces essais sur un navigateur Windows.

![Connexion sur ordinateur](screenshots/login/connexion-desktop.png)

[Capture mobile réelle](screenshots/login/connexion-mobile.png).

Preuves structurées sans jetons :
[parcours navigateur](checks/login-ui-20261210.json),
[six pages et PDF avec API réelle](checks/live-ui-20261210.json).
Les journaux bruts et diagnostics restent dans `artifacts/`, exclu de Git.

## Fichiers concernés

- `src/maintidoc/ui/login.py` : présentation et widgets de connexion.
- `src/maintidoc/ui/assets/login.css` et `login-industrial.svg` : styles et visuel.
- `src/maintidoc/ui/application.py` : validation, déconnexion et redirection.
- `pyproject.toml` : distribution du SVG avec le paquet.
- `tests/phase4/test_login.py` : tests supplémentaires.
- Fixtures de `test_conversation.py`, `test_dashboard.py`, `test_professional_ui.py`.
- `scripts/validate_login_ui.py` : contrôles Edge et captures sans modèles.
- `scripts/validate_live_ui.py`, `scripts/visual_uiux.py` : parcours de connexion actualisé.
- Guides utilisateur et démonstration, README, captures et preuves ci-dessus.

Aucun changement du backend, des routes API, du RAG, de LangGraph, de MCP, des
modèles, des données privées ou de l’architecture de l’assistant.

## Lancement et reproduction

Depuis la racine du workspace, dans PowerShell :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

Ouvrir **http://127.0.0.1:8503**, choisir un compte de démonstration puis cliquer
sur **Se connecter**. FastAPI et Swagger : http://127.0.0.1:8003/docs.
Le lanceur réutilise les ports occupés par les services MaintiDoc vérifiés.

```powershell
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check .
& .\.venv\Scripts\python.exe -m ruff format --check .
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe scripts\validate_live_ui.py
# Optionnel : Playwright et Microsoft Edge déjà installés requis.
& .\.venv\Scripts\python.exe scripts\validate_login_ui.py
```

Les scripts de validation utilisent le fuseau `Africa/Casablanca` pour dater leurs
preuves. Playwright est une dépendance de contrôle optionnelle référencée dans
`requirements/ui-visual.txt` ; aucun navigateur ni modèle n’a été téléchargé.

## Limites du périmètre

Aucune inférence, ingestion lourde, analyse VLM, recherche CLIP ou adaptation de
reranker n’a été lancée pour cette refonte. Les validations IA antérieures restent
historiques ; la présente mission ne les répète pas et ne complète pas les
exigences académiques encore non validées. Aucun résultat IA n’est simulé dans la
page de connexion. Aucun push GitHub n’a été effectué.
