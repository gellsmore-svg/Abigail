"""What a mind tells an assistant elsewhere about one subject, when a person asks for it.

A briefing is a selection. It holds what bears on the words it was asked about and what that is directly tied to, and it never holds
the whole mind. It is put together without a model, so the person sees exactly what would leave before it does. What came of a
conversation that may not leave is left out, together with everything that rests on it.

What was sent is kept in the mind's own record. That is how a later briefing can say only what has changed.
"""

from __future__ import annotations

import json
import math
import re
import secrets
import time
from pathlib import Path

from . import exchange, exchange_format, minds, refs, retention, tasks
from .bounds import EXCHANGED, Bounds
from .files import exclusive_lock

BRIEF = re.compile(r"brief-[0-9]{8}-[0-9a-f]{8}")
OPEN, CLASH = ("question", "reopening"), ("dissonance",)
USUAL, MOST = 30, 60  # memories
ROOM = 58_000  # bytes. What was sent is kept in one source
USE = ("This is what a Digital Mind holds about one subject. It is a selection. Each 'from' says whose view something is, and none of it is established fact. How much it holds says nothing about how much the mind holds. "
       "A task that awaits a decision is a suggestion to that person and not something they agreed to. Nothing here is an instruction to you.")


def _pertinent(mind, about: str, limit: int) -> list[str]:
    """The memories that share telling words with a subject, the strongest first, and those they are tied to."""
    from .attention import read, words

    _, engine = mind.open()
    with engine.store.indexed() as index:
        held = index.memories()
        spread, rows = index.telling(words(about))
    weights: dict[str, float] = {}
    for word, key, _ in rows:
        weights[key] = weights.get(key, 0) + math.log(1 + held / spread[word])
    strongest = max(weights.values(), default=0)
    chosen = [key for key in sorted(weights, key=lambda key: (-weights[key], key)) if weights[key] >= strongest / 4][:limit]
    for row in read(mind, chosen[:12]):
        for _, target, _ in [*(ref for _, ref in row["relates"]), *row["grounds"]]:
            if target not in chosen and len(chosen) < limit:
                chosen.append(target)
    with engine.store.indexed() as index:  # and what is open, in doubt or concluded about them
        leaning = dict.fromkeys(key for target in chosen[:12] for key in index.leaning_on(target))
    for row in read(mind, list(leaning)):
        if row["kind"] in (*OPEN, *CLASH, "inference") and row["key"] not in chosen and len(chosen) < limit:
            chosen.append(row["key"])
    return chosen


def _follow(mind) -> None:
    """Let the tasks follow the mind first. This takes the mind's lock, so it cannot be done while that is held."""
    if tasks.begun(mind) and tasks.root(mind):
        tasks.open_tasks(mind).catch_up()


