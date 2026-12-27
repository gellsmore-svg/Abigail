"""The commands for conversations held elsewhere: ``abigail exchange ...``."""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from . import briefing, exchange, exchange_format

STATES = {"new": "new, not taken in yet", "imported": "imported now", "here": "here already", "older": "an older revision", "waiting": "still arriving", "refused": "refused"}


def commands(actions) -> None:
    """Declare them."""
    main = actions.add_parser("exchange", help="Take in conversations held elsewhere, and send briefings.")
    parts = main.add_subparsers(dest="exchange", required=True)

    def add(name, text, *arguments, machine=True):
        made = parts.add_parser(name, help=text)
        for flags, options in arguments:
            made.add_argument(*flags, **options)
        if machine:
            made.add_argument("--json", action="store_true")
        return made

    add("connect", "Tie a folder to this mind. Run it again to change its settings.", (["folder"], {}),
        (["--name"], {"help": "What to call it. Without this, the folder's name."}))
    group = parts.choices["connect"].add_mutually_exclusive_group()
    group.add_argument("--check-at-start", action="store_true", default=None, help="Look in the Inbox whenever a session with this mind starts.")
    group.add_argument("--no-check-at-start", dest="check_at_start", action="store_false")
    add("disconnect", "Forget a folder. Its files stay.", (["name"], {}))
    add("status", "The folders, what waits in them, what was taken in and what was sent.")
    add("inbox", "Look at what waits, and change nothing.")
    add("import", "Take new files into this mind's record. No model is used.")
    add("process", "Have Abigail take in what was imported. This opens your AI host once.", (["conversation"], {"nargs": "?", "help": "One conversation, by its key, id or title."}),
        (["--again"], {"action": "store_true", "help": "Read it again, though it was taken in already."}), (["--host"], {"choices": ("claude", "codex")}), machine=False)
    add("show", "Read an imported conversation, or a briefing that was sent.", (["name"], {}))
    add("brief", "Show a briefing about one subject. Nothing leaves without --send.", (["--about"], {"required": True, "help": "The subject, in a few telling words."}),
        (["--send"], {"action": "store_true", "help": "Put it in the Outbox."}), (["--changes"], {"action": "store_true", "help": "Only what changed since the last one about exactly this."}),
        (["--without"], {"action": "append", "default": [], "metavar": "KEY", "help": "Leave out this memory and whatever rests on it. May be given more than once."}),
        (["--limit"], {"type": int, "default": briefing.USUAL, "help": "How many memories at most."}), (["--to"], {"help": "Which exchange, if there are several."}))
    add("guide", "Print the instructions for the other assistant.", machine=False)


def _only(mind, name: str | None) -> str:
    held = exchange.endpoints(mind)
    if name in held:
        return name
    if not held:
        raise ValueError("No folder is connected to this mind. 'abigail exchange connect FOLDER' does that.")
    if name or len(held) > 1:
        raise ValueError(f"Name one of the exchanges with --to: {', '.join(held)}.")
    return next(iter(held))


def _files(rows: list[dict]) -> list[str]:
    lines = []
    for row in rows:
        lines.append(f"  {row['file']}: {STATES[row['state']]}" + (f". “{row['title']}”" if row.get("title") else ""))
        lines += [f"      {text}" for text in [*row.get("problems", []), *filter(None, [row.get("why")]), *row.get("notes", [])]]
    return lines


def status(mind) -> dict:
    """Everything about this mind's exchanges."""
    return {"exchanges": exchange.seen(mind), "conversations": exchange.conversations(mind),
            "briefings": [{name: row[name] for name in ("id", "to", "about", "at", "published", "file")} for row in briefing.sent(mind)]}


def _written(found: dict) -> str:
    lines = [] if found["exchanges"] else ["No folder is connected to this mind."]
    for row in found["exchanges"]:
        lines += [f"{row['exchange']}: {row['folder']}" + (" (looked at when a session starts)" if row["check_at_start"] else ""), *(f"  Problem: {text}" for text in row["problems"])]
        waiting = [item for item in row["files"] if item["state"] not in ("here", "older")]
        lines += _files(waiting) or ([] if row["problems"] else ["  Nothing new in the Inbox."])
    if found["conversations"]:
        lines += ["", "Conversations"]
    for row in found["conversations"]:
        state = f"taken in, {row['drawn']} memories came of it" if row["status"] == "processed" else "imported, and not taken in yet: 'abigail exchange process'"
        lines.append(f"  {row['title'] or row['id']} [{row['platform']}, {row['contributions']} contributions, revision {row['revision']}; {row['key']}]\n      {state}")
    if found["briefings"]:
        lines += ["", "Briefings", *(f"  {row['about']} [{row['at'][:16].replace('T', ' ')}, to {row['to']}; {row['id']}]" + ("" if row["published"] else " still to be written to the Outbox") for row in found["briefings"][:20])]
    return "\n".join(lines)


