# MaintiDoc — Rapport de validation V1

Complément du 23 novembre : V1 incluse dans la régression réussie (181 réussites, 7 ignorés). Aucune inférence relancée. Ingestion et smoke acceptent --api, sans changer leur adresse par défaut. Les preuves réelles datées ci-dessous restent la référence.

Mise à jour : **19 novembre 2026**. Périmètre : phase 1 uniquement.

## Décision de clôture avec les preuves acquises

L'utilisatrice a explicitement choisi le 19 novembre de terminer avec les preuves
du scénario réussi du 17 novembre, sans relancer de modèle compte tenu de la RAM.
La conclusion est donc : **V1 validée pour la démonstration légère circonscrite aux
deux PDF synthétiques et au scénario observé**, avec réserves ci-dessous.
Elle n'est pas déclarée validée intégralement pour BGE-M3, l'OCR réel, un corpus
industriel, la sécurité de production ou toute la suite unitaire après les derniers
changements. La [checklist](CHECKLIST_VALIDATION_V1.md) matérialise ces distinctions.

Les six livrables ont été relus et synchronisés avec les profils et les résultats.
Le contrôle statique final compte 52 fichiers Python analysés sans erreur de syntaxe,
aucun lien local manquant et les six fichiers L1 présents. Ruff et formatage : code 0.
La syntaxe du script PowerShell de sélection de profil est également valide.
Les commandes PowerShell de démarrage sont dans ce rapport et dans le README.
Les contrôles de finalisation documentaire sont consignés dans
`docs/checks/light-documentation-final.json` ; ils n'exécutent aucun modèle IA.

## Profil léger implémenté — résultat réel et état de reprise

**Le scénario RAG réel du profil léger a réussi le 17 novembre 2026.**
E5-small et Qwen2.5:1.5b ont été téléchargés après accord explicite, successivement.
La reprise du 19 novembre confirme l'index persistant et les services actifs, mais
la RAM libre est tombée à environ 0,77–1 Gio après démarrage Docker/WSL. Aucune
nouvelle inférence n'a été lancée dans cet état. Les dates ne sont pas confondues.

| Vérification | Résultat effectivement obtenu |
| --- | --- |
| Profil actif | `light`, modèle E5-small et LLM Qwen2.5:1.5b |
| Poids E5 | 470 641 600 octets, SHA-256 conforme à la révision officielle |
| Poids Qwen léger | 986 061 892 octets déclarés, tag officiel Q4_K_M |
| Ingestion réelle | 2 passages pompe + 1 passage compresseur, HTTP 200, aucun avertissement |
| Collection | `maintidoc_text_dev_e5_small_v1`, 384 dimensions ; 3 points persistants |
| Recherche réelle | Page 1 pompe en premier : score cosine 0,8805913 ; page 2 : 0,8320924 |
| Génération française | « La pression nominale de la pompe fictive P-100 est de 4 bars. » |
| Citation finale | Citation exacte de la page 1, version 1.0 ; original téléchargé et comparé octet par octet |
| Contrôle d'accès | Liste du technicien pompes filtrée ; PDF compresseur refusé en 404 ; code privé absent de la réponse |
| Question sans information | Température non documentée : `unverified`, aucune source publiée |
| Scénario `smoke_v1.py` | Réussite réelle, code de sortie 0, le 17 novembre |
| Réingestion par le scénario | 3 points conservés ; pas de doublon |
| Reprise 19 novembre | FastAPI 8000, Streamlit 8501, Qdrant 6333 et Ollama 11434 accessibles |
| Modèles chargés au repos | `/api/ps` vide ; aucun modèle maintenu en mémoire |
| Profil académique | BGE-M3/Qwen3b conservés, collection 1024 séparée, garde de 5 Gio inchangée |

### Preuves de l'exécution réelle

- `docs/checks/light-e5-probe.json` : première phrase encodée, dimension 384,
  norme au carré 1,00000009 ; 69,84 secondes au premier chargement.
- `docs/checks/light-ingestion-real.json` : ingestion des deux PDF, environ
  19,46 et 18,31 secondes respectivement.
- `docs/checks/light-first-rag-real.json` : recherche et première réponse réelle.
- `docs/checks/smoke-v1-real-2026-11-17.json` et `smoke-v1-real.json` : réponse finale,
  page, citation, refus et abstention.
- `artifacts/light-smoke-retry.log` : sortie du scénario complet réussi.
- `docs/checks/light-resume-2026-11-19.json` : services et 3 points revérifiés après reprise.

