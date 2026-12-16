import asyncio
import logging

import httpx
from datetime import UTC, datetime
from functools import cached_property
from io import BytesIO
from typing import Any
from urllib.parse import quote

from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-not-found,import-untyped]
from PIL import Image

from src.app.services.media_processing import parallel, timed
from src.entities.dto.media import ImageMedia, VideoPoster
from src.entities.exceptions.works import StorageDeleteError, StorageUploadError, UnsupportedWorkFileError, WorkNotFoundError
from src.entities.work_video_rules import (
    MAX_VIDEO_BYTES, MAX_VIDEO_POSTER_BYTES, R2_PUBLISHED_BUCKET, R2_VIDEO_PREFIX, poster_path,
)
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.integrations.work_media import render_image

STAGING_BUCKET = "inkfig-video-staging"


def _sign_exhibition_preview(settings: Settings, key: str, now: datetime) -> str:
    from botocore.auth import S3SigV4QueryAuth  # type: ignore[import-not-found,import-untyped]
    from botocore.awsrequest import AWSRequest  # type: ignore[import-not-found,import-untyped]
    from botocore.credentials import Credentials  # type: ignore[import-not-found,import-untyped]

    # Use the actual signing second so no URL is prematurely expired.
    signing_time = now.replace(microsecond=0)
    url = (
        f"https://{settings.r2_account_id}.r2.cloudflarestorage.com/"
        f"{STAGING_BUCKET}/exhibition-media/{quote(key, safe='/')}"
    )
    request = AWSRequest(method="GET", url=url)
    request.context["timestamp"] = signing_time.strftime("%Y%m%dT%H%M%SZ")
    signer: Any = S3SigV4QueryAuth(
        Credentials(settings.r2_access_key_id, settings.r2_secret_access_key),
        "s3", "auto", expires=300,
    )
    signer._modify_request_before_signing(request)
    canonical = signer.canonical_request(request)
    signature = signer.signature(signer.string_to_sign(request, canonical), request)
    signer._inject_signature_to_request(request, signature)
    return str(request.url)
MAX_EXHIBITION_IMAGE_BYTES = 32 * 1024 * 1024


def _encode_poster(data: bytes) -> tuple[bytes, int, int, str]:
    width, height, color, variants = render_image(data)
    if not variants:
        raise UnsupportedWorkFileError
    with Image.open(BytesIO(variants[-1][1])) as image:
        output = BytesIO()
        image.convert("RGB").save(output, "JPEG", quality=86)
        return output.getvalue(), width, height, color


