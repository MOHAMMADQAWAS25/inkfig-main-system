from typing import Protocol

MIN_CONFIDENCE = 50
REVIEW_LABELS = frozenset({
    "Explicit", "Explicit Nudity", "Explicit Sexual Activity", "Sex Toys",
    "Implied Nudity", "Partially Exposed Buttocks", "Partially Exposed Female Breast",
    "Obstructed Intimate Parts", "Kissing on the Lips", "Swimwear or Underwear",
    "Violence", "Alcohol", "Smoking", "Tobacco", "Gambling", "Hate Symbols",
})


class ImageModerator(Protocol):
    async def review_flags(self, data: bytes) -> dict[str, float]:
        """Return enabled category matches with confidence normalized to [0, 1]."""
        ...