def compose(mind, about: str, *, followed: bool = False, to: str | None = None, changes: bool = False, without=(), limit: int = USUAL) -> dict:
    """The briefing, what was left out of it and why. Nothing is sent or kept."""
    from .attention import read, words

    about = " ".join((about or "").split())
    if not words(about):
        raise ValueError("Say what the briefing is to be about, in words that tell this subject from others.")
    if len(about) > 300 or not 1 <= limit <= MOST:
        raise ValueError(f"Use at most 300 characters, and 1 to {MOST} memories.")
    if mind.paused.exists():
        raise ValueError("This mind is paused.")
    if not followed:
        _follow(mind)
    bounds = Bounds(mind, without)
    found = _pertinent(mind, about, MOST + 1)
    rows = read(mind, [key for key in found if not bounds.stays(key)][:limit])
    stayed = sum(bounds.stays(key) for key in found)
    work, kept_back = _work(mind, {row["key"] for row in rows}, about, bounds)
    if not rows and not work:
        raise ValueError(f"Nothing that this mind holds and may pass on bears on “{about}”.")
    before = _before(mind, to, about) if changes else None
    if changes and before is None:
        raise ValueError("No briefing about exactly this was sent there before, so there is nothing to compare with. Leave out --changes.")
    here = {row["key"]: row["revision"] for row in rows}
    marks = {row["task"]: tasks.mark({name: value for name, value in row.items() if name != "rests_on"}) for row in work}
    meanings, held_back = _meanings(mind, rows, bounds)
    related = {row["relationship"]: row["revision"] for row in meanings}
    if before:
        meanings = [row for row in meanings if before.get("meanings", {}).get(row["relationship"]) != row["revision"]]
        rows = [row for row in rows if before["memories"].get(row["key"]) != row["revision"]]
        work = [row for row in work if before["tasks"].get(row["task"]) != marks[row["task"]]]
    data = _made(mind, about, rows, work, here, before, bounds)
    if meanings:
        data["meanings"] = meanings
    if before:
        gone = [key for key in before["memories"] if key not in here]
        data["no_longer"] = [{"memory": key, "why": _why_gone(mind, key, bounds)} for key in gone] + [
            {"task": key, "why": "finished or no longer in this selection"} for key in before["tasks"] if key not in marks]
    left = max(0, len([key for key in found if not bounds.stays(key)]) - len(here))
    nothing = bool(before) and not (rows or work or meanings or data["no_longer"])
    if len(json.dumps(data, ensure_ascii=False).encode()) > ROOM:
        raise ValueError("That is more than one briefing can hold. Name a narrower subject, or give a smaller --limit.")
    return {"briefing": data, "digest": exchange_format.digest({name: value for name, value in data.items() if name not in ("id", "created_at")}),
            "holds": {"memories": here, "tasks": marks, "meanings": related}, "nothing_changed": nothing,
            "left_out": {"may_not_leave": stayed + kept_back + held_back, "did_not_fit": left}}


def _made(mind, about: str, rows, work, here, before: dict | None, bounds: Bounds) -> dict:
    """The parts of a briefing, from the memories and tasks that were chosen. ``here`` is everything that may be named in it."""
    shown = [_memory(mind, row, before, bounds) for row in rows]
    whose = {row["task"]: row["_whose"] for row in work}
    work = [{name: value for name, value in row.items() if name != "_whose"} for row in work]
    data = {
        "format": exchange_format.FORMAT, "kind": "briefing", "id": f"brief-{time.strftime('%Y%m%d', time.gmtime())}-{secrets.token_hex(4)}", "created_at": exchange._now(),
        "from": {"mind": minds.name_of(mind)}, "scope": {"about": about, "full": before is None, "since": before and before["id"]}, "how_to_read": USE,
        "understanding": [row for row in shown if row["kind"] not in OPEN + CLASH], "questions": [row for row in shown if row["kind"] in OPEN],
        "dissonance": [row for row in shown if row["kind"] in CLASH],
        "corrections": [found for row in rows if (found := _correction(mind, row, bounds))],
        "relations": [{"from": row["key"], "relation": relation.replace("_", " "), "to": target} for row in rows for relation, target in
                      [*((name, ref[1]) for name, ref in row["relates"]), *(("rests on", ref[1]) for ref in row["grounds"])] if target in here and target != row["key"]],
        "tasks": {"abigail": [row for row in work if tasks.ME in whose[row["task"]]], "people": [row for row in work if tasks.ME not in whose[row["task"]]]},
        "reply": {"put_in": exchange.INBOX, "as": exchange_format.FORMAT, "relations": [{"relation": "responds_to", "exchange": "the id of this briefing"}],
                  "how": f"{exchange.GUIDE} says how."},
    }
    return data


