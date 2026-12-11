"""One bounded opt-in pass. Host callbacks own authority and atomic publication."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from .model_reasoner import ModelUnavailable


@dataclass(frozen=True)
class PendingWork:
    key: str
    scope: str
    expected_revision: str
    kind: Literal["semantic-intake", "reconsideration"]


def run_once(
    job: PendingWork, *, foreground_active: Callable[[], bool],
    read_current: Callable[[PendingWork], dict | None], runner,
    publish_current: Callable[[PendingWork, dict], bool],
) -> str:
    """Run at most one job. A publication callback must recheck grant and revision atomically."""
    if foreground_active():
        return "deferred"
    material = read_current(job)
    if material is None:
        return "unavailable"
    if foreground_active():
        return "deferred"
    try:
        outcome = runner.reflect(material)
    except (InterruptedError, ModelUnavailable):
        return "deferred"
    if foreground_active():
        return "deferred"
    if not outcome or not isinstance(outcome, dict) or "_malformed" in outcome:
        return "awaiting_valid_result"
    return "published" if publish_current(job, outcome) else "unavailable"
