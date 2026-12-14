import json
import sqlite3
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock, patch
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from PIL import Image

from scripts.backup_exhibition_media import digest, verified
from scripts.private_exhibition_media import private_metadata
from src.entities.exceptions.works import StorageDeleteError
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, STAGING_BUCKET
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.exhibition_media import private_submission_media


def test_visibility_selects_cover_legacy_direct_history_block_and_release() -> None:
    # Exercise only the SELECT predicates, against in-memory data.
    sql = Path("migrations/20261214_042_private_exhibition_media.sql").read_text()
    regular, visible = [q.split(";")[0].replace("public.", "").replace("inkfig_internal.", "")
                        for q in sql.split("security_invoker = true) as")[1:]]
    db = sqlite3.connect(":memory:")
    now = 10
    db.create_function("statement_timestamp", 0, lambda: now)
    db.executescript("""
        create table works(work_id, owner_user_id, status, storage_bucket, upload_exhibition_id);
        create table exhibition_submission_history(work_id);
        create table exhibition_submissions(work_id, user_id, exhibition_id, status);
        create table exhibitions(exhibition_id, event_at);
        create table exhibition_blocks(exhibition_id, user_id);
        insert into exhibitions values(1, 11);
        insert into works values(1,1,'published','works',null),(2,1,'published','works',null),
            (3,1,'published','works-review',1),(4,1,'published','works',null),
            (5,1,'published','works-review',null),(6,1,'archived','works',null);
        insert into exhibition_submissions values(2,1,1,'rejected'), (3,1,1,'approved');
        insert into exhibition_submission_history values(4);
    """)
    query = "with regular_work_ids as (" + regular + ") " + visible
    def ids() -> set[int]:
        return {row[0] for row in db.execute(query)}
    assert ids() == {1}
    now = 11
    assert ids() == {1, 3}
    now = 100
    assert ids() == {1, 3}
    db.execute("update exhibition_submissions set status='pending' where work_id=2")
    assert ids() == {1, 3}
    db.execute("update exhibition_submissions set status='approved'")
    assert ids() == {1, 2, 3}
    db.execute("insert into exhibition_blocks values(1,1)")
    assert ids() == {1}
    db.close()


@pytest.mark.asyncio
async def test_submission_signing_uses_only_private_keys_and_rebuilds_variants() -> None:
    storage = Mock(spec=SupabaseWorkStorage)
    private = storage.private_photos.return_value
    path = "a/image.jpg"
    variant = path + ".feed-236.webp"
    private.sign_private_batch = AsyncMock(return_value={path: "signed", variant: "signed-small"})
    row = {"storage_bucket": "works-review", "storage_path": path,
           "media": {"url": "never-public", "sizes": [{"w": 236, "url": "never-public"}]}}
    result = await private_submission_media(storage, [row, row, {"storage_path": "skip", "storage_bucket": "works"}])
    private.sign_private_batch.assert_awaited_once_with([path, variant])
    assert list(result) == [path]
    assert "never-public" not in str(result)
    assert result[path]["media"]["sizes"] == [{"w": 236, "url": "signed-small"}]


@pytest.mark.asyncio
async def test_exhibition_video_and_poster_never_written_to_published_bucket() -> None:
    storage = R2VideoWorkStorage(Settings())  # type: ignore[call-arg]
    client = Mock()
    image = BytesIO()
    Image.new("RGB", (320, 340)).save(image, "JPEG")
    with patch.object(storage, "_client", return_value=client), patch.object(storage, "_read", return_value=image.getvalue()):
        await storage.store_exhibition_video("r2-video/u/v.mp4", b"validated", "video/mp4")
    assert client.put_object.call_count == 2
    for call in client.put_object.call_args_list:
        assert call.kwargs["Bucket"] == STAGING_BUCKET
        assert call.kwargs["Key"].startswith("exhibition-originals/r2-video/")
        assert call.kwargs["CacheControl"] == "private, no-store"


