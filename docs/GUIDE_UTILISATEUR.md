# Guide utilisateur MaintiDoc

Lancer l'application complète puis ouvrir http://127.0.0.1:8503.
La navigation latérale présente six pages. Une seule page est calculée à la fois.

## Connexion

Utiliser son jeton personnel. Le lanceur local permet également de choisir un
compte de démonstration ; cette fonction est désactivée hors activation explicite.
Ne jamais projeter les fichiers de jetons. Les groupes, la lecture et l'ingestion
sont vérifiés par FastAPI, pas décidés par l'interface.

## Les six pages

1. **Tableau de bord** : compteurs réels et disponibilité des services. Un nombre
   partiel de documents est signalé si le catalogue et l'index ne peuvent pas tous
   être consultés. Les raccourcis ouvrent les pages correspondantes.
2. **Assistant IA** : saisir une question, éventuellement choisir un équipement
   et demander l'historique MCP. La réponse apparaît dans la conversation avec ses
   citations. Le bouton source récupère l'original autorisé. Une nouvelle
   conversation efface les échanges affichés, pas les archives serveur.
3. **Analyse multimodale** : importer JPEG/PNG, vérifier l'aperçu, choisir un
   équipement et poser une question. Le bouton d'analyse est désactivé si le VLM
   n'est pas disponible. Les incertitudes et clarifications ne sont pas masquées.
4. **Gestion documentaire** : rechercher un PDF, filtrer par famille, lire sa
   version et consulter sa source. Les comptes d'ingestion peuvent préparer un
   PDF sans modèle ou demander son indexation réelle. « Préparé » ne signifie pas
   « indexé ». L'extraction des figures est une option distincte.
5. **Maintenance et tickets** : sélectionner un équipement fictif, consulter son
   historique et ses tickets via MCP, préparer un brouillon. Relire son contenu et
   son empreinte, cocher l'approbation explicite puis cliquer sur la création.
   Annuler interdit la création avec ce brouillon. Les demandes modifiées
   nécessitent un nouveau brouillon ; la même décision validée reste idempotente.
6. **Paramètres** : profil, mémoire disponible, services, noms de modèles et droits.
   Le bouton MCP effectue une lecture réelle autorisée. Aucun secret n'est affiché.

## Session et sécurité

Le changement d'identité ou de groupes efface les conversations, sources,
photographies, brouillons et champs privés de la session UI. Le serveur recontrôle
les autorisations à chaque opération. Les tickets agissent uniquement sur les
équipements fictifs enregistrés ; aucune intervention industrielle.

Si un service est indisponible, suivre le message et consulter les paramètres.
Ne pas multiplier les clics pendant une génération sur CPU. Les gardes mémoire
peuvent refuser un chargement : libérer des ressources avant de réessayer.
