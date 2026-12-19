from datetime import UTC, datetime, timedelta
from typing import cast
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.app.services.exhibition_service import ExhibitionService
from src.entities.dto.exhibitions import (
    Exhibition,
    ExhibitionCreateInput,
    ExhibitionError,
    ExhibitionInput,
    ReviewInput,
    WithdrawalReviewInput,
)
from src.entities.repositories.exhibitions import ExhibitionRepository
from src.entities.repositories.works import WorkMediaProcessor, WorkStorage


def service() -> tuple[ExhibitionService, AsyncMock]:
    repository = AsyncMock()
    return ExhibitionService(
        cast(ExhibitionRepository, repository),
        cast(WorkStorage, AsyncMock()),
        cast(WorkMediaProcessor, AsyncMock()),
    ), repository


def data() -> ExhibitionInput:
    now = datetime.now(UTC)
    return ExhibitionInput(
        name="Spring art",
        description="Student artworks",
        event_at=now + timedelta(days=4),
        participation_opens_at=now,
        participation_closes_at=now + timedelta(days=3),
    )


@pytest.mark.parametrize("choices", [[], ["unknown"], ["medicine", "medicine"], [None], "medicine"])
def test_restricting_colleges_requires_distinct_valid_choices(choices: object) -> None:
    with pytest.raises(ValidationError):
        ExhibitionInput.model_validate({**data().model_dump(), "allowed_colleges": choices})


@pytest.mark.asyncio
async def test_mismatch_explains_only_an_empty_targeted_eligibility_result() -> None:
    app, repo = service()
    repo.allowed.return_value = True
    repo.eligible.return_value = []
    repo.college_mismatch.return_value = True
    actor, exhibition = uuid4(), uuid4()
    assert not (await app.eligible(actor, 20, 0)).college_mismatch
    repo.college_mismatch.assert_not_awaited()
    assert (await app.eligible(actor, 20, 0, exhibition)).college_mismatch
    repo.college_mismatch.assert_awaited_once_with(actor, exhibition)


def test_exhibition_dates_and_blank_fields_are_rejected() -> None:
    for changes in (
        {"name": "   "},
        {"description": "  "},
        {"participation_closes_at": data().event_at + timedelta(days=1)},
        {"participation_opens_at": data().event_at},
        {"event_at": datetime.now(UTC).replace(tzinfo=None)},
    ):
        with pytest.raises(ValidationError):
            ExhibitionInput(**{**data().model_dump(), **changes})


def test_rejection_requires_a_real_reason() -> None:
    for reason in (None, "", "    "):
        with pytest.raises(ValidationError):
            ReviewInput(status="rejected", allow_resubmission=False, reason=reason)
    assert (
        ReviewInput(status="rejected", allow_resubmission=False, reason="  Does not fit the theme  ").reason
        == "Does not fit the theme"
    )
    assert ReviewInput(status="approved").reason is None


@pytest.mark.asyncio
async def test_withdrawal_requires_owner_permission_and_review_requires_manager() -> (
    None
):
    app, repo = service()
    actor, exhibition, submission = uuid4(), uuid4(), uuid4()
    repo.allowed.return_value = False
    with pytest.raises(ExhibitionError):
        await app.withdraw(actor, exhibition, submission, "My reason")
    with pytest.raises(ExhibitionError):
        await app.review_withdrawal(
            actor, exhibition, submission, ReviewInput(status="approved")
        )
    repo.withdraw.assert_not_awaited()
    repo.review_withdrawal.assert_not_awaited()
    repo.allowed.return_value = True
    await app.withdraw(actor, exhibition, submission, "My reason")
    repo.withdraw.assert_awaited_once_with(exhibition, submission, actor, "My reason")
    await app.review_withdrawal(
        actor, exhibition, submission, WithdrawalReviewInput(status="rejected", reason="Keep it")
    )
    repo.review_withdrawal.assert_awaited_once_with(
        exhibition, submission, actor, "rejected", "Keep it"
    )


@pytest.mark.asyncio
async def test_exhibition_sections_preserve_their_own_pagination_scope() -> None:
    app, repo = service()
    item = Exhibition(
        **data().model_dump(),
        exhibition_id=uuid4(),
        creator_user_id=uuid4(),
        created_at=datetime.now(UTC),
    )
    repo.list_exhibitions.return_value = [item, item]
    page = await app.list(1, 20, "past")
    repo.list_exhibitions.assert_awaited_once_with(2, 20, "past")
    assert page.items == [item] and page.next_cursor == 21


