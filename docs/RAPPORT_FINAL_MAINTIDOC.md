# Rapport final MaintiDoc — 2 décembre 2026

## Périmètre et conclusion

Complément du 3 décembre : [nettoyage et comptages](RAPPORT_NETTOYAGE.md),
[tests finaux et nouvelle exécution RAG](RAPPORT_TESTS.md).
Les résultats datés ci-dessous restent conservés comme historique de validation.

Le projet existant a été corrigé et son interface complète remaniée, sans recréer
la racine ni remplacer les fonctions IA par des réponses prédéfinies. Le scénario
RAG léger et le circuit de maintenance fonctionnent réellement sur cette machine.
**Le projet n'est pas déclaré académiquement achevé à 100 %** : modèles multimodaux,
fine-tuning et campagnes expérimentales restent incomplets.

## Audit indépendant et tests

| Exécution | Réussis | Échecs | Ignorés | Sous-tests |
| --- | ---: | ---: | ---: | ---: |
| État initial reproduit | 183 | 0 | 7 | 10 réussis |
| Suite finale après corrections | **202** | **0** | **7** | **10 réussis** |

Suite finale : 106,36 s, preuve JUnit et log sous
`artifacts/audit-20261202-commit-ready.*`. Ruff check, Ruff format et pip check
conformes. La syntaxe PowerShell du lanceur est vérifiée.
Les tests ignorés concernent le serveur Qdrant distant, BGE-M3, Ollama dans la
suite automatisée, CLIP, VLM, PostgreSQL et MinIO. Ils ne sont pas comptés comme réussis.
L'essai Ollama réel ci-dessous est une validation séparée du test ignoré de la suite.

La synthèse publique est [le contrôle final](checks/final-validation-20261202.json).

## Résultats réellement exécutés en direct

- **RAG réel** : `smoke_v1.py --api http://127.0.0.1:8003`, sortie 0. Deux PDF
  synthétiques ingérés, embeddings E5-small locaux, Qdrant persistant local,
  génération Qwen2.5:1.5b via Ollama CPU.
- Réponse observée : « La pression nominale de la pompe fictive P-100 est de
  4 bars. » Citation du manuel pompe, version 1.0, page 1 ; correspondance du texte
  et comparaison octet par octet du PDF téléchargé vérifiées par le scénario.
- Compte pompes : source compresseur refusée en 404, information réservée absente
  de la réponse. Température non documentée : aucune citation publiée.
- **Interface** : six pages exécutées avec AppTest et HTTP réel vers FastAPI ;
  source PDF consultée, changement de groupe testé, formulaire de question réellement
  génératif et citation page 1 contrôlés.
- **Maintenance** : historique MCP réel, brouillon, approbation explicite de test,
  création d'un ticket fictif puis répétition idempotente. Aucun équipement physique.
- **Services** : API 8003, Streamlit 8503, Ollama 11434 démarrés ; un seul écouteur
  par port. Les services préexistants ont été réutilisés, le backend a été redémarré
  de manière ciblée pour appliquer sa configuration locale.

Preuves : [RAG](checks/smoke-v1-real-20261202.json),
[interface avec génération réelle](checks/live-ui-realrag-20261202.json),
[interface finale sans nouvelle inférence](checks/live-ui-20261202.json).
Les preuves historiques sont conservées séparément.

## Erreurs et incohérences corrigées

1. Chargement automatique des jetons de démonstration : désormais opt-in explicite
   pour la démonstration locale, désactivé par défaut hors lanceur.
2. Six onglets calculés à chaque interaction : navigation à six pages, rendu de
   la seule page sélectionnée et cache HTTP limité au rendu et à l'identité.
3. Champs de tickets non soumis susceptibles de persister entre comptes : effacement
   des champs privés, conversations, photos et sources au changement d'identité/droits.
4. Mauvaise lecture de certaines clés de santé et de capacités : utilisation des
   véritables champs API ; aucun état « disponible » déduit d'un modèle absent.
5. Réponses structurées visuelles affichées comme texte brut : observations,
   incertitudes, clarifications et sources rendues séparément en français.
6. Erreurs réseau/HTTP/JSON : messages compréhensibles, sans exception ou jeton brut ;
   refus des URL externes et des redirections pour les appels authentifiés.
7. Statistiques SQL bornées à 500 parcours : calcul sur les parcours autorisés,
   distinction des tickets ouverts et créés. Nombre de documents explicitement
   partiel si un index est inaccessible.
8. Consultation PDF dépendante de l'indexation : ajout d'une préparation réelle
   sans modèle, avec ACL, extraction, empreinte et stockage privé. Statut « préparé »
   distinct de « indexé », sans déclassement d'un document déjà indexé.
9. Besoin mémoire de Docker : option Qdrant local réelle, persistante, isolée du
   stockage serveur. Le mode serveur reste disponible ; aucun index n'a été supprimé.
10. Doublons de règles Git et inclusion possible d'un clone imbriqué : règles
    dédupliquées, clone exclu, contrôle des fichiers suivis et de l'historique.

Un premier script de validation AppTest utilisait une propriété non exposée par
la version installée (`filtered_state`) : corrigé avec l'API publique de session,
puis réexécuté avec succès. Les tentatives échouées restent dans les journaux locaux.

