# Démonstration de MaintiDoc devant le professeur

Mise à jour du 10 décembre 2026. Démonstration légère vérifiée ; multimodalité
réelle et fine-tuning non validés. Tous les équipements et manuels DEMO sont
synthétiques, identifiés comme tels.

## Préparer

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant
```

Ouvrir http://127.0.0.1:8503, choisir `responsable_pompes`, puis **Se connecter**.
Ne pas projeter les fichiers privés ni révéler le jeton. Ollama doit disposer de
Qwen2.5:1.5b et du cache E5-small. Le lanceur ne récupère pas les poids.
La RAM est contrôlée avant toute requête ; ne pas démarrer Docker pour ce parcours.

## Parcours conversationnel réellement éprouvé

1. Montrer la connexion, le logo commun et les six destinations de navigation.
2. Dans la bibliothèque, ouvrir le manuel synthétique P100, consulter la source
   sécurisée et la page du PDF. Un compte technicien ne peut pas importer.
3. Revenir à l’assistant. Poser : « Quelle est la pression nominale de la pompe
   P-100 ? Consulte les dernières interventions et les tickets ouverts et prépare
   un ticket de contrôle. »
4. Le parcours testé a donné **4 bars**, citation exacte du manuel P100 page 1,
   historique et tickets MCP réels sur les données fictives, puis un brouillon.
   Le traitement automatique observé sur cet unique essai est **55,509 s** : ce
   n’est pas un benchmark ni une valeur p95, et l’objectif proposé de 30 s n’est
   pas établi. Budget observé : 3 appels de modèle et 2 appels MCP.
5. À droite, montrer la source, l’historique, la trace des nœuds et les outils
   effectivement appelés. Une traversée de nœud ne signifie pas un appel d’outil.
6. Relire le brouillon exact dans le fil. **L’utilisatrice doit approuver elle-même**
   si elle souhaite créer ce ticket fictif. Il n’a pas été approuvé automatiquement
   pendant la validation réelle. Les tests isolés vérifient approbation, refus,
   annulation, expiration et idempotence. Une annulation réelle a aussi été testée.
7. Montrer le refus d’accès aux documents et workflows d’une autre famille. Changer
   de compte efface la conversation, le contexte et les saisies non envoyées.
8. Montrer Évaluation : tests logiciels mesurés, comparaison des rerankers et
   performances IA encore « Non évalué ».

Pour rouvrir le parcours validé, utiliser **Demandes enregistrées sur le serveur**
avec le compte propriétaire. Les parcours ne sont pas partagés entre identités.
Si le budget restant ne permet pas une nouvelle opération, le serveur refuse :
ne pas contourner cette garde pour la présentation.

## Présenter honnêtement les limites

La saisie native accepte une photo, montre son aperçu et permet de la supprimer.
Le VLM et CLIP sont désactivés et leurs caches sont absents ; aucune photographie
n’est interprétée par une simulation. Les deux PDF ne contiennent aucune figure
extraite : ne pas annoncer une réponse page + figure validée.

La démonstration officielle P, p. 9–10 / F, p. 4 exige aussi photo, figures, bot réel
et performances après adaptation. Elle reste à réaliser avec les modèles, données
et ressources autorisés. Voir [GPU et expérimentations](GPU_ET_EXPERIMENTATIONS.md)
et [configuration Telegram](TELEGRAM_CONFIGURATION.md).

Ne pas présenter les 150 gabarits non revus comme 150 scénarios évalués. Les essais
sur textes/OCR/images et retours MCP injectés doivent être étendus sur le corpus
réel. Les tests automatisés ne constituent pas une garantie générale de sécurité.
