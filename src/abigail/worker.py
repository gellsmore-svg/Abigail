"""Taking in what other assistants send, and answering it, without anybody having to ask.

One small process for one mind, which a person turns on. It looks at the names and sizes in the Inbox every few seconds. It opens the
mind only when something there or in the mind has changed, and starts an AI host only when something is ready to be done: a conversation,
work she undertook, or her own thinking. Which of those goes next is not decided by its kind. Folders that a drive keeps in step, and
Windows folders seen from WSL, do not report changes dependably, so they are looked at and not listened to.

What was taken in, what came of it and what was sent stand in the mind's own record, as they do when it is done by hand. Kept beside it, in
``exchange-worker``, is only how the work went: sessions, failures, and when to try again. Losing that folder loses no understanding.

Only one session reads for a mind at a time. Its tools ask before every call whether it is still that one, so a host that was left
behind by a crash can change nothing. Another host is used only if the person named one for that, and it goes on where the first stopped.
"""

from __future__ import annotations

import fcntl
import os
import secrets
import subprocess
import sys
import time
from contextlib import contextmanager, suppress
from pathlib import Path

from . import exchange, hosts, retention, selection, tasks, unattended
from .bounds import EXCHANGED, RELATED
from .files import atomic, exclusive_lock, read_json, remove

DEFAULTS = {
    "on": False,
    "paused": False,
    "host": None,
    "fallback": [],
    "models": {},
    "answer": True,
    "done_before": {},
    "returns": EXCHANGED,
    "never": [],
    "sessions_a_day": 20,
    "tokens_a_day": None,
    "minutes": 20,
    "attempts": 3,
    "own_work_a_day": 0,
    "think_a_day": 0,
    "every": 5,
    "digest_days": 7,
    "horizon_weeks": 12,
    "stall_minutes": 10,
}
LIMITS = {
    "sessions_a_day": (1, 200),
    "tokens_a_day": (1000, 10**9),
    "minutes": (1, 120),
    "attempts": (1, 10),
    "own_work_a_day": (0, 50),
    "think_a_day": (0, 50),
    "every": (2, 3600),
    "digest_days": (1, 90),
    "horizon_weeks": (1, 104),
    "stall_minutes": (0, 120),
}
QUOTAS = (
    "sessions_a_day",
    "tokens_a_day",
    "own_work_a_day",
    "think_a_day",
)  # each can be a number, or None for no limit. 0 is off, where it is allowed
DAY, SETTLE, KEEP_RUNS = 86400, 3, 2000
EVERY_MATTER = 2000  # she looks past what was tried already, however much that is
STUMBLES = 3  # so many failed sessions of her own in a row, and she waits before the next: 10 minutes, doubled each time, at most 6 hours
AGAIN = {  # seconds before a host is tried again, doubled each time, and the most
    "limit": (1800, 3600),
    "network": (60, 3600),
    "tools": (300, 21600),
    "missing": (300, 21600),
    "signed out": (300, 3600),
    "model": (3600, 21600),
    "stalled": (120, 1800),
}

READ = (
    "Nobody is watching this session, and nobody will answer you. Take in the conversation {key}, and no other: call exchange_next first with conversation '{key}', and work "
    "through every part until none is left. Where something of your own rests on an earlier memory, or came to mind because of one, name that memory in grounds or relates. What may be "
    "told elsewhere is decided by it. The answer to that conversation is put together from what you keep, and what you say at the end is not sent. So if somebody in it asks you something, or "
    "waits for something you know, keep what you can say to it as your own inference, in full and with its reasons. Record work that has become pertinent, and do not carry it out in this session. If nothing in it matters to this mind, keep nothing. "
    "At the end say in a few sentences what it changed in what you understand, what does not fit together, and what is open."
)
WORK = (
    "Nobody is watching this session, and nobody will answer you. You undertook the task {task}. Look at it with task_find, and do now what can be done of it with the tools you have here. "
    "There is no web and there are no files. Pass turn '{turn}' to every tool that takes one. Quote nobody. Keep what you find as your own inference, with grounds. If it is enough, "
    "record that with task_change, giving what you found and the evidence. If it is not, or you lack what it needs, say with task_change what it waits for. Take up nothing else."
)
THINK = (
    "Nobody is watching this session, and nobody will answer you. This time is for your own thinking. {start} Pass turn '{turn}' to every tool that takes one. Quote nobody: what you find is your own inference, with "
    "grounds. Work through one step at a time, and save each finding with cognition_advance before you begin the next, because this session can be cut off at any moment and another model may go on. Look up what was settled before, "
    "and look at every side alike, your own usual answer included. Put what matters into the graph with graph_keep, and retain a conclusion that will be needed later. "
    "What only a person can tell you, you may put to {person} with task_suggest, with what you investigated. {first}End with finish, or with rest that names what should wake it. Take up nothing else. "
    "At the end say in a few sentences what is understood now that was not before, and what is open."
)
GO_ON = "Go on with the undertaking {undertaking}: read it with cognition_find, where it stands and what was found."
TAKE_UP = "Take this up with cognition_begin, process {process}, about {about}: {matter} {because}"


# --- what a person chose --------------------------------------------------------------------


def settings(mind) -> dict:
    held = {
        **DEFAULTS,
        **((read_json(mind.profile).get("automatic") if mind.profile.is_file() else None) or {}),
    }
    unlimited = held.pop("no_limit", [])
    return held | {name: None for name in unlimited if name in QUOTAS}


def _stored(now: dict, was: dict) -> dict:
    """How it is written down. A number that was set stays beside "no limit", for an earlier version, which knows only numbers."""
    unlimited = [name for name in QUOTAS if now[name] is None]
    return {
        **now,
        **{name: was.get(name, DEFAULTS[name]) for name in unlimited if name != "tokens_a_day"},
        "no_limit": unlimited,
    }


def allows(limit: int | None) -> bool:
    """Whether a limit lets anything happen at all. None is no limit, and 0 is off."""
    return limit is None or limit > 0


