"""Work that has become pertinent, kept by Jethro.

Abigail judges what is worth doing, for whom, and why. Jethro holds the tasks, who has undertaken them, what happened,
what they wait for, and which results have come into question. Neither copies the other: a task rests on memories by exact
reference, and an agenda item is found from the tasks that arose from it.

A suggestion is Abigail's. It becomes a person's undertaking only in that person's own words, and Jethro is told by the host,
never by the model, who is speaking. That work was carried out, and that it was enough, are two different statements.

A task is not its wording. The same task can be worded anew, and the same words can name two tasks. Where that is in doubt,
Abigail is asked which it is, and nothing is recorded until it says.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from contextlib import contextmanager, suppress
from dataclasses import replace
from importlib import import_module
from pathlib import Path

from . import refs, retention, suppliers
from .cognition_words import INVESTIGATED
from .files import read_json

ME = "abigail"
RESPECTS = {"discrimination": "discriminating_potential"}  # Jethro's name for one of the five
CHANGES = (
    "undertake",
    "decline",
    "defer",
    "begin",
    "pause",
    "resume",
    "release",
    "done",
    "realised",
    "still enough",
    "reconsider",
    "reword",
    "wait",
    "ready",
    "not needed",
    "suggest again",
    "misread",
)
CLOSED = ("realised", "set aside", "declined", "let go")
MOST = 20  # tasks in one answer to a model
VIEWS = ("mine", "yours", "suggested", "waiting", "reconsider", "finished", "open")
ROOM = 24_000  # characters of one answer to a model. Hosts cut off what is much longer, and then nothing in it can be relied on
PARTS = (
    "reconsider_because",
    "every_reason",
    "rests_on",
    "results",
    "history",
)  # what can be long about one task, and can be read on by itself
NEWEST_LAST = ("results", "history", "found")  # the others have what matters most first
TEXT = 600
ALIKE = 0.6  # share of telling words that two wordings have in common before Abigail is asked whether they are one task


def root(mind) -> Path | None:
    """Where the pinned Jethro is, if this mind has it."""
    named = os.environ.get("ABIGAIL_M2_JETHRO_ROOT") or mind.configured().get("suppliers", {}).get("jethro")
    return Path(named) if named else None


def begun(mind) -> bool:
    """Whether this mind has any tasks, found without opening them."""
    return (mind.home / "tasks" / "records.jsonl").is_file()


def _step(operation: str, delivery_id: str, because: str, **arguments) -> dict:
    """One change, as Jethro takes them up."""
    return {
        "operation": operation,
        "arguments": {"because": because, "delivery_id": delivery_id, **arguments},
    }


def _for(intent: str | None, because: str) -> dict:
    """What a judgement of a result covers: one intent, or everything the task serves, which Jethro wants said and not assumed."""
    return {"intent": intent} if intent else {"holds_everywhere_because": because}


def person(name: str) -> str:
    """A participant's identifier when they are first met, made from the name that the launch gave."""
    plain = "".join(
        letter if letter.isalnum() and letter.isascii() else "-" for letter in name.casefold()
    ).strip("-")
    return f"person-{plain[:60]}" if plain else "person-unnamed"


def _text(value, name: str, limit: int = TEXT) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} needs 1-{limit} characters.")
    return value.strip()


def mark(value) -> str:
    """A short mark that differs when the value does."""
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()[:10]


ANSWERED = re.compile(r"abigail:\S+ answers it\.")  # how that is recorded, which says nothing to a person