@pytest.mark.asyncio
async def test_unauthenticated_or_unprivileged_users_cannot_create() -> None:
    app, repo = service()
    repo.allowed.return_value = False
    for actor, status in ((None, 401), (uuid4(), 403)):
        with pytest.raises(ExhibitionError) as caught:
            await app.save(actor, data())
        assert caught.value.status == status
    repo.save.assert_not_awaited()


@pytest.mark.asyncio
async def test_administrators_may_edit_exhibitions_created_by_someone_else() -> None:
    app, repo = service()
    actor, exhibition = uuid4(), uuid4()
    repo.allowed.return_value = True
    await app.save(actor, data(), exhibition)
    repo.allowed.assert_awaited_once_with(actor, "exhibitions.organize")
    assert repo.save.await_args is not None
    assert repo.save.await_args.args[2] == exhibition


@pytest.mark.asyncio
async def test_manager_submission_scope_does_not_leak_to_unprivileged_users() -> None:
    app, repo = service()
    repo.allowed.return_value = False
    with pytest.raises(ExhibitionError) as caught:
        await app.submissions(uuid4(), uuid4(), "manage", 20, 0)
    assert caught.value.status == 403
    repo.submissions.assert_not_awaited()


@pytest.mark.asyncio
async def test_public_submission_scope_is_available_to_guests() -> None:
    app, repo = service()
    repo.submissions.return_value = []
    exhibition = uuid4()
    page = await app.submissions(None, exhibition, "public", 20, 0)
    assert page.items == []
    repo.allowed.assert_not_awaited()
    repo.submissions.assert_awaited_once_with(exhibition, None, "public", 21, 0, None)


@pytest.mark.asyncio
async def test_eligible_requires_current_participation_permission_and_paginates() -> (
    None
):
    app, repo = service()
    repo.allowed.return_value = True
    actor, exhibition = uuid4(), uuid4()
    repo.eligible.return_value = []
    page = await app.eligible(actor, 20, 40, exhibition)
    assert page.items == []
    repo.allowed.assert_awaited_once_with(actor, "exhibitions.participate")
    repo.eligible.assert_awaited_once_with(actor, 21, 40, exhibition)


@pytest.mark.asyncio
async def test_guests_cannot_list_eligible_exhibitions_or_private_status_sections() -> (
    None
):
    app, repo = service()
    with pytest.raises(ExhibitionError) as caught:
        await app.eligible(None, 20, 0)
    assert caught.value.status == 401
    with pytest.raises(ExhibitionError):
        await app.submissions(None, uuid4(), "mine", 20, 0, "pending")
    repo.eligible.assert_not_awaited()
    repo.submissions.assert_not_awaited()


@pytest.mark.asyncio
async def test_private_status_sections_keep_owner_scope_and_independent_cursor() -> (
    None
):
    app, repo = service()
    repo.allowed.return_value = True
    repo.submissions.return_value = []
    actor, exhibition = uuid4(), uuid4()
    await app.submissions(actor, exhibition, "mine", 20, 40, "approved")
    repo.submissions.assert_awaited_once_with(
        exhibition, actor, "mine", 21, 40, "approved"
    )


def test_published_work_assignment_endpoint_is_removed() -> None:
    from fastapi.testclient import TestClient

    from src.main import create_app

    response = TestClient(create_app()).post(
        f"/api/v1/exhibitions/{uuid4()}/submissions", json={"work_id": str(uuid4())},
    )
    assert response.status_code == 405


@pytest.mark.asyncio
async def test_banner_path_cannot_cross_exhibitions() -> None:
    app, repo = service()
    repo.allowed.return_value = True
    with pytest.raises(ExhibitionError) as caught:
        await app.complete_banner(uuid4(), uuid4(), f"{uuid4()}/image.jpg")
    assert caught.value.status == 422
    repo.banner.assert_not_awaited()


@pytest.mark.asyncio
async def test_manager_cannot_block_their_own_account() -> None:
    app, repo = service()
    repo.allowed.return_value = True
    actor = uuid4()
    with pytest.raises(ExhibitionError) as caught:
        await app.block(actor, uuid4(), actor, "Reason")
    assert caught.value.status == 409
    repo.block.assert_not_awaited()

