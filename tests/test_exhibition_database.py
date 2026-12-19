"""Opt-in Supabase workflow check. All fixtures and mutations are rolled back."""

import os
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.entities.dto.exhibitions import ExhibitionError, ExhibitionInput
from src.entities.dto.works import CreateWorkUploadRequest
from src.infrastructure.config.settings import get_settings
from src.infrastructure.integrations.supabase_storage import SupabaseWorkStorage
from src.infrastructure.repositories.exhibition_repository import (
    SqlAlchemyExhibitionRepository,
)
from src.infrastructure.repositories.work_repository import SqlAlchemyWorkRepository


class RollbackSession(AsyncSession):
    async def commit(self) -> None:
        # Exercise repository SQL without committing the surrounding transaction.
        await self.flush()


@pytest.mark.asyncio
@pytest.mark.skipif(
    os.environ.get("INKFIG_EXHIBITION_DB_TEST") != "1",
    reason="Opt-in rolled-back database verification",
)
async def test_real_database_exhibition_workflow() -> None:
    settings = get_settings()
    engine = create_async_engine(settings.database_url)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                async with RollbackSession(bind=connection) as session:
                    manager, student, work = uuid4(), uuid4(), uuid4()
                    for user, role in ((manager, "supervisor"), (student, "user")):
                        email = (f"{user.int % 10**8:08d}@students.hebron.edu" if role == "user"
                                 else f"exhibition-test-{user.hex}@hebron.edu")
                        await session.execute(
                            text("""insert into user_accounts(user_id,email,password_hash,is_active,email_verified_at)
                            values(:id,:email,'!unusable-test-password!',true,now())"""),
                            {"id": user, "email": email},
                        )
                        await session.execute(
                            text("""insert into user_profiles(user_id,email,full_name,phone_number,gender,date_of_birth,college)
                            values(:id,:email,'Exhibition transaction test',:phone,'male','2000-01-01','information-technology')"""),
                            {
                                "id": user,
                                "email": email,
                                "phone": str(user.int % 10**10).zfill(10),
                            },
                        )
                        await session.execute(
                            text(
                                "insert into user_roles(user_id,role_code) values(:id,:role) on conflict(user_id) do update set role_code=excluded.role_code"
                            ),
                            {"id": user, "role": role},
                        )
                    type_id = await session.scalar(
                        text(
                            "select type_id from work_types where is_active=true limit 1"
                        )
                    )
                    assert type_id is not None
                    await session.execute(
                        text("""insert into works(work_id,owner_user_id,type_id,title,storage_path,mime_type,file_size,status)
                        values(:work,:user,:type,'Transaction-only art',:path,'image/jpeg',100,'published')"""),
                        {
                            "work": work,
                            "user": student,
                            "type": type_id,
                            "path": f"{student}/{work}.jpg",
                        },
                    )
                    banners = SupabaseWorkStorage(
                        settings.supabase_url,
                        settings.supabase_secret_key,
                        "exhibition-banners",
                    )
                    works = SupabaseWorkStorage(
                        settings.supabase_url,
                        settings.supabase_secret_key,
                        settings.works_bucket,
                    )
                    repository = SqlAlchemyExhibitionRepository(session, banners, works)
                    assert await repository.allowed(manager, "exhibitions.manage")
                    assert await repository.allowed(manager, "exhibitions.remove_work")
                    assert not await repository.allowed(manager, "works.delete_any")
                    assert not await repository.allowed(student, "exhibitions.remove_work")
                    removal_roles = await session.scalars(text("""
                        select role_code from role_permissions
                        where permission_code = 'exhibitions.remove_work'
                    """))
                    assert set(removal_roles) == {"supervisor", "admin", "system_administrator"}
                    assert not await repository.allowed(student, "exhibitions.manage")
                    assert await repository.allowed(student, "exhibitions.participate")
                    now = datetime.now(UTC)
                    exhibition = await repository.save(
                        manager,
                        ExhibitionInput(
                            name="Rollback-only exhibition",
                            description="Never committed",
                            event_at=now + timedelta(days=2),
                            participation_opens_at=now - timedelta(hours=1),
                            participation_closes_at=now + timedelta(days=1),
                        ),
                        None,
                    )
                    exhibition_id = exhibition.exhibition_id
                    assert exhibition.participation_open
                    eligible = await repository.eligible(student, 20, 0)
                    assert exhibition_id in [item.exhibition_id for item in eligible]
                    assert await repository.eligible(
                        student, 20, 0, exhibition_id
                    )
                    assert exhibition.allowed_colleges is None
                    details = ExhibitionInput.model_validate(exhibition.model_dump(exclude={"allowed_colleges"}))
                    restricted = details.model_copy(update={"allowed_colleges": ["medicine", "nursing"]})
                    await repository.save(manager, restricted, exhibition_id)
                    # An older client editing unrelated metadata must not reopen submissions.
                    edited = await repository.save(manager, details, exhibition_id)
                    assert edited.allowed_colleges == ["medicine", "nursing"]
                    assert (await repository.get(exhibition_id)).name == exhibition.name
                    assert await repository.college_mismatch(student, exhibition_id)
                    assert not await repository.eligible(student, 20, 0, exhibition_id)
                    with pytest.raises(ExhibitionError, match="college") as denied_college:
                        await repository.validate_upload(exhibition_id, student)
                    assert denied_college.value.status == 403
                    await session.execute(text("update user_profiles set college='nursing' where user_id=:id"), {"id": student})
                    assert not await repository.college_mismatch(student, exhibition_id)
                    assert await repository.eligible(student, 20, 0, exhibition_id)
                    with pytest.raises(ExhibitionError, match="Verify your university email"):
                        await repository.validate_upload(exhibition_id, student)
                    await session.execute(text("""
                        insert into inkfig_internal.exhibition_participation_verifications
                            (user_id,exhibition_id,email_fingerprint)
                        select user_id,:eid,inkfig_internal.participation_fingerprint(user_id,email,email_verified_at)
                        from user_accounts where user_id=:uid
                    """), {"uid": student, "eid": exhibition_id})
                    await repository.validate_upload(exhibition_id, student)
                    await repository.save(manager, details.model_copy(update={"allowed_colleges": None}), exhibition_id)
                    assert (await repository.get(exhibition_id)).allowed_colleges is None
                    # Same active, verified user and permissions, only the primary address changes.
                    await session.execute(text(
                        "update user_accounts set email=:email where user_id=:id"
                    ), {"email": f"teacher-{student.hex}@hebron.edu", "id": student})
                    assert not await repository.eligible(student, 20, 0, exhibition_id)
                    with pytest.raises(ExhibitionError, match="Only student") as student_denied:
                        await repository.validate_upload(exhibition_id, student)
                    assert student_denied.value.status == 403
                    await session.execute(text(
                        "update user_accounts set email=:email where user_id=:id"
                    ), {"email": f"{student.int % 10**8:08d}@students.hebron.edu", "id": student})
                    historical = await repository.save(
                        manager,
                        ExhibitionInput(
                            name="Rollback-only past exhibition",
                            description="Never committed",
                            event_at=now - timedelta(days=2),
                            participation_opens_at=now - timedelta(days=3),
                            participation_closes_at=now - timedelta(days=2),
                        ),
                        None,
                    )
                    upcoming = await repository.list_exhibitions(50, 0, "upcoming")
                    past = await repository.list_exhibitions(50, 0, "past")
                    assert exhibition_id in [item.exhibition_id for item in upcoming]
                    assert historical.exhibition_id not in [
                        item.exhibition_id for item in upcoming
                    ]
                    assert historical.exhibition_id in [
                        item.exhibition_id for item in past
                    ]
                    assert exhibition_id not in [item.exhibition_id for item in past]
                    work_repository = SqlAlchemyWorkRepository(session, works)

                    async def new_upload() -> UUID:
                        draft_id = uuid4()
                        await work_repository.create_draft(
                            draft_id, student,
                            CreateWorkUploadRequest(
                                type_id=type_id, exhibition_id=exhibition_id, title="Transaction-only art",
                                file_name="art.jpg", mime_type="image/jpeg", file_size=100,
                            ),
                            settings.works_bucket, f"{student}/{draft_id}.jpg",
                        )
                        return draft_id

                    with pytest.raises(ExhibitionError, match="Start a new upload"):
                        await repository.stage_upload_submission(exhibition_id, student, work)
                    work = await new_upload()
                    assert await work_repository.publish(work, student)
                    assert await work_repository.publish(work, student)
                    assert await work_repository.list_published(student, 10, None, None, work_id=work) == []
                    hidden = (await repository.submissions(exhibition_id, student, "mine", 20, 0))[0]
                    private = await work_repository.list_published(
                        student, 1, None, None, exhibition_id=exhibition_id,
                        submission_id=hidden.submission_id, submission_owner=student,
                    )
                    assert [item.work_id for item in private] == [work]
                    assert await work_repository.list_published(
                        manager, 1, None, None, exhibition_id=exhibition_id,
                        submission_id=hidden.submission_id, submission_owner=manager,
                    ) == []
                    assert await work_repository.list_feed_cards(student, 10, None, None, None, ordered_ids=[work]) == []
                    assert not await work_repository.set_save(work, student, True)
                    assert (
                        await repository.submissions(
                            exhibition_id, None, "public", 20, 0
                        )
                        == []
                    )
                    mine = await repository.submissions(
                        exhibition_id, student, "mine", 20, 0
                    )
                    assert len(mine) == 1 and mine[0].status == "pending"
                    assert (
                        len(
                            await repository.submissions(
                                exhibition_id, student, "mine", 20, 0, "pending"
                            )
                        )
                        == 1
                    )
                    assert (
                        await repository.submissions(
                            exhibition_id, student, "mine", 20, 0, "approved"
                        )
                        == []
                    )
                    submission = mine[0].submission_id
                    async with session.begin_nested() as duplicate_test:
                        await check_duplicate_matches(
                            session, repository, student, manager, work, type_id,
                            exhibition_id, historical.exhibition_id,
                        )
                        await duplicate_test.rollback()
                    rejection_test = await session.begin_nested()
                    await repository.review(
                        exhibition_id,
                        submission,
                        manager,
                        "rejected",
                        "Please follow the theme.",
                        allow_resubmission=False,
                    )
                    rejected = await repository.submissions(
                        exhibition_id, student, "mine", 20, 0
                    )
                    assert rejected[0].allow_resubmission is False
                    assert rejected[0].rejection_reason == "Please follow the theme."
                    async with session.begin_nested() as after_start:
                        await session.execute(
                            text("update exhibitions set event_at=now()-interval '1 second', "
                                 "participation_closes_at=now()-interval '2 seconds' where exhibition_id=:id"),
                            {"id": exhibition_id},
                        )
                        assert await work_repository.list_published(None, 10, None, None, work_id=work) == []
                        assert await repository.submissions(exhibition_id, None, "public", 20, 0) == []
                        await after_start.rollback()
                    with pytest.raises(ExhibitionError, match="already been reviewed"):
                        await repository.review(exhibition_id, submission, manager, "approved", None)
                    decisions = await repository.submissions(exhibition_id, manager, "history", 20, 0)
                    assert decisions[0].action == "submission_rejected" and decisions[0].rejection_reason == "Please follow the theme."
                    await rejection_test.rollback()
                    await repository.review(
                        exhibition_id, submission, manager, "approved", None
                    )
                    assert (
                        len(
                            await repository.submissions(
                                exhibition_id, None, "public", 20, 0
                            )
                        )
                        == 0
                    )
                    await repository.block(
                        exhibition_id, student, manager, "Exhibition rule violation"
                    )
                    assert (
                        await repository.eligible(student, 20, 0, exhibition_id)
                        == []
                    )
                    assert (
                        await repository.submissions(
                            exhibition_id, None, "public", 20, 0
                        )
                        == []
                    )
                    with pytest.raises(ExhibitionError, match="blocked"):
                        await repository.validate_upload(exhibition_id, student)
                    assert len(await repository.blocks(exhibition_id, 20, 0)) == 1
                    reviews = await repository.submissions(exhibition_id, manager, "manage", 20, 0)
                    assert any(r.user_id == student and r.blocked_in_exhibition for r in reviews)
                    await repository.block(exhibition_id, student, manager, None)
                    reviews = await repository.submissions(exhibition_id, manager, "manage", 20, 0)
                    assert any(r.user_id == student and r.blocked_in_exhibition is False for r in reviews)
                    assert (
                        len(
                            await repository.submissions(
                                exhibition_id, None, "public", 20, 0
                            )
                        )
                        == 0
                    )
                    with pytest.raises(ExhibitionError, match="not found"):
                        await repository.withdraw(
                            exhibition_id, submission, manager, "Foreign owner"
                        )
                    with pytest.raises(ExhibitionError, match=r"^A deletion reason of 3 to 255 characters is required for approved works\.$"):
                        await repository.withdraw(
                            exhibition_id, submission, student, None
                        )
                    with pytest.raises(ExhibitionError) as protected:
                        await work_repository.owned_storage_path(work, student)
                    assert protected.value.status == 409
                    assert await session.scalar(text("select status from works where work_id=:id"), {"id":work}) == "published"
                    await repository.withdraw(
                        exhibition_id, submission, student, "Replace this entry"
                    )
                    pending_deletion = await repository.submissions(
                        exhibition_id, student, "mine", 20, 0
                    )
                    assert pending_deletion[0].status == "approved"
                    assert pending_deletion[0].withdrawal_status == "pending"
                    with pytest.raises(ExhibitionError, match="already pending"):
                        await repository.withdraw(
                            exhibition_id, submission, student, "Duplicate request"
                        )
                    await repository.review_withdrawal(
                        exhibition_id,
                        submission,
                        manager,
                        "rejected",
                        "Please keep it displayed",
                    )
                    denied = await repository.submissions(
                        exhibition_id, student, "mine", 20, 0
                    )
                    assert (
                        denied[0].withdrawal_review_reason == "Please keep it displayed"
                    )
                    await repository.withdraw(
                        exhibition_id, submission, student, "A new reason"
                    )
                    await repository.review_withdrawal(
                        exhibition_id, submission, manager, "approved", None
                    )
                    history = await repository.submissions(exhibition_id, student, "mine", 20, 0)
                    assert [(item.submission_id, item.status, item.withdrawal_reason) for item in history] == [
                        (submission, "deleted", "A new reason")
                    ]
                    assert await repository.submissions(exhibition_id, manager, "manage", 20, 0) == []
                    decisions = await repository.submissions(exhibition_id, manager, "history", 20, 0)
                    assert [r.action for r in decisions] == ["withdrawal_approved", "withdrawal_rejected", "submission_approved"]
                    assert decisions[1].withdrawal_review_reason == "Please keep it displayed"
                    assert decisions[0].withdrawal_reason == "A new reason"
                    assert len({r.history_id for r in decisions}) == 3
                    assert await repository.review_counts(exhibition_id) == {"pending": 0, "withdrawals": 0, "history": 3}
                    assert await repository.submissions(exhibition_id, manager, "mine", 20, 0) == []
                    assert await repository.submissions(exhibition_id, None, "public", 20, 0) == []
                    assert (
                        await session.scalar(
                            text("select count(*) from works where work_id=:work"),
                            {"work": work},
                        )
                        == 1
                    )
                    assert (
                        await session.scalar(
                            text(
                                "select count(*) from exhibition_withdrawal_audits where exhibition_id=:id"
                            ),
                            {"id": exhibition_id},
                        )
                        == 2
                    )
                    # Removal keeps the private original for history and never converts it to a regular post.
                    with pytest.raises(ExhibitionError) as archived:
                        await work_repository.owned_storage_path(work, student)
                    assert archived.value.status == 409
                    work = await new_upload()
                    assert await work_repository.publish(work, student)
                    # now() is shared by all submissions in this transaction.
                    entries = await repository.submissions(exhibition_id, student, "mine", 20, 0)
                    temporary = next(item for item in entries if item.work_id == work)
                    assert temporary.status == "pending"
                    assert history[0].submission_id == submission
                    await repository.withdraw(
                        exhibition_id, temporary.submission_id, student, None
                    )
                    for viewer_id, scope in ((student, "my_history"), (manager, "history")):
                        withdrawn = await repository.submissions(exhibition_id, viewer_id, scope, 20, 0, "withdrawn")
                        assert [(x.work_id, x.action) for x in withdrawn] == [(work, "withdrawn")]
                    with pytest.raises(ExhibitionError) as locked:
                        await repository.review(exhibition_id, temporary.submission_id, manager, "approved", None)
                    assert locked.value.status == 409
                    assert (
                        await repository.submissions(
                            exhibition_id, student, "mine", 20, 0
                        )
                        == history
                    )
                    work = await new_upload()
                    assert await work_repository.publish(work, student)
                    entries = await repository.submissions(exhibition_id, student, "mine", 20, 0)
                    submission = next(item.submission_id for item in entries if item.work_id == work)
                    await repository.review(
                        exhibition_id, submission, manager, "approved", None
                    )
                    for _ in range(9):
                        extra = await new_upload()
                        assert await work_repository.publish(extra, student)
                    # One approved and nine pending entries must still allow a fresh draft.
                    assert await repository.eligible(student, 20, 0, exhibition_id)
                    assert await session.scalar(
                        text("select inkfig_internal.submission_denial(:uid,:eid,null)"),
                        {"uid": student, "eid": exhibition_id},
                    ) is None
                    eleventh = await new_upload()
                    assert await work_repository.publish(eleventh, student)
                    assert await repository.eligible(student, 20, 0, exhibition_id)
                    assert await session.scalar(text("""
                        select count(*) from exhibition_submissions
                        where exhibition_id=:eid and user_id=:uid and status in ('approved','pending')
                    """), {"uid": student, "eid": exhibition_id}) == 11
                    with pytest.raises(ExhibitionError, match="already been reviewed"):
                        await repository.review(exhibition_id, submission, manager, "rejected", "Theme mismatch", allow_resubmission=False)
                    await repository.remove_work(exhibition_id, work, manager, "Exhibition rules")
                    with pytest.raises(ExhibitionError, match="Only approved"):
                        await repository.remove_work(exhibition_id, work, manager, "Repeated")
                    removed_rows = await repository.submissions(exhibition_id, manager, "history", 20, 0, "work_removed")
                    assert len(removed_rows) == 1 and removed_rows[0].removal_reason == "Exhibition rules"
                    assert await repository.eligible(student, 20, 0, exhibition_id)
                    assert await work_repository.publish(eleventh, student)
                    with pytest.raises(ExhibitionError, match="already been reviewed"):
                        await repository.review(exhibition_id, submission, manager, "approved", None)
                    assert (
                        len(
                            await repository.submissions(
                                exhibition_id, student, "mine", 20, 0, "pending"
                            )
                        )
                        == 10
                    )
                    remaining = await repository.submissions(
                        exhibition_id, student, "mine", 20, 0, "pending"
                    )
                    await repository.review(
                        exhibition_id,
                        remaining[0].submission_id,
                        manager,
                        "approved",
                        None,
                    )
                    assert (
                        await repository.submissions(
                            exhibition_id, None, "public", 20, 0
                        )
                        == []
                    )
                    await session.execute(
                        text(
                            "update exhibitions set event_at=now()-interval '1 second',participation_closes_at=now()-interval '2 seconds' where exhibition_id=:id"
                        ),
                        {"id": exhibition_id},
                    )
                    visible = await repository.submissions(
                        exhibition_id, None, "public", 20, 0
                    )
                    assert len(visible) == 1 and visible[0].withdrawal_reason is None
                    public_id = visible[0].work_id
                    assert [item.work_id for item in await work_repository.list_published(
                        None, 10, None, None, work_id=public_id,
                    )] == [public_id]
                    await repository.withdraw(
                        exhibition_id,
                        remaining[0].submission_id,
                        student,
                        "Private withdrawal reason",
                    )
                    assert await work_repository.list_published(None, 10, None, None, work_id=public_id)
                    requests = await repository.submissions(exhibition_id, manager, "withdrawals", 20, 0)
                    assert [r.work_id for r in requests] == [public_id]
                    assert (await repository.review_counts(exhibition_id))["withdrawals"] == 1
                    visible = await repository.submissions(
                        exhibition_id, None, "public", 20, 0
                    )
                    assert (
                        len(visible) == 1
                        and visible[0].withdrawal_reason is None
                        and visible[0].withdrawal_status is None
                    )
                    await repository.block(
                        exhibition_id, student, manager, "Public visibility check"
                    )
                    assert (
                        await repository.submissions(
                            exhibition_id, None, "public", 20, 0
                        )
                        == []
                    )
                    await repository.block(exhibition_id, student, manager, None)
                    assert (
                        len(
                            await repository.submissions(
                                exhibition_id, None, "public", 20, 0
                            )
                        )
                        == 1
                    )
                    await session.execute(
                        text(
                            "update exhibitions set participation_closes_at=now()-interval '1 minute' where exhibition_id=:id"
                        ),
                        {"id": exhibition_id},
                    )
                    with pytest.raises(ExhibitionError, match="not open"):
                        await repository.validate_upload(exhibition_id, student)
                    assert (
                        await repository.eligible(student, 20, 0, exhibition_id)
                        == []
                    )
                    # Closing freezes rankings, expires pending entries exactly once,
                    # and still permits the existing approved withdrawal below.
                    await session.execute(text("""
                        update exhibitions set event_ends_at=now()-interval '0.1 seconds'
                        where exhibition_id=:id
                    """), {"id":exhibition_id})
                    for decision, reason, choice in (("approved", None, None), ("rejected", "Too late", False)):
                        with pytest.raises(ExhibitionError) as late:
                            await repository.review(exhibition_id, remaining[1].submission_id, manager,
                                                    decision, reason, allow_resubmission=choice)
                        assert late.value.status == 409
                    for participant, view in ((student,"my_history"), (manager,"history")):
                        expired_rows = await repository.submissions(exhibition_id,participant,view,20,0,"expired")
                        assert len(expired_rows) == 9
                        assert {x.submission_id for x in expired_rows} == {x.submission_id for x in remaining[1:]}
                    assert (await repository.review_counts(exhibition_id))["pending"] == 0
                    assert (await repository.review_counts(exhibition_id))["withdrawals"] == 1
                    await repository.review_withdrawal(
                        exhibition_id, remaining[0].submission_id, manager, "approved", None,
                    )
                    assert await work_repository.list_published(None, 10, None, None, work_id=public_id) == []
                    archive = await repository.submissions(exhibition_id, student, "mine", 50, 0)
                    removed = next(item for item in archive if item.work_id == public_id)
                    assert removed.status == "deleted" and removed.artwork_available and removed.image_url
                    assert await work_repository.list_published(student, 1, None, None, exhibition_id=exhibition_id,
                        submission_id=removed.submission_id, submission_owner=student)
                    async with session.begin_nested() as legacy:
                        await session.execute(text("delete from exhibition_submissions where submission_id=:id"),
                                              {"id":removed.submission_id})
                        assert await work_repository.list_published(student, 1, None, None, exhibition_id=exhibition_id,
                            submission_id=removed.submission_id, submission_owner=student)
                        assert not await work_repository.list_published(manager, 1, None, None, exhibition_id=exhibition_id,
                            submission_id=removed.submission_id, submission_owner=manager)
                        await session.execute(text("delete from works where work_id=:id"), {"id":public_id})
                        snapshot = await repository.submissions(exhibition_id, manager, "history", 50, 0)
                        entry = next(row for row in snapshot if row.work_id == public_id)
                        assert entry.title == removed.title and not entry.artwork_available
                        await legacy.rollback()
                    # No banner is assigned to this rollback-only fixture, so
                    # deletion exercises cascades without touching real storage.
                    await repository.block(exhibition_id, student, manager, "Deletion cascade check")
                    await repository.delete(exhibition_id)
                    for table in ("exhibitions", "exhibition_submissions", "exhibition_blocks", "exhibition_withdrawal_audits"):
                        assert await session.scalar(
                            text(f"select count(*) from {table} where exhibition_id=:id"),
                            {"id": exhibition_id},
                        ) == 0
                    assert await session.scalar(text("select count(*) from works where work_id=:id"), {"id": work}) == 1
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


