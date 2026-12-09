# Limites, sécurité et données

- Démonstration académique locale uniquement : équipements `DEMO-*` enregistrés
  et marqués synthétiques. Aucun connecteur à un équipement physique.
- Jetons personnels aléatoires V1, empreintes côté serveur, groupes serveur.
  Ce n'est pas un SSO/OIDC de production. Protéger `.env`, les comptes, les
  liaisons Telegram, bases SQL, volumes et archives avec les droits du système.
- Approbation explicite par le propriétaire du brouillon ; aucune règle de double
  signature superviseur distinct n'est revendiquée. Contenu immuable, hash exact,
  expiration, annulation et idempotence recontrôlés par MCP, pas par le LLM.
- Réponse sans référence validée : abstention/clarification. Les vérifications
  probabilistes VLM ne garantissent pas l'exactitude d'un diagnostic.
- Les instructions présentes dans les PDF, photos ou historiques ne peuvent pas
  approuver un ticket. Le graphe n'exécute aucune commande système choisie par IA.
- Les caches UI sont effacés au changement d'identité/groupes ; les états SQL
  deviennent inaccessibles si les groupes ayant permis leur création sont révoqués.
- En-têtes `no-store`, `nosniff`, `DENY` sur l'application complète. Les sources
  ne transmettent pas les jetons à des URL externes. Ports publiés uniquement en loopback.
- Le mode local n'implémente pas de quotas distribués, de TLS public, de gestion
  multi-tenant, de rotation automatique des secrets ou de journal inviolable.
- MCP STDIO hérite d'un environnement privé : l'administrateur du PC peut lire
  les secrets/processus. Ne pas exposer ce serveur comme service public anonyme.
- Telegram utilise le cloud Telegram pour les messages/photos ; n'y transmettre
  aucune documentation industrielle confidentielle sans autorisation de son propriétaire.
- Aucun poids acquis dans cette reprise. RAM mesurée avant chaque étape sensible.
  Qwen2.5-VL-7B reste une cible académique nécessitant du matériel plus adapté.
- Docker, images Linux, PostgreSQL et MinIO restent à valider sur machine disposant
  d'assez de RAM. Les tags d'images ne constituent pas un audit de vulnérabilités.
  Le [dépôt officiel MinIO](https://github.com/minio/minio/releases) doit être consulté
  pour le statut de maintenance et les versions avant un éventuel déploiement.
- Les sauvegardes/restaurations PostgreSQL/MinIO et la résistance à la charge ne
  sont pas encore testées. Ne pas supprimer les volumes pour « réinitialiser ».
