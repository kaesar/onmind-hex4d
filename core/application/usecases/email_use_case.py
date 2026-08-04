"""Email sending use case."""
from __future__ import annotations

from core.application.dto.base import SendEmailRequest
from core.domain.ports.out import EmailPort


class SendEmailUseCase:
    def __init__(self, email_port: EmailPort) -> None:
        self._email = email_port

    async def send_email(self, request: SendEmailRequest) -> None:
        await self._email.send(
            to=request.to,
            subject=request.subject,
            body=request.body,
            from_=request.from_,
            cc=request.cc or [],
        )
