# Guide utilisateur MaintiDoc

## Démarrer et se connecter

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

Ouvrir **http://127.0.0.1:8503**. Choisir un compte de démonstration ou saisir son
jeton personnel, puis cliquer sur **Se connecter**. FastAPI vérifie l’identité et
les groupes avant d’afficher la navigation. Le jeton est masqué ; ne pas le révéler
pendant une présentation. L’adresse API est sous Configuration avancée.

Le lanceur réutilise les services vérifiés et démarre Ollama s’il est installé et
arrêté. Il ne télécharge aucun modèle. Le profil léger et le moteur Qdrant local
sont conservés ; une requête IA peut être refusée si la RAM libre est insuffisante.

## Une seule conversation

L’Assistant IA est la page principale. À gauche, choisir éventuellement un
équipement autorisé ; une référence non ambiguë peut aussi être reconnue dans
la question. Les exemples sont adaptés aux équipements du compte.

Au centre, écrire naturellement, par exemple :

> Quelle est la pression nominale de la pompe P-100 ? Consulte les dernières
> interventions et prépare un ticket de contrôle.

Le routage serveur distingue la sous-question documentaire, l’historique, les
tickets ouverts et la demande de brouillon. Il utilise des règles françaises
bornées, pas un plan universel de LLM. Aucune case technique MCP à cocher.

Le bouton **+** de la saisie permet de joindre une photo JPEG/PNG de 8 Mo au
maximum. La vignette et son bouton de suppression sont disponibles avant envoi.
Les dimensions sont également bornées à 12 mégapixels par le module photo. Un
VLM réel configuré est nécessaire : le profil actuel ne simule aucune analyse.
Une question textuelle reste possible ; les services sont vérifiés à l’envoi.

À droite, ouvrir **Sources et contexte** pour consulter les pages, extraits,
figures si présentes, observations réellement produites, incertitudes et
historique MCP. Le panneau s’empile et peut être replié sur petit écran.
**Consulter la source** récupère le document avec les droits du compte ; l’aperçu
montre la page demandée et le téléchargement conserve l’original.

Une réponse sans preuve déclenche une clarification ou une abstention. Les scores
vectoriels ne sont pas des probabilités de diagnostic. Les équipements et tickets
de cette démonstration sont fictifs ; aucune machine n’est pilotée.

## Brouillon et décision humaine

Une demande explicite de ticket peut composer un brouillon à partir de la réponse
documentaire validée et du contexte MCP disponible. Ce résumé ne pose pas de
nouveau diagnostic. Si les preuves manquent ou si la demande est conditionnelle
(« si nécessaire »), une clarification peut être demandée.

Le contenu exact apparaît dans la conversation. Le workflow reste interrompu :
relire, cocher l’approbation explicite et cliquer sur **Approuver et créer le ticket**,
ou cliquer sur **Annuler le brouillon**. Une modification impose un autre brouillon.
L’empreinte, l’identité, les droits, l’expiration et l’idempotence sont vérifiés côté
serveur. L’identifiant affiché après création est retourné par MCP.

La page Maintenance permet aussi de saisir un brouillon manuellement. Aucun jeton
d’approbation serveur ne doit être copié, affiché ou envoyé dans une question.

## Navigation

- **Assistant IA** : conversation, photo, sources et décisions dans le même parcours.
- **Tableau de bord** : documents et équipements autorisés, tickets et états réels.
- **Bibliothèque documentaire** : recherche, familles, versions, métadonnées,
  aperçus et sources privées. L’importation n’est proposée qu’aux comptes autorisés.
  Préparer un PDF ne signifie pas l’indexer ; les figures sont un traitement distinct.
- **Maintenance et tickets** : équipement fictif, historique/tickets MCP et décisions.
- **Évaluation et performances** : tests logiciels mesurés ; métriques IA absentes
  affichées « Non évalué », pas zéro ni résultat simulé.
- **Paramètres** : ressources, services, modèles et droits ; Actualiser les statuts
  refait les contrôles. Le bouton MCP réalise une lecture autorisée. L’analyse
  multimodale détaillée reste accessible dans la section avancée, en complément
  de l’assistant principal.

## Sessions et indisponibilités

La barre latérale défile jusqu’aux conversations, au profil et à la déconnexion.
Changer de compte efface les données privées et demande une nouvelle connexion.
Nouvelle conversation et changement de fil réinitialisent aussi la pièce jointe
et la saisie non envoyées. Les conversations de session sont en mémoire Streamlit ;
les parcours individuels enregistrés sur le serveur restent accessibles uniquement
à leur propriétaire. Il ne s’agit pas encore d’un stockage serveur multiconversation
complet. Une perte de session n’efface pas les parcours métier persistés.

Le budget automatique est limité à 60 secondes, 3 appels MCP et 6 appels de modèle,
hors attente humaine. Une erreur de mémoire ou de délai n’est jamais remplacée par
une fausse réponse. Consulter Paramètres, libérer les applications inutilisées après
sauvegarde, puis réessayer. Le logiciel ne ferme pas les autres applications.

Certains libellés des contrôles natifs Streamlit, notamment Upload, restent en
anglais : aucun masquage CSS ne remplace leur vraie fonction. Les textes métier,
erreurs et aides MaintiDoc sont en français.
