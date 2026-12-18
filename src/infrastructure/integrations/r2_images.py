"""Object roles are explicit. A missing private key never resolves against a public bucket."""
import asyncio
import re
from typing import Literal

from src.entities.dto.media import ImageMedia
from src.entities.exceptions.works import StorageDeleteError, StorageUploadError
from src.entities.work_video_rules import R2_VIDEO_PREFIX, is_video_path, poster_path
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_objects import Objects, PRIVATE, PUBLIC
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.work_media import ArtworkMediaProcessor

Role = Literal["artworks", "private/images", "exhibitions"]
MAX_IMAGE = 10_485_760


class R2ImageStorage(R2VideoWorkStorage):
    def __init__(self, settings: Settings, role: Role = "artworks"):
        super().__init__(settings)
        self.objects = Objects(settings)
        self.role = role
        self.bucket = PRIVATE if role == "private/images" else PUBLIC

    def private_photos(self) -> "R2ImageStorage":
        return R2ImageStorage(self._settings, "private/images")

    def _key(self, path: str) -> str:
        return path if path.startswith(R2_VIDEO_PREFIX) else f"{self.role}/{path}"

    def _upload(self, path: str) -> str:
        return "uploads/" + ("exhibitions/" if self.role == "exhibitions" else "images/") + path

    def public_url(self, path: str) -> str:
        return path if self.bucket == PRIVATE else self.objects.url(self._key(path))

    def profile_avatar_url(self, path: str | None) -> str | None:
        return self.objects.url("avatars/" + path) if path else None

    async def create_signed_upload(self, path: str) -> tuple[str, str]:
        if self.role == "artworks":
            raise StorageUploadError
        try:
            return self.objects.sign(self._upload(path), upload=True), "r2"
        except Exception as exc:
            raise StorageUploadError from exc

    async def create_signed_preview(self, path: str) -> str:
        if self.bucket != PRIVATE:
            raise StorageUploadError
        return self.objects.sign(self._key(path))

    async def sign_private_batch(self, paths: list[str]) -> dict[str, str]:
        return {path: await self.create_signed_preview(path) for path in paths}

    async def create_original_download(self, path: str) -> str:
        return self.objects.sign(self._key(path), bucket=self.bucket, download=True)

    async def object_exists(self, path: str) -> bool:
        if path.startswith(R2_VIDEO_PREFIX):
            return await self.video_object_exists(path)
        return await self.photo_object_exists(path)

    async def photo_object_exists(self, path: str) -> bool:
        try:
            if await asyncio.to_thread(self.objects.exists, self.bucket, self._key(path)):
                return True
            return self.role != "artworks" and await asyncio.to_thread(self.objects.exists, PRIVATE, self._upload(path))
        except Exception as exc:
            raise StorageUploadError from exc

    async def read_upload(self, path: str) -> bytes:
        try:
            return await asyncio.to_thread(self.objects.read, PRIVATE, self._upload(path), MAX_IMAGE)
        except Exception as exc:
            raise StorageUploadError from exc

    async def download_image(self, path: str) -> bytes:
        if path.startswith(R2_VIDEO_PREFIX):
            return await super().download_image(path)
        try:
            if self.bucket == PRIVATE and not await asyncio.to_thread(self.objects.exists, PRIVATE, self._key(path)):
                return await self.read_upload(path)
            return await asyncio.to_thread(self.objects.read, self.bucket, self._key(path), MAX_IMAGE)
        except Exception as exc:
            raise StorageUploadError from exc

    async def read_private_source(self, path: str) -> bytes:
        if path.startswith(R2_VIDEO_PREFIX):
            return await super().read_private_source(path)
        return await asyncio.to_thread(self.objects.read, PRIVATE, "private/images/" + path, MAX_IMAGE)

    async def upload_original(self, path: str, data: bytes, mime: str) -> None:
        try:
            await asyncio.to_thread(self.objects.put, self.bucket, self._key(path), data, mime)
        except Exception as exc:
            raise StorageUploadError from exc

    async def upload_variant(self, path: str, data: bytes) -> None:
        await self.upload_original(path, data, "image/webp")

    def _paths(self, bucket: str, key: str) -> list[str]:
        image = poster_path(key) if is_video_path(key) else key
        listing = self.objects.client.list_objects_v2(Bucket=bucket, Prefix=image + ".feed-")
        if listing.get("IsTruncated"):
            raise StorageDeleteError
        return ([key] if image == key else [key, image]) + [v["Key"] for v in listing.get("Contents", [])
                        if re.fullmatch(re.escape(image) + r"[.]feed-[0-9]+[.]webp", v["Key"])]

    async def clone_exhibition(self, source: str, destination: str) -> list[str]:
        """Only copy permanent private objects. Never copy a presigned upload or public rendition."""
        prefix = "exhibition-originals/" if source.startswith(R2_VIDEO_PREFIX) else "private/images/"

        def clone() -> list[str]:
            copied: list[str] = []
            try:
                for key in self._paths(PRIVATE, prefix + source):
                    target = prefix + destination + key[len(prefix + source):]
                    self.objects.client.copy_object(
                        Bucket=PRIVATE, Key=target, CopySource={"Bucket": PRIVATE, "Key": key},
                        MetadataDirective="COPY",
                    )
                    copied.append(target)
                return copied
            except Exception as error:
                for target in copied:
                    self.objects.delete(PRIVATE, target)
                raise StorageUploadError from error

        return await asyncio.to_thread(clone)

    async def delete_rejected_exhibition(self, path: str) -> None:
        # Remove all private copies. Published keys are handled by the separate CDN purge path.
        video = path.startswith(R2_VIDEO_PREFIX)
        key = ("exhibition-originals/" if video else "private/images/") + path
        keys = await asyncio.to_thread(self._paths, PRIVATE, key)
        if video:
            for prefix in ("uploads/", "content-review/"):
                keys.extend(await asyncio.to_thread(self._paths, PRIVATE, prefix + path))
        else:
            keys.append("uploads/images/" + path)
        await self.discard_clone(keys)

    async def discard_clone(self, keys: list[str]) -> None:
        for key in keys:
            await asyncio.to_thread(self.objects.delete, PRIVATE, key)

    async def delete_object(self, path: str) -> None:
        if path.startswith(R2_VIDEO_PREFIX):
            await super().delete_object(path)
            return
        try:
            keys = await asyncio.to_thread(self._paths, self.bucket, self._key(path))
            if self.role != "artworks":
                await asyncio.to_thread(self.objects.delete, PRIVATE, self._upload(path))
            for key in keys:
                await asyncio.to_thread(self.objects.delete, self.bucket, key)
            if self.bucket == PUBLIC:
                await self.objects.purge(keys)
        except Exception as exc:
            raise StorageDeleteError from exc

    async def archive_public(self, path: str) -> None:
        if path.startswith(R2_VIDEO_PREFIX):
            await super().archive_public(path)
            return
        if self.role != "artworks":
            raise StorageDeleteError

        def archive() -> list[str]:
            public = self._key(path)
            keys = set(self._paths(PUBLIC, public))
            keys.update(k.removeprefix("retired/") for k in self._paths(PRIVATE, "retired/" + public))
            for key in keys:
                dest = "retired/" + key
                if not self.objects.exists(PUBLIC, key):
                    if not self.objects.exists(PRIVATE, dest):
                        raise StorageDeleteError
                    continue
                obj = self.objects.client.head_object(Bucket=PUBLIC, Key=key)
                data = self.objects.read(PUBLIC, key, MAX_IMAGE)
                if not self.objects.exists(PRIVATE, dest):
                    self.objects.put(PRIVATE, dest, data, obj["ContentType"])
                if self.objects.read(PRIVATE, dest, MAX_IMAGE) != data:
                    raise StorageDeleteError
            return sorted(keys)
        try:
            paths = await asyncio.to_thread(archive)
            await self.objects.purge(paths)
            for key in paths:
                await asyncio.to_thread(self.objects.delete, PUBLIC, key)
            await self.objects.purge(paths)
        except Exception as exc:
            raise StorageDeleteError from exc


class BannerProcessor(ArtworkMediaProcessor):
    """Validate the exact bytes promoted, even if an upload grant is replayed."""
    def __init__(self, storage: R2ImageStorage):
        super().__init__(storage)
        self.banners = storage

    async def validate_exhibition_logo(self, path: str) -> None:
        data = await self.banners.read_upload(path)
        await self.validate_logo_bytes(path, data)
        await self.banners.upload_original(path, data, "image/" + path.rsplit(".", 1)[1])

    async def prepare(self, path: str) -> ImageMedia:
        data = await self.banners.read_upload(path)
        media = await self.prepare_bytes(path, data)
        ext = path.rsplit(".", 1)[1]
        await self.banners.upload_original(path, data, "image/jpeg" if ext == "jpg" else "image/" + ext)
        return media
