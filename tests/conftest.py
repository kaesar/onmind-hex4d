"""Global pytest fixtures.

The Bolt Rust test client commits writes on its own connection, bypassing
pytest-django's per-test transaction rollback, so fixtures that write via the
API can leak rows into the shared test database. This teardown deletes role
rows (outside any test transaction) to keep tests order-independent.
"""
from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _clean_persisted_roles():
    yield
    try:
        from django.db import connections

        # Use a fresh connection so the DELETE commits independently of the
        # per-test transaction that pytest-django later rolls back.
        db = connections.create_connection("default")
        try:
            with db.cursor() as cursor:
                cursor.execute("DELETE FROM hex4d_role")
            db.commit()
        finally:
            db.close()
    except Exception:
        # Non-database tests have no connection available; cleanup is best-effort.
        pass
