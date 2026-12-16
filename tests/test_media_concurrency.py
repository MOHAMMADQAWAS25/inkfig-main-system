import asyncio
from threading import Barrier
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from src.app.services.photo_content_screening import PhotoContentScreening
from src.app.services.media_processing import parallel
from src.app.services.work_service import WorkService
from src.entities.dto.media import RenderedImage, VideoPoster
from src.entities.dto.video_screening import VideoReviewMatch, VideoScreeningCheckpoint
from src.entities.dto.works import WorkUploadState
from src.entities.exceptions.works import StorageUploadError, WorkImageTooSmallError
from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, poster_path
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage
from src.infrastructure.integrations.work_media import ImageDecoder
from tests.test_photo_content_screening import ScreeningRepository, StagingStorage


@pytest.mark.asyncio
async def test_photo_analysis_overlaps_render_and_private_writes_wait_for_screening() -> None:
    repo = ScreeningRepository(uuid4())
    public, private, processor = AsyncMock(), AsyncMock(), AsyncMock()
    private.download_image.return_value = b"original"
    provider, moderator = AsyncMock(), AsyncMock()
    provider.model_name = "test-content-review"
    analysis = asyncio.Barrier(3)
    storage = asyncio.Barrier(2)
    completed: list[str] = []

    async def embed(data: bytes) -> list[float]:
        await analysis.wait()
        completed.append("embedding")
        return [1.0, 0.0]

    async def review(data: bytes) -> dict[str, float]:
        await analysis.wait()
        completed.append("review")
        return {"rekognition:Swimwear or Underwear": 1.0}

    async def resize(data: bytes) -> RenderedImage:
        await analysis.wait()
        completed.append("render")
        return RenderedImage(400, 500, "#ffffff", [])

    async def write(*args: object) -> None:
        assert len(completed) == 3
        assert repo.scans == 0
        await storage.wait()

    provider.embed_image_bytes.side_effect = embed
    moderator.review_flags.side_effect = review
    processor.render.side_effect = resize
    processor.store_rendered.side_effect = write
    private.upload_original.side_effect = write
    service = WorkService(repo, public, "works", review_storage=private, private_exhibitions=True,
                          private_processor=processor, photo_screening=PhotoContentScreening(provider, moderator))
    await asyncio.wait_for(service.publish(uuid4(), uuid4()), 3)
    assert repo.scans == 1
    assert not public.mock_calls
    private.upload_original.assert_awaited_once_with(repo.upload.path, b"original", "image/jpeg")
    processor.store_rendered.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["moderation", "render", "flagged"])
async def test_public_photo_has_no_public_writes_before_clearance(failure: str) -> None:
    repo = ScreeningRepository()
    public, private = AsyncMock(), StagingStorage()
    provider, moderator, processor = AsyncMock(), AsyncMock(), AsyncMock()
    provider.model_name = "test-content-review"
    provider.embed_image_bytes.return_value = [1.0, 0.0]
    moderator.review_flags.return_value = {"rekognition:Swimwear or Underwear": 1.0}
    if failure == "moderation":
        moderator.review_flags.side_effect = RuntimeError()
    if failure == "render":
        processor.render.side_effect = WorkImageTooSmallError()
    service = WorkService(repo, public, "works", review_storage=private, media_processor=processor,
                          photo_screening=PhotoContentScreening(provider, moderator))
    if failure == "flagged":
        assert await service.publish(uuid4(), uuid4()) == "pending_review"
        assert repo.scans == 1
    else:
        with pytest.raises(StorageUploadError if failure == "moderation" else WorkImageTooSmallError):
            await service.publish(uuid4(), uuid4())
        assert repo.scans == 0
    processor.store_rendered.assert_not_called()
    public.upload_original.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("scope", ["public", "review", "exhibition"])
async def test_video_prepares_poster_during_screening_and_routes_once(scope: str) -> None:
    repo, storage, staged, review = AsyncMock(), AsyncMock(), AsyncMock(), AsyncMock()
    provider, screening = AsyncMock(), AsyncMock()
    provider.model_name = "test"
    path = "r2-video/u/v.mp4"
    exhibition = uuid4() if scope == "exhibition" else None
    repo.upload_state.return_value = WorkUploadState(path, exhibition_id=exhibition)
    repo.claim_video.return_value = uuid4()
    repo.video_screening_checkpoint.return_value = None
    storage.download_image.return_value = b"validated"
    ready = asyncio.Barrier(2)
    poster = VideoPoster(b"poster", 250, 300, "#ffffff")
    match = VideoReviewMatch(0, 0.98, "test") if scope != "public" else None

    async def scan(data: bytes, mime: str) -> tuple[VideoScreeningCheckpoint, list[object]]:
        await ready.wait()
        staged.publish_video_media.assert_not_called()
        return VideoScreeningCheckpoint([0.9], match, 2500), []

    async def prepare(key: str) -> VideoPoster:
        await ready.wait()
        return poster

    screening.scan.side_effect = scan
    staged.prepare_poster.side_effect = prepare
    service = WorkService(repo, storage, "works", embedding_provider=provider, video_processor=Mock(),
                          poster_processor=AsyncMock(), staged_videos=staged, review_videos=review,
                          video_screening=screening, private_exhibitions=True)
    result = await asyncio.wait_for(service.publish(uuid4(), uuid4()), 3)
    assert result == ("pending_review" if scope == "review" else None)
    repo.save_video_screening.assert_awaited_once()
    staged.prepare_poster.assert_awaited_once_with(path)
    routes = {"public": staged.publish_video_media, "exhibition": staged.store_exhibition_video,
              "review": review.stage_review_video}
    routes[scope].assert_awaited_once_with(path, b"validated", "video/mp4", poster)
    assert sum(route.await_count for route in routes.values()) == 1
    assert repo.publish_video.await_count == int(scope != "review")


