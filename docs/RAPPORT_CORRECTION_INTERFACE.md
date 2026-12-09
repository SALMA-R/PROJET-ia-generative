# Correction de l’interface MaintiDoc — 2 décembre 2026

## Résultat et périmètre

L’interface existante à six pages a été corrigée. FastAPI, le RAG, LangGraph,
MCP, les contrôles d’accès et les données de démonstration ont été conservés.
Aucun modèle téléchargé, aucune nouvelle inférence ni aucun entraînement lancé
pendant cette intervention. Ce rapport complète le rapport final précédent :
sa réserve sur l’absence de navigateur est désormais levée pour le périmètre
visuel décrit ci-dessous.

## Problèmes détectés et corrections

| Problème | Correction appliquée |
| --- | --- |
| Connexion placée avant le menu, navigation difficile à atteindre | Logo, identité et droits, puis six destinations ; changement de compte ensuite |
| Défilement réparti entre plusieurs conteneurs latéraux | Un défilement vertical sur la barre latérale, enfants sans hauteur maximale restrictive |
| Titre de connexion peu contrasté et formulaire dispersé | Accueil principal, formulaire encadré, bouton principal, jeton masqué ; adresse API en configuration avancée |
| Page active peu identifiable | Navigation avec pictogrammes, sélection pétrole, indication de focus clavier ; contrôles radio natifs conservés pour leur accessibilité |
| Déconnexion peu accessible | Bouton permanent avant le changement de compte ; nettoyage des conversations, sources et champs privés |
| Dimensions incohérentes des cartes | Hauteur minimale des KPI ; cartes d’accès rapides identifiées et boutons alignés |
| Identité longue tronquée dans un indicateur | Carte textuelle dédiée dans Paramètres |
| Contraste insuffisant des légendes | Couleurs explicites et suppression de l’opacité native de 60 % ; texte latéral clair |
| États de services difficiles à distinguer | Badges avec libellés et couleurs : disponible, partiel/en attente, indisponible ou non vérifié |
| Aperçu photographique trop rigide | Largeur du conteneur, proportions conservées, hauteur d’affichage limitée |
| Sélecteur photographique annonçant 20 Mo pour une limite de 8 Mo | Limite native du widget ramenée à 8 Mo, en conservant les vérifications applicatives et serveur |
| Réponses ou contenus longs | Retour à la ligne des textes et blocs de code ; défilement local des tableaux |
| Activité limitée aux cinq premiers parcours | Affichage de tous les parcours retournés pour l’identité ; titre « Activité enregistrée », sans prétendre disposer de dates fiables |

Les statistiques restent celles des routes autorisées. Aucun ticket, document ou
indicateur n’a été ajouté pour embellir les captures. Le bouton d’analyse reste
désactivé lorsque le VLM est désactivé. Les états proviennent des vérifications
du backend, sans remplacer une indisponibilité par une simulation.

## Vérifications exécutées

| Contrôle | Résultat observé |
| --- | --- |
| Suite pytest finale | **202 réussis, 0 échec, 7 ignorés**, 10 sous-tests réussis ; 56,54 s |
| Nouvelle vérification ciblée de l’interface | 21 tests réussis après la correction du sélecteur photographique |
| Ruff check | Conforme |
| Ruff format --check | Conforme |
| pip check | Aucune dépendance incompatible détectée |
| Tests AppTest, API, MCP, LangGraph et sécurité | Inclus dans la suite pytest ; le résultat agrégé ne constitue pas une validation des modèles réels |
| Navigation réelle Edge | Six pages ouvertes après authentification réelle auprès de FastAPI |
| Comptes réels de démonstration | responsable_pompes, technicien_pompes, responsable_compresseurs ; changements de compte et déconnexion exécutés |
| Géométrie des accès rapides à 1366 × 768 | Les trois boutons Ouvrir ont la même ordonnée mesurée : 624,734375 pixels CSS |
| Contrôles HTTP après redémarrage | API /maintenance/health : 200 ; Swagger /docs : 200 ; Streamlit /_stcore/health : 200 |
| Processus | Un seul écouteur par port 8003 et 8503 ; FastAPI existant réutilisé, Streamlit redémarré |

Les sept tests ignorés concernent Qdrant serveur, BGE-M3, l’inférence Ollama,
CLIP, VLM, PostgreSQL et MinIO. Ils ne sont pas comptés comme réussis.
Le mode Qdrant persistant local fonctionne sans Docker. Les validations RAG
réelles antérieures restent documentées dans le rapport V1 et le rapport final ;
elles n’ont pas été rejouées pendant cette correction visuelle.

Preuves locales : `artifacts/uiux-final-tests.log`, `uiux-final-tests.xml` et
`artifacts/uiux-visual/report.json`. La synthèse visuelle publique est
[uiux-visual-20261202.json](checks/uiux-visual-20261202.json).

## Résolutions et portée des contrôles visuels

