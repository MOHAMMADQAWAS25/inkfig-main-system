import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import pytest

from scripts.private_exhibition_media import (
    change_refs, destination, digest, encoded, identity, load_backup, switched, verify_target,
)
from scripts.storage_mode import parameters
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_images import R2ImageStorage
from src.infrastructure.integrations.r2_objects import PRIVATE, PUBLIC
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, work_storage


def config(mode: str = "r2") -> Settings:
    return Settings(media_storage_mode=mode, r2_media_base_url="https://media.invalid",  # type: ignore[call-arg,arg-type]
                    r2_account_id="test", r2_access_key_id="test", r2_secret_access_key="test")


def test_mode_preserves_mixed_storage_until_operator_action() -> None:
    assert type(work_storage(config("legacy"))) is R2VideoWorkStorage
    assert isinstance(work_storage(config()), R2ImageStorage)
    with pytest.raises(ValueError):
        work_storage(config().model_copy(update={"r2_secret_access_key":""}))
    assert parameters([{"ParameterKey":"MediaStorageMode","ParameterValue":"r2"},
                       {"ParameterKey":"DatabaseUrl","ParameterValue":"secret"}], "legacy") == [
        {"ParameterKey":"MediaStorageMode","ParameterValue":"legacy"},
        {"ParameterKey":"DatabaseUrl","UsePreviousValue":True}]
    assert not any("private_exhibition_media" in p.name for p in Path("migrations").glob("*.sql"))


@pytest.mark.asyncio
async def test_upload_and_durable_previews_are_separate() -> None:
    storage = R2ImageStorage(config())
    private = storage.private_photos()
    url, token = await private.create_signed_upload("u/a.png")
    assert "uploads/images/u/a.png" in url and token == "r2"
    assert storage.public_url("u/a.png") == "https://media.invalid/artworks/u/a.png"
    assert storage.profile_avatar_url("u/a.png") == "https://media.invalid/avatars/u/a.png"
    assert private.public_url("u/a.png") == "u/a.png"
    urls = await private.sign_private_batch(["u/a.png", "u/a.png.feed-236.webp"])
    assert all("/inkfig-video-staging/private/images/u/" in u and "X-Amz-Expires=60" in u for u in urls.values())
    with pytest.raises(ValueError):
        storage.objects.sign("private/images/a", upload=True)
    objects = Mock()
    private.objects = objects
    await private.upload_original("u/a.png", b"source", "image/png")
    objects.put.assert_called_once_with(PRIVATE, "private/images/u/a.png", b"source", "image/png")
    await private.upload_variant("u/a.png.feed-236.webp", b"small")
    objects.put.assert_called_with(PRIVATE, "private/images/u/a.png.feed-236.webp", b"small", "image/webp")


def sample() -> dict[str, Any]:
    return dict(avatars=[dict(path="user.jpg")],shows=[dict(banner_path="banner.jpg",logo_path="logo.png")],
        works=[dict(bucket=b, path=p, exhibition=e, status=status, mime="image/png",
                    media=dict(url="old",sizes=[{"w":236,"url":"old"}])) for b,p,e,status in [
            ("works","a.png",True,"published"),("works","b.png",False,"published"),
            ("works-review","c.png",False,"draft"),(PUBLIC,"r2-video/d.mp4",True,"published")]])


@pytest.mark.parametrize("source,path,target,key",[
    ("works","a.png",PRIVATE,"private/images/a.png"),
    ("works","a.png.feed-236.webp",PRIVATE,"private/images/a.png.feed-236.webp"),
    ("works","b.png.feed-236.webp",PUBLIC,"artworks/b.png.feed-236.webp"),
    ("works-review","c.png",PRIVATE,"private/images/c.png"),
    ("works","orphan.png",PRIVATE,"retired/import/works/orphan.png"),
    (PUBLIC,"r2-video/d.mp4.poster.jpg",PRIVATE,"exhibition-originals/r2-video/d.mp4.poster.jpg"),
    (PRIVATE,"content-review/r2-video/d.mp4",PRIVATE,"content-review/r2-video/d.mp4"),
    ("profile-avatars","user.jpg",PUBLIC,"avatars/user.jpg"),
    ("exhibition-banners","logo.png",PUBLIC,"exhibitions/logo.png"),
    ("exhibition-banners","banner.jpg.feed-474.webp",PUBLIC,"exhibitions/banner.jpg.feed-474.webp"),
])
def test_transfer_routes(source: str, path: str, target: str, key: str) -> None:
    assert destination(source, path, sample(), "works") == (target, key)