def process(mind, conversation: str | None, again: bool, host: str | None) -> None:
    """Open the person's AI host once, to take in what waits. Nothing is started when nothing waits."""
    from . import everyday

    for row in exchange.take_in(mind):
        for text in row["problems"]:
            print(f"{row['exchange']}: {text}", file=sys.stderr)
        for line in _files([item for item in row["files"] if item["state"] in ("refused", "waiting")]):
            print(line, file=sys.stderr)
    if again and not conversation:
        raise ValueError("Name the conversation to read again.")
    waiting = [row for row in exchange.conversations(mind) if row["status"] == "imported"]
    ask = exchange.PROMPT
    if conversation:
        key = exchange.named(mind, conversation)
        if not again and key not in [row["key"] for row in waiting]:
            print("That conversation was taken in already. With --again Abigail reads it anew.")
            return
        ask += f" Take in only the conversation {key}: call exchange_next first with conversation '{key}'" + (" and again true." if again else ".")
    elif not waiting:
        print("Nothing waits to be taken in.")
        return
    host = host or next((name for name in ("claude", "codex") if shutil.which(name)), None)
    if host is None:
        raise ValueError("Neither Claude Code nor Codex was found here. In another host, ask Abigail to take in the exchange.")
    if host == "claude":
        everyday.claude(mind, ["-p", ask])
    else:
        everyday.codex(mind, ["exec", "--skip-git-repo-check", ask], Path.cwd())


def execute(mind, args) -> None:
    """Run one of them."""
    action, machine = args.exchange, getattr(args, "json", False)

    def tell(found, text=None):
        print(json.dumps(found, indent=2, ensure_ascii=False) if machine or text is None else text)

    if action == "guide":
        from . import minds, retention

        return print(exchange_format.guide(minds.name_of(mind), mind.configured().get("participant"), retention.settings(mind).get("domain")))
    if action == "connect":
        return tell(exchange.connect(mind, args.folder, args.name, at_start=args.check_at_start))
    if action == "disconnect":
        return tell(exchange.disconnect(mind, args.name))
    if action == "status":
        found = status(mind)
        return tell(found, _written(found))
    if action in ("inbox", "import"):
        _only(mind, None if len(exchange.endpoints(mind)) < 2 else next(iter(exchange.endpoints(mind))))
        rows = exchange.seen(mind) if action == "inbox" else exchange.take_in(mind)
        lines = []
        for row in rows:
            lines += [f"{row['exchange']}:", *(f"  Problem: {text}" for text in row["problems"]), *(_files(row["files"]) or ["  The Inbox is empty."])]
        if action == "import" and any(row["imported"] for row in rows):
            lines.append("'abigail exchange process' has Abigail take them in, or ask her to in a session.")
        tell(rows, "\n".join(lines))
        if any(row["problems"] for row in rows):
            sys.exit(1)
        return None
    if action == "process":
        os.environ.pop("ABIGAIL_ONE_ANSWER", None)
        return process(mind, args.conversation, args.again, args.host)
    if action == "show":
        if args.name.startswith("brief-"):
            found = briefing.content(mind, args.name)
            return tell(found, briefing.written(found))
        found = exchange.loaded(mind, exchange.named(mind, args.name))
        return tell(found, exchange_format.written(found))
    to = _only(mind, args.to)
    how = {"changes": args.changes, "without": args.without, "limit": args.limit}
    found = briefing.send(mind, to, args.about, **how) if args.send else {"status": "only shown", **briefing.compose(mind, args.about, to=to, **how)}
    if found["nothing_changed"]:
        return tell(found, "Nothing has changed since the last briefing about this, so there is nothing to send.")
    out = found["left_out"]
    said = [briefing.written(found["briefing"]), "---"]
    if out["may_not_leave"]:
        said.append(f"{out['may_not_leave']} more bear on this and were left out, because they may not leave this mind or rest on something that may not.")
    if out["did_not_fit"]:
        said.append(f"{out['did_not_fit']} more bear on this and did not fit.")
    said.append({"sent": f"Sent: {found.get('file')}", "only shown": "Nothing has left this machine. Add --send to put this in the Outbox."}.get(
        found["status"], "It was kept, and could not be written to the Outbox yet: " + " ".join(found.get("problems", []))))
    return tell(found, "\n".join(said))
