# API complète

Entrée `maintidoc.api.full_app:app`, port 8003. Swagger `/docs` pour les nouvelles
routes. Toutes les routes privées exigent `Authorization: Bearer <jeton personnel>`.
Les routes V1/V2 sont montées intactes ; leurs schémas restent documentés dans les
modules et livrables correspondants. Les schémas des sous-applications ne sont
pas fusionnés dans le document OpenAPI du parent.

| Méthode / route | Fonction |
| --- | --- |
| GET `/maintenance/health` | Test SQL réel, aucune inférence |
| GET `/maintenance/overview` | Compteurs documents, questions, tickets, équipements |
| GET `/telegram/status` | Présence d'un jeton réel et état du polling, sans secret |
| GET `/infrastructure/health` | État Qdrant/Ollama et MinIO configuré, authentifié |
| GET `/equipment` | Équipements fictifs des groupes autorisés |
| GET `/equipment/{id}/history` | Lecture par le vrai transport MCP |
| GET `/equipment/{id}/tickets` | Tickets du périmètre par MCP |
| GET `/agent/runs` | Historique des workflows du propriétaire authentifié |
| POST `/agent/runs` | Exécution LangGraph, réponse ou brouillon interrompu |
| GET `/agent/runs/{id}` | État persistant réservé à son propriétaire |
| POST `/agent/runs/{id}/decision` | Approbation stricte ou annulation |
| GET `/catalog/documents` | Métadonnées autorisées du nouveau catalogue |
| POST `/catalog/prepare` | PDF validé, extraction et conservation privée sans modèle ni indexation |
| GET `/system/resources` | RAM disponible, profil et noms de modèles, sans secret |
| POST `/catalog/ingest` | Multipart PDF + metadata JSON ; V1 puis objets/catalogue |
| GET `/catalog/documents/{id}/file` | Original privé, empreinte vérifiée |
| GET `/health`, `/me`, `/documents` | Routes V1 préservées |
| POST `/documents/ingest`, `/ask` | Ingestion et RAG V1 préservés |
| GET `/documents/{id}/file` | Original de l'index V1 |
| GET `/multimodal/capabilities` | Modèle prévu et mode effectif |
| POST `/multimodal/photos`, `/multimodal/analyze` | Préparation et analyse privée |
| POST `/multimodal/documents` | Extraction et indexation visuelle optionnelle |
| GET `/multimodal/figures/{run}/{asset}` | Figure autorisée vérifiée |
| GET `/multimodal/visual-documents/{run}` | PDF source visuel autorisé |

Exemple de requête agent, sans création de ticket :

```json
{"question":"Quelle est la pression nominale de la pompe P100 ?","equipment_id":"DEMO-P100","include_history":true}
```

Exemple brouillon :

```json
{"ticket":{"equipment_id":"DEMO-P100","title":"Inspection fictive","description":"DEMO : examiner le joint sans intervention réelle."}}
```

La réponse expose `workflow_id`, `status`, `trace`, `draft` et son `digest`.
Approbation : `{"approve":true,"digest":"empreinte reçue"}` ; annulation : même
empreinte et `false`. Une chaîne `"true"`, un jeton auto-déclaré ou un contenu
supplémentaire est rejeté par Pydantic. Le véritable jeton d'approbation reste interne.

Le serveur MCP STDIO expose exactement `get_equipment_history`, `get_open_tickets`
et `create_ticket`. Le client fixe l'exécutable et le module ; aucune commande du
modèle n'est exécutée. L'identité est injectée dans l'environnement privé du
processus puis réauthentifiée à chaque appel. Aucun outil MCP ne peut approuver.

Les historiques sont des données structurées, séparées des citations documentaires.
Un appel réussi ne vaut pas preuve d'un diagnostic ou d'une compréhension visuelle.

Depuis le 2 décembre, le lancement `-LocalQdrant` active le moteur persistant
réel du SDK dans des répertoires texte et visuel séparés. Le mode serveur reste
disponible par défaut. `/maintenance/health` et `/infrastructure/health` précisent
le mode effectif. Une préparation PDF retourne `index_status=prepared` ; seule
une indexation réellement exécutée peut annoncer un document indexé.
