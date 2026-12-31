"""The short path: set up one persistent mind, then use it from an ordinary coding host.

``setup`` is also the update command. Suppliers live in directories named by revision, so
an earlier installation stays usable. Nothing here starts a service or calls a model.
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
    controls,
    enquiry,
    exchange,
    exchange_cli,
    hosts,
    installer,
    minds,
    navigation,
    optional,
    overview,
    refs,
    reports,
    retention,
    semantics_cli,
    suppliers,
    tasks,
    view,
)
from .files import read_json
from .interactive import ADMIN, MEMORY, READER, LocalMind, atomic, exclusive_lock

COGNITION = ("mahalath", "milcah", "deborah")


base = minds.base


def roots(mind: LocalMind) -> dict[str, Path]:
    """The supplier checkouts recorded by setup. Empty for a mind configured by hand."""
    if not mind.profile.is_file():
        return {}
    return {name: Path(path) for name, path in mind.configured().get("suppliers", {}).items()}


def export_roots(mind: LocalMind, *, replace: bool = False) -> None:
    """Let the research commands find the recorded suppliers.

    An explicit variable wins at the command line. A mind's own tool server replaces it, because
    it has already loaded the recorded suppliers.
    """
    for name, path in roots(mind).items():
        variable = f"ABIGAIL_M2_{name.upper()}_ROOT"
        if replace or variable not in os.environ:
            os.environ[variable] = str(path)


def open_meanings(mind: LocalMind, mahalath: Path) -> None:
    """Prepare the scope for meanings and let the interactive reader see it."""
    tz, engine = mind.open()
    try:
        engine.read_exact(READER, scopes=(MEMORY, optional.MEANINGS))
    except (tz.Unavailable, tz.Denied):
        with engine.edit(ADMIN, engine.revision(ADMIN, optional.MEANINGS)) as change:
            change.grant(READER, optional.MEANINGS, {"read"})
    lexicon_for(mind, mahalath).configure()  # it changes nothing if the form of a meaning is up to date


def lexicon_for(mind: LocalMind, mahalath: Path):
    """Mahalath's lexicon over this mind's meanings, with the host's authority."""
    _, engine = mind.open()
    return optional._load("mahalath.tirzah_intake", mahalath, optional.MAHALATH).TirzahLexicon(
        engine, ADMIN, optional.MEANINGS
    )


def setup(mind: LocalMind, *, domain=None, participant=None, directory=None, ed=None, corpus=None) -> dict:
    """Install or update one mind. Memory, history and the retention domain are kept."""
    existing, moved = mind.profile.is_file(), None
    if not existing and not domain:
        raise ValueError(
            "Describe what this mind may remember, for example --domain 'My research and projects'."
        )
    if participant is not None:
        retention.checked_name(participant)
    if (ed is None) != (corpus is None):
        raise ValueError("Give both --ed, the ed-witness command, and --ed-corpus, its database.")
    if ed is not None and not (os.access(ed, os.X_OK) and Path(corpus).is_file()):
        raise ValueError("--ed must name a program and --ed-corpus an existing database.")
    directory = Path(directory) if directory else base() / "suppliers"
    missing: dict[str, str] = {}
    found = installer.fetch_all(
        suppliers.RUNTIME, lambda name: directory / f"{name}-{suppliers.revision(name)[:12]}", missing
    )
    if "jethro" in missing and tasks.begun(mind):
        raise ValueError(
            "This mind has tasks, and the version of Jethro that keeps them could not be fetched: "
            + missing["jethro"]
            + " Nothing was changed."
        )
    if existing:
        moved = mind.upgrade_suppliers(found["tirzah"], found["keturah"])
    else:
        mind.initialise(found["tirzah"], found["keturah"])
    with exclusive_lock(mind.home / "authority.lock"), exclusive_lock(mind.home / "init.lock"):
        profile = read_json(mind.profile)
        profile["suppliers"] = {name: str(path) for name, path in found.items()}
        if participant is not None:
            profile["participant"] = participant.strip()
        if ed is not None:
            profile["ed"] = {"command": str(Path(ed).absolute()), "corpus": str(Path(corpus).resolve())}
        atomic(mind.profile, profile)
    refs.instance(mind)
    if domain or not existing:
        retention.configure(mind, True, domain)
    open_meanings(mind, found["mahalath"])
    if existing and not any(row.get("version") == __version__ for row in minds.cared(mind)[-1:]):
        minds.care(mind, "made ready", version=__version__)
    return {
        "status": "updated" if existing else "created",
        "mind": str(mind.home),
        "domain": retention.settings(mind).get("domain"),
        "retention": retention.settings(mind)["enabled"],
        "participant": read_json(mind.profile).get("participant"),
        "suppliers": {name: suppliers.revision(name) for name in found},
        "ed": enquiry.configured(mind),
        **({"moved": moved} if moved else {}),
        **(
            {}
            if "jethro" in found
            else {
                "without": "Jethro could not be fetched, so this mind keeps no tasks. Everything else works. "
                + suppliers.MANIFEST["jethro"]["may_be_missing"]
                + " "
                + missing.get("jethro", "")
            }
        ),
        "name": minds.name_of(mind),
        "next": "Run 'abigail claude' or 'abigail codex' in a project directory.",
    }