Ces exemples synthétiques ne sont pas un benchmark de pertinence. Le seuil léger
0,75 n'a pas été calibré sur un corpus industriel réel. La question sans information
a été refusée par le contrôle d'appui ; le modèle initial peut proposer une réponse
avant ce refus. Le contrôle LLM n'est pas une preuve formelle d'absence d'hallucination.

### Corrections apportées pendant ce développement

1. Profils explicites : modèle, cache, dimension, collection et garde cohérents.
   E5 exige ses préfixes `query:`/`passage:` ; les métadonnées et l'identité des
   documents portent le modèle, sa révision et le profil réels.
2. E5 est isolé dans un processus éphémère, terminé avant Ollama. CPU, lot de 1,
   entrées 256 tokens, chunks 192/32, top-k 2, contexte LLM 2048.
3. Surveillance des calculs avec réserve d'arrêt à 1 Gio, délai borné et arrêt de
   l'arbre du processus de calcul sous Windows. Aucun processus utilisateur fermé.
4. La première réponse avait une citation exacte mais inutile de page 2. Le
   contrôle d'appui doit maintenant sélectionner les seules preuves nécessaires ;
   le scénario complet a ensuite réussi avec uniquement la bonne page 1.
5. Premier lancement du scénario après redémarrage API : refus de connexion car
   FastAPI n'était pas encore prêt. Une attente bornée a été ajoutée, puis l'essai
   a été relancé avec succès. Les critères de réponse et d'accès n'ont pas été affaiblis.
6. Un test nouvellement écrit utilisait `with QdrantClient(...)`, non pris en charge
   par cette version ; il a été corrigé avec fermeture explicite. Les tests finaux
   après cette correction ont été interrompus : ne pas présenter un nombre de
   réussites non observé. Leur état définitif est consigné à la reprise ci-dessous.

### Mémoire observée

La réserve physique minimale échantillonnée pendant les premiers essais réels
était d'environ **1,71 Gio pour E5** et **1,96 Gio pour Ollama**, sans franchir la
réserve d'arrêt. Ces nombres viennent des journaux `artifacts/memory-e5.jsonl`
et `memory-models.jsonl` ; ce ne sont pas des pics exacts de mémoire privée.
Le profil léger exige 2,2 Gio avant chargement. Il ne modifie pas la garde BGE
de 5 Gio et refuse un cache ou un LLM académique dans le profil léger.

Le 19 novembre, environ 4,06 Gio étaient libres avant services ; après démarrage
Docker/WSL, la marge a chuté sous 1 Gio. Les services et l'index sont accessibles,
mais un nouveau test modèle doit attendre une marge suffisante. Le contrôle de
santé ne charge pas les modèles et ne doit pas être confondu avec ce contrôle RAM.

### État actuel des livrables

| Livrable | État |
| --- | --- |
| L1.1 | Architecture mise à jour avec deux profils ; BGE reste la cible académique |
| L1.2 | Ingestion et encodage E5 réels réussis sur les deux PDF ; OCR réel non validé |
| L1.3 | Collection légère 384, métadonnées et filtres réels ; collection BGE préservée |
| L1.4 | API et génération Ollama réelles réussies avec preuves contrôlées sur la démonstration |
| L1.5 | Streamlit actif sur 8501 ; parcours AppTest existants ; contrôle visuel navigateur non revendiqué |
| L1.6 | Preuves réelles enregistrées ; BGE et corpus industriel restent à évaluer |

### Utilisation et retour au profil académique

Interface : `http://127.0.0.1:8501` ; API : `http://127.0.0.1:8000/docs`.
Utiliser le jeton privé `technicien_pompes` du fichier local
`artifacts/demo-credentials.json`, dont aucune valeur n'est reproduite ici.
Question de démonstration : « Quelle est la pression nominale de la pompe P-100 ? ».
Les valeurs du corpus sont fictives et ne doivent pas guider une intervention réelle.

```powershell
# Depuis la racine, garder un seul serveur API et un seul Streamlit
& .\.venv\Scripts\python.exe -m uvicorn maintidoc.api.app:app --host 127.0.0.1 --port 8000
# Dans un autre terminal :
& .\.venv\Scripts\python.exe -m streamlit run src\maintidoc\ui\app.py --server.address 127.0.0.1 --server.port 8501 --server.maxUploadSize 20 --browser.gatherUsageStats false
```

