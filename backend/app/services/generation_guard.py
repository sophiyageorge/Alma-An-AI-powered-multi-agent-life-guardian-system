"""Small, deployment-local protection against unnecessary LLM generation."""
from __future__ import annotations

from dataclasses import dataclass
from threading import Lock
from typing import Callable, Generic, TypeVar

T = TypeVar("T")
_locks: dict[str, Lock] = {}
_locks_guard = Lock()


@dataclass(frozen=True)
class GenerationResult(Generic[T]):
    value: T | None
    status: str  # existing, generating, generated, failed
    attempts: int
    error: Exception | None = None


def _lock_for(key: str) -> Lock:
    with _locks_guard:
        return _locks.setdefault(key, Lock())


def generate_if_needed(
    *, key: str, existing: T | None, is_stale: bool, generator: Callable[[], T], max_attempts: int = 1,
) -> GenerationResult[T]:
    """Return fresh stored data, or run one bounded, deduplicated generation.

    A failed generation deliberately returns the previous persisted value. This
    guard is process-local by design: Alma's current single-process deployment
    does not need queue or cache infrastructure for this protection.
    """
    if existing is not None and not is_stale:
        return GenerationResult(existing, "existing", 0)

    lock = _lock_for(key)
    if not lock.acquire(blocking=False):
        return GenerationResult(existing, "generating", 0)

    try:
        last_error: Exception | None = None
        for attempt in range(1, max(1, max_attempts) + 1):
            try:
                return GenerationResult(generator(), "generated", attempt)
            except Exception as error:  # preserve existing data after an LLM failure
                last_error = error
        return GenerationResult(existing, "failed", max(1, max_attempts), last_error)
    finally:
        lock.release()


def reset_generation_locks() -> None:
    """Test-only helper."""
    with _locks_guard:
        _locks.clear()