class Tasks:
    """One mind's tasks."""

    def __init__(self, mind):
        found = root(mind)
        if found is None:
            raise ValueError("This mind has no task supplier. Run 'abigail setup'.")
        self.mind = mind
        self.engine_of_mind = mind.open()[1]  # also makes Tirzah's record log importable
        from .optional import _load

        # Jethro names things with Keturah's reference contract, so Keturah has to be found first.
        _load("keturah.reference", Path(mind.configured()["keturah"]), suppliers.revision("keturah"))
        _load("jethro", found, suppliers.revision("jethro"))
        self.errors = import_module("jethro.errors").JethroError
        self._engine, self._caller = (
            import_module("jethro.engine").Engine,
            import_module("jethro.caller").Caller,
        )
        self.store = import_module("jethro.tirzah_store").TirzahStore(mind.home / "tasks")
        self.engine = self._acting_as(ME, "this mind's own process")
        self._arranged: dict | None = None
        self._writes = 0
        self._still: dict | None = None
        self._carried = False

    def _acting_as(self, participant: str, established_by: str):
        """Jethro, told who is acting and how that is known. It then refuses a commitment or a report in another's name."""
        return self._engine(self.store, caller=self._caller(participant, established_by))

    @property
    def held(self) -> dict:
        """Jethro's workspace as it now stands. It is read and never written to here."""
        return self.store.borrow() if self._still is None else self._still

    @contextmanager
    def still(self):
        """Read many things from one state of the workspace, which is then looked up once. Nothing may be written inside."""
        outer, self._still = self._still, self.held
        try:
            yield self
        finally:
            self._still = outer

    @contextmanager
    def _writing(self, turn: str | None, who: str = "abigail", by_hand: str | None = None):
        """One saved change by one participant, made for a message that is still being answered, or by hand."""
        from .interactive import exclusive_lock

        with exclusive_lock(self.mind.home / "authority.lock"):
            if self.mind.paused.exists():
                raise ValueError("This mind is paused.")
            visible = None
            if turn is not None:
                visible = retention._visible_turn(self.mind, turn)
                if visible is None:
                    raise ValueError("Use the current turn reference from the trusted prompt hook.")
                if "exchange" in visible and who.casefold() not in retention.SELF:
                    raise ValueError(
                        "They said this in another conversation, and nobody here can tell that it was them. Suggest the work to them if it is not held yet, "
                        "and ask. They take it on, or say that it is done, here or in Noah."
                    )
            participant, usual = self._called(who, visible), self.engine
            if participant != ME:
                self.engine = self._acting_as(
                    participant,
                    by_hand or "typed at this mind's own command line"
                    if visible is None
                    else "named when the session was launched, and quoted from the message being answered",
                )
            try:
                with self._saving():
                    if ME not in self.held["participants"]:
                        self.engine.add_participant(ME, "Abigail", "digital_mind")
                    self._carry_over()
                    yield visible
            finally:
                self.engine = usual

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

    def _carry_over(self) -> None:
        """Name again, in Jethro's own records, what tasks from before M3.8 cite. Their identifiers, evidence and history stay."""
        if self._carried:
            return
        for task, row in self.held["tasks"].items():
            if not self._references(task):
                for kind, texts in (
                    ("rests_on", self._cited_before(task)),
                    ("arises_from", [row["origin"]["source"]]),
                ):
                    for text in texts:
                        if refs.written(text):
                            self.engine.rest_on(
                                task,
                                str(refs.parse(text)),
                                kind=kind,
                                because="Cited by this task before M3.8.",
                            )
        for authority in ("jethro", "abigail"):
            if authority not in self.held["instances"]:
                self.engine.state_instance(
                    authority, refs.instance(self.mind), because="These tasks belong to this mind."
                )
        self._carried = True

    # --- who and what -------------------------------------------------------------

    def identify(self, name: str) -> str:
        """The identifier of a named person. Two names never share one, however alike they look without their accents."""
        known = self.held["participants"]
        for identifier, row in known.items():
            if row["name"].casefold() == name.casefold():
                return identifier
        plain = person(name)
        if plain not in known and plain != ME:
            return plain
        return f"{plain[:60]}-{hashlib.sha256(name.casefold().encode()).hexdigest()[:8]}"

    def _called(self, whom: str | None, visible: dict | None) -> str:
        """Whom a name stands for here. The host says who is speaking."""
        if whom is not None and whom.casefold() in retention.SELF:
            return ME
        if whom is not None and whom.casefold() in retention.SPEAKER:
            whom = visible["speaker"] if visible else retention.participant()
        if whom is None:
            raise ValueError(
                "Nobody is named as the speaker, so a person cannot be given or take on work here."
            )
        return self.identify(retention.checked_name(whom))

    def _named(self, whom: str, visible: dict | None) -> str:
        """The same, made known to Jethro when it is new."""
        identifier = self._called(whom, visible)
        if identifier not in self.held["participants"]:
            if whom.casefold() in retention.SPEAKER:
                whom = visible["speaker"] if visible else retention.participant()
            self.engine.add_participant(
                identifier,
                whom,
                {"assistant": "digital_mind", "other": "other"}.get((visible or {}).get("role"), "human"),
            )
        return identifier

    def _name(self, participant: str) -> str:
        return (self.held["participants"].get(participant) or {}).get("name", participant)

    def _evidence(self, given, visible) -> list[str]:
        """Exact references to what a task or a result rests on.

        A revision that is named is kept as it was named, although a later one exists. A key without one means the memory as
        it now stands. The owner is asked whether a thing exists. What nobody here can check is kept, and marked so.
        """
        found = []
        for item in given or []:
            item = str(item)
            if item == "this turn":
                found += self._of_turn(visible)
                continue
            text = item if refs.written(item) else self._memory(item)
            named = refs.mine(self.mind, text, "memory")
            if named and named.revision is None:
                now = self._now([named.id]).get(named.id)
                if now is None:
                    raise ValueError(
                        f"{item[:60]!r} is not a memory this mind now holds. Use the keys that recall or retain gave."
                    )
                text = refs.of(self.mind, "memory", named.id, now)
            state, why = refs.verify(self.mind, text)
            if state == refs.ABSENT:
                raise ValueError(f"{item[:60]!r} is not a memory or other thing that can be cited. {why}")
            found.append(
                str(refs.mine(self.mind, text, service=refs.parse(text).service) or refs.parse(text))
            )
        return list(dict.fromkeys(found))

    def _memory(self, item: str) -> str:
        key, _, revision = item.partition("@")
        if not retention.KEY.fullmatch(key) or revision and not revision.isdigit():
            raise ValueError(
                f"{item[:60]!r} is not a memory this mind now holds. Use the keys that recall or retain gave."
            )
        return refs.of(self.mind, "memory", key, revision or None)

    def _now(self, keys) -> dict[str, int]:
        """The present revision of each of these memories that has not been withdrawn."""
        with self.engine_of_mind.store.indexed() as index:
            return index.held(keys)

    def _said(self, key: str, revision: int) -> dict:
        """A memory exactly as it stood at one revision."""
        from .interactive import ADMIN

        tz, engine = self.mind.open()
        return retention._body(engine, ADMIN, tz.Ref("source", retention._record_key(key), revision))

    def _of_turn(self, visible) -> list[str]:
        """What was retained from the message being answered."""
        from .attention import of_turn

        if visible is None:
            return []
        return [
            refs.of(self.mind, "memory", row["key"], row["revision"]) for row in of_turn(self.mind, visible)
        ]

    def _rest_on(self, task, evidence, because, kind="rests_on"):
        """Relate a task to exactly these things, so that a change to one is noticed here."""
        for text in evidence:
            state, _ = refs.verify(self.mind, text)
            self.engine.rest_on(
                task,
                text,
                because=because,
                kind=kind,
                label="" if state == refs.VERIFIED else "not checked with its owner",
            )

    def _task(self, task: str) -> str:
        named = refs.mine(self.mind, task, "task", "jethro") if refs.written(task) else None
        found = named.id if named else str(task)
        if found not in self.held["tasks"]:
            raise ValueError(f"No task {found[:60]!r}. task_find lists them.")
        return found

    # --- suggesting ---------------------------------------------------------------

    def suggest(
        self,
        what,
        whom,
        because,
        serves,
        enough_when,
        evidence,
        turn=None,
        waits_for=None,
        awaits=None,
        constraints=None,
        came_from=None,
        respects=None,
        quote=None,
        found=None,
        same_as=None,
        distinct_because=None,
        follows=None,
        investigated=None,
    ):
        """Record work that has become pertinent. For Abigail it is undertaken. For a person it is only suggested.

        With ``found``, Abigail has done it already, in answering this message, and the evidence shows that it is enough.
        With ``same_as``, it is a task that is already held, and has become pertinent in another way. Work that looks like a
        task already held is not recorded until ``same_as`` or ``distinct_because`` says which it is.
        """
        from . import cognition
        from .exchange import heard, owner, worked_on

        if (
            quote is None
            and isinstance(whom, list)
            and any(str(name).casefold() not in retention.SELF for name in whom)
            and cognition._root(self.mind)
            and (why := cognition.before_asking(self.mind, str(what), investigated))
        ):
            return {"status": "not yet", "reason": why}
        what, because = _text(what, "what"), _text(because, "because")
        serves, enough_when = _text(serves, "serves"), _text(enough_when, "enough_when")
        if not isinstance(whom, list) or not whom:
            raise ValueError("Say whom it is for: 'abigail', 'speaker', or a name.")
        if not self.held["tasks"]:
            self.catch_up()  # follow the mind from here, so that the first change after this is not missed
        from . import execution

        execution.claim(self.mind, f"task-suggest:{what[:80]}")
        with self._writing(turn) as visible:
            if visible is not None and isinstance(quote, str):
                visible = heard(visible, quote)
            elif visible is not None and "exchange" in visible:
                visible = {
                    **visible,
                    **owner(self.mind, visible),
                }  # a suggestion is made to the person here, unless someone else is named
            if quote is not None and (visible is None or quote not in visible["text"]):
                raise ValueError("Quote the person's exact words from the current message.")
            rests_on = self._evidence(evidence, visible)
            if not rests_on:
                raise ValueError(
                    "Say what understanding gives rise to this: memory keys, or 'this turn' for what was just retained."
                )
            arose = self._source(came_from)
            people = list(dict.fromkeys(self._called(name, visible) for name in whom))
            if found and (people != [ME] or waits_for or awaits):
                raise ValueError("Only your own finished work can be recorded with what it found.")
            existing = self._task(same_as) if same_as else None
            if existing is None and not distinct_because and not follows:
                known, alike = self._resembling(what, serves, people, rests_on, arose)
                if known:
                    return {"status": "already known", **self.describe(known)}
                if alike:
                    return {
                        "status": "which?",
                        "reason": "Nothing was recorded. This looks like work that is already held. Send it again "
                        "with same_as if it is that task, whatever its wording, or with distinct_because if it is another. Give "
                        "follows too when it is a further occasion of it.",
                        "resembles": alike,
                    }
            people = [self._named(name, visible) for name in dict.fromkeys(whom)]
            people = list(dict.fromkeys(people))
            task = (
                existing
                or self.engine.add_task(
                    what,
                    basis="stated" if quote else "inferred" if people == [ME] else "recommended",
                    projected_by=None,
                    origin=f"{visible['speaker'] or 'Someone'} asked: {quote}" if quote else because,
                )["id"]
            )
            if existing:
                self._reworded(task, what, because, people)
            elif follows:
                self.engine.relate("succeeds", task, self._task(follows), reason=distinct_because or because)
            intent, further = self._purpose(task, serves, enough_when, because, constraints, people)
            if (
                existing and further and self._concluded(task)
            ):  # enough for what it served is not enough for this as well
                self.engine.reconsider(
                    task,
                    intent=intent,
                    evidence=rests_on,
                    because=f"It now also serves “{self.held['intents'][intent]['statement']}”, and nobody has judged it enough for that.",
                )
            self._rest_on(task, rests_on, because)
            self._rest_on(task, arose, "It arose from this.", "arises_from")
            for other in waits_for or []:
                self.engine.relate("depends_on", task, self._task(other), reason=because)
            for participant in people:
                self._pertinent(
                    task,
                    participant,
                    intent if further else None,
                    because,
                    rests_on,
                    respects,
                    awaits,
                    len(people) > 1,
                    existing,
                )
            if found:
                self._realise(task, ME, because, found, rests_on, None)
            worked_on(self.mind, visible, task)
            if investigated:
                cognition.keep_investigation(self.mind, task, investigated)
        return {"status": "added to" if existing else "recorded", **self.describe(task)}

    def _pertinent(self, task, participant, intent, because, evidence, respects, awaits, together, existing):
        """Say that a task is pertinent to one participant, and offer it, or for Abigail take it on."""
        if (
            existing
            and self._holds("proposed_for", task, participant)
            + self._holds("undertaken_by", task, participant)
            == []
            and any(
                rel["kind"] == "proposed_for" and rel["target"] == participant for rel in self._ever(task)
            )
            and not self._news_since_answer(task, participant, evidence)
        ):
            raise ValueError(
                f"{self._name(participant)} has answered that. Suggest it again only with evidence that has changed."
            )
        self.engine.set_pertinence(
            task,
            participant=participant,
            intent=intent,
            status="potential" if awaits else "pertinent",
            because=because,
            basis="inferred",
            evidence=evidence,
            respects={RESPECTS.get(name, name): text for name, text in (respects or {}).items()} or None,
        )
        if awaits:
            self._await(task, participant, awaits, because)
        if together:
            self.engine.contribute(task, participant, "collaborative", because=because)
        if self._holds("undertaken_by", task, participant):
            return
        if participant == ME and not awaits:
            self.engine.undertake(task, ME, because=because)
        elif not self._holds("proposed_for", task, participant):
            self.engine.propose_for(task, participant, because=because)

    def _news_since_answer(self, task, participant, evidence) -> bool:
        """Whether this evidence was not yet cited when the person answered."""
        cited = {
            ref
            for row in self.held["pertinences"].values()
            if row["task_id"] == task and row["scope"].startswith(participant)
            for ref in row["evidence"]
        }
        return bool(
            {str(refs.parse(ref)) for ref in evidence}
            - {str(refs.parse(ref)) for ref in cited if refs.written(ref)}
        )

    def _reworded(self, task, what, because, people):
        """The same task in other words. Someone else's undertaking keeps the words they agreed to."""
        if retention.normalise(what) == retention.normalise(self.held["tasks"][task]["statement"]):
            return
        if {rel["target"] for rel in self._active("undertaken_by", task)} <= {ME}:
            self.engine.revise_statement(task, what, reason=because)

    def _resembling(self, what, serves, people, evidence, arose) -> tuple[str | None, list[dict]]:
        """A task that is plainly this one, or tasks that may be. Words alone settle nothing, either way."""
        from .attention import words

        said, asked = retention.normalise(what), words(what)
        grounds = {refs.parse(text).thing for text in evidence}
        source = {refs.parse(text).thing for text in arose}
        alike = []
        for task, row in self.held["tasks"].items():
            wordings = {retention.normalise(text) for text in self.wordings(task)}
            shared = max(len(asked & words(text)) / (len(asked | words(text)) or 1) for text in wordings)
            cites = {ref.thing for ref, kind in self._references(task) if kind == "rests_on"}
            arises = {ref.thing for ref, kind in self._references(task) if kind == "arises_from"}
            everyone = {
                rel["target"] for rel in self._ever(task) if rel["kind"] in ("proposed_for", "undertaken_by")
            }
            same = {
                "wording": said in wordings,
                "purpose": self._serves(task, serves),
                "people": set(people) <= everyone,
                "grounds": bool(grounds & cites) or bool(source & arises),
            }
            if all(same.values()) and grounds <= cites and not self._stale(task, evidence):
                return task, []
            if same["wording"] or shared >= ALIKE and (same["purpose"] or same["grounds"]):
                alike.append(
                    {
                        "task": task,
                        "what": row["statement"],
                        "standing": self.standing(task),
                        "same": [name for name, value in same.items() if value],
                        "differs": [name for name, value in same.items() if not value]
                        or ["what it rests on has changed since, or more is known"],
                    }
                )
        return None, alike[:4]

    def _stale(self, task, evidence) -> bool:
        """Whether something cited here is newer than what the task rests on."""
        relied = {ref.thing: ref.number or 0 for ref, kind in self._references(task) if kind == "rests_on"}
        return any(
            (refs.parse(text).number or 0) > relied.get(refs.parse(text).thing, 0) for text in evidence
        )

    def wordings(self, task) -> list[str]:
        """How a task has been worded, the present wording first."""
        earlier = [
            event["before"]["statement"]
            for event in self.held["events"]
            if event["task_id"] == task and event["kind"] == "statement_revised"
        ]
        return [self.held["tasks"][task]["statement"], *earlier]

    def _serves(self, task, serves: str) -> bool:
        wanted = retention.normalise(serves)
        return any(
            rel["target"] == serves
            or retention.normalise(self.held["intents"][rel["target"]]["statement"]) == wanted
            for rel in self._active("serves_intent", task)
        )

    def _purpose(self, task, serves, enough_when, because, constraints, people) -> tuple[str, bool]:
        """Relate a task to the intent it serves and to what would be enough. Says whether that is a further intent."""
        served = [rel["target"] for rel in self._active("serves_intent", task)]
        intent = self._intent(serves, people)
        if intent not in served:
            self.engine.relate("serves_intent", task, intent, reason=because)
        outcome = next(
            (
                key
                for key, row in self.held["outcomes"].items()
                if row["intent_id"] == intent
                and retention.normalise(row["statement"]) == retention.normalise(enough_when)
            ),
            None,
        )
        if outcome is None:
            outcome = self._new("outcome", self.held["outcomes"])
            self.engine.add_outcome(outcome, enough_when, intent_id=intent)
        if not any(rel["target"] == outcome for rel in self._active("contributes_to_outcome", task)):
            self.engine.relate(
                "contributes_to_outcome",
                task,
                outcome,
                reason="What would be enough.",
                detail={"constraints": [_text(item, "constraint", 240) for item in constraints or []]},
            )
        return intent, bool(served) and intent not in served

    def _new(self, kind: str, held) -> str:
        from jethro.model import new_id

        made = new_id(kind)
        return made if made not in held else self._new(kind, held)

    def _intent(self, serves: str, people) -> str:
        """An intent by its identifier, or by its words. The same words from two different people are two intents."""
        if serves in self.held["intents"]:
            return serves
        humans = {name for name in people if name != ME}
        for key, row in self.held["intents"].items():
            if retention.normalise(row["statement"]) == retention.normalise(serves):
                others = {
                    rel["target"]
                    for task in self._serving(key)
                    for rel in self._ever(task)
                    if rel["kind"] in ("proposed_for", "undertaken_by")
                } - {ME}
                if not humans or not others or humans & others:
                    return key
        intent = self._new("intent", self.held["intents"])
        self.engine.add_intent(intent, serves)
        return intent

    def _serving(self, intent) -> list[str]:
        return [
            rel["source"]
            for rel in self.held["relationships"].values()
            if rel["kind"] == "serves_intent" and rel["target"] == intent and rel["status"] == "active"
        ]

    def _source(self, came_from: str | None) -> list[str]:
        """The question or other matter this work arose from, so that both can be found from either."""
        if not came_from:
            return []
        from .agenda import Agenda, received

        if received(self.mind) and ":" in came_from and not refs.written(came_from):
            return [refs.of(self.mind, "question", Agenda(self.mind)._known(came_from))]
        return self._evidence([came_from], None)

    def _await(self, task, participant, awaits, because):
        """Hold work back until something is known. An answer to a question it names brings it forward by itself."""
        awaits = _text(awaits, "awaits")
        named = refs.mine(self.mind, awaits, "memory")
        key = named.id if named else awaits.split("@", 1)[0]
        known = key in self._now([key])
        self.engine.add_condition(
            task,
            effect="become_pertinent",
            scope=participant,
            when_kind="answered",
            because=because if known else awaits,
            name=None if known else awaits,
            ref=key if known else None,
        )

    # --- changing -----------------------------------------------------------------

    def change(
        self,
        task,
        change,
        because,
        turn=None,
        who="abigail",
        quote=None,
        what=None,
        found=None,
        evidence=None,
        waits_for=None,
        awaits=None,
        enough_for=None,
        by_hand=None,
    ):
        """Record one thing that happened to a task. A person's part needs that person's own words."""
        from .exchange import worked_on

        if change not in CHANGES:
            raise ValueError("change must be one of: " + ", ".join(CHANGES))
        because = _text(because, "because")
        from . import execution

        execution.claim(self.mind, f"task:{task}:{change}")
        with self._writing(turn, who, by_hand) as visible:
            task, engine = self._task(task), self.engine
            participant = self._named(who, visible)
            if participant != ME:
                because = self._words(participant, visible, quote, because)
            undertaken = self._holds("undertaken_by", task, participant)
            others = [
                rel["target"] for rel in self._active("undertaken_by", task) if rel["target"] != participant
            ]
            if change == "undertake":
                if what and not others:  # they agreed to this much, and not to all that was suggested
                    engine.revise_statement(task, _text(what, "what"), reason=because)
                if not undertaken:
                    engine.undertake(task, participant, because=because)
                if any(row["status"] == "deferred" for row in self._assessed(task, participant)):
                    self._assess(task, participant, because, [], "pertinent")
            elif change == "decline":
                offers = (
                    self._holds("proposed_for", task, participant)
                    if participant != ME
                    else self._active("proposed_for", task)
                )
                if not offers:
                    raise ValueError("That was not suggested to them, or has been answered.")
                for rel in offers:
                    engine.retire_relationship(
                        rel["id"], reason=f"Declined: {because}" if participant != ME else because
                    )
            elif change == "defer":
                if not self._holds("proposed_for", task, participant) + undertaken:
                    raise ValueError(
                        "Only someone it is suggested to, or who has undertaken it, can put it off."
                    )
                self._assess(task, participant, because, [], "deferred")
                if awaits:
                    self._await(task, participant, awaits, because)
            elif change == "misread":
                self._take_back(task, participant, because, what)
            elif change == "suggest again":
                if participant != ME or not evidence:
                    raise ValueError("Suggest something again only with evidence that has changed.")
                cited = self._evidence(evidence, visible)
                self._rest_on(task, cited, because)
                for name in {rel["target"] for rel in self._ever(task) if rel["kind"] == "proposed_for"} - {
                    ME
                }:
                    self._assess(task, name, because, cited)
                    engine.propose_for(task, name, because=because)
            elif change == "begin":
                self._begin(task, participant, because)
            elif change in ("pause", "resume", "release"):
                getattr(engine, change)(task, participant, because=because)
            elif change == "done":
                if not undertaken:
                    raise ValueError("Whoever did the work has to have undertaken it first.")
                shown = self._evidence(evidence, visible)
                run = self._open_run(task, participant) or self._begin(task, participant, because)
                engine.record_result(
                    task,
                    summary=_text(found, "found"),
                    because=because,
                    execution_ids=[run["id"]],
                    evidence=shown,
                )
                engine.finish(task, participant, because=because)
                self._rest_on(task, shown, "What was done rests on it.")
            elif change == "realised":
                if participant == ME and others:
                    raise ValueError(
                        f"{self._name(others[0])} undertook this. Only their words can say that it is finished."
                    )
                if not undertaken:
                    raise ValueError("Whoever did the work has to have undertaken it first.")
                self._realise(
                    task, participant, because, found, self._evidence(evidence, visible), enough_for
                )
            elif change == "still enough":
                if participant == ME and others:
                    raise ValueError(
                        f"{self._name(others[0])} undertook this. Say what has changed, and let them judge."
                    )
                engine.confirm(task, because=because, **_for(self._purpose_named(task, enough_for), because))
                if not enough_for:
                    self._rest_on(
                        task,
                        self._evidence(evidence, visible) + self._as_it_now_stands(task),
                        "Looked at again, and it holds.",
                    )
            elif change == "reconsider":
                engine.reconsider(
                    task,
                    because=because,
                    evidence=self._evidence(evidence, visible),
                    intent=self._purpose_named(task, enough_for),
                )
            elif change == "reword":
                if participant == ME and others:
                    raise ValueError(
                        f"{self._name(others[0])} undertook this as it is worded. Change it only in their words."
                    )
                engine.revise_statement(task, _text(what, "what"), reason=because)
            elif change == "wait":
                for other in waits_for or []:
                    engine.relate("depends_on", task, self._task(other), reason=because)
                if awaits:
                    self._assess(task, participant, because, [], "potential")
                    self._await(task, participant, awaits, because)
                if not waits_for and not awaits:
                    raise ValueError(
                        "Say what it waits for: tasks in waits_for, or what has to be known in awaits."
                    )
            elif change == "ready":
                # Settling a wait retires that wait. It does not undertake the task and it does not drop an undertaking.
                # Evidence settles only the condition whose subject it names. The others stay open, and the task stays
                # waiting. An explicit ready still retires a dependency that has not been realised. With no evidence,
                # a condition is not treated as settled.
                cited: set[str] = set()
                for text in self._evidence(evidence, visible):
                    with suppress(ValueError):
                        parsed = refs.parse(text)
                        cited.update((parsed.id, str(parsed), str(parsed.thing)))
                waiting = [
                    row
                    for row in self.held["conditions"].values()
                    if row.get("task_id") == task and row.get("status") == "waiting"
                ]
                cancelled: set[str] = set()
                for row in waiting:
                    ref = (row.get("when") or {}).get("ref")
                    named = bool(ref) and ref in cited
                    if ref and not named:
                        with suppress(ValueError):
                            parsed = refs.parse(str(ref))
                            named = parsed.id in cited or str(parsed.thing) in cited
                    if named:
                        engine.cancel_condition(row["id"], because=because)
                        cancelled.add(row["id"])
                for rel in self._active("depends_on", task):
                    if self.held["realisations"].get(rel["target"], {}).get("status") != "realised":
                        engine.retire_relationship(rel["id"], reason=because)
                if len(cancelled) == len(waiting):
                    self._assess(task, participant, because, self._evidence(evidence, visible))
            else:  # not needed
                if participant == ME and others:
                    raise ValueError(
                        f"{self._name(others[0])} undertook this. Suggest that it is no longer needed, and let them say."
                    )
                for name in {row["context"]["participant"] for row in self._assessments(task)}:
                    self._assess(task, name, because, [], "unnecessary")
            worked_on(self.mind, visible, task)
        if visible is not None:
            from .attention import witnessed

            witnessed(self, visible, task)  # they were there, so it is no news to them
        return {"status": "recorded", "change": change, **self.describe(task)}

    def _words(self, participant, visible, quote, because) -> str:
        """What a person said, as the reason for a change to their own part."""
        if visible is None:  # typed by that person at the command line, or in Noah
            return because
        if visible["speaker"] is None or self.identify(visible["speaker"]) != participant:
            raise ValueError(
                "Only the person who is speaking can take on, decline or report on their own work."
            )
        if not isinstance(quote, str) or not quote.strip() or quote not in visible["text"]:
            raise ValueError(
                "Quote their exact words from this message. A suggestion is not a commitment until they make it one."
            )
        return f"{because} In their words: “{quote.strip()}”"

    def can(self, task, change, participant) -> bool:
        """Whether this change is open to someone now, so that nobody is offered what would be refused."""
        offered, undertaken = (
            bool(self._holds("proposed_for", task, participant)),
            bool(self._holds("undertaken_by", task, participant)),
        )
        standing, begun = self.standing(task), self._open_run(task, participant)
        going = undertaken and standing not in ("realised", "set aside")
        return {
            "undertake": offered or not undertaken and ME in self.whose(task) and standing not in CLOSED,
            "decline": offered,
            "defer": (offered or undertaken) and standing not in (*CLOSED, "put off"),
            "begin": going and not begun,
            "done": going and standing != "to reconsider",
            "realised": going,
            "still enough": undertaken and standing == "to reconsider",
            "release": undertaken and standing != "set aside",
            "misread": undertaken
            or standing in ("declined", "put off")
            and any(
                rel["kind"] == "proposed_for" and rel["target"] == participant for rel in self._ever(task)
            ),
        }.get(change, False)

    def _open_run(self, task, participant) -> dict | None:
        return next(
            (
                row
                for row in self.held["executions"].values()
                if row["task_id"] == task
                and row["participant_id"] == participant
                and row["status"] in ("in_progress", "paused")
            ),
            None,
        )

    def _begin(self, task, participant, because) -> dict:
        """Begin one participant's own work. In joint work it joins what the others are doing, and otherwise stands apart."""
        joint = {
            rel["target"]
            for rel in self._active("contributes_as", task)
            if rel["detail"].get("mode") == "collaborative"
        }
        others = [
            row["id"]
            for row in self.held["executions"].values()
            if row["task_id"] == task
            and row["participant_id"] != participant
            and row["participant_id"] in joint
        ]
        return self.engine.begin(
            task, participant, because=because, joins=others[0] if others and participant in joint else None
        )

    def _purpose_named(self, task, enough_for) -> str | None:
        """The one intent a judgement is about, when the task serves several."""
        if not enough_for:
            return None
        for rel in self._active("serves_intent", task):
            if enough_for == rel["target"] or retention.normalise(enough_for) == retention.normalise(
                self.held["intents"][rel["target"]]["statement"]
            ):
                return rel["target"]
        raise ValueError("enough_for has to name an intent that this task serves.")

    def _realise(self, task, participant, because, found, shown, enough_for):
        """Judge that a result suffices, for everything the task serves or for one intent, on exactly this evidence."""
        intent = self._purpose_named(task, enough_for)
        context = _for(intent, because)
        waiting = [
            row
            for row in self.results(task)
            if row["status"] == "awaiting judgement" and "execution_ids" in row
        ]
        if participant == ME and not shown and not (waiting and waiting[-1]["evidence"]):
            raise ValueError("Say what shows that it is enough: memory keys, or 'this turn'.")
        if not found and waiting:  # what was done is on record, and is now judged
            self.engine.record_sufficiency(task, result_id=waiting[-1]["id"], because=because, **context)
            shown = shown or waiting[-1]["evidence"]
        else:
            run = self._open_run(task, participant)
            self.engine.record_realisation(
                task,
                summary=_text(found, "found"),
                because=because,
                evidence=shown,
                execution_ids=[run["id"]] if run else None,
                **context,
            )
            if run:
                self.engine.finish(task, participant, because=because)
        self._rest_on(task, shown, "Its result rests on it.")
        for text in shown:  # evidence that had already moved on when it was relied on is a question at once
            ref = refs.mine(self.mind, text, "memory")
            now = self._now([ref.id]).get(ref.id) if ref and ref.number else None
            if ref and ref.number and now != ref.number:
                before = self._said(ref.id, ref.number)["statement"]
                self.engine.reconsider(
                    task,
                    because=f"“{before}” was withdrawn before this was judged."
                    if now is None
                    else f"“{before}” had already become “{self._said(ref.id, now)['statement']}”",
                    intent=intent,
                    evidence=[text] if now is None else [refs.of(self.mind, "memory", ref.id, now)],
                )

    def _take_back(self, task, participant, because, what):
        """Put right what was wrongly taken from someone's words. What was recorded stays in the history, with this reason."""
        because = f"Recorded by mistake. {because}"
        realised = self.held["realisations"].get(task, {}).get("status") == "realised"
        reported = [row for row in self.results(task) if row["reported_by"] in (None, participant)]
        if realised and self._holds("undertaken_by", task, participant):
            self.engine.reopen(task, because=because)
        elif reported and self._holds("undertaken_by", task, participant):
            self.engine.retire_relationship(reported[-1]["evidenced_by"], reason=because)
            if not self._open_run(task, participant):
                self._begin(task, participant, because)
        elif self._holds("undertaken_by", task, participant):
            self.engine.release(task, participant, because=because)
            self.engine.propose_for(task, participant, because=because)
        elif any(row["status"] == "deferred" for row in self._assessed(task, participant)):
            self._assess(task, participant, because, [], "pertinent")
        elif any(rel["kind"] == "proposed_for" and rel["target"] == participant for rel in self._ever(task)):
            self.engine.propose_for(task, participant, because=because)
        else:
            raise ValueError("Nothing is recorded here as theirs.")
        if what:
            self.engine.revise_statement(task, _text(what, "what"), reason=because)

    def _assess(self, task, participant, because, evidence, status="pertinent"):
        """Say how pertinent a task is to one participant now, on this evidence or on what it was judged by before."""
        self.engine.set_pertinence(
            task,
            participant=participant,
            status=status,
            because=because,
            basis="inferred",
            evidence=evidence or self.cited(task),
        )

    # --- reading ------------------------------------------------------------------

    def _by_task(self) -> dict:
        """The workspace arranged by task. It is arranged again only after a saved change, and never inside one."""
        held = self.held
        if self._arranged is None or self._arranged["revision"] != held["revision"] or self._writes:
            found = {name: {} for name in ("relationships", "pertinences", "executions", "ever")}
            resting: dict = {}
            for name in ("relationships", "pertinences", "executions"):
                for row in held[name].values():
                    task = row["source"] if name == "relationships" else row["task_id"]
                    if name == "relationships":
                        found["ever"].setdefault(task, []).append(row)
                    if row.get("status", "active") != "retired" and row.get("active", True):
                        found[name].setdefault(task, []).append(row)
                        if row.get("kind") == "rests_on":
                            resting.setdefault(row["target"], []).append(task)
            asked = {
                note["task_id"] for note in held["reconsiderations"].values() if note["status"] == "pertinent"
            }
            asked |= {
                row["task_id"]
                for row in held["realisations"].values()
                if row["status"] == "under_reconsideration"
            }
            things = {self._thing(row): resting.get(key, []) for key, row in held["references"].items()}
            self._arranged = {
                "revision": held["revision"],
                "reconsider": asked,
                "questions": {},
                "things": things,
                **found,
            }
        return self._arranged

    @staticmethod
    def _thing(row) -> refs.Ref:
        """What one of Jethro's references names, whatever its revision."""
        return refs.Ref(row["authority"], row["kind"], row["identifier"], None, row["instance"])

    def _active(self, kind, task) -> list[dict]:
        return [rel for rel in self._by_task()["relationships"].get(task, []) if rel["kind"] == kind]

    def _ever(self, task) -> list[dict]:
        """Every relationship from this task, with those that have ended."""
        return self._by_task()["ever"].get(task, [])

    def whose(self, task) -> set[str]:
        """Everyone it is suggested to or undertaken by."""
        return {
            rel["target"] for kind in ("undertaken_by", "proposed_for") for rel in self._active(kind, task)
        }

    def _holds(self, kind, task, participant) -> list[dict]:
        return [rel for rel in self._active(kind, task) if rel["target"] == participant]

    def _assessments(self, task) -> list[dict]:
        return self._by_task()["pertinences"].get(task, [])

    def _assessed(self, task, participant) -> list[dict]:
        return [row for row in self._assessments(task) if row["context"]["participant"] == participant]

    def _references(self, task) -> list[tuple[refs.Ref, str]]:
        """What a task rests on and arose from, each at exactly the revision that was relied on."""
        found = []
        for rel in self._by_task()["relationships"].get(task, []):
            if (
                rel["kind"] in ("rests_on", "about", "arises_from")
                and rel["target"] in self.held["references"]
            ):
                row = self.held["references"][rel["target"]]
                found.append((replace(self._thing(row), revision=rel["detail"].get("revision")), rel["kind"]))
        return found

    def _cited_before(self, task) -> list[str]:
        """What a task from before M3.8 cites, in its assessments and beside its results."""
        found = [ref for row in self._assessments(task) for ref in row["evidence"]]
        found += [
            ref for rel in self._active("evidenced_by", task) for ref in rel["detail"].get("rests_on", [])
        ]
        latest: dict = {}
        for ref in (refs.parse(text) for text in found if refs.written(text)):
            if ref.thing not in latest or (ref.number or 0) > (latest[ref.thing].number or 0):
                latest[ref.thing] = ref
        return [str(ref) for ref in latest.values()]

    def cited(self, task) -> list[str]:
        """What a task now rests on, each at exactly the revision that was relied on."""
        return [str(ref) for ref, kind in self._references(task) if kind == "rests_on"] or self._cited_before(
            task
        )

    def arose_from(self, task) -> list[str]:
        """The question or other matter a task came from."""
        source = self.held["tasks"][task]["origin"]["source"]
        return [str(ref) for ref, kind in self._references(task) if kind == "arises_from"] or (
            [str(refs.parse(source))] if refs.written(source) else []
        )

    def behind_task(self, task) -> tuple[set[str], set[str]]:
        """All that a task ever cited, came from, found or waited for, whether or not it still does, and the tasks it came after."""
        held, cited, others = self.held, set(self._cited_before(task)) | set(self.arose_from(task)), set()
        for rel in self._ever(task):
            if rel["target"] in held["references"]:
                cited.add(
                    str(
                        replace(
                            self._thing(held["references"][rel["target"]]),
                            revision=rel["detail"].get("revision"),
                        )
                    )
                )
            elif rel["target"] in held["tasks"]:
                others.add(rel["target"])
            cited |= {text for text in rel["detail"].get("rests_on", []) if refs.written(text)}
            if rel["kind"] == "evidenced_by" and (
                row := held["results"].get(rel["target"]) or held["runs"].get(rel["target"])
            ):
                cited |= {text for text in row.get("evidence") or [] if refs.written(text)}
        for row in held["conditions"].values():
            if row["task_id"] == task and (key := row["when"].get("ref")):
                cited.add(key if refs.written(key) else self._memory(key))
        for note in self.questions(task):
            cited |= {text for row in note["reasons"] for text in row["evidence"] or [] if refs.written(text)}
        return cited, others

    def said_of(self, task) -> list[str]:
        """What was written about a task in free words: how it was ever worded, why it was judged so, and what was found."""
        return [
            *self.wordings(task),
            *(row["because"] for row in self._assessments(task) if row["because"]),
            *(row["found"] for row in self.results(task) if row["found"]),
        ]

    def _as_it_now_stands(self, task) -> list[str]:
        """The same grounds at their present revisions, once someone has looked at them again."""
        cited = [refs.mine(self.mind, text, "memory") for text in self.cited(task)]
        return [
            refs.of(self.mind, "memory", key, revision)
            for key, revision in self._now([ref.id for ref in cited if ref]).items()
        ]

    def results(self, task) -> list[dict]:
        """What the work produced, oldest first, each with the evidence it was given and whether it was judged enough."""
        found: dict = {}
        for rel in self._active("evidenced_by", task):
            row = self.held["results"].get(rel["target"]) or self.held["runs"].get(rel["target"])
            if row is None:
                continue
            enough = rel["detail"].get("establishes_outcome") or rel["target"] == self.held[
                "realisations"
            ].get(task, {}).get("evidence_id")
            held = found.setdefault(
                row["id"],
                {
                    "id": row["id"],
                    "found": row["summary"],
                    "at": row["at"],
                    "reported_by": row.get("reported_by"),
                    "evidence": row.get("evidence") or [],
                    "evidenced_by": rel["id"],
                    **({"execution_ids": row["execution_ids"]} if "execution_ids" in row else {}),
                    "status": "awaiting judgement",
                },
            )
            held["evidence"] = held["evidence"] or rel["detail"].get(
                "rests_on", []
            )  # until M3.8 it was named beside the result
            held["status"] = "judged enough" if enough else held["status"]
        rows, realised = sorted(found.values(), key=lambda row: row["at"]), self.held["realisations"]
        for_all = realised.get(task, {})
        now = {
            row.get("evidence_id")
            for row in (for_all, *(realised[key] for key in for_all.get("contextual") or []))
        }
        for row in rows:
            if row["status"] == "judged enough" and row["id"] not in now and row is not rows[-1]:
                row["status"] = "judged enough at the time"
        return rows

    def standing(self, task) -> str:
        """Where a task has got to, in one phrase."""
        by_task, assessments = self._by_task(), self._assessments(task)
        realised = self.held["realisations"].get(task, {})
        outcome = realised.get("status")
        if (
            outcome == "superseded"
            or assessments
            and all(row["status"] == "unnecessary" for row in assessments)
        ):
            return "set aside"
        if task in by_task["reconsider"]:
            return "to reconsider"
        partly = {
            row["context"]["intent"]
            for key in realised.get("contextual") or []
            if (row := self.held["realisations"][key])["status"] == "realised"
        }
        if (
            outcome == "realised"
            or partly
            and partly >= {rel["target"] for rel in self._active("serves_intent", task)}
        ):
            return "realised"
        undertaken = self._active("undertaken_by", task)
        if not undertaken and not self._active("proposed_for", task):
            return "let go" if any(rel["kind"] == "undertaken_by" for rel in self._ever(task)) else "declined"
        if assessments and all(row["status"] == "deferred" for row in assessments):
            return "put off"
        if (
            self._active("depends_on", task)
            and any(not dep["met"] for dep in self.engine.navigate(task, history_limit=1)["dependencies"])
            or (assessments and all(row["status"] == "potential" for row in assessments))
        ):
            return "waiting"
        if partly:
            return "enough for part of its purpose"
        working = [row for row in by_task["executions"].get(task, []) if row["status"] != "finished"]
        results = self.results(task)
        if results and not (working and working[-1].get("began_at", "") > results[-1]["at"]):
            return "done, and not yet judged enough"
        if undertaken and working:
            return "paused" if working[-1]["status"] == "paused" else "in progress"
        return "undertaken" if undertaken else "suggested"

    def matters(self, task) -> dict[str, str]:
        """What could change about a task that someone would want to know, each as a short mark.

        A task can stay open while its reasons, what it waits for or what it rests on change. Its standing alone would not
        show that. These marks are compared with those of the last time a person was told.
        """
        held, names = (
            self.held,
            [ref.id for ref in (refs.mine(self.mind, text, "memory") for text in self.cited(task)) if ref],
        )
        parts = {
            "where it stands": self.standing(task),
            "its wording": held["tasks"][task]["statement"],
            "who has it": sorted(
                (rel["kind"], rel["target"])
                for kind in ("undertaken_by", "proposed_for")
                for rel in self._active(kind, task)
            ),
            "its reasons": sorted(
                (row["scope"], row["status"], row["because"]) for row in self._assessments(task)
            ),
            "what it waits for": sorted(
                (rel["target"], held["realisations"].get(rel["target"], {}).get("status") == "realised")
                for rel in self._active("depends_on", task)
            )
            + sorted(
                row["id"]
                for row in held["conditions"].values()
                if row["task_id"] == task and row["status"] == "waiting"
            ),
            "what it rests on": sorted(self._now(names).items()),
            "what would be enough": sorted(
                (held["outcomes"][rel["target"]]["statement"], rel["detail"].get("constraints", []))
                for rel in self._active("contributes_to_outcome", task)
            ),
            "the question about its result": sorted(
                row["because"] for note in self.questions(task) for row in note["reasons"]
            ),
        }
        return {name: mark(value) for name, value in parts.items()}

    def questions(self, task) -> list[dict]:
        """Why a result is in question, with the exact evidence that raised it and how it was reached."""
        arranged = self._by_task()
        if (
            task not in arranged["reconsider"]
        ):  # Jethro is asked only where a question is open, since it reads the whole task to answer
            return []
        if task not in arranged["questions"]:
            arranged["questions"][task] = [
                {
                    "id": note["id"],
                    "from": str(refs.parse(note["origin"]).thing)
                    if refs.written(note["origin"] or "")
                    else note["origin"],
                    "reasons": [
                        {key: row[key] for key in ("because", "evidence", "at")} for row in note["grounds"]
                    ],
                }
                for note in self.engine.navigate(task, history_limit=1)["reconsiderations"]
                if note["grounds"]
            ]
        return arranged["questions"][task]

    def in_question(self, task) -> dict[str, dict]:
        """Everything that put this result in question and is still open, each under a mark of its own: why, since when, and in which turns of this mind it was kept."""
        if self.standing(task) != "to reconsider":
            return {}
        found = {}
        for row in (row for note in self.questions(task) for row in note["reasons"]):
            kept = [
                ref
                for ref in (refs.mine(self.mind, text, "memory") for text in row["evidence"])
                if ref and ref.number
            ]
            found[mark([sorted(row["evidence"]), row["at"]])] = {
                "because": row["because"],
                "at": row["at"],
                "kept_in": [
                    {name: body.get(name) for name in ("session", "turn", "by_hand")}
                    for body in (self._said(ref.id, ref.number) for ref in kept)
                ],
            }
        return found or {
            mark(["reopened", [row.get("evidence_id") for row in self._judged(task)]]): {
                "because": "Its result was taken back.",
                "at": None,
                "kept_in": [],
            }
        }

    def _reasons(self, task) -> list[dict]:
        return sorted(
            (row for note in self.questions(task) for row in note["reasons"]),
            key=lambda row: row["at"] or "",
            reverse=True,
        )

    def why_in_question(self, task) -> list[str]:
        """What changed, each changed thing once and the newest first. One memory can be put otherwise many times and reach a task on many paths, and all of that is one question: whether the result holds with what it says now."""
        found: dict[str, list[dict]] = {}
        for row in self._reasons(task):
            things = [str(refs.parse(text).thing) for text in row["evidence"] if refs.written(text)]
            found.setdefault(things[0] if things else row["because"], []).append(row)
        said = []
        for rows in found.values():
            last = min(
                (row for row in rows if row["evidence"] == rows[0]["evidence"]),
                key=lambda row: len(row["because"]),
            )  # with its latest wording, and in the most direct way
            more = len({row["because"] for row in rows}) - 1
            said.append(
                last["because"]
                + (
                    f" ({more} more of these reasons came of the same memory, in an earlier wording or on another path.)"
                    if more
                    else ""
                )
            )
        return list(dict.fromkeys(said))

    def describe(self, task, *, full: bool = False) -> dict:
        """One task, with the reasons a person would ask for. Every part comes from what was recorded."""
        from . import cognition

        held, card = self.held, self.engine.navigate(task, history_limit=20)
        assessments = self._assessments(task)
        people: dict[str, list[str]] = {}
        for rel in (*self._active("undertaken_by", task), *self._active("proposed_for", task)):
            people.setdefault(
                "undertaken by" if rel["kind"] == "undertaken_by" else "suggested to", []
            ).append(self._name(rel["target"]))
        commitment = (
            "undertaken"
            if "undertaken by" in people
            else "suggested"
            if "suggested to" in people
            else "none"
        )
        needed = self._active("contributes_to_outcome", task)
        awaited = [
            row["when"]["name"] or f"an answer to {row['when']['ref']}"
            for row in held["conditions"].values()
            if row["task_id"] == task and row["status"] == "waiting"
        ]
        shown = {
            "task": task,
            "what": card["task"]["statement"],
            "standing": self.standing(task),
            "commitment": commitment,
            "awaits_decision": commitment == "suggested",
            **people,
            "why": list(
                dict.fromkeys(
                    ANSWERED.sub("What it waited for has been answered.", row["because"])
                    for row in assessments
                )
            ),
            "serves": [
                held["intents"][rel["target"]]["statement"] for rel in self._active("serves_intent", task)
            ],
            "enough_when": [held["outcomes"][rel["target"]]["statement"] for rel in needed],
            "rests_on": self.grounds(task),
        }
        optional = {
            "constraints": [text for rel in needed for text in rel["detail"].get("constraints", [])],
            "waits_for": [
                {"task": dep["task_id"], "what": held["tasks"][dep["task_id"]]["statement"]}
                for dep in card["dependencies"]
                if not dep["met"]
            ],
            "awaits": awaited,
            "settled": [
                {"status": row["status"], "when": row.get("when")}
                for row in held["conditions"].values()
                if row.get("task_id") == task and row.get("status") in ("met", "cancelled")
            ],
            "settled_dependencies": [
                {"task": dep["task_id"], "what": held["tasks"][dep["task_id"]]["statement"]}
                for dep in card["dependencies"]
                if dep.get("met") and dep.get("task_id") in held["tasks"]
            ],
            "came_from": "; ".join(self.arose_from(task)),
            "reconsider_because": self.why_in_question(task)
            or [note["because"] for note in card["reconsiderations"]],
            "found": [row["found"] for row in self.results(task)],
            "enough_for": [
                held["intents"][row["context"]["intent"]]["statement"]
                for row in card["sufficiency"]
                if row["status"] == "realised" and row["context"]["intent"]
            ],
            "follows": card["succession"]["predecessors"],
            "worded_before": self.wordings(task)[1:],
            "relied_on_by": [row["task_id"] for row in card["affects"]],
            "worked_out_first": cognition.investigation(self.mind, task),
        }
        shown |= {name: value for name, value in optional.items() if value}
        if full:
            shown["reference"] = refs.of(self.mind, "task", task, service="jethro")
            shown["results"] = self.results(task)
            shown["history"] = [
                {
                    "at": event["at"][:19],
                    "what": event["kind"].replace("_", " "),
                    "because": event["reason"],
                    **(
                        {
                            "by": self._name(event["by"]["participant_id"]),
                            "known_by": event["by"]["established_by"],
                        }
                        if event.get("by")
                        else {}
                    ),
                }
                for event in card["history"]
                if event["kind"] != "reference_added"
            ]
        return shown

    def grounds(self, task) -> list[dict]:
        """What a task rests on: the words that were relied on, and what became of them since."""
        found = []
        for text in self.cited(task):
            ref = refs.mine(self.mind, text, "memory")
            if ref is None:
                state, why = refs.verify(self.mind, text)
                found.append(
                    {"ref": text, "checked": state, **({} if state == refs.VERIFIED else {"note": why})}
                )
                continue
            now = self._now([ref.id]).get(ref.id)
            relied = ref.number or now
            lost = now is not None and relied > now  # the mind was put back to before this was said
            row = {
                "ref": text,
                "says": self._said(ref.id, relied)["statement"] if now and not lost else None,
                "stands": "withdrawn"
                if now is None
                else "no longer held"
                if lost
                else "as it was"
                if now == relied
                else "changed since",
            }
            if now and now != relied:
                row["now"] = {
                    "ref": refs.of(self.mind, "memory", ref.id, now),
                    "says": self._said(ref.id, now)["statement"],
                }
            found.append(row)
        return found

    def find(self, view="open", about="", task=None, limit=10, speaker=None, skip=0, part=None):
        """A projection of the tasks. It lists, and changes nothing. Without a limit (None) it lists them all, and otherwise it says what it leaves out.
        ``part`` is one long part of one task, to read on in it."""
        with self.still():
            if part is None:
                return self._find(view, about, task, limit, speaker, skip)
            if task is None or part not in PARTS:
                raise ValueError("part goes with task, and is one of: " + ", ".join(PARTS))
            shown = self.describe(task := self._task(task), full=True)
            rows = (
                list(dict.fromkeys(row["because"] for row in self._reasons(task)))
                if part == "every_reason"
                else shown.get(part, [])
            )
            return {
                "task": shown["task"],
                "what": shown["what"],
                "standing": shown["standing"],
                "part": part,
                "of": len(rows),
                "skipped": (skip := max(0, skip)),
                part: (rows[::-1] if part in NEWEST_LAST else rows)[skip:],
            }

    def _find(self, view, about, task, limit, speaker, skip):
        if task is not None:
            return self.describe(self._task(task), full=True)
        if view not in VIEWS:
            raise ValueError("view must be one of: " + ", ".join(VIEWS))
        from .attention import words

        speaker = speaker or retention.participant()
        them = self.identify(speaker) if speaker else None
        asked, rows = words(about), []
        for key in self.held["tasks"]:
            standing = self.standing(key)
            if (view == "finished") != (standing in CLOSED):
                continue
            whose = self.whose(key)
            if (
                view == "mine"
                and ME not in whose
                or view == "yours"
                and (not them or them not in whose)
                or view == "suggested"
                and not self._active("proposed_for", key)
                or view in ("waiting", "reconsider")
                and view not in standing
            ):
                continue
            shared = len(asked & words(self.wording(key)))
            if asked and not shared:
                continue
            rows.append((-shared, self.held["tasks"][key]["created_at"], key))
        rows.sort()
        skip = max(0, skip)
        shown = rows[skip:] if limit is None else rows[skip : skip + max(1, min(limit, MOST))]
        left = len(rows) - skip - len(shown)
        return {
            "found": len(rows),
            **({"skipped": skip} if skip else {}),
            **(
                {
                    "not_shown": f"{left} more. Ask again with skip {skip + len(shown)}, or narrow it with view or about."
                }
                if left > 0
                else {}
            ),
            "tasks": [self.describe(key) for *_, key in shown],
            "intents": {key: row["statement"] for key, row in list(self.held["intents"].items())[-8:]},
        }

    def wording(self, task) -> str:
        held = self.held
        return " ".join(
            [
                held["tasks"][task]["statement"],
                *(held["intents"][rel["target"]]["statement"] for rel in self._active("serves_intent", task)),
                *(
                    held["outcomes"][rel["target"]]["statement"]
                    for rel in self._active("contributes_to_outcome", task)
                ),
            ]
        )

    # --- when understanding changes ------------------------------------------------

    def behind(self) -> int:
        """How many changes of the mind the tasks have not followed yet."""
        return (
            max(0, self.engine_of_mind.store.revision() - self._followed().get("revision", 0))
            if self.held["tasks"]
            else 0
        )

    def _followed(self) -> dict:
        """How far Jethro has read this mind's changes. It saves that together with what they did. Until M3.8 a file said it."""
        position, path = (
            self.engine.feed(self._mind_named())["position"],
            self.mind.home / "tasks" / "seen.json",
        )
        if position is None and path.exists():
            return {"revision": read_json(path)["mind_revision"]}
        return position or {}

    def _mind_named(self) -> str:
        return f"abigail:{refs.instance(self.mind)}"

    def catch_up(self) -> list[str]:
        """Follow what has changed in the mind since the last look, and ask again where a result rested on it.

        Nothing is invalidated. A realised task whose evidence changed gets a question. An answer that some work was
        waiting for brings that work forward. The mind's change is saved first, and this follows it, at once or after an
        interruption. Jethro saves what the changes did together with how far it has read, or neither.
        """
        from .interactive import exclusive_lock

        store = self.engine_of_mind.store
        if self._followed() == store.position() or self.mind.paused.exists():
            return []
        with exclusive_lock(self.mind.home / "authority.lock"):
            seen, now, source = self._followed(), store.position(), self._mind_named()
            with self._saving():
                self._carry_over()
                if not store.leads_on(
                    seen
                ):  # the mind was put back to an earlier state, and may have grown since
                    return self._put_back(source, now)
                planned = (
                    [
                        step
                        for change in store.changes(seen.get("revision", 0))
                        for step in self._follow(change, late=not seen)
                    ]
                    if self.held["tasks"]
                    else []
                )
                done = self.engine.take_up(
                    source,
                    planned,
                    after=self.engine.feed(source)["position"],
                    through=now,
                    because="The tasks have followed the mind this far.",
                )
        moved = [
            row["task_id"]
            for result in done["results"]
            for row in (result["reconsiderations"] if isinstance(result, dict) else result)
        ]
        return list(dict.fromkeys(moved))

    # --- what goes first ---------------------------------------------------------------------

    def prefer(
        self, first, then, because, reasons, turn, intent=None, evidence=None, holds_until=None
    ) -> dict:
        """Record that one task goes before another, for Abigail. A new judgement of the same two takes the place of the earlier one, which stays in the history."""
        with self._writing(turn) as visible:
            cites = self._evidence(evidence, visible) if evidence else []
            self.engine.prefer(
                self._task(first),
                self._task(then),
                because=_text(because, "because"),
                reasons=reasons,
                participant=ME,
                intent=self._known_intent(intent),
                evidence=cites,
                holds_until=holds_until,
            )
        return {"status": "judged", **self.order(intent=intent)}

    def _known_intent(self, intent) -> str | None:
        if intent is None or intent in self.held["intents"]:
            return intent
        found = [
            key
            for key, row in self.held["intents"].items()
            if retention.normalise(row["statement"]) == retention.normalise(intent)
        ]
        if len(found) != 1:
            raise ValueError("Name an intent by the id that task_find gives.")
        return found[0]

    def order(self, whom="abigail", intent=None) -> dict:
        """The open work of one participant in groups. Nothing here is a score."""
        if whom.casefold() not in retention.SELF and whom.casefold() not in retention.SPEAKER:
            raise ValueError("whom is 'abigail' or 'speaker'.")
        seen = self.engine.order(
            participant=self._called(whom, None), intent=self._known_intent(intent), changed=self._moved_on
        )

        def said(task):
            return self.held["tasks"][task]["statement"]

        return {
            "groups": [
                [
                    {
                        "task": row["task_id"],
                        "what": said(row["task_id"]),
                        "ready": row["ready"],
                        "waiting_since": row["since"],
                        "passed_over_by": row["passed_over"],
                        "goes_first_because": [
                            {
                                "before": said(one["then"]),
                                "because": one["because"],
                                "reasons": one["reasons"],
                            }
                            for one in row["before"]
                        ],
                    }
                    for row in group
                ]
                for group in seen["groups"]
            ],
            "next": seen["next"],
            "contradictions": seen["contradictions"],
            "lapsed": seen["lapsed"],
            "look_again": seen["look_again"],
            "overlooked": seen["overlooked"],
            "note": seen["note"],
        }

    def _moved_on(self, text: str) -> bool:
        """Whether a memory that a judgement cites has been revised or withdrawn since."""
        named = refs.mine(self.mind, text, "memory")
        return bool(named and named.number and self._now([named.id]).get(named.id) != named.number)

    def _put_back(self, source, now) -> list[str]:
        """Compare what the tasks rest on with what the mind holds, when its changes no longer lead from one to the other."""
        ours = [thing for thing in self._by_task()["things"] if refs.mine(self.mind, str(thing), "memory")]
        held, because = (
            self._now([thing.id for thing in ours]),
            "This mind was brought back to an earlier state.",
        )
        asked = self.engine.reconcile(
            source, {str(thing): held.get(thing.id) for thing in ours}, position=now, because=because
        )["asked"]
        for thing in ours:  # a revision number can have come round again, with other words
            again = held.get(thing.id) and self._said(thing.id, held[thing.id])["retained_at"][:19]
            for task in self._by_task()["things"][thing] if again else []:
                if (
                    task not in asked
                    and self._concluded(task)
                    and self._relied_before(task, thing, held[thing.id], again)
                ):
                    self.engine.reconsider(
                        task,
                        because=f"{because} What it rests on was written again since.",
                        evidence=[refs.of(self.mind, "memory", thing.id, held[thing.id])],
                    )
                    asked.append(task)
        return asked

    def _relied_before(self, task, thing, revision, written) -> bool:
        """Whether the task relied on a revision of this number before the one that has it now was written."""
        return any(
            rel["kind"] == "rests_on"
            and rel["at"][:19] < written
            and rel["detail"].get("revision") == str(revision)
            and self._thing(self.held["references"][rel["target"]]) == thing
            for rel in self._by_task()["relationships"].get(task, [])
        )

    def arising(self, source: str) -> list[dict]:
        """The tasks that arose from one thing, such as a question on the agenda."""
        return [
            {"task": key, "what": row["statement"], "standing": self.standing(key)}
            for key, row in self.held["tasks"].items()
            if any(refs.same(text, source) for text in self.arose_from(key))
        ]

    def _follow(self, change, late) -> list[dict]:
        """What to tell Jethro about one change of the mind. Nothing is saved here."""
        planned, delivery = (
            [],
            f"mind-{change['revision']}-{self.engine_of_mind.store.written_as(change['revision'])}",
        )
        for key, revision, because, answered, against, at in filter(
            None, (self._news(*ref) for ref in change["refs"])
        ):
            reached = (
                self.engine_of_mind.store.reaching([key, *against])
                if because
                else {"complete": True, "items": []}
            )
            if not reached["complete"]:
                because += " More leans on it than could be followed, so other work may be affected too."
            news = refs.of(self.mind, "memory", key, revision)
            for item in reached["items"]:
                ref = refs.parse(refs.of(self.mind, "memory", item["key"]))
                everyone = self._by_task()["things"].get(ref, [])
                resting = [
                    task
                    for task in everyone
                    if self._older(task, ref, item["key"] == key and revision, at, late)
                ]
                if not resting:
                    continue
                reason, name = because, f"{delivery}-{hashlib.sha256(item['key'].encode()).hexdigest()[:12]}"
                if item["key"] == key and not self._came_round(
                    ref
                ):  # Jethro asks only those who rest on an earlier revision
                    planned.append(
                        _step(
                            "reference_changed", name, because, reference=news, evidence=[news], counted=True
                        )
                    )
                    continue
                if item["key"] != key and (held := self._now([item["key"]]).get(item["key"])):
                    reason += f" It bears on this through “{self._said(item['key'], held)['statement']}”"
                if set(resting) == set(everyone) and item["key"] != key:
                    planned.append(
                        _step("reference_changed", name, reason, reference=str(ref), evidence=[news])
                    )
                else:  # some already rest on the changed thing, and need no question
                    planned += [
                        _step("reconsider", f"{name}-{task}", reason, task_id=task, evidence=[news])
                        for task in resting
                        if self._concluded(task)
                    ]
            planned += [
                _step(
                    "apply_event",
                    f"{delivery}-{hashlib.sha256(target.encode()).hexdigest()[:12]}-answer",
                    f"{news} answers it.",
                    kind="answered",
                    ref=target,
                )
                for target in answered
                if any(
                    row["status"] == "waiting" and row["when"]["ref"] == target
                    for row in self.held["conditions"].values()
                )
            ]
        return planned

    def _came_round(self, ref) -> bool:
        """Whether this memory was once put back, so that its revision numbers no longer say which came first."""
        held = {key for key, row in self.held["references"].items() if self._thing(row).thing == ref.thing}
        return any(
            row["reference_id"] in held
            and (row["basis"] == "returned" or any(int(one) > int(then) for one, then in row["order"]))
            for row in self.held["known_revisions"].values()
        )

    def _judged(self, task) -> list[dict]:
        """Every judgement of whether a task's result is enough: the general one, and one for each purpose."""
        whole = self.held["realisations"].get(task)
        return (
            [whole, *(self.held["realisations"][key] for key in whole.get("contextual") or [])]
            if whole
            else []
        )

    def _concluded(self, task) -> bool:
        return any(row["status"] in ("realised", "under_reconsideration") for row in self._judged(task))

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
        because, supported = None, []
        if revision > 1:
            before = json.loads(store.entry(kind, stored, revision - 1)["text"])
            if record.get("withdrawn"):
                because = f"“{record['statement']}” was withdrawn."
            elif before["statement"] != record["statement"]:
                because = f"“{before['statement']}” now reads “{record['statement']}”"
            supported = [
                ref[1] for relation, ref in before["relates"] if relation == "supports"
            ]  # a correction may have dropped the link
        # Something that refines a question or a dissonance says how that stands. It does not stand against what was found about it.
        against = [
            ref[1]
            for relation, ref in record["relates"]
            if relation == "contradicts"
            or relation == "refines"
            and record["pertinence"].get("dissonance")
            and self._sort(ref[1]) not in ("question", "dissonance", "reopening")
        ]
        if because is None and against:
            because = f"New understanding stands against it: “{record['statement']}”"
        return (
            (key, revision, because, answered, against + supported, record["retained_at"])
            if because or answered
            else None
        )

    def _sort(self, key: str) -> str | None:
        """The kind of a memory as it stands now, or None if it was withdrawn."""
        held = self._now([key]).get(key)
        return self._said(key, held)["kind"] if held else None

    def _older(self, task, ref, revision, at, late) -> bool:
        """Whether the task still rests on what stood before this change."""
        relied = next(
            (
                found.number
                for found, kind in self._references(task)
                if kind == "rests_on" and found.thing == ref.thing
            ),
            None,
        )
        if revision and relied is not None:
            return relied < revision or self._relied_before(task, ref.thing, relied, at[:19])
        return not late or self.held["tasks"][task]["created_at"][:19] < at[:19]