def test_backup_verification_repeat_copy_and_reference_rollback(tmp_path: Path) -> None:
    store = R2ImageStorage(config()).objects
    item = dict(bucket="works",key="b.png",dest=PUBLIC,target="artworks/b.png",size=2,sha=digest(b"ok"),mime="image/png")
    data: dict[str, Any] = dict(identity=identity(store),refs=sample(),files=[item])
    raw = encoded(data)
    (tmp_path / "manifest.json").write_bytes(raw)
    (tmp_path / "manifest.sha256").write_text(digest(raw))
    (tmp_path / "0").write_bytes(b"ok")
    assert load_backup(tmp_path, digest(raw), store) == data
    updated = switched(data, store)
    assert updated["works"][0]["bucket"] == "works-review"
    assert updated["works"][1]["media"]["sizes"][0]["url"] == "https://media.invalid/artworks/b.png.feed-236.webp"
    assert data["refs"]["works"][0]["bucket"] == "works"
    (tmp_path / "0").write_bytes(b"no")
    with pytest.raises(ValueError):
        load_backup(tmp_path, digest(raw), store)
    fake = Mock()
    fake.exists.side_effect = [False, True, True]
    fake.read.side_effect = [b"ok", b"ok", b"no"]
    verify_target(fake, item, b"ok")
    verify_target(fake, item, b"ok")
    with pytest.raises(ValueError):
        verify_target(fake, item, b"ok")
    assert fake.client.put_object.call_count == 1
    assert fake.client.put_object.call_args.kwargs["IfNoneMatch"] == "*"


@pytest.mark.asyncio
async def test_reference_switch_and_rollback_require_unchanged_inventory() -> None:
    db = Mock()
    db.transaction.return_value = AsyncMock()
    db.execute = AsyncMock()
    before = {"works":[dict(id="w",bucket="works",media=None)],"shows":[]}
    after = {"works":[dict(id="w",bucket="works-review",media=None)],"shows":[]}
    with patch("scripts.private_exhibition_media.records", new=AsyncMock(side_effect=[before,after,after,before,{}])):
        await change_refs(db,before,after)
        await change_refs(db,after,before)
        with pytest.raises(ValueError):
            await change_refs(db,before,after)
    assert [c.args[1] for c in db.execute.await_args_list if c.args[0].startswith("update works")] == ["works-review","works"]


def test_legacy_mp4_original_poster_and_three_previews() -> None:
    refs = dict(works=[dict(path="clip.mp4", bucket="works", status="published", mime="video/mp4",
                            exhibition=False, media=dict(url="old",sizes=[{"w":w,"url":"old"} for w in (236,474,720)]))],
                avatars=[], shows=[], renders=[])
    storage = R2ImageStorage(config())
    keys = ["clip.mp4","clip.mp4.poster.jpg"] + [f"clip.mp4.poster.jpg.feed-{w}.webp" for w in (236,474,720)]
    for key in keys:
        assert destination("works",key,refs,"works") == (PUBLIC, "artworks/"+key)
    updated = switched({"refs":refs,"files":[]}, storage.objects)["works"][0]
    assert updated["media"]["url"] == storage.work_image_url("clip.mp4")
    assert updated["media"]["sizes"][-1]["url"].endswith(keys[-1])
    fake = Mock()
    storage.objects = fake
    fake.client.list_objects_v2.return_value = {"Contents":[{"Key":"artworks/"+k} for k in keys[2:]]}
    assert storage._paths(PUBLIC, "artworks/clip.mp4") == ["artworks/"+k for k in keys]


@pytest.mark.asyncio
async def test_private_fallback_never_queries_public_source() -> None:
    storage = R2ImageStorage(config()).private_photos()
    fake = Mock()
    storage.objects = fake
    fake.exists.return_value = False
    fake.read.return_value = b"sample"
    assert await storage.download_image("a.png") == b"sample"
    fake.read.assert_called_once_with(PRIVATE, "uploads/images/a.png", 10_485_760)
    fake.exists.return_value = True
    assert await storage.download_image("a.png") == b"sample"
    fake.read.assert_called_with(PRIVATE, "private/images/a.png", 10_485_760)


