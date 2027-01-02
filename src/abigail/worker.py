"""Taking in what other assistants send, and answering it, without anybody having to ask.

One small process for one mind, which a person turns on. It looks at the names and sizes in the Inbox every few seconds. It opens the
mind only when something there or in the mind has changed, and starts an AI host only when something is ready to be done: a conversation,
a task that she undertook, or her own thinking. Folders that a drive keeps in step, and Windows folders seen from WSL, do not report changes
dependably, so they are looked at and not listened to.

What was taken in, what came of it and what was sent stand in the mind's own record, as they do when it is done by hand. Kept beside it, in
``exchange-worker``, is only how the work went: sessions, failures, and when to try again. Losing that folder loses no understanding.

Only one session reads for a mind at a time. Its tools ask before every call whether it is still that one, so a host that was left
behind by a crash can change nothing. Another host is used only if the person named one for that, and it goes on where the first stopped.
"""

from __future__ import annotations

import fcntl
import hashlib
import os
import re
import secrets
import subprocess
import sys
import time
from contextlib import contextmanager, suppress
from pathlib import Path

from . import continuity, exchange, expected, findings, hosts, pool, retention, tasks, unattended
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
    "tells": findings.MATTERS,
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
OPEN = ("undertaken", "in progress", "to reconsider")  # a task that can be worked on now
CUT_OFF = (
    "stopped",
    "interrupted",
)  # a stop, an upgrade or a crash ended the session, and nothing in the work. So it is still to be done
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

