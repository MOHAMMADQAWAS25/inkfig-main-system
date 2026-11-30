from sqlalchemy import create_engine, text

from src.infrastructure.integrations.exhibition_media_worker import CANDIDATE
from src.infrastructure.repositories.exhibition_media import exhibition_media_sql


def test_pending_video_is_queued_without_leaking_its_watermarked_copy() -> None:
    with create_engine("sqlite://").connect() as db:
        db.connection.create_function("now", 0, lambda: "2026-12-01")
        for ddl in (
            "create table exhibitions(exhibition_id text,event_at text,banner_path text)",
            "create table works(work_id text,status text,storage_path text,mime_type text)",
            "create table exhibition_submissions(submission_id text,exhibition_id text,work_id text,user_id text,status text)",
            "create table exhibition_blocks(exhibition_id text,user_id text)",
            "create table exhibition_media(submission_id text,banner_path text,object_prefix text,ready bool,retry_at text)",
        ):
            db.execute(text(ddl))
        db.execute(text("insert into exhibitions values ('event','2026-12-01','banner.webp')"))
        db.execute(text("insert into works values ('video','published','source.mp4','video/mp4')"))
        db.execute(text("insert into works values ('image','published','source.png','image/png')"))
        db.execute(text("insert into exhibition_submissions values ('v','event','video','artist','pending')"))
        db.execute(text("insert into exhibition_submissions values ('i','event','image','artist','pending')"))
        candidate = db.execute(text(CANDIDATE)).mappings().one()
        assert candidate["submission_id"] == "v"

        selector = text(f"select {exhibition_media_sql(':work_id')}")
        db.execute(text("insert into exhibition_media values ('v','banner.webp','v/marked',true,'2026-12-01')"))
        assert db.execute(selector, {"work_id": "video"}).scalar() is None
        assert db.execute(text(CANDIDATE)).first() is None

        db.execute(text("update exhibition_submissions set status='approved'"))
        assert db.execute(selector, {"work_id": "video"}).scalar() == "v/marked"
        assert db.execute(selector, {"work_id": "image"}).scalar() == ""

        db.execute(text("update exhibition_submissions set status='rejected' where submission_id='v'"))
        assert db.execute(selector, {"work_id": "video"}).scalar() is None
        db.execute(text("delete from exhibition_submissions where submission_id='i'"))
        cleanup = db.execute(text(CANDIDATE)).mappings().one()
        assert cleanup["stale"] and cleanup["object_prefix"] == "v/marked"
