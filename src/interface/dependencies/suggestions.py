from collections import OrderedDict
from time import monotonic

from fastapi import HTTPException, Request
from src.infrastructure.config.settings import get_settings

from src.app.services.suggestions import Suggestions
from src.infrastructure.repositories.suggestions import SqlSuggestions


async def get_suggestions() -> Suggestions:
    return Suggestions(SqlSuggestions(), get_settings().jwt_secret)


# Process-local burst protection, bounded across warm Lambda and EC2 workers.
_buckets: OrderedDict[str, tuple[float, float]] = OrderedDict()


async def limit_suggestions(request: Request) -> None:
    source = request.client.host if request.client else "unknown"
    now = monotonic()
    last, credits = _buckets.pop(source, (now, 40.0))
    credits = min(40.0, credits + (now - last) * 8)
    _buckets[source] = (now, max(0.0, credits - 1) if credits >= 1 else credits)
    if len(_buckets) > 4096:
        _buckets.popitem(last=False)
    if credits < 1:
        raise HTTPException(429, "Please pause briefly before requesting more suggestions.",
                            headers={"Retry-After": "1"})