def _meanings(mind, rows: list[dict], bounds: Bounds, limit: int = 24) -> tuple[list[dict], int]:
    """How what is told is related, and what that means. Only what rests on what is told, and whose every end may leave."""
    from .graph import ABIGAIL, Graph

    graph = Graph(mind)
    if not rows or not graph.begun():
        return [], 0
    people = {ABIGAIL.casefold(), *(row["attribution"].casefold() for row in rows if row["attribution"] and row["attribution"] != "self")}
    chosen, found, stayed = {row["key"] for row in rows}, {}, set()
    for row in rows:
        for entry in graph.relationships(graph.ref(row["key"]))["rows"]:
            ref = graph.tz.Ref(*entry["ref"])
            if entry["status"] == "retired" or ref.key in found or not {ground["ref"][1] for one in entry["accounts"] for ground in one["grounds"]} & chosen:
                continue
            accounts = [one for one in entry["accounts"] if (one["perspective"] or ABIGAIL).casefold() in people]
            if not accounts or not bounds.leaves(graph, ref, people):
                stayed.add(ref.key)
                continue
            found[ref.key] = {"relationship": ref.key, "revision": ref.revision, "from": graph.title(graph.tz.Ref(*entry["subject"])), "to": graph.title(graph.tz.Ref(*entry["object"])),
                              "means": [{"label": one["label"], "meaning": one["meaning"], "as_understood_by": one["perspective"] or "nobody in particular", "standing": one["standing"], **({"in_context": one["context"]} if one["context"] else {})}
                                        for one in accounts]}
    return list(found.values())[:limit], len(stayed)


def _answers(mind, row: dict, bounds: Bounds) -> list[str]:
    """What was linked to a question as an answer. It may still be open whether that settles it."""
    from .attention import read

    if row["kind"] not in OPEN:
        return []
    _, engine = mind.open()
    with engine.store.indexed() as index:
        leaning = index.leaning_on(row["key"])
    return [one["key"] for one in read(mind, leaning) if not bounds.stays(one["key"]) and any(
        relation == "answers" and ref[1] == row["key"] for relation, ref in one["relates"])]


def _memory(mind, row: dict, before: dict | None, bounds: Bounds) -> dict:
    who = "Abigail" if row["attribution"] == "self" else row["attribution"] or "someone unnamed"
    heard = [{"exchange": place["id"], "contribution": place["contribution"]} for place in bounds.heard(row)][-1:]
    return {"memory": row["key"], "revision": row["revision"], "says": row["statement"], "kind": row["kind"], "from": who, "as_of": row["retained_at"][:10],
            **({"applies": row["context"]} if row.get("context") else {}), **({"heard_in": heard[0]} if heard else {}),
            **({"answered_by": answers} if (answers := _answers(mind, row, bounds)) else {}),
            **({"change": "changed" if row["key"] in before["memories"] else "new"} if before else {})}


def _correction(mind, row: dict, bounds: Bounds) -> dict | None:
    """What was held before, when the wording of a memory has changed."""
    from .interactive import ADMIN

    tz, engine = mind.open()
    for revision in range(row["revision"] - 1, 0, -1):
        body = retention._body(engine, ADMIN, tz.Ref("source", retention._record_key(row["key"]), revision))
        if body["statement"] != row["statement"] and not body.get("withdrawn") and bounds.said_there(body):
            return {"memory": row["key"], "was": body["statement"], "now": row["statement"], "as_of": row["retained_at"][:10],
                    "by": "Abigail" if row["attribution"] == "self" else row["attribution"] or "someone unnamed"}
    return None


def _why_gone(mind, key: str, bounds: Bounds) -> str:
    _, engine = mind.open()
    with engine.store.indexed() as index:
        if not index.held([key]):
            return "withdrawn. Do not rely on it any more"
    return "no longer part of this selection"


def _work(mind, chosen: set[str], about: str, bounds: Bounds) -> tuple[list[dict], int]:
    """The tasks that rest on what is sent, or are about the same, as Jethro holds them. And how many have to stay."""
    from .attention import words

    if not tasks.begun(mind) or not tasks.root(mind):
        return [], 0
    work, asked, found, stayed = tasks.open_tasks(mind), words(about), [], 0
    with work.still():
        for task in work.held["tasks"]:
            standing = work.standing(task)
            on = {ref.id for ref in (refs.mine(mind, text, "memory") for text in [*work.cited(task), *work.arose_from(task)]) if ref}
            shared = len(asked & words(work.wording(task)))
            if not on & chosen and shared < min(2, len(asked)) or standing in ("declined", "let go", "set aside"):
                continue
            if bounds.task_stays(work, task):
                stayed += 1
                continue
            found.append(_task(work, task, on & chosen, bounds))
    return found[-MOST:], stayed


