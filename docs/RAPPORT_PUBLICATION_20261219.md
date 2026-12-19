# Publication de MaintiDoc — 19 décembre 2026

## Périmètre

Préparation depuis le workspace MaintiDoc, branche `refonte-conformite-professeur`,
vers le dépôt existant `SALMA-R/PROJET-ia-generative`. Toutes les modifications
locales publiques sont prises en compte. Le design de l’application est conservé.
Les données privées locales et les fichiers nécessaires à son exécution ne sont
pas supprimés.

La branche distante `main` avait pour sommet
`882f0456d72a0a402aec54cdb9330fee054dab0e`. Ce commit est un ancêtre de la
refonte : la publication conserve l’historique et ne nécessite aucun push forcé.
La sauvegarde prévue est `backup/avant-maintidoc-20261219-882f045`.

## Vérification de l’application

- Interface Streamlit : HTTP 200 sur `/_stcore/health`, port 8503.
- API FastAPI : HTTP 200 sur `/maintenance/health`, port 8003 ; SQLite et Qdrant local.
- Connexion réelle avec le compte local de démonstration responsable des pompes.
- Navigation sur les six vues, présence des titres et absence d’exception Streamlit.
- Lecture réelle d’un historique autorisé via MCP et déconnexion vérifiées.
- Aucune création de ticket, aucune inférence IA ni acquisition de poids pendant
  cette campagne de publication.

Preuve : [parcours navigateur](checks/publication-ui-20261219.json).

## Captures et documentation

Sept captures réelles de Microsoft Edge sont enregistrées dans
`screenshots/publication/` et affichées directement dans le README : connexion,
assistant, tableau de bord, bibliothèque, maintenance, évaluation et paramètres.
Le champ de connexion est vérifié vide avant sa capture. Les champs sensibles et
les tableaux d’activité sont masqués sur les vues authentifiées.

Les trois captures annoncées dans la demande n’étaient pas présentes en pièces
jointes accessibles lors de cette campagne. Les sept captures ont donc été prises
directement sur l’application locale. Les anciennes captures sont conservées
uniquement comme preuves des rapports datés ; le README présente la version actuelle.

## Tests et correction bloquante

Le premier passage complet a donné **281 réussites, 1 échec, 7 ignorés et
10 sous-tests réussis**. L’échec concernait le texte des tableaux du corpus :
PyMuPDF réordonnait le caractère `_` de deux identifiants, par exemple
`compteur_heures` devenait `compteur heures _`.

La préparation lit maintenant le texte dans les coordonnées de chaque cellule,
puis produit le Markdown depuis ces mêmes cellules. Cette correction préserve
les identifiants sans modifier les PDF existants, leurs empreintes, leurs droits
ou le design. Le test compare toujours exactement les 38 tableaux aux sources et
vérifie aussi le Markdown. Les neuf tests du corpus passent après correction.

Le second passage complet a confirmé la correction du texte, mais le test
d’extraction visuelle a rencontré seulement 1,29 Gio de RAM libre sur le PC,
sous le seuil de sécurité de 1,5 Gio. Le test utilise désormais une mesure de RAM
déterministe de 8 Gio pour l’extraction réelle, puis de 0,25 Gio pour vérifier
explicitement le refus. Le garde réel est toujours exécuté et sa configuration
applicative reste inchangée.

- **pytest : 282 réussites, 0 échec, 7 ignorés et 10 sous-tests réussis**.
- **Ruff : analyse et formatage conformes**.
- **Dépendances : aucune incompatibilité signalée par `pip check`**.
- **Navigateur réel : connexion, six vues, lecture MCP et déconnexion vérifiées**.

Les sept tests ignorés exigent une activation explicite ou des services et modèles
non exécutés ici : serveur Qdrant, BGE-M3, inférence Ollama, CLIP, VLM, PostgreSQL
et MinIO. Ils ne sont pas comptés comme des réussites. Les tests logiciels ne
constituent pas une évaluation de la qualité des modèles.

## Sécurité et contenu public

Le scanner de publication inspecte les chemins suivis, les blobs de l’historique
accessible, l’index Git et les fichiers publics du workspace. Il compare les
contenus aux jetons locaux connus et recherche des motifs de jetons GitHub,
Telegram et de clés privées, sans afficher les valeurs détectées.

Les exclusions couvrent `.venv`, `.env`, les documents du professeur, les données
privées et volumes, les comptes locaux, les bases, les caches, journaux,
artefacts, poids de modèles et fichiers temporaires. Les gitlinks imbriqués sont
refusés par l’audit. Aucun dépôt imbriqué n’est destiné à la publication.

Le contrôle est heuristique : l’absence de signalement ne garantit pas la
détection de tout secret inconnu. Le bilan est enregistré dans
[l’audit de publication](checks/publication-audit-20261219.json).

Les sources, tests, scripts, contraintes de dépendances, configurations publiques,
gabarits pédagogiques, guides et captures sont conservés. Les anciennes versions
restent consultables dans l’historique Git et la branche de sauvegarde.

## Contrôles après envoi

Le sommet distant de `main`, les fichiers du commit, le rendu du README, ses
captures et le workflow GitHub Actions sont contrôlés après le push. Leur résultat
et le SHA final sont communiqués avec le lien du dépôt à l’issue de la publication.
