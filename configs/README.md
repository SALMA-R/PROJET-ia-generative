# Configurations

La source de configuration active est `maintidoc.core.settings.Settings`.
Les valeurs locales facultatives se placent dans `.env`, à partir de `.env.example`.
Les secrets sont masqués par `SecretStr` ; ne jamais journaliser l'environnement complet.

Profil initial : CPU, un document/lot d'embeddings, 512 tokens maximum par entrée,
un seul modèle chargé à la fois. Les 1 024 dimensions BGE-M3 sont fixes.
La gestion du déchargement des modèles sera implémentée ultérieurement.
Les connexions indiquées sont prévues ; aucun service n'est lancé à l'import.

Les configurations de déploiement seront ajoutées en phase 4 sous `infra/docker/`.
Le fichier `.env` seul ne fournit ni authentification ni contrôle d'accès.
