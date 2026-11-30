# Checklist de validation — MaintiDoc V1

Mise à jour du 19 novembre 2026. Les cases cochées sont limitées à des faits
observés, avec leur date ; elles ne remplacent pas les preuves ni les réserves.

## Structure et documentation

- [x] Projet existant conservé ; aucun deuxième projet ni phase 2 créé.
- [x] Six livrables L1.1 à L1.6 présents et relus ; modèles/profils documentés.
- [x] Rapport séparant les preuves du 17 novembre et la reprise du 19 novembre.
- [x] Commandes PowerShell FastAPI et Streamlit préparées.
- [x] BGE-M3 maintenu comme cible académique ; retour via `maintidoc.core.profile`.
- [x] Configurations des deux caches, dimensions et collections séparées.

## Scénario réel léger — réussi le 17 novembre

- [x] E5-small et Qwen2.5:1.5b téléchargés séquentiellement après autorisation.
- [x] CPU, lot de 1 et exécution successive ; aucun modèle lourd simultané.
- [x] Deux PDF synthétiques ingérés, 3 passages dans la collection E5.
- [x] Question P-100 : réponse française « 4 bars », mode génératif.
- [x] Citation exacte du manuel pompe, version 1.0, page 1.
- [x] Original téléchargé par l'API et comparé à son fichier source.
- [x] Liste autorisée filtrée et PDF compresseur refusé au compte pompes.
- [x] Question sans température documentée : réponse refusée, aucune source publiée.
- [x] Réingestion par `smoke_v1.py` sans duplication des passages.
- [x] Scénario complet `smoke_v1.py` terminé avec code 0.

Preuve principale : [sortie JSON réelle](checks/smoke-v1-real-2026-11-17.json).
Les faits du manuel sont fictifs : ne pas les utiliser sur un équipement réel.

## Contrôles et limites de la reprise

- [x] Le 19 novembre : API, Streamlit, Qdrant et Ollama accessibles.
- [x] Le 19 novembre : 3 points légers persistants et aucun modèle Ollama chargé au repos.
- [x] Ruff et formatage réussis ; aucun chargement de modèle pour ces contrôles.
- [x] Mémoire insuffisante détectée ; nouvelle inférence non lancée.
- [ ] Relancer toute la suite unitaire après les derniers changements, avec RAM suffisante.
- [ ] Refaire un parcours RAG réel aujourd'hui : non demandé après choix de finir avec les preuves.
- [ ] Vérifier visuellement le navigateur et le parcours manuel complet.

Le dernier total intégralement réussi de la suite avant ajouts de profils était
48 réussites / 2 ignorés. Le passage de profils 54 réussites / 1 échec / 2 ignorés
est archivé ; le test en échec a été corrigé, mais la relance a été interrompue.
Ne pas confondre ces résultats avec la réussite du scénario réel.

## Validation académique restante

- [ ] Tester l'encodage et le RAG BGE-M3 réel avec au moins 5 Gio libres.
- [ ] Comparer BGE et E5 sur un jeu de questions fixé, avec qualité et ressources mesurées.
- [ ] Confirmer la conformité aux PDF de consignes du professeur, encore absents.
- [ ] Valider l'OCR local sur des PDF scannés réels.
- [ ] Évaluer un corpus industriel représentatif et les questions hors corpus.
- [ ] Mesurer une pertinence et une latence générales ; pas de score inventé.
- [ ] Effectuer le durcissement de production prévu ultérieurement.

## Décision

**Oui pour une démonstration légère circonscrite au scénario réussi et aux deux
PDF synthétiques. Non pour une validation académique complète BGE-M3 ou une
qualification industrielle/production.** L'exécution sur ce PC reste conditionnée
à la mémoire réellement disponible. Aucune phase 2 n'a été commencée.
