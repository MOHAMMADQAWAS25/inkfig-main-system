from dataclasses import dataclass
from math import fsum, hypot, isfinite


@dataclass(frozen=True)
class TagPrototype:
    key: str
    name_en: str
    name_ar: str
    embedding: list[float]


@dataclass(frozen=True)
class VideoTag:
    key: str
    name_en: str
    name_ar: str
    similarity_score: float
    tag_share: float


def unit_vector(embedding: list[float]) -> list[float]:
    norm = hypot(*embedding)
    if not isfinite(norm) or norm == 0:
        raise ValueError("Invalid embedding vector.")
    return [value / norm for value in embedding]


def score_video_tags(
    embedding: list[float], catalog: list[TagPrototype],
) -> list[VideoTag]:
    vector = unit_vector(embedding)
    matches = []
    for tag in catalog:
        similarity = min(1.0, fsum(
            a * b for a, b in zip(vector, unit_vector(tag.embedding), strict=True)
        ))
        if similarity >= 0.30:
            matches.append((tag, similarity))
    top = sorted(matches, key=lambda match: (-match[1], match[0].key))[:5]
    total = fsum(score for _, score in top)
    return [
        VideoTag(tag.key, tag.name_en, tag.name_ar, score, 0.5 / len(top) + 0.5 * score / total)
        for tag, score in top
    ]
