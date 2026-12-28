"""Opt-in Codex host for one isolated, Tirzah-backed local mind."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from functools import lru_cache
from pathlib import Path

from . import __version__, hosts, installer, suppliers
from .files import atomic, exclusive_lock, own_what_is_made, read_json, remove
from .tirzah_pin import TIRZAH_PIN as TIRZAH
from .tirzah_pin import load_consumer

KETURAH = suppliers.revision("keturah")
ADMIN = "host"
READER = "interactive"
MEMORY = "memory"
PROPOSALS = "proposals"
EVENTS = "events"
AUTHORITY = "authority"
GUIDANCE = """For questions that depend on previously established local knowledge, consult the
available Abigail memory before answering. Use only pertinent candidates and cite
the exact source key and revision. Say when scoped memory supplies no evidence.
When explicitly asked to retain a grounded learning, propose it only if the
contribution capability is available. Preserve its pending status in your answer.
"""
HOOKS = ("SessionStart", "UserPromptSubmit", "Stop")
MAX_HOOK_BYTES = 65536
HOOK_WAIT = 15  # seconds. A machine that scans every file it opens can need several for the first message


@lru_cache(maxsize=64)
def supplier(path: str, expected: str) -> None:
    """Verify a supplier checkout, once in each process, and make its source importable."""
    root = Path(path)
    revision, clean = suppliers.state(root)
    if revision != expected or not clean:
        raise ValueError(f"Expected a clean supplier checkout at {expected}: {path}")
    source = str(root / "src")
    if source not in sys.path:
        sys.path.insert(0, source)


class LocalMind:
    """One persistent mind in one local directory."""

    def __init__(self, home: Path):
        self.home = home.resolve()
        self.profile = self.home / "profile.json"
        self.paused = self.home / "paused"
        self.document = self.home / "mind.json"  # where a mind was kept before the record log
        self.log = self.home / "log"
        self._engines: dict = {}
        self.arrived: tuple[str, str] | None = None  # what the start of this session found in an exchange
        self.by: dict = {}  # the host and model that reason in this process, as far as that is known

    def configured(self) -> dict:
        """This mind's settings. In a distribution its suppliers are the ones delivered with this Abigail, whatever it was used with before."""
        config = read_json(self.profile)
        if delivered := {name: str(path) for name, path in suppliers.bundled().items()}:
            config |= {"tirzah": delivered["tirzah"], "keturah": delivered["keturah"], "suppliers": delivered}
        return config

    def open(self):
        config = self.configured()
        supplier(config["tirzah"], TIRZAH)
        consumer = load_consumer(Path(config["tirzah"]))
        return consumer, self._engine(consumer)

    def _engine(self, consumer):
        """This mind's engine, over Tirzah's record log."""
        from .mind_log import open_log

        if self.document.exists() and not (self.log / "records.jsonl").exists():
            raise ValueError("This mind is still in its earlier store. Run 'abigail setup' to move it. Nothing is lost.")

        thread = threading.get_ident()  # each thread has its own handle on the log
        if thread not in self._engines or not self._engines[thread].store.index.path.exists():
            self._engines[thread] = open_log(consumer, self.log, administrator=ADMIN)
            self._engines[thread].store.by = lambda: {name: value for name, value in self.by.items() if value}
        return self._engines[thread]

    def initialise(self, tirzah: Path, keturah: Path) -> None:
        config = {"tirzah": str(tirzah.resolve()), "keturah": str(keturah.resolve())}
        supplier(config["tirzah"], TIRZAH)
        supplier(config["keturah"], KETURAH)
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        with exclusive_lock(self.home / "init.lock"):
            if self.profile.exists():
                previous = read_json(self.profile)
                if any(previous.get(name) != root for name, root in config.items()):
                    raise ValueError("This mind already has a different supplier configuration.")
                return
            consumer = load_consumer(Path(config["tirzah"]))
            engine = self._engine(consumer)
            with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
                change.grant(READER, MEMORY, {"read"})
                change.grant(READER, PROPOSALS, {"read", "write"})
            atomic(self.profile, config)

    def upgrade_suppliers(self, tirzah: Path, keturah: Path) -> dict | None:
        """Point an existing local mind at the reviewed pins, moving it to the record log if it is not there yet."""
        config = {"tirzah": str(tirzah.resolve()), "keturah": str(keturah.resolve())}
        supplier(config["tirzah"], TIRZAH)
        supplier(config["keturah"], KETURAH)
        with exclusive_lock(self.home / "authority.lock"), exclusive_lock(self.home / "init.lock"):
            profile = read_json(self.profile)
            consumer = load_consumer(tirzah)
            from .moving import move

            moved = move(self, consumer)
            engine = self._engine(consumer)
            engine.read_exact(READER, scopes=(MEMORY,))
            atomic(self.profile, {**profile, **config})
        return moved

    def capture(self, key: str, text: str, replace: bool = False):
        tz, engine = self.open()
        revision = engine.revision(ADMIN, MEMORY)
        try:
            prior = engine.latest(ADMIN, MEMORY, "source", key)
        except tz.Unavailable:
            prior = None
        if bool(prior) != replace:
            raise ValueError("Use --replace for an existing source, without it for a new source.")
        with engine.edit(ADMIN, revision) as change:
            return change.source(key, MEMORY, text, prior=prior).data()

    def recall(self, query: str, *, graph: bool = True, context=()):
        if self.paused.exists():
            return {"status": "paused", "candidates": []}
        tz, engine = self.open()
        from .retrieval import recall

        return recall(tz, engine, READER, MEMORY, query, graph=graph, context=context)

    @staticmethod
    def grant_key(session: str) -> str:
        if not isinstance(session, str) or re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", session) is None:
            raise ValueError("Use a proposal session label of 1 to 80 letters, digits, underscores or hyphens.")
        return f"proposal-session-{session}"

    def set_grant(self, session: str, allowed: bool, *, ttl: int = 900):
        if type(ttl) is not int or not 1 <= ttl <= 3600:
            raise ValueError("Choose a proposal grant duration of 1 to 3600 seconds.")
        key = self.grant_key(session)
        tz, engine = self.open()
        expected = engine.revision(ADMIN, AUTHORITY)
        try:
            prior = engine.latest(ADMIN, AUTHORITY, "source", key)
        except tz.Unavailable:
            prior = None
        value = {"expires": int(time.time()) + ttl, "lease": None} if allowed else {"expires": 0, "lease": None}
        with engine.edit(ADMIN, expected) as change:
            change.source(key, AUTHORITY, json.dumps(value), prior=prior)

    def claim_grant(self, session: str) -> str:
        tz, engine = self.open()
        expected = engine.revision(ADMIN, AUTHORITY)
        ref = self.proposal_grant(tz, engine, session)
        if ref is None or self.paused.exists():
            raise ValueError("The proposal grant is expired, revoked or already used.")
        data = json.loads(engine.read(ADMIN, ref)["text"])
        token = secrets.token_hex(24)
        data["lease"] = token
        with engine.edit(ADMIN, expected) as change:
            change.require_current(ref)
            change.source(ref.key, AUTHORITY, json.dumps(data), prior=ref)
        return token

    def proposal_grant(self, tz, engine, session: str | None, lease: str | None = None):
        if session is None:
            return None
        try:
            reference = engine.latest(ADMIN, AUTHORITY, "source", self.grant_key(session))
            raw = engine.read(ADMIN, reference)["text"]
            grant = json.loads(raw)
            if (isinstance(grant, dict) and grant.get("lease") == lease
                    and type(grant.get("expires")) is int and grant["expires"] > time.time()):
                return reference
            return None
        except (tz.Unavailable, ValueError):
            return None

    def allows_mcp(self, name: str, session: str | None, lease: str | None = None) -> bool:
        if self.paused.exists():
            return False
        tz, engine = self.open()
        try:
            engine.read_exact(READER, scopes=(MEMORY,))
            if name in {"abigail.recall", "abigail.prepare_scrutiny", "abigail.finish_scrutiny", "abigail.inquiry"}:
                return True
            if name == "abigail.context":
                engine.read_exact(READER, scopes=(MEMORY, "meanings"))
                return True
            if (name in {"abigail.retain", "abigail.select_inquiry", "abigail.define"}
                    or name.startswith(("abigail.enquiry_", "abigail.agenda_", "abigail.task_", "abigail.exchange_", "abigail.graph_", "abigail.mind_",
                                        "abigail.cognition_", "abigail.scrutiny_", "abigail.work_"))):
                # Domain-level opt-in only: ordinary cognitive retention needs no per-item grant.
                from . import retention

                return bool(retention.settings(self).get("enabled"))
            if name != "abigail.propose" or session is None:
                return False
            engine.revision(READER, PROPOSALS)
            return self.proposal_grant(tz, engine, session, lease) is not None
        except (tz.Unavailable, tz.Denied):
            return False

    def proposes(self, session: str | None) -> bool:
        return self.allows_mcp("abigail.propose", session)

    def propose(
        self, key: str, revision: int, start: int, end: int, statement: str, *,
        session: str | None = None, lease: str | None = None,
    ):
        if self.paused.exists():
            return {"status": "paused"}
        if session is None:
            return {"status": "unavailable"}
        if not isinstance(statement, str) or not statement.strip() or len(statement) > 400:
            raise ValueError("A proposal needs a statement of at most 400 characters.")
        tz, engine = self.open()
        try:
            expected = engine.revision(READER, PROPOSALS)
            grant = self.proposal_grant(tz, engine, session, lease)
            if grant is None:
                return {"status": "unavailable"}
            source = tz.Ref("source", key, revision)
            if source != engine.latest(READER, MEMORY, "source", key):
                return {"status": "unavailable"}
            evidence = engine.read_span(READER, tz.Span(source, start, end))
            evidence.pop("text")
            data = {
                "statement": statement.strip(),
                "state": "proposed",
                "grounding": evidence,
                "authority": grant.data(),
            }
            identity = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
            with exclusive_lock(self.home / "authority.lock"), engine.edit(READER, expected) as change:
                if self.paused.exists():
                    return {"status": "paused"}
                if self.proposal_grant(tz, engine, session, lease) != grant:
                    return {"status": "unavailable"}
                change.require_current(source)
                work = change.work("proposal-" + identity, PROPOSALS, data, trigger=source)
        except (tz.Unavailable, tz.Denied, tz.Conflict):
            return {"status": "unavailable"}
        return {"status": "proposed", "reference": work.data()}

    def pause(self, paused: bool):
        with exclusive_lock(self.home / "authority.lock"):
            (self.home / "authority.lock").touch()
            if paused:
                self.paused.touch(mode=0o600)
                for path in (self.home / "turns").glob("*.json"):
                    remove(path)
            else:
                remove(self.paused)

    def related(self, key: str, revision: int):
        if self.paused.exists():
            return {"status": "paused", "paths": []}
        tz, engine = self.open()
        source = tz.Ref("source", key, revision)
        try:
            if source != engine.latest(READER, MEMORY, "source", key):
                raise tz.Unavailable("Requested material is unavailable.")
            paths = engine.related(READER, MEMORY, source, depth=2, limit=6)
            references = dict.fromkeys(
                [source] + [tz.Ref(*edge["assertion"]) for path in paths for edge in path["path"]]
                + [tz.Ref(*path["ref"]) for path in paths]
            )
            engine.read_exact(READER, *references, scopes=(MEMORY,))
        except tz.Unavailable:
            return {"status": "unavailable", "paths": []}
        return {"status": "available", "paths": paths}

    def event(self, event: dict):
        if self.paused.exists():
            return
        if not isinstance(event, dict):
            raise ValueError("Expected a lifecycle event object.")
        name, session, turn = (event.get(field) for field in ("hook_event_name", "session_id", "turn_id"))
        if name not in HOOKS or not isinstance(session, str) or not 1 <= len(session) <= 120:
            raise ValueError("Invalid lifecycle event.")
        if turn is None:
            turn = event.get("prompt_id")  # Claude Code names the turn identifier prompt_id
        if name != "SessionStart" and (not isinstance(turn, str) or not 1 <= len(turn) <= 120):
            raise ValueError("Turn-scoped events require a turn identifier.")
        from . import exchange, minds, retention

        started, context = time.monotonic(), None
        if name == "SessionStart":
            from .attention import Given

            Given.forget(self, session)
            self.model_of(event)
            context = f"This conversation is with the Digital Mind called '{minds.name_of(self)}'. Say so if someone asks which mind this is."
            try:
                self.arrived = exchange.at_start(self)
            except Exception as error:  # a folder that something else keeps in step may fail in many ways, and none may stop a session
                self.arrived = (f"The exchange folder could not be looked at ({type(error).__name__}: {error})",) * 2
            if self.arrived:
                context += " " + self.arrived[1]
        if retention.settings(self).get("enabled"):
            handle = retention.observe(self, event)
            if handle and name == "Stop":
                context = retention.ask(handle)
            elif handle:
                context = retention.pertinent_context(self, event["prompt"], handle,
                                                      graph=os.environ.get("ABIGAIL_LEXICAL_ONLY") != "1")
                if root := os.environ.get("ABIGAIL_HOOK_MAHALATH"):
                    from .native_cognition import visible_meanings

                    semantic = visible_meanings(self, Path(root), event["prompt"], turn)
                    if semantic:
                        context += "\n" + semantic
        self.note({"event": name, "session": session, "turn": turn if name != "SessionStart" else None}, time.monotonic() - started)
        return context

    def note(self, event: dict, took: float | None = None) -> None:
        """Log a lifecycle event once, beside the mind and not in it. It records operation, not understanding."""
        path = self.home / "events.jsonl"
        if event not in self.events(64):
            with path.open("a", encoding="utf-8") as log:
                log.write(json.dumps({**event, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **({} if took is None else {"ms": round(took * 1000)})}) + "\n")

    def events(self, limit: int = 16, *, whole: bool = False) -> list[dict]:
        """The latest lifecycle events, oldest first. ``whole`` adds when each was, and how long it took."""
        path = self.home / "events.jsonl"
        if not path.exists():
            return []
        with path.open("rb") as log:
            log.seek(max(0, path.stat().st_size - 400 * limit))
            lines = log.read().decode(errors="ignore").splitlines()[-limit:]
        kept = [json.loads(line) for line in lines if line.startswith("{") and line.endswith("}")]
        return kept if whole else [{name: row[name] for name in ("event", "session", "turn")} for row in kept]

    def model_of(self, event: dict) -> str | None:
        """The model that a host names, now or when this conversation started. Not every host does."""
        named, path = event.get("model"), self.home / "models.json"
        try:
            held = read_json(path)
        except (FileNotFoundError, ValueError):
            held = {}
        session = event["session_id"]
        if not isinstance(named, str) or not named.strip():
            return held.get(session)
        if held.get(session) != named[:80]:
            atomic(path, dict([*((key, value) for key, value in held.items() if key != session), (session, named[:80])][-50:]))
        return named[:80]

    def store(self) -> dict:
        """How much this mind holds, and the room on its disk. Tirzah's record log sets no limit of its own."""
        _, engine = self.open()
        with engine.store.indexed() as index:
            held = index.memories()
        return {"memories": held, "bytes": (self.log / "records.jsonl").stat().st_size,
                "revision": engine.store.revision(), "free_bytes": shutil.disk_usage(self.home).free}

    def claude_config(self, *, cognition=False, mahalath=None, milcah=None, deborah=None, run=None, host="Claude Code", model=None) -> dict:
        command = [*self.command("mcp"), "--host", host, *(["--model", model] if model else [])]
        if run:
            command.extend(("--run", run))
        if not cognition:
            command.append("--read-only")
        for name, root in (("mahalath", mahalath), ("milcah", milcah), ("deborah", deborah)):
            if root is not None:
                command.extend((f"--{name}-root", str(root.resolve())))
        # alwaysLoad saves the model a separate call to look the tools up.
        return {"mcpServers": {"abigail": {"type": "stdio", "command": command[0], "args": command[1:],
                                           "alwaysLoad": True}}}

    def claude_files(self, directory: Path, *, mahalath=None, milcah=None, deborah=None, afterwards=True, run=None, model=None) -> dict:
        """Write opt-in Claude Code configuration for the same local mind."""
        from . import retention

        directory = directory.resolve()
        directory.mkdir(parents=True, exist_ok=True)
        hook = self.command("hook") + (["--mahalath-root", str(mahalath.resolve())] if mahalath is not None else [])
        # With args, Claude Code starts the program itself. No shell has to read these paths, on Windows either.
        settings = {"hooks": {name: [{"hooks": [{"type": "command", "command": hook[0], "args": hook[1:], "timeout": HOOK_WAIT}]}]
                              for name in HOOKS}}
        enabled = retention.settings(self).get("enabled")
        files = {"mcp": directory / "abigail-mcp.json", "settings": directory / "abigail-settings.json",
                 "guidance": directory / "abigail-guidance.md"}
        atomic(files["mcp"], self.claude_config(cognition=enabled, mahalath=mahalath, milcah=milcah, deborah=deborah, run=run, model=model))
        atomic(files["settings"], settings)
        files["guidance"].write_text(retention.guidance(self, afterwards=afterwards) + "\n", encoding="utf-8")
        return {name: str(path) for name, path in files.items()}

    def command(self, action: str) -> list[str]:
        return [*hosts.program(), "--mind", str(self.home), action]

    def entries(self):
        return {
            name: {"hooks": [{"type": "command", "command": hosts.quoted(self.command("hook")), "timeout": HOOK_WAIT}]}
            for name in HOOKS
        }

    def owns_hook(self, entry):
        if not isinstance(entry, dict) or set(entry) != {"hooks"}:
            return False
        hooks = entry["hooks"]
        if not isinstance(hooks, list) or len(hooks) != 1 or not isinstance(hooks[0], dict):
            return False
        hook = hooks[0]
        if set(hook) != {"type", "command", "timeout"} or hook["type"] != "command" or hook["timeout"] not in (5, HOOK_WAIT):
            return False
        command = hook["command"]
        if not isinstance(command, str):
            return False
        words = hosts.words(command)
        return (
            len(words) == len(self.command("hook")) and Path(words[0]).is_absolute() and Path(words[0]).name.startswith("python")
            and words[1:] == self.command("hook")[1:]
        ) or words == self.command("hook")

    def install(self, project: Path, remove: bool = False):
        directory = project.resolve() / ".codex"
        if remove and not directory.exists():
            return
        directory.mkdir(exist_ok=True)
        if directory.is_symlink():
            raise ValueError("The project .codex directory must be a local directory.")
        path = directory / "hooks.json"
        with exclusive_lock(directory / ".abigail-install.lock"):
            if path.is_symlink():
                raise ValueError("Refusing to replace a symlinked hooks file.")
            current = read_json(path) if path.exists() else {}
            hooks = current.setdefault("hooks", {})
            before = json.dumps(hooks)
            for name, entry in self.entries().items():
                current_entries = hooks.get(name, [])
                owned = [index for index, item in enumerate(current_entries) if self.owns_hook(item)]
                if not remove and len(owned) == 1 and current_entries[owned[0]] == entry:
                    continue
                if remove and not owned:
                    continue
                retained = [item for index, item in enumerate(current_entries) if index not in owned]
                if not remove:
                    retained.insert(owned[0] if owned else len(retained), entry)
                if retained:
                    hooks[name] = retained
                else:
                    hooks.pop(name, None)
            if json.dumps(hooks) != before:
                atomic(path, current)

    def mcp(
        self, session: str | None = None, lease: str | None = None, *, graph: bool = True,
        mahalath: Path | None = None, milcah: Path | None = None, inquiry_key: str | None = None,
        deborah: Path | None = None, read_only: bool = False, run: str | None = None, host: str | None = None, model: str | None = None,
    ):
        self.by = {"host": host, "model": model, "run": run}
        config = self.configured()
        supplier(config["keturah"], KETURAH)
        from keturah import Registry, capability, manifest
        from keturah.mcp import run_stdio_server, tool_contract_revision

        text = {"type": "string"}
        tools = [
            capability(
                "recall",
                "Find authorised source excerpts and bounded exact relationship candidates",
                input_schema={
                    "type": "object",
                    "properties": {"query": text},
                    "required": ["query"],
                    "additionalProperties": False,
                },
            ),
            capability(
                "propose",
                "Record a pending grounded contribution for human review",
                input_schema={
                    "type": "object",
                    "properties": {
                        "key": text,
                        "revision": {"type": "integer"},
                        "start": {"type": "integer"},
                        "end": {"type": "integer"},
                        "statement": text,
                    },
                    "required": ["key", "revision", "start", "end", "statement"],
                    "additionalProperties": False,
                },
            ),
        ]
        def tool(name, description, **properties):
            return capability(name, description, input_schema={
                "type": "object", "properties": properties, "required": list(properties),
                "additionalProperties": False,
            })

        from .native_cognition import NativeCognition

        native = NativeCognition(self, mahalath, milcah)
        handlers = {
            "abigail.recall": lambda query: self.recall(query, graph=graph),
            "abigail.propose": lambda **arguments: self.propose(**arguments, session=session, lease=lease),
        }
        integer = {"type": "integer"}
        if mahalath is not None:
            tools.append(tool(
                "context", "Find scoped candidate definitions automatically in an exact source excerpt",
                key=text, revision=integer, start=integer, end=integer,
            ))
            handlers["abigail.context"] = native.context
        if inquiry_key is not None:
            from .inquiry import disclosed

            tools.append(tool("inquiry", "Read a revision of the inquiry explicitly selected by the operator",
                              revision=integer))
            handlers["abigail.inquiry"] = lambda revision: disclosed(self, inquiry_key, revision)
        if milcah is not None:
            tools.extend((
                tool("prepare_scrutiny",
                     "Prepare a Milcah advisory assessment when requested. Each span has key, revision, start "
                     "and end. Put the proposed consequential transition last. Use the returned instructions "
                     "to form the JSON extraction and call finish_scrutiny with its token.",
                     spans={"type": "array", "items": {
                         "type": "object", "properties": {"key": text, "revision": integer, "start": integer, "end": integer},
                         "required": ["key", "revision", "start", "end"], "additionalProperties": False,
                     }}),
                tool("finish_scrutiny", "Check one prepared Milcah extraction and return the grounded advisory view",
                     token=text, response=text),
            ))
            handlers.update({"abigail.prepare_scrutiny": native.prepare, "abigail.finish_scrutiny": native.finish})

        from . import retention

        if not read_only and retention.settings(self).get("enabled"):
            tools.append(capability(
                "retain",
                "Retain a pertinent development in this mind's understanding, without asking permission: "
                "experience someone stated (quote their exact words), your own inference (give grounds), a question, "
                "a dissonance, a learning or a reopening condition. Give qualitative reasons under any of: "
                + ", ".join(retention.DIMENSIONS) + ". Retention is memory, not truth or action.",
                input_schema={
                    "type": "object",
                    "properties": {
                        "statement": {"type": "string", "description": f"One understanding, in at most {retention.MAX_STATEMENT} "
                                      "characters. Work that is longer is kept as several"}, "kind": {"type": "string", "enum": list(retention.KINDS)},
                        "attribution": {"type": "string", "description": "'speaker' for the person in this "
                                        "conversation (quote their exact words) or 'self' for your own understanding"},
                        "quote": text,
                        "reported_source": {"type": "string", "description": "Whoever told the speaker, as named in the quote. Give the "
                                            "same one when their report is corrected"},
                        "context": {"type": "string", "description": "A material scope or applicability qualification, "
                                    f"in at most {retention.MAX_CONTEXT} characters"},
                        "useful_when": {"type": "string", "description": "A later situation that would call for this, "
                                        "in the words someone might use then"},
                        "concept": {"type": "string", "pattern": "^" + retention.CONCEPT.pattern + "$",
                                    "description": "A stable key for a reusable grounded concept"},
                        "turn": {"type": "string", "description": "The current turn reference supplied by the prompt hook"},
                        "pertinence": {"type": "object", "properties": {d: text for d in retention.DIMENSIONS}},
                        "grounds": {"type": "array", "items": text, "description": "record keys from recall or "
                                    "earlier retains (e.g. u-3bdbe56ed4cbe34f), or 'this turn' for what was "
                                    "just retained from this message. Not prose"},
                        "relates": {"type": "array", "items": {"type": "object", "properties": {
                            "key": text, "relation": {"type": "string", "enum": list(retention.RELATIONS)}}}},
                        "supersedes": text,
                    },
                    "required": ["statement", "kind", "attribution", "pertinence", "turn"],
                    "additionalProperties": False,
                },
            ))
            def retain(**arguments):
                try:
                    return retention.retain(self, **arguments)
                except ValueError as error:
                    return {"status": "refused", "reason": str(error)}

            handlers["abigail.retain"] = retain
            tools.append(capability(
                "withdraw", "Stop using a memory when the person who said it, or whom your own conclusion concerns, asks "
                "you to forget it. To put something right, use retain with supersedes instead.",
                input_schema={"type": "object", "properties": {"key": text, "turn": text}, "required": ["key", "turn"],
                              "additionalProperties": False}))

            def withdraw(**arguments):
                from . import controls

                try:
                    return controls.withdraw_said(self, **arguments)
                except ValueError as error:
                    return {"status": "refused", "reason": str(error)}

            handlers["abigail.withdraw"] = withdraw
            if mahalath is not None:
                from .native_cognition import define

                tools.append(capability(
                    "define",
                    "Keep the meaning a term has here, when someone defines it or distinguishes it from another "
                    "sense. Quote their exact words containing the term. Existing senses are kept. If this refines "
                    "one of them, give its reference. The meaning is then offered whenever the term appears.",
                    input_schema={
                        "type": "object",
                        "properties": {"term": text, "sense": text, "quote": text, "turn": text,
                                       "refines": {"type": "string", "description": "An existing meaning reference"}},
                        "required": ["term", "sense", "quote", "turn"], "additionalProperties": False,
                    },
                ))

                def define_term(**arguments):
                    try:
                        return define(self, mahalath, **arguments)
                    except ValueError as error:
                        return {"status": "refused", "reason": str(error)}

                handlers["abigail.define"] = define_term
            if deborah is not None:
                from .native_cognition import select_inquiry

                tools.append(capability(
                    "select_inquiry",
                    "Check and retain a qualitative disposition for one existing question. "
                    "Give reopen_when for defer and trigger with distinct grounds for reopen. "
                    "Selection never dispatches an investigation.",
                    input_schema={
                        "type": "object",
                        "properties": {
                            "key": {"type": "string", "description": "Exact retained question key"},
                            "decision": {"type": "string", "enum": ["attend", "defer", "reopen", "no-change"]},
                            "dimensions": {"type": "object", "properties": {d: text for d in retention.DIMENSIONS},
                                           "additionalProperties": False},
                            "capacity": integer,
                            "turn": text,
                            "grounds": {"type": "array", "items": text, "description": "Exact source keys or key@revision"},
                            "quote": {"type": "string", "description": "Optional exact words from this visible prompt"},
                            "reopen_when": text,
                            "trigger": text,
                        },
                        "required": ["key", "decision", "dimensions", "capacity", "turn"],
                        "additionalProperties": False,
                    },
                ))

                def select(key, decision, dimensions, capacity, turn, grounds=None, quote="",
                           reopen_when=None, trigger=None):
                    judgement = {"decision": decision, "dimensions": dimensions}
                    if reopen_when is not None:
                        judgement["reopen_when"] = reopen_when
                    if trigger is not None:
                        judgement["trigger"] = trigger
                    try:
                        return select_inquiry(self, deborah, key=key, judgement=judgement, capacity=capacity,
                                              turn=turn, grounds=grounds or [], quote=quote)
                    except ValueError as error:
                        return {"status": "refused", "reason": str(error)}

                handlers["abigail.select_inquiry"] = select
        from . import (
            agenda,
            cognition,
            continuity,
            enquiry,
            everyday,
            exchange,
            expected,
            findings,
            graph,
            pool,
            scrutiny,
            self_description,
            tasks,
        )

        if not read_only and retention.settings(self).get("enabled"):
            if mahalath is not None:
                everyday.export_roots(self, replace=True)
            for part in (graph, self_description, *((cognition, scrutiny) if deborah is not None and milcah is not None else ())):
                declared, handled = part.tools(capability, self)
                tools.extend(declared)
                handlers.update(handled)
        if not read_only and retention.settings(self).get("enabled") and exchange.endpoints(self):
            declared, handled = exchange.tools(capability, self, run)
            tools.extend(declared)
            handlers.update(handled)
        if not read_only and retention.settings(self).get("enabled"):
            declared, handled = continuity.tools(capability, self)
            tools.extend(declared)
            handlers.update(handled)
        if not read_only and retention.settings(self).get("enabled") and tasks.root(self):
            for part in (tasks, pool, expected):
                declared, handled = part.tools(capability, self)
                tools.extend(declared)
                handlers.update(handled)
        if run is not None and tasks.root(self) and exchange.endpoints(self):
            declared, handled = findings.tools(capability, self)
            tools.extend(declared)
            handlers.update(handled)
        if not read_only and retention.settings(self).get("enabled") and agenda.received(self):
            declared, handled = agenda.tools(capability, self)
            tools.extend(declared)
            handlers.update(handled)
        if not read_only and retention.settings(self).get("enabled") and enquiry.configured(self):
            everyday.export_roots(self, replace=True)
            declared, handled = enquiry.tools(capability, self)
            tools.extend(declared)
            handlers.update(handled)
        if run is not None:
            from .worker import fenced

            handlers = {name: fenced(self, run, handler) for name, handler in handlers.items()}
        registry = Registry([manifest("abigail", version=__version__, capabilities=tools)])
        approved = {tool["name"]: tool_contract_revision(tool) for tool in registry.to_mcp()["tools"]}
        def arguments_match(tool, arguments):
            schema = tool["inputSchema"]
            kinds = {"string": str, "integer": int, "array": list, "object": dict, "boolean": bool}
            return set(schema["required"]) <= set(arguments) <= set(schema["properties"]) and all(
                type(value) is kinds[schema["properties"][key]["type"]] for key, value in arguments.items()
            )

        run_stdio_server(
            registry,
            handlers=handlers,
            authorize=lambda name, fingerprint: (
                approved.get(name) == fingerprint
                and (name != "abigail.propose" or lease is not None)
                and self.allows_mcp(name, session, lease)
            ),
            server_name="abigail-mind",
            max_result_bytes=64000 if enquiry.configured(self) else 48000,
            validate_arguments=arguments_match,
        )

    def launch(
        self, args, session: str | None = None, *, graph: bool = True,
        mahalath: Path | None = None, milcah: Path | None = None, inquiry_key: str | None = None,
        deborah: Path | None = None,
    ):
        from . import enquiry, everyday

        command = [*self.command("mcp"), "--host", "Codex"]
        if session is not None:
            command.extend(("--proposal-session", session, "--proposal-lease", self.claim_grant(session)))
        if not graph:
            command.append("--lexical-only")
        if inquiry_key is not None:
            command.extend(("--inquiry-key", inquiry_key))
        for name, root in (("mahalath", mahalath), ("milcah", milcah), ("deborah", deborah)):
            if root is not None:
                command.extend((f"--{name}-root", str(root.resolve())))
        options = {
            "command": command[0],
            "args": command[1:],
            "tool_timeout_sec": 120 if enquiry.configured(self) else 60,
            "default_tools_approval_mode": "prompt",
        }
        config = [
            arg
            for key, value in options.items()
            for arg in ("-c", f"mcp_servers.abigail.{key}={json.dumps(value)}")
        ]
        from . import retention

        if retention.settings(self).get("enabled"):
            overrides = ",".join(f'"abigail.{tool}"={{approval_mode="approve"}}' for tool in everyday.allowed(self))
            config.extend(("-c", "mcp_servers.abigail.tools={" + overrides + "}"))
        executable = [
            "codex", "-c", 'sandbox_mode="read-only"', "-c", 'approval_policy="on-request"', *config, *args,
        ]
        env = dict(os.environ)
        env.pop("ABIGAIL_HOOK_MAHALATH", None)
        if mahalath is not None:
            env["ABIGAIL_HOOK_MAHALATH"] = str(mahalath.resolve())
        env["ABIGAIL_LEXICAL_ONLY"] = "0" if graph else "1"
        hosts.start(executable, env)