def test_new_exhibition_requires_logo_path() -> None:
    with pytest.raises(ValidationError, match="logo_object_path"):
        ExhibitionCreateInput.model_validate(data().model_dump())


@pytest.mark.asyncio
async def test_create_exhibition_checks_logo_owner_and_validates_before_saving() -> None:
    app, repo = service()
    user, other_user, exhibition_id = uuid4(), uuid4(), uuid4()
    repo.allowed.return_value = True
    logo = f"{exhibition_id}/logo/{user}.png"
    request = ExhibitionCreateInput(**data().model_dump(), logo_object_path=logo)
    media = cast(AsyncMock, app.media)

    with pytest.raises(ExhibitionError, match="Invalid exhibition logo upload"):
        await app.create(other_user, request)
    media.validate_exhibition_logo.assert_not_awaited()
    repo.save.assert_not_awaited()

    media.validate_exhibition_logo.side_effect = ExhibitionError(422, "Invalid image")
    with pytest.raises(ExhibitionError, match="Invalid image"):
        await app.create(user, request)
    repo.save.assert_not_awaited()

    media.validate_exhibition_logo.side_effect = None
    await app.create(user, request)
    repo.save.assert_awaited_once_with(user, request, None, new_id=exhibition_id, logo_path=logo)

    repo.save.reset_mock()
    edit = data()
    await app.save(user, edit, exhibition_id)
    repo.save.assert_awaited_once_with(user, edit, exhibition_id)


@pytest.mark.asyncio
async def test_cross_exhibition_blocks_require_both_current_grants() -> None:
    app, repo = service()
    actor, target = uuid4(), uuid4()
    grants = {"exhibitions.manage", "users.status.manage"}
    repo.allowed.side_effect = lambda user, code: user == actor and code in grants
    repo.participation_blocks.return_value = []
    await app.participation_blocks(actor, target, 10, 0)
    repo.participation_blocks.assert_awaited_once_with(actor, target, 11, 0)
    for code in tuple(grants):
        grants.remove(code)
        with pytest.raises(ExhibitionError) as caught:
            await app.participation_blocks(actor, target, 10, 0)
        assert caught.value.status == 403
        grants.add(code)
    repo.participation_blocks.assert_awaited_once()


@pytest.mark.asyncio
async def test_supervisor_can_review_but_cannot_modify_exhibitions() -> None:
    app, repo = service()
    repo.allowed.side_effect = lambda actor, permission: permission == "exhibitions.manage"
    actor, exhibition, submission = uuid4(), uuid4(), uuid4()
    request = ExhibitionCreateInput(
        **data().model_dump(), logo_object_path=f"{exhibition}/logo/{actor}.png"
    )

    for operation in (
        lambda: app.create(actor, request),
        lambda: app.save(actor, data(), exhibition),
        lambda: app.delete(actor, exhibition),
        lambda: app.complete_banner(actor, exhibition, f"{exhibition}/banner.png"),
    ):
        with pytest.raises(ExhibitionError) as caught:
            await operation()
        assert caught.value.status == 403
    repo.save.assert_not_awaited()
    repo.delete.assert_not_awaited()
    repo.banner.assert_not_awaited()

    await app.review(actor, exhibition, submission, ReviewInput(status="approved"))
    repo.review.assert_awaited_once_with(exhibition, submission, actor, "approved", None, delete_media=False, allow_resubmission=None)

def test_exhibition_limits_preserve_reading_existing_long_content() -> None:
    values = data().model_dump()
    for field, maximum in (("name", 80), ("description", 1000)):
        ExhibitionInput.model_validate({**values, field: "a" * maximum})
        for invalid in ("ab", " a ", "a" * (maximum + 1)):
            with pytest.raises(ValidationError):
                ExhibitionInput.model_validate({**values, field: invalid})

    legacy = {**values, "name": "a" * 120, "description": "a" * 2000}
    assert Exhibition.model_validate({
        **legacy, "exhibition_id": uuid4(), "creator_user_id": uuid4(),
        "created_at": datetime.now(UTC),
    }).description == legacy["description"]
    for reason in ("ab", " a ", "x" * 256):
        with pytest.raises(ValidationError):
            ReviewInput(status="rejected", allow_resubmission=False, reason=reason)
    assert ReviewInput(status="rejected", allow_resubmission=False, reason="abc").reason == "abc"
    assert ReviewInput(status="approved", reason="a").reason == "a"
