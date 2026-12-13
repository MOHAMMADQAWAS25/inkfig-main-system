from dataclasses import replace
from typing import Literal
from uuid import UUID, uuid4

import pytest

from src.app.services.photo_content_screening import PhotoContentScreening
from src.app.services.work_service import WorkService
from src.entities.dto.content_review import CONTENT_REVIEW_BUCKET
from src.entities.dto.media import ImageMedia
from src.entities.dto.works import WorkUploadState
from tests.test_work_service import FakeWorkRepository, FakeWorkStorage


class Moderator:
    async def review_flags(self, data: bytes) -> dict[str, float]:
        assert data == b"original"
        return {"rekognition:Swimwear or Underwear": 1.0}


class ScreeningProvider:
    model_name = "test-content-review"

    async def embed_image_bytes(self, data: bytes) -> list[float]:
        assert data == b"original"
        return [1.0, 0.0]


class StagingStorage(FakeWorkStorage):
    async def download_image(self, path: str) -> bytes:
        return b"original"


class ScreeningRepository(FakeWorkRepository):
    def __init__(self, exhibition: UUID | None = None) -> None:
        self.upload = WorkUploadState("owner/photo.jpg", bucket=CONTENT_REVIEW_BUCKET if exhibition is None else "works",
                                      exhibition_id=exhibition, mime_type="image/jpeg")
        self.scans = 0

    async def upload_state(self, work_id: UUID, owner_id: UUID) -> WorkUploadState | None:
        return self.upload

    async def claim_photo(self, work_id: UUID, stage: Literal["publish", "index"]) -> UUID | None:
        return uuid4()

    async def release_photo(self, work_id: UUID, stage: Literal["publish", "index"], token: UUID) -> None:
        pass

    async def finish_screened_photo(
        self, work_id: UUID, owner_id: UUID, token: UUID, media: ImageMedia | None, bucket: str,
        embedding: list[float], model_name: str, flags: dict[str, float],
    ) -> Literal["published", "pending_review"] | None:
        self.scans += 1
        assert flags == {"rekognition:Swimwear or Underwear": 1.0}
        assert embedding == [1.0, 0.0]
        assert model_name == ScreeningProvider.model_name
        if self.upload.exhibition_id is None:
            assert bucket == CONTENT_REVIEW_BUCKET
            self.upload = replace(self.upload, content_pending=True)
            return "pending_review"
        assert bucket == "works"
        self.upload = replace(self.upload, published=True)
        return "published"


@pytest.mark.asyncio
@pytest.mark.parametrize("exhibition", [False, True])
async def test_public_hold_is_idempotent_and_exhibition_uses_existing_submission(exhibition: bool) -> None:
    repository = ScreeningRepository(uuid4() if exhibition else None)
    public_storage, private_storage = StagingStorage(), StagingStorage()
    service = WorkService(repository, public_storage, "works",
                          photo_screening=PhotoContentScreening(ScreeningProvider(), Moderator()), review_storage=private_storage)
    work_id, owner_id = uuid4(), uuid4()
    expected = None if exhibition else "pending_review"
    assert await service.publish(work_id, owner_id) == expected
    assert await service.publish(work_id, owner_id) == expected
    assert repository.scans == 1
    assert not hasattr(public_storage, "promoted_path")
    assert private_storage.deleted_path is None