def test_signed_r2_lifetimes() -> None:
    storage = R2VideoWorkStorage(Settings(r2_account_id="example", r2_access_key_id="test",
                                        r2_secret_access_key="test"))
    for name in ("image.webp", "previews/236.webp", "video.mp4"):
        url = storage.exhibition_media_url("show/marked/" + name)
        assert parse_qs(urlsplit(url).query)["X-Amz-Expires"] == ["300"]
        assert "/exhibition-media/" in url
    assert parse_qs(urlsplit(storage.original_url("r2-video/a.mp4")).query)["X-Amz-Expires"] == ["60"]


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["integrity", "purge", "retry", "none"])
async def test_archive_verifies_before_deletion_and_purges_all_keys(monkeypatch: pytest.MonkeyPatch, failure: str) -> None:
    order: list[str] = []
    storage = SupabaseWorkStorage("https://example.test", "test", "works")
    paths = ["a/art.png", "a/art.png.feed-320.webp"]
    def handle(req: httpx.Request) -> httpx.Response:
        order.append(req.method + " " + req.url.path)
        if "/cdn/" in req.url.path:
            return httpx.Response(403 if failure == "purge" else 200)
        if req.method == "DELETE":
            assert json.loads(req.content)["prefixes"] == paths
            return httpx.Response(200)
        if failure == "retry":
            if req.url.path.endswith("/list/works"):
                return httpx.Response(200, json=[])
            if "/info/works-review/" in req.url.path:
                return httpx.Response(200)
            if "/object/works/" in req.url.path:
                return httpx.Response(404, json={"code":"NoSuchKey"})
        if "/list/" in req.url.path:
            return httpx.Response(200, json=[{"name":"art.png.feed-320.webp"}])
        if "/info/" in req.url.path:
            return httpx.Response(404, json={"code":"NoSuchKey"})
        if req.method == "POST":
            assert req.headers["Cache-Control"] == "private, no-store"
        data = b"bad" if "works-review/" in req.url.path and failure == "integrity" else b"verified"
        return httpx.Response(200, content=data, headers={"content-type": "image/png"})
    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client(transport=httpx.MockTransport(handle)))
    delete = "DELETE /storage/v1/object/works"
    if failure not in ("none", "retry"):
        with pytest.raises(StorageDeleteError):
            await storage.archive_public(paths[0])
        assert delete not in order
    else:
        await storage.archive_public(paths[0])
        for key in paths:
            if failure != "retry":
                assert order.index("GET /storage/v1/object/works-review/retired/" + key) < order.index(delete)
            assert "DELETE /storage/v1/cdn/works/" + key in order[order.index(delete)+1:]


def test_backup_hash_and_private_metadata(tmp_path: Path) -> None:
    row: dict[str, Any] = {"path": "art.png", "mime": "image/png",
                           "media": {"url":"public", "sizes":[{"w":236, "url":"public"}]}}
    assert private_metadata(row)["sizes"][0]["url"] == "art.png.feed-236.webp"
    raw = json.dumps({"origin":"test", "account":"test", "objects":[{"sha256":digest(b"ok"), "size":2}]}).encode()
    (tmp_path / "manifest.json").write_bytes(raw)
    (tmp_path / "manifest.sha256").write_text(digest(raw))
    (tmp_path / "0").write_bytes(b"ok")
    with patch("scripts.backup_exhibition_media.get_settings", return_value=Mock(supabase_url="test", r2_account_id="test")):
        verified(tmp_path)
        (tmp_path / "0").write_bytes(b"no")
        with pytest.raises(ValueError, match="integrity"):
            verified(tmp_path)


@pytest.mark.asyncio
async def test_archive_video_retries_after_purge_failure_and_includes_poster_variants() -> None:
    from botocore.exceptions import ClientError  # type: ignore[import-untyped]
    from src.entities.work_video_rules import poster_path
    path = "r2-video/a.mp4"
    paths = [path, poster_path(path), poster_path(path) + ".feed-236.webp"]
    storage = R2VideoWorkStorage(Settings())  # type: ignore[call-arg]
    client = Mock()
    client.list_objects_v2.side_effect = [{}, {"Contents": [{"Key": "retired/" + paths[-1]}]}]
    client.get_object.side_effect = ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
    with patch.object(storage, "_client", return_value=client), \
         patch.object(storage, "_read_private", return_value=b"verified") as retained, \
         patch.object(storage, "purge_video_paths", new_callable=AsyncMock) as purge:
        await storage.archive_public(path)
        assert retained.call_count == len(paths)
        assert purge.await_count == 2
        purge.assert_awaited_with(paths)
        assert paths[-1] in {call.kwargs["Key"] for call in client.delete_object.call_args_list}
        client.copy_object.assert_not_called()
