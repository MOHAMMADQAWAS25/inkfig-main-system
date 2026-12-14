import asyncio
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from src.app.services.exhibition_service import ExhibitionService
from src.entities.dto.exhibitions import ExhibitionError
from src.entities.repositories.exhibitions import ExhibitionRepository


@pytest.mark.parametrize(("scope", "status"), [
    ("current", "withdrawal_pending"), ("my_history", "submission_rejected"),
])
def test_personal_lists_use_authenticated_owner(scope: str, status: str) -> None:
    repo = AsyncMock(spec=ExhibitionRepository)
    service = ExhibitionService(repo, Mock(), Mock())
    owner, event = uuid4(), uuid4()
    repo.allowed.return_value = True
    repo.submissions.return_value = []
    repo.participant_counts.return_value = {"current": 2, "history": 3}
    first = asyncio.run(service.submissions(owner, event, scope, 20, 0, status))
    repo.allowed.assert_awaited_once_with(owner, "exhibitions.participate")
    repo.submissions.assert_awaited_once_with(event, owner, scope, 21, 0, status)
    assert first.counts == {"current": 2, "history": 3}
    later = asyncio.run(service.submissions(owner, event, scope, 20, 20, status))
    assert later.counts is None
    repo.participant_counts.assert_awaited_once_with(event, owner)
    repo.review_counts.assert_not_awaited()


@pytest.mark.parametrize("scope", ["current", "my_history"])
def test_participant_lists_require_permission(scope: str) -> None:
    repo = AsyncMock(spec=ExhibitionRepository)
    service = ExhibitionService(repo, Mock(), Mock())
    repo.allowed.return_value = False
    for actor in (None, uuid4()):
        with pytest.raises(ExhibitionError):
            asyncio.run(service.submissions(actor, uuid4(), scope, 20, 0))
    repo.submissions.assert_not_awaited()
    repo.participant_counts.assert_not_awaited()


@pytest.mark.parametrize(("scope", "status"), [
    ("current", "rejected"), ("my_history", "pending"), ("other", None),
])
def test_rejects_wrong_list_or_filter(scope: str, status: str | None) -> None:
    repo = AsyncMock(spec=ExhibitionRepository)
    service = ExhibitionService(repo, Mock(), Mock())
    repo.allowed.return_value = True
    with pytest.raises(ExhibitionError):
        asyncio.run(service.submissions(uuid4(), uuid4(), scope, 20, 0, status))
    repo.submissions.assert_not_awaited()
