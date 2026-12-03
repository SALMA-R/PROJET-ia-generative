# Rapport de tests — état au 3 décembre 2026

## Non-régression après nettoyage

Exécution finale réelle du 3 décembre : **202 tests réussis, 0 échec, 7 ignorés**,
plus **10 sous-tests réussis**, en **112,58 s**, code de retour **0**.
Aucun test officiel supprimé ou
affaibli. Les indicateurs historiques restent conservés : 183 réussites le
25 novembre, puis 202 après correction UI/UX et au contrôle intermédiaire du
2 décembre (60,19 s).

Commandes exécutées sans régénérer les caches :

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
& .\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q
& .\.venv\Scripts\python.exe -B -m ruff check --no-cache
& .\.venv\Scripts\python.exe -B -m ruff format --check --no-cache
& .\.venv\Scripts\python.exe -B -m pip check
```

Ruff check et format : conformes. `pip check` : aucune incompatibilité.
Les **29 vérifications de versions** des profils actifs correspondent aux
paquets installés ; aucune installation ou désinstallation pendant le nettoyage.

Preuves finales locales : `artifacts/cleanup-final-tests-20261203.log` et
`artifacts/cleanup-final-tests-20261203.xml`. Les preuves intermédiaires du
2 décembre sont aussi conservées. [Synthèse publique](checks/cleanup-tests-20261203.json).

## Couverture et portée

| Domaine | Vérification réellement exécutée |
| --- | --- |
| PDF et RAG | Extraction, chunks, métadonnées, citations, absence de source et accès dans pytest |
| Streamlit | AppTest des six pages, navigation, erreurs, isolation des identités et formulaires |
| FastAPI et sécurité | Validation des entrées, authentification, groupes et sources privées |
| LangGraph/MCP | Graphe et transport STDIO réels ; SQLite temporaire pour les tests |
| Tickets | Refus avant approbation, empreinte erronée, identité étrangère et idempotence ; création après décision explicite dans une base de test |
| Multimodal | Extraction réelle sur fixtures ; encodeurs/VLM simulés explicitement pour les tests légers |
| Fine-tuning | Formats, partitions et métriques testés ; pas d’entraînement revendiqué |

`tests/phase3/test_api_mcp_e2e.py` et `test_mcp_real.py` créent leurs propres bases
et identités de test. Leurs tickets n’altèrent pas les tickets de démonstration.

Les sept tests ignorés concernent Qdrant **serveur**, BGE-M3, l’inférence Ollama
dans la suite automatisée, CLIP réel, VLM réel, PostgreSQL et MinIO. Aucun n’est
compté comme réussi. L’essai Ollama séparé ci-dessous ne change pas ces sept statuts.

## Vérifications locales après redémarrage

Le lanceur `start_application.ps1 -LocalQdrant` a été exécuté. L’API 8003,
l’interface 8503 et Ollama 11434 ont été démarrés sans Docker, avec gardes mémoire.
Les six pages ont été vérifiées via AppTest et HTTP réel vers FastAPI, avec
consultation du PDF et isolation au changement de groupe.
[Preuve de l’interface du 3 décembre](checks/cleanup-ui-20261203.json), code 0.

Le 3 décembre, `smoke_v1.py --api http://127.0.0.1:8003` a terminé avec
**code 0**, profil léger E5-small / Qwen2.5:1.5b / Qdrant local :

- Deux PDF synthétiques traités et indexés sans doublon documentaire.
- Réponse générée : « La pression nominale de la pompe fictive P-100 est de 4 bars. »
- Citation du manuel `DEMO_pompe_P100.pdf`, version 1.0, page 1 ; extrait et
  contenu du PDF téléchargé vérifiés par le scénario.
- Accès au manuel compresseur refusé au groupe pompes ; information réservée absente.
- Température maximale non documentée : `unverified`, aucune citation publiée.

Preuves : [réponse RAG](checks/cleanup-rag-20261203.json),
[statut d’exécution](checks/cleanup-rag-status-20261203.json).
Le démarrage du test précédemment rejeté par le contrôle d’approbation sur une
limite d’utilisation n’est pas compté comme un essai exécuté.

## Limites

Ces tests n'exécutent pas d'inférence multimodale réelle et ne valident pas
Qwen2.5-VL-7B. Les 150 scénarios de `evaluation/scenarios_template.json` restent
des **fiches synthétiques non relues** (`synthetic: true`, `reviewed: false`).
La revue visuelle Edge et les captures restent documentées dans
[le rapport UI/UX](RAPPORT_CORRECTION_INTERFACE.md) ; le nettoyage ne modifie pas le design.
Une erreur CP1252 affectait l’affichage de la synthèse d’une commande de collecte,
après la fin des tests. La collecte a été corrigée en UTF-8 et la commande finale
relancée avec succès ; aucun test n’a été modifié pour contourner cette erreur.
