"""The commands for conversations held elsewhere: ``abigail exchange ...``."""

from __future__ import annotations

import json
import sys

from . import briefing, exchange, exchange_format, unattended, worker

STATES = {
    "new": "new, not taken in yet",
    "imported": "imported now",
    "here": "here already",
    "older": "an older revision",
    "waiting": "still arriving",
    "refused": "refused",
}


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

    add(
        "connect",
        "Tie a folder to this mind. Run it again to change its settings.",
        (["folder"], {}),
        (["--name"], {"help": "What to call it. Without this, the folder's name."}),
    )
    group = parts.choices["connect"].add_mutually_exclusive_group()
    group.add_argument(
        "--check-at-start",
        action="store_true",
        default=None,
        help="Look in the Inbox whenever a session with this mind starts.",
    )
    group.add_argument("--no-check-at-start", dest="check_at_start", action="store_false")
    add("disconnect", "Forget a folder. Its files stay.", (["name"], {}))
    how = add(
        "automatic",
        "Have what arrives taken in and answered by itself, and set how. Without anything, show how it is set.",
        (["state"], {"nargs": "?", "choices": ("on", "off")}),
        (
            ["--host"],
            {
                "choices": tuple(unattended.CALLED),
                "help": "Which AI host does it, with your own sign-in there.",
            },
        ),
        (
            ["--fallback"],
            {
                "action": "append",
                "choices": (*unattended.CALLED, "none"),
                "help": "Another host for when that one cannot be used. Without this, it waits for the first.",
            },
        ),
        (
            ["--hosts"],
            {
                "action": "append",
                "choices": tuple(unattended.CALLED),
                "help": "The hosts in the order they are tried. The first is preferred. Grok is used when a session can be given to it alone.",
            },
        ),
        (
            ["--model"],
            {
                "action": "append",
                "metavar": "HOST=MODEL",
                "help": "A model for one host. HOST= leaves it to the host again.",
            },
        ),
        (
            ["--returns"],
            {
                "choices": ("exchanged", "related"),
                "help": "What an answer may hold: only what was exchanged through that folder (the usual), or also what this mind holds that is directly tied to it.",
            },
        ),
        (
            ["--never"],
            {
                "action": "append",
                "metavar": "KEY",
                "help": "A memory that no answer may hold, nor anything that rests on it. 'none' empties the list.",
            },
        ),
        (
            ["--sessions-a-day"],
            {
                "type": _quota,
                "metavar": "N|none",
                "help": "How many sessions of the host a day may take, or none for no limit. Usually 20.",
            },
        ),
        (
            ["--tokens-a-day"],
            {
                "type": _quota,
                "metavar": "N|none",
                "help": "How many tokens a day may take, as the host counts them, or none for no limit, as usual.",
            },
        ),
        (["--minutes"], {"type": int, "help": "How long one session may take. Usually 20."}),
        (
            ["--attempts"],
            {"type": int, "help": "How often one conversation is tried before it is left to you. Usually 3."},
        ),
        (
            ["--think-a-day"],
            {
                "type": _quota,
                "metavar": "N|none",
                "help": "How many sessions a day Abigail may use for her own thinking. 0 is off, as usual, and none is no limit.",
            },
        ),
        (
            ["--own-work-a-day"],
            {
                "type": _quota,
                "metavar": "N|none",
                "help": "How many sessions a day Abigail may use for tasks she undertook because of a conversation. 0 is off, as usual, and none is no limit.",
            },
        ),
        (
            ["--no-limits"],
            {
                "action": "store_true",
                "help": "None of the four limits above. This also turns on her own thinking and her own tasks.",
            },
        ),
        (
            ["--every"],
            {
                "type": int,
                "metavar": "SECONDS",
                "help": "How often the folder is looked at. Usually 5. This uses no model.",
            },
        ),
        (
            ["--digest-days"],
            {
                "type": int,
                "help": "How many days the usual look at what was done covers. Usually 7. This does not remove anything older.",
            },
        ),
        (
            ["--horizon-weeks"],
            {
                "type": int,
                "help": "How many weeks that look reaches, unless a look asks to go beyond. Usually 12. What is older is kept.",
            },
        ),
        (
            ["--stall-minutes"],
            {
                "type": int,
                "help": "How long a session that had started may sit with nothing said and nothing written before the next host goes on. Usually 10. 0 waits until the session's own time is up.",
            },
        ),
    )
    group = how.add_mutually_exclusive_group()
    group.add_argument(
        "--answer",
        action="store_true",
        default=None,
        help="Put an answer in the Outbox for every conversation. This is usual.",
    )
    group.add_argument("--no-answer", dest="answer", action="store_false")
    add("start", "Turn it on, and start it. It goes on when this terminal closes.")
    add("stop", "End it. A session that is at work is ended too.")
    add("pause", "Leave what arrives where it is for now. This stays so after a restart.")
    add("resume", "Go on after a pause.")
    add("retry", "Try again what was left or put off, after you have mended the cause.")
    add(
        "at-login",
        "Whether it starts when you sign in to this computer.",
        (["state"], {"choices": ("on", "off")}),
    )
    add(
        "answer",
        "Put the answer to what was taken in already in the Outbox, once, without reading it again. No model is used.",
        (
            ["conversation"],
            {
                "nargs": "?",
                "help": "One conversation, by its key, id or title. Without it, every one that has no answer yet.",
            },
        ),
    )
    add(
        "check",
        "Whether everything is in place for it to go by itself: folder, host, sign-in and process. No model is used.",
    )
    add("log", "What each session did, with a host's own words about a failure.")
    add(
        "digest",
        "What this mind did over a stretch of time. The usual look is the last seven days, and nothing that was kept is removed.",
        (["--days"], {"type": int, "help": "How many days this look covers. Usually 7."}),
        (
            ["--preceding"],
            {"action": "store_true", "help": "The stretch that ends where the usual look begins."},
        ),
        (
            ["--ending"],
            {
                "help": "When the stretch ends, as 2026-09-01 or 2026-09-01T12:00:00Z. A date includes that whole day."
            },
        ),
        (
            ["--beyond"],
            {
                "action": "store_true",
                "help": "Look further back than the usual twelve weeks. What is there is kept either way.",
            },
        ),
        (
            ["--conversation"],
            {"help": "Go on from one conversation, by its id or key, when that names one conversation."},
        ),
        (
            ["--participant"],
            {"help": "Go on from one person, by their id or name, when that names one person."},
        ),
        (
            ["--application"],
            {
                "help": "Go on from one connecting application, as ChatGPT or ChatGPT/mobile voice, when that names one."
            },
        ),
        (
            ["--since"],
            {
                "help": "What has changed since this person was last taken in, by their id or name, including older changes that bear on those conversations."
            },
        ),
    )
    add(
        "worker",
        "Do the work in this terminal, until Ctrl-C. 'start' does the same out of sight.",
        machine=False,
    )
    add("status", "The folders, what waits in them, what was taken in and what was sent.")
    add("inbox", "Look at what waits, and change nothing.")
    add("import", "Take new files into this mind's record. No model is used.")
    add(
        "process",
        "Have Abigail take in now what waits, whether or not it is set to happen by itself.",
        (["conversation"], {"nargs": "?", "help": "One conversation, by its key, id or title."}),
        (["--again"], {"action": "store_true", "help": "Read it again, though it was taken in already."}),
        (["--host"], {"choices": tuple(unattended.CALLED)}),
    )
    add("show", "Read an imported conversation, or a briefing that was sent.", (["name"], {}))
    add(
        "brief",
        "Show a briefing about one subject. Nothing leaves without --send.",
        (["--about"], {"required": True, "help": "The subject, in a few telling words."}),
        (["--send"], {"action": "store_true", "help": "Put it in the Outbox."}),
        (
            ["--changes"],
            {"action": "store_true", "help": "Only what changed since the last one about exactly this."},
        ),
        (
            ["--without"],
            {
                "action": "append",
                "default": [],
                "metavar": "KEY",
                "help": "Leave out this memory and whatever rests on it. May be given more than once.",
            },
        ),
        (["--limit"], {"type": int, "default": briefing.USUAL, "help": "How many memories at most."}),
        (["--to"], {"help": "Which exchange, if there are several."}),
    )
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
        lines.append(
            f"  {row['file']}: {STATES[row['state']]}" + (f". “{row['title']}”" if row.get("title") else "")
        )
        lines += [
            f"      {text}"
            for text in [*row.get("problems", []), *filter(None, [row.get("why")]), *row.get("notes", [])]
        ]
    return lines


