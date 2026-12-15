from unittest.mock import patch

from sqlalchemy import create_engine, text

from src.infrastructure.integrations.exhibition_media_worker import CANDIDATE
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.exhibition_media import delivery_media, exhibition_media_sql


def test_pending_video_is_queued_without_leaking_its_watermarked_copy() -> None:
    with create_engine("sqlite://").connect() as db:
        now = "2026-12-01"
        db.connection.create_function("now", 0, lambda: now)
        for ddl in (
            "create table exhibitions(exhibition_id text,event_at text,logo_path text,event_ends_at text,name text)",
            "create table works(work_id text,status text,storage_path text,mime_type text,owner_user_id text)",
            "create table user_accounts(user_id text,account_status text)",
            "create table exhibition_submissions(submission_id text,exhibition_id text,work_id text,user_id text,status text)",
            "create table full_exhibition_blocks(exhibition_id text,user_id text)",
            "create table exhibition_media(submission_id text,logo_path text,object_prefix text,ready bool,retry_at text,render_version integer, exhibition_name text,cleanup_prefix text)",
        ):
            db.execute(text(ddl))
        db.execute(text("insert into exhibitions values ('event','2026-12-01','banner.webp','2026-12-02','Exhibition 2026')"))
        db.execute(text("insert into user_accounts values ('artist','active')"))
        db.execute(text("insert into works values ('video','published','source.mp4','video/mp4','artist')"))
        db.execute(text("insert into works values ('image','published','source.png','image/png','artist')"))
        db.execute(text("insert into exhibition_submissions values ('v','event','video','artist','pending')"))
        db.execute(text("insert into exhibition_submissions values ('i','event','image','artist','pending')"))
        candidate = db.execute(text(CANDIDATE)).mappings().one()
        assert candidate["submission_id"] == "v"

        selector = text(f"select {exhibition_media_sql(':work_id')}")
        db.execute(text("insert into exhibition_media values ('v','banner.webp','v/marked',true,'2026-12-01',4,'Exhibition 2026',null)"))
        assert db.execute(selector, {"work_id": "video"}).scalar() is None
        assert not db.execute(text(CANDIDATE)).mappings().one()["current_render"]
        db.execute(text("update exhibition_media set render_version=10 where submission_id='v'"))
        assert db.execute(text(CANDIDATE)).mappings().one()["current_render"]
        db.execute(text("update exhibition_media set render_version=12 where submission_id='v'"))
        assert db.execute(text(CANDIDATE)).first() is None

        db.execute(text("update exhibition_submissions set status='approved' where submission_id='v'"))
        assert db.execute(selector, {"work_id": "video"}).scalar() == "v/marked/previews"

        db.execute(text("update exhibition_media set render_version=1 where submission_id='v'"))
        refresh = db.execute(text(CANDIDATE)).mappings().one()
        assert refresh["object_prefix"] == "v/marked" and not refresh["stale"]
        assert db.execute(selector, {"work_id": "video"}).scalar() == "v/marked"
        db.execute(text("update exhibition_media set render_version=10 where submission_id='v'"))
        db.execute(text("update exhibitions set name='Renamed exhibition' where exhibition_id='event'"))
        refresh = db.execute(text(CANDIDATE)).mappings().one()
        assert refresh["name"] == "Renamed exhibition" and not refresh["stale"]
        assert db.execute(selector, {"work_id": "video"}).scalar() == "v/marked"
        db.execute(text("update exhibition_media set exhibition_name='Renamed exhibition',render_version=12 where submission_id='v'"))
        db.execute(text("update exhibition_submissions set status='approved' where submission_id='i'"))
        assert db.execute(selector, {"work_id": "image"}).scalar() == ""
        db.execute(text("insert into exhibition_media values ('i','banner.webp','i/marked',true,'2026-12-01',10,'Renamed exhibition',null)"))
        preview_job = db.execute(text(CANDIDATE)).mappings().one()
        assert preview_job["submission_id"] == "i" and preview_job["current_render"]
        assert db.execute(selector, {"work_id": "image"}).scalar() == "i/marked"
        db.execute(text("update exhibition_media set render_version=9 where submission_id='i'"))
        assert db.execute(selector, {"work_id": "image"}).scalar() == "i/marked/previews"
        assert not db.execute(text(CANDIDATE)).mappings().one()["current_render"]
        db.execute(text("update exhibition_media set render_version=12 where submission_id='i'"))
        assert db.execute(text(CANDIDATE)).first() is None
        assert db.execute(selector, {"work_id": "image"}).scalar() == "i/marked/previews"
        db.execute(text("insert into full_exhibition_blocks select exhibition_id,user_id from exhibition_submissions where submission_id='i'"))
        assert db.execute(selector, {"work_id": "image"}).scalar() is None
        assert db.execute(text(CANDIDATE)).first() is None
        db.execute(text("delete from full_exhibition_blocks"))
        assert db.execute(selector, {"work_id": "image"}).scalar() == "i/marked/previews"

        db.execute(text("insert into exhibitions values ('new-event','2026-12-02','new.webp','2026-12-03','Next exhibition')"))
        db.execute(text("insert into exhibition_submissions values ('new-v','new-event','video','artist','approved')"))
        contextual = text(f"select {exhibition_media_sql(':work_id', ':event')}")
        new_event = {"work_id": "video", "event": "new-event"}
        assert db.execute(contextual, new_event).scalar() is None
        db.execute(text("insert into exhibition_media values ('new-v','new.webp','new-v/marked',true,'2026-12-01',4,'Next exhibition',null)"))
        assert db.execute(contextual, new_event).scalar() is None
        assert db.execute(selector, {"work_id": "video"}).scalar() == "v/marked/previews"
        now = "2026-12-02"
        db.execute(text("update exhibition_media set ready=false where submission_id='new-v'"))
        assert db.execute(contextual, new_event).scalar() == ""
        assert db.execute(selector, {"work_id": "video"}).scalar() == "v/marked/previews"
        db.execute(text("update exhibition_media set ready=true where submission_id='new-v'"))
        assert db.execute(contextual, new_event).scalar() == "new-v/marked"
        assert db.execute(selector, {"work_id": "video"}).scalar() == "new-v/marked"
        now = "2026-12-04"
        assert db.execute(contextual, new_event).scalar() == "new-v/marked"
        db.execute(text("delete from exhibition_media where submission_id='new-v'"))
        db.execute(text("delete from exhibition_submissions where submission_id='new-v'"))

        db.execute(text("update exhibition_submissions set status='rejected' where submission_id='v'"))
        assert db.execute(selector, {"work_id": "video"}).scalar() is None
        db.execute(text("delete from exhibition_submissions where submission_id='i'"))
        cleanups = db.execute(text(CANDIDATE)).mappings().all()
        assert [(item["stale"], item["object_prefix"]) for item in cleanups] == [
            (True, "i/marked"), (True, "v/marked"),
        ]
        db.execute(text("delete from exhibition_media where submission_id='i'"))
        cleanup = db.execute(text(CANDIDATE)).mappings().one()
        assert cleanup["stale"] and cleanup["object_prefix"] == "v/marked"


