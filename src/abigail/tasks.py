"""Work that has become pertinent, kept by Jethro.

Abigail judges what is worth doing, for whom, and why. Jethro holds the tasks, who has undertaken them, what happened,
what they wait for, and which results have come into question. Neither copies the other: a task cites memories by
reference, and an agenda item is found from the tasks that name it.

A suggestion is Abigail's. It becomes a person's undertaking only in that person's own words. That work was carried
out, and that it was enough, are two different statements.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path

from . import refs, retention, suppliers

ME = "abigail"
RESPECTS = {"discrimination": "discriminating_potential"}  # Jethro's name for one of the five
CHANGES = ("undertake", "decline", "begin", "pause", "resume", "release", "done", "realised", "still enough", "reconsider",
           "reword", "wait", "ready", "not needed", "suggest again")
CLOSED = ("realised", "set aside", "declined")
VIEWS = ("mine", "yours", "suggested", "waiting", "reconsider", "finished", "open")
TEXT = 600


def root(mind) -> Path | None:
    """Where the pinned Jethro is, if this mind has it."""
    named = os.environ.get("ABIGAIL_M2_JETHRO_ROOT") or json.loads(mind.profile.read_text()).get("suppliers", {}).get("jethro")
    return Path(named) if named else None


def begun(mind) -> bool:
    """Whether this mind has any tasks, found without opening them."""
    return (mind.home / "tasks" / "records.jsonl").is_file()


def person(name: str) -> str:
    """A participant's identifier, made from the name that the launch gave."""
    plain = "".join(letter if letter.isalnum() and letter.isascii() else "-" for letter in name.casefold()).strip("-")
    return f"person-{plain[:60]}" if plain else "person-unnamed"


def _text(value, name: str, limit: int = TEXT) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} needs 1-{limit} characters.")
    return value.strip()


def _made(prefix: str, *parts: str) -> str:
    return f"{prefix}-" + hashlib.sha256("|".join(retention.normalise(part) for part in parts).encode()).hexdigest()[:12]