def status(mind) -> dict:
    """Everything about this mind's exchanges."""
    return {
        "automatic": worker.status(mind),
        "exchanges": exchange.seen(mind),
        "conversations": exchange.conversations(mind),
        "briefings": [
            {name: row[name] for name in ("id", "to", "about", "at", "published", "file")}
            for row in briefing.sent(mind)
        ],
    }


DOING = {
    "read": "taking a conversation in now",
    "work": "at work on a task of her own now",
    "think": "thinking a matter through now",
}


def _quota(text: str):
    """A number, or none for no limit."""
    return "none" if text.casefold() in ("none", "unlimited") else int(text)


def _limits(allowances: dict) -> list[str]:
    """What each limit is, and what the last day took. Off, limited and without a limit are said in different words."""

    def said(name):
        row = allowances[name]
        return f"{row['last_day']:,}, " + (
            f"at most {row['at_most']:,}" if row["state"] == "limited" else row["state"]
        )

    return [
        "  In the last day:",
        *(
            f"    {what}: {said(name)}"
            for name, what in (
                ("sessions_a_day", "Sessions"),
                ("tokens_a_day", "Tokens"),
                ("think_a_day", "Her own thinking"),
                ("own_work_a_day", "Her own tasks"),
            )
        ),
    ]


def _by_itself(found: dict) -> list[str]:
    """How it goes by itself, for a person."""
    chosen = found["settings"]
    if not chosen["on"]:
        return ["Nothing is taken in by itself. 'abigail exchange start' changes that."]
    if found.get("quiet") == "nothing to do":
        state = "Nothing is waiting. That is not a fault in a host."
    elif chosen["paused"]:
        state = "By itself: paused"
    elif found["busy"]:
        state = "By itself: " + DOING.get(
            found["sessions"][0]["kind"] if found["sessions"] else "read", "at work"
        )
    elif found["running"]:
        state = "By itself: waiting for something to arrive"
    else:
        state = "By itself: not running"
    lines = [
        state,
        f"  With {unattended.CALLED[chosen['host']]}"
        + (
            f", or else {' or '.join(unattended.CALLED[name] for name in chosen['fallback'])}"
            if chosen["fallback"]
            else ""
        )
        + (
            f". An answer holds {'what was exchanged there' if chosen['returns'] == 'exchanged' else 'what was exchanged there and what is directly tied to it'}."
            if chosen["answer"]
            else ". No answer is sent."
        ),
        *_limits(found["allowances"]),
        "  Starts when you sign in: " + ("yes" if found["at_login"] else "no"),
    ]
    if found.get("quiet") == "no host":
        lines.append("  No host can take this just now. It is tried again when that wait is over.")
    elif found.get("quiet") == "limit":
        lines.append("  What a day may take is used up. That is the allowance, and not a fault in a host.")
    return (
        lines
        + [f"  Problem: {text}" for text in found["problems"]]
        + [f"  Needs you: {text}" for text in found["attention"]]
    )