NOBODY = "Nobody is watching this session, and nobody will answer you. "
MEANS = "There is no web and there are no files. Pass turn '{turn}' to every tool that takes one. Quote nobody. Keep what you find as your own inference, with grounds. "
ORDER = " If what you understood shows that something you touched here should go before other work of yours, or after it, record that with work_prefer. If it settled or narrowed something that waits, say so with work_decide."
READ = (
    "Nobody is watching this session, and nobody will answer you. Take in the conversation {key}, and no other: call exchange_next first with conversation '{key}', and work "
    "through every part until none is left. Where something of your own rests on an earlier memory, or came to mind because of one, name that memory in grounds or relates. What may be "
    "told elsewhere is decided by it. The answer to that conversation is put together from what you keep, and what you say at the end is not sent. So if somebody in it asks you something, or "
    "waits for something you know, keep what you can say to it as your own inference, in full and with its reasons. Record work that has become pertinent, and do not carry it out in this session. If nothing in it matters to this mind, keep nothing. "
    "At the end say in a few sentences what it changed in what you understand, what does not fit together, and what is open."
)
WORK = (
    NOBODY
    + "You undertook the task {task}. Look at it with task_find, and do now what can be done of it with the tools you have here. "
    + MEANS
    + "If it is enough, "
    "record that with task_change, giving what you found and the evidence. If it is not, or you lack what it needs, say with task_change what it waits for."
    + expected.GUIDANCE
    + " Take up nothing else."
    + findings.GUIDANCE
    + ORDER
)
RECONSIDER = (
    NOBODY
    + "You finished the task {task}, and since then something that its result rests on has changed:\n{why}\nLook at the task with task_find, and at what changed. The question is only whether what you found still holds. "
    + MEANS
    + "If it still holds, say so with task_change, still enough, with the reason and the evidence. If part of it does not, work out that part and nothing else, and record with task_change, realised, what is found now, with the evidence. "
    "Put a conclusion otherwise only if its meaning changes, since each such change brings back what rests on it. If you cannot tell, say with task_change what it waits for."
    + expected.GUIDANCE
    + " Take up nothing else."
    + findings.GUIDANCE
    + ORDER
)
THINK = (
    "Nobody is watching this session, and nobody will answer you. This time is for your own thinking. {start} Pass turn '{turn}' to every tool that takes one. Quote nobody: what you find is your own inference, with "
    "grounds. Work through one step at a time, and save each finding with cognition_advance before you begin the next, because this session can be cut off at any moment and another model may go on. Look up what was settled before, "
    "and look at every side alike, your own usual answer included. Put what matters into the graph with graph_keep, and retain a conclusion that will be needed later. "
    "What only a person can tell you, you may put to {person} with task_suggest, with what you investigated. {first}End with finish, or with rest that names what should wake it. Take up nothing else. "
    "At the end say in a few sentences what is understood now that was not before, and what is open."
    + findings.GUIDANCE
    + ORDER
)
WEIGH = (
    "Nobody is watching this session, and nobody will answer you. It is for deciding, and not for doing. Others that came later keep being put ahead of the work named here. That is a reason to look at it again, and no reason to do it. "
    "Look at each with task_find, recall or cognition_find, and at what became of its subject since. Ask what is lost, and for whom, if it waits longer. Then say with work_decide what becomes of it: next, rest with what wakes it, settled with the memory that shows "
    "it, or let go with your reason. If only part of it is still worth doing, narrow it first and decide about that part. {waits}Pass turn '{turn}' to every tool that takes one. Quote nobody. Do none of the work itself, and take up nothing else.\n{rows}\n"
    "At the end say in a few sentences what you decided and why."
)
HELD_BACK = (
    "Where it says how something stands, nothing takes it up by itself. If it waits, find out whether that has happened in another way or can no longer happen, and if so end the waiting with task_change and ready. If it was only suggested to you, undertake it or decline it. "
    "If it was done, say whether it is enough. If something was expected of somebody and has not come, that is no evidence against anything: find out whether it came in another way, or is still needed, and say so with work_came, "
    "or expect it anew with work_expect and a later time. "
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
        "think_a_day": sum(row["kind"] in ("think", "weigh") for row in lately),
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
    if changes.get("tells", findings.MATTERS) not in (
        findings.MATTERS,
        findings.EVERYTHING,
        findings.NOTHING,
    ):
        raise ValueError(f"tells is {findings.MATTERS!r}, {findings.EVERYTHING!r} or {findings.NOTHING!r}.")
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
        empty = {
            "runs": [],
            "tries": {},
            "hosts": {},
            "work": {},
            "thought": {},
            "passed": {},
            "overdue": {},
            "rounds": {},
        }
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


def _claim_of(kind: str, what) -> str:
    """A name for one attempt to do work, recorded before the work starts."""
    if isinstance(what, str):
        return f"{kind}:{what}"
    if isinstance(what, list):
        names = [row.get("name") if isinstance(row, dict) else str(row) for row in what]
        return f"{kind}:{','.join(str(name) for name in names if name)}"
    return kind


def running(mind) -> bool:
    return _held(mind.home / "exchange-worker" / "worker.lock")


def observed(mind) -> str:
    """Whether the background worker is running. A failure is not a stop, and looking does not start it."""
    home = mind.home
    folder = home / "exchange-worker"
    try:
        if not home.is_dir():
            return "indeterminate"
        list(home.iterdir())
    except OSError:
        return "indeterminate"
    if not folder.exists():
        return "stopped"
    try:
        list(folder.iterdir())
    except OSError:
        return "indeterminate"
    try:
        return "running" if _held(folder / "worker.lock") else "stopped"
    except OSError:
        return "indeterminate"


def upgrade_barrier(mind) -> dict | None:
    """The recorded pause, if background work is held for an upgrade."""
    held = Journal(mind).read().get("upgrade")
    return held if isinstance(held, dict) and held.get("held") else None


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
        self.unwritten: list[str] = []  # why the log of what came of the work could not be brought up to date
        self.written = 0.0
        self.circling: list[
            tuple
        ] = []  # what only her own changes keep bringing back, and how often in a row
        self.picked: pool.Picked | None = None  # why the session at work goes before the others
        self.stopping = lambda: False

    # --- noticing ---

    def signature(self) -> list:
        """What would differ if there were something new. It does not take anything in."""
        seen = []
        for name in exchange.endpoints(self.mind):
            try:
                place = exchange.reach(self.mind, name)
                with os.scandir(place / exchange.INBOX) as found:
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
            except (OSError, exchange.Unavailable):
                seen.append([name, None])
        for path in (self.mind.profile, self.mind.log / "records.jsonl", self.journal.path, self.mind.paused):
            with suppress(OSError):
                state = path.stat()
                seen.append([path.name, state.st_size, state.st_mtime_ns])
        return seen

    def _upgrade_held(self) -> bool:
        return upgrade_barrier(self.mind) is not None

    def step(self) -> float:
        """Do at most one thing. How many seconds may pass before the next look."""
        chosen = settings(self.mind)
        if self._upgrade_held():
            self.before = None
            return chosen["every"]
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
            self._publish(chosen, continuity.AGAIN)
            self.before, self.changed = (
                self.signature(),
                True,
            )  # there may be more to do, such as an answer to what was just taken in
            return 0
        self._publish(chosen, 0)
        self.changed, self.before = False, self.signature()
        return chosen["every"]

    def _publish(self, chosen: dict, apart: float) -> None:
        """Bring what came of the work up to date in every connected folder, now that nothing else is to be done, or now and then while there is. A failure is said, and stops no work."""
        if self._upgrade_held():
            return
        now = self.clock()
        if not continuity._goes(self.mind, chosen) or 0 <= now - self.written < apart:
            return
        self.written, self.unwritten = now, []
        for name in exchange.endpoints(self.mind):
            try:
                continuity.publish(self.mind, name, now=now)
            except exchange.Unavailable:
                continue  # that the folder is away is said when it is looked at
            except Exception as error:
                self.unwritten.append(
                    f"{name}: what came of the work could not be written there ({type(error).__name__}: {error})"[
                        :300
                    ]
                )
                self._later(now + continuity.AGAIN)

    def _later(self, when: float) -> None:
        self.wake = min(self.wake, max(when, self.clock() + 1))

    def _look(self) -> None:
        if self._upgrade_held():
            return
        self.problems = []
        for row in exchange.take_in(self.mind):
            self.problems += [f"{row['exchange']}: {text}" for text in row["problems"]]
            if row["problems"] or any(item["state"] == "waiting" for item in row["files"]):
                self._later(self.clock() + 20)

    # --- choosing ---

    def next(self, chosen: dict) -> tuple | None:
        """The next thing to do: an answer that is owed, since that takes no session, and otherwise what goes first of all that waits."""
        if self._upgrade_held():
            return None
        now, held = self.clock(), self.journal.read()
        self.picked = None
        rows = list(reversed(exchange.conversations(self.mind)))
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
                        return "answer", row["key"]
        items = self._pool(held, chosen, rows, now)
        overdue = self._overdue(held, chosen, now) + self._circling(held, chosen, now)
        if not items and not overdue:
            return None
        if (room := self.room(held, chosen, now)) > now:
            self._later(room)
            return None
        if self.host(held, chosen, now)[0] is None:
            return None
        if not items:
            return "weigh", overdue[: pool.AT_ONCE]
        judged = pool.Order(self.mind)
        self.picked = pool.choose(
            items,
            judged.judgements(now)["hold"],
            next_by=self._decided(judged, held),
            passed=held["passed"],
            before=held["runs"],
        )
        if not self.picked.waited and (
            rows := (overdue + self._overlooked(held, chosen, items, now))[: pool.AT_ONCE]
        ):
            self.picked = None
            return "weigh", rows
        return self.picked.item.action

    def _pool(self, held: dict, chosen: dict, rows: list[dict], now: float) -> list[pool.Item]:
        """All that could be done now, whatever sort it is."""
        found, waited_for = [], expected.listing(self.mind, now)
        for row in rows:
            if row["status"] != "imported":
                continue
            if exchange.being_read(self.mind, row["key"]):
                self._later(now + 60)
            elif self._may(held, row["key"], row["revision"], now):
                found.append(pool.of_conversation(self.mind, row, ("read", row["key"]), now, waited_for))
        own = self._own_work(held, chosen, rows, now) + self._thinking(held, chosen, now)
        if own and (again := self._stumbling(held)) > now:
            self._later(again)
            own = []
        self.circling = [
            (item, times)
            for item in own
            if item.own and (times := self._rounds(held, item.name)) >= pool.ROUNDS
        ]
        if self.circling:
            ahead = self._decided(pool.Order(self.mind), held)
            self.circling = [(item, times) for item, times in self.circling if not item.names & set(ahead)]
            own = [item for item in own if not any(item is one for one, _ in self.circling)]
        return found + own

    @staticmethod
    def _rounds(held: dict, name: str) -> int:
        """How often in a row something was taken up again only because of what she had changed herself. What comes from outside begins the count anew."""
        times = 0
        for row in reversed(held["runs"]):
            if name in row.get("names", ()) and row["kind"] in ("work", "think") and row["why"] is None:
                if not row.get("own"):
                    break
                times += 1
        return times

    def _circling(self, held: dict, chosen: dict, now: float) -> list[dict]:
        """What goes round in a circle: it is decided about once a day at most, and not done again unless she decides so or something comes from outside."""
        due = [
            (item, times)
            for item, times in self.circling
            if not now - DAY < held["rounds"].get(item.name, 0) <= now
        ]
        if not due or not allows(chosen["think_a_day"]) or not self._may_think(held, chosen, now):
            return []
        return [{"name": item.name, "what": item.what, "passed": times, "round": True} for item, times in due]

    @staticmethod
    def _decided(judged: pool.Order, held: dict) -> dict[str, str]:
        """What Abigail decided goes next, and why, until it has been taken up."""
        taken = {
            name: row["at"]
            for row in held["runs"]
            if row["why"] not in CUT_OFF
            for name in row.get("names", [])
        }
        return {
            name: row["because"]
            for name, row in judged.decided().items()
            if row["decision"] == "next" and taken.get(name, 0) < pool.when(row["at"], 0) + 1
        }

    def _overdue(self, held: dict, chosen: dict, now: float) -> list[dict]:
        """What was expected of somebody and has not come in the time that was given for it. It is looked at once, and again only if something is said of it."""
        rows = expected.listing(self.mind, now)
        for row in rows:
            if row["look_again"] and row["stands"] != "to look at again":
                self._later(continuity.digest._stamp(row["look_again"], now))
        due = [
            row
            for row in rows
            if row["stands"] == "to look at again" and held["overdue"].get(row["id"]) != row["at"]
        ]
        if not due or not allows(chosen["think_a_day"]) or not self._may_think(held, chosen, now):
            return []
        return [
            {
                "name": row["id"],
                "what": row["what"],
                "passed": len(row["holds_up"]),
                "stands": f"expected of {row['of']} by {row['look_again']}, and not come",
                "expected": row["at"],
            }
            for row in due[: pool.AT_ONCE]
        ]

    def _overlooked(self, held: dict, chosen: dict, items: list[pool.Item], now: float) -> list[dict]:
        """What others keep being put ahead of, and what has waited long for something else. Looked at only now and then, and a few at a time."""
        since = next(
            (number for number, row in enumerate(reversed(held["runs"])) if row["kind"] == "weigh"),
            pool.APART,
        )
        if (
            since < pool.APART
            or not allows(chosen["think_a_day"])
            or not self._may_think(held, chosen, now)
            or not tasks.root(self.mind)
        ):
            return []
        found = [
            {"name": item.name, "what": item.what, "passed": held["passed"][item.name]}
            for item in items
            if held["passed"].get(item.name, 0) >= pool.PASSED and ":" not in item.name
        ]  # upkeep of several things at once is nothing to decide about, and has its turn in the end
        work = tasks.open_tasks(self.mind)
        with work.still():
            found += [
                {
                    "name": task,
                    "what": work.wording(task),
                    "passed": held["passed"][task],
                    "stands": work.standing(task),
                }
                for task in work.held["tasks"]
                if held["passed"].get(task, 0) >= pool.STALE
                and work.whose(task) == {tasks.ME}
                and work.standing(task) in pool.HELD_BACK
            ]
        return sorted(found, key=lambda row: -row["passed"])[: pool.AT_ONCE]

    def _pass_over(self, held: dict) -> None:
        """A session begins for one thing. What has waited longer than that was passed over once more, and the one taken up starts afresh."""
        one = self.picked
        if one is None:
            return
        passed = held["passed"]
        waiting = []
        if tasks.begun(self.mind) and tasks.root(self.mind):
            work = tasks.open_tasks(self.mind)
            with work.still():
                waiting = [
                    task
                    for task in work.held["tasks"]
                    if work.whose(task) == {tasks.ME} and work.standing(task) in pool.HELD_BACK
                ]
        for name in {*one.ahead_of, *waiting} - one.item.names:
            passed[name] = passed.pop(name, 0) + 1
        for name in one.item.names:
            passed.pop(name, None)
        held["passed"] = dict(list(passed.items())[-EVERY_MATTER:])

    def waiting(self, limit: int | None = None) -> dict:
        """All that waits, in the order in which it would be taken up if nothing changed, also what she may not take up by herself now. Nothing is started or changed."""
        now, held, chosen = self.clock(), self.journal.read(), settings(self.mind)
        off = [
            sort
            for sort, limit in (("work", "own_work_a_day"), ("think", "think_a_day"))
            if not allows(chosen[limit])
        ]
        judged, items = (
            pool.Order(self.mind),
            self._pool(
                held,
                chosen | {"own_work_a_day": None, "think_a_day": None},
                list(reversed(exchange.conversations(self.mind))),
                now,
            ),
        )
        seen, before, rows = judged.judgements(now), list(held["runs"]), []
        ahead, left, total = self._decided(judged, held), list(items), len(items)
        unsettled = self._unsettled({item.name for item in items} | {item.name for item, _ in self.circling})
        while left and (limit is None or len(rows) < limit):
            one = pool.choose(left, seen["hold"], next_by=ahead, passed=held["passed"], before=before)
            left = [item for item in left if item is not one.item]
            before.append({"waited": one.waited, "unread": pool.UNREAD in one.item.facts})
            rows.append(
                {
                    "name": one.item.name,
                    "sort": one.item.sort,
                    "what": one.item.what,
                    "because": one.because,
                    "waiting_since": _iso(one.item.since),
                    **(
                        {"put_after_later_ones": times}
                        if (times := held["passed"].get(one.item.name))
                        else {}
                    ),
                }
            )
        return {
            "waiting": rows,
            **({"not_shown": f"{total - len(rows)} more."} if total > len(rows) else {}),
            **(
                {"only_when_asked": off}
                if (off := [sort for sort in off if any(item.sort == sort for item in items)])
                else {}
            ),
            **(
                {
                    "coming_round": [
                        {"name": item.name, "what": item.what, "times": times}
                        for item, times in self.circling
                    ]
                }
                if self.circling
                else {}
            ),
            **({"looked_at_and_not_settled": unsettled} if unsettled else {}),
            "expected_of_others": expected.listing(self.mind, now),
            "contradictions": pool.arranged(items, seen["hold"])[1],
            "lapsed": seen["lapsed"],
            "look_again": seen["look_again"],
            "note": "Answers that are owed go out first, since they take no session. The order changes when something arrives, is finished or is judged.",
        }

    def _unsettled(self, waiting: set[str]) -> list[dict]:
        """Results of hers that are in question, and that a session has looked at without saying whether they hold. They come back when something new bears on them."""
        if not tasks.begun(self.mind) or not tasks.root(self.mind):
            return []
        work = tasks.open_tasks(self.mind)
        with work.still():
            return [
                {"name": task, "what": work.wording(task), "reasons": len(work.in_question(task))}
                for task in work.held["tasks"]
                if task not in waiting
                and work.whose(task) == {tasks.ME}
                and work.standing(task) == "to reconsider"
            ]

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

    def _own_work(self, held: dict, chosen: dict, rows: list[dict], now: float) -> list[pool.Item]:
        """The tasks that Abigail undertook and can carry out by herself, if she may. Each is tried once as it stands, and again when something new puts its result in question. What became an undertaking is gone on with as one."""
        if not allows(chosen["own_work_a_day"]) or not tasks.begun(self.mind) or not tasks.root(self.mind):
            return []
        done = [row for row in held["runs"] if row["at"] > now - DAY and row["kind"] == "work"]
        if chosen["own_work_a_day"] is not None and len(done) >= chosen["own_work_a_day"]:
            self._later(done[-chosen["own_work_a_day"]]["at"] + DAY)
            return []
        from . import cognition

        thought = (
            {row.get("task") for row in cognition.Cognition(self.mind).listing(cognition.OPEN)}
            if cognition._root(self.mind)
            else set()
        )
        work = tasks.open_tasks(self.mind)
        work.catch_up()
        cut_off = self._cut_off(held)
        with work.still():
            since = pool.since_of(work)
            return [
                pool.of_task(work, task, ("work", task), since, now)
                for task in work.held["tasks"]
                if task not in thought
                and work.whose(task) == {tasks.ME}
                and work.standing(task) in OPEN
                and (("work", task) in cut_off or held["work"].get(task) != self._mark(work, task))
            ]

    @staticmethod
    def _cut_off(held: dict) -> set[tuple]:
        """What the last session about it did not get to the end of, because it was ended from outside. What crashed several times in a row is not begun again."""
        cut: dict[tuple, int] = {}
        for row in held["runs"]:
            name = (
                ("work", row.get("task"))
                if row["kind"] == "work"
                else (row["kind"], row.get("process"), row["key"])
            )
            cut[name] = (
                max(1, cut.get(name, 0) + (row["why"] == "interrupted")) if row["why"] in CUT_OFF else 0
            )
        return {name for name, times in cut.items() if 0 < times < STUMBLES}

    def _may_think(self, held: dict, chosen: dict, now: float) -> bool:
        done = [
            row
            for row in held["runs"]
            if row["at"] > now - DAY and row["kind"] in ("think", "weigh") and self._counts(row)
        ]
        if chosen["think_a_day"] is not None and len(done) >= chosen["think_a_day"]:
            self._later(done[-chosen["think_a_day"]]["at"] + DAY)
            return False
        return True

    def _thinking(self, held: dict, chosen: dict, now: float) -> list[pool.Item]:
        """What Abigail could think about by herself, if she may. A matter at which a session got nowhere waits until something about it changes."""
        from . import cognition

        if (
            not allows(chosen["think_a_day"])
            or cognition._root(self.mind) is None
            or not self._may_think(held, chosen, now)
        ):
            return []
        cut_off = self._cut_off(held)
        return [
            pool.of_matter(
                self.mind,
                item,
                item.get("undertaking")
                or (item["about"][0].partition("@")[0] if len(item["about"]) == 1 else self._matter(item)),
                ("think", item),
                now,
            )
            for item in cognition.Cognition(self.mind).pending(EVERY_MATTER)
            if "getting_nowhere" not in item
            and (
                ("think", item["process"], self._key(item)) in cut_off
                or held["thought"].get(self._matter(item)) != self._stands(item)
            )
        ]

    @staticmethod
    def _key(item: dict) -> str:
        """The name under which a session about this is kept in the journal."""
        return item.get("undertaking") or item["about"][0].partition("@")[0]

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
            "think", self._key(item), ask, chosen, about=item["matter"][:200], process=item["process"]
        )
        if ended is None or ended["why"] in (*unattended.OF_THE_HOST, *CUT_OFF, "no adapter"):
            if ended and ended["id"]:
                self._tell(ended["id"], chosen)
            return ended or {"why": "busy"}
        with self.journal.changing() as held:
            held["thought"][name] = stands  # if nothing about it has changed, it is not tried again
            held["thought"] = dict(list(held["thought"].items())[-EVERY_MATTER:])
        self._tell(ended["id"], chosen)
        return {**ended, "changes": [before, self.mind.open()[1].store.revision()]}

    @staticmethod
    def _mark(work, task: str, but=()) -> str:
        """How a task stands, as far as a change of that brings it back: its wording, what it rests on, and what put its result in question. ``but`` are reasons that nobody has looked at yet."""
        asked = {name: row for name, row in work.in_question(task).items() if name not in but}
        # Until 0.8.1 a session could not read a task with so much to say, and settled nothing. The mark differs for these, so that they come back once.
        too_long = sum(len(row["because"]) for row in asked.values()) > tasks.ROOM
        return tasks.mark(
            [
                work.wording(task),
                sorted(work.cited(task)),
                *([sorted(asked)] if asked else []),
                *(["read in parts"] if too_long else []),
            ]
        )

    # --- doing ---

    def do(self, action: tuple, chosen: dict) -> dict | None:
        from . import execution

        if self._upgrade_held():
            return {"why": "held for an upgrade", "admitted": False}
        kind, what = action
        if kind != "answer":
            try:
                execution.claim(self.mind, _claim_of(kind, what))
            except execution.Refused as refused:
                if refused.standing == "held for an upgrade":
                    return {"why": "held for an upgrade", "admitted": False}
                return {"why": "not authorised"}
        try:
            return {
                "answer": self._answer,
                "work": self._carry_out,
                "think": self.think,
                "weigh": self.weigh,
                "read": self.read,
            }[kind](what, chosen)
        finally:
            self.picked = None

    def weigh(self, rows: list[dict], chosen: dict) -> dict:
        """One session that decides what becomes of work that others keep being put ahead of. What it leaves undecided goes next in the end."""
        from . import cognition

        shown = "\n".join(
            f"- {row['name']}: {row['what'][:300]} (What you changed yourself has brought it back {row['passed']} times in a row. It is not done again unless you decide so, or somebody else brings something new.)"
            if "round" in row
            else f"- {row['name']}: {row['what'][:300]} ({'It stands so: ' + row['stands'] + '. ' if 'stands' in row else ''}{row['passed']} {'rest on it' if 'expected' in row else 'sessions went by' if 'stands' in row else 'that came later were put ahead of it'}.)"
            for row in rows
        )
        names = [row["name"] for row in rows]
        ended = self._run(
            "weigh",
            names[0],
            lambda run: WEIGH.format(
                rows=shown,
                turn=cognition.turn(self.mind, run, []),
                waits=HELD_BACK if any("stands" in row for row in rows) else "",
            ),
            chosen,
            about=f"What becomes of {len(rows)} that "
            + (
                "she keeps coming back to"
                if all("round" in row for row in rows)
                else "others were put ahead of"
            ),
        )
        if ended is None or ended["why"] in (*unattended.OF_THE_HOST, *CUT_OFF, "no adapter"):
            return ended or {"why": "busy"}
        decided = pool.Order(self.mind).decided()
        with self.journal.changing() as held:
            for row in rows:
                if "expected" in row:
                    held["overdue"][row["name"]] = row["expected"]
                elif "round" in row:
                    held["rounds"] = {
                        name: at for name, at in held["rounds"].items() if at > self.clock() - DAY
                    } | {row["name"]: self.clock()}
                elif "stands" in row or row["name"] in decided:
                    held["passed"].pop(row["name"], None)
        return ended

    def _answer_effect(
        self, key: str, row: dict, chosen: dict, *, further: bool, only: list[dict] | None
    ) -> str:
        """Which sending this is. The first answer of a revision is one. A later briefing is another, and so is a later briefing that says something else. Sending the same one again is not."""
        effect = f"answer:{key}:{row['revision']}"
        if not further:
            return effect
        import json

        from . import briefing

        there = next(one for one in exchange.conversations(self.mind) if one["key"] == key)
        made = briefing.answer(
            self.mind,
            there["exchange"],
            key,
            returns=chosen["returns"],
            without=chosen["never"],
            further=True,
            only=only,
        )
        more = json.dumps([made["holds"], [one["id"] for one in made["findings"]]], sort_keys=True)
        return f"{effect}:further:{briefing._answer_id(there, more)}"

    def _answer(
        self, key: str, chosen: dict, *, further: bool = False, only: list[dict] | None = None
    ) -> dict | None:
        from . import briefing, execution

        row = self._row(key)

        def send():
            try:
                return briefing.send_answer(
                    self.mind,
                    key,
                    returns=chosen["returns"],
                    without=chosen["never"],
                    further=further,
                    only=only,
                )
            except Exception as error:  # nothing was sent, and the reason has to be seen
                self._tried(
                    "answer:" + key, row["revision"], chosen, f"The answer could not be made: {error}"[:300]
                )
                return None

        try:
            made = execution.perform(
                self.mind, self._answer_effect(key, row, chosen, further=further, only=only), send
            )
        except execution.Refused as refused:
            if refused.standing == "held for an upgrade":
                return {"why": "held for an upgrade", "admitted": False}
            return {"why": "not authorised"}
        if made is None or (isinstance(made, dict) and made.get("status") == "already" and "effect" in made):
            return made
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
        before, may_come = (
            len(self._state(key)["read"]),
            expected.told_to(expected.may_bring(self.mind, key, expected.listing(self.mind, self.clock()))),
        )
        ended = self._run(
            "read",
            key,
            lambda run: READ.format(key=key) + may_come + (ORDER if tasks.root(self.mind) else ""),
            chosen,
        )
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

    def _carry_out(self, task: str, chosen: dict) -> dict:
        from . import cognition

        work, key = tasks.open_tasks(self.mind), findings.place(self.mind, task=task)
        asked, runs = work.in_question(task), []

        def ask(run: str) -> str:
            runs.append(run)
            turn = (
                exchange.turn_for_work(self.mind, key, task, run)
                if key
                else cognition.turn(self.mind, run, [], task)
            )
            why = work.why_in_question(task) or [row["because"] for row in asked.values()]
            return (
                RECONSIDER.format(
                    task=task,
                    turn=turn,
                    why="\n".join(f"- {text[:1500]}" for text in why[:8])
                    + (f"\n- and {len(why) - 8} more, which task_find shows" if len(why) > 8 else ""),
                )
                if asked
                else WORK.format(task=task, turn=turn)
            )

        with self.journal.changing() as held:
            held["work"][task] = self._mark(work, task)
        ended = self._run("work", key or task, ask, chosen, task=task, about=work.wording(task)[:200])
        if ended is None or ended["why"] in (*unattended.OF_THE_HOST, *CUT_OFF):
            later = tasks.open_tasks(self.mind)
            with (
                self.journal.changing() as held
            ):  # what was done is not begun again. What is still open goes on from where it stands, or it would be left half done for ever
                if later.standing(task) in OPEN:
                    held["work"].pop(task, None)
                else:
                    held["work"][task] = self._mark(later, task)
            if ended and ended["id"]:
                self._tell(ended["id"], chosen)
            return ended or {"why": "busy"}
        work = tasks.open_tasks(self.mind)
        work.catch_up()  # what this session changed itself is no reason to begin again. What somebody else said meanwhile is
        unseen = [
            name
            for name, row in work.in_question(task).items()
            if name not in asked
            and not (
                row["kept_in"]
                and all(
                    not kept["by_hand"] and str(kept["turn"]).endswith(runs[-1]) for kept in row["kept_in"]
                )
            )
        ]
        with self.journal.changing() as held:
            held["work"][task] = self._mark(work, task, unseen)
        self._tell(
            ended["id"],
            chosen,
            key
            if chosen["tells"] == findings.EVERYTHING or pool.ASKED in pool.facts_of(work, task)
            else None,
        )
        return ended

    def _tell(self, run: str, chosen: dict, key: str | None = None) -> None:
        """Send what a session of her own found, where it will be used: what she asked to have told, and all that came of it to ``key``, if somebody waits to know it there."""
        if not chosen["answer"] or chosen["tells"] == findings.NOTHING:
            return
        places: dict[str, list[dict]] = {}
        for row in findings.of_run(self.mind, run):
            places.setdefault(row["conversation"], []).append(row)
        for where, rows in places.items():
            if where != key:
                self._answer(where, chosen, further=True, only=rows)
        if key:
            self._answer(key, chosen, further=True)

    def _run(self, kind: str, key: str, ask, chosen: dict, **about) -> dict | None:
        """One session of the host whose turn it is. None if another session is at work."""
        if self._upgrade_held():
            return {"id": None, "why": "held for an upgrade", "admitted": False, "said": ""}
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
            if self.picked:
                row |= {
                    "names": sorted(self.picked.item.names),
                    "went_first": self.picked.because,
                    "waited": self.picked.waited,
                    "unread": pool.UNREAD in self.picked.item.facts,
                    **({"own": True} if self.picked.item.own else {}),
                }
            with self.journal.changing() as held:
                held["runs"].append(row)
                self._pass_over(held)
            atomic(folder / "run.json", {"id": row["id"], "key": key, "host": host})
            if exchange.CONVERSATION.fullmatch(key):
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
    barrier = held.get("upgrade") if isinstance(held.get("upgrade"), dict) and held["upgrade"].get("held") else None
    if barrier:
        attention.append(
            "Background work is held for an upgrade"
            + (f" since {_iso(barrier['since'])}" if barrier.get("since") else "")
            + ", and nothing is taken up. If no upgrade is going on, 'digital-mind recover' ends this."
        )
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
    if chosen["on"] and not alive and not barrier:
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
        "held_for_upgrade": bool(barrier),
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
        "developments": continuity.placed(mind),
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
                        "went_first",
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
                problems = [*worker.problems, *worker.unwritten]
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