class Tasks:
    """One mind's tasks."""

    def __init__(self, mind):
        found = root(mind)
        if found is None:
            raise ValueError("This mind has no task supplier. Run 'abigail setup'.")
        self.mind = mind
        self.engine_of_mind = mind.open()[1]  # also makes Tirzah's record log importable
        from .optional import _load

        _load("jethro", found, suppliers.revision("jethro"))
        self.errors = import_module("jethro.errors").JethroError
        store = import_module("jethro.tirzah_store").TirzahStore(mind.home / "tasks")
        self.engine = import_module("jethro.engine").Engine(store)
        self._arranged: dict | None = None
        self._writes = 0
        self._still: dict | None = None

    @property
    def held(self) -> dict:
        """Jethro's workspace as it now stands. It is read and never written to here."""
        return self.engine.store.borrow() if self._still is None else self._still

    @contextmanager
    def still(self):
        """Read many things from one state of the workspace, which is then looked up once. Nothing may be written inside."""
        outer, self._still = self._still, self.held
        try:
            yield self
        finally:
            self._still = outer

    @contextmanager
    def _writing(self, turn: str | None):
        """One saved change, made for a message that is still being answered, or by hand."""
        from .interactive import exclusive_lock

        with exclusive_lock(self.mind.home / "authority.lock"):
            if self.mind.paused.exists():
                raise ValueError("This mind is paused.")
            visible = None
            if turn is not None:
                visible = retention._visible_turn(self.mind, turn)
                if visible is None:
                    raise ValueError("Use the current turn reference from the trusted prompt hook.")
            with self._saving():
                yield visible

    @contextmanager
    def _saving(self):
        """Everything inside is one saved change of Jethro's, or none of it is."""
        self._writes += 1
        try:
            with self.engine.batch():
                yield
        finally:
            self._writes -= 1
            self._arranged = None

    # --- who and what -------------------------------------------------------------

    def _participant(self, name: str | None) -> str:
        """The identifier for a name, made known to Jethro when it is new."""
        if name is None:
            raise ValueError("Nobody is named as the speaker, so a person cannot be given or take on work here.")
        identifier = ME if name.casefold() in retention.SELF else person(retention.checked_name(name))
        if identifier not in self.held["participants"]:
            mine = identifier == ME
            self.engine.add_participant(identifier, "Abigail" if mine else name, "digital_mind" if mine else "human")
        return identifier

    def _name(self, participant: str) -> str:
        return (self.held["participants"].get(participant) or {}).get("name", participant)

    def _named(self, whom: str, visible: dict | None) -> str:
        if whom.casefold() in retention.SPEAKER:
            whom = visible["speaker"] if visible else retention.participant()
        return self._participant(whom)

    def _evidence(self, given, visible) -> list[str]:
        """References to what a task rests on. Only things this mind really holds are accepted."""
        found = []
        for item in given or []:
            if item == "this turn":
                found += self._of_turn(visible)
                continue
            named = refs.mine(self.mind, item) if "/" in str(item) else None
            if named is not None and named.kind != "memory":
                found.append(str(named))
                continue
            key = named.id if named else str(item).split("@", 1)[0]
            with self.engine_of_mind.store.indexed() as index:
                revision = index.held([key]).get(key)
            if revision is None:
                raise ValueError(f"{str(item)[:60]!r} is not a memory this mind now holds. Use the keys that recall or retain gave.")
            found.append(refs.of(self.mind, "memory", key, revision))
        return list(dict.fromkeys(found))

    def _of_turn(self, visible) -> list[str]:
        """What was retained from the message being answered."""
        from .attention import lately

        if visible is None:
            return []
        kept = [row for row in lately(self.mind, 12) if row["session"] == visible["session"] and row["turn"] == visible["turn"]]
        known = [row for row in kept if row["kind"] != "question"] or kept  # a doubt raised beside it is not what it rests on
        return [refs.of(self.mind, "memory", row["key"], row["revision"]) for row in known]

    def _task(self, task: str) -> str:
        named = refs.mine(self.mind, task, "task", "jethro") if "/" in str(task) else None
        found = named.id if named else str(task)
        if found not in self.held["tasks"]:
            raise ValueError(f"No task {found[:60]!r}. task_find lists them.")
        return found

    # --- suggesting ---------------------------------------------------------------

    def suggest(self, what, whom, because, serves, enough_when, evidence, turn=None, waits_for=None, awaits=None,
                constraints=None, came_from=None, respects=None, quote=None, found=None):
        """Record work that has become pertinent. For Abigail it is undertaken. For a person it is only suggested.

        With ``found``, Abigail has done it already, in answering this message, and the evidence shows that it is enough.
        """
        what, because = _text(what, "what"), _text(because, "because")
        serves, enough_when = _text(serves, "serves"), _text(enough_when, "enough_when")
        if not isinstance(whom, list) or not whom:
            raise ValueError("Say whom it is for: 'abigail', 'speaker', or a name.")
        if not self.held["tasks"]:
            self.catch_up()  # follow the mind from here, so that the first change after this is not missed
        with self._writing(turn) as visible:
            if quote is not None and (visible is None or quote not in visible["text"]):
                raise ValueError("Quote the person's exact words from the current message.")
            rests_on = self._evidence(evidence, visible)
            if not rests_on:
                raise ValueError("Say what understanding gives rise to this: memory keys, or 'this turn' for what was just retained.")
            people = list(dict.fromkeys(self._named(name, visible) for name in whom))
            if found and (people != [ME] or waits_for or awaits):
                raise ValueError("Only your own finished work can be recorded with what it found.")
            task = _made("task", what)
            if task in self.held["tasks"]:
                return {"status": "already known", **self.describe(task)}
            self.engine.add_task(what, task_id=task, basis="stated" if quote else "inferred" if people == [ME] else "recommended",
                                 origin=f"{visible['speaker'] or 'Someone'} asked: {quote}" if quote else because,
                                 source=self._source(came_from))
            intent = self._intent(serves)
            self.engine.relate("serves_intent", task, intent, reason=because)
            outcome = _made("outcome", intent, enough_when)
            if outcome not in self.held["outcomes"]:
                self.engine.add_outcome(outcome, enough_when, intent_id=intent)
            self.engine.relate("contributes_to_outcome", task, outcome, reason="What would be enough.",
                               detail={"constraints": [_text(item, "constraint", 240) for item in constraints or []]})
            for other in waits_for or []:
                self.engine.relate("depends_on", task, self._task(other), reason=because)
            for participant in people:
                self.engine.set_pertinence(
                    task, participant=participant, status="potential" if awaits else "pertinent", because=because,
                    basis="inferred", evidence=rests_on,
                    respects={RESPECTS.get(name, name): text for name, text in (respects or {}).items()} or None)
                if awaits:
                    self._await(task, participant, awaits, because)
                if len(people) > 1:
                    self.engine.contribute(task, participant, "collaborative", because=because)
                if participant == ME and not awaits:
                    self.engine.undertake(task, ME, because=because)
                else:
                    self.engine.propose_for(task, participant, because=because)
            if found:
                self.engine.record_realisation(task, summary=_text(found, "found"), because=because)
                self._rest(task, self.held["realisations"][task]["evidence_id"], rests_on)
        return {"status": "recorded", **self.describe(task)}

    def _intent(self, serves: str) -> str:
        if serves in self.held["intents"]:
            return serves
        intent = _made("intent", serves)
        if intent not in self.held["intents"]:
            self.engine.add_intent(intent, serves)
        return intent

    def _source(self, came_from: str | None) -> str:
        """The question or other matter this work arose from, so that both can be found from either."""
        if not came_from:
            return ""
        from .agenda import Agenda, received

        if received(self.mind) and ":" in came_from and "/" not in came_from:
            return refs.of(self.mind, "question", Agenda(self.mind)._known(came_from))
        named = refs.mine(self.mind, came_from) if "/" in came_from else None
        return str(named) if named else self._evidence([came_from], None)[0]

    def _await(self, task, participant, awaits, because):
        """Hold work back until something is known. An answer to a question it names brings it forward by itself."""
        awaits = _text(awaits, "awaits")
        key = awaits.split("@", 1)[0]
        with self.engine_of_mind.store.indexed() as index:
            known = key in index.held([key])
        self.engine.add_condition(task, effect="become_pertinent", scope=participant, when_kind="answered",
                                  because=because if known else awaits, name=None if known else awaits,
                                  ref=key if known else None)

    # --- changing -----------------------------------------------------------------

    def change(self, task, change, because, turn=None, who="abigail", quote=None, what=None, found=None, evidence=None,
               waits_for=None, awaits=None):
        """Record one thing that happened to a task. A person's part needs that person's own words."""
        if change not in CHANGES:
            raise ValueError("change must be one of: " + ", ".join(CHANGES))
        because = _text(because, "because")
        with self._writing(turn) as visible:
            task, engine = self._task(task), self.engine
            participant = self._named(who, visible)
            if participant != ME:
                because = self._words(participant, visible, quote, because)
            undertaken = self._holds("undertaken_by", task, participant)
            others = [rel["target"] for rel in self._active("undertaken_by", task) if rel["target"] != participant]
            if change == "undertake":
                if what and not others:  # they agreed to this much, and not to all that was suggested
                    engine.revise_statement(task, _text(what, "what"), reason=because)
                if not undertaken:
                    engine.undertake(task, participant, because=because)
            elif change == "decline":
                offers = self._holds("proposed_for", task, participant) if participant != ME else self._active("proposed_for", task)
                if not offers:
                    raise ValueError("That was not suggested to them, or has been answered.")
                for rel in offers:
                    engine.retire_relationship(rel["id"], reason=f"Declined: {because}" if participant != ME else because)
            elif change == "suggest again":
                if participant != ME or not evidence:
                    raise ValueError("Suggest something again only with evidence that has changed.")
                for name in {rel["target"] for rel in self.held["relationships"].values()
                             if rel["source"] == task and rel["kind"] == "proposed_for"} - {ME}:
                    self._cite(task, name, because, self._evidence(evidence, visible))
                    engine.propose_for(task, name, because=because)
            elif change in ("begin", "pause", "resume", "release"):
                getattr(engine, change)(task, participant, because=because)
            elif change == "done":
                self._carried_out(task, participant, because, found, evidence, visible)
            elif change == "realised":
                if participant == ME and others:
                    raise ValueError(f"{self._name(others[0])} undertook this. Only their words can say that it is finished.")
                if not undertaken:
                    raise ValueError("Whoever did the work has to have undertaken it first.")
                shown = self._evidence(evidence, visible)
                if participant == ME and not shown:
                    raise ValueError("Say what shows that it is enough: memory keys, or 'this turn'.")
                engine.record_realisation(task, summary=_text(found, "found"), because=because)
                self._rest(task, self.held["realisations"][task]["evidence_id"], shown)
            elif change == "still enough":
                engine.confirm(task, because=because)
                for name in {row["context"]["participant"] for row in self._assessments(task)}:
                    self._cite(task, name, because, self._evidence(evidence, visible) + self._as_it_now_stands(task))
            elif change == "reconsider":
                engine.reconsider(task, because=because, evidence=self._evidence(evidence, visible))
            elif change == "reword":
                if participant == ME and others:
                    raise ValueError(f"{self._name(others[0])} undertook this as it is worded. Change it only in their words.")
                engine.revise_statement(task, _text(what, "what"), reason=because)
            elif change == "wait":
                for other in waits_for or []:
                    engine.relate("depends_on", task, self._task(other), reason=because)
                if awaits:
                    self._cite(task, participant, because, [], status="potential")
                    self._await(task, participant, awaits, because)
                if not waits_for and not awaits:
                    raise ValueError("Say what it waits for: tasks in waits_for, or what has to be known in awaits.")
            elif change == "ready":
                engine.set_pertinence(task, participant=participant, status="pertinent", because=because, basis="inferred",
                                      evidence=self._evidence(evidence, visible) or self.cited(task))
            else:  # not needed
                if participant == ME and others:
                    raise ValueError(f"{self._name(others[0])} undertook this. Suggest that it is no longer needed, and let them say.")
                for name in {row["context"]["participant"] for row in self._assessments(task)}:
                    self._cite(task, name, because, [], status="unnecessary")
        return {"status": "recorded", "change": change, **self.describe(task)}

    def _words(self, participant, visible, quote, because) -> str:
        """What a person said, as the reason for a change to their own part."""
        if visible is None:  # typed by that person at the command line
            return because
        if visible["speaker"] is None or person(visible["speaker"]) != participant:
            raise ValueError("Only the person who is speaking can take on, decline or report on their own work.")
        if not isinstance(quote, str) or not quote.strip() or quote not in visible["text"]:
            raise ValueError("Quote their exact words from this message. A suggestion is not a commitment until they make it one.")
        return f"{because} In their words: “{quote.strip()}”"

    def _carried_out(self, task, participant, because, found, evidence, visible):
        if not self._holds("undertaken_by", task, participant):
            raise ValueError("Whoever did the work has to have undertaken it first.")
        if not any(row["task_id"] == task and row["participant_id"] == participant for row in self.held["executions"].values()):
            self.engine.begin(task, participant, because=because)
        shown = self._evidence(evidence, visible)
        run = self.engine.record_process_run(task, {"terminal": _text(found, "found")}, because=because)
        self._rest(task, run["id"], shown)

    def _rest(self, task, result, shown):
        """Tie a result to the understanding it rests on, so that a change there is noticed here."""
        if shown:
            self.engine.relate("evidenced_by", task, result, reason="It rests on " + ", ".join(shown),
                               detail={"kind": "understanding", "establishes_outcome": False, "rests_on": shown})

    def _cite(self, task, participant, because, evidence, status="pertinent"):
        self.engine.set_pertinence(task, participant=participant, status=status, because=because, basis="inferred",
                                   evidence=evidence or self.cited(task))

    # --- reading ------------------------------------------------------------------

    def _by_task(self) -> dict:
        """The workspace arranged by task. It is arranged again only after a saved change, and never inside one."""
        held = self.held
        if self._arranged is None or self._arranged["revision"] != held["revision"] or self._writes:
            found = {name: {} for name in ("relationships", "pertinences", "executions", "runs")}
            for name, rows in found.items():
                for row in held[name].values():
                    if row.get("status", "active") != "retired" and row.get("active", True):
                        rows.setdefault(row["source"] if name == "relationships" else row["task_id"], []).append(row)
            asked = {item["task_id"] for item in self.engine.project("reconsideration", limit=len(held["tasks"]) or 1)["items"]}
            self._arranged = {"revision": held["revision"], "reconsider": asked, **found}
        return self._arranged

    def _active(self, kind, task) -> list[dict]:
        return [rel for rel in self._by_task()["relationships"].get(task, []) if rel["kind"] == kind]

    def whose(self, task) -> set[str]:
        """Everyone it is suggested to or undertaken by."""
        return {rel["target"] for kind in ("undertaken_by", "proposed_for") for rel in self._active(kind, task)}

    def _holds(self, kind, task, participant) -> list[dict]:
        return [rel for rel in self._active(kind, task) if rel["target"] == participant]

    def _assessments(self, task) -> list[dict]:
        return self._by_task()["pertinences"].get(task, [])

    def cited(self, task) -> list[str]:
        """Everything a task rests on: what made it pertinent, what it came from, and what its results stand on."""
        found = [ref for row in self._assessments(task) for ref in row["evidence"]]
        found += [ref for rel in self._active("evidenced_by", task) for ref in rel["detail"].get("rests_on", [])]
        source = self.held["tasks"][task]["origin"]["source"]
        latest: dict = {}
        for text in [*found, *([source] if source else [])]:
            ref = refs.mine(self.mind, text, "memory")
            key = ref.id if ref else text
            if key not in latest or ref and ref.number > latest[key].number:
                latest[key] = ref or text
        return [str(ref) for ref in latest.values()]

    def _as_it_now_stands(self, task) -> list[str]:
        """The same grounds at their present revisions, once someone has looked at them again."""
        keys = [ref.id for ref in (refs.mine(self.mind, text, "memory") for text in self.cited(task)) if ref]
        with self.engine_of_mind.store.indexed() as index:
            return [refs.of(self.mind, "memory", key, revision) for key, revision in index.held(keys).items()]

    def standing(self, task) -> str:
        """Where a task has got to, in one phrase."""
        by_task, assessments = self._by_task(), self._assessments(task)
        outcome = self.held["realisations"].get(task, {}).get("status")
        if task in by_task["reconsider"] or outcome == "under_reconsideration":
            return "to reconsider"
        if outcome == "realised":
            return "realised"
        if outcome == "superseded" or assessments and all(row["status"] == "unnecessary" for row in assessments):
            return "set aside"
        undertaken = self._active("undertaken_by", task)
        if not undertaken and not self._active("proposed_for", task):
            return "declined"
        if self._active("depends_on", task) and any(
                not dep["met"] for dep in self.engine.navigate(task, history_limit=1)["dependencies"]) or (
                assessments and all(row["status"] == "potential" for row in assessments)):
            return "waiting"
        if task in by_task["runs"]:
            return "done, and not yet judged enough"
        working = [row["status"] for row in by_task["executions"].get(task, [])]
        if undertaken and working:
            return "paused" if working[-1] == "paused" else "in progress"
        return "undertaken" if undertaken else "suggested"

    def describe(self, task, *, full: bool = False) -> dict:
        """One task, with the reasons a person would ask for. Every part comes from what was recorded."""
        held, card = self.held, self.engine.navigate(task, history_limit=20)
        assessments = self._assessments(task)
        people: dict[str, list[str]] = {}
        for rel in (*self._active("undertaken_by", task), *self._active("proposed_for", task)):
            people.setdefault("undertaken by" if rel["kind"] == "undertaken_by" else "suggested to", []).append(self._name(rel["target"]))
        needed = [rel for rel in self._active("contributes_to_outcome", task)]
        awaited = [row["when"]["name"] or f"an answer to {row['when']['ref']}" for row in held["conditions"].values()
                   if row["task_id"] == task and row["status"] == "waiting"]
        shown = {
            "task": task, "what": card["task"]["statement"], "standing": self.standing(task), **people,
            "why": list(dict.fromkeys(row["because"] for row in assessments)),
            "serves": [held["intents"][rel["target"]]["statement"] for rel in self._active("serves_intent", task)],
            "enough_when": [held["outcomes"][rel["target"]]["statement"] for rel in needed],
            "rests_on": self.grounds(task),
        }
        optional = {
            "constraints": [text for rel in needed for text in rel["detail"].get("constraints", [])],
            "waits_for": [{"task": dep["task_id"], "what": held["tasks"][dep["task_id"]]["statement"]}
                          for dep in card["dependencies"] if not dep["met"]],
            "awaits": awaited,
            "came_from": card["task"]["origin"]["source"],
            "reconsider_because": [note["because"] for note in card["reconsiderations"]],
            "found": [row["summary"] for row in card["evidence"] if row["kind"] != "understanding"],
            "relied_on_by": [row["task_id"] for row in card["affects"]],
        }
        shown |= {name: value for name, value in optional.items() if value}
        if full:
            shown["reference"] = refs.of(self.mind, "task", task, service="jethro")
            shown["history"] = [{"at": event["at"][:19], "what": event["kind"].replace("_", " "), "because": event["reason"]}
                                for event in card["history"]]
        return shown

    def grounds(self, task) -> list[dict]:
        """What a task rests on, and whether that still stands as it was."""
        from .attention import read

        found = []
        for text in self.cited(task):
            ref = refs.mine(self.mind, text, "memory")
            if ref is None:
                found.append({"ref": text})
                continue
            now = read(self.mind, [ref.id])
            found.append({"ref": text, "says": now[0]["statement"] if now else None,
                          "stands": "withdrawn" if not now else "as it was" if now[0]["revision"] == ref.number else "changed since"})
        return found

    def find(self, view="open", about="", task=None, limit=10, speaker=None):
        """A projection of the tasks. It lists, and changes nothing."""
        with self.still():
            return self._find(view, about, task, limit, speaker)

    def _find(self, view, about, task, limit, speaker):
        if task is not None:
            return self.describe(self._task(task), full=True)
        if view not in VIEWS:
            raise ValueError("view must be one of: " + ", ".join(VIEWS))
        from .attention import words

        speaker = speaker or retention.participant()
        asked, rows = words(about), []
        for key in self.held["tasks"]:
            standing = self.standing(key)
            if (view == "finished") != (standing in CLOSED):
                continue
            whose = self.whose(key)
            if (view == "mine" and ME not in whose or view == "yours" and (not speaker or person(speaker) not in whose)
                    or view == "suggested" and not self._active("proposed_for", key)
                    or view in ("waiting", "reconsider") and view not in standing):
                continue
            shared = len(asked & words(self.wording(key)))
            if asked and not shared:
                continue
            rows.append((-shared, self.held["tasks"][key]["created_at"], key))
        rows.sort()
        return {"found": len(rows), "tasks": [self.describe(key) for *_, key in rows[:max(1, min(limit, 20))]],
                "intents": {key: row["statement"] for key, row in list(self.held["intents"].items())[-8:]}}

    def wording(self, task) -> str:
        held = self.held
        return " ".join([held["tasks"][task]["statement"],
                         *(held["intents"][rel["target"]]["statement"] for rel in self._active("serves_intent", task)),
                         *(held["outcomes"][rel["target"]]["statement"] for rel in self._active("contributes_to_outcome", task))])

    # --- when understanding changes ------------------------------------------------

    def catch_up(self) -> list[str]:
        """Follow what has changed in the mind since the last look, and ask again where a result rested on it.

        Nothing is invalidated. A realised task whose evidence changed gets a question. An answer that some work was
        waiting for brings that work forward. Each change is taken once.
        """
        from .interactive import atomic, exclusive_lock

        path, store = self.mind.home / "tasks" / "seen.json", self.engine_of_mind.store

        def followed():
            return json.loads(path.read_text())["mind_revision"] if path.exists() else None

        if followed() == store.revision() or self.mind.paused.exists():
            return []
        with exclusive_lock(self.mind.home / "authority.lock"):
            seen, now, moved = followed(), store.revision(), []
            for change in store.changes(seen or 0) if self.held["tasks"] else ():
                delivery = f"mind-{change['revision']}"
                if delivery not in self.held["deliveries"]:
                    moved += self._follow(change, delivery, late=seen is None)
            atomic(path, {"mind_revision": now})
        return moved

    def arising(self, source: str) -> list[dict]:
        """The tasks that arose from one thing, such as a question on the agenda."""
        return [{"task": key, "what": row["statement"], "standing": self.standing(key)}
                for key, row in self.held["tasks"].items() if row["origin"]["source"] == source]

    def _follow(self, change, delivery, late) -> list[str]:
        moved, news = [], [row for row in (self._news(*ref) for ref in change["refs"]) if row]
        for key, revision, because, answered, at in news:
            tasks = [] if because is None else [task for task in self._resting_on(key) if self._older(task, key, revision, at, late)]
            waiting = answered and any(row["status"] == "waiting" and row["when"]["ref"] in answered
                                       for row in self.held["conditions"].values())
            if not tasks and not waiting:
                continue
            ref = refs.of(self.mind, "memory", key, revision)
            with self._saving():
                for task in tasks:
                    if self.held["realisations"].get(task, {}).get("realised_count"):
                        self.engine.reconsider(task, because=because, evidence=[ref])
                        moved.append(task)
                for target in answered:
                    met = self.engine.apply_event(kind="answered", ref=target, because=f"{ref} answers it.",
                                                  delivery_id=f"{delivery}-{target}"[:80])
                    moved += [row["task_id"] for row in met]
                self.engine.apply_event(kind="understanding changed", ref=ref, because=because or f"{ref} was kept.",
                                        delivery_id=delivery)
        return moved

    def _news(self, kind, stored, revision):
        """What a change to the mind says that could matter to work: a new wording, a withdrawal, a challenge or an answer."""
        if kind != "source" or not stored.endswith("-record"):
            return None
        store = self.engine_of_mind.store
        entry = store.entry(kind, stored, revision)
        if entry["scope"] != retention.UNDERSTANDING:
            return None
        record, key = json.loads(entry["text"]), stored.removesuffix("-record")
        answered = [ref[1] for relation, ref in record["relates"] if relation == "answers"]
        because = None
        if record.get("withdrawn"):
            because = f"“{record['statement']}” was withdrawn."
        elif revision > 1:
            before = json.loads(store.entry(kind, stored, revision - 1)["text"])
            if before["statement"] != record["statement"]:
                because = f"“{before['statement']}” now reads “{record['statement']}”"
        doubtful = ("contradicts", "refines") if record["pertinence"].get("dissonance") else ("contradicts",)
        if because is None and any(relation in doubtful for relation, _ in record["relates"]):
            because = f"New understanding stands against it: “{record['statement']}”"
        return (key, revision, because, answered, record["retained_at"]) if because or answered else None

    def _resting_on(self, key) -> list[str]:
        """Tasks that cite a memory, or cite something that rests on it."""
        from .attention import read

        reached, ahead = {key}, [key]
        while ahead and len(reached) < 64:
            target = ahead.pop()
            with self.engine_of_mind.store.indexed() as index:
                leaning = read(self.mind, index.leaning_on(target))
            for row in leaning:
                rests = [ref[1] for ref in row["grounds"]] + [ref[1] for relation, ref in row["relates"]
                                                              if relation in ("depends_on", "supports")]
                if target in rests and row["key"] not in reached:
                    reached.add(row["key"])
                    ahead.append(row["key"])
        contradicted = [ref[1] for row in read(self.mind, [key]) for relation, ref in row["relates"]
                        if relation == "contradicts" or relation == "refines" and row["pertinence"].get("dissonance")]
        reached.update(contradicted)
        found = []
        for task in self.held["tasks"]:
            cited = {ref.id for ref in (refs.mine(self.mind, text, "memory") for text in self.cited(task)) if ref}
            if cited & reached:
                found.append(task)
        return found

    def _older(self, task, key, revision, at, late) -> bool:
        """Whether the task still rests on what stood before this change."""
        for text in self.cited(task):
            ref = refs.mine(self.mind, text, "memory")
            if ref and ref.id == key:
                return (ref.number or 0) < revision
        return not late or self.held["tasks"][task]["created_at"][:19] < at[:19]


