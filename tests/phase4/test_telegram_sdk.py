"""Contrôles du transport SDK, sans jeton réel ni appel à Telegram."""

import pytest

from maintidoc.bots.telegram import describe_run
from maintidoc.bots.telegram_sdk import authorized_message, build_application
from maintidoc.core.application import ApplicationOptions


@pytest.mark.parametrize(
    "kind, uid, allowed", [("private", 42, True), ("group", 42, False), ("private", 43, False)]
)
def test_sdk_checks_identity_before_photo_download(kind, uid, allowed):
    assert authorized_message({"chat": {"type": kind}, "from": {"id": uid}}, {"42": {}}) is allowed


def test_sdk_refuses_empty_token_before_network():
    with pytest.raises(ValueError, match="absent"):
        build_application(ApplicationOptions(_env_file=None, telegram_token=""), {})


def test_unified_bot_response_displays_exact_pending_draft():
    text = describe_run(
        {
            "workflow_id": "a" * 32,
            "answer": {"status": "no_source"},
            "draft": {
                "title": "FIXTURE",
                "description": "Contenu exact synthétique",
                "digest": "b" * 64,
            },
        }
    )
    assert "Contenu exact synthétique" in text
    assert "/approve " + "a" * 32 + " " + "b" * 64 in text
    assert "/cancel " + "a" * 32 + " " + "b" * 64 in text
    assert "approval_token" not in text


def test_real_sdk_message_dictionary_uses_expected_identity_key():
    from datetime import UTC, datetime

    from telegram import Chat, Message, User

    message = Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=Chat(id=42, type="private"),
        from_user=User(id=42, first_name="FIXTURE", is_bot=False),
        text="/start",
    )
    assert authorized_message(message.to_dict(), {"42": {}})