def _log(found: dict) -> str:
    lines = []
    for row in found["sessions"]:
        lines.append(
            f"{row['at'][:16].replace('T', ' ')}  {unattended.CALLED[row['host']]}, {row['kind']}: {row['about']}  ({row['seconds']} s, {row['tokens']:,} tokens)\n    {row['outcome']}"
        )
        lines += [f"    Its own words: {row['detail']}"] if row["detail"] else []
        lines += ["    " + line for line in (row["said"] or "").splitlines() if line.strip()]
    return "\n".join(lines) or "No session was started yet."


def _written(found: dict) -> str:
    lines = (
        [*_by_itself(found["automatic"]), ""]
        if found["exchanges"]
        else ["No folder is connected to this mind."]
    )
    for row in found["exchanges"]:
        lines += [
            f"{row['exchange']}: {row['folder']}"
            + (" (looked at when a session starts)" if row["check_at_start"] else ""),
            *(f"  Problem: {text}" for text in row["problems"]),
        ]
        waiting = [item for item in row["files"] if item["state"] not in ("here", "older")]
        lines += _files(waiting) or ([] if row["problems"] else ["  Nothing new in the Inbox."])
    if found["conversations"]:
        lines += ["", "Conversations"]
    for row in found["conversations"]:
        state = (
            f"taken in, {row['drawn']} memories came of it"
            if row["status"] == "processed"
            else "imported, and not taken in yet: 'abigail exchange process'"
        )
        lines.append(
            f"  {row['title'] or row['id']} [{row['platform']}, {row['contributions']} contributions, revision {row['revision']}; {row['key']}]\n      {state}"
        )
    if found["briefings"]:
        lines += [
            "",
            "Briefings and answers",
            *(
                f"  {row['about']} [{row['at'][:16].replace('T', ' ')}, to {row['to']}; {row['id']}]"
                + ("" if row["published"] else " still to be written to the Outbox")
                for row in found["briefings"][:20]
            ),
        ]
    return "\n".join(lines)