def test_exhibition_delivery_fails_closed_without_r2_or_authorization() -> None:
    legacy = SupabaseWorkStorage("https://example.com", "", "works")
    activated = R2VideoWorkStorage(Settings(_env_file=None))  # type: ignore[call-arg]
    path = "artist/work.mp4"
    for prefix in ("", None):
        for backend in (legacy, activated):
            assert delivery_media(backend, path, prefix, {"url": "original"}) == {
                "image_url": "data:,", "video_url": None, "media": None,
            }
    assert delivery_media(legacy, path, "__regular__")["video_url"] == legacy.public_url(path)
    assert delivery_media(activated, path, "") == {
        "image_url": "data:,", "video_url": None, "media": None,
    }
    assert delivery_media(legacy, path, "already-rendered")["video_url"] is None


def test_watermarked_delivery_preserves_dimensions_with_only_signed_media_urls() -> None:
    storage = R2VideoWorkStorage(Settings(_env_file=None))  # type: ignore[call-arg]
    original = {
        "url": "https://original.example/art.jpg",
        "width": 842,
        "height": 474,
        "dominantColor": "#85866b",
        "sizes": [{"w": 474, "url": "https://original.example/474.webp"}],
    }
    signed = "https://private.example/exhibition-media/copy/image.webp?signature=test"
    with patch.object(storage, "exhibition_media_url", return_value=signed) as sign:
        delivered = delivery_media(storage, "artist/art.jpg", "copy", original)
    sign.assert_called_once_with("copy/image.webp")
    assert delivered == {
        "image_url": signed,
        "video_url": None,
        "media": {**original, "url": signed, "sizes": []},
    }
    assert original["sizes"]


def test_ready_previews_use_signed_watermarked_files_and_preserve_the_detail_image() -> None:
    storage = R2VideoWorkStorage(Settings(_env_file=None))  # type: ignore[call-arg]
    original = {"url": "original", "width": 385, "height": 210, "dominantColor": "#85866b", "sizes": []}
    with patch.object(storage, "exhibition_media_url", side_effect=lambda key: f"signed:{key}"):
        delivered = delivery_media(storage, "artist/art.jpg", "copy/previews", original)
    assert delivered["image_url"] == "signed:copy/image.webp"
    assert delivered["media"] == {**original, "url": delivered["image_url"], "sizes": [
        {"w": 236, "url": "signed:copy/previews/236.webp"},
        {"w": 385, "url": "signed:copy/previews/474.webp"},
    ]}
