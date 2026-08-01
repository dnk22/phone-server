from __future__ import annotations

from app.core.config import Settings
from app.integrations.email.base import EmailSender
from app.integrations.email.console import ConsoleEmailSender
from app.integrations.email.smtp import SMTPEmailSender


def get_email_sender(settings: Settings) -> EmailSender:
    if settings.EMAIL_SENDER_BACKEND == "console":
        return ConsoleEmailSender(settings)
    if settings.EMAIL_SENDER_BACKEND == "smtp":
        return SMTPEmailSender(settings)
    raise ValueError("Unsupported email sender backend.")
