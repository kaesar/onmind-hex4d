"""Tests for the XDB ABC sheet use case (single and batch)."""
from __future__ import annotations

from core.application.usecases.abc_use_case import AbcSheetUseCase, SheetRequest
from core.domain.models.abc import AbcResponse
from tests.fakes import FakeAbc


class TestAbcSheetUseCase:
    async def test_sheet_returns_dict(self) -> None:
        fake = FakeAbc([AbcResponse(ok=True, status=200, message="OK", total=1, data=[{"kit01": "1"}])])
        use_case = AbcSheetUseCase(fake)
        result = await use_case.sheet(show="kit01", from_="xykit", some="sheet")
        assert result == {
            "ok": True,
            "status": 200,
            "message": "OK",
            "total": 1,
            "data": [{"kit01": "1"}],
        }
        assert fake.calls[0].what == "find"

    async def test_sheets_fans_out_in_parallel(self) -> None:
        fake = FakeAbc(
            [
                AbcResponse(ok=True, status=200, total=1, data=[{"show": "orders"}]),
                AbcResponse(ok=True, status=200, total=2, data=[{"show": "products"}]),
            ]
        )
        use_case = AbcSheetUseCase(fake)
        results = await use_case.sheets(
            [
                SheetRequest(show="orders", from_="customers", some="sheet"),
                SheetRequest(show="products", from_="inventory", some="sheet"),
            ]
        )
        assert len(results) == 2
        assert results[0]["total"] == 1
        assert results[1]["total"] == 2

    async def test_sheets_empty_returns_empty_list(self) -> None:
        fake = FakeAbc()
        use_case = AbcSheetUseCase(fake)
        assert await use_case.sheets([]) == []
