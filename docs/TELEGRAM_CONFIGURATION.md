# Activer Telegram sans publier de secret

Le transport par défaut utilise `python-telegram-bot==22.8`, le SDK demandé par la
feuille de route F, p. 3. Les commandes et contrôles FastAPI/MCP existants sont
réutilisés. Le transport HTTPX antérieur reste disponible via
`MAINTIDOC_APP_TELEGRAM_TRANSPORT=httpx`, sans être démarré en parallèle.

## Configuration manuelle

1. Dans Telegram, contacter le **BotFather officiel** et utiliser `/newbot`.
2. Conserver son vrai jeton uniquement dans `.env`, hors Git. Ne pas l’envoyer
   dans le chat Codex, un notebook partagé, un terminal enregistré ou une capture.
3. Renseigner les variables locales ci-dessous ; les valeurs vides sont des
   emplacements de configuration, pas de faux identifiants fonctionnels.

```dotenv
MAINTIDOC_APP_TELEGRAM_TOKEN=
MAINTIDOC_APP_TELEGRAM_ENABLE=true
MAINTIDOC_APP_TELEGRAM_TRANSPORT=ptb
MAINTIDOC_APP_TELEGRAM_BINDINGS=configs/telegram-bindings.json
```

4. Créer le fichier privé de liaisons à partir de
   `configs/telegram-bindings.example.json`. Remplacer la clé par son identifiant
   Telegram numérique et `api_token` par son jeton personnel MaintiDoc autorisé,
   obtenu dans le fichier local privé existant. Ne pas publier les liaisons.
   Obtenir l’identifiant depuis une mise à jour de son propre bot, conservée
   localement, sans diffuser son contenu. Aucune identité n’est déduite du texte
   d’une commande.
5. Ne démarrer qu’un poller. Avec un backend arrêté, lancer :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\start_application.ps1 -LocalQdrant -EnableTelegram
```

Si le backend actif a Telegram désactivé, le lanceur refuse de prétendre appliquer
l’option : le redémarrer explicitement. La commande habituelle sans ce commutateur
conserve le bot désactivé. Ne lancer ni un second backend ni un second poller.

## Vérification réelle à effectuer après configuration

Depuis la conversation **privée** de son propre bot : `/start`, `/ask`, photo avec
légende `/analyze question`, `/history DEMO-P100`, `/tickets DEMO-P100`,
`/create_ticket DEMO-P100 | titre | description`, puis relire le brouillon exact
avant `/approve identifiant empreinte`, ou utiliser `/cancel identifiant empreinte`.
Les droits sont toujours recontrôlés côté FastAPI et serveur MCP.

Le SDK refuse les identités non liées avant de télécharger une photo, limite les
photos à 8 Mo et conserve une requête à la fois. Les sorties longues sont envoyées
en plusieurs messages ; un brouillon n’est pas tronqué en étant présenté comme
complet. La réponse unifiée expose le brouillon et ses commandes de décision.

`/telegram/status` distingue configuration, activation et disponibilité réseau
observée. Un thread vivant ne suffit pas à déclarer le bot opérationnel.
Les erreurs publiques ne reprennent pas les URL contenant le jeton.

## État de validation

Le SDK est installé ; les contrôles des liaisons, commandes, photos et décisions
sont testés sans réseau Telegram. **Aucun vrai jeton n’a été fourni et aucun bot
n’a été connecté dans cette mission.** Les tests de réception et réponse réelles,
photos, permissions, approbation/annulation sur Telegram restent obligatoires.
Le parcours photo nécessite en plus un véritable VLM disponible.