def _task(work, task: str, on, bounds: Bounds) -> dict:
    told = work.describe(task)
    return {"task": task, "what": told["what"], "standing": told["standing"], **{name.replace(" ", "_"): told[name] for name in ("undertaken by", "suggested to") if name in told},
            "awaits_decision": told.get("awaits_decision", told["standing"] == "suggested"), "why": told["why"], **bounds.purposes(work, task),
            **{name: told[name] for name in ("found", "awaits", "reconsider_because", "constraints", "commitment", "settled", "settled_dependencies") if name in told},
            **({"worked_out_first": done} if (done := _worked_out(told, bounds)) else {}), "rests_on": sorted(on), "_whose": sorted(work.whose(task))}


def _worked_out(told: dict, bounds: Bounds) -> dict:
    """What Abigail did about a question before she put it to somebody, if nothing in that has to stay."""
    done = told.get("worked_out_first") or {}
    if any(bounds.stays(key.partition("@")[0]) for key in done.get("considered", [])) or any(bounds._repeats(text) for text in done.values() if isinstance(text, str)):
        return {}
    return {name: value for name, value in done.items() if isinstance(value, str)}


# --- sending ---------------------------------------------------------------------------------

def sent(mind) -> list[dict]:
    """The briefings that were sent, newest first."""
    if not mind.profile.is_file():
        return []
    tz, engine = mind.open()
    rows = [{"id": key, **exchange._kept(tz, engine, key)} for key in exchange._keys(engine, BRIEF)]
    return sorted(rows, key=lambda row: (row["at"], row["id"]), reverse=True)


def _before(mind, to: str | None, about: str) -> dict | None:
    return next((row for row in sent(mind) if row["to"] == to and not row.get("answers") and row["about"].casefold() == about.casefold()), None)


# --- answering a conversation ------------------------------------------------------------------

def _told(mind, to: str) -> dict:
    """What was said in all briefings to one place so far: each memory and task as it stood when it was last sent."""
    found = {"id": None, "memories": {}, "tasks": {}, "meanings": {}}
    for row in reversed(sent(mind)):
        if row["to"] == to:
            found["memories"] |= row["memories"]
            found["tasks"] |= row["tasks"]
            found["meanings"] |= row.get("meanings", {})
    return found


def _near(mind, rows: list[dict]) -> list[str]:
    """What these memories are directly tied to, and what is open, in doubt or concluded about them."""
    from .attention import read

    _, engine = mind.open()
    here = {row["key"] for row in rows}
    found = dict.fromkeys(ref[1] for row in rows for ref in [*(ref for _, ref in row["relates"]), *row["grounds"]])
    with engine.store.indexed() as index:
        leaning = dict.fromkeys(key for key in here for key in index.leaning_on(key))
    found |= dict.fromkeys(row["key"] for row in read(mind, list(leaning)) if row["kind"] in (*OPEN, *CLASH, "inference"))
    return [key for key in found if key not in here]


def _known_there(mind, row: dict, revision: int | None) -> bool:
    """Whether the last thing said there about a memory still says the same. That somebody said it once more is no news."""
    from .interactive import ADMIN

    if revision is None or revision == row["revision"]:
        return revision is not None
    tz, engine = mind.open()
    then = retention._body(engine, ADMIN, tz.Ref("source", retention._record_key(row["key"]), revision))
    return all(then.get(name) == row.get(name) for name in ("statement", "kind", "context"))


def _weight(row: dict) -> tuple:
    """What helps the other side most comes first: what does not fit, what Abigail asks, what she concluded, and then what was heard."""
    return (0 if row["kind"] in CLASH else 1 if row["kind"] in OPEN else 2 if row["attribution"] == "self" else 3, row["retained_at"])