def main(argv=None):
    own_what_is_made()
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", action="version", version=f"abigail {__version__}")
    parser.add_argument("--mind", help="A mind's name or folder. Defaults to $ABIGAIL_MIND, then the one chosen with 'abigail use'.")
    actions = parser.add_subparsers(dest="action", required=True)
    for command in ("init", "upgrade-suppliers"):
        setup = actions.add_parser(command)
        setup.add_argument("--tirzah-root", type=Path, required=True)
        setup.add_argument("--keturah-root", type=Path, required=True)
    capture = actions.add_parser("capture")
    capture.add_argument("key")
    capture.add_argument("file", type=Path)
    capture.add_argument("--replace", action="store_true")
    for name in ("install", "uninstall"):
        actions.add_parser(name).add_argument("project", type=Path)
    recall = actions.add_parser("recall")
    recall.add_argument("query")
    recall.add_argument("--lexical-only", action="store_true")
    related = actions.add_parser("related")
    related.add_argument("key")
    related.add_argument("revision", type=int)
    record_args = actions.add_parser("record-inquiry")
    record_args.add_argument("key")
    record_args.add_argument("file", type=Path)
    record_args.add_argument("--prior-revision", type=int)
    inquiry = actions.add_parser("inspect-inquiry")
    inquiry.add_argument("key")
    inquiry.add_argument("revision", type=int)
    reopening = actions.add_parser("assess-reopening")
    reopening.add_argument("key")
    reopening.add_argument("revision", type=int)
    reopening.add_argument("evidence", type=Path)
    inspect = actions.add_parser("inspect")
    inspect.add_argument("key")
    inspect.add_argument("revision", type=int)
    retain_cfg = actions.add_parser("retention")
    retain_cfg.add_argument("state", choices=("enable", "disable", "status"))
    retain_cfg.add_argument("--domain")
    actions.add_parser("retained")
    from . import bridge_cli, everyday, intent_cli, maturation, minds, ontology, research_cli

    everyday.commands(actions)
    bridge_cli.commands(actions)
    intent_cli.commands(actions)
    research_cli.commands(actions)
    maturation.commands(actions)
    ontology.commands(actions)
    claude_files = actions.add_parser("claude-files")
    claude_files.add_argument("directory", type=Path)
    for name in ("preview", "doctor", "status", "pending", "pause", "resume", "claude-config"):
        actions.add_parser(name)
    hook = actions.add_parser("hook")
    hook.add_argument("--host", choices=("kiro",))
    hook.add_argument("--afterwards", action="store_true")
    hook.add_argument("--mahalath-root", type=Path)
    grant = actions.add_parser("grant")
    grant.add_argument("session")
    grant.add_argument("--ttl", type=int, default=900)
    actions.add_parser("revoke").add_argument("session")
    mcp = actions.add_parser("mcp")
    mcp.add_argument("--proposal-session")
    mcp.add_argument("--proposal-lease")
    mcp.add_argument("--lexical-only", action="store_true")
    mcp.add_argument("--read-only", action="store_true")
    mcp.add_argument("--run", help=argparse.SUPPRESS)  # one session of the worker's
    mcp.add_argument("--host", help=argparse.SUPPRESS)  # which host this serves, and which model, if that is known
    mcp.add_argument("--model", help=argparse.SUPPRESS)
    mcp.add_argument("--everything", action="store_true", help="Every capability this mind is set up for.")
    launch = actions.add_parser("launch")
    launch.add_argument("--proposal-session")
    launch.add_argument("--lexical-only", action="store_true")
    for host in (mcp, launch, claude_files):
        host.add_argument("--mahalath-root", type=Path)
        host.add_argument("--deborah-root", type=Path)
        host.add_argument("--milcah-root", type=Path)
    for host in (mcp, launch):
        host.add_argument("--inquiry-key")
    launch.add_argument("codex_args", nargs=argparse.REMAINDER)
    stage = actions.add_parser("stage-reflection")
    stage.add_argument("key")
    stage.add_argument("file", type=Path)
    stage.add_argument("--deborah-root", type=Path, required=True)
    reflect = actions.add_parser("reflect-once")
    reflect.add_argument("key")
    reflect.add_argument("revision", type=int)
    reflect.add_argument("--deborah-root", type=Path, required=True)
    reflect.add_argument("--project", type=Path, required=True)
    reflect.add_argument("--model", required=True)
    actions.add_parser("inspect-reflection").add_argument("key")
    recover = actions.add_parser("release-reflection")
    recover.add_argument("key")
    recover.add_argument("revision", type=int)
    recover.add_argument("reason")
    recover.add_argument("--deborah-root", type=Path, required=True)
    args, rest = parser.parse_known_args(argv)
    if rest and args.action not in ("claude", "codex"):
        parser.error("unrecognised arguments: " + " ".join(rest))
    action = args.action
    if action in everyday.WITHOUT_A_MIND:
        return everyday.arrange(args)
    try:
        if action == "restore" and args.name:
            args.mind = str(minds.free(args.name))
        mind = LocalMind(minds.place(args.mind))
    except ValueError as error:
        sys.exit(f"abigail: {error}")
    if action in everyday.ACTIONS:
        return everyday.execute(mind, args, rest[1:] if rest[:1] == ["--"] else rest)
    everyday.export_roots(mind)
    if action.startswith("ci-"):
        try:
            result = intent_cli.execute(mind, args)
        except (ValueError, KeyError, TypeError, OSError, InterruptedError):
            result = {"status": "unavailable"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if action.startswith("rq-"):
        try:
            result = research_cli.execute(mind, args)
        except (ValueError, KeyError, TypeError, OSError, InterruptedError):
            result = {"status": "unavailable"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if action.startswith("bridge-"):
        try:
            result = bridge_cli.execute(mind, args)
        except (ValueError, OSError, InterruptedError):
            result = {"status": "unavailable"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if action.startswith("ontology-"):
        print(json.dumps(ontology.execute(mind, args), ensure_ascii=False, indent=2))
        return
    if action.startswith("quiet-"):
        print(json.dumps(maturation.execute(mind, args), ensure_ascii=False, indent=2))
        return
    if action == "hook":
        try:
            data = sys.stdin.buffer.read(MAX_HOOK_BYTES + 1)
            if len(data) > MAX_HOOK_BYTES:
                raise ValueError("Lifecycle event exceeds its size limit.")
            event = json.loads(data)
            if args.host:
                os.environ.update(everyday._environment(mind))
                event = hosts.from_kiro(mind, event, afterwards=args.afterwards)
            if root := args.mahalath_root or args.host and everyday.roots(mind).get("mahalath"):
                os.environ["ABIGAIL_HOOK_MAHALATH"] = str(root)
            context = mind.event(event)
        except Exception as error:
            context = None
            print("Abigail did not record this lifecycle event.", file=sys.stderr)
            if isinstance(locals().get("event"), dict) and event.get("hook_event_name") == "UserPromptSubmit":
                context = (f"Abigail's memory could not be read for this message ({type(error).__name__}). Tell the person so, "
                           "briefly, and answer without it. 'abigail doctor' may show why.")
        if args.host:
            print(hosts.for_kiro(event, context))
        elif context:
            shown = {"systemMessage": "\n".join([everyday.banner(mind), *(mind.arrived or ())[:1]])} if event["hook_event_name"] == "SessionStart" else {}
            print(json.dumps({"continue": True, **shown, "hookSpecificOutput": {
                "hookEventName": event["hook_event_name"], "additionalContext": context}}))
        else:
            print('{"continue":true}')
        return
    if action == "init":
        mind.initialise(args.tirzah_root, args.keturah_root)
    elif action == "upgrade-suppliers":
        mind.upgrade_suppliers(args.tirzah_root, args.keturah_root)
    elif action in ("install", "uninstall"):
        mind.install(args.project, action == "uninstall")
    elif action == "claude-config":
        print(json.dumps(mind.claude_config()))
    elif action == "retention":
        from . import retention

        if args.state == "status":
            print(json.dumps(retention.settings(mind)))
        else:
            print(json.dumps(retention.configure(mind, args.state == "enable", args.domain)))
    elif action == "retained":
        from . import retention

        print(json.dumps(retention.retained(mind), indent=1))
    elif action == "claude-files":
        print(json.dumps(mind.claude_files(
            args.directory, mahalath=args.mahalath_root, milcah=args.milcah_root, deborah=args.deborah_root)))
    elif action == "preview":
        print(json.dumps({"hooks": mind.entries(), "mcp": mind.command("mcp"), "project_guidance": GUIDANCE}))
    elif action in ("grant", "revoke"):
        mind.set_grant(args.session, action == "grant", ttl=getattr(args, "ttl", 900))
    elif action in ("pause", "resume"):
        mind.pause(action == "pause")
    elif action == "mcp":
        if args.everything:
            found = everyday._ready(mind)
            args.mahalath_root, args.milcah_root, args.deborah_root = found["mahalath"], found["milcah"], found["deborah"]
        mind.mcp(args.proposal_session, args.proposal_lease, graph=not args.lexical_only,
                 mahalath=args.mahalath_root, milcah=args.milcah_root, inquiry_key=args.inquiry_key,
                 deborah=args.deborah_root, read_only=args.read_only, run=args.run, host=args.host or ("Kiro" if args.everything else None), model=args.model)
    elif action == "launch":
        codex_args = args.codex_args[1:] if args.codex_args[:1] == ["--"] else args.codex_args
        mind.launch(codex_args, args.proposal_session, graph=not args.lexical_only,
                    mahalath=args.mahalath_root, milcah=args.milcah_root, inquiry_key=args.inquiry_key,
                    deborah=args.deborah_root)
    elif action == "capture":
        print(json.dumps(mind.capture(args.key, args.file.read_text(), args.replace)))
    elif action == "recall":
        print(json.dumps(mind.recall(args.query, graph=not args.lexical_only)))
    elif action == "related":
        print(json.dumps(mind.related(args.key, args.revision)))
    elif action in ("stage-reflection", "reflect-once", "inspect-reflection", "release-reflection"):
        from . import manual_reflection

        if action == "stage-reflection":
            result = manual_reflection.stage(mind, args.deborah_root, args.key, args.file)
        elif action == "reflect-once":
            result = manual_reflection.execute(mind, args.deborah_root, args.key, args.revision,
                                               args.project, args.model)
        elif action == "release-reflection":
            result = manual_reflection.release(mind, args.deborah_root, args.key, args.revision, args.reason)
        else:
            result = manual_reflection.work_record(mind, args.key)
        print(json.dumps(result))
    elif action == "assess-reopening":
        from .inquiry import assess_reopening

        print(json.dumps(assess_reopening(mind, args.key, args.revision, json.loads(args.evidence.read_text()))))
    elif action in ("record-inquiry", "inspect-inquiry"):
        from .inquiry import inspect, record

        if action == "record-inquiry":
            print(json.dumps(record(mind, args.key, json.loads(args.file.read_text()), args.prior_revision)))
        else:
            print(json.dumps(inspect(mind, args.key, args.revision)))
    else:
        tz, engine = mind.open()
        if action == "inspect":
            data = engine.read(READER, tz.Ref("source", args.key, args.revision))
        elif action == "pending":
            data = [
                engine.read(READER, ref) for ref in engine.list_latest(READER, PROPOSALS, "work", limit=16)
            ]
        else:
            from . import retention, tasks

            data = {
                "mind": str(mind.home),
                "paused": mind.paused.exists(),
                "tirzah": TIRZAH,
                "keturah": KETURAH,
                "retention": retention.settings(mind),
                "store": mind.store(),
                "events": mind.events(),
            }
            if action == "doctor":
                wrong = [str(name) for name, path in everyday.roots(mind).items() if not _sound(name, path)]
                if wrong:
                    sys.exit(f"abigail: {', '.join(wrong)} cannot be used as this version needs. Run 'abigail setup'.")
                data["store"] |= engine.store.check()
                if tasks.begun(mind) and tasks.root(mind):
                    work = tasks.open_tasks(mind)
                    data["tasks"] = {**work.engine.store.verify(), "not_yet_followed": work.behind()}
                elif tasks.begun(mind):
                    data["tasks"] = "This mind has tasks, and Jethro, which keeps them, is not here. Run 'abigail setup'."
                supplier(mind.configured()["keturah"], KETURAH)
                data["hosts"] = everyday.host_versions()
                data["suppliers"] = {name: str(installer.verify(name, path))
                                     for name, path in everyday.roots(mind).items()}
        print(json.dumps(data))


def _sound(name: str, path: Path) -> bool:
    try:
        installer.verify(name, path)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError):
        return False
    return True


if __name__ == "__main__":
    main()
