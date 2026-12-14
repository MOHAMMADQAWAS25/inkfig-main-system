import asyncio
from urllib.parse import quote

import httpx

from src.entities.exceptions.works import StorageDeleteError, StorageUploadError
from src.entities.work_video_rules import R2_VIDEO_PREFIX, is_video_path, poster_path


class SupabaseWorkStorage:
    def __init__(self, url: str, secret: str, bucket: str) -> None:
        self._url, self._secret, self._bucket = url.rstrip("/"), secret, bucket

    def private_photos(self) -> "SupabaseWorkStorage":
        return SupabaseWorkStorage(self._url, self._secret, "works-review")

    async def create_original_download(self, path: str) -> str:
        return f"{await self.create_signed_preview(path)}&download="

    async def create_signed_preview(self, path: str) -> str:
        if path.startswith(R2_VIDEO_PREFIX):
            raise StorageUploadError
        base = f"{self._url}/storage/v1"
        endpoint = f"{base}/object/sign/{self._bucket}/{quote(path, safe='/')}"
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(endpoint, headers=headers, json={"expiresIn": 60})
                response.raise_for_status()
                signed = response.json().get("signedURL", "")
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise StorageUploadError from error
        if not isinstance(signed, str) or not signed.startswith("/object/sign/"):
            raise StorageUploadError
        return f"{base}{signed}"

    async def sign_private_batch(self, paths: list[str]) -> dict[str, str]:
        if self._bucket != "works-review":
            raise StorageUploadError
        base = f"{self._url}/storage/v1"
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        signed: dict[str, str] = {}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                for offset in range(0, len(paths), 100):
                    batch = paths[offset:offset + 100]
                    result = await client.post(f"{base}/object/sign/{self._bucket}", headers=headers,
                                               json={"paths": batch, "expiresIn": 60})
                    result.raise_for_status()
                    for row in result.json():
                        path, url = row.get("path"), row.get("signedURL")
                        if path in batch and url and url.startswith("/object/sign/works-review/"):
                            signed[path] = base + url
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise StorageUploadError from error
        return signed

    async def create_signed_upload(self, path: str) -> tuple[str, str]:
        endpoint = f"{self._url}/storage/v1/object/upload/sign/{self._bucket}/{quote(path, safe='/')}"
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                endpoint, headers=headers, json={"allowUpsert": False}
            )
        if response.is_error:
            raise StorageUploadError
        data = response.json()
        token = str(data.get("token", ""))
        raw_url = str(data.get("url") or data.get("signedURL") or "")
        if not token or not raw_url:
            raise StorageUploadError
        upload_url = (
            raw_url
            if raw_url.startswith("http")
            else f"{self._url}/storage/v1{raw_url}"
        )
        if "token=" not in upload_url:
            upload_url = (
                f"{upload_url}{'&' if '?' in upload_url else '?'}token={quote(token)}"
            )
        return upload_url, token

    def public_url(self, path: str) -> str:
        if self._bucket == "works-review":
            return path  # Store keys only. Sign at the authorized read boundary.
        return f"{self._url}/storage/v1/object/public/{self._bucket}/{quote(path, safe='/')}"

    def work_image_url(self, path: str) -> str:
        return self.public_url(poster_path(path) if is_video_path(path) else path)

    def work_video_url(self, path: str) -> str | None:
        return self.public_url(path) if is_video_path(path) else None

    def profile_avatar_url(self, path: str | None) -> str | None:
        if not path:
            return None
        return f"{self._url}/storage/v1/object/public/profile-avatars/{quote(path, safe='/')}"

    async def download_image(self, path: str) -> bytes:
        endpoint = (
            f"{self._url}/storage/v1/object/{self._bucket}/{quote(path, safe='/')}"
        )
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        async with (
            httpx.AsyncClient(timeout=20) as client,
            client.stream("GET", endpoint, headers=headers) as response,
        ):
            if response.is_error:
                raise StorageUploadError
            data = bytearray()
            async for chunk in response.aiter_bytes():
                data.extend(chunk)
                if len(data) > 10_485_760:
                    from src.entities.exceptions.works import UnsupportedWorkFileError

                    raise UnsupportedWorkFileError
        return bytes(data)

    async def upload_original(self, path: str, data: bytes, mime: str) -> None:
        endpoint = f"{self._url}/storage/v1/object/{self._bucket}/{quote(path, safe='/')}"
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}",
                   "Content-Type": mime, "x-upsert": "true"}
        if self._bucket == "works-review":
            headers["Cache-Control"] = "private, no-store"
        try:
            async with httpx.AsyncClient(timeout=12) as client:
                response = await client.post(endpoint, headers=headers, content=data)
                response.raise_for_status()
        except httpx.HTTPError as error:
            raise StorageUploadError from error

    async def upload_variant(self, path: str, data: bytes) -> None:
        endpoint = (
            f"{self._url}/storage/v1/object/{self._bucket}/{quote(path, safe='/')}"
        )
        headers = {
            "apikey": self._secret,
            "Authorization": f"Bearer {self._secret}",
            "Content-Type": "image/webp",
            "Cache-Control": "private, no-store" if self._bucket == "works-review" else "public, max-age=31536000",
            "x-upsert": "true",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(endpoint, headers=headers, content=data)
        if response.is_error:
            raise StorageUploadError

    async def object_exists(self, path: str) -> bool:
        endpoint = (
            f"{self._url}/storage/v1/object/{self._bucket}/{quote(path, safe='/')}"
        )
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.head(endpoint, headers=headers)
        return response.status_code == 200

    async def photo_object_exists(self, path: str) -> bool:
        endpoint = f"{self._url}/storage/v1/object/info/{self._bucket}/{quote(path, safe='/')}"
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(endpoint, headers=headers)
            if response.status_code == 200:
                return True
            if response.status_code in (400, 404):
                error_body = response.json()
                if isinstance(error_body, dict) and (
                    error_body.get("code") == "NoSuchKey"
                    or error_body.get("message") == "Object not found"
                ):
                    return False
            response.raise_for_status()
        except (httpx.HTTPError, ValueError) as error:
            raise StorageUploadError from error
        raise StorageUploadError

    async def purge_paths(self, paths: list[str]) -> None:
        # The Storage CDN API accepts exact keys, not wildcards.
        async with httpx.AsyncClient(timeout=10) as client:
            async def purge(path: str) -> None:
                result = await client.delete(
                    f"{self._url}/storage/v1/cdn/{self._bucket}/{quote(path, safe='/')}",
                    headers={"apikey": self._secret},
                )
                if not result.is_success:
                    raise StorageDeleteError
            for offset in range(0, len(paths), 4):
                await asyncio.gather(*(purge(path) for path in paths[offset:offset + 4]))

    async def delete_exact(self, paths: list[str]) -> None:
        async with httpx.AsyncClient(timeout=10) as client:
            result = await client.request("DELETE", f"{self._url}/storage/v1/object/{self._bucket}",
                                          headers={"apikey": self._secret, "Authorization": f"Bearer {self._secret}"},
                                          json={"prefixes": paths})
            if not result.is_success:
                raise StorageDeleteError

    async def archive_public(self, path: str) -> None:
        # A distinct prefix prevents a retained copy being mistaken for a pending review.
        private = self.private_photos()
        try:
            paths = await self.artwork_paths(path)
            # A previous attempt may have removed the public objects before the final purge failed.
            retained = await private.artwork_paths("retired/" + path)
            paths = list(dict.fromkeys(paths + [key.removeprefix("retired/") for key in retained]))
            async with httpx.AsyncClient(timeout=12) as client:
                async def archive(key: str) -> None:
                    response = await client.get(
                        f"{self._url}/storage/v1/object/{self._bucket}/{quote(key, safe='/')}",
                        headers={"apikey": self._secret, "Authorization": f"Bearer {self._secret}"},
                    )
                    dest = "retired/" + key
                    if response.status_code in (400, 404) and await private.photo_object_exists(dest):
                        if not await self.photo_object_exists(key):
                            return
                    response.raise_for_status()
                    if not await private.photo_object_exists(dest):
                        await private.upload_original(dest, response.content, response.headers["content-type"])
                    if await private.download_image(dest) != response.content:
                        raise StorageDeleteError
                await asyncio.gather(*(archive(key) for key in paths))
            await self.purge_paths(paths[:1])
            await self.delete_exact(paths)
            await self.purge_paths(paths)
            if any(await asyncio.gather(*(self.photo_object_exists(key) for key in paths))):
                raise StorageDeleteError
        except (httpx.HTTPError, StorageUploadError, KeyError, ValueError) as error:
            raise StorageDeleteError from error

    async def artwork_paths(self, path: str) -> list[str]:
        # Widths may include a nonstandard original width for small images.
        # List only this artwork's derived prefix; never remove another artwork.
        prefix, _, name = path.rpartition("/")
        poster = poster_path(path) if is_video_path(path) else None
        variant_name = poster.rsplit("/", 1)[-1] if poster else name
        list_endpoint = f"{self._url}/storage/v1/object/list/{self._bucket}"
        headers = {"apikey": self._secret, "Authorization": f"Bearer {self._secret}"}
        async with httpx.AsyncClient(timeout=10) as client:
            listed = await client.post(
                list_endpoint,
                headers=headers,
                json={"prefix": prefix, "search": f"{variant_name}.feed-", "limit": 100},
            )
            if listed.is_error:
                raise StorageDeleteError
            variants = [
                f"{prefix}/{item['name']}"
                for item in listed.json()
                if item.get("name", "").startswith(f"{variant_name}.feed-")
            ]
            if len(listed.json()) >= 100:
                raise StorageDeleteError
        return [path, *([poster] if poster else []), *variants]

    async def delete_object(self, path: str) -> None:
        poster = poster_path(path) if is_video_path(path) else None
        await self.delete_exact(await self.artwork_paths(path))
        if await self.object_exists(path) or (poster and await self.object_exists(poster)):
            raise StorageDeleteError
