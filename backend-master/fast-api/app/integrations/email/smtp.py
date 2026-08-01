from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import Settings


class SMTPEmailSender:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_password_reset_email(
        self,
        *,
        recipient_email: str,
        reset_url: str,
        expires_in_minutes: int,
    ) -> None:
        await asyncio.to_thread(
            self._send,
            recipient_email=recipient_email,
            reset_url=reset_url,
            expires_in_minutes=expires_in_minutes,
        )

    def _send(self, *, recipient_email: str, reset_url: str, expires_in_minutes: int) -> None:
        settings = self.settings
        if not settings.SMTP_HOST:
            raise RuntimeError("SMTP_HOST is required when using SMTP email sender.")

        message = EmailMessage()
        from_value = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM_ADDRESS}>"
        message["From"] = from_value
        message["To"] = recipient_email
        message["Subject"] = "Đặt lại mật khẩu"
        message.set_content(
            "\n".join(
                [
                    "Bạn đã yêu cầu đặt lại mật khẩu.",
                    "",
                    f"Mở liên kết sau để đặt lại mật khẩu trong vòng {expires_in_minutes} phút:",
                    reset_url,
                    "",
                    "Nếu bạn không yêu cầu thao tác này, hãy bỏ qua email này.",
                ]
            )
        )

        timeout = settings.SMTP_TIMEOUT_SECONDS
        if settings.SMTP_USE_SSL:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout) as smtp:
                self._authenticate_and_send(smtp, message)
            return

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout) as smtp:
            if settings.SMTP_USE_TLS:
                smtp.starttls()
            self._authenticate_and_send(smtp, message)

    def _authenticate_and_send(self, smtp: smtplib.SMTP, message: EmailMessage) -> None:
        settings = self.settings
        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        smtp.send_message(message)
