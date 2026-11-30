import pytest

from src.app.services.video_tag_scoring import TagPrototype, score_video_tags, unit_vector


def test_video_tags_cap_and_normalize_shares() -> None:
    catalog = [
        TagPrototype(str(i), str(i), str(i), [strength, 1 - strength])
        for i, strength in enumerate([0.8, 0.9, 0.4, 0.7, 0.6, 1.0, 0.1])
    ]
    tags = score_video_tags([1, 0], catalog)

    assert [tag.key for tag in tags] == ["5", "1", "0", "3", "4"]
    assert sum(tag.tag_share for tag in tags) == pytest.approx(1)
    assert tags[0].tag_share > tags[-1].tag_share
    assert score_video_tags([0, 1], [TagPrototype("x", "X", "X", [1, 0])]) == []


def test_invalid_video_vector() -> None:
    with pytest.raises(ValueError, match="Invalid embedding"):
        unit_vector([0, 0])
