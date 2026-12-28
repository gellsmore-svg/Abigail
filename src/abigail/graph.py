"""What things mean to this mind, and what each relationship between them means.

Memories say what was stated, concluded or asked. This is the web that they stand in: things that have a name and a description,
and relationships that each have an identity, a wording and a history of their own. A relationship can hold in one context and
not in another, and be understood differently by two people. It can be about another relationship. There is no list of
allowed ways to relate things: a sort of relationship, a kind and a field of thought are things too, and may change.

A few things are always there to start from. They are the Semantic System Catalogue. A thing need not hang from any of them, and
can hang from several. They are doors, and not boxes.

Everything is kept in Tirzah beside the memories, in one record. What a word means in use is Mahalath's, and is pointed to.
"""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime

from . import refs, retention
from .retrieval import WITHDRAWN

SCOPE, THING = "semantics", "thing"
ABIGAIL = "Abigail"
STANDINGS = {
    "stated": "somebody said so, and their words are given",
    "held": "Abigail holds it at present, for the reasons given",
    "inferred": "it was concluded, and nobody said it",
    "candidate": "it may be so, and is worth looking into",
    "unresolved": "there are reasons for and against, and it is left open",
}
CARRIES = {"neither": "neither", "to the second": "to_object", "to the first": "to_subject", "both ways": "both"}
MOST_THINGS, MOST_RELATIONS = 12, 16  # in one call
NAME, DESCRIPTION, BECAUSE = 160, 1500, 600
KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}")
SPLIT = "\n"
TYPES = {THING: {"attributes": {name: {"type": "string", "required": name in ("name", "description")} for name in (
    "name", "description", "because", "aliases", "distinct", "grounds", "role")}}}  # what a thing is, is said by its relationships
CATALOGUE = {
    "s-catalogue": ("Semantic System Catalogue", "Where to start. Each entry is a door into one connected web of meaning. Nothing is confined to an entry."),
    "s-domains": ("Domains", "Fields of thought and practice. They overlap, and a thing can belong to several or to none."),
    "s-premises": ("Metaphysical Premises", "What is taken for granted about what there is and what can be reached at all. Being listed here does not make a premise true, nor anybody's belief."),
    "s-standards": ("Epistemological Standards", "By what something is judged to be known or shown, and what each such standard can and cannot establish."),
    "s-meanings": ("Meanings of Relationships and Terms", "Descriptions that several relationships share, and how they differ. A relationship still has its own meaning."),
    "s-kinds": ("Taxonomies and Ontologies", "Kinds, classes and ways of classifying, each for some purpose, and what sort of being things have."),
    "s-cognition": ("Cognitive Capabilities", "The processes by which Abigail thinks things through, and what they are for."),
    "s-participants": ("Participants and Reasoning Agents", "People and models whose statements and understandings are held apart here."),
    "s-regulation": ("Cognitive Regulation", "What deserves attention, what goes first, and why."),
    "s-dissonance": ("Dissonances", "What does not fit together, whether or not anyone is working on it."),
}
ENTRY = "is a way into"


def normalised(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def made(sort: str, *parts) -> str:
    """The same key for the same thing, so that a repeated call adds nothing."""
    return f"{sort}-" + hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16]


def who_key(name: str) -> str:
    return made("s", "who", normalised(name))


def _words(value, name, most, *, optional=False):
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > most:
        raise ValueError(f"{name} needs 1-{most} characters.")
    return value.strip()


