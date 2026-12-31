"""Which installation may claim work for a mind.

Absence of the file means the installation may claim work, so a mind begun before this file
existed is not stopped. A restored copy writes the file as inactive, and does not claim work
until it is authorised. Handing over is a file on this computer. It survives a restart here.
It cannot by itself stop a copy on a computer this one cannot reach.
"""

from __future__ import annotations

import json
import time

from .files import atomic, exclusive_lock

FILE = "execution.json"
CLAIMS = "execution-claims.jsonl"
LOCK = "execution.lock"
FORMAT = "abigail.execution/1"


class Refused(ValueError):
    """This installation may not claim the work."""

    def __init__(self, standing: str):
        self.standing = standing
        super().__init__(f"This installation is {standing} and cannot claim work for this mind.")


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def standing(mind) -> str:
    """How this installation stands. A mind with no file may claim work."""
    path = mind.home / FILE
    if not path.is_file():
        return "active"
    try:
        row = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(
            f"The execution record at {path} cannot be read, so this installation will not claim work."
        ) from error
    found = row.get("standing")
    if found not in ("active", "inactive", "handed-over"):
        raise ValueError(
            f"The execution record at {path} does not say a known standing, so this installation will not claim work."
        )
    return found


def _record(mind) -> dict:
    path = mind.home / FILE
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write(mind, **fields) -> None:
    current = _record(mind)
    atomic(
        mind.home / FILE,
        {
            "format": FORMAT,
            **{name: value for name, value in current.items() if name not in ("format",)},
            **fields,
            "at": _now(),
        },
    )


def _line(mind, row: dict) -> None:
    path = mind.home / CLAIMS
    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"at": _now(), **row}, ensure_ascii=False) + "\n")
        out.flush()


def _completed(mind, effect: str) -> bool:
    path = mind.home / CLAIMS
    if not path.is_file():
        return False
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("effect") == effect and row.get("attempt") == "completed":
            return True
    return False


def claim(mind, effect: str) -> dict:
    """Record an attempt to claim work, then refuse it when this installation may not.

    The attempt is written before the decision, so a later identical result cannot hide a second claim.
    The upgrade barrier is read under this same lock. ``upgrade_hold`` takes this lock before the
    journal lock and writes the barrier before it changes any worker setting, so a claim cannot be
    allowed after the barrier exists. Lock order is this lock, then the journal lock. Never the reverse.
    """
    with exclusive_lock(mind.home / LOCK):
        from .worker import upgrade_barrier

        if upgrade_barrier(mind) is not None:
            _line(mind, {"effect": effect, "attempt": "refused", "why": "held for an upgrade"})
            raise Refused("held for an upgrade")
        _line(mind, {"effect": effect, "attempt": "claim"})
        found = standing(mind)
        if found != "active":
            _line(mind, {"effect": effect, "attempt": "refused", "standing": found})
            raise Refused(found)
        _line(mind, {"effect": effect, "attempt": "allowed"})
    return {"status": "allowed", "effect": effect}


def barrier_held(mind) -> bool:
    """Whether the upgrade barrier is set. The read is under the same lock that writes it.

    Lock order is this lock, then the journal lock. Never the reverse.
    """
    with exclusive_lock(mind.home / LOCK):
        from .worker import upgrade_barrier

        return upgrade_barrier(mind) is not None


def perform(mind, effect: str, fn):
    """Claim a once-only external effect, and do not call it again once it has completed.

    The attempt is recorded before the look at earlier completions. A result of None is not
    completion, so it may be tried again. An effect that did not finish stays unfinished:
    it is not treated as something that never happened. The function must not itself claim
    or perform for this mind: the lock is held, and it does not lock twice.
    The upgrade barrier is read under this same lock, before the effect runs.
    """
    with exclusive_lock(mind.home / LOCK):
        from .worker import upgrade_barrier

        if upgrade_barrier(mind) is not None:
            _line(mind, {"effect": effect, "attempt": "refused", "why": "held for an upgrade"})
            raise Refused("held for an upgrade")
        _line(mind, {"effect": effect, "attempt": "claim"})
        found = standing(mind)
        if found != "active":
            _line(mind, {"effect": effect, "attempt": "refused", "standing": found})
            raise Refused(found)
        if _completed(mind, effect):
            _line(mind, {"effect": effect, "attempt": "duplicate"})
            return {"status": "already", "effect": effect}
        try:
            result = fn()
        except Exception:
            _line(mind, {"effect": effect, "attempt": "unfinished"})
            raise
        if result is None:
            _line(mind, {"effect": effect, "attempt": "unfinished"})
            return None
        _line(mind, {"effect": effect, "attempt": "completed"})
        return result


def settle(mind, standing_now: str, **about) -> dict:
    """Record this installation's standing. The file is what a restart will read."""
    if standing_now not in ("active", "inactive", "handed-over"):
        raise ValueError("standing is active, inactive, or handed-over.")
    with exclusive_lock(mind.home / LOCK):
        _write(mind, standing=standing_now, **about)
    return {"standing": standing_now}


def attempts(mind) -> list[dict]:
    """Every recorded attempt, oldest first."""
    path = mind.home / CLAIMS
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
