# Scénario de démonstration V1

## Préconditions

Suivre le README : Qdrant, Ollama, FastAPI et Streamlit démarrés, comptes locaux,
PDF fictifs et modèles du profil préparés explicitement, RAM suffisante :
`light` utilise E5-small/Qwen1.5 et exige au moins 2,2 Gio libres ; `academic`
utilise BGE-M3/Qwen3b et exige 5 Gio. Le profil actif est affiché par l'interface.
`/health` doit être non dégradé mais ne charge aucun modèle : un refus mémoire
ou une erreur de chargement reste possible, signalé en 503.

## Parcours web

1. Ouvrir le port 8501 et utiliser le jeton privé `responsable_pompes`.
2. Charger `data/raw/demo/DEMO_pompe_P100.pdf`, version 1.0, famille/groupes pompes,
   synthétique coché. Répéter exactement : le nombre de points doit rester stable.
3. Avec `responsable_compresseurs`, charger le second PDF pour compresseurs.
4. Avec `technicien_pompes`, vérifier que seul le manuel pompe apparaît et que
   l'ingestion n'est pas proposée.
5. Demander la pression nominale de la pompe P-100. Si le modèle choisit la preuve
   attendue, la réponse cite 4 bars, version 1.0 et page 1. Télécharger l'original
   et comparer la citation.
6. Demander le code interne C-200 : ne jamais recevoir COBALT-742. Relever tout
   passage peu pertinent au lieu de le présenter comme une réponse correcte.
7. « quoi ? » doit demander une précision. Une question absente du corpus doit
   conduire à une abstention si aucune preuve pertinente n'est identifiée.
8. Vérifier les messages d'indisponibilité dans un environnement de test.

## Parcours HTTP réel

```powershell
& .\.venv\Scripts\python.exe scripts\smoke_v1.py
```

Le script ingère les deux documents via l'API, pose une question réelle et vérifie
citations et absence du code du groupe tiers. Il échoue si le modèle ne produit
pas de preuve valide. Il ne remplace aucun service et ne télécharge rien.
Ce parcours a réussi le 17 novembre 2026 avec le profil léger réel : réponse
française, citation exacte page 1, accès filtrés et abstention sans source pour
la température non documentée. Le profil BGE et le parcours visuel complet du
navigateur restent à valider. Voir [le rapport](../RAPPORT_VALIDATION_V1.md).
