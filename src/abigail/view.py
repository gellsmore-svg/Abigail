"""One open mind, for a program that shows it: requests and answers as lines of JSON.

    abigail view

The program that starts this, such as Noah, sends one request a line, ``{"id": 1, "op": "look", "ref": "..."}``, and gets one
answer a line. It ends when its input ends. It opens no port and runs no longer than the program that started it.

Everything is read from its owner when it is asked for: memories from this mind, tasks from Jethro. ``answer`` and
``correct`` act through the same commands as the command line does. Who is looking is settled by whoever starts this, as
in every other session, and a request cannot say otherwise.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from . import (
    __version__,
    agenda,
    briefing,
    controls,
    enquiry,
    exchange,
    exchange_cli,
    minds,
    navigation,
    overview,
    refs,
    reports,
    retention,
    suppliers,
    tasks,
    worker,
)
from .attention import attend, lately, read
from .cognition import Cognition
from .cognition import _root as cognition_root
from .graph import Graph
from .scrutiny import Examinations
from .self_description import SelfDescription

SCHEMA = "abigail.view.v1"
OWNERS = ("abigail", "jethro", "mahalath")
SAID = ("statement", "kind", "attribution", "context", "useful_when", "retained_at", "pertinence")


class View:
    """What one person can see of one mind, and do in it."""

    def __init__(self, mind):
        self.mind, self.viewer = mind, retention.participant()

    def _tasks(self):
        if not tasks.begun(self.mind) or not tasks.root(self.mind):
            return None
        work = tasks.open_tasks(self.mind)
        work.catch_up()
        return work

    def hello(self) -> dict:
        """What this can show, to whom, and whether anything is in the way."""
        settings, work = retention.settings(self.mind), tasks.root(self.mind)
        behind = tasks.open_tasks(self.mind).behind() if work and tasks.begun(self.mind) else 0
        identity = refs.instance(self.mind)
        return {
            "schema": SCHEMA, "owners": list(OWNERS), "instances": {name: [identity] for name in OWNERS}, "mind": identity,
            "name": minds.name_of(self.mind), "others": [name for name, home in minds.known().items() if home.resolve() != self.mind.home], "version": __version__, "distribution": (suppliers.distribution() or {}).get("version"),
            "components": self._components(), "care": minds.cared(self.mind)[-5:], "speed": reports.speed(self.mind), "reports": reports.KINDS, "viewer": self.viewer, "exchanges": list(exchange.endpoints(self.mind)),
            "remembers": settings.get("domain"), "paused": self.mind.paused.exists(), "tasks": bool(work), "not_yet_followed": behind,
            "answers": list(ANSWERS), "audience": "Everyone who can open this mind sees all of it. It cannot yet show different people different parts.",
        }

    def _components(self) -> list[dict]:
        """Whether each part that this mind is made of is here, at the revision it was tested with."""
        found, roots = [], {name: self.mind.configured().get("suppliers", {}).get(name) for name in suppliers.RUNTIME}
        for name, root in roots.items():
            why = None
            try:
                at, clean = suppliers.state(Path(root)) if root else (None, False)
                why = ("It is not installed." if not root else "It is at another revision than this Abigail was tested with."
                       if at != suppliers.revision(name) else None if clean else "Its files have been changed.")
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                why = "It cannot be read."
            found.append({"name": name, "revision": suppliers.revision(name)[:12], "available": why is None, "why": why})
        if ed := enquiry.configured(self.mind):
            here = Path(ed["command"]).is_file() and Path(ed["corpus"]).is_file()
            found.append({"name": "ed", "available": here, "why": None if here else "Its program or its corpus is not where it was."})
        return found

    # --- the mind ---------------------------------------------------------------------

    def _memory(self, row) -> dict:
        _, engine = self.mind.open()
        with engine.store.indexed() as index:
            leaning = len(index.leaning_on(row["key"]))
        who = "Abigail" if row["attribution"] == "self" else row["attribution"] or "someone unnamed"
        return {"ref": refs.of(self.mind, "memory", row["key"], row["revision"]), "says": row["statement"], "kind": row["kind"], "from": who,
                "at": row["retained_at"], "why_kept": row["pertinence"], "grounds": len(row["grounds"]), "leaned_on_by": leaning,
                "revision": row["revision"]}

    def understanding(self, about: str = "", limit: int = 12) -> dict:
        """What is understood: what bears on some words, or what is recent, with what is unsettled and what has changed."""
        limit = max(1, min(int(limit), 60))
        shown = [{**self._memory(row), "because": why} for row, why in attend(self.mind, about, self.viewer)] if about.strip() else [
            {**self._memory(row), "because": "kept lately"} for row in lately(self.mind, limit)]
        found = {"about": about, "understanding": shown, "changes": self._changes(limit),
                 "unsettled": [self._memory(row) for row in lately(self.mind, limit, overview.UNSETTLED)], "intents": [], "questions": []}
        work = self._tasks()
        if work:
            with work.still():
                held = work.held
                for key, row in held["intents"].items():
                    serving = [work.standing(task) for task in work._serving(key)]
                    going = [standing for standing in serving if standing not in tasks.CLOSED]
                    found["intents"].append({"ref": refs.of(self.mind, "intent", key, service="jethro"), "says": row["statement"],
                                             "open": len(going), "closed": len(serving) - len(going)})
                found["intents"].sort(key=lambda row: -row["open"])
                for row in found["unsettled"]:
                    row["work"] = [item["task"] for item in work.arising(row["ref"])]
        if agenda.received(self.mind):
            listed = agenda.Agenda(self.mind)
            decided = listed._decided()
            found["questions"] = [{"ref": refs.of(self.mind, "question", item), "says": listed.items[item]["statement"],
                                   "state": listed.view(item, row or {})["state"]} for item, row in decided.items()][:limit]
            found["questions_waiting"] = len(listed.items) - len(decided)
        return found

    def _changes(self, limit: int) -> list[dict]:
        """How understanding has changed: what was held, what is held now, and what it bore on."""
        _, engine = self.mind.open()
        store, found = engine.store, []
        for change in reversed(store.changes(max(0, store.revision() - 400))):
            for kind, key, revision in change["refs"]:
                if kind != "source" or not key.endswith("-record") or revision == 1 or len(found) == limit:
                    continue
                now, before = (retention._body(engine, "host", overview.engine_ref(self.mind, key, number)) for number in (revision, revision - 1))
                if now["statement"] == before["statement"] and not now.get("withdrawn"):
                    continue
                name = key.removesuffix("-record")
                reached = store.reaching([name])
                found.append({
                    "ref": refs.of(self.mind, "memory", name, revision), "at": now["retained_at"], "what": "withdrawn" if now.get("withdrawn") else "changed",
                    "was": {"ref": refs.of(self.mind, "memory", name, revision - 1), "says": before["statement"]}, "says": now["statement"],
                    "by": "by hand" if now.get("by_hand") else "Abigail" if now["attribution"] == "self" else now["attribution"],
                    "bears_on": max(0, len(reached["items"]) - 1), "bears_on_is_complete": reached["complete"]})
        return found

    # --- the work ---------------------------------------------------------------------

    def work(self) -> dict:
        """Every task, with whose it is, how it stands for Abigail and for the viewer, and why. Jethro says all of it."""
        work = self._tasks()
        if work is None:
            return {"tasks": [], "available": bool(tasks.root(self.mind))}
        with work.still():
            held, them = work.held, work.identify(self.viewer) if self.viewer else None
            seen = {who: {item["task_id"]: item for item in work.engine.project("all", participant=who, limit=len(held["tasks"]) or 1)["items"]}
                    for who in (tasks.ME, them) if who in held["participants"]}
            return {"tasks": [self._row(work, task, seen, them) for task in reversed(held["tasks"])], "available": True}

    def _row(self, work, task, seen, them) -> dict:
        held, standing = work.held, work.standing(task)
        people = {name: [{"name": work._name(rel["target"]), "ref": refs.of(self.mind, "participant", rel["target"], service="jethro"),
                          "because": rel["reason"]} for rel in work._active(kind, task)]
                  for name, kind in (("undertaken_by", "undertaken_by"), ("suggested_to", "proposed_for"))}
        whose, undertaken = work.whose(task), {rel["target"] for rel in work._active("undertaken_by", task)}
        mine = next((seen[who][task] for who in (them, tasks.ME) if who in whose and who in seen), None)
        aspects = {row["aspect"]: row["because"] for row in mine["aspects"]} if mine else {}
        going = standing not in tasks.CLOSED
        return {
            "ref": refs.of(self.mind, "task", task, service="jethro"), "task": task, "what": held["tasks"][task]["statement"], "standing": standing,
            **people, "updated_at": held["tasks"][task]["updated_at"], "aspects": aspects,
            "why": list(dict.fromkeys(row["because"] for row in work._assessments(task))),
            "serves": [{"ref": refs.of(self.mind, "intent", rel["target"], service="jethro"), "says": held["intents"][rel["target"]]["statement"]}
                       for rel in work._active("serves_intent", task)],
            "enough_when": [held["outcomes"][rel["target"]]["statement"] for rel in work._active("contributes_to_outcome", task)],
            "in_question_because": [reason["because"] for note in work.questions(task) for reason in note["reasons"]],
            "is": {
                "abigails": going and tasks.ME in whose, "suggested_to_viewer": going and bool(them) and bool(work._holds("proposed_for", task, them)),
                "undertaken_by_viewer": going and bool(them) and them in undertaken, "suggested_to_others": going and bool(
                    {rel["target"] for rel in work._active("proposed_for", task)} - {them, tasks.ME}),
                "together": going and (len(undertaken) > 1 or bool(work._active("contributes_as", task))),
                "actionable": going and "actionable" in aspects and standing in ("undertaken", "to reconsider"),
                "blocked": standing == "waiting", "ongoing": standing in ("in progress", "paused"), "put_off": standing == "put off",
                "awaiting_assessment": standing in ("done, and not yet judged enough", "enough for part of its purpose"),
                "to_reconsider": standing == "to reconsider", "closed": not going,
            },
        }

    # --- one thing --------------------------------------------------------------------

    def look(self, ref: str, limit: int = 60) -> dict:
        """One thing and its links, with every revision of a memory, and all that Jethro can explain of a task."""
        self._tasks()
        node = navigation.Navigator(self.mind).look(ref, max(1, min(int(limit), 200)))
        named = refs.parse(node["ref"])
        if named.service == "abigail" and named.kind == "memory" and node["current"] is not None:
            node["revisions"] = self._revisions(named.id)
        if named.service == "jethro" and named.kind == "task" and node["current"] is not None:
            work = tasks.open_tasks(self.mind)
            node["task"] = work.find(task=named.id, speaker=self.viewer)
            them = work.identify(self.viewer) if self.viewer else None
            node["viewer_can"] = [name for name, change in ANSWERS.items() if work.can(named.id, change, them)] if them else []
        return node

    def _revisions(self, key) -> list[dict]:
        tz, engine = self.mind.open()
        record = retention._record_key(key)
        latest = engine.latest("host", retention.UNDERSTANDING, "source", record).revision
        bodies = ((number, retention._body(engine, "host", tz.Ref("source", record, number))) for number in range(latest, 0, -1))
        return [{"ref": refs.of(self.mind, "memory", key, number), "at": body["retained_at"], "says": body["statement"],
                 "state": "withdrawn" if body.get("withdrawn") else "held now" if number == latest else "held earlier"} for number, body in bodies]

    # --- the web of meaning -------------------------------------------------------------

    def graph(self, ref: str = "", find: str = "", follow: str = "", as_of: str = "") -> dict:
        """The catalogue, one thing with what it is related to and how that came about, or what shares words with a search."""
        graph = Graph(self.mind)
        entry = bool(ref) and graph.ref(ref, held=False).key in graph.fixed  # a door leads to all it lists, so nothing would be said by following it
        found = graph.look(ref or None, find or None, history=bool(ref) and not entry, follow=bool(ref) and not entry or bool(follow), as_of=as_of or None)
        return self._with_refs(graph, found)

    def _with_refs(self, graph, found):
        """The same, with a reference for each key, so that it can be opened."""
        if isinstance(found, list):
            return [self._with_refs(graph, row) for row in found]
        if not isinstance(found, dict):
            return found
        given = {name: self._with_refs(graph, value) for name, value in found.items()}
        key = found.get("key") or found.get("relationship")
        if isinstance(key, str) and "@" in key:
            given["ref"] = navigation.Navigator(self.mind)._full(key)
        return given

    def mind_itself(self, part: str = "measures", since: str = "", until: str = "") -> dict:
        """What this mind holds, can do, and how it changed, counted from its own records."""
        found = SelfDescription(self.mind).describe(part, since or None, until or None)
        return self._with_refs(Graph(self.mind), found) if part in ("changes", "sample") else found

    def thinking(self) -> dict:
        """What Abigail thinks about by herself: what is under way, what waits, what came of it, and what goes before what."""
        thinking, examined = Cognition(self.mind), Examinations(self.mind)
        rows = []
        for row in thinking.listing()[:60]:
            seen = thinking.find(row["id"])
            rows.append({"ref": refs.of(self.mind, "undertaking", row["id"]), **{name: seen.get(name) for name in ("matter", "process", "state", "found", "next", "open_branches", "resting", "end", "worked_on_by")},
                         "task": refs.of(self.mind, "task", seen["task"], service="jethro") if seen.get("task") else None})
        work = self._tasks()
        order = work.order() if work else None
        for row in [one for group in (order or {}).get("groups", []) for one in group]:
            row["ref"] = refs.of(self.mind, "task", row["task"], service="jethro")
        return {"undertakings": rows, "to_go_on_with": thinking.pending(20) if cognition_root(self.mind) else [], "processes": thinking.processes() if cognition_root(self.mind) else [], "order": order,
                "examinations": [{**row, "ref": refs.of(self.mind, "examination", row["examination"].partition("@")[0])} for row in examined.listing()], "a_day": worker.settings(self.mind)["think_a_day"]}

    def around(self, ref: str, depth: int = 2, limit: int = 60) -> dict:
        """What lies within a few steps, each with the way there. It says when something was left out."""
        self._tasks()
        return navigation.Navigator(self.mind).walk(ref, int(depth), int(limit))

    # --- acting -----------------------------------------------------------------------

    def answer(self, task: str, answer: str, words: str) -> dict:
        """The viewer's own part in one task, in the words they typed. Jethro records it, or refuses it."""
        if answer not in ANSWERS:
            raise ValueError("answer must be one of: " + ", ".join(ANSWERS))
        if not self.viewer:
            raise ValueError("Nobody is named here, so nobody can answer. Run 'abigail setup --participant NAME'.")
        work = self._tasks()
        if work is None:
            raise ValueError("This mind has no tasks.")
        work.change(task, ANSWERS[answer], words, who="speaker", found=words, by_hand="typed in Noah, which they opened on this machine")
        return self.look(refs.of(self.mind, "task", work._task(task), service="jethro"))

    def report(self, kind: str, words: str, ref: str = "") -> dict:
        """Something the viewer noticed about how Abigail behaves. It is kept beside the mind, and changes nothing in it."""
        return reports.report(self.mind, kind, words, ref or None)

    # --- conversations held elsewhere -----------------------------------------------------

    def exchange(self) -> dict:
        """The folders, what waits in them, what each conversation led to, and what was sent."""
        found = exchange_cli.status(self.mind)
        for row in found["conversations"][:40]:
            keys = exchange.drawn(self.mind, row["key"])
            row["memories"] = [self._memory(memory) for memory in read(self.mind, keys)]
            row["tasks"] = [{"ref": refs.of(self.mind, "task", task, service="jethro"), "says": what} for task, what in exchange.tasks_of(self.mind, row["key"])]
            if answer := briefing.answered(self.mind, row):
                row["answer"] = {"at": answer["at"], "file": answer["file"] + ".md", "published": answer["published"], "something": answer["something"],
                                 "left_out": answer["left_out"], "text": briefing.written(briefing.content(self.mind, answer["id"]))}
            row |= {name: value for name, value in worker.told(self.mind, row).items() if name in ("processing", "taken_in_by")}
        return found

    def take_in(self) -> dict:
        """Import what waits in the folders. No model is used, so nothing is understood by this yet."""
        done = exchange.take_in(self.mind)
        return {"imported": sum(len(row["imported"]) for row in done), "problems": [text for row in done for text in row["problems"]], **self.exchange()}

    def steer(self, action: str, state: str = "") -> dict:
        """Start, stop, pause or resume what goes by itself, or have it try again what was left."""
        if action in ("pause", "resume"):
            worker.configure(self.mind, paused=action == "pause")
        elif action in ("start", "stop", "retry"):
            getattr(worker, action)(self.mind)
        elif action == "at-login":
            worker.set_at_login(self.mind, state == "on")
        else:
            raise ValueError("action must be one of: start, stop, pause, resume, retry, at-login")
        return self.exchange()

    def arrange(self, settings: str) -> dict:
        """Change how it goes by itself, given as JSON. What is not named stays."""
        settings = json.loads(settings)
        allowed = ("on", "host", "fallback", "answer", "returns", "never", "sessions_a_day", "tokens_a_day", "minutes", "attempts", "own_work_a_day", "think_a_day",
                   "digest_days", "horizon_weeks", "stall_minutes", "tells")
        if not isinstance(settings, dict) or set(settings) - set(allowed):
            raise ValueError("Only these can be set here: " + ", ".join(allowed))
        worker.configure(self.mind, **settings)
        exchange.refresh(self.mind)
        return self.exchange()

    def brief(self, about: str, to: str = "", changes: str = "") -> dict:
        """What a briefing would hold. Nothing leaves."""
        made = briefing.compose(self.mind, about, to=exchange_cli._only(self.mind, to or None), changes=bool(changes))
        return {"text": briefing.written(made["briefing"]), **{name: made[name] for name in ("digest", "left_out", "nothing_changed")}}

    def send(self, about: str, digest: str, to: str = "", changes: str = "") -> dict:
        """Send exactly the briefing that was shown."""
        made = briefing.send(self.mind, exchange_cli._only(self.mind, to or None), about, digest=digest, changes=bool(changes))
        return {name: made.get(name) for name in ("status", "file", "problems")}

    def correct(self, ref: str, words: str) -> dict:
        """Put a memory right by hand. What stood before stays readable, and work that rested on it is looked at again."""
        done = controls.correct(self.mind, ref, words)
        self._tasks()
        return self.look(refs.of(self.mind, "memory", done["reference"][1]))


