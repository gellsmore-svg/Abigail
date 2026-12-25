"""Opt-in, revision-specific projections between distinct, operator-controlled minds."""

from contextlib import ExitStack, contextmanager
from pathlib import Path
from uuid import uuid4

from . import concepts, ontology, retention
from .interactive import ADMIN, MEMORY, READER, LocalMind, exclusive_lock
from .relations import digest

SCOPE = "integration"
CONFIG = "integration-config"


class Unavailable(ValueError):
    """Material that is absent, withdrawn or outside the agreed scope. The reason is never disclosed."""

    pass


def require(condition):
    if not condition:
        raise Unavailable("Unavailable or outside the agreed scope.")


def domain(mind):
    """This mind's retention domain, refused while the mind is paused or retention is off."""
    config = retention.settings(mind)
    require(config["enabled"] and not mind.paused.exists())
    return config["domain"]


def configuration(hub):
    """The integration agreement held by a hub, refused if the hub or its domain has changed."""
    tz, engine = hub.open()
    ref = ontology._latest(tz, engine, SCOPE, CONFIG)
    require(ref)
    config = retention._body(engine, ADMIN, ref)
    require(config["home"] == str(hub.home) and domain(hub) == config["domain"])
    return config


def initialise(hub, purpose, members, install):
    """Agree one purpose between two to eight minds with distinct domains."""
    require(2 <= len(members) <= 8 and 1 <= len(purpose.strip()) <= 240)
    names = {str(member.home): domain(member) for member in members}
    require(str(hub.home) not in names and len(names) == len(members) == len(set(names.values())))
    with exclusive_lock(hub.home / "authority.lock"):
        tz, engine = hub.open()
        version = engine.revision(ADMIN, SCOPE)
        require(not ontology._latest(tz, engine, SCOPE, CONFIG))
        config = {
            "id": uuid4().hex,
            "purpose": purpose,
            "members": names,
            "domain": domain(hub),
            "home": str(hub.home),
        }
        with engine.edit(ADMIN, version) as change:
            ontology._put(tz, engine, change, SCOPE, CONFIG, config)
            install(tz, engine, change)
    return {"status": "initialised", "purpose": purpose, "members": list(names.values())}


@contextmanager
def locked(hub):
    """Hold the hub and every member in one fixed lock order for a consistent read."""
    config = configuration(hub)
    members = [LocalMind(Path(home)) for home in config["members"]]
    require([str(member.home) for member in members] == list(config["members"]))
    with ExitStack() as locks:
        for mind in sorted([hub, *members], key=lambda item: str(item.home)):
            require(mind.profile.is_file())
            locks.enter_context(exclusive_lock(mind.home / "authority.lock"))
        require(configuration(hub) == config)
        yield config, members


def _key(config, key):
    return "share-" + digest(config["id"], key)


def _project(mind, key, revision, selection):
    scope = ontology._scope(domain(mind))
    tz, engine = mind.open()
    if key.startswith("idea-"):
        profile = concepts._profile(tz, engine, scope, key, revision)
        require(profile["available"] and profile["revision"] == revision)
        grounds = {row["key"]: row for row in profile["grounds"]}
        require(1 <= len(selection) <= 4 and set(selection) <= grounds.keys())
        chosen = [grounds[name] for name in dict.fromkeys(selection)]
        label, kind = profile["label"], profile["kind"]
    elif key.startswith("taxonomy-"):
        ref = engine.latest(ADMIN, scope, "entity", key)
        taxonomy = engine.read(ADMIN, ref)
        require(taxonomy["type"] == "taxonomy" and ref.revision == revision)
        attrs = taxonomy["attributes"]
        anchor = attrs["anchor"]
        require(selection == [anchor])
        source = engine.latest(READER, MEMORY, "source", anchor)
        record = retention._body(
            engine, ADMIN, tz.Ref("source", retention._record_key(anchor), source.revision)
        )
        require(record["domain"] == domain(mind))
        chosen = [
            {
                "ref": source.data(),
                "quote": record["statement"],
                "attribution": record["attribution"],
                "start": 0,
                "end": len(record["statement"]),
                "sha256": engine.read(READER, source)["sha256"],
            }
        ]
        label, kind = attrs["label"], "taxonomy"
    else:
        raise Unavailable()
    projected = []
    for row in chosen:
        source = tz.Ref(*row["ref"])
        (actual,) = engine.read_exact(READER, source, scopes=(MEMORY,), current=True)
        body = retention._body(
            engine, ADMIN, tz.Ref("source", retention._record_key(source.key), source.revision)
        )
        require(
            body["domain"] == domain(mind) and actual["scope"] == MEMORY and actual["sha256"] == row["sha256"]
        )
        require(actual["text"][row["start"] : row["end"]] == row["quote"])
        projected.append(
            {field: row[field] for field in ("ref", "quote", "attribution", "start", "end", "sha256")}
        )
    return {"key": key, "revision": revision, "label": label, "kind": kind, "grounds": projected}


