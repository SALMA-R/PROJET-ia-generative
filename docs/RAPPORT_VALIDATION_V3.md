# Validation V3 — LangGraph et MCP

Date : **23 novembre 2026**. Équipements exclusivement fictifs.

## Développé et exécuté

- Graphe LangGraph 1.2.22 réel : identité/droits, analyse déterministe de la demande,
  appel RAG ou VLM configuré, historique, vérification de présence des preuves,
  réponse, brouillon immuable, `interrupt`, reprise `Command`, création MCP.
- SDK MCP 2.3.0 réel, transport STDIO interprocessus ; trois outils demandés exposés.
  Identité réauthentifiée côté serveur, aucun outil d'auto-approbation.
- SQLite transactionnel réellement testé. Backend PostgreSQL implémenté via SQLAlchemy
  et Psycopg ; connexion PostgreSQL réelle non testée à ce stade.
- Reprise après redémarrage par l'état métier SQL, sans nouvelle génération ;
  récupération d'un ticket commis avant sauvegarde du workflow.
- Approbation liée au propriétaire, contenu exact, équipement, expiration ; annulation,
  idempotence par brouillon et refus après changement des groupes.
- API complète avec routes historiques/documents préservées par montage.

## Preuves exécutées

Suite finale globale : **181 réussis, 0 échec, 0 erreur, 7 ignorés**, plus
10 sous-tests réussis. Les tests de V3 se trouvent dans `tests/phase3/`.
Fichier JUnit : `artifacts/tests-release-20261123.xml`.
Synthèse durable : [contrôles applicatifs](checks/application-final-20261123.json).

Le test `test_api_graph_mcp_approval_end_to_end` traverse FastAPI, LangGraph, les
processus MCP réels et SQLite. Il vérifie absence de ticket avant approbation,
refus d'une mauvaise empreinte, refus entre propriétaires, création après décision
et résultat idempotent. Aucun double IA n'est nécessaire pour ce parcours ticket.

Tests de politiques : jeton manquant, autre utilisateur, groupe interdit, titre ou
description modifiés, équipement réel, expiration, annulation, concurrence (8 appels,
un seul identifiant), injection demandant une action et lecture après révocation.
Dans les tests du nœud documentaire, le générateur est explicitement simulé.

Sur le serveur Windows réellement lancé : `scripts/smoke_agent.py` a lu l'historique
via MCP, préparé puis **annulé** son brouillon ; aucune approbation automatique ni
inférence IA. L'approbation réelle est testée dans la base temporaire des tests.

## Erreurs corrigées

Nom de paramètre `equipment_id` harmonisé ; décodage du résultat textuel JSON du SDK
MCP 2 ; erreurs de politiques converties en `ToolError` attendu ; erreurs client
levées après fermeture du transport pour éviter un enveloppement `ExceptionGroup`.
La reprise après panne et la révocation des groupes ont reçu des tests dédiés.
Le statut du brouillon exposé est resynchronisé avec SQL après création et
annulation ; les deux transitions sont vérifiées. La suite entière a été relancée
après ce correctif : mêmes 181 réussites, 7 ignorés, aucun échec.

## Réserves

Le classement d'intention est déterministe, pas un agent LLM autonome entraîné.
Les diagnostics et tickets ne deviennent pas réels. Le graphe utilise un
checkpointer mémoire et un état métier SQL reconstructible, pas un checkpointer
LangGraph PostgreSQL natif. Un worker est recommandé. La validation documentaire
générative et multimodale complète reste soumise aux ressources des V1/V2.
Conformité des numéros de livrables provisoire en l'absence des PDF du professeur.