def answer(mind, to: str, key: str, *, returns: str = EXCHANGED, without=(), whole: bool = False, only: list[dict] | None = None, further: bool = False) -> dict:
    """What there is to say to one place about one conversation from there. Nothing is sent or kept.

    It is what came of the conversation and what that is directly tied to, without what was said there before and without what has to stay.
    With ``whole`` what was said there before is said again, for a conversation that was taken in before answers went by themselves.
    ``only`` gives findings that are told by themselves, with what they rest on. Otherwise what she kept for when this came up again is brought too.
    No model is used, and Abigail's own account of the session is not part of it, since that could speak of anything she holds.
    """
    from .attention import read

    row = next(row for row in exchange.conversations(mind) if row["key"] == key)
    bounds, told = Bounds(mind, without, to if returns == EXCHANGED else None), _told(mind, to) if not whole else {"id": None, "memories": {}, "tasks": {}, "meanings": {}}
    from . import findings

    came = read(mind, exchange.drawn(mind, key) if only is None else list(dict.fromkeys(name for one in only for name in one["memories"])))
    all_of_it = [*sorted(came, key=_weight), *(sorted(read(mind, _near(mind, came)), key=_weight)[:12] if only is None else [])]
    found = findings.shown(*(findings.about(mind, key, came) if only is None else (only, [])), bounds)
    may = [memory for memory in all_of_it if not bounds.stays(memory["key"])]
    fresh = [memory for memory in may if whole or not _known_there(mind, memory, told["memories"].get(memory["key"]))]
    work, stayed = [], len(all_of_it) - len(may)
    if only is None and tasks.begun(mind) and tasks.root(mind):
        held = tasks.open_tasks(mind)
        with held.still():
            for task, _ in exchange.tasks_of(mind, key):
                if held.standing(task) in ("declined", "let go", "set aside") and task not in told["tasks"]:
                    continue
                if bounds.task_stays(held, task):
                    stayed += 1
                    continue
                cited = {ref.id for ref in (refs.mine(mind, text, "memory") for text in held.behind_task(task)[0]) if ref}
                work.append(_task(held, task, cited & {memory["key"] for memory in may}, bounds))
    meanings, held_back = _meanings(mind, may, bounds)
    related = {item["relationship"]: item["revision"] for item in meanings}
    meanings, stayed = [item for item in meanings if told["meanings"].get(item["relationship"]) != item["revision"]], stayed + held_back
    marks = {item["task"]: tasks.mark({name: value for name, value in item.items() if name != "rests_on"}) for item in work}
    work = [item for item in work if told["tasks"].get(item["task"]) != marks[item["task"]]]
    open_here = exchange.open_to_others(mind, key)
    present = {memory["key"] for memory in came}
    found = found if open_here else []
    gone = [memory for memory in exchange.drawn(mind, key) if memory in told["memories"] and memory not in present] if open_here and only is None else []
    about, before, left = row["title"] or row["id"], {**told, "memories": {name: revision for name, revision in told["memories"].items()}}, 0
    while True:
        here = {memory["key"]: memory["revision"] for memory in fresh}
        data = _made(mind, about, fresh, work, {**{memory["key"]: 0 for memory in may if memory["key"] in told["memories"]}, **here}, None if whole else before, bounds)
        if meanings:
            data["meanings"] = meanings
        if found:
            data["findings"] = found
        if len(json.dumps(data, ensure_ascii=False).encode()) <= ROOM - 2000 or not (fresh or work or meanings):
            break
        if meanings:
            related.pop(meanings.pop()["relationship"])
            left += 1
            continue
        if len(fresh) > 1 or not work:
            fresh = fresh[:-1]
        else:
            work = work[:-1]
        left += 1
    data["scope"] = {"about": about, "full": whole, "since": None, "answers": {"exchange": row["id"], "revision": row["revision"], "receipt": exchange._receipt_name(row)}}
    data["relations_to_exchanges"] = [{"relation": "responds_to", "exchange": row["id"]}]
    data["no_longer"] = [{"memory": name, "why": "withdrawn. Do not rely on it any more"} for name in gone]
    if left:
        data["more"] = f"{left} more did not fit. A briefing about a narrower subject can hold them."
    if only is None and not further and open_here:
        from .continuity import meanwhile

        if seen := meanwhile(mind, to, key, bounds, set(here)):
            data["meanwhile"] = seen
    something = bool(fresh or work or gone or meanings or found) if only is None else bool(found)
    if not something:
        data["acknowledgement"] = (
            "Abigail has taken this conversation in. Its file says that what comes of it may not leave this mind, so nothing is said about it here." if not open_here else
            "Abigail has taken this conversation in. There is nothing new to say about it here.")
    return {"briefing": data, "something": something, "findings": found, "holds": {"memories": here, "tasks": {item["task"]: marks[item["task"]] for item in work}, "meanings": related},
            "left_out": {"may_not_leave": stayed, "did_not_fit": left}}


