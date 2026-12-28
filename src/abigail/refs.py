"""References that say who is responsible for a thing, what kind of thing it is, and which revision is meant.

    abigail:mind-3f9a21c4/memory/u-3bdbe56ed4cbe34f@2
    jethro:mind-3f9a21c4/task/task-0f31c2a97d5e4b61
    ed/passage/John.15.4

This is the contract that the suite shares, ``keturah.reference.v1``: ``authority[:instance]/kind/identifier[@revision]``.
Keturah publishes the grammar with examples for any implementation to agree with, and the tests hold this one to them. The
instance is the mind, where the same identifier could mean something else in another mind.

Jethro 0.4's ``owner:kind:identifier@revision`` is still read. A reference is an address. It carries no copy, no permission
and no claim that the thing is true.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, replace

from .files import atomic, exclusive_lock, read_json

CONTRACT = "keturah.reference.v1"
OWNERS = ("abigail", "jethro", "tirzah", "mahalath", "scl", "ed", "deborah", "milcah", "keturah", "noah")
BY_MIND = ("abigail", "mahalath", "jethro")  # owners whose identifiers mean something only within one mind
NAME, INSTANCE = re.compile(r"[a-z][a-z0-9._-]{0,39}"), re.compile(r"[A-Za-z0-9._-]{1,100}")
FORM = re.compile(r"(?P<service>[^:/]+)(?::(?P<instance>[^:/]+))?/(?P<kind>[^/]+)/(?P<id>[^@]+)(?:@(?P<revision>[^@]+))?", re.DOTALL)
COLON = re.compile(r"(?P<service>[^:/]+):(?P<kind>[^:/]+):(?P<id>[^\s@]+)(?:@(?P<revision>[^\s@]+))?")


def _encoded(text: str) -> str:
    return "".join("".join(f"%{byte:02X}" for byte in letter.encode()) if letter in "%@" or letter.isspace() or ord(letter) < 32
                   or 127 <= ord(letter) < 160 else letter for letter in text)


def _decoded(text: str) -> str:
    raw = re.sub(rb"%([0-9A-F]{2})", lambda found: bytes([int(found[1], 16)]), text.encode())
    return raw.decode()


@dataclass(frozen=True)
class Ref:
    """One thing, at its owner."""

    service: str
    kind: str
    id: str
    revision: str | None = None
    instance: str | None = None

    def __post_init__(self):
        if not (NAME.fullmatch(self.service) and NAME.fullmatch(self.kind) and (self.instance is None or INSTANCE.fullmatch(self.instance))
                and self.id.strip() and len(self.id) <= 500 and (self.revision is None or self.revision.strip() and len(self.revision) <= 200)):
            raise ValueError(f"Not a reference: {self.service}/{self.kind}/{self.id[:60]}")

    def __str__(self) -> str:
        where = f"{self.service}:{self.instance}" if self.instance else self.service
        return f"{where}/{self.kind}/{_encoded(self.id)}" + ("" if self.revision is None else f"@{_encoded(self.revision)}")

    @property
    def number(self) -> int | None:
        """The revision as a number, for owners that count theirs."""
        return int(self.revision) if self.revision and self.revision.isdigit() else None

    @property
    def thing(self) -> Ref:
        """The same thing, whatever its revision."""
        return replace(self, revision=None)


def parse(text: str) -> Ref:
    """Read a reference in the shared form, or in the one that Jethro 0.4 wrote. Anything else is refused and not repaired."""
    text = text if isinstance(text, str) else ""
    try:
        if found := FORM.fullmatch(text):
            ref = Ref(**{**found.groupdict(), "id": _decoded(found["id"]), "revision": found["revision"] and _decoded(found["revision"])})
            if str(ref) == text:
                return ref
        elif (found := COLON.fullmatch(text)) and found["service"] in OWNERS:
            model, _, record = found["id"].partition("::") if found["service"] == "scl" else (None, "", "")  # SCL's own model::record
            return Ref(found["service"], found["kind"], record or found["id"].replace("%40", "@").replace("%25", "%"), found["revision"],
                       model if record else None)
    except ValueError:
        pass
    raise ValueError(f"Not a reference: {text[:80]!r}. Write authority:instance/kind/identifier@revision.")


def written(text) -> bool:
    """Whether this is a whole reference, and not a bare key."""
    try:
        return bool(parse(text))
    except ValueError:
        return False


def instance(mind) -> str:
    """This mind's own identity. It stays with the mind through backup, restore and moving."""
    held = read_json(mind.profile).get("instance")
    if held:
        return held
    with exclusive_lock(mind.home / "init.lock"):
        profile = read_json(mind.profile)
        if not profile.get("instance"):
            atomic(mind.profile, {**profile, "instance": "mind-" + secrets.token_hex(4)})
        return read_json(mind.profile)["instance"]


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
    if not (written(one) and written(other)):
        return False
    one, other = parse(one).thing, parse(other).thing
    return one == other or None in (one.instance, other.instance) and replace(one, instance=None) == replace(other, instance=None)


# --- asking the owner ---------------------------------------------------------------

VERIFIED, ABSENT, UNCHECKED = "verified", "not found", "not checked"


def verify(mind, text: str) -> tuple[str, str]:
    """Ask the owner whether this exact thing exists: verified, not found, or not checked, and why."""
    ref = parse(text)
    if ref.service in BY_MIND and ref.instance not in (None, instance(mind)):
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
        elif ref.kind in ("thing", "relationship"):
            from .graph import SCOPE

            latest = engine.latest(ADMIN, SCOPE, "entity" if ref.kind == "thing" else "relationship", ref.id).revision
            known = ref.revision is None or ref.number is not None and 1 <= ref.number <= latest
        elif ref.kind in ("undertaking", "examination"):
            engine.latest(ADMIN, "cognition", "source", ref.id)
            known = True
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
