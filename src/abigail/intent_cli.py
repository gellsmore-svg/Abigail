"""Explicit cognitive modelling for a single approved domain and route."""

import json
from pathlib import Path

from . import intent_governance as governance
from . import intent_work as rem
from .boundary import require
from .intent_store import Store
from .quiet_worker import ClaudeRunner, CodexRunner


def commands(actions):
    def add(name, *, key=False, revision=False):
        parser = actions.add_parser("ci-" + name)
        if key:
            parser.add_argument("key")
        if revision:
            parser.add_argument("--revision", type=int, required=True)
        return parser

    grant = add("grant", revision=True)
    grant.add_argument("--purpose", required=True)
    grant.add_argument("--provider", choices=("codex", "claude"), required=True)
    grant.add_argument("--input", nargs=3, metavar=("KEY", "REV", "FACET"), action="append", required=True)
    reauthorise = add("reauthorise", key=True, revision=True)
    reauthorise.add_argument("--from-revision", type=int, required=True)
    reauthorise.add_argument("--to-revision", type=int, required=True)
    reauthorise.add_argument("--purpose", required=True)
    reauthorise.add_argument("--provider", choices=("codex", "claude"), required=True)
    source = add("revoke-source", key=True, revision=True)
    source.add_argument("--purpose", required=True)
    source.add_argument("--provider", choices=("codex", "claude"), required=True)
    add("revoke")
    status = add("inspect")
    status.add_argument("key", nargs="?")
    status.add_argument("--revision", type=int)
    term = add("define", key=True, revision=True)
    bind = add("bind", key=True, revision=True)
    for name in ("term", "role", "reason"):
        bind.add_argument("--" + name, required=True)
    bind.add_argument("--term-revision", type=int, required=True)
    term.add_argument("--function", action="append", required=True)
    term.add_argument("--basis", action="append", default=[])
    for option in ("ground", "label", "sense"):
        term.add_argument("--" + option, required=True)
    target = add("reference", key=True)
    target.add_argument("--project", type=Path, required=True)
    target.add_argument("--layer", choices=("product", "metamodel"), required=True)
    target.add_argument("--identity", required=True)
    target.add_argument("--model-revision", required=True)
    job = add("stage")
    job.add_argument("--mode", choices=("fixed", "directed", "hybrid"), default="hybrid")
    job.add_argument("--trigger", required=True)
    job.add_argument("--question", required=True)
    job.add_argument("--reopen")
    run = add("run", key=True)
    run.add_argument("--seconds", type=int, default=240)
    run.add_argument("--idle", type=int, default=30)
    run.add_argument("--model", required=True)
    run.add_argument("--provider", choices=("codex", "claude"), required=True)
    ask = add("ask")
    ask.add_argument("question")
    ask.add_argument("--provider", choices=("codex", "claude"), required=True)
    ask.add_argument("--model", required=True)
    add("work", key=True).add_argument("--revision", type=int)
    for name in ("withdraw", "split", "rename", "reconcile"):
        op = add(name, key=True, revision=True)
        op.add_argument("--reason", required=True)
        if name == "split":
            op.add_argument("--children", type=Path, required=True)
        if name == "rename":
            op.add_argument("--label", required=True)
        if name == "reconcile":
            op.add_argument("--other", required=True)


def execute(mind, args):
    action = args.action.removeprefix("ci-")
    store = Store(mind)
    if action == "grant":
        return store.configure(
            args.provider, args.purpose, [(k, int(r), f) for k, r, f in args.input], args.revision
        )
    if action == "reauthorise":
        return store.reauthorise(
            args.key,
            args.revision,
            args.from_revision,
            args.to_revision,
            args.purpose,
            args.provider,
        )
    if action == "revoke-source":
        return store.revoke_source(args.key, args.revision, args.purpose, args.provider)
    if action == "revoke":
        return store.revoke()
    if action == "inspect":
        return store.inspect(args.key, args.revision)
    if action == "work":
        return rem.inspect(store, args.key, args.revision)
    if action == "bind":
        return governance.bind(
            store, args.key, args.revision, args.term, args.term_revision, args.role, args.reason
        )
    if action == "define":
        return store.define(
            args.key, args.label, args.sense, args.function, args.ground, args.revision, args.basis
        )
    if action == "reference":
        return governance.attach(
            store, args.key, args.project, args.layer, args.identity, args.model_revision
        )
    if action == "stage":
        return {"job": rem.stage(store, args.mode, args.trigger, args.question, args.reopen)}
    if action in ("run", "ask"):
        provider = CodexRunner if args.provider == "codex" else ClaudeRunner
        if action == "ask":
            return rem.ask(store, provider(args.model), args.question)
        return rem.run(store, args.key, provider(args.model), seconds=args.seconds, idle=args.idle)
    children = None
    if action == "split":
        require(args.children.stat().st_size <= 4096)
        children = json.loads(args.children.read_text())
        require(isinstance(children, list) and all(isinstance(c, dict) for c in children))
    return governance.edit(
        store,
        args.key,
        args.revision,
        action,
        args.reason,
        label=getattr(args, "label", None),
        children=children,
        other=getattr(args, "other", None),
    )
