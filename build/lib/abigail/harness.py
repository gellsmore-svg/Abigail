"""Opt-in lifecycle adapter for a host's explicit reflection turn."""

from threading import Lock

from .reflection import reflect


class HarnessTurns:
    """Suppress duplicate or re-entrant completion within one host process."""

    def __init__(self):
        self._turns = set()
        self._lock = Lock()

    def run(self, turn_id, mind, gateway, reasoner, purpose, context=None):
        key = (mind.principal, mind.scope, turn_id)
        with self._lock:
            if key in self._turns:
                return None
            self._turns.add(key)
        try:
            return reflect(mind, gateway, reasoner, purpose, context)
        except Exception:
            with self._lock:
                self._turns.remove(key)
            raise