@pytest.mark.asyncio
async def test_r2_uploads_poster_and_video_together_without_rereading_staging() -> None:
    storage = R2VideoWorkStorage(Settings(r2_media_base_url="https://media.example.test"))
    client = Mock()
    writes = Barrier(2, timeout=3)
    client.put_object.side_effect = lambda **kwargs: writes.wait()
    path = "r2-video/u/clip.mp4"
    with patch.object(storage, "_client", return_value=client):
        await storage.publish_video_media(path, b"video", "video/mp4", VideoPoster(b"jpeg", 400, 300, "#ffffff"))
    client.get_object.assert_not_called()
    assert {(call.kwargs["Bucket"], call.kwargs["Key"], call.kwargs["Body"])
            for call in client.put_object.call_args_list} == {
                (R2_PUBLISHED_BUCKET, path, b"video"), (R2_PUBLISHED_BUCKET, poster_path(path), b"jpeg"),
            }


@pytest.mark.asyncio
async def test_public_pair_failure_removes_outputs_only_after_both_writes_finish() -> None:
    storage = R2VideoWorkStorage(Settings(r2_media_base_url="https://media.example.test"))
    client = Mock()
    path = "r2-video/u/clip.mp4"
    events: list[str] = []
    writes = Barrier(2, timeout=3)

    def put(**kwargs: object) -> None:
        writes.wait()
        if kwargs["Key"] == path:
            raise StorageUploadError()
        events.append("poster")

    client.put_object.side_effect = put
    client.delete_object.side_effect = lambda **kwargs: events.append("cleanup")
    with patch.object(storage, "_client", return_value=client), patch.object(storage, "purge_video_paths") as purge:
        with pytest.raises(StorageUploadError):
            await storage.publish_video_media(path, b"clip", "video/mp4", VideoPoster(b"jpeg", 400, 300, "#ffffff"))
        purge.assert_awaited_once_with([poster_path(path), path])
    assert events == ["poster", "cleanup", "cleanup"]
    assert {(c.kwargs["Bucket"], c.kwargs["Key"]) for c in client.delete_object.call_args_list} == {
        (R2_PUBLISHED_BUCKET, path), (R2_PUBLISHED_BUCKET, poster_path(path)),
    }


@pytest.mark.asyncio
async def test_cancellation_waits_for_outstanding_puts() -> None:
    entered, release = asyncio.Event(), asyncio.Event()
    finished: list[bool] = []

    async def write() -> None:
        entered.set()
        await release.wait()
        finished.append(True)

    job = asyncio.create_task(parallel(write(), write(), writing=True))
    await asyncio.wait_for(entered.wait(), timeout=2)
    job.cancel()
    await asyncio.sleep(0)
    assert not job.done()
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await job
    assert len(finished) == 2


@pytest.mark.asyncio
async def test_video_retry_after_poster_failure_uses_saved_screening() -> None:
    repo, storage, staged, screening = AsyncMock(), AsyncMock(), AsyncMock(), AsyncMock()
    work, owner = uuid4(), uuid4()
    path = "r2-video/u/retry.mp4"
    repo.upload_state.return_value = WorkUploadState(path)
    repo.claim_video.return_value = uuid4()
    saved = VideoScreeningCheckpoint([0.8], None, 1500)
    repo.video_screening_checkpoint.side_effect = [None, saved]
    storage.download_image.return_value = b"validated"
    screening.scan.return_value = saved, []
    staged.prepare_poster.side_effect = [StorageUploadError(), VideoPoster(b"jpeg", 250, 300, "#ffffff")]
    service = WorkService(repo, storage, "works", embedding_provider=Mock(model_name="test"),
                          video_processor=Mock(), poster_processor=AsyncMock(), staged_videos=staged,
                          video_screening=screening)
    with pytest.raises(StorageUploadError):
        await service.publish(work, owner)
    staged.publish_video_media.assert_not_called()
    repo.save_video_screening.assert_awaited_once()
    assert await service.publish(work, owner) is None
    staged.publish_video_media.assert_awaited_once()
    screening.scan.assert_awaited_once()


@pytest.mark.asyncio
async def test_decoder_never_overlaps_large_pil_operations() -> None:
    from time import sleep

    decoder = ImageDecoder()
    start = Barrier(3, timeout=3)
    active = peak = 0

    def decode() -> None:
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        sleep(0.01)
        active -= 1

    def run() -> None:
        start.wait()
        decoder.run(decode)

    await asyncio.gather(*(asyncio.to_thread(run) for _ in range(3)))
    assert peak == 1