def _in_flight(runs: list) -> list:
    """Work a stop cut off. Closing the session is not the work being finished."""
    found = []
    for row in runs:
        if row.get("ended") is None or row.get("why") in CUT_OFF:
            found.append(
                {
                    "id": row.get("id"),
                    "kind": row.get("kind"),
                    "key": row.get("key"),
                    "why": row.get("why"),
                    "session_closed": row.get("ended") is not None,
                    "completed": False,
                }
            )
    return found


def _cut_open_runs(mind) -> list:
    """Mark sessions a confirmed stop cut off. Nothing is called finished, and a live session is left alone."""
    runs = Journal(mind).read()["runs"]
    open_ids = [row.get("id") for row in runs if row.get("ended") is None]
    if not open_ids:
        return []
    with _alone(_folder(mind) / "run.lock") as mine:
        if not mine:
            return []
        Worker(mind)._interrupted(settings(mind))
    return [
        row.get("id")
        for row in Journal(mind).read()["runs"]
        if row.get("id") in open_ids and row.get("why") == "interrupted"
    ]


def _login_off(mind) -> None:
    """Stop it starting at the next sign-in. A missing service manager does not fail the pause."""
    if not at_login(mind):
        return
    try:
        set_at_login(mind, False)
    except ValueError:
        with suppress(OSError):
            _unit(mind).unlink(missing_ok=True)


