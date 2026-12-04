"""Notification dispatcher: in-app records plus pluggable mock SMS/WhatsApp providers."""

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import mask_phone
from app.models.operations import Notification

logger = logging.getLogger("farmconnect.notifications")


class MockSmsProvider:
    def send(self, phone: str, message_key: str, params: dict[str, Any]) -> None:
        logger.info(
            "[MOCK SMS] to=%s key=%s params=%s",
            mask_phone(phone),
            message_key,
            list(params.keys()),
        )


class MockWhatsAppProvider:
    def send(self, phone: str, message_key: str, params: dict[str, Any]) -> None:
        logger.info(
            "[MOCK WHATSAPP] to=%s key=%s params=%s",
            mask_phone(phone),
            message_key,
            list(params.keys()),
        )


def dispatch_notification(
    db: Session,
    user_id: str,
    title_key: str,
    body_key: str,
    params: dict[str, Any] | None = None,
    is_important: bool = False,
    phone: str | None = None,
) -> Notification:
    """Persist an in-app notification and optionally invoke mock SMS/WhatsApp."""
    safe_params = params or {}
    notif = Notification(
        user_id=user_id,
        title_key=title_key,
        body_key=body_key,
        params_json=safe_params,
        channel="in_app",
        is_important=is_important,
    )
    db.add(notif)

    settings = get_settings()
    if phone and settings.sms_provider == "mock":
        MockSmsProvider().send(phone, body_key, safe_params)
    if phone and settings.whatsapp_provider == "mock" and is_important:
        MockWhatsAppProvider().send(phone, body_key, safe_params)

    return notif