Uniquement avec au moins 2,2 Gio libres et les services démarrés :

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py
```

Les sélections ci-dessous modifient seulement le profil dans `.env` ; redémarrer
ensuite FastAPI, sans ouvrir une deuxième instance sur le même port :

```powershell
& .\.venv\Scripts\python.exe -m maintidoc.core.profile academic
# Retour au profil léger :
& .\.venv\Scripts\python.exe -m maintidoc.core.profile light
```

Le succès léger ne valide pas BGE-M3, qui exige encore son propre essai réel.
Aucune phase 2, aucun agent, MCP ou fine-tuning n'a été commencé.

## Historique des contrôles avant implémentation du profil léger

Les sections suivantes sont conservées comme archives datées, et ne décrivent
pas l'état courant du profil léger.

## Contrôle mémoire et proposition de profil léger — 17:44 UTC

Le premier relevé Windows donne environ 3,10 Gio libres, puis le contrôle Python
3,03 Gio, sur 15,29 Gio utilisables. C: conserve environ 369 Gio libres. Les
empreintes BGE-M3 et de tous les fichiers Qwen sont conformes. Docker et Qdrant
sont actifs ; Ollama, FastAPI et Streamlit répondent en HTTP 200. `/api/ps` ne
signale aucun modèle chargé et la collection documentaire contient 0 point.

Les processus les plus consommateurs incluent VS Code (21 processus, working sets
additionnés d'environ 2702 Mio), Brave (23 processus, environ 1604 Mio), WSL
(environ 731 Mio), la compression mémoire Windows (966 Mio) et l'antivirus Windows
(328 Mio). Ces compteurs ne s'additionnent pas comme de la mémoire privée, car
ils peuvent inclure des pages partagées. Aucun processus n'a été fermé.

Le seuil actif restant à 5 Gio, aucune ingestion lourde, recherche BGE ou génération
Ollama n'a été lancée. Aucun modèle n'a été téléchargé. L'inspection des métadonnées
du modèle léger proposé ne télécharge pas ses poids et ne l'installe pas.

Le dernier passage léger donne **48 tests réussis, 2 ignorés, aucun échec**, en
18,34 secondes. Ruff et pip check réussissent. Les inférences BGE et Ollama ont
été explicitement désactivées pour cette suite ; le test de serveur Qdrant est réel
avec vecteurs déterministes. Les autres tests avec modèles restent des doublures.

| Réalisable maintenant | Nécessite davantage de ressources/préparation |
| --- | --- |
| Extraction, chunking, métadonnées et citations déterministes | Encodage BGE et recherche sémantique sur les PDF |
| ACL/API/erreurs et interface AppTest avec doublures | Réponse Ollama réelle et vérification de pertinence |
| Qdrant réel, indexation de petits vecteurs de test | Ingestion réelle des manuels et smoke_v1 complet |
| Présence/intégrité des poids, état des services | Profil léger : adaptation explicite et téléchargements autorisés |

La configuration légère proposée est documentée dans
[PROFIL_LEGER_V1.md](PROFIL_LEGER_V1.md) : E5 multilingue small (~471 Mo, 384
dimensions) et Qwen2.5:1.5b (~986 Mo), CPU, modèles successifs et collection séparée.
BGE-M3 reste la cible académique et le profil par défaut. **Cette proposition n'est
ni installée, ni implémentée, ni validée** ; son succès ne remplacerait pas la
validation BGE. Le budget mémoire réel reste à mesurer, sans promesse de tenir
dans les 3 Gio actuellement disponibles et sans abaisser la garde existante.

Preuves : `docs/checks/profil-leger-readiness.json`, `profil-leger-checks.json`,
`profil-leger-tests.xml` et `profil-leger-proposition.json`. Aucun code applicatif
ni réglage actif n'a été modifié ; seule la documentation est actualisée.
La phase 2 ne commence pas.

## Recontrôle le plus récent — 17:41 UTC

Preuve : `docs/checks/recontrole-v1-readiness.json`. Les empreintes BGE-M3 et de
tous les fichiers Qwen sont de nouveau conformes. Docker répond et les quatre
services HTTP retournent 200. Aucun modèle Ollama n'est chargé. La collection
`maintidoc_text_v1` contient toujours 0 point.

La mémoire libre est de 3,06 Gio au départ et 3,14 Gio après vérification, sous
le seuil configuré de 5 Gio. En conséquence, aucune ingestion lourde et aucun
appel à `smoke_v1.py` n'ont été lancés lors de ce recontrôle. Aucun téléchargement,
aucune modification fonctionnelle et aucune nouvelle instance de serveur.

Solution sans changer la V1 : enregistrer et fermer temporairement VS Code et les
onglets Brave inutilisés, puis exécuter le scénario depuis un PowerShell séparé
quand au moins 5 Gio sont libres. Les serveurs démarrés en arrière-plan restent
réutilisables ; ouvrir l'interface seulement après l'ingestion évite de multiplier
les onglets pendant la phase la plus coûteuse. Si la marge reste insuffisante,
redémarrer Windows après sauvegarde et lancer uniquement les services nécessaires,
sans rouvrir immédiatement l'IDE. La phase 2 n'est pas commencée.

## Dernier contrôle conditionnel de finalisation

Contrôle du 17 novembre 2026, relevé démarré à 17:36 UTC. Preuve complète :
`docs/checks/finalisation-v1-current.json` ; tests : `finalisation-v1-tests.xml`
et `finalisation-v1-tests.log` dans le même dossier. Ce contrôle est postérieur
à l'actualisation de téléchargement décrite plus bas.

| Vérification | Résultat réellement observé |
| --- | --- |
| BGE-M3 local | Poids de 2 271 145 830 octets présents ; SHA-256 recalculé conforme à la source officielle ; tokenizer/config présents |
| Qwen2.5:3b local | Modèle déclaré par Ollama ; manifeste et chacun des cinq blobs revérifiés par SHA-256 ; taille déclarée 1 929 912 432 octets |
| RAM | 2,74 Gio au premier relevé Windows, puis 2,84 à 2,90 Gio pendant les contrôles ; seuil du projet : 5 Gio |
| Disque C: | Environ 369,38 Gio libres |
| Docker / Qdrant | Moteur accessible ; conteneur 1.20.0 actif ; HTTP 6333 répond 200 |
| Ollama | HTTP 11434 répond ; Qwen installé ; `/api/ps` confirme aucun modèle chargé |
| FastAPI / Streamlit | HTTP 8000 et 8501 répondent ; instances existantes réutilisées sans doublon |
| Dépendances RAG | Paquets et modules nécessaires présents ; `pip check` code 0 ; aucune installation |
| Tests légers et Qdrant réel | 48 réussis, 2 ignorés, aucun échec ; Ruff code 0 |
| Collection documentaire | `maintidoc_text_v1`, cosine, 1024 dimensions, index de groupes/document présents, **0 point** |
| Ingestion BGE / smoke / question générative | Non lancés pendant ce contrôle, car la garde mémoire n'est pas satisfaite |

**Décision : aucun téléchargement et aucun chargement de modèle lourd.** Le statut
HTTP `ok` de `/health` atteste ici la présence des services et fichiers, pas la
possibilité de charger les modèles avec la mémoire actuellement disponible.

Les tests ignorés sont les inférences BGE et Ollama réelles. Le test Qdrant
réussi utilise des vecteurs déterministes de petite taille ; il ne prouve pas
l'indexation sémantique des deux manuels. Les réponses générées et leurs citations
ne sont donc toujours pas déclarées validées de bout en bout.

### Solutions adaptées aux 16 Go de RAM

- Enregistrer le travail et fermer les fenêtres VS Code et onglets Brave inutilisés.
  Ces applications figurent parmi les plus gourmandes au relevé. Garder au plus
  la fenêtre du projet et un onglet MaintiDoc ; fermer l'IDE pour un test manuel
  reste possible si le travail est enregistré et les serveurs tournent séparément.
- Conserver le profil actuel : CPU, lots BGE de 1, séquences limitées à 512 tokens,
  un seul worker API et déchargement BGE avant Ollama. Ne pas lancer d'autre modèle
  ni de test d'inférence en parallèle.
- Si fermer les applications ne suffit pas, redémarrer Windows après sauvegarde,
  puis démarrer seulement Docker/Qdrant, Ollama, FastAPI, Streamlit et un onglet
  navigateur. Remesurer avant de lancer le scénario. Aucun redémarrage automatique
  ni changement de configuration Windows n'a été effectué.
- Ne pas arrêter WSL/Docker pendant l'essai : Qdrant en dépend. Ne pas abaisser
  la garde mémoire pour forcer un chargement ; viser 6 Gio pour garder une marge.

Prochaine action : libérer au moins 5 Gio, puis lancer depuis la racine :

```powershell
$ramState = Get-CimInstance Win32_OperatingSystem
[math]::Round($ramState.FreePhysicalMemory / 1024 / 1024, 2)