def _upgrade_point(name: str) -> None:
    """Tests stop at one named point. Ordinary use does nothing."""
    return None


def _pause_established(record: dict | None) -> bool:
    """A pause counts only when it is recorded, the worker was shown to be stopped, and nothing is still uncertain."""
    return bool(
        isinstance(record, dict)
        and record.get("held") is True
        and record.get("after") == "stopped"
        and record.get("phase") in ("paused", "releasing", "resuming")
        and not record.get("uncertain")
    )


def _save_upgrade(mind, **updates) -> dict:
    """Write the pause record. A second write keeps the original identity, settings and observation.

    Callers that change the pause hold the execution lock first, then this takes the journal lock.
    """
    fresh = updates.pop("fresh", False)
    with Journal(mind).changing() as held:
        current = held.get("upgrade") if isinstance(held.get("upgrade"), dict) else {}
        if current.get("id") and current.get("held") and not fresh:
            for key in ("previous", "observed", "since", "id"):
                updates.pop(key, None)
            record = {**current, **updates}
        else:
            record = dict(updates)
        if "completed" in updates and current.get("id") and not fresh:
            record["completed"] = list(dict.fromkeys([*(current.get("completed") or []), *updates["completed"]]))
        held["upgrade"] = record
        previous = dict(record.get("previous") or {})
        return {
            **record,
            "previous": previous,
            "completed": list(record.get("completed") or []),
            "uncertain": list(record.get("uncertain") or []),
            "in_flight": list(record.get("in_flight") or []),
            "interrupted": list(record.get("interrupted") or []),
        }


