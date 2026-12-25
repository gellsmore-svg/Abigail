"""References that say who is responsible for a thing, what kind of thing it is, and which revision is meant.

    abigail:memory:mind-3f9a21c4/u-3bdbe56ed4cbe34f@2
    jethro:task:task-0f31c2a97d5e4b61
    ed:passage:John.15.4

``owner:kind:identifier@revision`` is the form that Jethro 0.4 reads and writes, so one reference serves every component.
The owner holds the thing and is the place to ask about it. The identifier is the owner's own. Abigail puts the mind
first in hers, because two minds can hold the same words. ``%40`` and ``%25`` stand for ``@`` and ``%`` in an identifier.

Until M3.7 the same things were written ``abigail:mind-3f9a21c4/memory/u-3bdbe56ed4cbe34f@2``. That form is still read,
and names the same thing. A reference is an address. It carries no copy, no permission and no claim that the thing is true.
"""

from __future__ import annotations

import json
import re
import secrets
from dataclasses import dataclass, replace

OWNERS = ("abigail", "jethro", "tirzah", "mahalath", "scl", "ed", "deborah", "milcah", "keturah", "noah")
BY_MIND = ("abigail", "mahalath")  # owners whose identifiers mean something only within one mind
FORM = re.compile(r"(?P<service>[a-z][a-z0-9._-]{0,39}):(?P<kind>[a-z][a-z0-9._-]{0,39}):(?P<id>[^\s@]+)"
                  r"(?:@(?P<revision>[A-Za-z0-9._-]{1,80}))?")
EARLIER = re.compile(r"(?P<service>[a-z][a-z0-9-]*)(?::(?P<instance>[A-Za-z0-9_-]+))?/(?P<kind>[a-z][a-z-]*)/"
                     r"(?P<id>[^\s@]+)(?:@(?P<revision>[A-Za-z0-9]+))?")
WITHIN = re.compile(r"(?P<instance>mind-[0-9a-f]+)/(?P<id>.+)")


@dataclass(frozen=True)
class Ref:
    """One thing, at its owner."""

    service: str
    kind: str
    id: str
    revision: str | None = None
    instance: str | None = None

    def __str__(self) -> str:
        name = f"{self.instance}/{self.id}" if self.instance else self.id
        name = name.replace("%", "%25").replace("@", "%40")
        return f"{self.service}:{self.kind}:{name}" + (f"@{self.revision}" if self.revision else "")

    @property
    def number(self) -> int | None:
        """The revision as a number, for owners that count theirs."""
        return int(self.revision) if self.revision and self.revision.isdigit() else None

    @property
    def thing(self) -> Ref:
        """The same thing, whatever its revision."""
        return replace(self, revision=None)


def parse(text: str) -> Ref:
    """Read a reference, in the present form or the earlier one."""
    text = text.strip() if isinstance(text, str) else ""
    if found := EARLIER.fullmatch(text):
        return Ref(**found.groupdict())
    found = FORM.fullmatch(text)
    if found is None or found["service"] not in OWNERS:
        raise ValueError(f"Not a reference: {text[:80]!r}. Write owner:kind:identifier@revision.")
    ref = Ref(**{**found.groupdict(), "id": found["id"].replace("%40", "@").replace("%25", "%")})
    within = WITHIN.fullmatch(ref.id)
    return replace(ref, **within.groupdict()) if within else ref


def written(text) -> bool:
    """Whether this is a whole reference, and not a bare key."""
    try:
        return bool(parse(text))
    except ValueError:
        return False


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
    return str(Ref(service, kind, identifier, None if revision is None else str(revision),
                   instance(mind) if service in BY_MIND else None))


def mine(mind, text: str, kind: str | None = None, service: str = "abigail") -> Ref | None:
    """The reference, if it names something of this kind in this mind."""
    try:
        found = parse(text)
    except ValueError:
        return None
    if found.service != service or kind and found.kind != kind:
        return None
    if found.instance not in (None, instance(mind)):
        return None
    return replace(found, instance=instance(mind) if service in BY_MIND else None)


def same(one: str, other: str) -> bool:
    """Whether two references name one thing, whatever their form and revision."""
    return written(one) and written(other) and parse(one).thing == parse(other).thing


# --- asking the owner ---------------------------------------------------------------

VERIFIED, ABSENT, UNCHECKED = "verified", "not found", "not checked"


def verify(mind, text: str) -> tuple[str, str]:
    """Ask the owner whether this exact thing exists: verified, not found, or not checked, and why."""
    ref = parse(text)
    if ref.instance not in (None, instance(mind)):
        return UNCHECKED, "It belongs to another mind."
    ask = _ASK.get(ref.service)
    if ask is None:
        return UNCHECKED, f"Nothing here can ask {ref.service.capitalize()}."
    return ask(mind, ref)


def _abigail(mind, ref):
    from . import agenda
    from .interactive import ADMIN

    tz, engine = mind.open()
    try:
        if ref.kind == "memory":
            from .retention import UNDERSTANDING, _record_key

            latest = engine.latest(ADMIN, UNDERSTANDING, "source", _record_key(ref.id)).revision
            known = ref.revision is None or ref.number is not None and 1 <= ref.number <= latest
        elif ref.kind == "question":
            known = agenda.received(mind) and ref.id in agenda.Agenda(mind).items
        elif ref.kind == "change":
            known = ref.id.isdigit() and 1 <= int(ref.id) <= engine.store.revision()
        elif ref.kind == "enquiry":
            from .enquiry import Ed, Enquiry, configured

            Enquiry(mind, Ed(**(configured(mind) or {"command": "", "corpus": ""}))).read(ref.id)
            known = True
        else:
            return UNCHECKED, f"Abigail has no kind of thing called {ref.kind}."
    except (tz.Unavailable, ValueError, KeyError):
        known = False
    return (VERIFIED, "This mind holds it.") if known else (ABSENT, "This mind holds no such thing.")


def _mahalath(mind, ref):
    from .optional import MEANINGS

    tz, engine = mind.open()
    try:
        latest = engine.latest("interactive", MEANINGS, "entity", ref.id).revision
    except (tz.Unavailable, tz.Denied):
        return ABSENT, "This mind holds no such meaning."
    known = ref.revision is None or ref.number is not None and 1 <= ref.number <= latest
    return (VERIFIED, "Mahalath's record in this mind.") if known else (ABSENT, "That meaning has no such revision.")


def _jethro(mind, ref):
    from . import tasks

    if not tasks.begun(mind) or not tasks.root(mind):
        return UNCHECKED, "This mind has no tasks that can be read here."
    held = tasks.open_tasks(mind).held
    kept = {"task": ("tasks",), "intent": ("intents",), "outcome": ("outcomes",), "participant": ("participants",),
            "result": ("results", "runs"), "process": ("definitions",)}.get(ref.kind)
    if kept is None:
        return UNCHECKED, f"Jethro has no kind of thing called {ref.kind}."
    return (VERIFIED, "Jethro holds it.") if any(ref.id in held[name] for name in kept) else (ABSENT, "Jethro holds no such thing.")


_ASK = {"abigail": _abigail, "mahalath": _mahalath, "jethro": _jethro}
