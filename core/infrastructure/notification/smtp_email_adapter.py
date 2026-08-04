"""SMTP email adapter using aiosmtplib (compatible with Mailpit)."""
from __future__ import annotations

import logging
from email.message import EmailMessage

import aiosmtplib

from core.domain.ports.out import EmailPort

logger = logging.getLogger(__name__)


class SmtpEmailAdapter(EmailPort):
    def __init__(
        self,
        host: str,
        port: int,
        username: str = "",
        password: str = "",
        use_tls: bool = False,
        default_from: str = "hex4d@localhost",
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._use_tls = use_tls
        self._default_from = default_from

    async def send(
        self,
        to: str,
        subject: str,
        body: str,
        from_: str | None = None,
        cc: list[str] | None = None,
    ) -> None:
        sender = from_ or self._default_from
        message = EmailMessage()
        message["From"] = sender
        message["To"] = to
        if cc:
            message["Cc"] = ", ".join(cc)
        message["Subject"] = subject
        message.set_content(body)

        logger.debug("Sending email to=%s cc=%s subject=%s", to, cc, subject)
        await aiosmtplib.send(
            message,
            hostname=self._host,
            port=self._port,
            username=self._username or None,
            password=self._password or None,
            use_tls=self._use_tls,
            start_tls=False,
        )
        logger.debug("Email sent to=%s", to)