@pytest.mark.asyncio
async def test_regular_removal_archives_then_purges_all_image_sizes() -> None:
    storage = R2ImageStorage(config())
    fake = Mock()
    storage.objects = fake
    objects = {(PUBLIC, "artworks/a.png"):b"photo",(PUBLIC,"artworks/a.png.feed-236.webp"):b"small"}
    fake.exists.side_effect = lambda b,k: (b,k) in objects
    fake.client.list_objects_v2.side_effect = lambda Bucket,Prefix: {
        "Contents":[{"Key":k} for b,k in objects if b==Bucket and k.startswith(Prefix)]}
    fake.client.head_object.return_value = {"ContentType":"image/png"}
    fake.read.side_effect = lambda b,k,limit: objects[(b,k)]
    fake.put.side_effect = lambda b,k,d,m: objects.update({(b,k):d})
    fake.delete.side_effect = lambda b,k: objects.pop((b,k),None)
    fake.purge = AsyncMock()
    await storage.archive_public("a.png")
    assert objects == {(PRIVATE,"retired/artworks/a.png"):b"photo",
                       (PRIVATE,"retired/artworks/a.png.feed-236.webp"):b"small"}
    fake.purge.assert_awaited_with(["artworks/a.png","artworks/a.png.feed-236.webp"])
    await storage.archive_public("a.png")
    assert len(objects)==2


@pytest.mark.asyncio
async def test_owner_preview_uses_legacy_signing_only_before_switch() -> None:
    from src.infrastructure.repositories.exhibition_media import private_submission_media
    old = R2VideoWorkStorage(config("legacy"))
    rows = [dict(storage_path="art.jpg", storage_bucket="works"),
            dict(storage_path="r2-video/old.mp4", storage_bucket=PUBLIC)]
    with patch.object(old, "sign_private_batch", return_value={"art.jpg": "signed"}):
        result = await private_submission_media(old, rows)
        assert result["art.jpg"]["image_url"] == "signed"
        assert "X-Amz-Expires=60" in result["r2-video/old.mp4"]["video_url"]
    assert await private_submission_media(R2ImageStorage(config()), rows) == {}


def test_transfer_checks_video_and_every_required_watermarked_size() -> None:
    from scripts.private_exhibition_media import validate_links
    from src.infrastructure.integrations.exhibition_watermark import PREVIEW_READY_VERSION
    refs = dict(avatars=[], shows=[], works=[], renders=[dict(ready=True, mime="video/mp4",
                object_prefix="x", width=450, render_version=PREVIEW_READY_VERSION)])
    files = {(PRIVATE, "exhibition-media/x/image.webp")}
    with pytest.raises(ValueError, match="watermarked video"):
        validate_links(refs, files)
    files.add((PRIVATE,"exhibition-media/x/video.mp4"))
    files.add((PRIVATE,"exhibition-media/x/previews/236.webp"))
    with pytest.raises(ValueError, match="watermarked thumbnail"):
        validate_links(refs, files)
    files.add((PRIVATE,"exhibition-media/x/previews/474.webp"))
    validate_links(refs, files)


def test_transfer_refuses_missing_durable_moderation_files() -> None:
    from scripts.private_exhibition_media import validate_links
    refs = dict(avatars=[], shows=[], renders=[], works=[
        dict(status="draft", pending_review=True, exhibition=False, bucket="works-review",
             path="x.png", mime="image/png"),
        dict(status="draft", pending_review=True, exhibition=False, bucket=PRIVATE,
             path="r2-video/v.mp4", mime="video/mp4"),
    ])
    files = {("works-review", "x.png"), (PRIVATE, "uploads/r2-video/v.mp4")}
    with pytest.raises(ValueError, match="moderation original"):
        validate_links(refs, files)
    files.add((PRIVATE, "content-review/r2-video/v.mp4"))
    with pytest.raises(ValueError, match="moderation poster"):
        validate_links(refs, files)
    files.add((PRIVATE, "content-review/r2-video/v.mp4.poster.jpg"))
    validate_links(refs, files)