def allowances(chosen: dict, runs: list[dict], now: float) -> dict:
    """What each limit is, in words that cannot be mistaken for each other, and what the last day took."""
    lately = [row for row in runs if row["at"] > now - DAY and Worker._counts(row)]
    used = {
        "sessions_a_day": len(lately),
        "tokens_a_day": sum(row["tokens"] for row in lately),
        "own_work_a_day": sum(row["kind"] == "work" for row in lately),
        "think_a_day": sum(row["kind"] == "think" for row in lately),
    }
    return {
        name: {
            "state": "no limit" if chosen[name] is None else "limited" if chosen[name] else "off",
            **({"at_most": chosen[name]} if chosen[name] else {}),
            "last_day": used[name],
        }
        for name in QUOTAS
    }


def configure(mind, **changes) -> dict:
    """Change some settings. What is not named stays as it was."""
    unknown = set(changes) - set(DEFAULTS) - {"model"}
    if unknown:
        raise ValueError(f"There is no such setting: {', '.join(sorted(unknown))}.")
    now, was = settings(mind), settings(mind)
    if (
        changes.get("on")
        and not exchange.endpoints(mind)
        and not allows(changes.get("think_a_day", now["think_a_day"]))
    ):
        raise ValueError("No folder is connected to this mind. 'abigail exchange connect FOLDER' does that.")
    for name, text in changes.pop("model", None) or []:
        if not unattended.supported(name):
            raise ValueError("Give a model as claude=NAME or codex=NAME.")
        now["models"] = {
            **{key: value for key, value in now["models"].items() if key != name},
            **({name: text} if text else {}),
        }
    for name, (least, most) in LIMITS.items():
        if (value := changes.get(name)) is not None and not (type(value) is int and least <= value <= most):
            raise ValueError(
                f"{name.replace('_', ' ')} can be {least} to {most}{', or none for no limit' if name in QUOTAS else ''}."
            )
    if any(name in changes and changes[name] is None for name in LIMITS if name not in QUOTAS):
        raise ValueError("Only what a day may take can be without a limit.")
    for name in [changes.get("host"), *(changes.get("fallback") or [])]:
        if name is not None and name not in unattended.CALLED:
            raise ValueError(f"A host is one of: {', '.join(unattended.CALLED)}.")
    if changes.get("returns", EXCHANGED) not in (EXCHANGED, RELATED):
        raise ValueError(f"returns is {EXCHANGED!r} or {RELATED!r}.")
    if any(not retention.KEY.fullmatch(key) for key in changes.get("never") or []):
        raise ValueError("What is never to leave is given as memory keys, such as u-3bdbe56ed4cbe34f.")
    now |= changes
    now["fallback"] = [name for name in dict.fromkeys(now["fallback"]) if name != now["host"]]
    if now["on"] and not now["host"]:
        here = [name for name in unattended.CALLED if unattended.supported(name) and hosts.find(name)]
        if len(here) != 1:
            raise ValueError(
                "Say with --host which one is to do this: claude or codex."
                if here
                else "Neither Claude Code nor Codex was found here. Install one and sign in."
            )
        now["host"] = here[0]
    if now["on"] and now["answer"] and not (was["on"] and was["answer"]):
        # What was taken in before this was not asked to be answered. It is named, since a clock can be put back.
        now["done_before"] = {
            row["key"]: row["processed_at"]
            for row in exchange.conversations(mind)
            if row["status"] == "processed"
        }
    with exclusive_lock(mind.home / "init.lock"):
        profile = read_json(mind.profile)
        atomic(mind.profile, {**profile, "automatic": _stored(now, profile.get("automatic") or {})})
    if any(now[name] != was[name] for name in ("host", "fallback", "models")):
        with Journal(mind).changing() as held:  # a failure of the earlier choice says nothing about this one
            held["hosts"] = {}
    return now


# --- how the work went ----------------------------------------------------------------------


def _folder(mind) -> Path:
    path = mind.home / "exchange-worker"
    path.mkdir(mode=0o700, exist_ok=True)
    return path


class Journal:
    """Sessions, failures and times to try again. It is written before a session starts, so that a crash counts as a try."""

    def __init__(self, mind):
        self.mind, self.path = mind, mind.home / "exchange-worker" / "state.json"

    def read(self) -> dict:
        empty = {"runs": [], "tries": {}, "hosts": {}, "work": {}, "thought": {}, "passed": {}}
        try:
            held = read_json(self.path)
            return {**empty, **held} if isinstance(held, dict) else empty
        except FileNotFoundError:
            return empty
        except (
            ValueError
        ):  # it says only how the work went, so it is begun again rather than stopping the work
            return empty

    @contextmanager
    def changing(self):
        _folder(self.mind)
        with exclusive_lock(self.path.with_name("state.lock")):
            held = self.read()
            yield held
            held["runs"] = held["runs"][-KEEP_RUNS:]
            for row in held["runs"][:-20]:
                row.pop("said", None)
            atomic(self.path, held)


@contextmanager
def _alone(path: Path, wait: float = 0):
    """Hold a lock for as long as this lasts, or learn at once that another has it."""
    with open(path, "a") as lock:
        until = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= until:
                    yield False
                    return
                time.sleep(0.05)
        yield True