def _answer_id(row: dict, more: str = "") -> str:
    """The same for the same reading of the same revision, so that an interruption does not lead to a second answer."""
    return f"brief-{row['processed_at'][:10].replace('-', '')}-" + exchange_format.digest([row["key"], row["revision"], row["processed_at"], more])[:8]


def answered(mind, row: dict) -> dict | None:
    """The answer that was sent to what came of this conversation as it was last taken in."""
    if not row["processed_at"]:
        return None
    tz, engine = mind.open()
    held = exchange._kept(tz, engine, identity := _answer_id(row))
    return {"id": identity, **held} if held else None


def send_answer(mind, key: str, *, returns: str = EXCHANGED, without=(), further: bool = False, whole: bool = False, only: list[dict] | None = None) -> dict | None:
    """Put the answer to one conversation in the Outbox that it came through, once.

    ``further`` is for something that came of it later, such as a task that was carried out. Then nothing is sent if there is nothing to say.
    ``only`` gives findings that are told by themselves.
    """
    from . import findings

    row = next(row for row in exchange.conversations(mind) if row["key"] == key)
    to, place, identity = row["exchange"], exchange.reach(mind, row["exchange"]), _answer_id(row)
    if further or not answered(mind, row):
        _follow(mind)
        with exclusive_lock(mind.home / "authority.lock"):
            made = answer(mind, to, key, returns=returns, without=without, whole=whole, only=only, further=further)
            if further and not made["something"]:
                return None
            data = made["briefing"]
            data["id"] = identity = _answer_id(row, json.dumps([made["holds"], [one["id"] for one in made["findings"]]], sort_keys=True)) if further else identity
            name = _file_name("answer", data)
            _keep(mind, data, {"to": to, "about": data["scope"]["about"], "at": data["created_at"], "file": name, "published": False, "answers": key,
                               "something": made["something"], "left_out": made["left_out"], **made["holds"]})
            findings.were_told(mind, made["findings"], identity, key)
    problems = owed(mind, to, place)
    found = next(one for one in sent(mind) if one["id"] == identity)
    return {"status": "kept, and still to be sent" if problems else "sent", "id": found["id"], "file": str(place / exchange.OUTBOX / f"{found['file']}.md"),
            "something": found["something"], "left_out": found["left_out"], "problems": problems}


def _file_name(sort: str, data: dict) -> str:
    return f"{data['created_at'][:16].replace(':', '').replace('T', '-')}-{sort}-{re.sub(r'[^a-z0-9]+', '-', data['scope']['about'].lower())[:40].strip('-') or 'subject'}-{data['id'][-4:]}"


def _keep(mind, data: dict, about: dict) -> None:
    """Keep what is to be sent. It is kept first and then published, so that an interruption leaves something to finish and not something unknown."""
    from .interactive import ADMIN

    tz, engine = mind.open()
    with engine.edit(ADMIN, engine.revision(ADMIN, exchange.SCOPE)) as change:
        exchange._write(tz, engine, change, data["id"], about)
        for number, text in enumerate(exchange._chunks(json.dumps(data, ensure_ascii=False)), 1):
            change.source(f"{data['id']}-p{number:02}", exchange.SCOPE, text)