# Uniquement si le résultat est au moins 5 :
& .\.venv\Scripts\python.exe scripts\smoke_v1.py
```

Interface déjà démarrée : `http://127.0.0.1:8501`. Elle est accessible, mais les
questions documentaires ne pourront produire des réponses fondées sur les manuels
qu'après réussite de leur ingestion. Aucune fonctionnalité de phase 2 n'est commencée.

## Actualisation après téléchargement autorisé

Les deux modèles ont été téléchargés **séquentiellement, après accord explicite** :

| Modèle | Présence et vérification sur disque | Source officielle |
| --- | --- | --- |
| BGE-M3 | 2 271 145 830 octets ; SHA-256 conforme au dépôt, révision figée | https://huggingface.co/BAAI/bge-m3 |
| Qwen2.5:3b | 1 929 912 432 octets déclarés ; manifeste et tous les blobs vérifiés ; Q4_K_M | https://ollama.com/library/qwen2.5:3b |

Environ 373,3 Gio libres avant téléchargement, 369,4 Gio après. Aucun modèle n'a
été chargé pour inférence après téléchargement ; `/api/ps` retourne une liste vide.
La RAM libre après vérification est d'environ **2,80 Gio**, toujours sous le seuil
de 5 Gio. Le scénario lourd n'a pas été relancé après téléchargement, conformément
à la demande de vérifier d'abord le disque sans inférence immédiate.