def _held(path: Path) -> bool:
    """Whether somebody holds that lock. Looking does not take it from anyone."""
    if not path.exists():
        return False
    with open(path, "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            return False
        except OSError:
            return True


def running(mind) -> bool:
    return _held(mind.home / "exchange-worker" / "worker.lock")


def busy(mind) -> bool:
    """Whether a session is reading for this mind that nobody watches."""
    return _held(mind.home / "exchange-worker" / "run.lock")


def worked_for(mind) -> str:
    """The conversation that the session at work was started for."""
    return read_json(mind.home / "exchange-worker" / "run.json")["key"]


def fenced(mind, run: str, act):
    """A tool that works only while its session is the one that is meant to be at work."""

    def call(**arguments):
        try:
            mine = read_json(mind.home / "exchange-worker" / "run.json")["id"] == run and busy(mind)
        except (OSError, ValueError, KeyError):
            mine = False
        return (
            act(**arguments)
            if mine
            else {
                "status": "refused",
                "reason": "This session has ended, and nothing it does counts any more. Stop here.",
            }
        )

    return call


# --- the work ---------------------------------------------------------------------------------


class Worker:
    """What there is to do for one mind, and doing it, one thing at a time."""

    def __init__(self, mind, *, clock=None, session=None):
        self.mind, self.clock, self.session = mind, clock or time.time, session or unattended.session
        self.journal = Journal(mind)
        self.before, self.changed, self.wake = None, True, 0.0
        self.problems: list[str] = []
        self.stopping = lambda: False

    # --- noticing ---

    def signature(self) -> list:
        """What would differ if there were something new. It opens no file."""
        seen = []
        for name, about in exchange.endpoints(self.mind).items():
            try:
                with os.scandir(Path(about["folder"]) / exchange.INBOX) as found:
                    seen.append(
                        [
                            name,
                            sorted(
                                (entry.name, (state := entry.stat()).st_size, state.st_mtime_ns)
                                for entry in found
                                if exchange._waiting(entry.name)
                            ),
                        ]
                    )
            except OSError:
                seen.append([name, None])
        for path in (self.mind.profile, self.mind.log / "records.jsonl", self.journal.path, self.mind.paused):
            with suppress(OSError):
                state = path.stat()
                seen.append([path.name, state.st_size, state.st_mtime_ns])
        return seen

    def step(self) -> float:
        """Do at most one thing. How many seconds may pass before the next look."""
        chosen = settings(self.mind)
        if (
            not chosen["on"]
            or chosen["paused"]
            or self.mind.paused.exists()
            or not retention.settings(self.mind).get("enabled")
        ):
            self.before = None
            return chosen["every"]
        if (now := self.signature()) != self.before:
            self.before, self.changed = now, True
            return min(SETTLE, chosen["every"])  # nothing is read until it has stopped changing
        if (
            not self.changed and self.clock() < self.wake <= self.clock() + 3600
        ):  # further off than that, the clock was put back
            return chosen["every"]
        self.wake = self.clock() + 3600
        self._look()
        if (action := self.next(chosen)) is not None:
            self.do(action, chosen)
            self.before, self.changed = (
                self.signature(),
                True,
            )  # there may be more to do, such as an answer to what was just taken in
            return 0
        self.changed, self.before = False, self.signature()
        return chosen["every"]

    def _later(self, when: float) -> None:
        self.wake = min(self.wake, max(when, self.clock() + 1))

    def _look(self) -> None:
        self.problems = []
        for row in exchange.take_in(self.mind):
            self.problems += [f"{row['exchange']}: {text}" for text in row["problems"]]
            if row["problems"] or any(item["state"] == "waiting" for item in row["files"]):
                self._later(self.clock() + 20)

    # --- choosing ---

    def next(self, chosen: dict) -> tuple | None:
        """The next thing to do, from what is ready and what the records already say matters. Nothing waiting is not a failure."""
        now, held = self.clock(), self.journal.read()
        candidates = self._candidates(held, chosen, now)
        if (again := self._stumbling(held)) > now:
            own = [item for item in candidates if item["kind"] in ("work", "think")]
            candidates = [item for item in candidates if item["kind"] not in ("work", "think")]
            if own and not candidates:
                self._later(again)
                return None
        if not candidates:
            return None
        passed = held.get("passed") or {}
        hosted = [item for item in candidates if item["kind"] != "answer"]
        free = [item for item in candidates if item["kind"] == "answer"]
        if hosted and (
            not free or selection.beats(selection.pick(hosted, passed), selection.pick(free, passed), passed)
        ):
            if (room := self.room(held, chosen, now)) > now:
                self._later(room)
                hosted = []
            elif self.host(held, chosen, now)[0] is None:
                hosted = []
        runnable = free + hosted
        if not runnable:
            return None
        chosen_item = selection.pick(runnable, passed)
        with self.journal.changing() as again:
            again["passed"] = selection.noted(
                passed, {item["kind"] for item in runnable}, chosen_item["kind"]
            )
        return chosen_item["action"]

    def _candidates(self, held: dict, chosen: dict, now: float) -> list[dict]:
        """Everything that could go next, each with whether the records already treat it as bearing. Quotas still gate what is allowed at all."""
        rows = list(reversed(exchange.conversations(self.mind)))
        found = []
        if chosen["answer"]:
            from . import briefing

            for row in rows:
                if (
                    row["status"] == "processed"
                    and row["exchange"] in exchange.endpoints(self.mind)
                    and self._since(chosen, row)
                    and not briefing.answered(self.mind, row)
                ):
                    if self._may(held, "answer:" + row["key"], row["revision"], now):
                        found.append(
                            {
                                "kind": "answer",
                                "id": f"{row.get('processed_at') or ''} {row['key']}",
                                "bearing": self._answer_bearing(row),
                                "action": ("answer", row["key"]),
                            }
                        )
        for row in rows:
            if row["status"] != "imported":
                continue
            if exchange.being_read(self.mind, row["key"]):
                self._later(now + 60)
            elif self._may(held, row["key"], row["revision"], now):
                found.append(
                    {
                        "kind": "read",
                        "id": f"{row.get('imported_at') or ''} {row['key']}",
                        "bearing": self._read_bearing(row),
                        "action": ("read", row["key"]),
                    }
                )
        for key, task, bearing in self._work_items(held, chosen, rows, now):
            found.append({"kind": "work", "id": task, "bearing": bearing, "action": ("work", key, task)})
        for index, item, bearing in self._think_items(held, chosen, now):
            found.append(
                {
                    "kind": "think",
                    "id": f"{index:04d} {self._matter(item)}",
                    "bearing": bearing,
                    "action": ("think", item),
                }
            )
        return found

    def _answer_bearing(self, row: dict) -> bool:
        """An answer is bearing when something drawn from that conversation already is. Being owed is not enough."""
        from .attention import read

        return any(
            selection.bearing_of(memory) for memory in read(self.mind, exchange.drawn(self.mind, row["key"]))
        )

    def _read_bearing(self, row: dict) -> bool:
        """A conversation is bearing when it already points at something: a relation, or a ref. Arriving is not enough."""
        try:
            body = exchange.loaded(self.mind, row["key"])
        except (OSError, ValueError):
            return False
        if body.get("relations"):
            return True
        return any(part.get("refs") for part in body.get("contributions") or [])

    def _task_bearing(self, work, task: str) -> bool:
        """A task is bearing when what it cites already is, when it is to be looked at again, or when something rests on what it cites.

        That Abigail undertook it is a commitment, and is not by itself a reason to put it ahead of a conversation. A task that only
        waits for something anticipated is not offered here at all.
        """
        from . import refs
        from .attention import read

        if work.standing(task) == "to reconsider":
            return True
        keys = []
        for text in work.cited(task):
            named = refs.mine(self.mind, text, "memory")
            if named:
                keys.append(named.id)
        if any(selection.bearing_of(memory) for memory in read(self.mind, keys)):
            return True
        _, engine = self.mind.open()
        with engine.store.indexed() as index:
            return any(index.leaning_on(key) for key in keys)

    @staticmethod
    def _since(chosen: dict, row: dict) -> bool:
        """Whether a conversation was taken in after this was turned on."""
        return chosen["done_before"].get(row["key"]) != row["processed_at"]

    def _may(self, held: dict, name: str, revision: int, now: float) -> bool:
        tried = held["tries"].get(name)
        if not tried or tried["revision"] != revision:
            return True
        if tried["stopped"]:
            return False
        if now < tried["next"] <= now + 120 * 4 ** tried["count"]:
            self._later(tried["next"])
            return False
        return True

    @staticmethod
    def _counts(row: dict) -> bool:
        return not (
            row["why"] in unattended.OF_THE_HOST and not row["tokens"]
        )  # a host that never began has used nothing

    def room(self, held: dict, chosen: dict, now: float) -> float:
        """When there is room for another session within what a day may take."""
        lately = [row for row in held["runs"] if row["at"] > now - DAY and self._counts(row)]
        free = now
        if chosen["sessions_a_day"] is not None and len(lately) >= chosen["sessions_a_day"]:
            free = lately[-chosen["sessions_a_day"]]["at"] + DAY
        if chosen["tokens_a_day"]:
            used = 0
            for row in reversed(lately):
                used += row["tokens"]
                if used >= chosen["tokens_a_day"]:
                    free = max(free, row["at"] + DAY)
                    break
        return free

    @staticmethod
    def _stumbling(held: dict) -> float:
        """When her own work goes on after several sessions in a row failed for a reason of their own. This is no quota: one that succeeds ends it."""
        failed = 0
        for row in reversed(held["runs"]):
            if row["why"] is None or row["why"] in unattended.OF_THE_HOST:
                break
            if row["why"] == "stopped":  # a person did that
                continue
            failed += 1
        return (
            0
            if failed < STUMBLES
            else held["runs"][-1]["at"] + min(21600, 600 * 2 ** min(failed - STUMBLES, 6))
        )

    def available(self, held: dict, chosen: dict, now: float) -> tuple[str | None, str | None]:
        """Which named host could run now. This writes nothing, and a host with no session of its own is skipped."""
        because = None
        supported = False
        for name in filter(None, [chosen["host"], *chosen["fallback"]]):
            if not unattended.supported(name):
                because = because or "no adapter"
                continue
            supported = True
            state = held["hosts"].get(name)
            bounds = AGAIN.get(state["why"]) if state else None
            if state and bounds and now < state["until"] <= now + bounds[1]:
                because = because or state["why"]
                continue
            return name, None if name == chosen["host"] else because
        return None, because if supported else (because or "no adapter")

    def host(self, held: dict, chosen: dict, now: float) -> tuple[str | None, str | None]:
        """The host to use now, and why it is not the preferred one."""
        because = None
        for name in filter(None, [chosen["host"], *chosen["fallback"]]):
            if not unattended.supported(name):
                because = (
                    because or "no adapter"
                )  # named, and not given a session until one can be given to it alone
                continue
            state = held["hosts"].get(name)
            bounds = AGAIN.get(state["why"]) if state else None
            if state and bounds and now < state["until"] <= now + bounds[1]:
                self._later(state["until"])
            elif (
                state
                and not state.get("checked")
                and (
                    state["why"] == "signed out"
                    and unattended.signed_in(name) is False
                    or state["why"] == "missing"
                    and hosts.find(name) is None
                )
            ):
                self._host_failed(name, state["why"], now)  # seen without starting a session
                self._later(now + 300)
            else:
                if state:  # it may be back, and a session will show that
                    with self.journal.changing() as again:
                        again["hosts"][name] = {**state, "checked": True}
                return name, because
            because = because or (state["why"] if state else None)
        return None, because

    def quiet(self, held: dict, chosen: dict, now: float) -> str | None:
        """Why nothing is being done, when that can be told without starting work. Nothing here is a failure of a conversation."""
        if not chosen["on"] or chosen["paused"] or busy(self.mind):
            return None
        name, _why_not = self.available(held, chosen, now)
        if name is None:
            return "no host"
        waiting = any(row["status"] == "imported" for row in exchange.conversations(self.mind))
        would = waiting or allows(chosen["think_a_day"]) or allows(chosen["own_work_a_day"])
        if name is not None and self.room(held, chosen, now) > now and would:
            return "limit"
        if (
            name is not None
            and not waiting
            and not allows(chosen["own_work_a_day"])
            and not allows(chosen["think_a_day"])
            and self.room(held, chosen, now) <= now
        ):
            return "nothing to do"
        return None

    def _work_items(
        self, held: dict, chosen: dict, rows: list[dict], now: float
    ) -> list[tuple[str, str, bool]]:
        """Tasks Abigail undertook because of a conversation, if she may carry such work out by herself. Each is tried once as it stands."""
        if not allows(chosen["own_work_a_day"]) or not tasks.begun(self.mind) or not tasks.root(self.mind):
            return []
        done = [row for row in held["runs"] if row["at"] > now - DAY and row["kind"] == "work"]
        if chosen["own_work_a_day"] is not None and len(done) >= chosen["own_work_a_day"]:
            self._later(done[-chosen["own_work_a_day"]]["at"] + DAY)
            return []
        work = tasks.open_tasks(self.mind)
        work.catch_up()
        found, seen = [], set()
        with work.still():
            for row in rows:
                if row["status"] != "processed" or not self._since(chosen, row):
                    continue
                for task, _ in exchange.tasks_of(self.mind, row["key"]):
                    if (
                        task in seen
                        or work.whose(task) != {tasks.ME}
                        or work.standing(task) not in ("undertaken", "in progress", "to reconsider")
                    ):
                        continue
                    if held["work"].get(task) != self._mark(work, task):
                        seen.add(task)
                        found.append((row["key"], task, self._task_bearing(work, task)))
        return found

    def _think_items(self, held: dict, chosen: dict, now: float) -> list[tuple[int, dict, bool]]:
        """What Abigail could think about by herself, if she may. A matter at which a session got nowhere waits until something about it changes."""
        from . import cognition
        from .attention import read

        if not allows(chosen["think_a_day"]) or cognition._root(self.mind) is None:
            return []
        done = [
            row
            for row in held["runs"]
            if row["at"] > now - DAY and row["kind"] == "think" and self._counts(row)
        ]
        if chosen["think_a_day"] is not None and len(done) >= chosen["think_a_day"]:
            self._later(done[-chosen["think_a_day"]]["at"] + DAY)
            return []
        found = []
        for index, item in enumerate(cognition.Cognition(self.mind).pending(EVERY_MATTER)):
            if "getting_nowhere" in item or held["thought"].get(self._matter(item)) == self._stands(item):
                continue
            keys = [text.partition("@")[0] for text in item.get("about") or []]
            bearing = any(selection.bearing_of(memory) for memory in read(self.mind, keys))
            found.append((index, item, bearing))
        return found

    @staticmethod
    def _matter(item: dict) -> str:
        return item.get("undertaking") or item["process"] + ":" + ",".join(
            sorted(key.partition("@")[0] for key in item["about"])
        )

    def _stands(self, item: dict) -> str:
        from . import cognition

        return (
            cognition.Cognition(self.mind).find(item["undertaking"])["key"] + item["because"]
            if item.get("undertaking")
            else ",".join(sorted(item["about"]))
        )

    def think(self, item: dict, chosen: dict) -> dict:
        """One session for one matter. What came of it is seen from the record."""
        from . import cognition

        name, stands = self._matter(item), self._stands(item)
        person = read_json(self.mind.profile).get("participant")

        def ask(run: str) -> str:
            start = (
                (GO_ON.format(**item) + f" {item['because']}")
                if item.get("undertaking")
                else TAKE_UP.format(**{**item, "about": ", ".join(item["about"])})
            )
            return THINK.format(
                start=start,
                turn=cognition.turn(self.mind, run, item["about"]),
                person=person or "whoever it concerns, by name",
                first=""
                if item.get("undertaking")
                else "If cognition_begin says that this was worked out before, stop there. ",
            )

        before = self.mind.open()[1].store.revision()
        ended = self._run(
            "think",
            item.get("undertaking") or item["about"][0].partition("@")[0],
            ask,
            chosen,
            about=item["matter"][:200],
            process=item["process"],
        )
        if ended is None or ended["why"] in (*unattended.OF_THE_HOST, "no adapter"):
            return ended or {"why": "busy"}
        with self.journal.changing() as held:
            held["thought"][name] = stands  # if nothing about it has changed, it is not tried again
            held["thought"] = dict(list(held["thought"].items())[-EVERY_MATTER:])
        return {**ended, "changes": [before, self.mind.open()[1].store.revision()]}

    @staticmethod
    def _mark(work, task: str) -> str:
        return tasks.mark([work.wording(task), sorted(work.cited(task))])

    # --- doing ---

    def do(self, action: tuple, chosen: dict) -> dict | None:
        kind, key, *more = action
        if kind == "answer":
            return self._answer(key, chosen)
        if kind == "work":
            return self._carry_out(key, more[0], chosen)
        if kind == "think":
            return self.think(key, chosen)
        return self.read(key, chosen)

    def _answer(self, key: str, chosen: dict, *, further: bool = False) -> dict | None:
        from . import briefing

        row = self._row(key)
        try:
            made = briefing.send_answer(
                self.mind, key, returns=chosen["returns"], without=chosen["never"], further=further
            )
        except Exception as error:  # nothing was sent, and the reason has to be seen
            self._tried(
                "answer:" + key, row["revision"], chosen, f"The answer could not be made: {error}"[:300]
            )
            return None
        with self.journal.changing() as held:
            held["tries"].pop("answer:" + key, None)
        exchange.receipts(self.mind, key)
        return made

    def _row(self, key: str) -> dict:
        return next(row for row in exchange.conversations(self.mind) if row["key"] == key)

    def _tried(self, name: str, revision: int, chosen: dict, why: str) -> None:
        """One more failure that is this conversation's own. After as many as were allowed, it waits for a person."""
        with self.journal.changing() as held:
            before = held["tries"].get(name)
            count = 1 + (before["count"] if before and before["revision"] == revision else 0)
            held["tries"][name] = {
                "revision": revision,
                "count": count,
                "why": why,
                "stopped": count >= chosen["attempts"],
                "next": self.clock() + 120 * 4 ** (count - 1),
            }

    def _host_failed(self, host: str, why: str, now: float) -> None:
        with self.journal.changing() as held:
            count = 1 + (held["hosts"].get(host) or {"count": 0})["count"]
            first, most = AGAIN[why]
            held["hosts"][host] = {
                "why": why,
                "count": count,
                "until": now + min(most, first * 2 ** (count - 1)),
            }

    def read(self, key: str, chosen: dict) -> dict:
        """Have one conversation taken in. Whether that is done is seen from the mind's record, and not from what the host says."""
        before = len(self._state(key)["read"])
        ended = self._run("read", key, lambda run: READ.format(key=key), chosen)
        if ended is None:
            return {"why": "busy"}
        row, state = self._row(key), self._state(key)
        done = row["status"] == "processed"
        with self.journal.changing() as held:
            if not done and ended["why"] is None:
                next(one for one in held["runs"] if one["id"] == ended["id"])["why"] = ended["why"] = (
                    "unfinished"
                )
            if done or len(state["read"]) > before:
                held["tries"].pop(key, None)  # it is getting somewhere
        if (
            not done
            and len(state["read"]) == before
            and ended["why"] not in (*unattended.OF_THE_HOST, "stopped", "no adapter")
        ):
            self._tried(key, row["revision"], chosen, ended["why"])
        exchange.receipts(self.mind, key)
        return {**ended, "done": done}

    def _state(self, key: str) -> dict:
        return exchange._kept(*self.mind.open(), key + "-state")

    def _carry_out(self, key: str, task: str, chosen: dict) -> dict:
        work = tasks.open_tasks(self.mind)
        before = self._mark(work, task)
        with self.journal.changing() as held:
            held["work"][task] = before
        ended = self._run(
            "work",
            key,
            lambda run: WORK.format(task=task, turn=exchange.turn_for_work(self.mind, key, task, run)),
            chosen,
            task=task,
        )
        if ended is None or ended["why"] in (*unattended.OF_THE_HOST, "interrupted"):
            standing, mark = "missing", None
            try:
                later = tasks.open_tasks(self.mind)
                standing, mark = later.standing(task), self._mark(later, task)
            except (KeyError, ValueError, OSError):
                standing, mark = "missing", None
            with (
                self.journal.changing() as held
            ):  # unchanged work can be done by the next host. Work that moved, or that is no longer open, is not begun again
                if standing in ("undertaken", "in progress", "to reconsider") and mark == before:
                    held["work"].pop(task, None)
                elif mark is not None:
                    held["work"][task] = mark
            return ended or {"why": "busy"}
        with self.journal.changing() as held:
            held["work"][task] = self._mark(tasks.open_tasks(self.mind), task)
        if chosen["answer"]:
            self._answer(key, chosen, further=True)
        return ended

    def _run(self, kind: str, key: str, ask, chosen: dict, **about) -> dict | None:
        """One session of the host whose turn it is. None if another session is at work."""
        now, folder = self.clock(), _folder(self.mind)
        host, because = self.host(self.journal.read(), chosen, now)
        if host is None:
            return {"id": None, "why": because or "missing", "host": chosen["host"], "said": ""}
        with _alone(folder / "run.lock", 2) as mine:
            if not mine:
                self._later(now + 15)
                return None
            self._interrupted(chosen)
            row = {
                "id": secrets.token_hex(8),
                "at": now,
                "kind": kind,
                "key": key,
                "host": host,
                "ended": None,
                "why": None,
                "tokens": 0,
                "seconds": 0,
                **about,
                **({"instead_of": chosen["host"], "because": because} if host != chosen["host"] else {}),
            }
            with self.journal.changing() as held:
                held["runs"].append(row)
            atomic(folder / "run.json", {"id": row["id"], "key": key, "host": host})
            if kind != "think":
                exchange.receipts(self.mind, key)
            ended = self.session(
                self.mind,
                host,
                ask(row["id"]),
                row["id"],
                minutes=chosen["minutes"],
                model=chosen["models"].get(host),
                stall_minutes=chosen["stall_minutes"] or None,
                stop=self.stopping,
            )
            remove(folder / "run.json")
            with self.journal.changing() as held:
                row = next(one for one in held["runs"] if one["id"] == row["id"])
                row |= {
                    "ended": self.clock(),
                    "why": ended.why,
                    "detail": ended.detail,
                    "said": ended.said,
                    "tokens": ended.tokens,
                    "seconds": ended.seconds,
                    **({"model": model} if (model := ended.model or chosen["models"].get(host)) else {}),
                }
                if ended.refused:
                    row["refused_tools"] = ended.refused[:10]
                if ended.why is None:
                    held["hosts"].pop(host, None)
            if ended.why in unattended.OF_THE_HOST:
                self._host_failed(host, ended.why, self.clock())
            if ended.why is None:
                from . import continuity

                with suppress(Exception):
                    continuity.publish_new(self.mind)
            return dict(row)

    def _interrupted(self, chosen: dict) -> None:
        """Sessions that a crash cut off. Only whoever holds the lock may say so. Each counts as a try."""
        with self.journal.changing() as held:
            lost = [row for row in held["runs"] if row["ended"] is None]
            for row in lost:
                row |= {"ended": self.clock(), "why": "interrupted"}
        rows = {row["key"]: row for row in exchange.conversations(self.mind)}
        for row in lost:
            if row["kind"] == "read" and (there := rows.get(row["key"])) and there["status"] == "imported":
                self._tried(row["key"], there["revision"], chosen, "interrupted")

    def recover(self) -> None:
        """After a start: settle what was cut off."""
        with _alone(_folder(self.mind) / "run.lock") as mine:
            if mine:
                self._interrupted(settings(self.mind))
                remove(_folder(self.mind) / "run.json")


# --- what is told ---------------------------------------------------------------------------------


def _iso(when: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(when))


def _why(why: str, host: str | None) -> str:
    if why == "interrupted":
        return "The session was cut off, as by a restart of the computer."
    return (
        unattended.advice(host or "", why)
        if why in (*unattended.OF_THE_HOST, "time", "unfinished", "stopped", "other", "no adapter")
        else why
    )


def told(mind, row: dict) -> dict:
    """What a receipt says of how a conversation is getting on. It names no memory and repeats nothing that a host said."""
    held, chosen, now = Journal(mind).read(), settings(mind), time.time()
    runs = [one for one in held["runs"] if one["key"] == row["key"] and one["kind"] == "read"]
    if not chosen["on"] and not runs:
        return {}
    found = {}
    if runs and row["status"] == "processed":
        last = runs[-1]
        found["taken_in_by"] = {
            "host": unattended.CALLED[last["host"]],
            **(
                {
                    "instead_of": unattended.CALLED.get(last["instead_of"]),
                    "because": _why(last["because"], last["instead_of"]),
                }
                if last.get("instead_of")
                else {}
            ),
        }
    elif row["status"] == "imported":
        tried, preferred = held["tries"].get(row["key"]), held["hosts"].get(chosen["host"])
        if runs and runs[-1]["ended"] is None:
            found["processing"] = {"state": "being taken in", "since": _iso(runs[-1]["at"])}
        elif tried and tried["revision"] == row["revision"] and tried["stopped"]:
            found["processing"] = {
                "state": "stopped, and needs a person",
                "tries": tried["count"],
                "why": _why(tried["why"], runs[-1]["host"] if runs else None),
                "to_go_on": "abigail exchange retry",
            }
        elif tried and tried["revision"] == row["revision"]:
            found["processing"] = {
                "state": "will be tried again",
                "tries": tried["count"],
                "why": _why(tried["why"], runs[-1]["host"] if runs else None),
                "not_before": _iso(tried["next"]),
            }
        elif preferred and preferred["until"] > now:
            found["processing"] = {
                "state": "needs a person"
                if preferred["why"] in unattended.FOR_THE_PERSON
                else "will be tried again",
                "why": _why(preferred["why"], chosen["host"]),
                "not_before": _iso(preferred["until"]),
            }
        elif chosen["paused"] or (room := Worker(mind).room(held, chosen, now)) <= now:
            found["processing"] = {"state": "paused" if chosen["paused"] else "waits its turn"}
        else:
            found["processing"] = {
                "state": "waits its turn",
                "why": "What a day may take is used up.",
                "not_before": _iso(room),
            }
    from . import briefing

    if answer := briefing.answered(mind, row):
        found["answer"] = {
            "id": answer["id"],
            "file": answer["file"] + ".md",
            "something_new": answer.get("something", True),
        }
    return found


def status(mind) -> dict:
    """How it is set up, whether it runs, what it did lately, and what needs a person."""
    chosen, held, now = settings(mind), Journal(mind).read(), time.time()
    worker = Worker(mind)
    lately = [row for row in held["runs"] if row["at"] > now - DAY]
    names = {row["key"]: row for row in exchange.conversations(mind)}
    attention = []
    for name, state in held["hosts"].items():
        if name in (chosen["host"], *chosen["fallback"]) and state["why"] in unattended.FOR_THE_PERSON:
            attention.append(_why(state["why"], name))
    for name, tried in held["tries"].items():
        row = names.get(name.removeprefix("answer:"))
        if row and tried["stopped"] and tried["revision"] == row["revision"]:
            last = next((run["host"] for run in reversed(held["runs"]) if run["key"] == row["key"]), None)
            attention.append(
                f"“{row['title'] or row['id']}” was tried {tried['count']} times and then left. {_why(tried['why'], last)} 'abigail exchange retry' tries it again."
            )
    alive = running(mind)
    if chosen["on"] and not alive:
        attention.append("It is turned on, and does not run at present. 'abigail exchange start' starts it.")
    room = worker.room(held, chosen, now)
    if room > now and any(row["status"] == "imported" for row in names.values()):
        attention.append(f"What a day may take is used up. It goes on at {_iso(room)}.")
    about = {}
    with suppress(OSError, ValueError):
        about = read_json(mind.home / "exchange-worker" / "worker.json") if alive else {}
    return {
        "running": alive,
        **(
            {
                "since": about.get("since"),
                "process": about.get("pid"),
                "problems": about.get("problems") or [],
            }
            if alive
            else {"problems": []}
        ),
        "busy": busy(mind),
        "quiet": worker.quiet(held, chosen, now),
        "settings": chosen,
        "at_login": at_login(mind),
        "attention": attention,
        "hosts": {
            name: {"why": _why(state["why"], name), "not_before": _iso(state["until"])}
            for name, state in held["hosts"].items()
        },
        "allowances": allowances(chosen, held["runs"], now),
        "last_day": {
            "sessions": sum(worker._counts(row) for row in lately),
            "tokens": sum(row["tokens"] for row in lately),
        },
        "sessions": [
            {
                **{
                    name: row.get(name)
                    for name in (
                        "kind",
                        "key",
                        "task",
                        "host",
                        "instead_of",
                        "tokens",
                        "seconds",
                        "said",
                        "detail",
                    )
                },
                "at": _iso(row["at"]),
                "about": row.get("about") or (names.get(row["key"]) or {}).get("title") or row["key"],
                "outcome": "still going"
                if row["ended"] is None and busy(mind)
                else _why(row["why"], row["host"])
                if row["why"]
                else "done",
            }
            for row in reversed(held["runs"][-20:])
        ],
    }


def retry(mind) -> dict:
    """Try again whatever was left or put off."""
    with Journal(mind).changing() as held:
        count = len(held["tries"]) + len(held["hosts"])
        held["tries"], held["hosts"], held["work"], held["thought"] = {}, {}, {}, {}
    for row in exchange.conversations(mind):
        if row["status"] == "imported" and row["exchange"] in exchange.endpoints(mind):
            exchange.receipts(mind, row["key"])
    return {"status": "will be tried again" if count else "nothing was put off", "running": running(mind)}


def think(mind, about: str | None = None, host: str | None = None, session=None) -> dict:
    """One session of Abigail's own thinking, now, because a person asked for it. It does not depend on what is allowed by itself."""
    from . import cognition

    if not retention.settings(mind).get("enabled") or mind.paused.exists():
        raise ValueError("This mind is paused, or was not set up to remember.")
    chosen, thinking = settings(mind), cognition.Cognition(mind)
    chosen["host"] = (
        host
        or chosen["host"]
        or next((name for name in unattended.CALLED if unattended.supported(name) and hosts.find(name)), None)
    )
    if chosen["host"] is None:
        raise ValueError("Neither Claude Code nor Codex was found here. Install one and sign in.")
    with Journal(mind).changing() as held:
        held["hosts"].pop(chosen["host"], None)  # they ask for it now, whatever kept it from working before
    waiting = thinking.pending(60)
    if about:
        name = about.partition("@")[0]
        waiting = [
            item
            for item in waiting
            if name in {item.get("undertaking"), *(key.partition("@")[0] for key in item["about"])}
        ]
    if not waiting:
        return {
            "status": "nothing to think about",
            "why": "Nothing is open for that."
            if about
            else "Nothing is under way, and no doubt or question is waiting.",
        }
    done = Worker(mind, session=session).think(waiting[0], chosen)
    return {
        "matter": waiting[0]["matter"],
        **done,
        **({"trouble": _why(done["why"], done.get("host") or chosen["host"])} if done["why"] else {}),
    }


# --- the process ----------------------------------------------------------------------------------


def _outdated() -> bool:
    """Whether another version was installed since this process started, and is ready."""
    if hosts.ENTRY.parent.name != "versions":
        return False
    place = hosts.ENTRY.parents[1]
    try:
        return (
            (place / "current").resolve() != hosts.ENTRY.resolve()
            and "pending" not in read_json(place / "installed.json")
            and (place / "current" / "manifest.json").is_file()
        )
    except (OSError, ValueError):
        return False


def serve(mind) -> str:
    """Work until told to stop."""
    from .everyday import _environment

    if not mind.profile.is_file():
        raise ValueError("There is no such mind.")
    folder = _folder(mind)
    os.environ.update(_environment(mind))
    os.environ.pop("ABIGAIL_ONE_ANSWER", None)
    with _alone(folder / "worker.lock", 2) as mine:
        if not mine:
            return "It runs already."
        remove(folder / "stop")
        about = {"pid": os.getpid(), "since": exchange._now(), "problems": []}
        atomic(folder / "worker.json", about)
        worker, faults, newer = Worker(mind), 0, False
        worker.stopping = lambda: (folder / "stop").exists()
        with suppress(ValueError, OSError):
            exchange.refresh(mind)
        while not worker.stopping():
            try:
                if worker.before is None:
                    worker.recover()
                wait, faults = worker.step(), 0
                problems = worker.problems
            except (
                Exception
            ) as error:  # it must not end because of one bad moment, nor try the same without a pause
                faults += 1
                wait, problems = (
                    min(600, 10 * 2 ** min(faults, 6)),
                    [f"{type(error).__name__}: {error}"[:300]],
                )
                print(exchange._now(), problems[0], file=sys.stderr, flush=True)
            if problems != about["problems"]:
                about["problems"] = problems
                with suppress(OSError):
                    atomic(folder / "worker.json", about)
            if wait and (newer := _outdated()):
                break
            until = time.monotonic() + wait
            while time.monotonic() < until and not worker.stopping():
                time.sleep(min(1.0, max(0.0, until - time.monotonic())))
        remove(folder / "worker.json")
        remove(folder / "stop")
    if newer:
        _spawn(mind)
        return "Another version was installed, and goes on."
    return "Stopped."


def _spawn(mind) -> None:
    """Start the process on its own, so that it stays when this terminal closes."""
    folder = _folder(mind)
    log = folder / "worker.log"
    if log.exists() and log.stat().st_size > 200_000:
        log.unlink()
    command = [*hosts.program(lasting=True), "--mind", str(mind.home), "exchange", "worker"]
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in ("ABIGAIL_PARTICIPANT", "ABIGAIL_ONE_ANSWER", "CLAUDECODE")
    }
    with open(log, "a", encoding="utf-8") as out:
        given = {
            "stdin": subprocess.DEVNULL,
            "stdout": out,
            "stderr": out,
            "cwd": str(folder),
            "env": environment,
        }
        if sys.platform != "win32":
            subprocess.Popen(command, start_new_session=True, **given)
            return
        flags = unattended.NO_WINDOW | unattended.NEW_GROUP
        try:
            subprocess.Popen(
                command, creationflags=flags | 0x01000000, **given
            )  # apart from the job of this terminal, where that is allowed
        except OSError:
            subprocess.Popen(command, creationflags=flags, **given)