def share(mind, hub, key, revision, selection, authority, applicability, providers, purpose):
    """Grant a hub exact, current excerpts of one concept for a stated purpose and providers."""
    config = configuration(hub)
    require(purpose == config["purpose"] and providers and set(providers) <= {"claude", "codex"})
    require(all(1 <= len(value.strip()) <= 240 for value in (authority, applicability)))
    with exclusive_lock(mind.home / "authority.lock"):
        name = domain(mind)
        require(config["members"].get(str(mind.home)) == name)
        tz, engine = mind.open()
        scope = "exports-" + config["id"]
        version = engine.revision(ADMIN, scope)
        card = _project(mind, key, revision, selection)
        # Approval covers only these excerpts, the displayed label and the stated audience.
        data = {
            "card": {**card, "domain": name, "authority": authority, "applicability": applicability},
            "providers": sorted(set(providers)),
            "selection": selection,
            "audience": digest(config),
        }
        with engine.edit(ADMIN, version) as change:
            ref = ontology._put(tz, engine, change, scope, _key(config, key), data)
    return {"status": "shared", "grant": ref.data(), "purpose": purpose, "providers": data["providers"]}


def revoke(mind, hub, key):
    """Withdraw a grant. This works even while either mind is paused."""
    # Revocation must still be possible while either participant is paused.
    tz, engine = hub.open()
    config = retention._body(engine, ADMIN, engine.latest(ADMIN, SCOPE, "source", CONFIG))
    require(config["home"] == str(hub.home) and str(mind.home) in config["members"])
    scope = "exports-" + config["id"]
    with exclusive_lock(mind.home / "authority.lock"):
        tz, engine = mind.open()
        with engine.edit(ADMIN, engine.revision(ADMIN, scope)) as change:
            ontology._put(tz, engine, change, scope, _key(config, key), None)
    return {"status": "revoked"}


def snapshot(config, members, provider=None):
    """The grants that still match their live sources. Changed or withdrawn sources drop out."""
    require(provider in ("codex", "claude"))
    cards = {}
    for mind in members:
        require(config["members"].get(str(mind.home)) == domain(mind))
        tz, engine = mind.open()
        scope = "exports-" + config["id"]
        for ref in _grants(engine, scope):
            permission = retention._body(engine, ADMIN, ref)
            if not permission or provider and provider not in permission["providers"]:
                continue
            require(permission["audience"] == digest(config))
            card = permission["card"]
            try:
                actual = _project(mind, card["key"], card["revision"], permission["selection"])
                if any(card[name] != value for name, value in actual.items()):
                    continue
            except (Unavailable, tz.Denied, tz.Unavailable):
                continue
            alias = "d-" + digest(config["id"], card["domain"], card["key"])[:12]
            cards[alias] = {**card, "grant": ref.data()}
    require(len(cards) <= 8)
    return cards


def _grants(engine, scope):
    cursor = None
    for _ in range(8):
        page = engine.page_latest(ADMIN, scope, "source", limit=32, after=cursor)
        yield from page["refs"]
        cursor = page["next"]
        if not cursor:
            return
    raise Unavailable("Grant history exceeds the bounded scan.")


def disclose(cards):
    """The descriptive fields and excerpts a model may see, without local references."""
    return {
        key: {name: card[name] for name in ("domain", "label", "kind", "authority", "applicability")}
        | {"evidence": [dict(quote=row["quote"], attribution=row["attribution"]) for row in card["grounds"]]}
        for key, card in cards.items()
    }


def fingerprint(hub, members):
    """File identity of every participant, used to notice a change during a model call."""
    def signature(path):
        try:
            info = path.stat()
        except FileNotFoundError:
            return None
        return info.st_ino, info.st_mtime_ns, info.st_size

    return tuple(
        signature(path)
        for mind in [hub, *members]
        for path in (mind.profile, mind.paused, mind.log / "records.jsonl")
    )
