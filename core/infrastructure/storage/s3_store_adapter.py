"""S3 object-store adapter using aioboto3 (path-style compatible with MinIO)."""
from __future__ import annotations

import logging
from datetime import datetime

import aioboto3

from core.domain.models.store import StoreItem
from core.domain.ports.out import StorePort

logger = logging.getLogger(__name__)


class S3StoreAdapter(StorePort):
    def __init__(
        self,
        access_key_id: str,
        secret_access_key: str,
        region: str,
        endpoint_url: str | None = None,
        force_path_style: bool = True,
    ) -> None:
        self._access_key_id = access_key_id
        self._secret_access_key = secret_access_key
        self._region = region
        self._endpoint_url = endpoint_url
        self._force_path_style = force_path_style

    async def list_items(self, bucket: str) -> list[StoreItem]:
        session = aioboto3.Session()
        kwargs = {
            "aws_access_key_id": self._access_key_id or None,
            "aws_secret_access_key": self._secret_access_key or None,
            "region_name": self._region,
            "endpoint_url": self._endpoint_url,
        }
        kwargs = {k: v for k, v in kwargs.items() if v is not None}

        async with session.client("s3", **kwargs) as s3:
            response = await s3.list_objects_v2(Bucket=bucket)
            contents = response.get("Contents", [])
            items = [self._to_item(obj) for obj in contents]
            logger.debug("S3 listed %s objects in bucket %s", len(items), bucket)
            return items

    def _to_item(self, obj: dict) -> StoreItem:
        last_modified = obj.get("LastModified")
        if isinstance(last_modified, datetime):
            last_modified = last_modified.replace(tzinfo=None)
        return StoreItem(
            key=obj.get("Key", ""),
            size=obj.get("Size", 0),
            last_modified=last_modified,
            etag=obj.get("ETag"),
        )
