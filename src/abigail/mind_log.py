"""A mind kept in Tirzah's record log.

Tirzah's semantic engine decides who may read or write what, and keeps every revision. Its own store is one JSON
document of at most 1 MiB that is reread and rewritten whole. This module gives the same engine another place to
keep its records: Tirzah's append-only record log, which has no such limit and is read one record at a time.

- Every revision of a record is one entity, ``kind:key@revision``. It never changes.
- ``current`` leads from a record to its latest revision. Moving it on keeps the earlier pointer.
- What a record rests on, and what a relation joins, are links between exact revisions.
- Each saved change is an entity that lists what it wrote, so an index can catch up without reading everything.
- ``relies_on`` and ``backs`` join memories, whatever their revision, so that Tirzah's ``reach`` can say what a change
  bears on, however far away. A correction that drops a ground retracts the link, and the earlier link stays in the log.

One edit is one Tirzah transaction. The log is authoritative. Tirzah's index and ``recall.sqlite`` are both derived.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from functools import wraps
from pathlib import Path

from .mind_index import Index

INSTANCE = "mind"
POLICY = ("administrator", "grants", "contracts", "selections")
FORMAT = "tirzah-semantic-experiment-v1"
FOLLOWED = "feature:reliance"  # present once every memory's links have been recorded
REACH = 20000  # memories that one question may reach
READS = ("revision", "read", "read_exact", "latest", "list_latest", "page_latest", "search_sources", "related",
         "related_many", "read_span", "read_mapping", "active", "export_mapping", "relationships_of", "relationship_history",
         "consequences")


def _name(kind: str, key: str, revision: int | None = None) -> str:
    return f"{kind}:{key}" if revision is None else f"{kind}:{key}@{revision:06d}"


def reliance(record: dict) -> set[tuple[str, str]]:
    """How one memory leans on others: it relies on its grounds, and what it supports relies on it."""
    found = {("relies_on", ref[1]) for ref in record["grounds"]}
    found |= {("relies_on" if relation == "depends_on" else "backs", ref[1])
              for relation, ref in record["relates"] if relation in ("depends_on", "supports")}
    return found


def links(entry: dict) -> list[tuple[str, list]]:
    """What one revision refers to, each with the part it plays."""
    kind = entry["ref"][0]
    if kind == "assertion":
        found = [("contract", entry["contract"]), ("subject", entry["subject"]), ("object", entry["object"])]
        found += [("ground", ground["ref"]) for group in entry["ground_groups"] for ground in group]
    elif kind == "mapping":
        found = [("selects", ref) for ref in entry["assertions"]]
    elif kind == "relationship":
        found = [("subject", entry["subject"]), ("object", entry["object"])]
        found += [("cites", ref) for row in entry["accounts"] for ref in (*row["uses"], *(ground["ref"] for ground in row["grounds"]))]
    else:
        found = [("trigger", entry["trigger"])] if entry.get("trigger") else []
    return [(role, list(ref)) for role, ref in dict.fromkeys((role, tuple(ref)) for role, ref in found)]


def _memories(added) -> dict[str, dict]:
    """The newest wording of each memory among these entries."""
    from .retention import UNDERSTANDING

    return {key.removesuffix("-record"): json.loads(entry["text"]) for entry in added for kind, key, _ in [entry["ref"]]
            if kind == "source" and entry["scope"] == UNDERSTANDING and key.endswith("-record")}


class _Versions(Sequence):
    """The revisions of one record, read when they are asked for."""

    def __init__(self, store, kind, key):
        self.store, self.kind, self.key = store, kind, key
        self.kept = store.count(kind, key)
        self.held, self.added = {}, []

    def __len__(self):
        return self.kept + len(self.added)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return [self[number] for number in range(*index.indices(len(self)))]
        number = index + len(self) if index < 0 else index
        if not 0 <= number < len(self):
            raise IndexError(index)
        if number >= self.kept:
            return self.added[number - self.kept]
        if number not in self.held:
            self.held[number] = self.store.entry(self.kind, self.key, number + 1)
        return self.held[number]

    def append(self, entry):
        self.added.append(entry)


class _Kind(Mapping):
    """The records of one kind. Listing them all is only needed to check a new contract against what is kept."""

    def __init__(self, store, kind):
        self.store, self.kind, self.seen = store, kind, {}

    def _find(self, key):
        if key not in self.seen:
            self.seen[key] = _Versions(self.store, self.kind, key)
        return self.seen[key]

    def get(self, key, default=None):
        found = self._find(key)
        return found if len(found) else default

    def __getitem__(self, key):
        found = self._find(key)
        if not len(found):
            raise KeyError(key)
        return found

    def setdefault(self, key, default=None):
        return self._find(key)

    def __iter__(self):
        kept = self.store.keys(self.kind)
        yield from kept
        yield from (key for key, found in list(self.seen.items()) if found.added and not found.kept)

    def __len__(self):
        return sum(1 for _ in self)


class _Entries(dict):
    """All records, by kind."""

    def __init__(self, store):
        super().__init__()
        self.store = store

    def get(self, kind, default=None):
        return self.setdefault(kind)

    def setdefault(self, kind, default=None):
        if kind not in self:
            self[kind] = _Kind(self.store, kind)
        return self[kind]


class LogStore:
    """The store Tirzah's engine is given. It meets the engine's ``load`` and ``commit`` contract."""

    def __init__(self, directory: Path, conflict: type[Exception]):
        from tirzah.record_log import RecordLog

        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.conflict = conflict
        self.log = RecordLog.open(self.directory)
        self.index = Index(self.directory / "recall.sqlite")
        self.by = lambda: {}  # who is reasoning, noted with each saved change

    def close(self):
        self.index.close()
        self.log.close()

    @contextmanager
    def reading(self):
        """Hold one published state, so that everything read inside belongs together."""
        with self.log.reading():
            yield

    # What the lazy state asks for.

    def _pointer(self, subject, predicate):
        rows = self.log.query_assertions(INSTANCE, subject_id=subject, predicate=predicate, limit=1).rows
        return rows[0] if rows else None

    def count(self, kind, key) -> int:
        with self.reading():
            if not self.log.has_instance(INSTANCE):
                return 0
            row = self._pointer(_name(kind, key), "current")
        return int(row["object_id"].rsplit("@", 1)[1]) if row else 0

    def entry(self, kind, key, revision) -> dict:
        return self.log.get_entity(INSTANCE, _name(kind, key, revision))["payload"]

    def keys(self, kind, scope=None, after=None, limit=None) -> list[str]:
        with self.indexed() as index:
            return index.keys(kind, scope, after, limit)

    @contextmanager
    def indexed(self):
        """The recall index, brought up to the published state."""
        with self.reading():
            self.index.catch_up(self)
            yield self.index

    def revision(self) -> int:
        with self.reading():
            if not self.log.has_instance(INSTANCE):
                return 0
            return self._pointer("mind", "revision")["literal"]["revision"]

    def position(self) -> dict:
        """Where this mind has got to, with the commit that led there, since a number alone can come round again after a restore."""
        with self.reading():
            if not self.log.has_instance(INSTANCE):
                return {"revision": 0}
            at = self.log.position(INSTANCE)
            return {"revision": self.revision(), "record": at["revision"], "commit": at["commit"]}

    def leads_on(self, position: dict) -> bool:
        """Whether the changes since a position lead to what is held now. Without a commit, only the number can tell."""
        with self.reading():
            if position.get("revision", 0) > self.revision():
                return False
            if position.get("commit") is None:
                return True
            try:
                self.log.changes(INSTANCE, position["record"], through=position["record"], commit=position["commit"])
            except ValueError:  # Tirzah's PositionLost and LedgerError
                return False
            return True

    def written_as(self, revision: int) -> str:
        """A short name for the content of one saved change. The same number can hold another change after a restore."""
        payload = self.log.get_entity(INSTANCE, f"change:{revision:012d}")["payload"]
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]

    def changes(self, since: int = 0) -> list[dict]:
        """The saved changes after a revision, oldest first."""
        with self.reading():
            now = self.revision()
            if now <= since:
                return []
            if since == 0:
                return [row["payload"] for row in
                        self.log.query_entities(INSTANCE, entity_type="change", limit=None).rows]
            found = (self.log.get_entity(INSTANCE, f"change:{number:012d}") for number in range(since + 1, now + 1))
            return [row["payload"] for row in found if row]

    def touching(self, ref: list, role: str) -> list[list]:
        """Exact revisions that refer to this one in the given role."""
        page = self.log.traverse(INSTANCE, _name(*ref), role, direction="in", limit=None)
        found = []
        for row in page.rows:
            kind, _, rest = row["subject_id"].partition(":")
            key, _, revision = rest.rpartition("@")
            found.append([kind, key, int(revision)])
        return found

    # The engine's store contract.

    def load(self) -> dict:
        with self.reading():
            revision = self.revision()
            policy = self._pointer("mind", "policy")["literal"] if revision else {
                "administrator": None, "grants": {}, "contracts": {}, "selections": {}}
        return {"format": FORMAT, "revision": revision, "entries": _Entries(self), **policy}

    def commit(self, expected: int, state: dict) -> None:
        added = [entry for records in state["entries"].values() for versions in records.seen.values()
                 for entry in versions.added]
        self._publish(expected, state, added, **({"by": by} if (by := self.by()) else {}))

    def _publish(self, expected, state, added, **about):
        policy = {name: state[name] for name in POLICY}
        revision = state["revision"]
        with self.log.transaction():
            if self.revision() != expected:
                raise self.conflict("The store revision changed.")
            by = {"authority": state["administrator"], "provenance": {"mind_revision": revision}}
            if not self.log.has_instance(INSTANCE):
                self.log.create_instance(INSTANCE, config={"consumer": "abigail", "format": FORMAT},
                                         authority=state["administrator"])
                self.log.put_entity(INSTANCE, "mind", "mind", {}, **by)
            held = self._pointer("mind", "policy")
            if held is None or held["literal"] != policy:
                self._point("mind", "policy", revision, by, held, literal=policy)
            for entry in added:
                kind, key, number = entry["ref"]
                if number == 1:
                    self.log.put_entity(INSTANCE, _name(kind, key), "record", {"kind": kind, "key": key}, **by)
                self.log.put_entity(INSTANCE, _name(kind, key, number), kind, entry, **by)
            for entry in added:
                kind, key, number = entry["ref"]
                name = _name(kind, key, number)
                self._point(_name(kind, key), "current", number, by, self._pointer(_name(kind, key), "current"),
                            object_id=name)
                for place, (role, ref) in enumerate(links(entry)):
                    self.log.add_assertion(INSTANCE, f"{name}>{place:03d}", subject_id=name, predicate=role,
                                           object_id=_name(*ref), epistemic_class="observed", **by)
            for key, record in _memories(added).items():
                self._lean(key, record, revision, by)
            if expected == 0 or not self.log.get_entity(INSTANCE, FOLLOWED):
                self._lean_all(revision, by)
            self.log.put_entity(INSTANCE, f"change:{revision:012d}", "change", {
                "revision": revision, "refs": [entry["ref"] for entry in added], **about}, **by)
            self._point("mind", "revision", revision, by, self._pointer("mind", "revision"),
                        literal={"revision": revision})

    def _point(self, subject, predicate, number, by, held, **target):
        self.log.add_assertion(INSTANCE, f"{subject}>{predicate}@{number:012d}", subject_id=subject,
                               predicate=predicate, epistemic_class="accepted",
                               supersedes=held["assertion_id"] if held else None, **target, **by)

    # What relies on what.

    def _lean(self, key, record, revision, by):
        """Record what one memory now leans on, and retract what it no longer does."""
        me, wanted = _name("source", key), {} if record.get("withdrawn") else dict.fromkeys(sorted(reliance(record)))
        for predicate in ("relies_on", "backs"):
            for row in self.log.query_assertions(INSTANCE, subject_id=me, predicate=predicate, limit=None).rows:
                link = (predicate, row["object_id"].removeprefix("source:"))
                if link in wanted:
                    del wanted[link]
                elif not record.get("withdrawn"):
                    self.log.retract(INSTANCE, row["assertion_id"], **by)
        for predicate, target in wanted:
            if target != key and self.log.get_entity(INSTANCE, _name("source", target)):
                self.log.add_assertion(INSTANCE, f"{me}>{predicate}>{target}@{revision:012d}", subject_id=me, predicate=predicate,
                                       object_id=_name("source", target), epistemic_class="accepted", **by)

    def _lean_all(self, revision, by):
        """Once for each mind: join the memories that were kept before these links were recorded."""
        for kind_key in self.log.query_entities(INSTANCE, entity_type="record", limit=None).rows:
            kind, key = kind_key["payload"]["kind"], kind_key["payload"]["key"]
            if kind == "source" and key.endswith("-record"):
                entry = self.entry(kind, key, self.count(kind, key))
                for name, record in _memories([entry]).items():
                    self._lean(name, record, revision, by)
        self.log.put_entity(INSTANCE, FOLLOWED, "feature", {"since_mind_revision": revision}, **by)

    def reaching(self, keys) -> dict:
        """Every memory that a change to these bears on, nearest first, each with the way there. Tirzah follows the links.

        ``complete`` is false if a limit left something out, and the caller has to say so.
        """
        if not self.log.has_instance(INSTANCE):
            return {"complete": True, "items": []}
        if not self.log.get_entity(INSTANCE, FOLLOWED):
            with self.log.transaction():
                if not self.log.get_entity(INSTANCE, FOLLOWED):
                    self._lean_all(self.revision(), {"authority": self.load()["administrator"], "provenance": {"mind_revision": self.revision()}})
        with self.reading():
            starts = [_name("source", key) for key in keys if self.log.get_entity(INSTANCE, _name("source", key))]
            found = self.log.reach(INSTANCE, starts, (("relies_on", "in"), ("backs", "out")), limit=REACH) if starts else {
                "complete": True, "items": []}
        before = {row["entity_id"]: (row["before"] or {}).get("entity_id") for row in found["items"]}

        def path(entity):
            way = [entity]
            while before[way[0]]:
                way.insert(0, before[way[0]])
            return [name.removeprefix("source:") for name in way]

        return {"complete": found["complete"], "items": [
            {"key": row["entity_id"].removeprefix("source:"), "depth": row["depth"], "path": path(row["entity_id"])} for row in found["items"]]}

    # Moving a mind, and checking one.

    def take_over(self, state: dict, **about) -> None:
        """Take in a whole earlier state, with every revision of every record, as one change."""
        if self.revision():
            raise ValueError("This record log already holds a mind.")
        added = [entry for records in state["entries"].values() for versions in records.values() for entry in versions]
        self._publish(0, state, added, **about)

    def whole(self) -> dict:
        """Everything, in the shape of the earlier JSON document. It reads the entire mind, so it is for checks."""
        with self.reading():
            state = self.load()
            entries: dict = {}
            for row in self.log.query_entities(INSTANCE, entity_type="record", limit=None).rows:
                kind, key = row["payload"]["kind"], row["payload"]["key"]
                entries.setdefault(kind, {})[key] = [
                    self.entry(kind, key, number) for number in range(1, self.count(kind, key) + 1)]
        return {**state, "entries": entries}

    def check(self) -> dict:
        """Replay the log beside Tirzah's index, and rebuild the recall index from it."""
        found = self.log.verify()
        with self.reading():
            self.index.clear()
            self.index.catch_up(self)
        return {"commits": found["commits"], "index_matches_log": found["matches"], "revision": self.revision()}