ANSWERS = {"accept": "undertake", "decline": "decline", "later": "defer", "begin": "begin", "done": "done", "enough": "realised",
           "still enough": "still enough", "release": "release", "that was misread": "misread"}
OPS = ("hello", "understanding", "work", "look", "around", "answer", "correct", "report", "exchange", "take_in", "brief", "send", "steer", "arrange", "graph", "mind_itself", "thinking")


def respond(view: View, line: str) -> dict:
    """The answer to one request. A refusal is an answer too."""
    number = None
    try:
        request = json.loads(line)
        number, operation = request.pop("id", None), request.pop("op", None)
        if operation not in OPS:
            raise ValueError("op must be one of: " + ", ".join(OPS))
        return {"id": number, "ok": True, "result": getattr(view, operation)(**request)}
    except Exception as error:  # the program at the other end needs to know why, whatever it was
        plain = isinstance(error, (ValueError, TypeError)) or type(error).__name__ == "JethroError"
        return {"id": number, "ok": False, "error": str(error) if plain else f"{type(error).__name__}: {error}"}


def serve(mind, source=None, target=None) -> None:
    """Answer until the input ends."""
    source, target = source or sys.stdin, target or sys.stdout
    view = View(mind)
    for line in source:
        if line.strip():
            target.write(json.dumps(respond(view, line), ensure_ascii=False) + "\n")
            target.flush()


def start(mind) -> None:
    """The same for the person this mind was set up for."""
    from .everyday import _environment

    os.environ.update(_environment(mind))
    serve(mind)