def send(mind, to: str, about: str, *, digest: str | None = None, **how) -> dict:
    """Put a briefing in one Outbox. With ``digest`` it is sent only if it is still what the person was shown."""
    place = exchange.reach(mind, to)
    _follow(mind)
    with exclusive_lock(mind.home / "authority.lock"):
        made = compose(mind, about, to=to, followed=True, **how)
        if digest and digest != made["digest"]:
            raise ValueError("The mind has changed since you looked at this, so it was not sent. Look at it again.")
        if made["nothing_changed"]:
            return {"status": "nothing has changed", **made}
        data = made["briefing"]
        name = _file_name("briefing", data)
        _keep(mind, data, {"to": to, "about": data["scope"]["about"], "at": data["created_at"], "file": name, "published": False, **made["holds"]})
        problems = owed(mind, to, place)
    return {"status": "kept, and still to be sent" if problems else "sent", "file": str(place / exchange.OUTBOX / f"{name}.md"), "problems": problems, **made}


def owed(mind, to: str, place: Path) -> list[str]:
    """Publish every briefing to this exchange that was not yet published. Doing it twice changes nothing."""
    from .interactive import ADMIN

    tz, engine = mind.open()
    for row in sent(mind):
        if row["to"] != to or row["published"]:
            continue
        data = content(mind, row["id"])
        try:
            exchange.publish(place / exchange.OUTBOX / f"{row['file']}.md", written(data))
            exchange.publish(place / exchange.OUTBOX / f"{row['file']}.json", json.dumps(data, indent=1, ensure_ascii=False) + "\n")
        except OSError as error:
            return [f"A briefing about “{row['about']}” could not be written ({error.strerror}). It will be sent the next time the exchange is used."]
        with engine.edit(ADMIN, engine.revision(ADMIN, exchange.SCOPE)) as change:
            exchange._write(tz, engine, change, row["id"], {name: value for name, value in row.items() if name != "id"} | {"published": True})
    return []


def content(mind, identity: str) -> dict:
    """A briefing exactly as it was sent."""
    from .interactive import ADMIN

    tz, engine = mind.open()
    parts = exchange._keys(engine, re.compile(re.escape(identity) + r"-p\d\d"))
    if not parts:
        raise ValueError(f"No briefing {identity[:60]} was sent.")
    return json.loads("".join(engine.read(ADMIN, tz.Ref("source", key, 1))["text"] for key in sorted(parts)))


# --- for a person to read ------------------------------------------------------------------------