class R2VideoWorkStorage(SupabaseWorkStorage):
    def __init__(self, settings: Settings) -> None:
        super().__init__(settings.supabase_url, settings.supabase_secret_key, settings.works_bucket)
        self._settings = settings

    def _client(self) -> Any:
        import boto3  # type: ignore[import-not-found,import-untyped]
        from botocore.config import Config  # type: ignore[import-not-found,import-untyped]

        settings = self._settings
        return boto3.client(
            "s3", endpoint_url=f"https://{settings.r2_account_id}.r2.cloudflarestorage.com",
            region_name="auto", aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            config=Config(signature_version="s3v4", connect_timeout=3, read_timeout=8,
                          retries={"total_max_attempts": 1},
                          request_checksum_calculation="when_required",
                          response_checksum_validation="when_required"),
        )

    @staticmethod
    def _staging_key(path: str) -> str:
        return f"uploads/{path}"

    def public_url(self, path: str) -> str:
        if not path.startswith(R2_VIDEO_PREFIX):
            return super().public_url(path)
        return f"{self._settings.r2_media_base_url.rstrip('/')}/{quote(path, safe='/')}"

    async def create_original_download(self, path: str) -> str:
        if not path.startswith(R2_VIDEO_PREFIX):
            return await super().create_original_download(path)
        try:
            return await asyncio.to_thread(
                lambda: str(self._client().generate_presigned_url(
                    "get_object",
                    Params={
                        "Bucket": R2_PUBLISHED_BUCKET,
                        "Key": path,
                        "ResponseContentDisposition": "attachment",
                    },
                    ExpiresIn=60,
                ))
            )
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error

    async def create_video_upload(self, path: str, mime: str, size: int) -> str:
        try:
            url = self._client().generate_presigned_url(
                "put_object",
                Params={"Bucket": STAGING_BUCKET, "Key": self._staging_key(path),
                        "ContentType": mime, "ContentLength": size},
                ExpiresIn=300,
            )
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error
        return str(url)

    async def video_object_exists(self, path: str) -> bool:
        def exists() -> bool:
            try:
                self._client().head_object(Bucket=STAGING_BUCKET, Key=self._staging_key(path))
                return True
            except ClientError as error:
                if error.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                    return False
                raise StorageUploadError from error
            except BotoCoreError as error:
                raise StorageUploadError from error

        return await asyncio.to_thread(exists)

    def _read(self, path: str, limit: int) -> bytes:
        return self._read_private(self._staging_key(path), limit)

    async def read_review_source(self, path: str) -> bytes:
        return await asyncio.to_thread(self._read_private, self._review_key(path), MAX_VIDEO_BYTES)

    async def read_review_poster(self, path: str) -> bytes:
        return await asyncio.to_thread(
            self._read_private, self._review_key(poster_path(path)), MAX_VIDEO_POSTER_BYTES,
        )

    def _read_private(self, key: str, limit: int) -> bytes:
        try:
            response = self._client().get_object(Bucket=STAGING_BUCKET, Key=key)
            with response["Body"] as stream:
                if not 0 < response["ContentLength"] <= limit:
                    raise UnsupportedWorkFileError
                data = stream.read(limit + 1)
                if not 0 < len(data) <= limit:
                    raise UnsupportedWorkFileError
                return bytes(data)
        except ClientError as error:
            if error.response.get("Error", {}).get("Code") in {"404", "NoSuchKey", "NotFound"}:
                raise WorkNotFoundError from error
            raise StorageUploadError from error
        except BotoCoreError as error:
            raise StorageUploadError from error

    async def download_image(self, path: str) -> bytes:
        if not path.startswith(R2_VIDEO_PREFIX):
            return await super().download_image(path)
        return await asyncio.to_thread(self._read, path, MAX_VIDEO_BYTES)

    async def read_published_source(self, path: str) -> bytes:
        """Read the immutable original used to generate an exhibition copy."""
        if not path.startswith(R2_VIDEO_PREFIX):
            return await super().download_image(path)
        limit = MAX_VIDEO_BYTES if not path.endswith(".poster.jpg") else MAX_VIDEO_POSTER_BYTES

        def read() -> bytes:
            response = self._client().get_object(Bucket=R2_PUBLISHED_BUCKET, Key=path)
            with response["Body"] as stream:
                if not 0 < response["ContentLength"] <= limit:
                    raise UnsupportedWorkFileError
                data = stream.read(limit + 1)
                if not 0 < len(data) <= limit:
                    raise UnsupportedWorkFileError
                return bytes(data)

        try:
            return await asyncio.to_thread(read)
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error

    async def put_exhibition_media(self, key: str, content: bytes, media_type: str) -> None:
        try:
            def put() -> None:
                self._client().put_object(
                    Bucket=STAGING_BUCKET, Key=f"exhibition-media/{key}", Body=content,
                    ContentType=media_type,
                    CacheControl="private, max-age=240" if "/previews/" in key else "private, max-age=60",
                )
            await asyncio.to_thread(put)
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error

    async def read_exhibition_image(self, key: str) -> bytes:
        def read() -> bytes:
            response = self._client().get_object(Bucket=STAGING_BUCKET, Key=f"exhibition-media/{key}")
            with response["Body"] as stream:
                if not 0 < response["ContentLength"] <= MAX_EXHIBITION_IMAGE_BYTES:
                    raise UnsupportedWorkFileError
                data: bytes = stream.read(MAX_EXHIBITION_IMAGE_BYTES + 1)
                if not 0 < len(data) <= MAX_EXHIBITION_IMAGE_BYTES:
                    raise UnsupportedWorkFileError
                return data

        try:
            return await asyncio.to_thread(read)
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error

    async def delete_exhibition_media(self, key: str) -> None:
        try:
            def delete() -> None:
                self._client().delete_object(Bucket=STAGING_BUCKET, Key=f"exhibition-media/{key}")
            await asyncio.to_thread(delete)
        except (BotoCoreError, ClientError) as error:
            raise StorageDeleteError from error

    @cached_property
    def _exhibition_signer(self) -> Any:
        return self._client()

    def exhibition_media_url(self, key: str) -> str:
        if "/previews/" in key:
            return _sign_exhibition_preview(self._settings, key, datetime.now(UTC))
        return str(self._exhibition_signer.generate_presigned_url(
            "get_object", Params={"Bucket": STAGING_BUCKET, "Key": f"exhibition-media/{key}"},
            ExpiresIn=300,
        ))

    @property
    def legacy_review_bucket(self) -> str | None:
        return self._settings.works_bucket if self._settings.media_storage_mode == "legacy" else None

    def legacy_video_preview(self, path: str) -> str:
        if not self.legacy_review_bucket or not path.startswith(R2_VIDEO_PREFIX):
            raise StorageUploadError
        return str(self._exhibition_signer.generate_presigned_url(
            "get_object", Params={"Bucket": R2_PUBLISHED_BUCKET, "Key": path}, ExpiresIn=60,
        ))

    def original_url(self, path: str) -> str:
        return str(self._exhibition_signer.generate_presigned_url(
            "get_object", Params={"Bucket": STAGING_BUCKET, "Key": f"exhibition-originals/{path}"},
            ExpiresIn=60,
        ))

    async def read_private_source(self, path: str) -> bytes:
        if path.startswith(R2_VIDEO_PREFIX):
            return await asyncio.to_thread(self._read_private, f"exhibition-originals/{path}", MAX_VIDEO_BYTES)
        return await self.private_photos().download_image(path)

    async def prepare_poster(self, path: str) -> VideoPoster:
        raw = await asyncio.to_thread(self._read, poster_path(path), MAX_VIDEO_POSTER_BYTES)
        return VideoPoster(*await asyncio.to_thread(_encode_poster, raw))

    async def _store_pair(
        self, path: str, video: bytes, mime: str, poster: VideoPoster | None,
        *, bucket: str, prefix: str,
    ) -> ImageMedia:
        # Copy exactly the bytes we prepared, never a second read of a mutable upload.
        jpeg, width, height, color = poster or await self.prepare_poster(path)
        thumbnail = poster_path(path)
        public = bucket == R2_PUBLISHED_BUCKET
        cache = "public, max-age=60, s-maxage=2592000" if public else "private, no-store"
        try:
            client = await asyncio.to_thread(self._client)

            async def put(key: str, content: bytes, kind: str) -> None:
                await asyncio.to_thread(client.put_object, Bucket=bucket, Key=prefix + key,
                                        Body=content, ContentType=kind, CacheControl=cache)

            try:
                await parallel(
                    timed("video.store_poster", put(thumbnail, jpeg, "image/jpeg")),
                    timed("video.store_original", put(path, video, mime)),
                    writing=True,
                )
            except (Exception, asyncio.CancelledError):
                if public:
                    # These are the claimed draft's output keys. Keep both private
                    # upload sources intact for a retry, even on an ambiguous PUT.
                    for key in (thumbnail, path):
                        try:
                            await asyncio.to_thread(client.delete_object, Bucket=bucket, Key=key)
                        except Exception:
                            logging.getLogger(__name__).error("Incomplete video output cleanup failed")
                    try:
                        await self.purge_video_paths([thumbnail, path])
                    except Exception:
                        logging.getLogger(__name__).error("Incomplete video cache purge failed")
                raise
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error
        return ImageMedia(url=self.public_url(thumbnail) if public else thumbnail,
                          width=width, height=height, dominantColor=color, sizes=[])

    async def store_exhibition_video(
        self, path: str, video: bytes, mime: str, poster: VideoPoster | None = None,
    ) -> ImageMedia:
        return await self._store_pair(path, video, mime, poster, bucket=STAGING_BUCKET, prefix="exhibition-originals/")

    async def publish_video_media(
        self, path: str, video: bytes, mime: str, poster: VideoPoster | None = None,
    ) -> ImageMedia:
        return await self._store_pair(path, video, mime, poster, bucket=R2_PUBLISHED_BUCKET, prefix="")

    @staticmethod
    def _review_key(path: str) -> str:
        return f"content-review/{path}"

    async def stage_review_video(
        self, path: str, data: bytes, mime: str, poster: VideoPoster | None = None,
    ) -> None:
        await self._store_pair(path, data, mime, poster, bucket=STAGING_BUCKET, prefix=self._review_key(""))

    async def review_preview(self, path: str) -> str:
        try:
            return await asyncio.to_thread(
                lambda: str(self._client().generate_presigned_url(
                    "get_object", Params={"Bucket": STAGING_BUCKET, "Key": self._review_key(path)}, ExpiresIn=60
                ))
            )
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error

    async def publish_review_video(self, path: str, mime: str) -> ImageMedia:
        thumbnail = poster_path(path)

        def publish() -> ImageMedia:
            client = self._client()
            for key in (path, thumbnail):
                client.copy_object(
                    Bucket=R2_PUBLISHED_BUCKET, Key=key,
                    CopySource={"Bucket": STAGING_BUCKET, "Key": self._review_key(key)},
                    MetadataDirective="REPLACE", CacheControl="public, max-age=60, s-maxage=2592000",
                    ContentType=mime if key == path else "image/jpeg",
                )
            response = client.get_object(Bucket=STAGING_BUCKET, Key=self._review_key(thumbnail))
            with response["Body"] as stream:
                _, width, height, color = _encode_poster(stream.read(MAX_VIDEO_POSTER_BYTES + 1))
            return ImageMedia(url=self.public_url(thumbnail), width=width, height=height,
                              dominantColor=color, sizes=[])

        try:
            return await asyncio.to_thread(publish)
        except (BotoCoreError, ClientError) as error:
            raise StorageUploadError from error

    async def delete_review_video(self, path: str) -> None:
        def delete() -> None:
            client = self._client()
            for key in (path, poster_path(path)):
                for storage_key in (self._review_key(key), self._staging_key(key)):
                    client.delete_object(Bucket=STAGING_BUCKET, Key=storage_key)

        try:
            await asyncio.to_thread(delete)
        except (BotoCoreError, ClientError) as error:
            raise StorageDeleteError from error

    async def purge_video_paths(self, paths: list[str]) -> None:
        zone, token = self._settings.cloudflare_zone_id, self._settings.cf_media_purge_token
        if not zone or not token:
            raise StorageDeleteError
        async with httpx.AsyncClient(timeout=10) as client:
            for offset in range(0, len(paths), 25):
                result = await client.post(f"https://api.cloudflare.com/client/v4/zones/{zone}/purge_cache",
                                           headers={"Authorization": f"Bearer {token}"},
                                           json={"files": [self.public_url(key) for key in paths[offset:offset + 25]]})
                if not result.is_success or not result.json().get("success"):
                    raise StorageDeleteError

    async def archive_public(self, path: str) -> None:
        if not path.startswith(R2_VIDEO_PREFIX):
            await super().archive_public(path)
            return
        paths = [path, poster_path(path)]

        def archive() -> None:
            client = self._client()
            poster = poster_path(path)
            found: set[str] = set()
            for bucket, prefix in ((R2_PUBLISHED_BUCKET, ""), (STAGING_BUCKET, "retired/")):
                listing = client.list_objects_v2(Bucket=bucket, Prefix=prefix + poster + ".feed-")
                if listing.get("IsTruncated"):
                    raise StorageDeleteError
                found.update(item["Key"].removeprefix(prefix) for item in listing.get("Contents", []))
            paths.extend(sorted(found))
            for key in paths:
                dest = "retired/" + key
                try:
                    source = client.get_object(Bucket=R2_PUBLISHED_BUCKET, Key=key)
                except ClientError as error:
                    if error.response["Error"]["Code"] != "NoSuchKey":
                        raise
                    self._read_private(dest, MAX_VIDEO_BYTES)
                    continue
                with source["Body"] as body:
                    client.copy_object(Bucket=STAGING_BUCKET, Key=dest,
                                       CopySource={"Bucket": R2_PUBLISHED_BUCKET, "Key": key},
                                       MetadataDirective="REPLACE", CacheControl="private, no-store")
                    if self._read_private(dest, MAX_VIDEO_BYTES) != body.read():
                        raise StorageDeleteError
        try:
            await asyncio.to_thread(archive)
            await self.purge_video_paths(paths)
            await self.delete_object(path)
            for variant in paths[2:]:
                await asyncio.to_thread(self._client().delete_object, Bucket=R2_PUBLISHED_BUCKET, Key=variant)
            await self.purge_video_paths(paths)
        except (BotoCoreError, ClientError, httpx.HTTPError, ValueError, StorageUploadError, WorkNotFoundError) as error:
            raise StorageDeleteError from error

    async def delete_object(self, path: str) -> None:
        if not path.startswith(R2_VIDEO_PREFIX):
            await super().delete_object(path)
            return

        def delete() -> None:
            client = self._client()
            for bucket, key_prefix in [(R2_PUBLISHED_BUCKET, ""), (STAGING_BUCKET, "uploads/")]:
                for key in (path, poster_path(path)):
                    client.delete_object(Bucket=bucket, Key=f"{key_prefix}{key}")

        try:
            await asyncio.to_thread(delete)
        except (BotoCoreError, ClientError) as error:
            raise StorageDeleteError from error


def work_storage(settings: Settings) -> SupabaseWorkStorage:
    if settings.media_storage_mode == "r2":
        from src.infrastructure.integrations.r2_images import R2ImageStorage
        return R2ImageStorage(settings)
    if all((settings.r2_account_id, settings.r2_access_key_id,
            settings.r2_secret_access_key, settings.r2_media_base_url)):
        return R2VideoWorkStorage(settings)
    return SupabaseWorkStorage(settings.supabase_url, settings.supabase_secret_key, settings.works_bucket)
