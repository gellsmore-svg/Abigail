"""What this mind can truly say about itself: what it holds, in units that are defined, and what changed between two points.

Every number is counted when it is asked for, in the store that owns what is counted, and comes with what was counted and what was not.
How much a briefing holds is another matter: a briefing is a selection of text for one reader, and says nothing of the size of a mind.
"""

from __future__ import annotations

import subprocess
from importlib import resources
from pathlib import Path

from . import __version__, exchange, minds, retention, suppliers, tasks
from .graph import ABIGAIL, CATALOGUE, SCOPE, Graph, moment, normalised

LOOKED_AT = 5000  # relationships, at most, that one description reads
SHOWN = 40
UNIT_OF_VALUE = {"conceptual unit of value", "conceptual units of value", "cuv", "cuvs"}


def literacy() -> str:
    """The skill that explains the words used here. It is the same text for every model."""
    return resources.files("abigail").joinpath("data/semantic-literacy.md").read_text(encoding="utf-8")


class SelfDescription:
    def __init__(self, mind):
        self.mind, self.graph = mind, Graph(mind)
        self.tz, self.engine, self.store = self.graph.tz, self.graph.engine, self.graph.engine.store

    def describe(self, part: str = "measures", since: str | None = None, until: str | None = None) -> dict | str:
        if part not in PARTS:
            raise ValueError("part is one of: " + ", ".join(PARTS))
        if part == "literacy":
            return {"literacy": literacy()}
        return self.changes(since, until) if part == "changes" else getattr(self, part)()

    # --- how much of what ------------------------------------------------------------------------

    def _relationships(self) -> tuple[list[dict], bool]:
        keys = self.store.keys("relationship", SCOPE)
        return [self.store.entry("relationship", key, self.store.count("relationship", key)) for key in keys[:LOOKED_AT]], len(keys) <= LOOKED_AT

    def measures(self) -> dict:
        """Counts, each with what is counted, where, and what it leaves out."""
        with self.store.reading():
            with self.store.indexed() as index:
                counted, sorts, memory_revisions = index.counted(), index.sorts(), index.revisions(retention.UNDERSTANDING, "source")
                things, thing_revisions = index.keys("entity", SCOPE), index.revisions(SCOPE, "entity")
                relationship_revisions = index.revisions(SCOPE, "relationship")
            related, whole = self._relationships()
            live = [row for row in related if row["status"] != "retired"]
            position = self.store.position()
            units = self._units(sorts, things, live)
        accounts = [account for row in live for account in row["accounts"]]
        holding = [account for account in accounts if account["standing"] != "withdrawn"]
        joined = {ref[1] for row in live for ref in (row["subject"], row["object"])}
        plain = [key for key in things if key not in CATALOGUE]

        def under(entry):
            return {(row["subject"] if row["object"][1] == entry else row["object"])[1] for row in live if entry in (row["subject"][1], row["object"][1])} - set(CATALOGUE)

        kinds = under("s-kinds")
        classified = {row["subject"][1] for row in live if row["object"][1] in kinds and row["subject"][1] not in kinds}
        meanings = sum(number for (scope, kind, _), number in counted.items() if scope == self.graph.meanings and kind == "entity")
        rows = [
            _row("memories", sum(sorts.values()), "Statements, conclusions, questions and the like that were retained and not withdrawn. Each is one identity, however often it was revised.",
                 "Abigail's records in Tirzah", {"by_kind": sorts, "revisions": memory_revisions}),
            _row("things", len(plain), "Named things in the graph: concepts, positions, premises, fields, kinds, people and models. The entries of the catalogue are not counted.",
                 "Tirzah, scope 'semantics'", {"revisions": thing_revisions, "without_any_relationship": len([key for key in plain if key not in joined])}),
            _row("relationships", len(live), "Relationships that have an identity and a meaning of their own, and were not retired. Several can join the same two things.",
                 "Tirzah, scope 'semantics'", {"retired": len(related) - len(live), "revisions": relationship_revisions, "about_another_relationship": sum("relationship" in (row["subject"][0], row["object"][0]) for row in live)}),
            _row("meanings of relationships", len(holding), "What a relationship is held to mean in one context by one party. One relationship can have several, and withdrawn ones are not counted.",
                 "Tirzah, scope 'semantics'", {"withdrawn": len(accounts) - len(holding), "held_by": _spread(row["perspective"] or "nobody in particular" for row in holding),
                                               "standing": _spread(row["standing"] for row in holding)}),
            _row("retained links between memories", sum(number for (scope, kind, _), number in counted.items() if scope == self.graph.memory and kind == "assertion"),
                 "Links of six fixed sorts, such as supports or answers, given when a memory was kept. They have no meaning of their own beyond their sort.", "Tirzah, scope 'memory'"),
            _row("meanings of terms", meanings, "Senses of words and expressions, each with its own history. Most descriptions of relationships are not among them, since a relationship can say what it means itself.",
                 "Mahalath's records in Tirzah"),
            _row("domains", len(under("s-domains") - {"s-premises", "s-standards"}), "Things related to the entry Domains. Parts of an imported book or conversation are not domains.", "Tirzah, scope 'semantics'"),
            _row("metaphysical premises", len(under("s-premises")), "Things related to that entry. Most are inferred, and none is recorded as true.", "Tirzah, scope 'semantics'"),
            _row("epistemological standards", len(under("s-standards")), "Things related to that entry.", "Tirzah, scope 'semantics'"),
            _row("dissonances", sorts.get("dissonance", 0) + len(under("s-dissonance")), "Memories of the kind dissonance, and whatever is related to the entry Dissonances. One matter can be counted in both ways.",
                 "Abigail's records and the graph", {"memories": sorts.get("dissonance", 0), "in_the_graph": len(under("s-dissonance"))}),
            _row("things given a kind", len(classified), "Things related to a kind that hangs from the entry Taxonomies and Ontologies. The others are unclassified here, which is a gap and not a fault.",
                 "Tirzah, scope 'semantics'", {"kinds": len(kinds), "not_classified": len([key for key in plain if key not in classified and key not in kinds])}),
            _row("participants and models", len(under("s-participants")), "People and models that the graph names as holding a view.", "Tirzah, scope 'semantics'"),
            units,
            *self._work(),
        ]
        return {"mind": minds.name_of(self.mind), "remembers": retention.settings(self.mind).get("domain"), "at": {"change": position["revision"], "time": exchange._now()},
                "measures": rows, "complete": whole,
                "how_counted": "Counted now. Where the owner's records are many, a derived index is used that follows them change by change. 'abigail semantics recount' counts them again from the records alone.",
                "not_measured": "How good, true or coherent any of this is. More of it is not better. The length of an export or briefing is not a measure of any of these."}

    def _units(self, sorts, things, live) -> dict:
        """Conceptual units of value: only what somebody has described as one."""
        def names(key):
            said = self.store.entry("entity", key, self.store.count("entity", key))["attributes"]
            return {normalised(text) for text in [said["name"], *(said.get("aliases") or "").split("\n")]}

        named = [key for key in things if names(key) & UNIT_OF_VALUE]
        marked = {row["subject"][1] for row in live if row["object"][1] in named}
        return _row("conceptual units of value (CUVs)", len(marked), "Things or memories that were expressly related to the concept of a conceptual unit of value.", "Tirzah, scope 'semantics'", {
            "note": f"{sum(sorts.values())} memories are held, and nobody has said of the others whether they are units of value. A memory is not one merely by being kept."})

    def _work(self) -> list[dict]:
        from . import cognition

        found = [_row("cognitive undertakings", len(kept := cognition.Cognition(self.mind).listing()), "Applications of a process to one matter, each carried on over any number of sessions.", "Abigail's records, in Deborah's form",
                      {"by_state": _spread(row["state"] for row in kept)})]
        if tasks.begun(self.mind) and tasks.root(self.mind):
            work = tasks.open_tasks(self.mind)
            with work.still():
                found.append(_row("tasks", len(work.held["tasks"]), "Pieces of work, whoever they are for. A suggestion counts, and is not a commitment.", "Jethro", {"by_standing": _spread(map(work.standing, work.held["tasks"]))}))
        found.append(_row("conversations taken in", len(exchange.conversations(self.mind)), "Conversations imported from elsewhere. Their text is evidence, and the pieces it is read in are neither memories nor domains.", "Abigail's records"))
        return found

    def recount(self) -> dict:
        """The same numbers of records from the log alone, without the index. It reads every record's name."""
        found: dict = {}
        with self.store.reading():
            for row in self.store.log.query_entities("mind", entity_type="record", limit=None).rows:
                kind, key = row["payload"]["kind"], row["payload"]["key"]
                entry = self.store.entry(kind, key, self.store.count(kind, key))
                name = (entry["scope"], kind, entry.get("status") or "")
                found[name] = found.get(name, 0) + 1
            with self.store.indexed() as index:
                derived = index.counted()
        return {"agrees": found == derived, "records": [{"scope": scope, "kind": kind, **({"status": status} if status else {}), "count": number} for (scope, kind, status), number in sorted(found.items())]}

    # --- what it can do ------------------------------------------------------------------------------

    def capabilities(self) -> dict:
        """What is there to be used, seen from what is installed and declared, and not from what is planned."""
        from . import cognition, everyday, worker

        roots, found = self.mind.configured().get("suppliers", {}), []
        what = {"tirzah": "keeps every record, revision and relationship, and follows what a change bears on", "mahalath": "keeps the senses of terms apart", "milcah": "checks reasoning, and that every side of a dispute was examined alike",
                "deborah": "gives the form of cognitive processes, and carries them on over sessions", "jethro": "keeps tasks, whose they are, and what goes before what", "keturah": "describes tools and references"}
        for name in suppliers.RUNTIME:
            try:
                here = bool(roots.get(name)) and suppliers.state(Path(roots[name])) == (suppliers.revision(name), True)
            except (OSError, ValueError, subprocess.SubprocessError):
                here = False
            found.append({"supplier": name, "does": what.get(name, ""), "at": suppliers.revision(name)[:12], "usable_here": here})
        chosen = worker.settings(self.mind)
        return {"abigail": __version__, "suppliers": found, "tools_without_asking": [f"abigail.{name}" for name in everyday.allowed(self.mind)] if retention.settings(self.mind).get("enabled") else [],
                "processes": [{"id": row["id"], "revision": row["revision"], "for": row["purpose"], "adapted_here": row["adapted"]} for row in cognition.Cognition(self.mind).processes()],
                "by_itself": {"thinks": "as often as there is something to think about, without a limit" if chosen["think_a_day"] is None else f"at most {chosen['think_a_day']} sessions a day" if chosen["think_a_day"] else "only when a session is opened or 'abigail think' is run", "takes_in_conversations": chosen["on"], "running_now": worker.running(self.mind)},
                "limits": ["Things are found by shared words. The same meaning in other words can be missed.", "What a session does not keep is lost with it.", "No capability here shows that a conclusion is true.",
                           "The model that thinks is a guest. Its own weights are not changed by anything kept here."]}

    def sample(self) -> dict:
        """A few real records of each sort and how they are joined, so that the structure can be seen and not only described."""
        rows, _ = self._relationships()
        chosen = sorted((row for row in rows if row["status"] != "retired" and not {row["subject"][1], row["object"][1]} & set(CATALOGUE)),
                        key=lambda row: ("relationship" not in (row["subject"][0], row["object"][0]), -len(row["accounts"]), -row["ref"][2]))[:4]
        from .attention import lately

        return {"relationships": [self.graph.told(row) for row in chosen], "memories": [
            {"key": f"{row['key']}@{row['revision']}", "says": row["statement"], "kind": row["kind"], "from": ABIGAIL if row["attribution"] == "self" else row["attribution"],
             "rests_on": [ref[1] for ref in row["grounds"]]} for row in lately(self.mind, 4)], "note": "Real records of this mind, and only a few of them."}

    # --- what changed ----------------------------------------------------------------------------------

    def _at(self, number: int) -> str:
        """When a change was saved."""
        for kind, key, revision in self.store.changes(number - 1)[0]["refs"] if number else []:
            return self.store.entry(kind, key, revision)["recorded_at"]
        return ""

    def point(self, text: str | None, usual: int) -> int:
        """The change that a number or a time names: the last one saved by then."""
        now = self.store.revision()
        if not text:
            return usual
        if str(text).isdigit():
            return min(int(text), now)
        wanted, low, high = moment(text), 0, now
        while low < high:  # times do not go back, except when a clock was put back
            middle = (low + high + 1) // 2
            low, high = (middle, high) if self._at(middle) <= wanted else (low, middle - 1)
        return low

    def changes(self, since: str | None = None, until: str | None = None) -> dict:
        """What was added, revised and withdrawn between two points, with what it was before, why, and what that bears on."""
        with self.store.reading():
            now = self.store.revision()
            end = self.point(until, now)
            start = self.point(f"{since}T00:00:00Z" if since and len(since) == 10 and not since.isdigit() else since, max(0, end - 20))  # a day counts from its beginning
            if start > end:
                raise ValueError("The first point is later than the second.")
            window = [row for row in self.store.changes(start) if row["revision"] <= end]
            first, last, by = {}, {}, []
            for change in window:
                if change.get("by") and change["by"] not in by:
                    by.append(change["by"])
                for kind, key, revision in change["refs"]:
                    first.setdefault((kind, key), revision)
                    last[kind, key] = revision
            found = {name: [] for name in ("memories_added", "memories_changed", "memories_withdrawn", "things_added", "things_changed", "relationships_added", "relationships_changed", "terms")}
            moved = []
            for (kind, key), revision in last.items():
                entry = self.store.entry(kind, key, revision)
                before = first[kind, key] - 1
                if kind == "source" and entry["scope"] == retention.UNDERSTANDING and key.endswith("-record"):
                    self._memory(found, key, revision, before, moved)
                elif kind == "entity" and entry["scope"] in (SCOPE, self.graph.meanings) and key not in CATALOGUE:
                    self._thing(found, key, revision, before, entry, moved)
                elif kind == "relationship" and entry["scope"] == SCOPE and "s-catalogue" not in (entry["subject"][1], entry["object"][1]):
                    self._related(found, key, revision, before, entry, moved)
        reached = self.graph.bears_on(moved[:32]) if moved else {"items": [], "complete": True}
        counts = {name: len(rows) for name, rows in found.items()}
        return {"from_change": start, "to_change": end, **({"from": self._at(start)} if start else {}), **({"to": self._at(end)} if end else {}), "counts": counts, "reasoned_with": by or "not recorded",
                **{name: rows[:SHOWN] for name, rows in found.items() if rows}, "may_bear_on": reached["items"], "may_bear_on_is_complete": reached["complete"] and len(moved) <= 32,
                **({"work": work} if (work := self._worked(start, end)) else {}), "all_shown": all(number <= SHOWN for number in counts.values()),
                "unchanged": "Everything that is not named here is as it was."}

    def _memory(self, found, key, revision, before, moved) -> None:
        name = key.removesuffix("-record")
        body = retention._body(self.engine, self.graph.admin, self.tz.Ref("source", key, revision))
        row = {"key": f"{name}@{revision}", "says": body["statement"], "kind": body["kind"], "from": ABIGAIL if body["attribution"] == "self" else body["attribution"]}
        earlier = retention._body(self.engine, self.graph.admin, self.tz.Ref("source", key, before)) if before else None
        if body.get("withdrawn"):
            found["memories_withdrawn"].append({"key": row["key"]})
        elif earlier is None:
            found["memories_added"].append(row)
        else:
            parts = {part: {"before": earlier.get(part), "after": body.get(part)} for part in ("statement", "context", "kind") if earlier.get(part) != body.get(part)}
            grounds = [f"{ref[1]}@{ref[2]}" for ref in body["grounds"] if ref not in earlier["grounds"]]
            found["memories_changed"].append({**row, "changes": parts or "said again, or on further grounds", **({"further_grounds": grounds} if grounds else {})})
            if parts and (now := self.graph.latest("source", name, self.graph.memory)):
                moved.append(now)

    def _thing(self, found, key, revision, before, entry, moved) -> None:
        said, ref = entry["attributes"], self.tz.Ref("entity", key, revision)
        row = {"key": f"{key}@{revision}", "is": self.graph.title(ref)}
        earlier = self.store.entry("entity", key, before)["attributes"] if before else None
        if earlier:
            row["changes"] = {part: {"before": earlier.get(part), "after": said.get(part)} for part in sorted({*earlier, *said} - {"because", "grounds"}) if earlier.get(part) != said.get(part)}
            moved.append(ref)
        if entry["scope"] == self.graph.meanings:
            found["terms"].append(row)
        else:
            found["things_changed" if earlier else "things_added"].append({**row, "because": said.get("because")})

    def _related(self, found, key, revision, before, entry, moved) -> None:
        ref = self.tz.Ref("relationship", key, revision)
        if not before:
            found["relationships_added"].append(self.graph.told(entry))
            return
        steps = self.engine.relationship_history(self.graph.admin, ref, limit=min(32, revision - before))
        found["relationships_changed"].append({"relationship": f"{key}@{revision}", "between": [self.graph.title(self.tz.Ref(*entry[side])) for side in ("subject", "object")], "steps": [
            {"did": row["did"], "because": row["because"], "added": row["added"], "changed": row["changed"], "left_as_they_were": row["unchanged"], **({"status": row["status"]} if "status" in row else {})} for row in reversed(steps)]})
        moved.append(ref)

    def _worked(self, start, end) -> list[dict]:
        """What happened to tasks between two points, as Jethro recorded it."""
        if not tasks.begun(self.mind) or not tasks.root(self.mind) or start == end:
            return []
        work, later = tasks.open_tasks(self.mind), end < self.store.revision()
        after, before = self._at(start)[:19] if start else "", self._at(end)[:19] if later else "~"
        return [{"task": row["task_id"], "what": work.held["tasks"][row["task_id"]]["statement"], "happened": row["kind"].replace("_", " "), "because": row["reason"]}
                for row in work.held["events"] if row.get("task_id") in work.held["tasks"] and after < row["at"][:19] <= before][-SHOWN:]


