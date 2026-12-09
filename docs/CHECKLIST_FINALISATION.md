# MaintiDoc — checklist de finalisation, 25 novembre 2026

## Audit avant modification

- [x] Code V1/V2, README, plans et rapports relus. V1 réelle : preuves historiques
  du 17 novembre ; V2 : 149 tests réussis, 5 ignorés au 21 novembre, parcours simulé.
- [x] Aucun PDF du professeur dans `data/professor` ; conformité officielle provisoire.
- [x] RAM mesurée : 1,91 Gio libres ; disque : 362,26 Gio. Docker CLI et Compose
  disponibles, moteur arrêté. Aucun modèle lourd lancé, aucun modèle téléchargé.
- [x] LangGraph 1.2.22 présent ; MCP/PostgreSQL/MinIO à installer sans changer V1.

## Ordre de travail

- [x] Préserver V1 et intégrations V2, identifier les blocages modèles/corpus.
- [x] Persistance des équipements fictifs, brouillons, approbations et tickets.
- [x] Serveur MCP réel et client ; workflow LangGraph avec interruption humaine.
- [x] API complète et contrôles serveur ; interface française unifiée.
- [x] Bot Telegram avec association privée d'identités et approbation explicite.
- [x] Adaptateurs PostgreSQL/MinIO, Compose, santé, prompts versionnés.
- [x] Tests légers, protocole de 150 scénarios, corrections Ruff.
- [x] Rapports V3/V4, guides Windows/utilisateur/API/démo/publication.
- [x] Reprise du 25 novembre : UI à six onglets, hybride lexical+dense, stats,
  Telegram optionnel sans faux jeton, 183 tests réussis, 7 ignorés.

## Conditions externes de validation

- [ ] Autorisation d'acquisition puis essais réels CLIP/VLM/reranker successifs.
- [ ] Corpus illustré autorisé, 800–1 500 triplets relus et test indépendant.
- [ ] Fine-tuning sur ressources suffisantes après accord ; comparaison réelle.
- [ ] Docker/PostgreSQL/MinIO : exécution réelle lorsque la RAM le permet.
- [ ] Jeton Telegram et identités autorisées, essai réseau explicitement autorisé.
- [ ] 150 scénarios relus ; aucune métrique IA obtenue par simple simulation.

Cette checklist ne vaut pas validation des éléments encore ouverts.