Les quatre services existants ont été réutilisés, sans second serveur à l'écoute :
FastAPI 8000, Streamlit 8501, Qdrant 6333 et Ollama 11434, tous sur localhost.
Les couples parent/enfant Python correspondent au lanceur Windows de `.venv` et
au processus serveur, pas à deux instances indépendantes sur un même port.

Le test `smoke_v1.py` a été exécuté **avant les téléchargements** et refusé par la
garde mémoire (2,40 Gio libres). Ce refus n'est pas un résultat de RAG réussi.
La suite légère exécutée pendant cette session a donné 48 réussites et 2 ignorés.
Les PDF ont été lus/découpés ; la collection Qdrant contient toujours 0 point.

Preuves actuelles : `docs/checks/execution-v1-current.json`,
`execution-v1-tests.xml`, `models-official-sources.json` et
`models-download-verification.json`. Les autres tableaux de tests ci-dessous
décrivent également les contrôles précédents, avec leurs limites.

### Libérer la RAM avant l'essai réel

Les working sets additionnés des processus observés sont approximativement :
VS Code 2,6 Gio, Brave 1,6 Gio et WSL/Docker 1,0 Gio. Ces sommes peuvent compter
des pages partagées ; ce ne sont pas des mesures exactes de mémoire privée.

1. Enregistrer le travail, fermer les fenêtres VS Code inutilisées et conserver
   celle de MaintiDoc. Fermer les onglets/fenêtres Brave inutiles, en gardant au
   plus l'onglet de l'application pour le prochain essai.
2. Utiliser au besoin le Gestionnaire des tâches (`Ctrl+Maj+Échap`), trié par
   mémoire, pour identifier les applications encore inutilisées. Ne pas arrêter
   WSL/Docker pendant le test, car Qdrant en dépend.
3. Viser idéalement 6 Gio libres, puis vérifier la marge une fois le navigateur
   ouvert. Ne pas abaisser la garde mémoire pour forcer un chargement.
4. Quand au moins 5 Gio sont disponibles, le script `smoke_v1.py` pourra ingérer
   les deux PDF puis interroger Ollama, en déchargeant BGE avant le LLM.

```powershell
$ramState = Get-CimInstance Win32_OperatingSystem
[math]::Round($ramState.FreePhysicalMemory / 1024 / 1024, 2)

# Seulement après avoir libéré au moins 5 Gio :
& .\.venv\Scripts\python.exe scripts\smoke_v1.py
```

## Conclusion de validation

**Le socle documentaire, les contrôles d'accès et les connexions aux services sont
testés. La validation du RAG génératif complet reste bloquée.** Aucun résultat
d'inférence BGE-M3 ou Ollama n'est présenté comme réussi.

La RAM libre mesurée est passée d'environ 2,08 Gio à environ 2,7–2,9 Gio, sur
15,29 Gio utilisables. Malgré la fermeture d'applications, elle reste sous la garde
conservatrice de **5 Gio libres avant chargement**. Aucun modèle lourd n'a été chargé.
Le détail horodaté de chaque exécution et sa durée figurent dans les preuves JSON/XML.

## Services réellement vérifiés

