# Guide utilisateur MaintiDoc

Ouvrir `http://127.0.0.1:8503` après démarrage. Renseigner son jeton privé, jamais
un nom de groupe inventé. Le serveur détermine l'identité et les groupes.

1. **Tableau de bord** : présentation, compteurs (documents catalogue, questions
   agent, tickets, équipements) et santé des services. Une base SQLite saine ne
   signifie pas qu'Ollama ou Qdrant fonctionne.
2. **Assistant IA** : question en français, réponse structurée, sources
   vérifiées, historique de session et parcours serveur. Option d'inclure
   l'historique d'un équipement fictif. Sans preuve, le statut n'est pas
   « answered ».
3. **Analyse multimodale** : photographie JPEG/PNG et question. Les observations,
   incertitudes, clarifications et citations figurent dans le résultat structuré.
   Un VLM désactivé produit une indisponibilité, pas un diagnostic.
4. **Gestion documentaire** : liste de l'index RAG et du catalogue, ingestion PDF
   (comptes autorisés), métadonnées, option de préparation visuelle. CLIP
   désactivé signifie préparation en attente, pas indexation visuelle réelle.
5. **Maintenance** : équipements `DEMO-P100` / `DEMO-C200`, historique MCP,
   tickets, brouillon puis approbation humaine obligatoire.
6. **Paramètres** : capacités multimodales, infrastructure, Telegram (inactif
   sans jeton réel), identité serveur.

La modification d'un ticket requiert un nouveau brouillon. Un brouillon expire
après 15 minutes par défaut. Une répétition de la même création autorisée retourne
le même ticket. En cas de changement d'identité, les réponses affichées sont effacées.

Le bot propose `/start`, `/ask`, `/analyze` avec photo en légende, `/history`,
`/tickets`, `/create_ticket`, `/approve`, `/cancel`. Il ne démarre pas sans jeton
Telegram réel ni sans `MAINTIDOC_APP_TELEGRAM_ENABLE=true`. L'application web
continue sans Telegram. La commande d'approbation doit reprendre l'identifiant
ET l'empreinte du brouillon affiché.
