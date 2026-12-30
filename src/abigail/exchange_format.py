"""The file in which a conversation held elsewhere reaches a mind: ``abigail.exchange/1``.

One JSON object, or a Markdown or text file with that object in a fenced block. ``data/exchange-guide.md`` explains it to an
assistant that writes one, and ``data/exchange.schema.json`` says the same to a program. This module decides.

Whatever is wrong is said all at once and in plain words, because the writer is often an assistant that will try again. What is
not known is left out or null. Nothing here fills it in.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from importlib.resources import files

FORMAT = "abigail.exchange/1"
KINDS = {
    "transcript": "every word as it was said or typed",
    "excerpt": "exact words, with other words around them left out",
    "summary": "an account of what was said, in the words of whoever wrote the account",
    "inference": "a conclusion that nobody stated, from whoever drew it",
}
EXACT = ("transcript", "excerpt")
ROLES = ("human", "assistant", "other")
RELATIONS = ("continues", "corrects", "responds_to", "refers_to")
LARGEST = 1_200_000  # bytes in a file
MOST, LONGEST = 1000, 20_000  # contributions, and characters in one of them
KNOWN = {
    "": {"format", "kind", "id", "revision", "created_at", "to", "source", "conversation", "participants", "contributions", "relations", "boundaries"},
    "to": {"mind", "domain"},
    "source": {"platform", "channel", "model", "url", "written_by"},
    "conversation": {"id", "title", "started_at", "ended_at"},
    "participants": {"id", "name", "role"},
    "contributions": {"id", "by", "kind", "text", "at", "message_id", "about", "refs"},
    "relations": {"relation", "exchange", "revision", "contribution", "note"},
    "boundaries": {"may_leave_this_mind", "note"},
}
HER = "Abigail"  # how a file names the mind that it is for, among those who took part


class NotAnExchange(ValueError):
    """A file that cannot be taken in, with every reason."""

    def __init__(self, problems: list[str], data=None):
        super().__init__(" ".join(problems))
        self.problems = problems
        self.data = data if isinstance(data, dict) else {}


class Incomplete(ValueError):
    """A file that ends too early, as one does while it is still arriving."""


def read(raw: bytes, name: str = "") -> dict:
    """The JSON object in a file. Assistants often wrap it in a fence or a sentence, and that is allowed for."""
    if name.lower().endswith((".gdoc", ".gsheet", ".gslides")):
        raise NotAnExchange(["This is a link to a Google document and not a file with the text in it. Save the exchange as a plain .json or .md file."])
    if len(raw) > LARGEST:
        raise NotAnExchange([f"The file is larger than {LARGEST / 1_000_000} MB. Send the conversation in parts that continue each other."])
    try:
        text = raw.decode("utf-8-sig").strip()
    except UnicodeDecodeError as error:
        if len(raw) - error.start < 4:
            raise Incomplete("The file stops in the middle of a letter.") from error
        raise NotAnExchange(["The file is not UTF-8 text."]) from error
    if not text or not text.strip("\0"):
        raise Incomplete("The file is empty.")
    found, begun = [], False
    if text.startswith("{"):
        found, begun = [text], True
    else:
        blocks = re.findall(r"^(`{3,}|~{3,})[ \t]*(?:json)?[ \t]*\r?\n(.*?)^\1[ \t]*$", text, re.DOTALL | re.MULTILINE)
        found = [block.strip() for _, block in blocks if block.strip().startswith("{")]
        begun = bool(re.search(r"^(`{3,}|~{3,})[ \t]*(json)?[ \t]*\r?\n\s*\{", text, re.MULTILINE))
    if len(found) > 1:
        raise NotAnExchange(["The file holds more than one JSON block. Send one conversation in each file."])
    if not found:
        if begun:
            raise Incomplete("The JSON block is not finished.")
        raise NotAnExchange(["There is no exchange in this file. It needs one JSON object, by itself or in a ```json block."])
    try:
        data = json.loads(found[0])
    except RecursionError as error:
        raise NotAnExchange(["The JSON is nested too deeply."]) from error
    except json.JSONDecodeError as error:
        where = f"line {error.lineno}, column {error.colno}: {error.msg}"
        if error.pos >= len(found[0].rstrip()) - 1 or error.msg.startswith("Unterminated string"):
            raise Incomplete(f"The JSON stops too early, at {where}.") from error
        raise NotAnExchange([f"The JSON cannot be read at {where}."]) from error
    if not isinstance(data, dict):
        raise NotAnExchange(["The JSON has to be one object, with 'format', 'kind' and 'id' in it."])
    return data


def _when(value) -> bool:
    try:
        return isinstance(value, str) and bool(datetime.fromisoformat(value.replace("Z", "+00:00")))
    except ValueError:
        return False


def _names_her(name: str, mind) -> bool:
    """Whether a participant is the mind that the file is for. Another mind of the same name, such as "Abigail (Lab)", stays somebody else."""
    found = re.fullmatch(r"abigail(?: ?\(([^()]*)\))?", name.casefold())
    return bool(found) and (found[1] is None or found[1].strip() in {"digital mind", "the digital mind", "this mind", "mind", "ai", "assistant", str(mind).casefold()})


def checked(data: dict) -> tuple[dict, list[str]]:
    """The exchange in one regular form, and notes on what was kept without being understood. Raises with every problem."""
    from .retention import SELF, SPEAKER, checked_name

    wrong, notes = [], []

    def text(value, where, limit=300, needed=False):
        if value is None or value == "":
            if needed:
                wrong.append(f"{where} is missing.")
            return None
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            wrong.append(f"{where} has to be text of 1 to {limit} characters.")
            return None
        return value

    def part(name, row, where):
        if not isinstance(row, dict):
            wrong.append(f"{where} has to be an object.")
            return {}
        for extra in sorted(set(row) - KNOWN[name]):
            notes.append(f"{where + '.' if where else ''}{extra} is not part of the format. It was kept, and not used.")
        return row

    def when(value, where):
        if value not in (None, "") and not _when(value):
            notes.append(f"{where} is not an ISO 8601 time, so it was kept as it was written.")
        return text(value, where, 60)

    data = part("", data, "")
    stated = data.get("format")
    if not isinstance(stated, str) or not re.fullmatch(re.escape(FORMAT) + r"(\.\d+)?", stated):
        raise NotAnExchange([f"'format' has to be \"{FORMAT}\". This file says {json.dumps(stated)[:80]}."], data)
    if data.get("kind") != "conversation":
        raise NotAnExchange([f"'kind' has to be \"conversation\" in a file for the Inbox. This one says {json.dumps(data.get('kind'))[:80]}."], data)
    identity = text(data.get("id"), "id", 200, True)
    if identity and (identity != identity.strip() or not identity.isprintable()):
        wrong.append("id has to be printable, without spaces around it.")
    revision = data.get("revision", 1)
    if type(revision) is not int or not 1 <= revision <= 100_000:
        wrong.append("revision has to be a whole number from 1. Leave it out the first time, and raise it by one when you send the same conversation again.")

    source = part("source", data.get("source", {}), "source")
    platform = text(source.get("platform"), "source.platform", 80, True)
    to, conversation = part("to", data.get("to") or {}, "to"), part("conversation", data.get("conversation") or {}, "conversation")

    people, given = {}, data.get("participants")
    if not isinstance(given, list) or not given:
        wrong.append("participants has to list everyone who takes part, with an id and a name each.")
    for number, row in enumerate(given if isinstance(given, list) else []):
        where = f"participants[{number}]"
        row = part("participants", row, where)
        who, name = text(row.get("id"), f"{where}.id", 60, True), row.get("name")
        if "name" not in row:
            wrong.append(f"{where}.name is missing. Give null if it is not known.")
        elif name is not None:
            try:
                name = checked_name(name if isinstance(name, str) else "")
                if name and _names_her(name, to.get("mind")):
                    name = HER
                    if row.get("role") == "human":
                        wrong.append(f"{where}.name: Abigail is the mind that this is for, and its role is \"assistant\". Give a person of that name something that sets them apart, such as a surname.")
                elif not name or name.casefold() in SELF | SPEAKER or name.casefold().partition(" (")[0] in (SELF | SPEAKER) - {HER.casefold()}:
                    wrong.append(f"{where}.name has to be the person's own name, or null if it is not known. {json.dumps(row['name'])[:60]} could be anybody.")
            except ValueError as error:
                wrong.append(f"{where}.name: {error}")
        if row.get("role") not in ROLES:
            wrong.append(f"{where}.role has to be one of: {', '.join(ROLES)}.")
        if who in people:
            wrong.append(f"{where}.id {who!r} is used twice.")
        if who:
            people[who] = {"id": who, "name": name, "role": row.get("role")}
    named = [row["name"].casefold() for row in people.values() if isinstance(row["name"], str)]
    if len(named) != len(set(named)):
        wrong.append("Two participants have the same name, so nobody could tell whose words are whose. Add something that sets them apart.")

    said, seen = [], set()
    given = data.get("contributions")
    if not isinstance(given, list) or not given:
        wrong.append("contributions has to list what was said, in order.")
    elif len(given) > MOST:
        wrong.append(f"There are more than {MOST} contributions. Send the rest in another exchange that continues this one.")
    for number, row in enumerate(given[:MOST] if isinstance(given, list) else [], 1):
        where = f"contributions[{number - 1}]"
        row = part("contributions", row, where)
        name = row.get("id")
        name = str(name) if type(name) is int else text(name, f"{where}.id", 60) or str(number)
        if name in seen:
            wrong.append(f"{where}.id {name!r} is used twice.")
        seen.add(name)
        if row.get("by") not in people:
            wrong.append(f"{where}.by has to be the id of a participant.")
        if row.get("kind") not in KINDS:
            wrong.append(f"{where}.kind has to be one of: {', '.join(KINDS)}. Say 'transcript' only if every word is exact.")
        words = text(row.get("text"), f"{where}.text", LONGEST, True)
        refs = row.get("refs") or []
        if not isinstance(refs, list) or not all(isinstance(ref, str) and len(ref) <= 200 for ref in refs) or len(refs) > 20:
            wrong.append(f"{where}.refs has to be a list of at most 20 keys from a briefing.")
            refs = []
        said.append({"id": name, "by": row.get("by"), "kind": row.get("kind"), "text": words, "at": when(row.get("at"), f"{where}.at"),
                     "message_id": text(row.get("message_id"), f"{where}.message_id", 200), "about": text(row.get("about"), f"{where}.about"), "refs": refs})

    relations, given = [], data.get("relations") or []
    if not isinstance(given, list) or len(given) > 50:
        wrong.append("relations has to be a list of at most 50.")
        given = []
    for number, row in enumerate(given):
        where = f"relations[{number}]"
        row = part("relations", row, where)
        if row.get("relation") not in RELATIONS:
            wrong.append(f"{where}.relation has to be one of: {', '.join(RELATIONS)}.")
        relations.append({"relation": row.get("relation"), "exchange": text(row.get("exchange"), f"{where}.exchange", 200, True),
                          "revision": row.get("revision") if type(row.get("revision")) is int else None,
                          "contribution": str(row["contribution"])[:60] if row.get("contribution") is not None else None,
                          "note": text(row.get("note"), f"{where}.note", 600)})

    boundaries = part("boundaries", data.get("boundaries") or {}, "boundaries")
    leaves = boundaries.get("may_leave_this_mind")
    if leaves is not None and type(leaves) is not bool:
        wrong.append("boundaries.may_leave_this_mind has to be true or false.")

    regular = {
        "format": FORMAT, "kind": "conversation", "id": identity, "revision": revision, "created_at": when(data.get("created_at"), "created_at"),
        "to": {name: text(to.get(name), f"to.{name}") for name in ("mind", "domain")},
        "source": {"platform": platform, **{name: text(source.get(name), f"source.{name}") for name in ("channel", "model", "written_by")},
                   "url": text(source.get("url"), "source.url", 2000)},
        "conversation": {**{name: text(conversation.get(name), f"conversation.{name}") for name in ("id", "title")},
                         **{name: when(conversation.get(name), f"conversation.{name}") for name in ("started_at", "ended_at")}},
        "participants": list(people.values()), "contributions": said, "relations": relations,
        "boundaries": {"may_leave_this_mind": leaves, "note": text(boundaries.get("note"), "boundaries.note", 600)},
    }
    if wrong:
        raise NotAnExchange(wrong, data)
    return regular, notes


def digest(value) -> str:
    """The same for the same content, however the file was laid out."""
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def key(identity: str) -> str:
    """What a mind calls one exchange. Its own id may be any text."""
    return "x-" + digest(identity)[:16]


def written(exchange: dict) -> str:
    """The conversation for a person to read, with every kind of contribution marked as what it is."""
    names = {row["id"]: row["name"] or f"someone unnamed ({row['id']})" for row in exchange["participants"]}
    about = exchange["conversation"]
    lines = [f"# {about['title'] or exchange['id']}", "", f"From {exchange['source']['platform']}" + "".join(
        f", {text}" for text in (exchange["source"]["channel"], about["started_at"]) if text) + f". Exchange {exchange['id']}, revision {exchange['revision']}."]
    for row in exchange["contributions"]:
        lines += ["", f"**{names[row['by']]}** ({row['kind']}{', ' + row['at'] if row['at'] else ''}; {row['id']})", "", row["text"]]
    return "\n".join(lines)


def guide(mind_name: str | None = None, participant: str | None = None, domain: str | None = None, automatic: bool = False) -> str:
    """The instructions for an assistant that writes and reads these files, made out for one mind."""
    text = files("abigail").joinpath("data/exchange-guide.md").read_text(encoding="utf-8")
    text = re.sub(r"<!--(auto|asked)-->\n(.*?)<!--/\1-->\n", lambda found: found[2] if (found[1] == "auto") is automatic else "", text, flags=re.DOTALL)
    for mark, value in (("RESEARCH-MIND", mind_name or "research"), ("PARTICIPANT-NAME", participant or "Rowan"),
                        ("MIND-DOMAIN", domain or "Restoring a wooden rowing boat")):
        text = text.replace(mark, value.replace("\\", " ").replace('"', "'"))
    return text


def schema() -> dict:
    """The same rules for a program, as JSON Schema."""
    return json.loads(files("abigail").joinpath("data/exchange.schema.json").read_text(encoding="utf-8"))