def process(mind, conversation: str | None, again: bool, host: str | None, say=print) -> list[dict]:
    """Take in now what waits, one session for each conversation, in the same way as when it happens by itself."""
    for row in exchange.take_in(mind):
        for text in [
            *(f"{row['exchange']}: {text}" for text in row["problems"]),
            *_files([item for item in row["files"] if item["state"] in ("refused", "waiting")]),
        ]:
            print(text, file=sys.stderr)
    if again and not conversation:
        raise ValueError("Name the conversation to read again.")
    keys = [row["key"] for row in reversed(exchange.conversations(mind)) if row["status"] == "imported"]
    if conversation:
        key = exchange.named(mind, conversation)
        if again:
            if worker.busy(mind):
                raise ValueError("Abigail is taking something in at this moment. Wait until that is done.")
            exchange.unread(mind, key)
        elif key not in keys:
            say("That conversation was taken in already. With --again Abigail reads it anew.")
            return []
        keys = [key]
    elif not keys:
        say("Nothing waits to be taken in.")
        return []
    chosen = worker.settings(mind)
    host = (
        host
        or chosen["host"]
        or next(
            (
                name
                for name in unattended.CALLED
                if unattended.supported(name) and unattended.hosts.find(name)
            ),
            None,
        )
    )
    if host is None:
        raise ValueError(
            "Neither Claude Code nor Codex was found here. In another host, ask Abigail to take in the exchange."
        )
    chosen = {**chosen, "host": host, "fallback": []}
    with worker.Journal(
        mind
    ).changing() as held:  # whoever asks now does not want to wait for a time that was set before
        held["hosts"].pop(host, None)
        for key in keys:
            held["tries"].pop(key, None)
    done, one = [], worker.Worker(mind)
    for key in keys:
        say(
            f"{unattended.CALLED[host]} takes in “{one._row(key)['title'] or key}”. This can take a few minutes."
        )
        ended = one.read(key, chosen)
        if ended["why"] == "busy":
            raise ValueError(
                "Abigail is taking something in at this moment, in another session. 'abigail exchange status' shows when that is done."
            )
        if not ended["done"]:
            raise ValueError(
                worker._why(ended["why"], host)
                + (f" It said: {ended['detail'][:300]}" if ended.get("detail") else "")
            )
        if chosen["on"] and chosen["answer"] and (made := one._answer(key, chosen)):
            ended["answer"] = made["file"]
        say(
            "\n".join(
                filter(None, [ended["said"], f"Answer: {ended['answer']}" if ended.get("answer") else ""])
            )
        )
        done.append(ended)
    return done


def answer(mind, conversation: str | None) -> list[dict]:
    """Answer what was taken in and has no answer, such as from before answers went by themselves."""
    chosen, rows = worker.settings(mind), exchange.conversations(mind)
    if conversation:
        key = exchange.named(mind, conversation)
        rows = [row for row in rows if row["key"] == key]
        if rows[0]["status"] != "processed":
            raise ValueError("That conversation was not taken in yet. 'abigail exchange process' does that.")
    done = []
    for row in reversed(rows):
        if row["status"] != "processed" or row["exchange"] not in exchange.endpoints(mind):
            continue
        before = briefing.answered(mind, row)
        if before and before["published"] and not conversation:
            continue
        made = briefing.send_answer(
            mind, row["key"], returns=chosen["returns"], without=chosen["never"], whole=True
        )
        exchange.receipts(mind, row["key"])
        done.append(
            {
                **made,
                "conversation": row["title"] or row["id"],
                "status": "was answered already" if before and before["published"] else made["status"],
            }
        )
    return done


