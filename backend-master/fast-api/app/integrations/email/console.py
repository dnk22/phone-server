from __future__ import annotations

import logging

from app.core.config import Settings

logger = logging.getLogger(__name__)


class ConsoleEmailSender:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_password_reset_email(
        self,
        *,
        recipient_email: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None:
        logger.info(
            "Development password reset email prepared.",
            extra={"expires_in_minutes": expires_in_minutes},
        )
        if self.settings.APP_ENV.lower() == "development" and self.settings.ALLOW_DEV_RESET_TOKEN_LOG:
            logger.warning("Development reset URL logging is disabled to avoid exposing raw tokens.")
