from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from src.app.services.suggestions import Suggestions, normalize_phrase
from src.entities.repositories.suggestions import Suggestion
from src.entities.dto.works import WorkSearchFeedResponse
from src.interface.dependencies.authentication import get_optional_user
from src.interface.dependencies.suggestions import get_suggestions
from src.interface.dependencies.works import get_work_service
from src.main import create_app


@pytest.mark.asyncio
async def test_lookup_normalization_scope_limit_and_typo_fallback() -> None:
    assert normalize_phrase("  أَزْهَــار  ") == "ازهار"
    store = AsyncMock()
    service = Suggestions(store)
    for bad in ("A", "@name", "foo%", "test_email", "X"*61):
        assert not await service.lookup(bad, None, None, None)
    store.find.assert_not_called()
    viewer, owner = uuid4(), uuid4()
    store.find.return_value = []
    await service.lookup("  FL  ", viewer, "oil", owner)
    store.find.assert_awaited_once_with("fl", viewer, "oil", owner, False)
    store.find.side_effect = [[], [Suggestion(phrase="Flower", trending=False, score=.3)]*10]
    assert len(await service.lookup("flowr", viewer, "oil", owner)) == 8
    store.find.assert_awaited_with("flowr", viewer, "oil", owner, True)


def test_suggestions_private_scoped_and_independent_of_voyage() -> None:
    app = create_app()
    service = AsyncMock()
    viewer, owner, group = uuid4(), uuid4(), uuid4()
    app.dependency_overrides[get_optional_user] = lambda: viewer
    app.dependency_overrides[get_suggestions] = lambda: service
    service.lookup.return_value = [Suggestion(phrase="Moon", trending=False, score=.4)]
    client = TestClient(app)
    path = "/api/v1/works/suggestions"
    assert client.get(path+"?query=x").status_code == 422
    result = client.get(path+f"?query=mo&owner_user_id={owner}&group_id={group}")
    assert result.json() == [{"phrase":"Moon", "score":.4, "trending":False}]
    assert result.headers["cache-control"] == "private, no-store"
    service.lookup.assert_awaited_once_with("mo", viewer, f"group:{group}", owner)
    service.lookup.side_effect = TimeoutError()
    assert client.get(path+"?query=moon").status_code == 503
    receipt = uuid4()
    assert client.post(path+f"/engagement?receipt={receipt}").status_code == 200
    service.engage.assert_awaited_once_with(receipt)


def test_semantic_search_excludes_pagination_and_private_scopes_from_stats() -> None:
    app = create_app()
    service, works = AsyncMock(), AsyncMock()
    works.search.return_value = WorkSearchFeedResponse(items=[])
    app.dependency_overrides[get_optional_user] = lambda: None
    app.dependency_overrides[get_suggestions] = lambda: service
    app.dependency_overrides[get_work_service] = lambda: works
    client = TestClient(app)
    path = "/api/v1/works/search?query=moon"
    for suffix in ("&cursor=20","&type_code=oil",f"&owner_user_id={uuid4()}"):
        assert client.get(path+suffix).status_code == 200
    service.record.assert_not_called()
    assert client.get(path).status_code == 200
    service.record.assert_not_called()  # guests never affect the catalog
    viewer = uuid4()
    app.dependency_overrides[get_optional_user] = lambda: viewer
    assert client.get(path).status_code == 200
    service.record.assert_awaited_once()
    assert service.record.await_args.args[3] == viewer
    assert service.record.await_args.args[2] is False

    service.record.reset_mock()
    for query in ("m", "mo", "\u0645"):
        response = client.get("/api/v1/works/search", params={"query": query})
        assert response.status_code == 200
        assert response.json()["search_receipt"] is None
        works.search.assert_awaited_with(query, viewer, 20, None, 0, None)
    service.record.assert_not_called()
    assert client.get("/api/v1/works/search", params={"query": " "}).status_code == 422


@pytest.mark.parametrize("phrase", [
    "name@example.com", "0591234567", "www.example.com", "https://inkfig-hu.com",
    "phone 12345", "رقم ٠٥٩١٢٣٤٥٦٧", "a b c d e f g", "x"*41,
    "my name is Jane", "contact me here", "اسمي شخص", "name at host dot com",
    "sex", "ســـكْس", "إباحية", "foo\u200bbar", "FUCK", "moon\ncat",
])
def test_reject_private_and_offensive_queries(phrase: str) -> None:
    from src.app.services.search_safety import safe_phrase
    assert not safe_phrase(phrase)


@pytest.mark.asyncio
async def test_discovery_signals_and_failure_isolation() -> None:
    store, actor, work = AsyncMock(), uuid4(), uuid4()
    service = Suggestions(store, "unit-test")
    for phrase in (" Moon   With A BLACK Cat ", "moon with a black cat"):
        await service.record(phrase, uuid4(), True, actor, [work])
    first, second = (call.args[0] for call in store.record.await_args_list)
    assert first.key == second.key == "moon with a black cat"
    assert first.voter == second.voter != first.replay
    assert "vocabulary" not in first.model_dump()
    await service.record("moon", uuid4(), True, None, [work])
    await service.record("test@example.com", uuid4(), True, actor, [work])
    assert store.record.await_count == 2
    store.record.side_effect = TimeoutError
    await service.record("القمر مع قطة", uuid4(), True, actor, [work])
    assert store.record.await_count == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(("artist", "qualifies"), [(None, True), (False, False), (True, True)])
async def test_profile_names_require_a_public_artist_but_ordinary_text_is_open(
    artist: bool | None, qualifies: bool,
) -> None:
    from src.infrastructure.repositories.suggestions import _qualify

    db = AsyncMock()
    # Matching profile visibility, duplicate vote, then remaining quota.
    db.scalar.side_effect = [artist, None, 1]
    params: dict[str, object] = {"key": "sample phrase"}
    assert await _qualify(db, params, 1, 10) is qualifies
    if qualifies:
        assert params["artist_only"] is bool(artist)
    else:
        db.execute.assert_not_called()
        assert db.scalar.await_count == 1


def test_suggestion_management_follows_current_grant() -> None:
    from src.interface.dependencies.authentication import AuthenticatedPrincipal, get_optional_principal
    app = create_app()
    service = AsyncMock()
    service.catalog.return_value = []
    service.manage.return_value = True
    app.dependency_overrides[get_suggestions] = lambda: service
    client = TestClient(app)
    path = "/api/v1/works/suggestions/manage"
    for role, granted, expected in (
        ("", False, 401), ("user", False, 403), ("admin", False, 403),
        ("system_administrator", False, 403), ("custom_" + "a"*32, True, 200),
        ("user", True, 200), ("user", False, 403),
    ):
        grants = frozenset({"suggestions.manage"} if granted else set())
        principal = AuthenticatedPrincipal(uuid4(), role, grants) if role else None
        app.dependency_overrides[get_optional_principal] = lambda: principal
        assert client.get(path).status_code == expected
        assert client.post(path,json={"phrase":"blue sky","action":"hide"}).status_code == expected
    assert service.manage.await_count == 2
