"""References that say who is responsible for a thing, which mind it belongs to, and which revision is meant.

    abigail:mind-3f9a21c4/memory/u-3bdbe56ed4cbe34f@2
    jethro:mind-3f9a21c4/task/task-0f31c2a97d5e
    mahalath:mind-3f9a21c4/meaning/abide@1
    ed/passage/John.15.4

``service[:instance]/kind/id[@revision]``. The service owns the thing and is the place to ask about it. The instance
is given where the same identifier could mean different things in two minds. The identifier is the owner's own.
A reference is an address. It carries no copy, no permission and no claim that the thing is true.
"""

from __future__ import annotations

import json
import re
import secrets
from dataclasses import dataclass

FORM = re.compile(r"(?P<service>[a-z][a-z0-9-]*)(?::(?P<instance>[A-Za-z0-9_-]+))?/(?P<kind>[a-z][a-z-]*)/"
                  r"(?P<id>[^\s@]+)(?:@(?P<revision>[A-Za-z0-9]+))?")


@dataclass(frozen=True)
class Ref:
    """One thing, at its owner."""

    service: str
    kind: str
    id: str
    revision: str | None = None
    instance: str | None = None

    def __str__(self) -> str:
        where = f"{self.service}:{self.instance}" if self.instance else self.service
        return f"{where}/{self.kind}/{self.id}" + (f"@{self.revision}" if self.revision else "")

    @property
    def number(self) -> int | None:
        """The revision as a number, for owners that count theirs."""
        return int(self.revision) if self.revision and self.revision.isdigit() else None


def parse(text: str) -> Ref:
    found = FORM.fullmatch(text.strip()) if isinstance(text, str) else None
    if found is None:
        raise ValueError(f"Not a reference: {str(text)[:80]!r}. Write service:mind/kind/id@revision.")
    return Ref(**found.groupdict())


def instance(mind) -> str:
    """This mind's own identity. It stays with the mind through backup, restore and moving."""
    from .interactive import atomic, exclusive_lock

    held = json.loads(mind.profile.read_text()).get("instance")
    if held:
        return held
    with exclusive_lock(mind.home / "init.lock"):
        profile = json.loads(mind.profile.read_text())
        if not profile.get("instance"):
            atomic(mind.profile, {**profile, "instance": "mind-" + secrets.token_hex(4)})
        return json.loads(mind.profile.read_text())["instance"]


def of(mind, kind: str, identifier: str, revision=None, service: str = "abigail") -> str:
    """A reference to something in this mind."""
    return str(Ref(service, kind, identifier, None if revision is None else str(revision), instance(mind)))


def mine(mind, text: str, kind: str | None = None, service: str = "abigail") -> Ref | None:
    """The reference, if it names something of this kind in this mind."""
    try:
        found = parse(text)
    except ValueError:
        return None
    if found.service != service or found.instance != instance(mind) or kind and found.kind != kind:
        return None
    return found