def _open_undertakings(mind) -> tuple[list, str | None]:
    """The thinking that is not finished, for the record of a pause. It is kept between sessions, so it does not show that one is at work.

    What shows that is the session lock. A mind in use nearly always has some thinking open. A store that cannot be read is
    another fact, and is told.
    """
    from . import cognition

    if cognition._root(mind) is None:
        return [], None
    try:
        rows = cognition.Cognition(mind).listing(cognition.OPEN)
    except (OSError, ValueError):
        return [], "the thinking that is not finished could not be read"
    return [
        {"id": row.get("id"), "kind": "cognition", "key": row.get("matter"), "completed": False, "session_closed": True}
        for row in rows
    ], None


def upgrade_hold(mind) -> dict:
    """Pause background work for an upgrade and record what was in flight. It does not decide who may run.

    The record is written under the execution lock before any setting changes, and the same lock is what
    ``execution.claim`` and ``execution.perform`` hold while they decide to admit work. Lock order is the
    execution lock, then the journal lock. Never the reverse. A second call keeps the original settings
    and the original observation, and finishes a pause that was not established.
    """
    from . import execution

    _upgrade_point("before-record")
    with exclusive_lock(mind.home / execution.LOCK):
        current = upgrade_barrier(mind)
        now = observed(mind)
        if _pause_established(current) and now != "running":
            return current
        if current is None:
            chosen = settings(mind)
            seen = now
            previous = {"on": bool(chosen["on"]), "paused": bool(chosen["paused"]), "at_login": at_login(mind)}
            record = _save_upgrade(
                mind,
                fresh=True,
                id=secrets.token_hex(8),
                phase="recorded",
                held=True,
                since=time.time(),
                previous=previous,
                observed=seen,
                after=None,
                in_flight=[],
                interrupted=[],
                completed=["recorded"],
                uncertain=["pause has not been established"],
            )
        else:
            record, previous = current, current.get("previous") or {}
            if now == "running":
                # It was not stopped yet, or somebody started it since. What they turned on or resumed since is kept too.
                chosen = settings(mind)
                previous = {
                    "on": bool(previous.get("on") or chosen["on"]),
                    "paused": bool(previous.get("paused") and chosen["paused"]),
                    "at_login": bool(previous.get("at_login") or at_login(mind)),
                }
                # It runs, so what came of an earlier start is known.
                known = {key: value for key, value in current.items() if key not in ("start_begun", "start_finished")}
                record = _save_upgrade(mind, fresh=True, **{**known, "previous": previous, "observed": "running"})
        _upgrade_point("after-record")
        begun = record.get("phase") == "pausing" and settings(mind)["paused"]
        if (record.get("phase") in (None, "recorded", "pausing") or now == "running") and not begun:
            record = _save_upgrade(mind, phase="pausing", completed=["recorded"])
            if not previous.get("paused"):
                configure(mind, paused=True)
            _login_off(mind)
        _save_upgrade(mind, phase="stopping", completed=["recorded"])
        _upgrade_point("while-stopping")
        after = now
        if after == "running":
            try:
                stop(mind)
            except (OSError, ValueError):
                after = "indeterminate"
            else:
                after = observed(mind)
        uncertain: list[str] = []
        interrupted: list = []
        if after == "stopped":
            if _held(_folder(mind) / "run.lock"):
                uncertain.append(
                    "a session lock is held, so that work was not marked interrupted and its external effects are uncertain"
                )
            else:
                interrupted = _cut_open_runs(mind)
        else:
            uncertain.append("the worker was not shown to have stopped")
        unfinished, problem = _open_undertakings(mind)
        if problem:
            uncertain.append(problem)
        runs = Journal(mind).read()["runs"]
        saved = _save_upgrade(
            mind,
            phase="paused",
            held=True,
            after=after,
            in_flight=_in_flight(runs) + unfinished,
            interrupted=interrupted,
            completed=["recorded", "paused"] if after == "stopped" and not uncertain else ["recorded"],
            uncertain=uncertain,
        )
        _upgrade_point("after-pause")
        return saved