class Graph:
    """One mind's things and relationships."""

    def __init__(self, mind):
        from .interactive import ADMIN, MEMORY
        from .optional import MEANINGS

        self.mind, self.admin, self.memory, self.meanings = mind, ADMIN, MEMORY, MEANINGS
        self.tz, self.engine = mind.open()

    # --- finding one thing --------------------------------------------------------------

    def latest(self, kind, key, scope=SCOPE):
        return retention._latest(self.tz, self.engine, self.admin, scope, kind, key)

    def ref(self, text: str, *, held: bool = True):
        """The exact record that a short key or a whole reference names. A key without a revision means it as it now stands."""
        text = str(text).strip()
        if refs.written(text):
            named = refs.parse(text)
            if named.instance not in (None, refs.instance(self.mind)):
                raise ValueError(f"{text[:80]} belongs to another mind.")
            if (named.service, named.kind) not in (("abigail", "memory"), ("abigail", "thing"), ("abigail", "relationship"), ("mahalath", "meaning")):
                raise ValueError(f"{text[:80]} is not a memory, thing, relationship or meaning.")
            text = named.id + (f"@{named.revision}" if named.revision else "")
        key, _, revision = text.partition("@")
        if KEY.fullmatch(key) and (not revision or revision.isdigit()):
            for kind, scope in (("source", self.memory), ("entity", SCOPE), ("relationship", SCOPE), ("entity", self.meanings), ("relationship", self.meanings)):
                now = self.latest(kind, key, scope)
                if now is None:
                    continue
                if revision and not 1 <= int(revision) <= now.revision:
                    raise ValueError(f"{key} has no revision {revision}. The latest is {now.revision}.")
                if held and kind == "source" and self.engine.read(self.admin, now)["text"] == WITHDRAWN:
                    raise ValueError(f"{key} was withdrawn.")
                return self.tz.Ref(kind, key, int(revision)) if revision else now
        raise ValueError(f"{text[:80]!r} is nothing that this mind holds. Use a key that recall, retain, graph_look or graph_keep gave.")

    def entry(self, ref) -> dict:
        return self.engine.read(self.admin, ref)

    def title(self, ref) -> str:
        entry = self.entry(ref)
        if ref.kind == "source":
            record = self.latest("source", retention._record_key(ref.key), retention.UNDERSTANDING)
            if record is None:
                return entry["text"][:NAME]
            return retention._body(self.engine, self.admin, self.tz.Ref("source", record.key, min(ref.revision, record.revision)))["statement"]
        if ref.kind == "relationship":
            return f"“{self.title(self.tz.Ref(*entry['subject']))[:80]}” {self._label(entry)} “{self.title(self.tz.Ref(*entry['object']))[:80]}”"
        said = entry.get("attributes") or {}
        return said.get("name") or (f"{said['label']}: {said['sense']}" if "label" in said else ref.key)

    @staticmethod
    def _label(entry) -> str:
        live = [row for row in entry["accounts"] if row["standing"] != "withdrawn"] or entry["accounts"]
        return live[-1]["label"]

    def named(self, ref) -> dict:
        return {"key": f"{ref.key}@{ref.revision}", "is": self.title(ref)}

    # --- keeping -----------------------------------------------------------------------------

    @property
    def fixed(self) -> set[str]:
        """The places to begin from. They are the same in every mind."""
        return {row[0] for row in CATALOGUE}

    def begun(self) -> bool:
        return self.latest("entity", "s-catalogue") is not None

    def begin(self) -> None:
        """Put the catalogue there, the first time that anything is kept."""
        if self.begun():
            return
        with self.engine.edit(self.admin, self.engine.revision(self.admin, SCOPE)) as change:
            # Tirzah checks the parts of a thing against a declared form. The one relation in it is required there, and is not used.
            change.adopt_contract(SCOPE, change.contract("semantics-things", SCOPE, (self.tz.Rule("unused", THING, THING),), types=TYPES))
            seeds = {key: change.entity(key, SCOPE, THING, attributes={"name": name, "description": about, "because": "It comes with Abigail, and can be reworded."})
                     for key, (name, about) in CATALOGUE.items()}
            for key, seed in seeds.items():
                if key != "s-catalogue":
                    change.relationship(made("r", key, "catalogue"), SCOPE, seed, seeds["s-catalogue"], label=ENTRY,
                                        meaning=f"“{CATALOGUE[key][0]}” is one of the places from which this mind's web of meaning can be entered.",
                                        because="It comes with Abigail.", perspective=ABIGAIL, standing="held")
            for key, about in (("s-premises", "What is assumed about being and access is a field of thought like others, and is examined like others."),
                               ("s-standards", "What counts as showing something is itself open to enquiry.")):
                change.relationship(made("r", key, "domain"), SCOPE, seeds[key], seeds["s-domains"], label="is one of", meaning=about,
                                    because="It comes with Abigail.", perspective=ABIGAIL, standing="held")

    def keep(self, turn: str | None = None, things=(), relationships=(), *, _visible: dict | None = None) -> dict:
        """Keep things and relationships in one change, or say why not. Nothing is kept in part."""
        from .interactive import exclusive_lock

        things, relationships = list(things or []), list(relationships or [])
        if not things and not relationships:
            raise ValueError("Give things, relationships or both.")
        if len(things) > MOST_THINGS or len(relationships) > MOST_RELATIONS:
            raise ValueError(f"At most {MOST_THINGS} things and {MOST_RELATIONS} relationships at once.")
        if not all(isinstance(row, dict) for row in [*things, *relationships]):
            raise ValueError("Each thing and each relationship is an object.")
        with exclusive_lock(self.mind.home / "authority.lock"):
            if self.mind.paused.exists():
                raise ValueError("This mind is paused.")
            visible = _visible or retention._visible_turn(self.mind, turn)
            if visible is None:
                raise ValueError("Use the current turn reference from the trusted prompt hook.")
            self.begin()
            for _ in range(3):
                try:
                    done = _Keeping(self, visible).all(things, relationships)
                    break
                except self.tz.Conflict:  # something else was saved in between, so it is worked out again from what is held now
                    self.tz, self.engine = self.mind.open()
            else:
                raise ValueError("This mind is being changed by something else at this moment. Send it again.")
        if done["status"] == "kept" and turn:
            retention._kept(self.mind, turn)
        changed = [self.ref(key) for key in done.pop("_revised", [])]
        if changed:
            found = self.bears_on(changed, limit=12)
            done["bears_on"] = found["items"]
            if not found["complete"]:
                done["bears_on_is_complete"] = False
        return done

    # --- reading --------------------------------------------------------------------------------

    def told(self, entry: dict, seen=None) -> dict:
        """One relationship in full: its ends and everything that it is held to mean, by whom and where."""
        ends = {side: self.tz.Ref(*entry[side]) for side in ("subject", "object")}
        found = {"relationship": f"{entry['ref'][1]}@{entry['ref'][2]}", "from": self.named(ends["subject"]), "to": self.named(ends["object"]),
                 "means": [self._account(row) for row in entry["accounts"]]}
        if entry["status"] == "retired":
            found["retired_because"] = entry["change"]["because"]
        if entry.get("revised_since"):
            found["changed_since"] = [found["from" if side == "subject" else "to"]["key"] for side in entry["revised_since"]]
        return found

    def _account(self, row) -> dict:
        carries = next(name for name, value in CARRIES.items() if value == row["carries"])
        return {"label": row["label"], "meaning": row["meaning"], "as_understood_by": row["perspective"] or "nobody in particular", "standing": row["standing"],
                **({"in_context": row["context"]} if row["context"] else {}), **({"a_change_carries": carries} if carries != "neither" else {}),
                **({"in_the_sense_of": [self.named(self.tz.Ref(*ref)) for ref in row["uses"]]} if row["uses"] else {}),
                **({"grounds": [f"{ground['ref'][1]}@{ground['ref'][2]}" for ground in row["grounds"]]} if row["grounds"] else {})}

    def relationships(self, ref, *, limit=32, after=None, as_of=None, retired=False) -> dict:
        """The relationships that one thing plays a part in, wherever they are kept."""
        found, more = [], None
        for scope in (SCOPE, self.meanings) if ref.kind == "entity" and self.entry(ref)["scope"] == self.meanings else (SCOPE,):
            page = self.engine.relationships_of(self.admin, scope, ref, limit=limit, after=after, as_of=as_of, include_retired=retired)
            found, more = [*found, *page["relationships"]], more or page["next"]
        return {"rows": found, "next": more}

    def history(self, ref, limit: int = 12) -> list[dict]:
        """How one thing or relationship came to be what it is, newest first, with what was held before."""
        if ref.kind == "relationship":
            return [{"at": row["at"], "did": row["did"], "because": row["because"], "added": row["added"], "changed": row["changed"], "unchanged": row["unchanged"],
                     **({"ends_revised": row["ends_revised"]} if "ends_revised" in row else {}), **({"status": row["status"]} if "status" in row else {})}
                    for row in self.engine.relationship_history(self.admin, ref, limit=limit)]
        if ref.kind == "source":
            record = self.latest("source", retention._record_key(ref.key), retention.UNDERSTANDING)
            return [] if record is None else [
                {"revision": number, "at": body["retained_at"], "says": body["statement"], "by": ABIGAIL if body["attribution"] == "self" else body["attribution"]}
                for number in range(min(record.revision, ref.revision), max(0, min(record.revision, ref.revision) - limit), -1)
                for body in [retention._body(self.engine, self.admin, self.tz.Ref("source", record.key, number))]]
        found = []
        for number in range(ref.revision, max(0, ref.revision - limit), -1):
            entry = self.entry(self.tz.Ref(ref.kind, ref.key, number))
            now = entry.get("attributes") or {}
            before = (self.entry(self.tz.Ref(ref.kind, ref.key, number - 1)).get("attributes") or {}) if number > 1 else {}
            found.append({"revision": number, "at": entry["recorded_at"], "because": now.get("because"), "changed": {
                name: {"before": before.get(name), "after": now.get(name)} for name in sorted({*now, *before} - {"because", "grounds"}) if now.get(name) != before.get(name)}})
        return found

    def bears_on(self, things, *, depth: int = 4, limit: int = 40) -> dict:
        """What a change to these may bear on, through relationships that say so and through what rests on a memory. Each with the way there."""
        found = self.engine.consequences(self.admin, SCOPE, tuple(things), depth=depth, limit=limit)
        rows = []
        for row in found["items"]:
            now = self.latest(*row["thing"], self.memory if row["thing"][0] == "source" else SCOPE) or self.latest(*row["thing"], self.meanings)
            if now is not None:
                rows.append({**self.named(now), "steps": row["depth"], "way": [
                    f"{step['from'][1]} {step['as']} {step['to'][1]}" + (f" (“{step['through']['label']}”, {step['through']['relationship'][1]})" if step.get("through") else "") for step in row["path"]]})
        memories = [ref.key for ref in things if ref.kind == "source"] + [row["key"].split("@")[0] for row in rows if row["key"].startswith("u-")]
        reached = self.engine.store.reaching(memories) if memories else {"complete": True, "items": []}
        known = {row["key"].split("@")[0] for row in rows} | {ref.key for ref in things}
        beyond = [row for row in reached["items"] if row["key"] not in known]
        for row in beyond[:max(0, limit - len(rows))]:
            now = self.latest("source", row["key"], self.memory)
            rows.append({**self.named(now), "steps": row["depth"], "way": [f"{one} is relied on by {other}" for one, other in zip(row["path"], row["path"][1:], strict=False)]})
        return {"items": rows, "complete": found["complete"] and reached["complete"] and len(beyond) + len(found["items"]) <= limit, "not_followed": found["not_followed"]}

    def look(self, ref: str | None = None, find: str | None = None, *, history: bool = False, follow: bool = False, as_of: str | None = None,
             after: str | None = None, limit: int = 16) -> dict:
        """One thing with its relationships, or what some words lead to, or the catalogue."""
        limit = max(1, min(int(limit), 32))
        if ref:
            return self._one(self.ref(ref, held=False), history, follow, moment(as_of), after, limit)
        return self.search(find, limit) if find else self.catalogue()

    def _one(self, ref, history, follow, as_of, after, limit) -> dict:
        if as_of and ref.kind != "source":
            ref = next((self.tz.Ref(ref.kind, ref.key, number) for number in range(ref.revision, 0, -1)
                        if self.entry(self.tz.Ref(ref.kind, ref.key, number))["recorded_at"] <= as_of), None)
            if ref is None:
                raise ValueError("It was not held yet at that time.")
        entry = self.entry(ref)
        now = self.latest(ref.kind, ref.key, entry["scope"])
        found = {**self.named(ref), "sort": self.sort(ref, entry), "current": ref == now}
        if ref.kind == "relationship":
            found |= self.told(entry)
        elif ref.kind == "entity":
            found |= {name: value for name, value in (entry.get("attributes") or {}).items() if name not in ("name", "grounds")}
            if grounds := (entry.get("attributes") or {}).get("grounds"):
                found["grounds"] = grounds.split(SPLIT)
        else:
            from .attention import read

            for row in read(self.mind, [ref.key]):
                found |= {"kind": row["kind"], "from": ABIGAIL if row["attribution"] == "self" else row["attribution"], "context": row.get("context"),
                          "rests_on": [f"{ground[1]}@{ground[2]}" for ground in row["grounds"]], "retained_links": [f"{name.replace('_', ' ')} {target[1]}" for name, target in row["relates"]]}
        page = self.relationships(now if as_of is None else ref, limit=limit, after=after, as_of=as_of)
        found["relationships"] = [self.told(row) for row in page["rows"]]
        if page["next"]:
            found["more_after"] = page["next"]
        if history:
            found["history"] = self.history(ref)
        if follow:
            found["a_change_bears_on"] = self.bears_on([now])
        if as_of:
            found["as_of"] = as_of
        return found

    def sort(self, ref, entry=None) -> str:
        entry = entry or self.entry(ref)
        return ("memory" if ref.kind == "source" else "relationship" if ref.kind == "relationship" else "meaning of a term" if entry["scope"] == self.meanings
                else "catalogue entry" if ref.key in CATALOGUE else "thing")

    def search(self, text: str, limit: int = 16) -> dict:
        """What some words lead to, whatever it is and wherever it hangs. An entry of the catalogue never narrows this."""
        from .attention import read, words
        from .briefing import _pertinent

        asked = words(text)
        if not asked:
            raise ValueError("Use words that tell this subject from others.")
        with self.engine.store.indexed() as index:
            rows = [*index.named(SCOPE, asked, limit), *index.named(self.meanings, asked, limit)]
        rows = sorted(rows, key=lambda row: -row[3])[:limit]
        found = []
        for kind, key, revision, _ in rows:
            ref = self.tz.Ref(kind, key, revision)
            entry = self.entry(ref)
            if entry.get("status") == "retired":
                continue
            found.append({**self.named(ref), "sort": self.sort(ref, entry), **({"description": said} if (said := (entry.get("attributes") or {}).get("description")) else {})})
        memories = [{"key": f"{row['key']}@{row['revision']}", "is": row["statement"], "sort": f"memory: {row['kind']}", "from": ABIGAIL if row["attribution"] == "self" else row["attribution"]}
                    for row in read(self.mind, _pertinent(self.mind, text, limit))]
        return {"about": text, "in_the_graph": found, "memories": memories, "note": "Found by shared words. The same meaning in other words can be missed."}

    def catalogue(self) -> dict:
        """The doors, each with how much is directly behind it."""
        if not self.begun():
            return {"catalogue": [{"key": key, "is": name, "description": about, "directly_related": 0} for key, (name, about) in CATALOGUE.items() if key != "s-catalogue"],
                    "note": "Nothing has been related yet in this mind. What it holds so far are memories. The catalogue is put there with the first thing that is kept."}
        found = []
        for key in CATALOGUE:
            ref = self.latest("entity", key)
            if key == "s-catalogue" or ref is None:
                continue
            page = self.relationships(ref, limit=32)
            others = [row for row in page["rows"] if "s-catalogue" not in (row["subject"][1], row["object"][1])]
            said = self.entry(ref)["attributes"]
            found.append({**self.named(ref), "description": said["description"], "directly_related": len(others), **({"or_more": True} if page["next"] else {})})
        return {"catalogue": found, "note": "Doors into one web, and not its parts. Whatever has no relationship to any of them is found by its words, and through what it is related to."}