| Élément | Observation réelle | État |
| --- | --- | --- |
| Python / environnement | Python 3.13.15 x64, `.venv`, pip check sans conflit | Réussi |
| Docker Desktop | Démarré ; moteur 29.8.2 accessible | Réussi |
| Docker Compose | 5.5.1 ; configuration validée | Réussi |
| Qdrant | Conteneur 1.20.0 démarré, HTTP 6333 accessible | Réussi |
| Collection V1 | Création par l'API ; collection vide tant que l'ingestion BGE est bloquée | Partiel |
| Ollama | Serveur 0.33.2 accessible sur 11434 ; Qwen2.5:3b installé, non chargé | Serveur et disque vérifiés, inférence non validée |
| BGE-M3 | Config, tokenizer et poids présents, empreinte conforme | Disque vérifié, inférence non validée |
| FastAPI | Lancé sur 8000 ; health HTTP 200, modèles détectés | Réussi |
| Streamlit | Lancé sur 8501 ; endpoint santé HTTP 200 | Démarrage réussi |
| Contrôle visuel navigateur | Échec de connexion au pipe natif de contrôle Windows | Non réalisé |

Après les téléchargements, l'API indique `qdrant=ok`, `auth=configured`,
`ollama=ok`, `bge_m3=cached`. Le contrôle de santé ne charge aucun poids et ne
teste pas une réponse : cet état ne constitue pas une validation du RAG complet.

## Tests et preuves

Suite finale : **48 tests réussis, 2 ignorés, aucun échec, aucune erreur**.
Un avertissement attendu indique que les index payload ne sont pas émulés par
le client Qdrant en mémoire. Le serveur Qdrant réel est testé séparément.

| Contrôle | Environnement | Résultat |
| --- | --- | --- |
| Imports des modules de phase 1 | Paquets réellement installés ; interface exécutée via AppTest | Réussi |
| Ruff, formatage, compilation, pip check | Code et `.venv` réels | Réussis |
| Configuration et `.env.example` | Chargement effectif, invariants conservés | Réussis |
| Extraction, chunking, métadonnées, limites PDF | Tests isolés et PDF de démonstration réels | Réussis |
| Idempotence, ACL, listing, sources, erreurs API | API de test + Qdrant en mémoire | Réussis |
| Upsert, dédoublonnage et filtres de groupes | Vrai serveur Qdrant, collection temporaire, vecteurs déterministes | Réussis |
| Réponse générative, références et contrôle d'appui | Réponses/verdicts simulés | Logique réussie, qualité modèle non mesurée |
| Streamlit : jeton, question, sources, PDF, erreurs, changement d'identité | AppTest + API simulée | Réussis |
| API réelle : identité, 401, 403, liste vide, abstention, cache incomplet 503 | HTTP localhost et comptes locaux | Réussis |
| BGE réel et génération Ollama réelle | Non activés, poids absents et RAM insuffisante | 2 tests ignorés |

Les tests de serveur utilisent de petits vecteurs constants : ils **ne prouvent
pas une recherche sémantique BGE-M3**. Les tests AppTest vérifient les composants
et interactions du script, pas un rendu visuel dans un navigateur réel.

Preuves reproductibles :

- `docs/checks/validation-v1-tests.xml` et `validation-v1-tests.log` : suite finale.
- `docs/checks/validation-v1-final.json` : commandes, codes de sortie, imports.
- `docs/checks/validation-v1-runtime.json` : vrais PDF, tokenizer et HTTP réels.
- `docs/checks/validation-v1-model-readiness.json` : RAM, cache et poids du dépôt.
- `docs/checks/validation-v1-baseline.xml` : suite avant correction, 35 réussis / 3 ignorés.
- `artifacts/validation-*.log` : journaux locaux des serveurs, hors Git.

Les rapports de préparation et `phase1-*` antérieurs restent des instantanés
historiques ; ce rapport et les fichiers `validation-v1-*` décrivent l'audit actuel.

## Scénario demandé avec les deux PDF

Les documents utilisés sont les PDF synthétiques existants, sans validité industrielle.

