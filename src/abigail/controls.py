"""A person's control over what a mind remembers: read, correct, withdraw, back up and restore.

Correcting and withdrawing add a revision. The store keeps earlier revisions, so nothing here erases words from the
file on disk. A withdrawn record is no longer recalled, listed or used as a ground.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tarfile
import time
from pathlib import Path

from . import refs, retention
from .retrieval import WITHDRAWN

LEFT_OUT = (
    "turns",
    "host",
    "given",
)  # open turns, what each conversation was given, and launch files that the next launch writes again
DERIVED = ("index.sqlite", "recall.sqlite", "manifest.json")  # built again from the record log


def _key(mind, text: str) -> str:
    """The key, and any revision, that a person typed or that a reference names."""
    named = refs.mine(mind, text, "memory") if refs.written(text) else None
    return (f"{named.id}@{named.revision}" if named.revision else named.id) if named else text


def _held(mind, key):
    from .interactive import ADMIN, MEMORY

    tz, engine = mind.open()
    key, _, asked = _key(mind, key).partition("@")
    ref = retention._latest(tz, engine, ADMIN, retention.UNDERSTANDING, "source", retention._record_key(key))
    source = retention._latest(tz, engine, ADMIN, MEMORY, "source", key)
    if ref is None or source is None:
        raise ValueError(f"No memory has the key {key}. 'abigail journal' lists them.")
    if asked and asked != str(ref.revision):
        if not asked.isdigit() or not 1 <= int(asked) < ref.revision:
            raise ValueError(f"{key} has no revision {asked}. The latest is {ref.revision}.")
        ref = tz.Ref("source", ref.key, int(asked))
    return tz, engine, key, ref, source, retention._body(engine, ADMIN, ref)


def leaning_on(mind, key: str) -> list[dict]:
    """Memories that rest on this one, or are linked to it."""
    from .attention import read

    _, engine = mind.open()
    with engine.store.indexed() as index:
        return [
            {"key": row["key"], "statement": row["statement"]} for row in read(mind, index.leaning_on(key))
        ]


def show(mind, key: str) -> dict:
    """One memory with its words, grounds, links, what leans on it, and every earlier version."""
    from .interactive import ADMIN

    tz, engine, key, ref, _, record = _held(mind, key)
    earlier = [
        retention._body(engine, ADMIN, tz.Ref("source", ref.key, number)) for number in range(1, ref.revision)
    ]
    latest = retention._latest(tz, engine, ADMIN, retention.UNDERSTANDING, "source", ref.key).revision
    return {
        "key": key,
        "revision": ref.revision,
        **({"no_longer_current": f"The latest is {key}@{latest}."} if latest != ref.revision else {}),
        **record,
        "leaning_on_this": leaning_on(mind, key),
        "earlier": [
            {
                name: row.get(name)
                for name in ("statement", "attribution", "retained_at", "by_hand", "withdrawn")
            }
            for row in earlier
        ],
    }


def _revise(mind, key, statement, **changes):
    from . import ontology
    from .interactive import ADMIN, MEMORY, exclusive_lock

    with exclusive_lock(mind.home / "authority.lock"):
        tz, engine, key, ref, source, record = _held(mind, key)
        if ref != retention._latest(tz, engine, ADMIN, retention.UNDERSTANDING, "source", ref.key):
            raise ValueError(
                f"{key}@{ref.revision} has been replaced already. Name the memory without a revision to change it as it now stands."
            )
        record = {
            **record,
            "statement": statement or record["statement"],
            "corrects": source.data(),
            "retained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            **changes,
        }
        text = WITHDRAWN if record.get("withdrawn") else retention.rendered(record)
        with engine.edit(ADMIN, engine.revision(ADMIN, MEMORY)) as change:
            kept = change.source(key, MEMORY, text, prior=source)
            change.source(
                retention._record_key(key),
                retention.UNDERSTANDING,
                json.dumps(record, sort_keys=True),
                prior=ref,
            )
            ontology.changed(
                tz, engine, change, kept, record["domain"]
            )  # so that earlier readings are examined again
        return kept.data()


def correct(mind, key: str, statement: str) -> dict:
    """Put a memory right by hand. Its history shows the earlier wording, and that a person changed it."""
    if not statement.strip() or len(statement) > retention.MAX_STATEMENT:
        raise ValueError(f"Give 1-{retention.MAX_STATEMENT} characters.")
    changed = _revise(mind, key, statement.strip(), by_hand=True, withdrawn=False, quote=None)
    from .continuity import note_revision

    note_revision(mind, changed[1])
    return {"status": "corrected", "reference": changed, "check_these_too": leaning_on(mind, changed[1])}


def withdraw(mind, key: str) -> dict:
    """Stop using a memory. What leaned on it is listed, because it may need another look."""
    leaning = leaning_on(mind, _key(mind, key).split("@", 1)[0])
    reference = _revise(mind, key, None, by_hand=True, withdrawn=True)
    return {
        "status": "withdrawn",
        "reference": reference,
        "check_these_too": leaning,
        "note": "It is no longer recalled. Earlier versions of the file, and any backup, still contain its words.",
    }


def withdraw_said(mind, key: str, turn: str) -> dict:
    """Withdraw a memory in conversation. A speaker may take back only what they said, or what Abigail concluded."""
    visible = retention._visible_turn(mind, turn)
    if mind.paused.exists() or visible is None:
        return {"status": "refused", "reason": "Use the current turn reference from the trusted prompt hook."}
    if "exchange" in visible:
        return {
            "status": "refused",
            "reason": "Only a person who is here can have something forgotten. Tell them what was asked for in that conversation.",
        }
    record = _held(mind, key)[-1]
    if record["attribution"] not in ("self", visible["speaker"]):
        return {
            "status": "refused",
            "reason": "Another person said this. Keep their account, and retain the objection beside it.",
        }
    return withdraw(mind, key)


def backup(mind, target: Path) -> dict:
    """Copy a whole mind into one file, while nothing is writing to it.

    It needs no supplier, so a copy can still be made after Abigail was upgraded and before 'abigail setup'. The records of
    the mind and of its tasks are held still with the lock file that Tirzah keeps beside each.
    """
    from . import minds
    from .interactive import exclusive_lock

    if target.exists():
        raise ValueError(f"{target} already exists.")
    if not mind.profile.is_file():
        raise ValueError(f"There is no mind at {mind.home}.")
    with contextlib.ExitStack() as holding:
        for lock in ("authority.lock", "init.lock", "log/lock", "tasks/lock"):
            if (mind.home / lock).parent.is_dir():
                holding.enter_context(exclusive_lock(mind.home / lock))
        minds.care(mind, "saved", file=target.name)  # the copy says itself that it is one, and from when
        held = io.BytesIO()
        with tarfile.open(fileobj=held, mode="w:gz") as archive:
            for path in sorted(mind.home.rglob("*")):
                inside = path.relative_to(mind.home)
                if (
                    path.is_file()
                    and inside.parts[0] not in LEFT_OUT
                    and not (path.suffix == ".lock" or path.name == "lock" or path.name.startswith(DERIVED))
                ):
                    archive.add(path, arcname=str(inside))
    with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(held.getvalue())
    return {
        "status": "saved",
        "file": str(target),
        "bytes": target.stat().st_size,
        "note": "It holds everything this mind remembers, unencrypted.",
    }


def restore(mind, source: Path) -> dict:
    """Bring a mind back from a backup, into a place where there is none."""
    from . import minds

    if mind.home.exists() and any(mind.home.iterdir()):
        raise ValueError(
            f"{mind.home} already holds a mind. Bring this one back under another name with --as NAME, or move that one first."
        )
    with tarfile.open(source, "r:gz") as archive:
        names = set(archive.getnames())
        if "profile.json" not in names or not names & {"mind.json", "log/records.jsonl"}:
            raise ValueError("That file is not a backup of a mind.")
        here = minds.twin(json.loads(archive.extractfile("profile.json").read()).get("instance"), mind.home)
        if here:  # the same references would then mean two things
            raise ValueError(
                f"This is a copy of the mind called {here}, which is here already. Two copies of one mind would drift apart, so only one can "
                f"be here. Move {here} out of the way to go back to this copy. For an independent mind, use 'abigail new'."
            )
        mind.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        archive.extractall(mind.home, filter="data")
    minds.care(mind, "brought back", file=source.name)
    return {
        "status": "restored",
        "mind": str(mind.home),
        "name": minds.name_of(mind),
        "next": f"Run 'abigail --mind {minds.name_of(mind)} setup' to make it ready for this version.",
    }
