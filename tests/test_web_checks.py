import asyncio
import base64
import io
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import httpx
import pytest
from PIL import Image

from src.app.services.web_checks import WebJob, check_next
from src.infrastructure.integrations import google_vision as vision
from src.infrastructure.integrations import serpapi_lens as lens
from src.infrastructure.config.settings import Settings
from src.infrastructure.repositories.exhibition_repository import SqlAlchemyExhibitionRepository
from src.interface import publication_worker


def test_matches_prefer_full_ignore_lookalikes_and_keep_external_sources_only() -> None:
    artwork = {"url": "https://museum.example/art.jpg"}
    page = {"url": "https://museum.example/art", "fullMatchingImages": [artwork]}
    results = vision.sources({
        "pagesWithMatchingImages": [page, page, {"url": "javascript:alert(0)", "partialMatchingImages": [artwork]}],
        "fullMatchingImages": [artwork, {"url": "https://media.inkfig-hu.com/art.jpg"}],
        "partialMatchingImages": [{"url": "https://gallery.example/art.jpg"}, {"url": "file:///private"}],
        "visuallySimilarImages": [{"url": "https://others.example/lookalike.jpg"}],
    })
    assert [(x.kind, x.url, x.image_url) for x in results] == [
        ("full", page["url"], artwork["url"]), ("partial", "https://gallery.example/art.jpg", None)
    ]
    assert not vision.sources({"visuallySimilarImages": [artwork]})
    assert len(vision.sources({"fullMatchingImages": [{"url": f"https://site.example/{i}"} for i in range(10)]})) == 5


def test_only_clean_pixels_sent_and_api_errors_are_not_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    from json import loads

    data = io.BytesIO()
    exif = Image.Exif()
    exif[270] = "private description"
    Image.new("RGB", (1800, 900)).save(data, "JPEG", exif=exif)
    response: dict[str, list[dict[str, dict[str, str]]]] = {"responses": [{"webDetection": {}}]}

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://vision.googleapis.com/v1/images:annotate"
        item, = loads(request.content)["requests"]
        assert item["features"][0]["type"] == "WEB_DETECTION"
        assert set(item["image"]) == {"content"}
        with Image.open(io.BytesIO(base64.b64decode(item["image"]["content"]))) as image:
            assert image.size == (1600, 800)
            assert not image.getexif()
        return httpx.Response(200, json=response)

    client = httpx.AsyncClient
    monkeypatch.setattr(vision, "_key", lambda: "fixture")
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: client(transport=httpx.MockTransport(handle), **kw))
    assert asyncio.run(vision.detect(data.getvalue())) == []
    response["responses"] = [{"error": {}}]
    with pytest.raises(ValueError):
        asyncio.run(vision.detect(data.getvalue()))


@pytest.mark.parametrize("attempt, status", [(1, "retrying"), (2, "retrying"), (3, "unavailable")])
def test_failure_does_not_approve_or_reject(attempt: int, status: str) -> None:
    store = AsyncMock()
    job = WebJob(uuid4(), "original", attempt)
    store.claim.return_value = job
    read = AsyncMock(return_value=b"data")
    assert asyncio.run(check_next(store, read, AsyncMock(side_effect=TimeoutError()), job.work_id))
    read.assert_awaited_once_with(job.path)
    assert store.finish.await_args.args[1].status == status
    assert store.finish.await_args.args[1].sources == []


def test_no_claim_no_access() -> None:
    store = AsyncMock()
    store.claim.return_value = None
    read, detect = AsyncMock(), AsyncMock()
    assert not asyncio.run(check_next(store, read, detect))
    read.assert_not_called()
    detect.assert_not_called()


def test_disabled_or_video_worker_does_not_start(monkeypatch: pytest.MonkeyPatch) -> None:
    factory = MagicMock()
    monkeypatch.setattr(publication_worker, "get_session_factory", factory)
    for settings in [
        Settings(media_storage_mode="r2", google_web_detection=False, serpapi_web_detection=False),
        Settings(media_storage_mode="r2", google_web_detection=True, media_job_kind="video"),
        Settings(media_storage_mode="r2", serpapi_web_detection=True, media_job_kind="video"),
        Settings(media_storage_mode="legacy", serpapi_web_detection=True),
    ]:
        monkeypatch.setattr(publication_worker, "get_settings", MagicMock(return_value=settings))
        asyncio.run(publication_worker._check_web(uuid4(), None))
    factory.assert_not_called()


def test_queue_opt_in_exhibition_photos_only() -> None:
    session = AsyncMock()
    repo = SqlAlchemyExhibitionRepository(session, MagicMock(), MagicMock())
    asyncio.run(repo._queue_web_check(uuid4()))
    session.execute.assert_not_called()
    repo.web_detection = True
    asyncio.run(repo._queue_web_check(uuid4()))
    query = str(session.execute.await_args.args[0])
    assert "upload_exhibition_id is not null" in query and "mime_type like 'image/%'" in query
    assert "on conflict (work_id) do nothing" in query
    asyncio.run(repo._queue_web_check(uuid4(), reuse_from=uuid4()))
    query = str(session.execute.await_args.args[0])
    assert "c.status in ('matched','clear')" in query and "s.user_id=w.owner_user_id" in query


def test_lens_exact_only(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    calls = []
    caplog.set_level("INFO")

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        assert request.url.host == "serpapi.com"
        if request.method == "POST":
            assert b"clean-jpeg" in request.content and b"private-source" not in request.content
            return httpx.Response(200, json={"image_id": "example-id"})
        assert dict(request.url.params) == dict(api_key="fixture-secret", image_id="example-id",
                                               engine="google_lens", type="exact_matches", hl="en")
        return httpx.Response(200, json={
            "search_metadata": {"status": "Success"},
            "visual_matches": [{"link": "https://unrelated.example"}],
            "exact_matches": [{"link": url} for url in [
                "javascript:void(0)", "https://media.inkfig-hu.com/a", "https://serpapi.com/a",
                "https://gallery.example/a#top", "https://gallery.example/a",
                *[f"https://museum.example/{i}" for i in range(12)],
            ]],
        })

    monkeypatch.setattr(lens, "parameter", lambda name: "fixture-secret")
    monkeypatch.setattr(lens, "clean_jpeg", lambda _: b"clean-jpeg")
    monkeypatch.setattr(httpx, "AsyncHTTPTransport", lambda: httpx.MockTransport(handle))
    results = asyncio.run(lens.detect(b"private-source"))
    assert calls == ["/image", "/search.json"]
    assert "fixture-secret" not in caplog.text
    assert len(results) == 5 and all(x.image_url is None and x.kind == "full" for x in results)
    assert results[0].url == "https://gallery.example/a"
    assert results[1].url == "https://museum.example/0"


def test_lens_empty_vs_failure() -> None:
    assert not lens.sources({"search_metadata": {"status": "Success"}, "exact_matches": []})
    assert not lens.sources({"error": "Google Lens hasn't returned any results."})
    with pytest.raises(ValueError):
        lens.sources({"error": "Insufficient credits"})
    with pytest.raises(ValueError):
        lens.sources({"search_metadata": {"status": "Success"}, "visual_matches": []})
