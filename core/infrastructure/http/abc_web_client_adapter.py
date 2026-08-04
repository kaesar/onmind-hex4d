"""XDB ABC client adapter (equivalent of hex4w ``AbcWebClient``).

Implements the ``AbcPort`` output port on top of the generic ``HttpPort``
(httpx). All operations POST to the ``/abc`` endpoint of the XDB service and
parse the generic ``{ ok, status, message, total, data }`` response.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from core.domain.models.abc import AbcRequest, AbcResponse, validate_spec
from core.domain.ports.out import AbcPort, HttpPort

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AbcDefaults:
    default_from: str = "xykit"
    default_some: str = "sheet"
    default_show: str = "kit01 sheetid, kit02 name, kit03 title, kit05 model"


class AbcWebClientAdapter(AbcPort):
    ENDPOINT = "abc"

    def __init__(self, http: HttpPort, defaults: AbcDefaults | None = None) -> None:
        self._http = http
        self._defaults = defaults or AbcDefaults()

    async def sheet(
        self, show: str | None = None, from_: str | None = None, some: str | None = None
    ) -> AbcResponse:
        request = AbcRequest.for_sheet(
            show=show,
            from_=from_,
            some=some,
            default_from=self._defaults.default_from,
            default_some=self._defaults.default_some,
            default_show=self._defaults.default_show,
        )
        logger.debug("XDB sheet request: show=%s", request.show)
        return await self._post(request)

    async def exec(self, request: AbcRequest) -> AbcResponse:
        dispatch = {
            "find": self.find,
            "insert": self.insert,
            "update": self.update,
            "delete": self.remove,
            "create": self.create,
            "drop": self.drop,
            "define": self.define,
        }
        method = dispatch.get(request.what)
        if method is not None:
            return await method(request)
        logger.debug("XDB generic ask request: what=%s", request.what)
        return await self._post(request)

    async def find(self, request: AbcRequest) -> AbcResponse:
        return await self._post(request.with_what("find"))

    async def insert(self, request: AbcRequest) -> AbcResponse:
        return await self._post(request.with_what("insert"))

    async def update(self, request: AbcRequest) -> AbcResponse:
        return await self._post(request.with_what("update"))

    async def remove(self, request: AbcRequest) -> AbcResponse:
        return await self._post(request.with_what("delete"))

    async def create(self, request: AbcRequest) -> AbcResponse:
        return await self._post(request.with_what("create"))

    async def drop(self, request: AbcRequest) -> AbcResponse:
        return await self._post(request.with_what("drop"))

    async def define(self, request: AbcRequest) -> AbcResponse:
        if request.puts is not None:
            spec = str(request.puts)
            if spec not in ("[]", ""):
                validate_spec(spec)
        return await self._post(request.with_what("define"))

    async def whoami(self) -> AbcResponse:
        return await self._post(AbcRequest(call="whoami"))

    async def signup(self, data: dict) -> AbcResponse:
        return await self._post(AbcRequest(call="signup", with_="USER", puts=data))

    async def _post(self, request: AbcRequest) -> AbcResponse:
        result = await self._http.post(self.ENDPOINT, payload=request.to_payload())
        try:
            payload = json.loads(result.body) if result.body else None
        except ValueError:
            logger.error("XDB returned non-JSON body: %r", result.body)
            payload = None
        return AbcResponse.from_json(payload)


__all__ = ["AbcDefaults", "AbcWebClientAdapter"]