def moment(text: str | None) -> str | None:
    """A time as Tirzah writes it, from a date or a time."""
    if not text:
        return None
    try:
        found = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Give a time such as 2026-12-31 or 2026-12-31T12:00:00Z.") from None
    if len(text) <= 10:
        found = found.replace(hour=23, minute=59, second=59, microsecond=999999)
    return (found if found.tzinfo else found.replace(tzinfo=UTC)).astimezone(UTC).isoformat()


class _Keeping:
    """One call of ``keep``: names are settled first, then everything is written together."""

    def __init__(self, graph: Graph, visible: dict):
        self.graph, self.visible = graph, visible
        self.tz, self.engine, self.mind = graph.tz, graph.engine, graph.mind
        self.local: dict[str, object] = {}
        self.kept, self.revised, self.beside, self.wrote = {}, [], [], False
        self.people: set[str] = set()
        self.change = None

    def all(self, things, relationships) -> dict:
        expected = self.engine.revision(self.graph.admin, SCOPE)
        if doubt := self._resembling(things):
            return {"status": "which?", "resembles": doubt, "reason": "Nothing was kept. This mind already holds something by that name. Give its key to add to it or put it "
                    "right, or say in distinct_because how this differs."}
        with self.engine.edit(self.graph.admin, expected) as change:
            self.change = change
            for row in things:
                self._thing(row)
            for row in relationships:
                self._relationship(row)
        return {"status": "kept" if self.wrote else "unchanged", "keys": self.kept, **({"beside": self.beside} if self.beside else {}), "_revised": self.revised}

    def _resembling(self, things) -> list[dict]:
        from .attention import words

        found = []
        for row in things:
            if row.get("key") or row.get("distinct_because") or not isinstance(row.get("name"), str):
                continue
            wanted = normalised(row["name"])
            with self.engine.store.indexed() as index:
                near = index.named(SCOPE, words(row["name"]) or {wanted}, 32)
            for kind, key, revision, _ in near:
                if kind != "entity":
                    continue
                said = self.graph.entry(self.tz.Ref(kind, key, revision))["attributes"]
                if wanted in {normalised(text) for text in [said["name"], *(said.get("aliases") or "").split(SPLIT)]} and normalised(row.get("description") or "") != normalised(said["description"]):
                    found.append({"key": f"{key}@{revision}", "is": said["name"], "description": said["description"]})
        return found

    # --- things ---

    def _thing(self, row) -> None:
        unknown = set(row) - {"as", "key", "name", "description", "aliases", "because", "grounds", "distinct_because", "_key", "_role"}
        if unknown:
            raise ValueError(f"A thing has no {', '.join(sorted(unknown))}. How it stands to others is said by relationships.")
        because = _words(row.get("because"), "because", BECAUSE)
        prior = self.graph.ref(row["key"]) if row.get("key") else None
        if prior is not None and (prior.kind != "entity" or self.graph.entry(prior)["scope"] != SCOPE):
            raise ValueError(f"{row['key']} is not a thing of this graph. A memory is put right with retain, and the meaning of a term with define.")
        held = (self.graph.entry(prior)["attributes"] if prior else {})
        if prior is not None and prior != self.graph.latest("entity", prior.key):
            raise ValueError(f"{row['key']} has changed since. It is now {self.graph.latest('entity', prior.key).revision}. Read it first.")
        name = _words(row.get("name", held.get("name")), "name", NAME)
        about = _words(row.get("description", held.get("description")), "description", DESCRIPTION)
        aliases = row.get("aliases")
        if aliases is not None and (not isinstance(aliases, list) or not all(isinstance(text, str) and text.strip() for text in aliases)):
            raise ValueError("aliases is a list of names.")
        said = {"name": name, "description": about, "because": because, "aliases": SPLIT.join(dict.fromkeys(text.strip() for text in aliases)) if aliases is not None else held.get("aliases")}
        if held.get("role"):
            said["role"] = held["role"]
        elif row.get("_role"):
            said["role"] = row["_role"]
        if row.get("distinct_because"):
            said["distinct"] = _words(row["distinct_because"], "distinct_because", BECAUSE)
        elif held.get("distinct"):
            said["distinct"] = held["distinct"]
        said["grounds"] = SPLIT.join(dict.fromkeys([*filter(None, (held.get("grounds") or "").split(SPLIT)), *(f"{ref.key}@{ref.revision}" for ref in self._grounds(row.get("grounds")))][-16:])) or None
        said = {name: value for name, value in said.items() if value}
        key = prior.key if prior else row.get("_key") or made("s", normalised(name), normalised(about))
        prior = prior or self.graph.latest("entity", key)
        if prior is not None and all((self.graph.entry(prior)["attributes"]).get(part) == said.get(part) for part in ("name", "description", "aliases")):
            ref = prior  # it says nothing new
        else:
            ref = self.change.entity(key, SCOPE, THING, attributes=said, prior=prior)
            self.wrote = True
            if prior is not None:
                self.revised.append(key)
        self._called(row, name, ref)

    def _called(self, row, name, ref) -> None:
        for text in filter(None, (row.get("as"), name)):
            if self.local.get(text, ref) != ref and text == row.get("as"):
                raise ValueError(f"Two things here are called {text!r}.")
            self.local[text] = ref
        self.kept[row.get("as") or name] = f"{ref.key}@{ref.revision}"

    def _end(self, text, what):
        """One end of a relationship: something named in this call, a person or model, or anything that is held."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{what} names a thing: its key, what 'as' calls it here, or who:NAME for a person or model.")
        text = text.strip()
        if text in self.local:
            return self.local[text]
        if text.startswith("who:"):
            return self._who(text[4:])
        if text == "speaker":
            if not self.visible.get("speaker"):
                raise ValueError("Nobody is named as the speaker here.")
            return self._who(self.visible["speaker"])
        if text in ("self", "abigail", ABIGAIL):
            return self._who(ABIGAIL)
        return self.graph.ref(text)

    def _who(self, name):
        name = _words(name, "A person or model", 80)
        key = who_key(name)
        if key not in self.local:
            ref = self.graph.latest("entity", key)
            if ref is None:
                ref = self.change.entity(key, SCOPE, THING, attributes={"name": name, "description": f"{name}, whose statements and understanding are held apart from those of others.",
                                                                       "because": "Named in what was kept.", "role": "participant"})
                self.people.add(key)
                self.wrote = True
                self.change.relationship(made("r", key, "participant"), SCOPE, ref, self.graph.latest("entity", "s-participants"), label="is one of",
                                         meaning=f"{name} takes part in what this mind understands, or is spoken of as holding a view.", because="Named in what was kept.",
                                         perspective=ABIGAIL, standing="held")
            self.local[key] = ref
        return self.local[key]

    def _grounds(self, given) -> list:
        """What something rests on. In answering a message, what was just retained from it counts unless something else is named."""
        from .attention import of_turn

        if given is not None and (not isinstance(given, list) or not all(isinstance(item, str) for item in given)):
            raise ValueError("grounds is a list of keys.")
        found = []
        for item in ["this turn", *self.visible.get("about", [])] if given is None else given:
            if item == "this turn":
                found += [self.graph.latest("source", row["key"], self.graph.memory) for row in of_turn(self.mind, self.visible)]
            else:
                found.append(self.local.get(item) or self.graph.ref(item))
        return list(dict.fromkeys(found))[:12]

    # --- relationships ---

    def _relationship(self, row) -> None:
        unknown = set(row) - {"as", "key", "from", "to", "label", "meaning", "because", "context", "holder", "quote", "standing", "how_sure", "carries", "uses", "grounds", "do", "_key"}
        if unknown:
            raise ValueError(f"A relationship has no {', '.join(sorted(unknown))}.")
        because, do = _words(row.get("because"), "because", BECAUSE), row.get("do", "say")
        prior = self.graph.ref(row["key"]) if row.get("key") else None
        if prior is not None and (prior.kind != "relationship" or self.graph.entry(prior)["scope"] != SCOPE):
            raise ValueError(f"{row['key']} is not a relationship of this graph.")
        if prior is not None and prior != self.graph.latest("relationship", prior.key):
            raise ValueError(f"{row['key']} has changed since. Read it first.")
        if do not in ("say", "withdraw", "retire") or do != "say" and prior is None:
            raise ValueError("do is say, withdraw or retire. The last two need the key of a relationship.")
        grounds = self._grounds(row.get("grounds"))
        context = _words(row.get("context"), "context", 1000, optional=True)
        if do == "retire":
            if any(account["perspective"] not in (None, ABIGAIL) and account["standing"] != "withdrawn" for account in self.graph.entry(prior)["accounts"]):
                raise ValueError("Somebody else still understands it so. Withdraw your own account, and leave theirs.")
            return self._wrote(row, self.change.retire_relationship(prior, because=because), True)
        perspective, standing = self._holder(row, grounds)
        if do == "withdraw":
            return self._wrote(row, self.change.withdraw_account(prior, because=because, context=context, perspective=perspective), True)
        held = self.graph.entry(prior) if prior else None
        subject, object_ = (self._end(row.get(name), name) if row.get(name) or not held else self.graph.latest(held[side][0], held[side][1], self._scope(held[side])) for name, side in (("from", "subject"), ("to", "object")))
        self._about_somebody(row, (subject, object_), perspective, standing)
        label, meaning = _words(row.get("label"), "label", 240), _words(row.get("meaning"), "meaning", 4000)
        if normalised(label) == normalised(meaning):
            raise ValueError("The meaning says what this relationship is between these two, and not only its label again.")
        if row.get("how_sure"):
            meaning += f" How sure: {_words(row['how_sure'], 'how_sure', 600)}"
        if (carries := row.get("carries", "neither")) not in CARRIES:
            raise ValueError("carries is one of: " + ", ".join(CARRIES))
        uses = [self._end(text, "uses") for text in row.get("uses") or []]
        key = prior.key if prior else row.get("_key") or made("r", subject.key, object_.key, normalised(label), normalised(meaning), context or "", perspective)
        prior = prior or self.graph.latest("relationship", key)
        account = {"context": context, "perspective": perspective, "label": label, "meaning": meaning, "standing": standing, "carries": CARRIES[carries],
                   "uses": [ref.data() for ref in uses]}
        if prior is not None and (held := self.graph.entry(prior))["status"] == "active" and any(
                all(one[part] == account[part] for part in account) and {tuple(ground["ref"]) for ground in one["grounds"]} >= {tuple(ref.data()) for ref in grounds} for one in held["accounts"]):
            self.kept[row.get("as") or key] = f"{key}@{prior.revision}"
            self.local[row.get("as") or key] = prior
            return None
        if prior is None:
            self._between(subject, object_, key)
        ref = self.change.relationship(key, SCOPE, subject, object_, label=label, meaning=meaning, because=because, context=context, perspective=perspective, standing=standing,
                                       carries=CARRIES[carries], uses=tuple(uses), grounds=tuple(grounds), prior=prior)
        return self._wrote(row, ref, prior is not None)

    def _scope(self, ref) -> str:
        return self.graph.memory if ref[0] == "source" else self.graph.entry(self.tz.Ref(*ref))["scope"]

    def _wrote(self, row, ref, revised) -> None:
        self.wrote = True
        self.local[row.get("as") or ref.key] = ref
        self.kept[row.get("as") or ref.key] = f"{ref.key}@{ref.revision}"
        if revised:
            self.revised.append(ref.key)

    def _between(self, subject, object_, key) -> None:
        """Name what already joins these two, so that a further relationship is meant and not an oversight."""
        if not (self._committed(subject) and self._committed(object_)):
            return
        for entry in self.graph.relationships(self.graph.ref(subject.key, held=False), limit=32)["rows"]:
            if {entry["subject"][1], entry["object"][1]} == {subject.key, object_.key} and entry["ref"][1] != key and len(self.beside) < 6:
                self.beside.append({"relationship": f"{entry['ref'][1]}@{entry['ref'][2]}", "label": self.graph._label(entry),
                                    "note": "It already joins these two. If this only puts it otherwise, give its key next time."})

    def _holder(self, row, grounds) -> tuple[str, str]:
        """Whose understanding this is. That somebody else holds it needs their words, now or in a memory."""
        from .exchange import heard

        holder, quote = str(row.get("holder") or "self").strip(), row.get("quote")
        standing = row.get("standing")
        if standing is not None and standing not in STANDINGS:
            raise ValueError("standing is one of: " + ", ".join(STANDINGS))
        if holder.casefold() in retention.SELF:
            if standing == "stated":
                raise ValueError("What you hold yourself is held, inferred, a candidate or unresolved. 'stated' is for the words of somebody else.")
            return ABIGAIL, standing or "inferred"
        if standing not in (None, "stated"):
            raise ValueError("What you infer about somebody else is your own understanding. Leave out holder, and say how_sure you are.")
        if quote:
            visible = heard(self.visible, quote, holder)
            if quote in visible.get("text", "") and visible.get("speaker") and (holder.casefold() in retention.SPEAKER or holder.casefold() == visible["speaker"].casefold()):
                return visible["speaker"], "stated"
            raise ValueError("Quote their exact words from this message.")
        if holder.casefold() in retention.SPEAKER:
            holder = self.visible.get("speaker") or ""
        for ref in grounds:
            if ref.kind != "source" or (record := self.graph.latest("source", retention._record_key(ref.key), retention.UNDERSTANDING)) is None:
                continue
            said = retention._body(self.engine, self.graph.admin, record)["attribution"]
            if holder and said and said.casefold() == holder.casefold():
                return said, "stated"
        raise ValueError(f"That {holder or 'somebody else'} holds this needs their exact words in quote, or a memory of what they said among the grounds. If you only think so, leave out holder.")

    def _about_somebody(self, row, ends, perspective, standing) -> None:
        """What Abigail thinks that a person or a model takes for granted is never recorded as if they had said it."""
        if perspective == ABIGAIL and any(map(self._is_somebody, ends)) and (standing == "held" or not row.get("how_sure")):
            raise ValueError("This says something of a person or model that they did not say themselves. Use standing inferred, candidate or unresolved, and say how_sure "
                             "you are and what would show otherwise.")

    def _is_somebody(self, ref) -> bool:
        if ref.kind != "entity" or ref.key == who_key(ABIGAIL):
            return False
        return ref.key in self.people or self._committed(ref) and (self.graph.entry(ref).get("attributes") or {}).get("role") == "participant"

    def _committed(self, ref) -> bool:
        """Whether this revision was there before this call."""
        return ref.revision <= self.engine.store.count(ref.kind, ref.key)


GUIDANCE = """
What you retain are memories: what was stated, concluded or asked. Beside them is a graph of what things mean and how they stand to each other. Use graph_keep when the
relationship itself matters: a distinction, a dependence, what a position takes for granted, a kind, a field of thought, or two things that were run together. Say in 'meaning' what this
relationship is between these two, and not only what sort it is. Two things can be related in several ways. When understanding changes, revise the relationship in the context where
it changed, and leave the others. A memory is not a conceptual unit of value merely by being kept, and a proposition is not true by being in the graph. graph_look shows one thing with what it
is related to, how that came about, and what a change to it bears on. mind_describe says what this mind holds, in counted units, what changed, and with 'literacy' what each word here means:
read that before you explain this mind or its structure to anybody. What you think somebody takes for granted is your inference about them, and never their statement."""


def tools(capability, mind) -> tuple[list, dict]:
    """The two graph tools for the native host."""
    text, flag = {"type": "string"}, {"type": "boolean"}
    several = {"type": "array", "items": text}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    end = "A key, the 'as' of a thing in this call, 'speaker', or who:NAME for a person or model"
    declared = [
        capability("graph_keep", "Keep things and relationships that matter in what this mind understands, in one step. Nothing is kept in part. A relationship has a meaning of its own, "
                   "and can join memories, things, meanings and other relationships.", input_schema=schema(["turn"], turn=text, things={"type": "array", "items": schema(
                       ["name", "description", "because"], **{"as": {"type": "string", "description": "What to call it within this call"}, "key": {"type": "string", "description": "To revise one"}, "name": text,
                                                              "description": {"type": "string", "description": "What it is, in a sentence or two"}, "aliases": several, "because": text, "grounds": several,
                                                              "distinct_because": {"type": "string", "description": "How it differs from another of that name"}})},
                       relationships={"type": "array", "items": schema(["because"], **{
                           "as": text, "key": {"type": "string", "description": "To revise one, or to say what it means in a further context. Its other meanings stay"},
                           "from": {"type": "string", "description": end}, "to": {"type": "string", "description": end},
                           "label": {"type": "string", "description": "How it reads from the first to the second, in your own words"},
                           "meaning": {"type": "string", "description": "What this relationship is between these two, in full"}, "because": {"type": "string", "description": "Why you say so, or why it changed"},
                           "context": {"type": "string", "description": "Where this meaning holds, if not everywhere"},
                           "holder": {"type": "string", "description": "Whose understanding it is: self (usual), 'speaker' or a name. Another's needs their quote, or their memory in grounds"}, "quote": text,
                           "standing": {"type": "string", "enum": list(STANDINGS)}, "how_sure": {"type": "string", "description": "In words. Needed for what you infer about somebody"},
                           "carries": {"type": "string", "enum": list(CARRIES), "description": "Whether a change at one end bears on the other"},
                           "uses": {**several, "description": "Meanings or things whose exact sense the wording relies on"},
                           "grounds": {**several, "description": "Keys of what it rests on. Usually what was just retained is enough, and then leave this out"},
                           "do": {"type": "string", "enum": ["say", "withdraw", "retire"]}})})),
        capability("graph_look", "Look at the web of meaning. Without arguments: the catalogue. find: whatever some words lead to. ref: one memory, thing, relationship or meaning, with what it is related to.",
                   input_schema=schema([], ref=text, find=text, history={**flag, "description": "How it came to be what it is, with what was held before"},
                                       follow={**flag, "description": "What a change to it bears on, with the way there"}, as_of={"type": "string", "description": "As it stood then"}, after=text, limit={"type": "integer"})),
    ]

    def call(name):
        def act(**arguments):
            try:
                own = [key for row in (arguments, *(arguments.get("things") or []), *(arguments.get("relationships") or [])) if isinstance(row, dict) for key in row if key.startswith("_")]
                if own:
                    raise ValueError(f"There is no {own[0]}.")
                return getattr(Graph(mind), name)(**arguments)
            except (ValueError, TypeError) as error:
                return {"status": "refused", "reason": str(error)[:600]}
            except Exception as error:
                if type(error).__name__ not in ("Bounds", "ContractViolation", "Unavailable", "Conflict"):
                    raise
                return {"status": "refused", "reason": f"{type(error).__name__}: {error}"[:600]}
        return act

    return declared, {"abigail.graph_keep": call("keep"), "abigail.graph_look": call("look")}