@contextmanager
def reading(mind):
    """Hold the tasks as they are, if there are any and their supplier is here."""
    if not begun(mind) or not root(mind):
        yield
        return
    with open_tasks(mind).engine.store.log.reading():
        yield


def arising(mind, kind: str, identifier: str) -> list[dict]:
    """The tasks that arose from something in this mind, if there are any tasks."""
    if not begun(mind) or not root(mind):
        return []
    return open_tasks(mind).arising(refs.of(mind, kind, identifier))


def open_tasks(mind) -> Tasks:
    """This mind's tasks. One handle is kept for each thread, as Jethro asks."""
    held, thread = mind.__dict__.setdefault("_tasks", {}), threading.get_ident()
    if thread not in held or not (mind.home / "tasks" / "records.jsonl").exists():
        held[thread] = Tasks(mind)
    return held[thread]


GUIDANCE = """
Work can become pertinent as understanding changes. Most things need no task: a question to hold, a doubt or an idea stays in
memory. Use task_suggest only when an action would serve someone's intent and they would plausibly want it kept, and say what it
rests on and what would be enough. When someone asks you for a piece of work that they will come back to or act on, such as an estimate,
a comparison or a draft, record it as yours in one call with 'found', so that you both learn if what it rested on changes. An ordinary
answer is not such work. For yourself, take on only work you can do in these sessions with the tools you have, and then do it
when the turn allows. For a person it is a suggestion. Never word it as something they must do or have agreed to. When they accept,
decline, change or report on it, record that with task_change and their exact words, and
if they take on only part of it, or another way of doing it, give that as what. And do not raise it again once they have answered.
That work was carried out (done) and that it was enough (realised) are different. When what a result rested on changes, look again:
say 'still enough' with your reason, or do it again and record it as realised with what you now find."""


