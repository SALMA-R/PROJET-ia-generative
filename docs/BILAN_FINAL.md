# MaintiDoc — bilan de livraison du 23 novembre 2026

Le projet existant est conservé. La livraison logicielle couvre maintenant les
quatre phases ; **la validation académique intégrale n'est pas acquise**.

| Phase | Conclusion |
| --- | --- |
| V1 | Démonstration légère réelle historique du 17 novembre ; régression préservée |
| V2 | Extraction, recherche, fusion, VLM et fine-tuning développés ; modèles réels, annotations et expériences à réaliser |
| V3 | LangGraph/MCP/approbations exécutés réellement sur équipements fictifs, SQLite |
| V4 | Application locale démarrée ; bot et déploiement préparés, tests réseau/données externes restants |

**Tests finaux : 181 réussis, 0 échec, 7 ignorés, 10 sous-tests réussis.**
Ruff, formatage, syntaxe Python, compatibilité des dépendances, configuration
Compose et syntaxe PowerShell conformes. Les 30 fichiers V1 protégés et versions
des anciens paquets restent inchangés. Aucun poids téléchargé, aucun entraînement.

Interface : **http://127.0.0.1:8503**. API : **http://127.0.0.1:8003/docs**.
La santé HTTP a été observée ; le rendu du tableau de bord est testé avec AppTest
et HTTP simulé, pas présenté comme une navigation navigateur complète validée.
Le smoke sur le serveur réel a lu l'historique MCP puis annulé son brouillon.

Avec environ 2,19 Gio disponibles après interfaces, Docker/Ollama ne sont pas
démarrés et le RAG réel n'est pas relancé. Ouvrir d'abord l'onglet tickets pour
la démonstration sans modèle. Pour le RAG : libérer de la RAM, démarrer les services
progressivement, recontrôler la mémoire, puis suivre la procédure dédiée.

- [Installation et commandes Windows](INSTALLATION_WINDOWS.md)
- [Guide utilisateur](GUIDE_UTILISATEUR.md)
- [Démonstration reproductible](DEMONSTRATION_COMPLETE.md)
- [Arborescence des sources/livrables](ARBORESCENCE_FINALE.md)
- [Traçabilité L1.1 à L4.7](LIVRABLES_COMPLETS.md)
- [Rapport V3](RAPPORT_VALIDATION_V3.md), [rapport V4](RAPPORT_VALIDATION_V4.md)
- [Rapport d'évaluation](RAPPORT_EVALUATION.md), [limites et sécurité](LIMITES_SECURITE.md)
- [Publication GitHub](PUBLICATION_GITHUB.md)

Clôture restante : autorisation des modèles multimodaux légers, corpus illustré
autorisé, triplets relus et test indépendant, ressources pour les expériences,
jeton Telegram et liaison d'identités, validation PostgreSQL/MinIO/conteneurs,
150 scénarios complétés/revus, puis mesures réelles. Les PDF originaux du professeur
sont nécessaires pour certifier les intitulés et exigences des livrables.