def check(mind) -> dict:
    """Whether a conversation that arrives now would be taken in and answered, and if not, why."""
    found, wrong = worker.status(mind), []
    chosen, folders = found["settings"], exchange.seen(mind)
    told = {}
    for name in filter(None, [chosen["host"], *chosen["fallback"]]):
        if not unattended.supported(name):
            told[name] = {
                "found": unattended.hosts.find(name) is not None,
                "signed_in": None,
                "adapter": False,
            }
            continue
        there = unattended.hosts.find(name) is not None
        told[name] = {"found": there, "signed_in": unattended.signed_in(name) if there else None}
    if not folders and not worker.allows(chosen["think_a_day"]):
        wrong.append("No folder is connected to this mind.")
    wrong += [f"{row['exchange']}: {text}" for row in folders for text in row["problems"]]
    if not chosen["on"]:
        wrong.append("It is not turned on. 'abigail exchange start' does that.")
    elif chosen["paused"]:
        wrong.append("It is paused. 'abigail exchange resume' goes on.")
    if chosen["on"] and not found["running"]:
        wrong.append("The process does not run. 'abigail exchange start' starts it.")
    usable = [
        name
        for name, row in told.items()
        if row.get("adapter", True) and row["found"] and row["signed_in"] is not False
    ]
    if told and not usable:
        if any(not row.get("adapter", True) for row in told.values()):
            wrong.append("No host can be given a session on its own just now.")
        else:
            wrong.append(
                f"{' and '.join(unattended.CALLED[name] for name in told)} cannot be used: not found here, or not signed in."
            )
    notes = []
    for name, row in told.items():
        if not row.get("adapter", True):
            notes.append(
                f"{unattended.CALLED[name]} can be named, and a session cannot be given to it alone yet."
            )
        elif usable and name not in usable:
            notes.append(
                f"{unattended.CALLED[name]} {'was not found here' if not row['found'] else 'is not signed in'}."
            )
    return {
        "ready": not wrong,
        "wrong": wrong,
        "notes": notes + [text for text in found["problems"] + found["attention"] if text not in wrong],
        "running": found["running"],
        "at_login": found["at_login"],
        "hosts": told,
        "folders": [row["folder"] for row in folders],
        "limits": {
            name: chosen[name]
            for name in (
                "sessions_a_day",
                "tokens_a_day",
                "minutes",
                "attempts",
                "own_work_a_day",
                "think_a_day",
            )
        },
        "last_day": found["last_day"],
        "allowances": found["allowances"],
    }


def _checked(found: dict) -> str:
    lines = ["Ready. What arrives is taken in and answered." if found["ready"] else "Not ready."]
    lines += [f"  Wrong: {text}" for text in found["wrong"]] + [f"  Note: {text}" for text in found["notes"]]
    lines += [f"  Folder: {place}" for place in found["folders"]]
    for name, row in found["hosts"].items():
        if not row.get("adapter", True):
            lines.append(f"  {unattended.CALLED[name]}: a session cannot be given to it alone yet.")
        else:
            state = (
                "not found"
                if not row["found"]
                else {
                    True: "signed in",
                    False: "not signed in",
                    None: "does not say whether it is signed in",
                }[row["signed_in"]]
            )
            lines.append(f"  {unattended.CALLED[name]}: {state}")
    return "\n".join(
        [
            *lines,
            *_limits(found["allowances"]),
            "  Starts when you sign in: " + ("yes" if found["at_login"] else "no"),
        ]
    )


def _automatic(mind, args) -> dict:
    """Change what was named, and nothing else."""
    changes = {
        name: getattr(args, name)
        for name in (
            "host",
            "returns",
            "answer",
            "sessions_a_day",
            "tokens_a_day",
            "minutes",
            "attempts",
            "own_work_a_day",
            "think_a_day",
            "every",
            "digest_days",
            "horizon_weeks",
            "stall_minutes",
        )
        if getattr(args, name) is not None
    }
    if args.state:
        changes["on"] = args.state == "on"
    if args.fallback:
        changes["fallback"] = [name for name in args.fallback if name != "none"]
    if args.hosts:
        changes["host"] = args.hosts[0]
        changes["fallback"] = list(dict.fromkeys(args.hosts[1:]))
    if args.never:
        held = [] if "none" in args.never else worker.settings(mind)["never"]
        changes["never"] = list(
            dict.fromkeys(
                [*held, *(key.split("@")[0].rsplit("/", 1)[-1] for key in args.never if key != "none")]
            )
        )
    if args.model:
        changes["model"] = [tuple(text.partition("=")[::2]) for text in args.model]
    if changes.get("tokens_a_day") == 0:  # how this was written before there was a word for it
        changes["tokens_a_day"] = None
    if args.no_limits:
        changes = dict.fromkeys(worker.QUOTAS, "none") | changes
    changes |= {name: None for name in worker.QUOTAS if changes.get(name) == "none"}
    if changes:
        worker.configure(mind, **changes)
        exchange.refresh(mind)
    return worker.status(mind)