| Étape | Résultat réellement constaté |
| --- | --- |
| 1. Charger les documents | Lecture locale des deux PDF réussie ; ingestion indexante HTTP bloquée en 503 sans poids |
| 2. Extraire texte/métadonnées | Pompe : 2 pages / groupe pompes ; compresseur : 1 page / groupe compresseurs |
| 3. Découper les passages | Tokenizer BGE réel, sans poids : 2 passages pompe (115 et 91 tokens), 1 compresseur (114 tokens) ; offsets/pages vérifiés |
| 4. Générer les embeddings | Non exécuté : poids désormais présents, marge RAM insuffisante |
| 5. Indexer les PDF dans Qdrant | Non exécuté avec BGE ; indexation/ACL validées uniquement avec vecteurs de test |
| 6. Poser une question | Endpoint réel appelé : abstention correcte sur collection vide ; réponse documentaire générée non validée |
| 7. Vérifier la pertinence | Bloqué : aucune réponse réelle des modèles disponible |
| 8. Vérifier les citations | Validateur et pages testés localement ; citations issues d'une génération réelle encore à vérifier |
| 9. Vérifier les droits | 401 sans jeton et 403 pour groupe tiers sur API réelle ; filtrage Qdrant réel et accès aux sources en tests isolés |
| 10. Sans information pertinente | Abstention réelle sans document autorisé ; absence sémantique sur corpus BGE indexé encore à valider |

## Corrections réalisées

1. **Téléchargement incomplet BGE-M3.** Le script ne sélectionnait que des poids
   safetensors alors que la révision officielle distribue `pytorch_model.bin`.
   La sélection vérifie maintenant les fichiers du dépôt, prend le format présent
   et contrôle le cache après téléchargement. Ce téléchargement a ensuite été
   autorisé et réalisé, avec vérification de l'empreinte sans chargement du modèle.
2. **Faux positif du healthcheck.** Une simple présence de `config.json` ne suffit
   plus. Sans poids, l'API annonce `weights_missing`, pas `cached`.
3. **Chunking inutilement lié au modèle lourd.** Le tokenizer rapide est maintenant
   utilisable seul. Son API a été corrigée et testée ; les vrais PDF ont ensuite
   été découpés sans charger BGE.
4. **Protection mémoire.** Contrôle Windows avant BGE ou Ollama, sans import de
   PyTorch pour ce contrôle. Refus explicite si moins de 5 Gio disponibles.
   Ce seuil réduit le risque mais ne garantit pas le pic mémoire futur.
5. **Erreur de saisie.** Une entrée dépassant la limite de tokens produit une erreur
   de requête 400, plutôt qu'une fausse indisponibilité de service.
6. **Génération distinguée de l'extraction.** Le chemin Ollama prépare une réponse
   française avec preuves, puis un second contrôle d'appui. Les réponses précisent
   `mode=generative`, `extractive` ou `none`.
7. **Contrôles du texte généré.** Refus des références fabriquées et nombres absents
   des preuves ; aucune publication sans citations exactes et verdict d'appui positif.
8. **Interface.** La réponse précédente est effacée avant une nouvelle question,
   y compris si celle-ci échoue. Le mode de réponse est affiché et le délai HTTP
   est adapté aux deux appels locaux de génération/contrôle.
9. **Scénario réel renforcé.** `smoke_v1.py` vérifie le mode génératif, la valeur
   attendue, la page et le texte original, les téléchargements authentifiés,
   le refus du groupe tiers et une question sans information dans le corpus.

## Génératif : ce qui est préparé et ce qui reste non démontré

L'ancienne réponse était un assemblage de passages, même lorsque leur sélection
passait par Ollama. Ce n'était pas une synthèse générative.

Le nouveau chemin appelle réellement `ChatOllama` sur le serveur local **lorsque
le modèle et la RAM seront disponibles**. Il exige un JSON `{answer, evidence}`,
valide les citations côté serveur et demande un second verdict d'appui à Ollama.
Les références finales proviennent uniquement des chunks autorisés.

Ce chemin est testé avec des doublures, **pas avec un modèle réel**. Un contrôle
LLM n'est pas une preuve formelle de fidélité ; la qualité du français, l'absence
d'hallucinations, le choix des preuves et l'abstention sur question hors corpus
restent à évaluer sur les modèles réels. Aucun score de pertinence ou de latence
n'est inventé. Les modèles ne sont jamais téléchargés au cours d'une requête.

## Limites restantes

- Poids désormais installés et vérifiés ; inférences BGE/Ollama encore non validées.
- RAM libre insuffisante pour charger confortablement les modèles ; pas d'essai forcé.
- OCR Tesseract réel non installé/testé ; seules sa préparation et ses erreurs sont testées.
- Contrôle visuel bloqué par le connecteur natif indisponible, malgré HTTP/AppTest réussis.
- Authentification de démonstration locale, un seul worker, pas de durcissement public.
- Versions immuables : une nouvelle ACL n'efface pas les accès d'un ancien snapshot.
- Documents du professeur absents ; conformité exacte à leur feuille de route à confirmer.

