"""Object stored in an object store (S3, MinIO, RustFS...)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class StoreItem:
    key: str
    size: int = 0
    last_modified: datetime | None = None
    etag: str | None = None