class _Edges:
    """The relations at one record, found when the walk reaches it."""

    def __init__(self, tz, store, snapshot, scope, direction, relation, history):
        self.tz, self.store, self.snapshot, self.scope = tz, store, snapshot, scope
        self.direction, self.relation, self.history = direction, relation, history

    def get(self, origin, default=()):
        tz, found = self.tz, []
        near = [ref for role in ("subject", "object", "ground") for ref in self.store.touching(origin.data(), role)]
        if origin.kind == "assertion":
            near.append(origin.data())
        # A relationship between memories refers to them in the same roles. The engine walks assertions, and looks one up by its key.
        for assertion in dict.fromkeys(tz.Ref(*ref) for ref in near if ref[0] == "assertion"):
            entry = self._usable(assertion)
            if entry is None:
                continue
            subject, target = tz.Ref(*entry["subject"]), tz.Ref(*entry["object"])
            directed = [(subject, target), (assertion, subject), (assertion, target)]
            directed += [(tz.Ref(*ground["ref"]), assertion) for group in entry["ground_groups"] for ground in group]
            for left, right in directed:
                if left == origin and self.direction != "incoming":
                    found.append((right, assertion, entry["relation"]))
                if right == origin and self.direction != "outgoing":
                    found.append((left, assertion, entry["relation"]))
        return found or default

    def _usable(self, assertion):
        versions = self.snapshot.state["entries"].get("assertion")[assertion.key]
        entry = versions[assertion.revision - 1]
        if (entry["scope"] != self.scope or entry["status"] != "active"
                or self.relation and entry["relation"] != self.relation
                or not self.history and assertion.revision != len(versions)):
            return None
        try:
            closure = self.snapshot.closure(assertion)
        except self.tz.Unavailable:
            return None
        if not self.history and any(item.kind != "contract" and not self.snapshot.is_current(item, record)
                                    for item, record in closure.items()):
            return None
        return entry