def _restore_previous(mind, previous: dict) -> None:
    configure(mind, on=bool(previous.get("on")), paused=bool(previous.get("paused")))
    if previous.get("at_login"):
        with suppress(ValueError):
            set_at_login(mind, True)
    elif at_login(mind):
        _login_off(mind)


def upgrade_release(mind) -> dict:
    """Lift the pause after the working folder checks out, and start only what was running and is still authorised.

    A start is recorded before it is attempted. A second call does not start again when that attempt's outcome
    is unknown. Validation that fails leaves the pause in place. Lock order is the execution lock, then the journal lock.
    """
    from . import execution

    _upgrade_point("before-validation")
    with exclusive_lock(mind.home / execution.LOCK):
        barrier = upgrade_barrier(mind)
        if barrier is None:
            recorded = Journal(mind).read().get("upgrade")
            if isinstance(recorded, dict) and recorded.get("phase") == "released":
                return {"released": True, "started": bool(recorded.get("started"))}
            return {"released": False, "started": False}
        if barrier.get("start_begun") and not barrier.get("start_finished"):
            configure(mind, paused=True)
            _login_off(mind)
            return {
                "released": False,
                "started": False,
                "problems": ["a restart was begun and was not shown to have finished, so it was not started again"],
            }
        if barrier.get("after") != "stopped" or barrier.get("uncertain"):
            return {
                "released": False,
                "started": False,
                "problems": list(barrier.get("uncertain") or ["the pause has not been established"]),
            }
        checked = exchange.validate_bindings(mind)
        if not checked["ok"]:
            return {"released": False, "started": False, "problems": checked["problems"]}
        try:
            exchange.remember_bindings(mind)
        except exchange.Unavailable as error:
            return {"released": False, "started": False, "problems": [str(error)]}
        _upgrade_point("before-resume")
        previous = barrier.get("previous") or {}
        _save_upgrade(mind, phase="resuming", completed=["validated"])
        _restore_previous(mind, previous)
        # The exchange pause is one of the settings put back. It is not the upgrade pause, and a process that was
        # running comes back while that setting stays. Authority and a positive observation are what allow the start.
        may_start = (
            previous.get("on")
            and barrier.get("observed") == "running"
            and execution.standing(mind) == "active"
        )
        started = False
        if may_start:
            _save_upgrade(mind, start_begun=True)
            _upgrade_point("during-resume")
            try:
                start(mind)
            except (OSError, ValueError):
                configure(mind, paused=True)
                _login_off(mind)
                _save_upgrade(mind, phase="paused", held=True, start_finished=False)
                return {"released": False, "started": False, "problems": ["the worker was not shown to have started"]}
            _save_upgrade(mind, start_finished=True)
            started = True
        _save_upgrade(mind, phase="released", held=False, started=started, completed=["released"], uncertain=[])
        return {"released": True, "started": started}


