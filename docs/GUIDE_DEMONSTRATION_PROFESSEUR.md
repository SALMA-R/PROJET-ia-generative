# Démonstration MaintiDoc devant le professeur

Durée indicative : 8 à 12 minutes. Tous les équipements et manuels DEMO sont fictifs.

## Préparer avant la séance

Depuis la racine du projet, conserver les comptes, modèles et données existants.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
& .\.venv\Scripts\python.exe scripts\prepare_demo_catalog.py
```

Ouvrir **http://127.0.0.1:8503**. Le lanceur active le choix de compte local dans
l'encadré Connexion. Sélectionner `responsable_pompes`, sans afficher ou recopier
le jeton pendant la projection. L'API reste sur http://127.0.0.1:8003.

Pour la génération, Ollama doit répondre et les poids E5-small/Qwen2.5:1.5b doivent
être présents. Aucun téléchargement n'est lancé automatiquement. Ne pas démarrer
Docker pour ce parcours : il utilise le moteur Qdrant local réel et un stockage
séparé. Conserver une marge mémoire ; les modèles sont chargés successivement.

## Scénario principal dans une conversation — vérifié le 9 décembre

L'Assistant IA s'ouvre par défaut. À gauche, choisir DEMO-P100. Au centre,
poser « Quelle est la pression nominale de la pompe P-100 ? » et demander aussi
l'historique MCP. Le parcours réel a produit une réponse de 4 bars citant le manuel
pompe page 1, avec l'historique fictif retourné par MCP à droite. Vérifier la réponse
du jour et ouvrir le PDF ; cette réussite ne garantit pas toute autre question.

Dans le même fil, ouvrir « Préparer un ticket dans cette conversation », saisir
un titre et une description clairement fictifs, puis préparer. Montrer la pause
LangGraph et le bouton désactivé avant accord ; relire le contenu exact, cocher
l'approbation et créer, ou annuler. La création par MCP et son idempotence ont été
testées. La préparation actuelle est saisie/revue, pas une rédaction IA autonome.

La photographie peut être jointe dans ce même assistant **quand un vrai VLM est
configuré**. Actuellement VLM/CLIP sont désactivés : expliquer ce blocage et ne
présenter ni la mire de test ni un résultat simulé comme une analyse réelle.
La démonstration académique complète avec photo, figure, bot et fine-tuning mesuré
reste à réaliser. Voir [le bilan de reprise](RECUPERATION_VERSION_COMPLETE.md).
Les pages ci-dessous restent utiles comme vues complémentaires.

## Parcours à présenter

1. **Tableau de bord** — expliquer les compteurs réellement retournés, le périmètre
   des groupes et la disponibilité des services. Montrer les accès rapides.
2. **Gestion documentaire** — ouvrir le manuel pompe, sa version et sa famille.
   Consulter la source puis télécharger le PDF original. Expliquer les états
   « préparé » et « indexé » : préparer un PDF seul ne le rend pas recherchable.
3. **Assistant IA** — poser : « Quelle est la pression nominale de la pompe P-100 ? »
   La réponse attendue pour le manuel synthétique est **4 bars**, page **1**.
   Vérifier la réponse du jour et ouvrir sa citation, plutôt que promettre un résultat
   avant l'exécution. Montrer l'historique et la nouvelle conversation.
4. **Absence de source** — demander la température maximale admissible de la pompe.
   Le manuel ne la documente pas : attendre une abstention ou une clarification,
   sans citation fabriquée.
5. **Analyse multimodale** — expliquer l'importation JPEG/PNG, l'aperçu et les preuves.
   Si le VLM est désactivé, le bouton d'analyse reste désactivé et la limite est affichée.
   Ne pas prétendre analyser une photographie avec un modèle réel absent.
6. **Maintenance et tickets** — choisir `DEMO-P100`, cliquer sur la consultation MCP.
   Présenter l'historique fictif réellement lu et les tickets existants.
7. Préparer « Inspection fictive de la pompe » avec une description DEMO.
   Montrer le contenu exact, l'empreinte et l'état « Validation humaine attendue ».
   Le bouton de création doit être désactivé tant que la case n'est pas cochée.
8. Cocher l'approbation explicite puis créer le ticket. Montrer son identifiant et
   reconsulter la liste. Aucun équipement industriel n'est actionné.
9. Préparer un second brouillon puis l'annuler. Le serveur interdit sa création
   avec une autorisation annulée. Les tests vérifient aussi expiration et idempotence.
10. Passer au compte `responsable_compresseurs` : le manuel pompe et les états privés
    précédents disparaissent. Montrer le manuel compresseur autorisé.
11. **Paramètres** — montrer profil léger, RAM disponible, état des modèles et
    vérification MCP à la demande. Ne jamais projeter les fichiers de secrets.

## Contrôles reproductibles

```powershell
# Six pages AppTest et HTTP réel, sans nouvelle génération :
& .\.venv\Scripts\python.exe scripts\validate_live_ui.py
# Même parcours avec question générative réelle, si les ressources le permettent :
& .\.venv\Scripts\python.exe scripts\validate_live_ui.py --ask-real
# Scénario RAG complet, deux PDF, citations et ACL :
& .\.venv\Scripts\python.exe scripts\smoke_v1.py --api http://127.0.0.1:8003
```

Ne pas lancer ces scénarios d'inférence simultanément. Le script RAG peut mettre
plusieurs minutes sur CPU ; attendre la fin avant une nouvelle question.

## Ce qu'il faut annoncer honnêtement

- Le scénario léger réel peut être démontré ; BGE-M3 reste la cible académique.
- CLIP/VLM et reranker adapté ne sont pas validés avec leurs modèles réels.
- Aucun fine-tuning ni gain nDCG/MRR n'est revendiqué sans corpus vérifié et mesures.
- Les 150 fiches restent synthétiques et non relues.
- Telegram réseau, PostgreSQL, MinIO et Docker exigent des essais complémentaires.
- Une vérification AppTest, même avec HTTP réel, n'est pas une inspection visuelle
  complète dans un navigateur. Les captures ne doivent être ajoutées qu'après prise réelle.

Les résultats du jour et blocages sont dans [le rapport final](RAPPORT_FINAL_MAINTIDOC.md).
Les [captures réelles et contrôles responsive](RAPPORT_CORRECTION_INTERFACE.md)
sont disponibles. Pour les commandes et résultats de la dernière vérification,
consulter [le rapport de tests](RAPPORT_TESTS.md).
