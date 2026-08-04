"""XDB ABC request/response models.

Mirrors ``hex4w`` ``AbcRequest`` / ``AbcResponse`` DTOs and the wire format of
the XDB ``/abc`` API (see ``../api/xdb/src/main/resources/static/js/abcapi.js``).
The generic request is routed by the ``what`` field; the generic response is
always ``{ ok, status, message, total, data }``.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

SPEC_PAIR = r"[a-z0-9]+=\w+"
SPEC_PATTERN = rf"^{SPEC_PAIR}(?:,{SPEC_PAIR})*$"

DEFAULT_SHOW = "kit01 sheetid, kit02 name, kit03 title, kit05 model"


@dataclass(frozen=True)
class AbcRequest:
    """Generic request payload for the XDB ABC API."""

    what: str | None = None
    from_: str | None = None
    some: str | None = None
    show: str | None = None
    call: str | None = None
    with_: str | None = None
    puts: Any = None
    where: Any = None
    sort: str | None = None
    limit: int | None = None
    offset: int | None = None
    way: str = "sql"

    def to_payload(self) -> dict:
        """Dict for the wire, omitting null fields (JsonInclude.NON_NULL)."""
        payload = {
            "way": self.way,
            "what": self.what,
            "from": self.from_,
            "some": self.some,
            "show": self.show,
            "call": self.call,
            "with": self.with_,
            "puts": self.puts,
            "where": self.where,
            "sort": self.sort,
            "limit": self.limit,
            "offset": self.offset,
        }
        return {key: value for key, value in payload.items() if value is not None}

    @classmethod
    def for_sheet(
        cls,
        show: str | None = None,
        from_: str | None = None,
        some: str | None = None,
        *,
        default_from: str = "xykit",
        default_some: str = "sheet",
        default_show: str = DEFAULT_SHOW,
    ) -> AbcRequest:
        return cls(
            what="find",
            from_=from_ or default_from,
            some=some or default_some,
            show=show or default_show,
        )

    def with_what(self, what: str) -> AbcRequest:
        return replace(self, what=what)


@dataclass(frozen=True)
class AbcResponse:
    """Generic response from the XDB ABC API."""

    ok: bool
    status: int | None = None
    message: str | None = None
    total: int | None = None
    data: Any = None

    def is_success(self) -> bool:
        return bool(self.ok) and self.status is not None and 200 <= self.status < 300

    @classmethod
    def from_json(cls, payload: Any) -> AbcResponse:
        if isinstance(payload, dict):
            return cls(
                ok=bool(payload.get("ok")),
                status=payload.get("status"),
                message=payload.get("message"),
                total=payload.get("total"),
                data=payload.get("data"),
            )
        return cls(ok=False, message=f"Unexpected XDB response: {payload!r}")

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "status": self.status,
            "message": self.message,
            "total": self.total,
            "data": self.data,
        }


def validate_spec(spec: str) -> None:
    """Validates a ``define`` column spec: ``col=alias,col2=alias2``."""
    from re import fullmatch, split

    if not fullmatch(SPEC_PATTERN, spec):
        raise ValueError("Invalid spec format. Use: column=alias,column2=alias2")
    seen: set[str] = set()
    for pair in split(",", spec):
        column, alias = pair.split("=", 1)
        if column in seen:
            raise ValueError(f"Duplicate column: {column}")
        if alias in seen:
            raise ValueError(f"Duplicate alias: {alias}")
        seen.add(column)
        seen.add(alias)


__all__ = ["AbcRequest", "AbcResponse", "DEFAULT_SHOW", "validate_spec"]