## État des livrables

| Livrable | État de validation |
| --- | --- |
| L1.1 — Cadrage/architecture | Rédigé et actualisé ; consignes PDF du professeur absentes |
| L1.2 — Ingestion | Extraction, métadonnées et découpage vérifiés ; poids installés, OCR et encodage réel non validés |
| L1.3 — Qdrant | Serveur, schéma, upsert et ACL testés ; embeddings des PDF non indexés |
| L1.4 — API/RAG | API et sécurité testées ; chemin génératif préparé, validation réelle bloquée |
| L1.5 — Interface | Serveur et AppTest vérifiés ; contrôle visuel et parcours génératif réel incomplets |
| L1.6 — Rapport de tests | Résultats réels consignés ; essais modèle explicitement ignorés/bloqués |

**La phase 1 n'est donc pas déclarée entièrement validée de bout en bout.**
La phase 2 ne commence pas.

## Commandes PowerShell exactes

Toutes les commandes sont à lancer depuis la racine du projet ouvert.
Les services sont déjà démarrés pendant cet audit ; ne pas lancer une deuxième
instance sur les mêmes ports. Pour un prochain démarrage :

```powershell
# RAM libre en Gio : attendre au moins 5 Gio avant de charger les modèles
$ramState = Get-CimInstance Win32_OperatingSystem
[math]::Round($ramState.FreePhysicalMemory / 1024 / 1024, 2)

# Docker Desktop, puis attendre que docker info réussisse
Start-Process -FilePath "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe" -WindowStyle Hidden
docker info
docker compose -f infra\docker\compose.qdrant.yml up -d
docker compose -f infra\docker\compose.qdrant.yml ps
Invoke-RestMethod http://127.0.0.1:6333/
```

Terminal Ollama séparé, seulement si le serveur n'est pas déjà démarré :

```powershell
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_KEEP_ALIVE = '0'
ollama serve
```

Autre terminal : préparation explicite des poids. Prévoir environ 2,3 Go pour BGE
et environ 2 Go supplémentaires pour le petit LLM. Le téléchargement écrit sur
disque ; le chargement en RAM est une étape distincte, protégée par la garde.

```powershell
& .\.venv\Scripts\python.exe scripts\download_bge.py --confirm
ollama pull qwen2.5:3b
ollama list
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Terminal FastAPI, un seul worker :

```powershell
& .\.venv\Scripts\python.exe -m uvicorn maintidoc.api.app:app --host 127.0.0.1 --port 8000
```

Terminal Streamlit :

```powershell
& .\.venv\Scripts\python.exe -m streamlit run src\maintidoc\ui\app.py --server.address 127.0.0.1 --server.port 8501 --server.maxUploadSize 20 --browser.gatherUsageStats false
```

Ouvrir `http://127.0.0.1:8501`. Saisir un jeton personnel du fichier local privé
`artifacts/demo-credentials.json` ; aucun jeton n'est reproduit dans ce rapport.
Swagger : `http://127.0.0.1:8000/docs`.

Vérifications légères, sans poids chargés :

```powershell
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m ruff check src scripts tests
& .\.venv\Scripts\python.exe -m ruff format --check src scripts tests
& .\.venv\Scripts\python.exe -m compileall -q src scripts tests
$env:MAINTIDOC_TEST_QDRANT_URL = 'http://127.0.0.1:6333'
& .\.venv\Scripts\python.exe -m pytest -q
& .\.venv\Scripts\python.exe scripts\validate_v1.py
Invoke-RestMethod http://127.0.0.1:8000/health
```

Seulement après poids installés et RAM suffisante, exécuter séquentiellement :

```powershell
$env:MAINTIDOC_TEST_MODELS = '1'
& .\.venv\Scripts\python.exe -m pytest tests\integration\test_live_services.py::test_real_bge_cpu -q
Remove-Item Env:MAINTIDOC_TEST_MODELS

$env:MAINTIDOC_TEST_OLLAMA = '1'
& .\.venv\Scripts\python.exe -m pytest tests\integration\test_live_services.py::test_real_ollama -q
Remove-Item Env:MAINTIDOC_TEST_OLLAMA

& .\.venv\Scripts\python.exe scripts\smoke_v1.py
```

Si une garde mémoire refuse une opération, fermer d'autres applications puis
réessayer ; ne pas abaisser artificiellement le seuil pour contourner ce refus.
Ne déclarer le RAG complet validé qu'après réussite des essais réels et revue
manuelle des réponses/pages selon `docs/phases/DEMO_V1.md`.
