from __future__ import annotations

from typing import Protocol


class EmailSender(Protocol):
    async def send_password_reset_email(
        self,
        *,
        recipient_email: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None:
        ...