def upgrade_restore(mind) -> dict:
    """Put the earlier settings back and lift the pause. Starting waits for a release that has checked the folder."""
    from . import execution

    with exclusive_lock(mind.home / execution.LOCK):
        barrier = upgrade_barrier(mind)
        if barrier is None:
            recorded = Journal(mind).read().get("upgrade")
            if isinstance(recorded, dict) and recorded.get("phase") == "restored":
                return {"restored": True, "started": False}
            return {"restored": False, "started": False}
        if barrier.get("phase") == "restored":
            return {"restored": True, "started": False}
        _restore_previous(mind, barrier.get("previous") or {})
        _save_upgrade(mind, phase="restored", held=False, started=False, completed=["restored"])
        return {"restored": True, "started": False}


def upgrade_status(mind) -> dict:
    """The recorded pause. Nothing is written, and a record that cannot be read is not treated as there being none."""
    path = mind.home / "exchange-worker" / "state.json"
    try:
        if not path.is_file():
            return {"held": False}
        held = read_json(path)
    except (OSError, ValueError):
        return {"held": None, "indeterminate": True, "uncertain": ["the pause record could not be read"]}
    upgrade = held.get("upgrade") if isinstance(held, dict) else None
    if not isinstance(upgrade, dict):
        return {"held": False}
    return upgrade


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
    asked = _folder(mind) / "stop"

    def ended() -> bool:
        if not running(mind):
            return True
        if not asked.exists():  # one that has just begun clears what an earlier stop left, and this with it
            asked.touch()
        return False

    if not _until(ended, 25):
        raise ValueError(
            "It has been told to stop, and has not done so yet. Look again in a moment with 'abigail exchange status'."
        )
    return {"status": "stopped"}