async def check_duplicate_matches(
    session: AsyncSession, repository: SqlAlchemyExhibitionRepository,
    student: UUID, manager: UUID, work: UUID, type_id: UUID,
    current: UUID, past: UUID,
) -> None:
    async def embed(key: UUID, x: int, y: int, model: str = "duplicate-test") -> None:
        vector = "[" + ",".join(map(str, [x, y] + [0] * 1022)) + "]"
        await session.execute(text("""
            insert into work_embeddings(work_id, embedding, model_name)
            values (:id, cast(:vector as extensions.vector), :model)
        """), {"id": key, "vector": vector, "model": model})

    async def earlier(
        event: UUID, x: int, y: int, model: str = "duplicate-test", *, status: str = "approved",
    ) -> UUID:
        key = uuid4()
        await session.execute(text("""
            insert into works(work_id,owner_user_id,type_id,title,storage_path,mime_type,file_size,status)
            values(:id,:user,:type,'Earlier art',:path,'image/jpeg',100,'published')
        """), {"id": key, "user": student, "type": type_id, "path": f"{student}/{key}.jpg"})
        await embed(key, x, y, model)
        await session.execute(text("""
            insert into exhibition_submissions(exhibition_id, work_id, user_id, created_at, status)
            values (:event, :id, :user, now() - interval '4 days', :status)
        """), {"event": event, "id": key, "user": student, "status": status})
        return key

    await embed(work, 1, 0)
    await earlier(current, 1, 0, "other-model")
    await earlier(current, 1, 1)
    await earlier(current, 1, 0, status="pending")
    assert (await repository.submissions(current, manager, "manage", 1, 0))[0].possible_duplicate is None
    boundary = await earlier(current, 4, 3)
    match = (await repository.submissions(current, manager, "manage", 1, 0))[0].possible_duplicate
    assert match and match.work_id == boundary and match.similarity == pytest.approx(0.80)
    strongest = await earlier(past, 1, 0, status="pending")
    for status in ("approved", "rejected", "approved"):
        await session.execute(text("""
            update exhibition_submissions set status=:status, rejection_reason=:reason
            where work_id=:id
        """), {"id": strongest, "status": status, "reason": "Off topic" if status == "rejected" else None})
        match = (await repository.submissions(current, manager, "manage", 1, 0))[0].possible_duplicate
        assert match and match.work_id == (boundary if status == "rejected" else strongest)
        if status == "approved":
            assert match.exhibition_id == past
            assert match.exhibition_name == "Rollback-only past exhibition"
    mine = await repository.submissions(current, student, "mine", 1, 0)
    assert "possible_duplicate" not in mine[0].model_dump()
    await session.execute(text("delete from exhibition_submissions where work_id=:id"), {"id": strongest})
    match = (await repository.submissions(current, manager, "manage", 1, 0))[0].possible_duplicate
    assert match and match.work_id == boundary