def _long(value) -> int:
    return len(json.dumps(value, ensure_ascii=False))


def fitting(found: dict, room: int = ROOM) -> dict:
    """The same answer, short enough for a host to show it whole. What it leaves out is counted, with how to read on. A person's own views are not shortened."""
    if not isinstance(found, dict) or _long(found) <= room:
        return found
    if "tasks" in found:
        rows, left = [], room - _long({**found, "tasks": []}) - 200
        for row in found["tasks"]:
            row = _fitting(row, room // 4, False)
            if rows and _long(row) > left:
                break
            rows.append(row)
            left -= _long(row)
        behind = found.get("skipped", 0) + len(rows)
        return {
            **found,
            "tasks": rows,
            **(
                {
                    "not_shown": f"{found['found'] - behind} more. Ask again with skip {behind}, or narrow it with view or about."
                }
                if found["found"] > behind
                else {}
            ),
        }
    return _fitting(found, room, True)


def _fitting(shown: dict, room: int, alone: bool) -> dict:
    """One task. Short parts are given whole, and the long ones share what is left."""
    lists = {name: value for name, value in shown.items() if isinstance(value, list) and len(value) > 1}
    left, less = room - _long({**shown, **dict.fromkeys(lists, [])}) - 600, {}
    for place, (name, value) in enumerate(
        sorted(lists.items(), key=lambda row: (row[0] != "history", _long(row[1])))
    ):
        share, kept = (
            min(
                left // (len(lists) - place),
                room // 10 if name == "history" and "part" not in shown else room,
            ),
            [],
        )
        rows = value[::-1] if name in NEWEST_LAST and shown.get("part") != name else value
        for row in rows:
            if kept and _long([*kept, row]) > share:
                break
            kept.append(row)
        left -= _long(kept)
        if len(kept) < len(value):
            shown = {**shown, name: kept if rows is value else kept[::-1]}
            after = shown.get("skipped", 0) + len(kept)
            less[name] = f"{len(value) - len(kept)} more." + (
                f" task_find with this task, part '{name}' and skip {after} shows them."
                if alone and name in PARTS
                else ""
            )
    return {**shown, "not_shown": less} if less else shown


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
if they take on only part of it, or another way of doing it, give that as what. "Maybe", "sounds good" or thanks is not taking it on.
When they say of their own accord that they will do something here, record it in the same way: suggest it, then undertake with their words.
If they put it off, record defer. If they say that you took their words wrongly, record misread with their words, and it is put right. And do
not raise it again once they have answered. A task is not its wording: when you are told that something like it is already held, say
whether it is the same task (same_as), or another one and why (distinct_because).
That work was carried out (done) and that it was enough (realised) are different. When what a result rested on changes, look again:
say 'still enough' with your reason, or do it again and record it as realised with what you now find."""


def tools(capability, mind) -> tuple[list, dict]:
    """The three task tools for the native host."""
    text = {"type": "string"}
    several = {"type": "array", "items": text}

    def schema(required, **properties):
        return {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        }

    evidence = {
        **several,
        "description": "Memory keys, or 'this turn' for what was just retained from this message. A key with @revision "
        "means exactly that revision",
    }
    declared = [
        capability(
            "task_suggest",
            "Record work that has become pertinent. For yourself it is undertaken at once. For a person it is a "
            "suggestion and nothing more.",
            input_schema=schema(
                ["what", "whom", "because", "serves", "enough_when", "evidence", "turn"],
                what=text,
                whom={
                    **several,
                    "description": "'abigail', 'speaker', a person's name, or several when it is joint work",
                },
                because={"type": "string", "description": "Why it is pertinent now, to them"},
                serves={
                    "type": "string",
                    "description": "The intent it serves, or the id of one that task_find lists",
                },
                enough_when={
                    "type": "string",
                    "description": "What would show that it is sufficiently realised",
                },
                evidence=evidence,
                turn=text,
                waits_for={**several, "description": "Tasks that have to come first"},
                awaits={
                    "type": "string",
                    "description": "What has to be known first: the key of a retained question, or words",
                },
                constraints=several,
                came_from={"type": "string", "description": "The question or agenda item it arose from"},
                respects={
                    "type": "object",
                    "properties": {name: text for name in retention.DIMENSIONS},
                    "additionalProperties": False,
                },
                quote={"type": "string", "description": "Their exact words, if they asked for this"},
                same_as={
                    "type": "string",
                    "description": "A task already held that this is, now pertinent in another way or in other words",
                },
                distinct_because={
                    "type": "string",
                    "description": "Why this is another task than one it resembles",
                },
                follows={
                    "type": "string",
                    "description": "An earlier task of which this is a further occasion",
                },
                found={
                    "type": "string",
                    "description": "For your own work that this answer completes: what it found",
                },
                investigated={
                    "type": "object",
                    "description": "Needed when you put a question to a person that they did not ask for: what you did about it yourself first",
                    "properties": {
                        **{
                            name: {"type": "string", "description": text_}
                            for name, text_ in INVESTIGATED.items()
                        },
                        "considered": {
                            **several,
                            "description": "Keys of earlier answers that you took into account",
                        },
                    },
                    "additionalProperties": False,
                },
            ),
        ),
        capability(
            "task_change",
            "Record what happened to a task. For the speaker's own part give who 'speaker' and quote their exact "
            "words. done: the work was carried out. realised: it is enough, and evidence shows it. still enough: looked at "
            "again, and it holds. wait: with waits_for or awaits. defer: they put it off. misread: their words were taken wrongly.",
            input_schema=schema(
                ["task", "change", "because", "turn"],
                task=text,
                change={"type": "string", "enum": list(CHANGES)},
                because=text,
                turn=text,
                who={"type": "string", "description": "'abigail' or 'speaker'"},
                quote=text,
                what={
                    "type": "string",
                    "description": "The new wording, for reword. For undertake, what "
                    "they agreed to, whenever that is not everything the task says",
                },
                found={"type": "string", "description": "What was found or achieved, for done and realised"},
                evidence=evidence,
                waits_for=several,
                awaits=text,
                enough_for={
                    "type": "string",
                    "description": "One intent that it serves, when it is enough for that one and not for all",
                },
            ),
        ),
        capability(
            "task_find",
            "Look at the work this mind knows of. mine: Abigail's. yours: the speaker's. Give task to see one in "
            "full, with why it exists, what it rests on and its history. If something is long, not_shown says how many more there are, and part with skip reads on in it.",
            input_schema=schema(
                [],
                view={"type": "string", "enum": list(VIEWS)},
                about=text,
                task=text,
                limit={"type": "integer", "description": f"At most {MOST}. not_shown says what was left out"},
                skip={"type": "integer", "description": "How many to pass over, for the rest of a long list"},
                part={
                    "type": "string",
                    "enum": list(PARTS),
                    "description": "With task: only this part of it, the newest first. every_reason: each reason for which its result is in question singly, where reconsider_because gives each changed memory once",
                },
            ),
        ),
    ]

    reasons = {
        "type": "array",
        "items": schema(
            ["tier", "weighs", "because"],
            tier={"type": "string", "enum": ["foundational", "domain", "intentional", "situational"]},
            weighs={
                "type": "string",
                "enum": [
                    "dissonance",
                    "value",
                    "dependency",
                    "consequence",
                    "commitment",
                    "timeliness",
                    "readiness",
                    "repetition",
                    "recency",
                    "capacity",
                ],
            },
            because=text,
        ),
    }
    declared += [
        capability(
            "task_prefer",
            "Judge that one task goes before another, here, and why. It is a comparison and no score. That something is new, often said, ready or affordable is told, and is not enough.",
            input_schema=schema(
                ["first", "then", "because", "reasons", "turn"],
                first=text,
                then=text,
                because=text,
                reasons=reasons,
                turn=text,
                intent={"type": "string", "description": "The intent for which this holds, if not for all"},
                evidence=evidence,
                holds_until={"type": "string", "description": "A time after which it no longer holds"},
            ),
        ),
        capability(
            "task_order",
            "What goes before what in your own open work, or for one intent: groups from recorded judgements and dependencies, with what contradicts, has lapsed, should be judged again, or keeps being passed over.",
            input_schema=schema(
                [], whom={"type": "string", "description": "'abigail' (usual) or 'speaker'"}, intent=text
            ),
        ),
    ]

    def guarded(name):
        def call(**arguments):
            tasks = None
            try:
                tasks = open_tasks(mind)
                tasks.catch_up()
                return fitting(getattr(tasks, name)(**arguments))
            except Exception as error:  # the caller is a model, and needs to know why
                if tasks is not None and not isinstance(error, (ValueError, TypeError, tasks.errors)):
                    raise
                return {"status": "refused", "reason": str(error)[:400]}

        return call

    return declared, {
        f"abigail.task_{name}": guarded(name) for name in ("suggest", "change", "find", "prefer", "order")
    }
