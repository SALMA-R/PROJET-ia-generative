# Guide utilisateur MaintiDoc

Lancer l'application complète puis ouvrir http://127.0.0.1:8503.
L’Assistant IA est la page principale après connexion. Les six vues restent
accessibles dans la navigation ; une seule est calculée à la fois.

## Connexion

Utiliser son jeton personnel. Le lanceur local permet également de choisir un
compte de démonstration ; cette fonction est désactivée hors activation explicite.
Ne jamais projeter les fichiers de jetons. Les groupes, la lecture et l'ingestion
sont vérifiés par FastAPI, pas décidés par l'interface.

## Parcours principal à trois colonnes

1. À gauche, choisir un équipement autorisé et ouvrir une conversation.
2. Au centre, saisir la question ; joindre une photo seulement si un vrai VLM
   est disponible. Cocher l'historique MCP si nécessaire.
3. À droite, sélectionner la demande pour lire ses sources, pages, figures si
   présentes, observations, incertitudes et contexte MCP. « Consulter la source »
   récupère le fichier avec vos droits, sans jeton dans un lien public.
4. Dans « Préparer un ticket dans cette conversation », saisir le contenu exact.
   Le brouillon est affiché dans le fil et LangGraph attend l'accord. Relire,
   cocher le consentement explicite puis approuver, ou annuler. Aucun ticket réel
   industriel n'est créé : seuls les équipements fictifs sont autorisés.

Les conversations de cette session restent accessibles à gauche. Les demandes
individuelles persistées dans FastAPI peuvent être rouvertes sous « Demandes
enregistrées sur le serveur ». Le changement de compte efface l'état privé local.
Cela ne constitue pas encore un stockage serveur complet des conversations.

## Les six pages

1. **Tableau de bord** : compteurs réels et disponibilité des services. Un nombre
   partiel de documents est signalé si le catalogue et l'index ne peuvent pas tous
   être consultés. Les raccourcis ouvrent les pages correspondantes.
2. **Assistant IA** : saisir une question, éventuellement choisir un équipement
   et demander l'historique MCP. La réponse apparaît dans la conversation avec ses
   citations. Le bouton source récupère l'original autorisé. Une nouvelle
   conversation ouvre un fil vide ; les autres fils de session et les parcours
   serveur autorisés sont conservés. Le ticket peut aussi être préparé et approuvé
   directement dans le fil.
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