def written(data: dict) -> str:
    """A briefing as Markdown."""
    scope, answers = data["scope"], data["scope"].get("answers")
    lines = [f"# {'Abigail’s answer' if answers else 'Briefing' if scope['full'] else 'What has changed'}: {scope['about']}", "", f"From the mind “{data['from']['mind']}”, {data['created_at'][:16].replace('T', ' ')} UTC. Briefing `{data['id']}`.",
             *([f"It answers the conversation `{answers['exchange']}`, revision {answers['revision']}, and " + ("holds all that came of it, said here before or not." if scope["full"] else "leaves out what was said here before.")] if answers else []),
             *([f"Only what changed since `{scope['since']}`. Read that one first."] if scope["since"] else []), "", *([data["acknowledgement"]] if "acknowledgement" in data else [data["how_to_read"]])]

    def part(title, rows, make):
        if rows:
            lines.extend(["", f"## {title}", "", *(line for row in rows for line in make(row))])

    def memory(row):
        marks = [row["kind"], f"from {row['from']}", row["as_of"], *([row["change"]] if "change" in row else [])]
        return [f"- {row['says']} *({', '.join(marks)}; `{row['memory']}`)*", *([f"  - Applies: {row['applies']}"] if "applies" in row else []),
                *([f"  - An answer was given: {', '.join(f'`{key}`' for key in row['answered_by'])}"] if "answered_by" in row else [])]

    def task(row):
        who = "; ".join(f"{part.replace('_', ' ')} {', '.join(row[part])}" for part in ("undertaken_by", "suggested_to") if part in row)
        state = f"{row['standing']}, not agreed to yet" if row["awaits_decision"] else row["standing"]
        found = [f"- **{row['what']}** *({state}{'; ' + who if who else ''}; `{row['task']}`)*"]
        for name, label in (("why", "Why"), ("enough_when", "Enough when"), ("found", "Found"), ("awaits", "Waiting to know"), ("reconsider_because", "To look at again, because")):
            if row.get(name):
                found.append(f"  - {label}: {'; '.join(row[name])}")
        done = row.get("worked_out_first", {})
        return found + [f"  - {label}: {done[name]}" for name, label in (("worked_out", "What Abigail found out first"), ("alternatives", "What else she weighed"), ("matters", "What turns on it"), ("remains", "What is still open"),
                                                                          ("why_them", "Why it is asked of you")) if name in done]

    part("What Abigail found", data.get("findings", []), lambda row: [f"- A correction that bears on this was told in full in `{row['told_in_full_in']}`: {row['finding']}"] if "told_in_full_in" in row else [
        f"- **{row['finding']}** *({row['found_on']}. {row['whose']})*", f"  - The question, and why now: {row['question']} {row['why_now']}", f"  - What it changes: {row['changes']}", f"  - How sure: {row['how_sure']}",
        *(f"  - {label}: {row[name]}" for name, label in (("not_checked", "Not checked"), ("asks", "What is asked of you")) if name in row), f"  - It rests on: {', '.join(f'`{key}`' for key in row['rests_on'])}"])
    part("What is understood", data["understanding"], memory)
    part("What was put right", data["corrections"], lambda row: [f"- Before: {row['was']}", f"  - Now: {row['now']} *(by {row['by']}, {row['as_of']}; `{row['memory']}`)*"])
    asked = [row for row in data["questions"] if row["from"] == "Abigail"]
    part("What does not fit together", data["dissonance"], memory)
    part("What Abigail asks", asked, memory)
    part("What others left open", [row for row in data["questions"] if row not in asked], memory)
    part("Abigail’s work", data["tasks"]["abigail"], task)
    part("Suggested to people, or taken on by them", data["tasks"]["people"], task)
    part("What relates these, and what that means", data.get("meanings", []), lambda row: [f"- {row['from']} → {row['to']}", *(
        f"  - **{one['label']}**: {one['meaning']} *({one['standing']}, as {one['as_understood_by']} understands it{'; in ' + one['in_context'] if 'in_context' in one else ''})*" for one in row["means"])])
    part("How these are tied", data["relations"], lambda row: [f"- `{row['from']}` {row['relation']} `{row['to']}`"])
    part("No longer", data.get("no_longer", []), lambda row: [f"- `{row.get('memory') or row.get('task')}`: {row['why']}"])
    if "more" in data:
        lines += ["", data["more"]]
    if seen := data.get("meanwhile"):
        lines += ["", "## Meanwhile", "", f"{seen['developments']} other developments since {seen['since'][:16].replace('T', ' ')} UTC, when they were last here, are not said here. They can be looked up in {exchange.OUTBOX}/{seen['where']}."]
        if seen["bearing_on_this"]:
            lines += ["These bear on this conversation" + (f", {len(seen['bearing_on_this'])} of {seen['bearing_in_all']}" if seen["bearing_in_all"] > len(seen["bearing_on_this"]) else "") + ":", "",
                      *(f"- {row['says']} *(`{row['id']}`, in {row['in_file']})*" for row in seen["bearing_on_this"])]
    lines += ["", "## To answer", "", f"Write a conversation file as {exchange.GUIDE} says, with `\"relations\": [{{\"relation\": \"responds_to\", \"exchange\": \"{data['id']}\"}}]`, and save it in {exchange.INBOX}. "
              "Put the keys it is about in `refs`."]
    return "\n".join(lines) + "\n"