def new(
    name: str,
    domain: str,
    participant: str | None = None,
    *,
    trial: bool = False,
    folder: str | None = None,
    **rest,
) -> dict:
    """Begin an independent mind. It starts with nothing, and with an identity of its own."""
    first = not minds.known()
    mind = LocalMind(minds.free(name))
    found = setup(mind, domain=domain, participant=participant, **rest)
    if trial:
        with exclusive_lock(mind.home / "init.lock"):
            atomic(mind.profile, {**read_json(mind.profile), "trial": True})
    if first:
        minds.select(name)
    minds.care(mind, "begun", version=__version__)
    chosen = minds.selected()
    if folder:
        try:
            found["exchange"] = exchange.connect(mind, folder)
        except ValueError as error:
            found["exchange"] = {
                "status": "not connected",
                "why": str(error),
                "next": f"The mind is ready. 'abigail --mind {name} exchange connect FOLDER' tries again.",
            }
    return {
        **found,
        "opens_by_default": chosen == name,
        "next": found["next"]
        if chosen == name
        else f"'abigail use {name}' makes it the one that opens. '--mind {name}' opens it once.",
    }


def banner(mind: LocalMind) -> str:
    """Which mind this is, for the person who opened it."""
    remembers, name = retention.settings(mind).get("domain"), read_json(mind.profile).get("participant")
    return (
        f"Digital Mind: {minds.name_of(mind)}"
        + (f", with {name}" if name else "")
        + (
            ". Paused, so nothing is kept."
            if mind.paused.exists()
            else f". It may remember: {remembers}"
            if remembers
            else ". It keeps nothing."
        )
    )


def _environment(mind: LocalMind) -> dict[str, str]:
    environment = dict(os.environ)
    name = read_json(mind.profile).get("participant")
    if name:
        environment.setdefault("ABIGAIL_PARTICIPANT", name)
    return environment


def _ready(mind: LocalMind) -> dict[str, Path]:
    found = roots(mind)
    if not found:
        raise ValueError("Run 'abigail setup' first.")
    return {name: found[name] for name in COGNITION}


def prints_one_answer(arguments) -> bool:
    """Whether Claude Code is asked to print its last message and end. A stream shows every message."""
    return bool({"-p", "--print"} & set(arguments)) and not any("stream-json" in word for word in arguments)


def allowed(mind: LocalMind, *, unattended: bool = False) -> list[str]:
    """The tools of Abigail's that no host has to ask about. It is one list for every host. Without a person there, nothing is withdrawn."""
    return [
        "recall",
        "retain",
        "define",
        "context",
        "select_inquiry",
        "prepare_scrutiny",
        "finish_scrutiny",
        *([] if unattended else ["withdraw"]),
        *(f"enquiry_{name}" for name in enquiry.ACTIONS),
        "agenda_find",
        "agenda_decide",
        "task_suggest",
        "task_change",
        "task_find",
        "task_prefer",
        "task_order",
        "work_find",
        "work_prefer",
        "work_decide",
        *(["work_tell"] if unattended else []),
        "graph_keep",
        "graph_look",
        "mind_describe",
        "cognition_find",
        "cognition_begin",
        "cognition_advance",
        "cognition_adapt",
        "scrutiny_examine",
        *(["exchange_next"] if exchange.endpoints(mind) else []),
    ]


def claude_command(mind: LocalMind, arguments=()) -> list[str]:
    """Claude Code with this mind attached. The person's own settings and servers still apply."""
    once = prints_one_answer(arguments)
    files = mind.claude_files(
        mind.home / "host" / ("claude-print" if once else "claude"), afterwards=not once, **_ready(mind)
    )
    tools = ",".join("mcp__abigail__abigail_" + name for name in allowed(mind))
    # The = forms matter: the host reads a separate word after these options as another value.
    return [
        "claude",
        f"--mcp-config={files['mcp']}",
        f"--settings={files['settings']}",
        f"--append-system-prompt-file={files['guidance']}",
        f"--allowedTools={tools}",
        *arguments,
    ]