def _engine_class(tz):
    """Tirzah's engine, with the three questions that scan a whole mind answered from indexes instead."""

    class LogEngine(tz.SemanticEngine):
        def page_latest(self, principal, scope, kind, *, limit=32, after=None, status=None):
            if type(limit) is not int or not 1 <= limit <= 32:
                raise tz.Bounds("Discovery limit exceeds the experimental bounds.")
            if status is not None and (kind != "work" or status not in ("pending", "claimed", "done", "failed")):
                raise ValueError("A status filter applies to work records only.")
            snapshot, visible = self._snapshot(principal), []
            self._discoverable(snapshot, scope, kind)  # refuses a kind that is not listed
            if not snapshot.allowed(scope, "read"):
                return {"refs": (), "next": None}
            while True:
                with self.store.indexed() as index:
                    found = index.latest(kind, scope, after, limit + 1, status)
                for key, revision in found:
                    ref = tz.Ref(kind, key, revision)
                    after = key
                    try:
                        snapshot.closure(ref)
                    except tz.Unavailable:
                        continue
                    if len(visible) == limit:
                        return {"refs": tuple(visible), "next": visible[-1].key}
                    visible.append(ref)
                if len(found) <= limit:
                    return {"refs": tuple(visible), "next": None}

        def search_sources(self, principal, scope, query, *, limit=5):
            snapshot = self._snapshot(principal)
            if type(limit) is not int or not 1 <= limit <= 32:
                raise tz.Bounds("Discovery limit exceeds the experimental bounds.")
            if not isinstance(query, str) or len(query) > 1024:
                raise ValueError("Search requires a text query of at most 1024 characters.")
            if not snapshot.allowed(scope, "read"):
                return ()
            with self.store.indexed() as index:
                terms = index.terms(query)
                found = []
                for key, revision in index.search(scope, terms, limit):
                    ref = tz.Ref("source", key, revision)
                    text = snapshot.closure(ref)[ref]["text"]
                    start = max(0, index.first(text, terms) - 60)
                    found.append(tz.Span(ref, start, min(len(text), start + 280)))
            return tuple(found)

        def _relationship_keys(self, snapshot, kind, key):
            store, found = self.store, {}
            for revision in range(1, store.count(kind, key) + 1):
                for role in ("subject", "object", "cites"):
                    found.update(dict.fromkeys(ref[1] for ref in store.touching([kind, key, revision], role) if ref[0] == "relationship"))
            return list(found)

        def _related_edges(self, snapshot, scope, direction, relation, include_history):
            return _Edges(tz, self.store, snapshot, scope, direction, relation, include_history)

    def together(name):
        inherited = getattr(LogEngine, name)

        @wraps(inherited)
        def read(self, *args, **kwargs):
            with self.store.reading():
                return inherited(self, *args, **kwargs)
        return read

    for name in READS:
        setattr(LogEngine, name, together(name))
    return LogEngine


_ENGINES: dict = {}


def open_log(tz, directory: Path, *, administrator: str, clock=None):
    """Tirzah's engine over a record log."""
    kind = _ENGINES.setdefault(tz.SemanticEngine, None) or _engine_class(tz)
    _ENGINES[tz.SemanticEngine] = kind
    return kind(LogStore(directory, tz.Conflict), administrator, clock=clock)


def read_document(path: Path) -> dict:
    """An earlier mind's JSON document, whatever its size."""
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("format") != FORMAT:
        raise ValueError(f"{path} is not a mind this version can read.")
    return state