## Interface professionnelle

L'entrée reste `src/maintidoc/ui/full_app.py`. La composition, les pages, le client
HTTP et le rendu des réponses sont séparés en modules. Le thème est local : bleu
nuit, pétrole, blanc et gris, cartes, espacements, formulaires et CSS responsive.
Aucune police distante ni image artificielle présentée comme capture.

Pages : Tableau de bord ; Assistant IA ; Analyse multimodale ; Gestion documentaire ;
Maintenance et tickets ; Paramètres. Boutons reliés aux véritables routes, sources
privées persistantes entre rafraîchissements, cases d'approbation liées au brouillon.
Le backend ne gère pas la priorité des tickets ; aucun champ inopérant n'a été ajouté.

**Complément visuel du 2 décembre :** lors du premier audit, le canal navigateur
était indisponible. La reprise a ensuite permis une inspection réelle dans Edge,
les captures masquées et les contrôles responsive documentés dans le
[rapport UI/UX](RAPPORT_CORRECTION_INTERFACE.md). Le zoom natif et les parcours
longs restent à vérifier manuellement. Les tests AppTest seuls ne certifient pas
l’apparence pixel par pixel sur tous les écrans.

## Nettoyage

- 33 répertoires de caches Python/pytest/Ruff supprimés après vérification de leur
  chemin résolu dans le workspace. Ils sont régénérables et ignorés par Git.
- Aucun fichier source, donnée, poids, rapport académique ou preuve expérimentale
  important supprimé. `.venv` conservé.
- Journaux, bases locales et artefacts conservés hors publication : ils peuvent
  servir de preuves et n'ont pas été effacés arbitrairement.
- `PROJET ia generative` contient un clone Git distinct, lié à un autre dépôt,
  et seulement `.gitattributes` comme fichier suivi. Il reste intact sur disque,
  explicitement exclu du dépôt parent et du contexte Docker.

L'inventaire privé de nettoyage est `artifacts/cleanup-20261202.json`.

## État des quatre phases

| Phase | État réel |
| --- | --- |
| V1 | Pipeline conservé ; scénario génératif léger réel réussi le 2 décembre ; BGE-M3 non revalidé en inférence |
| V2 | Extraction et intégrations développées ; tests avec doubles ; CLIP/VLM réels, annotations et fine-tuning restants |
| V3 | LangGraph et MCP réels ; approbation, accès, annulation, reprise et idempotence testés sur données fictives |
| V4 | Interface et API locales exécutées ; Telegram réseau, PostgreSQL/MinIO et conteneurs encore non validés |

Les PDF officiels du professeur et les annotations vérifiées sont toujours absents
des répertoires prévus. Les 150 fiches sont synthétiques et non relues.
Aucun gain nDCG@5/MRR@10 ni résultat de fine-tuning n'a été fabriqué.

## Ressources et limites

Python 3.13.15, 16 Go de RAM. Première mesure : 4,59 Gio libres et 359,47 Gio de disque.
Une mesure avant inférence a relevé 4,81 Gio libres. Ce sont des instantanés,
pas des pics mémoire. Les gardes contrôlent le chargement ; elles ne garantissent
pas l'absence de tout dépassement mémoire.
Aucun nouveau poids ni nouvelle bibliothèque n'a été téléchargé pour cette mission.
E5-small et Qwen1.5b ont été chargés successivement sur CPU ; VLM/CLIP désactivés.
Le serveur Qdrant Docker n'est pas démarré ; le SDK local réel sert la démonstration.
Les index payload du mode serveur ne sont pas accélérés en mode local ; les
filtres ACL restent appliqués et vérifiés. Un seul backend par stockage local.

## GitHub

Dépôt parent sur `main`, cible `https://github.com/SALMA-R/MaintiDoc.git`.
L'historique local accessible et les fichiers publiables sont inspectés par
`scripts/audit_publication.py` : aucun secret connu ni motif de clé privée détecté,
aucun fichier privé suivi ni blob trop volumineux signalé. Contrôle heuristique,
qui ne garantit pas l'absence de tout secret inconnu.

Le dépôt distant a répondu **Repository not found** : accès ou existence à clarifier.
Son contenu distant n'a donc pas pu être analysé. Aucune publication effectuée.
Le commit local demandé est préparé après les contrôles. Le push nécessite votre
confirmation, l'accès au dépôt et la vérification d'une mise à jour non destructive.
Aucun `push --force` et aucune réécriture d'historique ne sont réalisés.

## Lancement et démonstration

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
& .\.venv\Scripts\python.exe scripts\prepare_demo_catalog.py
```

Interface : http://127.0.0.1:8503 ; Swagger : http://127.0.0.1:8003/docs.
Ollama doit répondre pour la génération ; les poids locaux doivent être présents.
Si aucun serveur Ollama n'est actif :

```powershell
$env:OLLAMA_NUM_PARALLEL='1'
$env:OLLAMA_MAX_LOADED_MODELS='1'
$env:OLLAMA_KEEP_ALIVE='0'
ollama serve
```

Suivre [le guide professeur](GUIDE_DEMONSTRATION_PROFESSEUR.md). Question à poser :
**« Quelle est la pression nominale de la pompe P-100 ? »**