def claude(mind: LocalMind, arguments) -> None:
    """Replace this process with Claude Code."""
    command = claude_command(mind, arguments)
    print(banner(mind), file=sys.stderr)
    hosts.start(
        command,
        {**_environment(mind), **({"ABIGAIL_ONE_ANSWER": "1"} if prints_one_answer(arguments) else {})},
    )


def codex(mind: LocalMind, arguments, project: Path) -> None:
    """Replace this process with Codex. The hooks belong to this launch, so the project is unchanged.

    Codex still asks the person to review the hooks the first time.
    """
    found = _ready(mind)
    os.environ.update(_environment(mind))
    print(banner(mind), file=sys.stderr)
    # Codex reads TOML here. JSON strings are valid TOML strings.
    hooks = [
        option
        for name, entry in mind.entries().items()
        for option in (
            "-c",
            'hooks.{}=[{{hooks=[{{type="command",command={},timeout={}}}]}}]'.format(
                name, json.dumps(entry["hooks"][0]["command"]), entry["hooks"][0]["timeout"]
            ),
        )
    ]
    guidance = json.dumps(retention.guidance(mind))
    mind.launch([*hooks, "-c", f"developer_instructions={guidance}", "-C", str(project), *arguments], **found)


def host_versions() -> dict[str, str | None]:
    """Which supported hosts are installed. A missing host is not an error."""
    versions = {}
    for host in ("claude", "codex"):
        try:
            versions[host] = subprocess.check_output(
                [host, "--version"], text=True, timeout=10, stdin=subprocess.DEVNULL
            ).strip()
        except (OSError, subprocess.SubprocessError):
            versions[host] = None
    return versions


def journal(mind: LocalMind, limit: int = 20) -> str:
    """What the mind has retained lately, for a person to read."""
    lines = []
    for row in retention.retained(mind, limit):
        who = "Abigail" if row["attribution"] == "self" else row["attribution"] or "unnamed speaker"
        lines.append(
            f"{row['retained_at'][:16].replace('T', ' ')}  {row['kind']}, {who}  ({row['key']}@{row['revision']})"
        )
        lines.append("    " + row["statement"])
        if row.get("context"):
            lines.append("    Applies: " + row["context"])
        for relation, target in row["relates"]:
            lines.append(f"    {relation.replace('_', ' ')} {target[1]}@{target[2]}")
    return "\n".join(lines) or "Nothing has been retained yet."