def _until(true, seconds: float) -> bool:
    until = time.monotonic() + seconds
    while not true():
        if time.monotonic() > until:
            return False
        time.sleep(0.1)
    return True


def start(mind) -> dict:
    """Turn it on if it was not, and see that it runs."""
    if not settings(mind)["on"]:
        configure(mind, on=True)
    if running(mind):
        return {"status": "runs already"}
    _spawn(mind)
    if not _until(lambda: running(mind), 20):
        raise ValueError(f"It did not start. {mind.home / 'exchange-worker' / 'worker.log'} may say why.")
    return {"status": "started"}


def stop(mind) -> dict:
    """End it. A session that is at work is ended too, and what it has read stays read."""
    if not running(mind):
        return {"status": "it did not run"}
    (_folder(mind) / "stop").touch()
    if not _until(lambda: not running(mind), 25):
        raise ValueError(
            "It has been told to stop, and has not done so yet. Look again in a moment with 'abigail exchange status'."
        )
    return {"status": "stopped"}


# --- starting with the computer -------------------------------------------------------------------

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _entry(mind) -> str:
    from . import minds

    return f"digital-mind-exchange-{minds.name_of(mind)}"


def _unit(mind) -> Path:
    return (
        Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        / "systemd"
        / "user"
        / f"{_entry(mind)}.service"
    )


