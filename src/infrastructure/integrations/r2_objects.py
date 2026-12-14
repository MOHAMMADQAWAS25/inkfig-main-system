"""Shared R2 key layout for the two independently packaged APIs."""
from functools import cached_property
from typing import Any
from urllib.parse import quote


from src.infrastructure.config.settings import Settings

PUBLIC = "inkfig-video-published"
PRIVATE = "inkfig-video-staging"
PUBLIC_CACHE = "public, max-age=60, s-maxage=2592000"
PRIVATE_CACHE = "private, no-store"


def checked(path: str) -> str:
    if "\\" in path or any(part in ("", ".", "..") for part in path.split("/")):
        raise ValueError("Invalid media key")
    return path


class Objects:
    def __init__(self, settings: Settings):
        self.settings = settings
        if not all((settings.r2_account_id, settings.r2_access_key_id, settings.r2_secret_access_key,
                    settings.r2_media_base_url.startswith("https://"))):
            raise ValueError("R2 mode requires a complete configuration")

    @cached_property
    def client(self) -> Any:
        import boto3  # type: ignore[import-untyped]
        from botocore.config import Config  # type: ignore[import-untyped]
        s = self.settings
        return boto3.client("s3", endpoint_url=f"https://{s.r2_account_id}.r2.cloudflarestorage.com",
                            region_name="auto", aws_access_key_id=s.r2_access_key_id,
                            aws_secret_access_key=s.r2_secret_access_key,
                            config=Config(signature_version="s3v4", connect_timeout=3, read_timeout=15,
                                          retries={"total_max_attempts": 2},
                                          request_checksum_calculation="when_required",
                                          response_checksum_validation="when_required"))

    def url(self, key: str) -> str:
        return self.settings.r2_media_base_url.rstrip("/") + "/" + quote(checked(key), safe="/")

    def sign(self, key: str, *, upload: bool = False, size: int | None = None,
             mime: str | None = None, download: bool = False, bucket: str = PRIVATE) -> str:
        args: dict[str, Any] = {"Bucket": bucket, "Key": checked(key)}
        if upload:
            if bucket != PRIVATE or not key.startswith("uploads/"):
                raise ValueError("Upload outside staging")
            if size:
                args["ContentLength"] = size
            if mime:
                args["ContentType"] = mime
        if download:
            args["ResponseContentDisposition"] = "attachment"
        return str(self.client.generate_presigned_url("put_object" if upload else "get_object",
                                                      Params=args, ExpiresIn=300 if upload else 60))

    def read(self, bucket: str, key: str, limit: int) -> bytes:
        obj = self.client.get_object(Bucket=bucket, Key=checked(key))
        with obj["Body"] as stream:
            if not 0 < obj["ContentLength"] <= limit:
                raise ValueError("Invalid size")
            data = bytes(stream.read(limit + 1))
            if len(data) != obj["ContentLength"]:
                raise ValueError("Incomplete media")
            return data

    def exists(self, bucket: str, key: str) -> bool:
        from botocore.exceptions import ClientError  # type: ignore[import-untyped]
        try:
            self.client.head_object(Bucket=bucket, Key=checked(key))
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] in ("404", "NotFound", "NoSuchKey"):
                return False
            raise

    def put(self, bucket: str, key: str, data: bytes, mime: str) -> None:
        self.client.put_object(Bucket=bucket, Key=checked(key), Body=data, ContentType=mime,
                               CacheControl=PUBLIC_CACHE if bucket == PUBLIC else PRIVATE_CACHE)

    def delete(self, bucket: str, key: str) -> None:
        self.client.delete_object(Bucket=bucket, Key=checked(key))

    async def purge(self, keys: list[str]) -> None:
        import httpx
        s = self.settings
        if not s.cloudflare_zone_id or not s.cf_media_purge_token:
            raise ValueError("Missing Cloudflare cache purge access")
        async with httpx.AsyncClient(timeout=8) as client:
            for offset in range(0, len(keys), 25):
                result = await client.post(f"https://api.cloudflare.com/client/v4/zones/{s.cloudflare_zone_id}/purge_cache",
                    headers={"Authorization": f"Bearer {s.cf_media_purge_token}"},
                    json={"files": [self.url(key) for key in keys[offset:offset+25]]})
                if not result.is_success or not result.json().get("success"):
                    raise ValueError("Media purge failed")