def commands(actions) -> None:
    """Declare the everyday commands."""
    install = actions.add_parser("setup", help="Create this mind, or update it to this version's suppliers.")
    install.add_argument("--domain", help="What this mind may remember, in a sentence.")
    install.add_argument("--participant", help="Your name, so your statements are attributed to you.")
    install.add_argument("--suppliers", type=Path, help="Directory for the supplier checkouts.")
    install.add_argument(
        "--ed", type=Path, help="Ed's ed-witness command, to enquire into the biblical text."
    )
    install.add_argument("--ed-corpus", type=Path, help="Ed's corpus database.")
    actions.add_parser("claude", help="Open Claude Code with this mind.", add_help=False)
    second = actions.add_parser("codex", help="Open Codex with this mind.", add_help=False)
    second.add_argument("--project", type=Path, default=Path.cwd())
    actions.add_parser("journal", help="Read what this mind retained lately.").add_argument(
        "--limit", type=int, default=20
    )
    for name, help_text in (
        ("show", "Read one memory with its grounds and earlier versions."),
        ("correct", "Put one memory right."),
        ("withdraw", "Stop using one memory."),
    ):
        command = actions.add_parser(name, help=help_text)
        command.add_argument("key")
        if name == "correct":
            command.add_argument("statement")
    begin = actions.add_parser("new", help="Begin an independent mind.")
    begin.add_argument("name")
    begin.add_argument("--domain", required=True, help="What it may remember, in a sentence.")
    begin.add_argument("--participant", help="Your name, so your statements are attributed to you.")
    begin.add_argument(
        "--exchange", help="A folder through which it exchanges conversations with other assistants."
    )
    begin.add_argument(
        "--trial", action="store_true", help="One to try things on, which 'abigail discard' can delete."
    )
    actions.add_parser("minds", help="List the minds here.").add_argument("--json", action="store_true")
    actions.add_parser("use", help="Choose the mind that opens when none is named.").add_argument("name")
    actions.add_parser("discard", help="Delete a mind that was begun with --trial.").add_argument("name")
    connect = actions.add_parser("kiro", help="Connect the Kiro of one project to this mind.")
    connect.add_argument("--project", type=Path, default=Path.cwd())
    connect.add_argument(
        "--ask-afterwards",
        action="store_true",
        help="Kiro CLI only: ask after each answer what it leaves to keep. This costs a second request.",
    )
    connect.add_argument("--remove", action="store_true")
    actions.add_parser("backup", help="Save this mind in one file.").add_argument("file", type=Path)
    bring = actions.add_parser(
        "restore", help="Bring a mind back from a backup. The copy cannot claim work until you say so."
    )
    bring.add_argument("file", type=Path)
    bring.add_argument("--as", dest="name", help="What to call it here.")
    move = actions.add_parser(
        "migrate",
        help="Move this mind to another name here, of this same version. This one stops claiming work, and the other one starts.",
    )
    move.add_argument("file", type=Path)
    move.add_argument("--as", dest="name", required=True, help="What to call it there.")
    wake = actions.add_parser(
        "activate", help="Let a restored copy claim work, where the original installation is not running."
    )
    wake.add_argument(
        "--recovery",
        action="store_true",
        help="You are saying that the original installation is not running. Abigail does not check that.",
    )
    told = actions.add_parser("report", help="Say what Abigail did badly, or well. It stays on this machine.")
    told.add_argument("kind", choices=tuple(reports.KINDS))
    told.add_argument("words")
    told.add_argument("--about", help="The memory or task it concerns, as a whole reference.")
    actions.add_parser("reports", help="Read what you reported, as text you can pass on.").add_argument(
        "--json", action="store_true"
    )
    actions.add_parser("now", help="What this mind understands, attends to, does and suggests.").add_argument(
        "--json", action="store_true"
    )
    look = actions.add_parser("look", help="Look at one thing, and what it is tied to.")
    look.add_argument("ref", help="A memory key, a task, an agenda item, or a full reference.")
    look.add_argument("--depth", type=int, help="Follow the links this many steps.")
    look.add_argument("--limit", type=int, default=30)
    look.add_argument("--json", action="store_true")
    work = actions.add_parser("tasks", help="List the work this mind knows of.")
    work.add_argument("view", nargs="?", default="open", choices=tasks.VIEWS)
    work.add_argument("--json", action="store_true")
    one = actions.add_parser("task", help="See one task, or answer for your own part in it.")
    one.add_argument("task")
    one.add_argument("answer", nargs="?", choices=tuple(ANSWERS))
    one.add_argument("words", nargs="?", help="Your reason, or what you did.")
    actions.add_parser(
        "view", help="Answer a program that shows this mind, such as Noah, over standard input and output."
    )
    agenda.commands(actions)
    exchange_cli.commands(actions)
    semantics_cli.commands(actions)


ANSWERS = {
    "accept": "undertake",
    "decline": "decline",
    "later": "defer",
    "done": "done",
    "enough": "realised",
    "release": "release",
    "still-enough": "still enough",
    "misread": "misread",
}


def answer(mind: LocalMind, args) -> str:
    """A person's own part in one task, given at the command line."""
    work = tasks.open_tasks(mind)
    work.catch_up()
    if args.answer:
        os.environ.update(_environment(mind))
        if not args.words:
            raise ValueError("Say why, or what you did, in a few words.")
        work.change(args.task, ANSWERS[args.answer], args.words, who="speaker", found=args.words)
    seen = work.find(task=args.task)
    lines = overview.task_lines(seen) + ["", "  History"]
    return "\n".join(
        lines
        + [
            f"  {row['at'][:16].replace('T', ' ')}  {row['what']}: {row['because']}"
            for row in seen["history"]
        ]
    )


WITHOUT_A_MIND = ("new", "minds", "use", "discard")


def arrange(args) -> None:
    """The commands about which minds there are."""
    try:
        if args.action == "new":
            print(
                json.dumps(
                    new(args.name, args.domain, args.participant, trial=args.trial, folder=args.exchange),
                    indent=2,
                    ensure_ascii=False,
                )
            )
        elif args.action == "minds":
            print(
                json.dumps(minds.listed(), indent=2, ensure_ascii=False)
                if args.json
                else minds.written(minds.listed())
            )
        elif args.action == "use":
            minds.select(args.name)
            print(banner(LocalMind(minds.place(args.name))))
        else:
            print(f"Deleted {minds.discard(args.name)}.")
    except (ValueError, OSError) as error:
        sys.exit(f"abigail: {error}")


