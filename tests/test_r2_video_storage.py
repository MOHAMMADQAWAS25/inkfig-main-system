from io import BytesIO
from unittest.mock import Mock, patch

import pytest
from PIL import Image

from src.entities.work_video_rules import R2_PUBLISHED_BUCKET, poster_path
from src.infrastructure.config.settings import Settings
from src.infrastructure.integrations.r2_video_storage import R2VideoWorkStorage, STAGING_BUCKET


@pytest.mark.asyncio
async def test_r2_routes_staged_uploads_and_published_media_without_changing_legacy_links() -> None:
    storage = R2VideoWorkStorage(Settings(
        supabase_url="https://storage.example.test", r2_media_base_url="https://media.example.test",
    ))
    path = "r2-video/artist/clip.mp4"
    thumbnail = poster_path(path)
    image = BytesIO()
    Image.new("RGB", (120, 80)).save(image, "JPEG")
    jpeg = image.getvalue()
    video = b"validated video bytes"
    client = Mock()
    client.generate_presigned_url.return_value = "https://staging.example.test/signed"
    client.get_object.side_effect = [
        {"ContentLength": len(video), "Body": BytesIO(video)},
        {"ContentLength": len(jpeg), "Body": BytesIO(jpeg)},
    ]

    with patch.object(storage, "_client", return_value=client):
        await storage.create_video_upload(path, "video/mp4", len(video))
        client.generate_presigned_url.assert_called_once_with(
            "put_object",
            Params={"Bucket": STAGING_BUCKET, "Key": f"uploads/{path}",
                    "ContentType": "video/mp4", "ContentLength": len(video)},
            ExpiresIn=300,
        )
        validated = await storage.download_image(path)
        media = await storage.publish_video_media(path, validated, "video/mp4")
        await storage.delete_object(path)

    assert media.url == f"https://media.example.test/{thumbnail}"
    assert media.width == 120 and media.height == 80
    assert storage.work_video_url(path) == f"https://media.example.test/{path}"
    assert storage.work_video_url("artist/legacy.mp4") == (
        "https://storage.example.test/storage/v1/object/public/works/artist/legacy.mp4"
    )
    assert storage.work_image_url("artist/image.jpg").endswith("/works/artist/image.jpg")
    puts = [call.kwargs for call in client.put_object.call_args_list]
    assert sorted((put["Bucket"], put["Key"]) for put in puts) == sorted([
        (R2_PUBLISHED_BUCKET, thumbnail), (R2_PUBLISHED_BUCKET, path),
    ])
    assert next(put["Body"] for put in puts if put["Key"] == path) == video
    assert client.delete_object.call_count == 4


@pytest.mark.asyncio
async def test_moderator_previews_and_publishes_only_the_frozen_r2_copy() -> None:
    storage = R2VideoWorkStorage(Settings(
        supabase_url="https://storage.example.test", r2_media_base_url="https://media.example.test",
    ))
    path = "r2-video/artist/held.mp4"
    thumbnail = poster_path(path)
    image = BytesIO()
    Image.new("RGB", (120, 80)).save(image, "JPEG")
    jpeg = image.getvalue()
    video = b"screened video"
    client = Mock()
    client.get_object.side_effect = [
        {"ContentLength": len(jpeg), "Body": BytesIO(jpeg)},
        {"ContentLength": len(jpeg), "Body": BytesIO(jpeg)},
    ]
    client.generate_presigned_url.return_value = "https://private.example.test/reviewed"

    with patch.object(storage, "_client", return_value=client):
        await storage.stage_review_video(path, video, "video/mp4")
        assert client.copy_object.call_count == 0
        assert client.put_object.call_count == 2
        assert {call.kwargs["Bucket"] for call in client.put_object.call_args_list} == {STAGING_BUCKET}
        assert {call.kwargs["Key"] for call in client.put_object.call_args_list} == {
            f"content-review/{path}", f"content-review/{thumbnail}",
        }
        assert await storage.review_preview(path) == "https://private.example.test/reviewed"
        assert client.generate_presigned_url.call_args.kwargs["Params"] == {
            "Bucket": STAGING_BUCKET, "Key": f"content-review/{path}",
        }
        published = await storage.publish_review_video(path, "video/mp4")
        await storage.delete_review_video(path)

    assert published.url == f"https://media.example.test/{thumbnail}"
    assert [(call.kwargs["Bucket"], call.kwargs["CopySource"]["Key"])
            for call in client.copy_object.call_args_list] == [
        (R2_PUBLISHED_BUCKET, f"content-review/{path}"), (R2_PUBLISHED_BUCKET, f"content-review/{thumbnail}"),
    ]
    assert all(call.kwargs["Bucket"] == STAGING_BUCKET for call in client.delete_object.call_args_list)
