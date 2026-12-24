"""Authorised evidence interface: access is decided before cognition.

The trusted host supplies a scoped list of candidate source references
(Tirzah v1 has no discovery or ranking API). Each candidate is resolved
through Tirzah as Abigail's own principal. Anything Tirzah reports as
unavailable is dropped without trace: cognition never sees it, its count,
or whether it was absent or denied.

Host-supplied speaker attribution for dialogue turns travels with the
candidate, because Tirzah records the writing principal, not the person
who said something.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    ref: object  # tirzah Ref of a source revision
    speaker: str | None = None  # participant key, for dialogue contributions


@dataclass(frozen=True)
class Evidence:
    ref: object
    text: str
    sha256: str
    scope: str
    speaker: str | None

    @property
    def heading(self) -> str:
        return self.text.splitlines()[0][:120]


class EvidenceGateway:
    def __init__(self, tz, engine, principal: str, candidates: list[Candidate]):
        self._tz = tz
        self._engine = engine
        self._principal = principal
        self._candidates = list(candidates)

    def available(self) -> list[Evidence]:
        """Authorised evidence only. Unavailable candidates leave no observable residue."""
        found = []
        for candidate in self._candidates:
            try:
                record = self._engine.read(self._principal, candidate.ref)
            except self._tz.Unavailable:
                continue
            if candidate.ref.kind != "source":
                continue
            found.append(
                Evidence(candidate.ref, record["text"], record["sha256"], record["scope"], candidate.speaker)
            )
        return found
