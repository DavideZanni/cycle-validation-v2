"""permissions.json: chiave del servizio -> elenco degli SSO; la chiave `all` apre tutto."""

import json
import os
from typing import Any, Protocol


class PermissionsUnavailable(Exception):
    """permissions.json non si legge."""


class PermissionsSource(Protocol):
    async def load(self) -> dict[str, list[str]]: ...


class S3PermissionsSource:
    def __init__(self, bucket: str, key: str) -> None:
        self.bucket, self.key = bucket, key
        self._client: Any = None

    @classmethod
    def from_env(cls) -> "S3PermissionsSource":
        bucket = os.environ.get("AUTH_PERMISSIONS_BUCKET", "")
        key = os.environ.get("AUTH_PERMISSIONS_KEY", "")
        if not bucket or not key:
            raise ValueError("AUTH_PERMISSIONS_BUCKET e AUTH_PERMISSIONS_KEY sono obbligatori.")
        return cls(bucket, key)

    async def load(self) -> dict[str, list[str]]:
        try:
            if self._client is None:
                import boto3

                self._client = boto3.client("s3")
            body = self._client.get_object(Bucket=self.bucket, Key=self.key)["Body"].read()
            data: dict[str, list[str]] = json.loads(body)
            return data
        except Exception as exc:
            raise PermissionsUnavailable(type(exc).__name__) from exc