Edge installé a été utilisé en mode headless via Playwright 1.65.3, sans
téléchargement de navigateur. Les six pages ont chacune été contrôlées aux
tailles 1920 × 1080, 1536 × 864, 1366 × 768, 1280 × 720, 1024 × 768,
768 × 900 et 390 × 844 : **42 contrôles de largeur**, sans débordement
horizontal détecté sur le document et le conteneur principal.

Un contrôle distinct vérifie les six entrées du menu, la connexion ouverte et
fermée, aux sept tailles et pour les facteurs 1, 1,25 et 1,5 : **42 combinaisons**.
Ces facteurs utilisent un viewport CSS réduit à largeur/facteur et hauteur/facteur.
**Ils simulent le réagencement du zoom ; la commande de zoom native du navigateur
n’a pas été testée.** La matrice de zoom concerne la navigation sur Paramètres,
et ne prétend pas couvrir tous les contenus de chaque page à chaque zoom.

Les captures sont des vues réelles du viewport : Streamlit possède son propre
défilement, elles ne représentent pas nécessairement toute la hauteur d’une page.
Les champs de jeton ont été masqués lors de la capture. Les noms et données
visibles appartiennent à la démonstration fictive. Aucune capture de l’état
original avant modification n’est disponible ; les diagnostics intermédiaires
locaux ne sont pas présentés comme des captures « avant ».

Captures après correction :

- [Connexion](screenshots/uiux/connexion.png).
- [Tableau de bord](screenshots/uiux/page-0.png), [Assistant IA](screenshots/uiux/page-1.png).
- [Analyse multimodale](screenshots/uiux/page-2.png), [Gestion documentaire](screenshots/uiux/page-3.png).
- [Maintenance et tickets](screenshots/uiux/page-4.png), [Paramètres](screenshots/uiux/page-5.png).
- [Navigation mobile ouverte](screenshots/uiux/sidebar-390.png), [tableau de bord mobile](screenshots/uiux/mobile-0.png).

## Limites et vérification manuelle complémentaire

La RAM mesurée est descendue à 1,42 Gio pendant les vérifications, puis est
remontée à 2,54 Gio après fermeture du navigateur automatisé. Ces valeurs sont
des instantanés, pas une garantie de capacité pour l’inférence. Aucun modèle
lourd n’a été chargé pour cette mission.

Les captures de conversation sont celles d’un état vide : elles ne sont pas une
preuve d’une nouvelle génération. Les tests AppTest utilisent des réponses HTTP
simulées explicitement ; le navigateur utilise le serveur réel. Aucun nouveau
ticket n’a été créé par le scénario visuel. L’isolation des états privés et le
workflow d’approbation sont couverts par les tests automatisés existants.

Les libellés natifs du sélecteur de fichiers, par exemple « Upload », sont ceux
de Streamlit ; les remplacer par du CSS qui masquerait leur nom accessible
n’a pas été retenu. Les textes propres à MaintiDoc sont en français.

Avant projection devant le professeur :

- [ ] Tester le zoom natif 100 %, 125 % et 150 % dans le navigateur utilisé pour la soutenance.
- [ ] Tester le clavier Tab/Entrée et la fermeture/réouverture du menu sur le téléphone réel.
- [ ] Vérifier une conversation longue avec sources et téléchargement du PDF après avoir libéré la RAM.
- [ ] Vérifier l’aperçu d’une photographie réelle ; l’analyse CLIP/VLM reste indisponible tant que les modèles ne sont pas activés et validés.
- [ ] Rejouer le parcours d’approbation explicite d’un ticket fictif avant la soutenance.

## Fichiers et reproduction

Fichiers d’interface : `src/maintidoc/ui/application.py`, `pages.py`,
`assets/theme.css`, `.streamlit/config.toml`. Aucun module backend modifié.
Outillage ajouté : `scripts/visual_uiux.py`, `requirements/ui-visual.txt`.
Documentation : ce rapport, captures, synthèse JSON et lien dans le README.
Aucune suppression de source ou de donnée.

Depuis la racine du projet, dans PowerShell :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe -m ruff check
& .\.venv\Scripts\python.exe -m ruff format --check
& .\.venv\Scripts\python.exe -m pip check
# Optionnel : dépendance de test visuel, distincte de l’application.
& .\.venv\Scripts\python.exe -m pip install -r requirements\ui-visual.txt
& .\.venv\Scripts\python.exe scripts\visual_uiux.py
```

Le script visuel nécessite Edge installé, les services locaux démarrés et les
comptes de démonstration configurés par le lanceur. Il se connecte uniquement à
l’application locale, ne soumet aucune question aux modèles et ne crée aucun ticket.

Interface : <http://127.0.0.1:8503> ; API : <http://127.0.0.1:8003/docs>.
Le lanceur contrôle la mémoire, réutilise les ports actifs et ne lance pas Docker.

## GitHub

Commit demandé : `Correction UI/UX - Interface MaintiDoc responsive et professionnelle`.
Contrôle des fichiers indexés, des secrets et de l’historique effectué avant commit.
**Aucun push exécuté.** La publication exige votre confirmation et un accès au dépôt distant.
