"""Bounded upload work. Do not include storage keys, signed URLs or user data in timings."""
import asyncio
import logging
from collections.abc import Awaitable, Coroutine, Iterator
from contextlib import contextmanager
from time import perf_counter
from typing import Any, TypeVar

_log = logging.getLogger(__name__)
_log.setLevel(logging.INFO)
A = TypeVar("A")
B = TypeVar("B")


@contextmanager
def stage(name: str) -> Iterator[None]:
    start = perf_counter()
    outcome = "error"
    try:
        yield
        outcome = "ok"
    except asyncio.CancelledError:
        outcome = "cancelled"
        raise
    finally:
        _log.info("media_stage=%s elapsed_ms=%.1f outcome=%s", name, (perf_counter() - start) * 1000, outcome)


async def timed(name: str, operation: Awaitable[A]) -> A:
    with stage(name):
        return await operation


async def parallel(
    first: Coroutine[Any, Any, A], second: Coroutine[Any, Any, B], *, writing: bool = False,
) -> tuple[A, B]:
    # Settle both before releasing a claim. Propagate the original domain exception
    # so invalid uploads keep their existing HTTP status and retry policy.
    left, right = asyncio.create_task(first), asyncio.create_task(second)
    joined = asyncio.gather(left, right, return_exceptions=True)
    if writing:
        # Threaded PUTs keep running if their caller is cancelled.
        try:
            await asyncio.shield(joined)
        except asyncio.CancelledError:
            await joined
            raise
    else:
        await joined
    return left.result(), right.result()