def at_login(mind) -> bool:
    """Whether it starts when this person signs in."""
    if sys.platform != "win32":
        return _unit(mind).is_file()
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return bool(winreg.QueryValueEx(key, _entry(mind))[0])
    except OSError:
        return False


def set_at_login(mind, wanted: bool) -> dict:
    """Have it start whenever this person signs in, or no longer. It needs no administrator, and uses their own sign-in to the host."""
    if wanted and not settings(mind)["on"]:
        raise ValueError("Turn it on first, with 'abigail exchange start'.")
    command = [*hosts.program(lasting=True), "--mind", str(mind.home), "exchange"]
    if wanted and hosts.suppliers.bundled() and not (hosts.ENTRY.parent.name == "versions"):
        raise ValueError(
            "This copy is used from the folder that it was unpacked into, which may be moved. Start it by hand, or install the package."
        )
    if sys.platform == "win32":
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            if wanted:
                silent = Path(command[0]).with_name("pythonw.exe")  # it opens no window
                winreg.SetValueEx(
                    key,
                    _entry(mind),
                    0,
                    winreg.REG_SZ,
                    subprocess.list2cmdline(
                        [str(silent if silent.is_file() else command[0]), *command[1:], "start"]
                    ),
                )
            else:
                with suppress(FileNotFoundError):
                    winreg.DeleteValue(key, _entry(mind))
        return {"status": "starts when you sign in to Windows" if wanted else "no longer starts by itself"}
    unit = _unit(mind)
    try:
        if wanted:
            unit.parent.mkdir(parents=True, exist_ok=True)
            words = " ".join(
                '"'
                + part.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
                + '"'
                for part in [*command, "worker"]
            )
            unit.write_text(
                f'[Unit]\nDescription=Digital Mind: conversations from elsewhere, for {mind.home.name}\n\n[Service]\nExecStart={words}\nEnvironment="PATH={os.environ.get("PATH", "")}"\n'
                "Restart=on-failure\nRestartSec=30\n\n[Install]\nWantedBy=default.target\n",
                encoding="utf-8",
            )
        elif not unit.exists():
            return {"status": "it did not start by itself"}
        for words in [["daemon-reload"], ["enable", unit.name]] if wanted else [["disable", unit.name]]:
            subprocess.run(["systemctl", "--user", *words], check=True, capture_output=True, timeout=30)
        if not wanted:
            unit.unlink(missing_ok=True)
    except (OSError, subprocess.SubprocessError) as error:
        if wanted:
            unit.unlink(missing_ok=True)
        raise ValueError(
            "systemd does not answer for this user here, so nothing can be started at sign-in. Start it by hand with 'abigail exchange start'."
        ) from error
    return {
        "status": "starts when you sign in here. In WSL that is when the distribution starts, and Windows does not start it by itself"
        if wanted
        else "no longer starts by itself"
    }
