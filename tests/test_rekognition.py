from io import BytesIO
from unittest.mock import Mock, patch

import pytest
from PIL import Image

from src.entities.moderation import REVIEW_LABELS
from src.infrastructure.integrations.rekognition import RekognitionModerator, _image_bytes, review_flags


@pytest.mark.parametrize("category", sorted(REVIEW_LABELS))
def test_inclusive_boundary_and_parent(category: str) -> None:
    assert not review_flags({"ModerationLabels": [{"Name": category, "Confidence": 49.999}]})
    assert review_flags({"ModerationLabels": [{"Name": category, "Confidence": 50}]}) == {
        f"rekognition:{category}": 0.5,
    }
    assert review_flags({"ModerationLabels": [
        {"Name": "Child", "ParentName": category, "Confidence": 73},
        {"Name": "Child", "ParentName": category, "Confidence": 51},
    ]}) == {"rekognition:Child": 0.73}


def test_no_matches_and_excluded_label() -> None:
    assert not review_flags({"ModerationLabels": []})
    assert not review_flags({"ModerationLabels": [
        {"Name": "Bare Back", "ParentName": "Non-Explicit Nudity", "Confidence": 99},
    ]})


@pytest.mark.parametrize("bad", [None, {}, [{"Name": "Explicit", "Confidence": float("nan")}], [{}]])
def test_unusable_result_is_not_allow(bad: object) -> None:
    with pytest.raises((ValueError, KeyError)):
        review_flags({"ModerationLabels": bad})


def sample(fmt: str, size: tuple[int, int]) -> bytes:
    output = BytesIO()
    Image.new("RGB", size, "white").save(output, format=fmt)
    return output.getvalue()


@pytest.mark.parametrize("fmt", ["WEBP", "GIF", "JPEG", "PNG"])
def test_frame_and_photo_formats(fmt: str) -> None:
    data = sample(fmt, (256, 48))
    with Image.open(BytesIO(_image_bytes(data))) as im:
        assert im.format == "JPEG" and im.size == (256, 80)


@pytest.mark.asyncio
async def test_rekognition_request_and_outage() -> None:
    data = sample("JPEG", (200, 300))
    client = Mock()
    client.detect_moderation_labels.return_value = {"ModerationLabels": [
        {"Name": "Explicit", "Confidence": 50.0},
    ]}
    with patch("src.infrastructure.integrations.rekognition._client", return_value=client):
        adapter = RekognitionModerator()
        assert await adapter.review_flags(data) == {"rekognition:Explicit": 0.5}
        client.detect_moderation_labels.assert_called_once_with(Image={"Bytes": data}, MinConfidence=50)
        client.detect_moderation_labels.side_effect = TimeoutError
        with pytest.raises(TimeoutError):
            await adapter.review_flags(data)