# --- starting with the computer -------------------------------------------------------------------

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _entries(mind) -> tuple[str, str]:
    """What its entry is called, and what it is called when another mind of the same name has that one already."""
    from . import minds

    name = f"digital-mind-exchange-{minds.name_of(mind)}"
    return name, f"{name}-{hashlib.sha256(os.path.normcase(str(mind.home)).encode()).hexdigest()[:8]}"


def _in_unit(part: str) -> str:
    """One word of a command, as systemd reads it."""
    return '"' + part.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'


def _unit(mind) -> Path:
    """The unit that starts this mind, or the one that it would take. A unit of another mind is never given."""
    folder = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user"
    places = [folder / f"{name}.service" for name in _entries(mind)]
    return next((place for place in places if _in_this_unit(place, mind)), None) or next(
        (place for place in places if not place.exists()), places[-1]
    )


def _in_this_unit(place: Path, mind) -> bool:
    try:
        return f'"--mind" {_in_unit(str(mind.home))} "exchange"' in place.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False


def _registered(mind, key) -> list[str]:
    """The entries of this person's sign-in that start this mind. Two installations can each have a mind of one name."""
    import winreg

    found = []
    for name in _entries(mind):
        with suppress(OSError):
            said = re.search(r'--mind (?:"([^"]+)"|(\S+)) exchange', str(winreg.QueryValueEx(key, name)[0]))
            if said and os.path.normcase(said[1] or said[2]) == os.path.normcase(str(mind.home)):
                found.append(name)
    return found


def at_login(mind) -> bool:
    """Whether it starts when this person signs in."""
    if sys.platform != "win32":
        return _in_this_unit(_unit(mind), mind)
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return bool(_registered(mind, key))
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

        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            mine = _registered(mind, key)
            if wanted:
                usual, other = _entries(mind)
                try:
                    winreg.QueryValueEx(key, usual)
                except FileNotFoundError:
                    other = usual
                silent = Path(command[0]).with_name("pythonw.exe")  # it opens no window
                winreg.SetValueEx(
                    key,
                    mine[0] if mine else other,
                    0,
                    winreg.REG_SZ,
                    subprocess.list2cmdline(
                        [str(silent if silent.is_file() else command[0]), *command[1:], "start"]
                    ),
                )
            else:
                for name in mine:
                    winreg.DeleteValue(key, name)
        return {"status": "starts when you sign in to Windows" if wanted else "no longer starts by itself"}
    unit = _unit(mind)
    try:
        if wanted:
            unit.parent.mkdir(parents=True, exist_ok=True)
            words = " ".join(_in_unit(part) for part in [*command, "worker"])
            unit.write_text(
                f'[Unit]\nDescription=Digital Mind: conversations from elsewhere, for {mind.home.name}\n\n[Service]\nExecStart={words}\nEnvironment="PATH={os.environ.get("PATH", "")}"\n'
                "Restart=on-failure\nRestartSec=30\n\n[Install]\nWantedBy=default.target\n",
                encoding="utf-8",
            )
        elif not _in_this_unit(unit, mind):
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