def _row(unit, count, means, where, more=None) -> dict:
    return {"unit": unit, "count": count, "means": means, "counted_in": where, **(more or {})}


def _spread(values) -> dict[str, int]:
    found: dict[str, int] = {}
    for value in values:
        found[value] = found.get(value, 0) + 1
    return dict(sorted(found.items(), key=lambda row: (-row[1], row[0])))


PARTS = ("measures", "changes", "capabilities", "sample", "literacy", "recount")


def tools(capability, mind) -> tuple[list, dict]:
    declared = [capability(
        "mind_describe", "What this mind truly holds and can do. measures: counts with what each unit is. changes: what differs between two points, with what was held before and what it bears on. "
        "capabilities, sample: real records. literacy: what the words mean, to read before explaining this mind to anybody.", input_schema={"type": "object", "properties": {
            "part": {"type": "string", "enum": [name for name in PARTS if name != "recount"]}, "since": {"type": "string", "description": "For changes: a time, or the number of a change"},
            "until": {"type": "string"}}, "required": [], "additionalProperties": False})]

    def describe(**arguments):
        try:
            return SelfDescription(mind).describe(**arguments)
        except ValueError as error:
            return {"status": "refused", "reason": str(error)[:400]}

    return declared, {"abigail.mind_describe": describe}