def tools(capability, mind) -> tuple[list, dict]:
    """The three task tools for the native host."""
    text = {"type": "string"}
    several = {"type": "array", "items": text}

    def schema(required, **properties):
        return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

    evidence = {**several, "description": "Memory keys, or 'this turn' for what was just retained from this message"}
    declared = [
        capability("task_suggest", "Record work that has become pertinent. For yourself it is undertaken at once. For a person it is a "
                   "suggestion and nothing more.", input_schema=schema(
                       ["what", "whom", "because", "serves", "enough_when", "evidence", "turn"], what=text,
                       whom={**several, "description": "'abigail', 'speaker', a person's name, or several when it is joint work"},
                       because={"type": "string", "description": "Why it is pertinent now, to them"},
                       serves={"type": "string", "description": "The intent it serves, or the id of one that task_find lists"},
                       enough_when={"type": "string", "description": "What would show that it is sufficiently realised"},
                       evidence=evidence, turn=text, waits_for={**several, "description": "Tasks that have to come first"},
                       awaits={"type": "string", "description": "What has to be known first: the key of a retained question, or words"},
                       constraints=several, came_from={"type": "string", "description": "The question or agenda item it arose from"},
                       respects={"type": "object", "properties": {name: text for name in retention.DIMENSIONS},
                                 "additionalProperties": False},
                       quote={"type": "string", "description": "Their exact words, if they asked for this"},
                       found={"type": "string", "description": "For your own work that this answer completes: what it found"})),
        capability("task_change", "Record what happened to a task. For the speaker's own part give who 'speaker' and quote their exact "
                   "words. done: the work was carried out. realised: it is enough, and evidence shows it. still enough: looked at "
                   "again, and it holds. wait: with waits_for or awaits.", input_schema=schema(
                       ["task", "change", "because", "turn"], task=text, change={"type": "string", "enum": list(CHANGES)},
                       because=text, turn=text, who={"type": "string", "description": "'abigail' or 'speaker'"}, quote=text,
                       what={"type": "string", "description": "The new wording, for reword. For undertake, what "
                             "they agreed to, whenever that is not everything the task says"},
                       found={"type": "string", "description": "What was found or achieved, for done and realised"},
                       evidence=evidence, waits_for=several, awaits=text)),
        capability("task_find", "Look at the work this mind knows of. mine: Abigail's. yours: the speaker's. Give task to see one in "
                   "full, with why it exists, what it rests on and its history.", input_schema=schema(
                       [], view={"type": "string", "enum": list(VIEWS)}, about=text, task=text, limit={"type": "integer"})),
    ]

    def guarded(name):
        def call(**arguments):
            tasks = None
            try:
                tasks = open_tasks(mind)
                tasks.catch_up()
                return getattr(tasks, name)(**arguments)
            except Exception as error:  # the caller is a model, and needs to know why
                if tasks is not None and not isinstance(error, (ValueError, TypeError, tasks.errors)):
                    raise
                return {"status": "refused", "reason": str(error)[:400]}
        return call

    return declared, {f"abigail.task_{name}": guarded(name) for name in ("suggest", "change", "find")}
