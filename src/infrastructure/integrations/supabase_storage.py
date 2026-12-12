from urllib.parse import quote

import httpx

from src.entities.exceptions.works import StorageDeleteError, StorageUploadError
from src.entities.work_video_rules import R2_VIDEO_PREFIX, is_video_path, poster_path


class SupabaseWorkStorage:
    def __init__(self, url: str, secret: str, bucket: str) -> None:
        self._url, self._secret, self._bucket = url.rstrip("/"), secret, bucket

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
            "Cache-Control": "public, max-age=31536000",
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

    async def delete_object(self, path: str) -> None:
        # Widths may include a nonstandard original width for small images.
        # List only this artwork's derived prefix; never remove another artwork.
        prefix, _, name = path.rpartition("/")
        poster = poster_path(path) if is_video_path(path) else None
        variant_name = poster.rsplit("/", 1)[-1] if poster else name
        list_endpoint = f"{self._url}/storage/v1/object/list/{self._bucket}"
        endpoint = f"{self._url}/storage/v1/object/{self._bucket}"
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
            response = await client.request(
                "DELETE",
                endpoint,
                headers=headers,
                json={"prefixes": [path, *([poster] if poster else []), *variants]},
            )
        if response.is_error or await self.object_exists(path) or (poster and await self.object_exists(poster)):
            raise StorageDeleteError
