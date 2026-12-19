"""Adaptateur Telegram polling, HTTP uniquement ; jamais démarré sans vrai jeton."""

import json
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from maintidoc.bots.state import READY
from maintidoc.core.application import ApplicationOptions


class BotDispatcher:
    """Identité issue de la liaison privée, jamais d'un argument de commande."""

    def __init__(self, bindings, request):
        self.bindings, self.request = bindings, request

    def handle(self, message, photo=None):
        uid = str(message.get("from", {}).get("id", ""))
        if message.get("chat", {}).get("type") != "private" or uid not in self.bindings:
            return "Accès refusé : identité non associée ou conversation non privée."
        token = self.bindings[uid]["api_token"]
        text = message.get("text") or message.get("caption", "")
        command, _, argument = text.partition(" ")
        command = command.split("@")[0]

        def call(method, path, **kwargs):
            return self.request(method, path, token, **kwargs)

        if command == "/start":
            call("GET", "/me")
            return (
                "MaintiDoc · démonstration. /ask question ; /analyze question avec photo ; "
                "/history DEMO-P100 ; /tickets DEMO-P100 ; "
                "/create_ticket DEMO-P100 | titre | description ; "
                "/approve identifiant empreinte ; /cancel identifiant empreinte."
            )
        if command == "/ask":
            return describe_run(call("POST", "/agent/runs", json={"question": argument}))
        if command == "/analyze":
            if photo is None:
                return "Joindre une photo JPEG/PNG avec la légende /analyze votre question."
            receipt = call(
                "POST", "/multimodal/photos", files={"file": ("photo.jpg", photo, "image/jpeg")}
            )
            return describe_run(
                call(
                    "POST",
                    "/agent/runs",
                    json={"question": argument, "photo_id": receipt["photo_id"]},
                )
            )
        if command in {"/history", "/tickets"}:
            if argument not in {"DEMO-P100", "DEMO-C200"}:
                return "Préciser DEMO-P100 ou DEMO-C200 ; droits vérifiés par le serveur."
            return json.dumps(
                call("GET", f"/equipment/{argument}/{command[1:]}"), ensure_ascii=False
            )
        if command == "/create_ticket":
            parts = [part.strip() for part in argument.split("|", 2)]
            if len(parts) != 3:
                return "Format : /create_ticket DEMO-P100 | titre | description"
            run = call(
                "POST",
                "/agent/runs",
                json={
                    "ticket": dict(
                        zip(
                            ["equipment_id", "title", "description"],
                            parts,
                            strict=True,
                        )
                    )
                },
            )
            draft = run["draft"]
            return (
                "BROUILLON FICTIF — relire le contenu exact avant approbation :\n"
                + json.dumps(draft, ensure_ascii=False)
                + f"\n/approve {run['workflow_id']} {draft['digest']}"
                + f"\n/cancel {run['workflow_id']} {draft['digest']}"
            )
        if command in {"/approve", "/cancel"}:
            parts = argument.split()
            if (
                len(parts) != 2
                or not all(all(c in "0123456789abcdef" for c in p) for p in parts)
                or len(parts[0]) != 32
                or len(parts[1]) != 64
            ):
                return "Recopier la commande et l'empreinte du brouillon affiché."
            return json.dumps(
                call(
                    "POST",
                    f"/agent/runs/{parts[0]}/decision",
                    json={
                        "approve": command == "/approve",
                        "digest": parts[1],
                    },
                ),
                ensure_ascii=False,
            )
        return "Commande inconnue. Utiliser /start."


def describe_run(run):
    answer = json.dumps(run.get("answer", {}), ensure_ascii=False)
    if run.get("history"):
        answer += "\nHistorique MCP : " + json.dumps(run["history"], ensure_ascii=False)
    if run.get("draft"):
        draft = run["draft"]
        answer += (
            "\nBROUILLON — relire le contenu exact avant approbation :\n"
            + json.dumps(draft, ensure_ascii=False)
            + f"\n/approve {run['workflow_id']} {draft['digest']}"
            + f"\n/cancel {run['workflow_id']} {draft['digest']}"
        )
    if run.get("ticket_clarification"):
        answer += "\n" + run["ticket_clarification"]
    return answer


def telegram_status(options=None, running=False):
    options = options or ApplicationOptions()
    configured = bool(options.telegram_token.get_secret_value())
    return {
        "configured": configured,
        "enabled": options.telegram_enable,
        "running": bool(running and configured and options.telegram_enable and READY.is_set()),
        "network_verified": READY.is_set(),
        "transport": options.telegram_transport,
        "note": (
            "Bot inactif : aucun jeton configuré. L'API et l'interface restent disponibles."
            if not configured
            else "Jeton présent ; polling seulement si MAINTIDOC_APP_TELEGRAM_ENABLE=true."
        ),
    }


