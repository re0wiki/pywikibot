"""Opt-in, task-local maintenance diagnostics, independent of log levels."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Callable, Iterator


@dataclass
class Batch:
    """Only the caller knows whether its generator covered the full scope."""

    events: list[tuple[str, ...]] = field(default_factory=list)
    completed: bool = False
    partial: bool = False
    review: Callable[[str, str], None] | None = None


_current: ContextVar[Batch | None] = ContextVar('maintenance', default=None)


@contextmanager
def capture(*, review=None) -> Iterator[Batch]:
    """Isolate one invocation; nested or subsequent calls do not share data."""
    batch = Batch(review=review)
    token = _current.set(batch)
    try:
        yield batch
    finally:
        _current.reset(token)


def active() -> bool:
    """Whether to perform optional, potentially expensive diagnostics."""
    return _current.get() is not None


def review(title: str, text: str) -> None:
    """Check the result in place, without retaining page text."""
    batch = _current.get()
    if batch is not None and batch.review is not None:
        batch.review(title, text)


def issue(kind: str, *details: str) -> None:
    """Record a decision, not a raw exception, response or log message."""
    batch = _current.get()
    if batch is not None:
        batch.events.append((kind, *details))


def incomplete() -> None:
    """A missing batch invalidates the run even if iteration continues."""
    batch = _current.get()
    if batch is not None:
        batch.partial = True
        batch.completed = False


def complete() -> None:
    """Signal full processing, even if individual items were refused."""
    batch = _current.get()
    if batch is not None:
        batch.completed = not batch.partial
