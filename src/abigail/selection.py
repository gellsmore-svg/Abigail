"""Which ready piece of work goes next. No model is asked, and the kind of work is not its importance.

An answer that is owed, a conversation that waits, a task that Abigail undertook, and thinking of her own each keep
what they are for. What goes next is taken from what the records already say, and from how often a kind that was
ready has been passed over. A kind that is not ready is not owed a turn. Nothing here starts a session.
"""

from __future__ import annotations

KINDS = ("answer", "read", "work", "think")


def bearing_of(body: dict | None) -> bool:
    """Whether a memory's own pertinence already names a consequence or a dissonance. This is not a score."""
    pertinence = (body or {}).get("pertinence") or {}
    return bool(pertinence.get("consequentiality") or pertinence.get("dissonance"))


def _order(item: dict, passed: dict) -> tuple:
    return (-int((passed or {}).get(item["kind"], 0) or 0), 0 if item.get("bearing") else 1, item["id"])


def pick(ready: list[dict], passed: dict) -> dict:
    """The one that was passed over most, then the one the records already treat as bearing, then a stable id."""
    return min(ready, key=lambda item: _order(item, passed))


def beats(one: dict, other: dict, passed: dict) -> bool:
    """Whether ``one`` would be taken before ``other``."""
    return _order(one, passed) < _order(other, passed)


def noted(passed: dict, ready: set[str], chosen: str) -> dict:
    """A ready kind that was not chosen has been passed over once more. The chosen kind, and any kind that was not ready, start again."""
    found = {}
    for kind in KINDS:
        if kind not in ready or kind == chosen:
            found[kind] = 0
        else:
            found[kind] = int((passed or {}).get(kind, 0) or 0) + 1
    return found