ACTIONS = (
    "semantics",
    "think",
    "waiting",
    "exchange",
    "kiro",
    "report",
    "reports",
    "view",
    "now",
    "look",
    "tasks",
    "task",
    "setup",
    "claude",
    "codex",
    "journal",
    "agenda",
    "show",
    "correct",
    "withdraw",
    "backup",
    "restore",
    "migrate",
    "activate",
)


def execute(mind: LocalMind, args, rest) -> None:
    """Run one everyday command."""
    try:
        if args.action == "setup":
            print(
                json.dumps(
                    setup(
                        mind,
                        domain=args.domain,
                        participant=args.participant,
                        directory=args.suppliers,
                        ed=args.ed,
                        corpus=args.ed_corpus,
                    ),
                    indent=2,
                    ensure_ascii=False,
                )
            )
        elif args.action == "exchange":
            if not mind.profile.is_file():
                raise ValueError("There is no such mind yet. 'abigail new NAME --domain \"...\"' begins one.")
            exchange_cli.execute(mind, args)
        elif args.action in ("semantics", "think", "waiting"):
            os.environ.update(_environment(mind))
            semantics_cli.execute(mind, args)
        elif args.action == "view":
            view.start(mind)
        elif args.action == "kiro":
            print(
                json.dumps(
                    hosts.connect_kiro(
                        mind, args.project, afterwards=args.ask_afterwards, remove=args.remove
                    ),
                    indent=2,
                    ensure_ascii=False,
                )
            )
        elif args.action == "report":
            print(
                json.dumps(
                    reports.report(mind, args.kind, args.words, args.about), indent=2, ensure_ascii=False
                )
            )
        elif args.action == "reports":
            print(
                json.dumps(reports.reported(mind), indent=2, ensure_ascii=False)
                if args.json
                else reports.shared(reports.reported(mind))
            )
        elif args.action == "now":
            found = overview.now(mind)
            print(json.dumps(found, indent=2, ensure_ascii=False) if args.json else overview.written(found))
        elif args.action == "look":
            seen = navigation.Navigator(mind)
            seen = (
                seen.walk(args.ref, args.depth, args.limit) if args.depth else seen.look(args.ref, args.limit)
            )
            print(json.dumps(seen, indent=2, ensure_ascii=False) if args.json else navigation.shown(seen))
        elif args.action == "tasks":
            os.environ.update(_environment(mind))
            found = {"tasks": []}
            if tasks.begun(mind):
                work = tasks.open_tasks(mind)
                work.catch_up()
                found = work.find(args.view, limit=None)
            print(
                json.dumps(found, indent=2, ensure_ascii=False)
                if args.json
                else "\n".join(line for row in found["tasks"] for line in overview.task_lines(row))
                or "Nothing here."
            )
        elif args.action == "task":
            print(answer(mind, args))
        elif args.action == "agenda":
            print(json.dumps(agenda.execute(mind, args), indent=2, ensure_ascii=False))
        elif args.action in ("show", "withdraw"):
            print(json.dumps(getattr(controls, args.action)(mind, args.key), indent=2, ensure_ascii=False))
        elif args.action == "correct":
            print(json.dumps(controls.correct(mind, args.key, args.statement), indent=2, ensure_ascii=False))
        elif args.action == "backup":
            print(json.dumps(controls.backup(mind, args.file.expanduser()), indent=2))
        elif args.action == "restore":
            print(json.dumps(controls.restore(mind, args.file.expanduser()), indent=2))
        elif args.action == "migrate":
            print(
                json.dumps(
                    controls.migrate(mind, args.file.expanduser(), LocalMind(minds.free(args.name))), indent=2
                )
            )
        elif args.action == "activate":
            print(json.dumps(controls.activate(mind, recovery=args.recovery), indent=2))
        elif args.action == "claude":
            claude(mind, rest)
        elif args.action == "codex":
            codex(mind, rest, args.project.resolve())
        else:
            print(journal(mind, args.limit))
    except subprocess.CalledProcessError as error:
        sys.exit(
            f"abigail: could not fetch a supplier ({' '.join(map(str, error.cmd[:4]))} …). Check the network."
        )
    except (ValueError, FileNotFoundError) as error:
        sys.exit(f"abigail: {error}")