def execute(mind, args) -> None:
    """Run one of them."""
    action, machine = args.exchange, getattr(args, "json", False)

    def tell(found, text=None):
        print(json.dumps(found, indent=2, ensure_ascii=False) if machine or text is None else text)

    if action == "guide":
        from . import minds, retention

        return print(
            exchange_format.guide(
                minds.name_of(mind),
                mind.configured().get("participant"),
                retention.settings(mind).get("domain"),
            )
        )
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
            lines += [
                f"{row['exchange']}:",
                *(f"  Problem: {text}" for text in row["problems"]),
                *(_files(row["files"]) or ["  The Inbox is empty."]),
            ]
        if action == "import" and any(row["imported"] for row in rows):
            lines.append("'abigail exchange process' has Abigail take them in, or ask her to in a session.")
        tell(rows, "\n".join(lines))
        if any(row["problems"] for row in rows):
            sys.exit(1)
        return None
    if action == "process":
        done = process(
            mind,
            args.conversation,
            args.again,
            args.host,
            (lambda text: print(text, file=sys.stderr)) if machine else print,
        )
        return (
            tell(
                [
                    {name: row.get(name) for name in ("key", "host", "tokens", "seconds", "said", "answer")}
                    for row in done
                ]
            )
            if machine
            else None
        )
    if action == "answer":
        done = answer(mind, args.conversation)
        return tell(
            done,
            "\n".join(f"“{row['conversation']}”: {row['status']}. {row['file']}" for row in done)
            or "Everything that was taken in has its answer.",
        )
    if action == "check":
        tell(found := check(mind), _checked(found))
        return None if found["ready"] else sys.exit(1)
    if action == "automatic":
        found = _automatic(mind, args)
        return tell(found, "\n".join(_by_itself(found)))
    if action == "worker":
        return print(worker.serve(mind))
    if action in ("start", "stop", "pause", "resume", "retry", "at-login"):
        if action == "at-login":
            done = worker.set_at_login(mind, args.state == "on")
        elif action in ("pause", "resume"):
            worker.configure(mind, paused=action == "pause")
            done = {"status": "paused" if action == "pause" else "goes on"}
        else:
            done = getattr(worker, action)(mind)
        if action == "start":
            exchange.refresh(mind)
        found = {**done, "automatic": worker.status(mind)}
        return tell(
            found,
            "\n".join(
                [done["status"][:1].upper() + done["status"][1:] + ".", *_by_itself(found["automatic"])]
            ),
        )
    if action == "log":
        found = worker.status(mind)
        return tell(found["sessions"], _log(found))
    if action == "digest":
        from . import digest

        if args.since:
            from . import continuity

            found = continuity.since(mind, args.since)
            return tell(found, continuity.written_since(found))
        if args.conversation or args.participant or args.application:
            found = digest.continuation(
                mind,
                conversation=args.conversation,
                participant=args.participant,
                application=args.application,
            )
        elif args.preceding:
            found = digest.preceding(mind, days=args.days, before=args.ending, beyond=args.beyond)
        else:
            found = digest.activity(mind, days=args.days, ending=args.ending, beyond=args.beyond)
        return tell(found, digest.written(found))
    if action == "show":
        if args.name.startswith("brief-"):
            found = briefing.content(mind, args.name)
            return tell(found, briefing.written(found))
        found = exchange.loaded(mind, exchange.named(mind, args.name))
        return tell(found, exchange_format.written(found))
    to = _only(mind, args.to)
    how = {"changes": args.changes, "without": args.without, "limit": args.limit}
    found = (
        briefing.send(mind, to, args.about, **how)
        if args.send
        else {"status": "only shown", **briefing.compose(mind, args.about, to=to, **how)}
    )
    if found["nothing_changed"]:
        return tell(
            found, "Nothing has changed since the last briefing about this, so there is nothing to send."
        )
    out = found["left_out"]
    said = [briefing.written(found["briefing"]), "---"]
    if out["may_not_leave"]:
        said.append(
            f"{out['may_not_leave']} more bear on this and were left out, because they may not leave this mind, rest on something that may not, or do not say what they rest on."
        )
    if out["did_not_fit"]:
        said.append(f"{out['did_not_fit']} more bear on this and did not fit.")
    said.append(
        {
            "sent": f"Sent: {found.get('file')}",
            "only shown": "Nothing has left this machine. Add --send to put this in the Outbox.",
        }.get(
            found["status"],
            "It was kept, and could not be written to the Outbox yet: " + " ".join(found.get("problems", [])),
        )
    )
    return tell(found, "\n".join(said))
