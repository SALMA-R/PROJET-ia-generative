"""Transport python-telegram-bot ; dispatcher et autorisations FastAPI réutilisés."""

import asyncio
import json
import logging
from io import BytesIO

import httpx

from maintidoc.bots.state import READY


def authorized_message(message, bindings):
    return (
        message.get("chat", {}).get("type") == "private"
        and str(message.get("from", {}).get("id", "")) in bindings
    )


def build_application(options, bindings):
    from telegram.ext import Application, MessageHandler, filters

    from maintidoc.bots.telegram import BotDispatcher

    # HTTPX journalise les URL au niveau INFO ; l’URL Telegram contient le jeton.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    token = options.telegram_token.get_secret_value()
    if not token:
        raise ValueError("Jeton Telegram absent ; aucun appel réseau.")
    app = Application.builder().token(token).concurrent_updates(False).build()

    def request(method, path, personal_token, **kwargs):
        with httpx.Client(timeout=65, trust_env=False, follow_redirects=False) as api:
            response = api.request(
                method,
                options.api_url + path,
                headers={"Authorization": "Bearer " + personal_token},
                **kwargs,
            )
            response.raise_for_status()
            return response.json()

    dispatcher = BotDispatcher(bindings, request)

    async def handle(update, context):
        message = update.effective_message
        if message is None:
            return
        data = message.to_dict()
        if not authorized_message(data, bindings):
            await message.reply_text(
                "Accès refusé : identité non associée ou conversation non privée."
            )
            return
        try:
            photo = None
            if message.photo:
                selected = message.photo[-1]
                if selected.file_size is None or selected.file_size > 8 * 1024 * 1024:
                    raise ValueError("Photo trop volumineuse ou taille inconnue.")
                file = await selected.get_file()
                buffer = BytesIO()
                await file.download_to_memory(out=buffer)
                photo = buffer.getvalue()
                if len(photo) > 8 * 1024 * 1024:
                    raise ValueError("Photo trop volumineuse.")
            answer = await asyncio.to_thread(dispatcher.handle, data, photo)
        except (httpx.HTTPError, ValueError, KeyError):
            answer = "Service indisponible ou accès refusé. Vérifiez votre demande et vos droits."
        for offset in range(0, len(answer), 3500):
            await message.reply_text(answer[offset : offset + 3500])
        READY.set()

    async def failure(update, context):
        # Une exception réseau peut contenir l’URL avec le jeton : ne pas l’imprimer.
        READY.clear()
        print("Telegram : requête échouée ; aucun détail sensible journalisé.")

    app.add_handler(MessageHandler(filters.ALL, handle))
    app.add_error_handler(failure)
    return app


def run(options, stop_event=None):
    bindings = json.loads(options.telegram_bindings.read_text("utf-8"))
    app = build_application(options, bindings)

    async def polling():
        READY.clear()
        async with app:
            await app.start()
            try:
                await app.updater.start_polling(
                    allowed_updates=["message"], drop_pending_updates=False
                )
                READY.set()
                while stop_event is None or not stop_event.is_set():
                    await asyncio.sleep(0.5)
            finally:
                READY.clear()
                if app.updater.running:
                    await app.updater.stop()
                await app.stop()

    asyncio.run(polling())
