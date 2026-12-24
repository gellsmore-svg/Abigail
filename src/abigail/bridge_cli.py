"""Local operator commands. No bridge permissions are granted to interactive agents."""

from pathlib import Path

from . import boundary, bridge, reconciliation
from .interactive import LocalMind
from .quiet_worker import ClaudeRunner, CodexRunner


def commands(actions):
    def add(name):
        return actions.add_parser("bridge-" + name)

    def route(parser, many=False):
        parser.add_argument(
            "--provider", choices=("codex", "claude"), required=True, action="append" if many else "store"
        )

    setup = add("init")
    setup.add_argument("--purpose", required=True)
    setup.add_argument("--member", type=Path, action="append", required=True)
    for name in ("share", "revoke"):
        parser = add(name)
        parser.add_argument("key")
        parser.add_argument("--hub", type=Path, required=True)
        if name == "share":
            parser.add_argument("--revision", type=int, required=True)
            parser.add_argument("--ground", action="append", required=True)
            for option in ("purpose", "authority", "applicability"):
                parser.add_argument("--" + option, required=True)
            route(parser, True)
    types = add("types")
    types.add_argument("--name")
    types.add_argument("--revision", type=int)
    define = add("define")
    define.add_argument("name")
    define.add_argument("--definition", required=True)
    define.add_argument("--classification", action="append", required=True)
    define.add_argument("--revision", type=int, required=True)
    run = add("run")
    route(run)
    run.add_argument("--model", required=True)
    run.add_argument("--seconds", type=int, default=240)
    ask = add("ask")
    route(ask)
    ask.add_argument("--model", required=True)
    ask.add_argument("question")
    view = add("view")
    route(view)
    view.add_argument("--revision", type=int)
    route(add("duplicates"))
    for name in ("nominate", "examine", "reverse", "hearing"):
        parser = add(name)
        route(parser)
        parser.add_argument("left")
        parser.add_argument("right")
        parser.add_argument("--revision", type=int, required=name != "hearing")
        if name != "hearing":
            parser.add_argument("--reason", required=True)
            parser.add_argument("--dissent", required=True)
        if name == "examine":
            parser.add_argument("--outcome", choices=reconciliation.OUTCOMES, required=True)


def execute(mind, args):
    action = args.action.removeprefix("bridge-")
    if action == "init":
        return bridge.initialise(mind, args.purpose, [LocalMind(path) for path in args.member])
    if action == "share":
        return boundary.share(
            mind,
            LocalMind(args.hub),
            args.key,
            args.revision,
            args.ground,
            args.authority,
            args.applicability,
            args.provider,
            args.purpose,
        )
    if action == "revoke":
        return boundary.revoke(mind, LocalMind(args.hub), args.key)
    if action == "types":
        return bridge.catalogue(mind, args.name, args.revision)
    if action == "define":
        return bridge.define(mind, args.name, args.definition, args.classification, args.revision)
    if action in ("run", "ask"):
        runner = CodexRunner if args.provider == "codex" else ClaudeRunner
        if action == "ask":
            return bridge.ask(mind, args.provider, runner(args.model), args.question)
        return {"published": bridge.run(mind, args.provider, runner(args.model), args.seconds)}
    if action == "view":
        return bridge.view(mind, args.provider, args.revision)
    if action == "duplicates":
        return reconciliation.candidates(mind, args.provider)
    if action == "hearing":
        return reconciliation.inspect(mind, args.provider, args.left, args.right, args.revision)
    return reconciliation.decide(
        mind,
        args.provider,
        args.left,
        args.right,
        args.revision,
        args.reason,
        args.dissent,
        outcome=getattr(args, "outcome", None),
        reverse=action == "reverse",
    )