def main(stop_event=None):
    options = ApplicationOptions()
    token = options.telegram_token.get_secret_value()
    if not token:
        raise SystemExit("Jeton Telegram absent : configurer MAINTIDOC_APP_TELEGRAM_TOKEN.")
    if urlsplit(options.api_url).hostname not in {"127.0.0.1", "localhost", "api"}:
        raise SystemExit("API du bot : adresse locale ou service Docker api requise.")
    if options.telegram_transport == "ptb":
        from maintidoc.bots.telegram_sdk import run

        try:
            run(options, stop_event)
        except Exception:
            READY.clear()
            print("Telegram non démarré : vérifier la configuration privée et la connexion réseau.")
        return
    bindings = json.loads(options.telegram_bindings.read_text(encoding="utf-8"))
    offset_file = Path("data/private/telegram-offset.json")
    offset_file.parent.mkdir(parents=True, exist_ok=True)
    offset = json.loads(offset_file.read_text()) if offset_file.exists() else 0
    with (
        httpx.Client(timeout=600, trust_env=False) as api,
        httpx.Client(
            base_url=f"https://api.telegram.org/bot{token}/", timeout=40, trust_env=False
        ) as telegram,
    ):

        def request(method, path, personal_token, **kwargs):
            response = api.request(
                method,
                options.api_url + path,
                headers={"Authorization": f"Bearer {personal_token}"},
                **kwargs,
            )
            response.raise_for_status()
            return response.json()

        dispatcher = BotDispatcher(bindings, request)
        while stop_event is None or not stop_event.is_set():
            try:
                response = telegram.post(
                    "getUpdates",
                    json={
                        "offset": offset,
                        "timeout": 25 if stop_event is None else 5,
                        "allowed_updates": ["message"],
                    },
                )
                response.raise_for_status()
                payload = response.json()
                if not payload.get("ok"):
                    raise RuntimeError("Telegram refuse la configuration.")
                READY.set()
                for update in payload["result"]:
                    message = update.get("message", {})
                    photo = None
                    try:
                        # Aucun téléchargement de photo d'une identité inconnue.
                        if (
                            str(message.get("from", {}).get("id")) in bindings
                            and message.get("chat", {}).get("type") == "private"
                            and message.get("photo")
                        ):
                            item = message["photo"][-1]
                            if item.get("file_size", 0) > 8 * 1024 * 1024:
                                raise ValueError("Photo trop volumineuse.")
                            info = telegram.get(
                                "getFile", params={"file_id": item["file_id"]}
                            ).json()
                            path = info["result"]["file_path"]
                            if path.startswith("/") or ".." in path or ":" in path or "\\" in path:
                                raise ValueError("Chemin photo refusé.")
                            with api.stream(
                                "GET", f"https://api.telegram.org/file/bot{token}/{path}"
                            ) as r:
                                r.raise_for_status()
                                data = bytearray()
                                for block in r.iter_bytes(65536):
                                    data.extend(block)
                                    if len(data) > 8 * 1024 * 1024:
                                        raise ValueError("Photo trop volumineuse.")
                                photo = bytes(data)
                        answer = dispatcher.handle(message, photo)
                    except (httpx.HTTPError, ValueError, KeyError):
                        answer = "Requête refusée ou service indisponible. Vérifier les droits."
                    # Pas de réponse tronquée présentée comme un brouillon intégral.
                    for start in range(0, len(answer), 3500):
                        sent = telegram.post(
                            "sendMessage",
                            json={
                                "chat_id": message["chat"]["id"],
                                "text": answer[start : start + 3500],
                            },
                        )
                        sent.raise_for_status()
                        if not sent.json().get("ok"):
                            raise RuntimeError("Envoi Telegram refusé.")
                    offset = update["update_id"] + 1
                    temporary = offset_file.with_suffix(".tmp")
                    temporary.write_text(json.dumps(offset))
                    temporary.replace(offset_file)
            except (httpx.HTTPError, RuntimeError):
                READY.clear()
                # Ne jamais imprimer une exception HTTP contenant le jeton dans l'URL.
                print("Telegram indisponible ; nouvelle tentative dans 5 secondes.")
                time.sleep(5)


if __name__ == "__main__":
    main()
