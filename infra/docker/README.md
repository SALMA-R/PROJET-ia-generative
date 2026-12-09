# Infrastructure locale et déploiement

La phase 1 fournit `compose.qdrant.yml`, limité à Qdrant local, avec tag/digest,
volume persistant et limite mémoire. Son lancement nécessite Docker Desktop Linux.
Aucun Dockerfile ni stack complète n'est créé à ce stade.
Prévoir Docker Compose avec profils : Qdrant seul pour commencer ; PostgreSQL
et MinIO à l'intégration de l'historique et du stockage ; MLflow à la demande.

Versions serveur, digests d'images et limites mémoire seront vérifiés et figés
avant leur première utilisation. Aucun tag `latest` ne sera utilisé pour livrer.
Pour 16 Go de RAM, mesurer chaque service et conserver une marge pour Windows.
Publier les ports sur `127.0.0.1`, sans secrets dans les images ni accès public aux bases.
