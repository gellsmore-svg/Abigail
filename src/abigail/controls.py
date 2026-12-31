"""A person's control over what a mind remembers: read, correct, withdraw, back up and restore.

Correcting and withdrawing add a revision. The store keeps earlier revisions, so nothing here erases words from the
file on disk. A withdrawn record is no longer recalled, listed or used as a ground.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import tarfile
import time
from pathlib import Path

from . import checkpoint, execution, refs, retention
from .retrieval import WITHDRAWN


class _At:
    """A directory that is not yet a mind object, for writing its execution record."""

    def __init__(self, home: Path):
        self.home = home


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
    return {"status": "corrected", "reference": changed, "check_these_too": leaning_on(mind, changed[1])}


def withdraw(mind, key: str, *, alone: dict | None = None) -> dict:
    """Stop using a memory. What leaned on it is listed, because it may need another look. ``alone`` is the session in which Abigail does so without anybody there."""
    leaning = leaning_on(mind, _key(mind, key).split("@", 1)[0])
    reference = _revise(
        mind,
        key,
        None,
        withdrawn=True,
        **(
            {"by_hand": False, "session": alone["session"], "turn": alone["turn"]}
            if alone
            else {"by_hand": True}
        ),
    )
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
    return withdraw(mind, key, alone=None if visible["speaker"] else visible)


def _member(archive, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = 0o600
    info.mtime = int(time.time())
    archive.addfile(info, io.BytesIO(data))


def _publish(partial: Path, target: Path, raw: bytes) -> None:
    """Put a finished archive where it was asked for. A partial file is never that name."""
    try:
        with os.fdopen(os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(partial, target)
    except Exception:
        partial.unlink(missing_ok=True)
        raise


def _close(mind) -> None:
    for engine in list(getattr(mind, "_engines", {}).values()):
        with contextlib.suppress(Exception):
            engine.store.close()
    mind._engines.clear()


def _indexes(home: Path) -> dict:
    """Rebuild the derived indexes where the suppliers can be opened. A failure to open them is reported, not treated as success."""
    from .interactive import LocalMind

    copy = LocalMind(home)
    try:
        store = copy.open()[1].store
    except Exception as error:
        return {"checked": False, "why": str(error)}
    try:
        found = store.check()
    finally:
        _close(copy)
    if not found.get("index_matches_log"):
        raise ValueError("The record log does not replay to the derived index, so nothing was restored.")
    return {"checked": True, "commits": found.get("commits"), "revision": found.get("revision")}


def backup(mind, target: Path) -> dict:
    """Copy a whole mind into one file, while its record logs are held still.

    It needs no supplier, so a copy can still be made after Abigail was upgraded and before 'abigail setup'. The records of
    the mind and of its tasks are held still with the lock file that Tirzah keeps beside each. The note that this file is a
    backup is written on the mind only after the file is in place, so a failed copy does not say that it was saved.
    """
    from .interactive import exclusive_lock

    if target.exists():
        raise ValueError(f"{target} already exists.")
    if not mind.profile.is_file():
        raise ValueError(f"There is no mind at {mind.home}.")
    partial = target.with_name(target.name + ".partial")
    if partial.exists():
        raise ValueError(f"{partial} is already here. Delete it if no backup is still being written.")
    saved = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "what": "saved", "file": target.name}
    line = (json.dumps(saved, ensure_ascii=False) + "\n").encode()
    with contextlib.ExitStack() as holding:
        for lock in ("authority.lock", "init.lock", "log/lock", "tasks/lock", "execution.lock"):
            if (mind.home / lock).parent.is_dir():
                holding.enter_context(exclusive_lock(mind.home / lock))
        files: dict[str, bytes] = {}
        for path in sorted(mind.home.rglob("*")):
            if not checkpoint.included(path, mind.home):
                continue
            name = path.relative_to(mind.home).as_posix()
            data = path.read_bytes()
            if name == "care.jsonl":
                data += line
            files[name] = data
        files.setdefault("care.jsonl", line)
        described = checkpoint.manifest(mind, files)
        held = io.BytesIO()
        with tarfile.open(fileobj=held, mode="w:gz") as archive:
            for name, data in sorted(files.items()):
                _member(archive, name, data)
            _member(
                archive,
                "checkpoint.json",
                (json.dumps(described, indent=2, ensure_ascii=False) + "\n").encode(),
            )
        raw = held.getvalue()
    _publish(partial, target, raw)
    with (mind.home / "care.jsonl").open("ab") as notes:
        notes.write(line)
    return {
        "status": "saved",
        "file": str(target),
        "bytes": target.stat().st_size,
        "checkpoint": described["format"],
        "note": "It holds everything this mind remembers, unencrypted.",
    }


def restore(mind, source: Path) -> dict:
    """Bring a mind back from a backup, into an empty place, and leave it unable to claim work.

    A backup that carries a checkpoint is refused when its hashes, its version or its log positions do not agree,
    and the place it would have filled is removed. A backup from before checkpoints is still brought back. Its
    positions were not recorded. Neither kind is written over a mind that is already there.
    """
    from . import __version__, minds

    if mind.home.exists() and any(mind.home.iterdir()):
        raise ValueError(
            f"{mind.home} already holds a mind. Bring this one back under another name with --as NAME, or move that one first."
        )
    if source.resolve() == mind.home.resolve():
        raise ValueError("Name a different place to bring the mind back to.")
    temporary = mind.home.with_name(f".restoring-{mind.home.name}-{os.getpid()}")
    if temporary.exists():
        raise ValueError(f"{temporary} is already here. Delete it if no restore is still running.")
    # An upgrade opens the copy in a fresh folder, so the minds directory may not exist yet.
    mind.home.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        archive = tarfile.open(source, "r:gz")
    except (tarfile.TarError, OSError, EOFError) as error:
        raise ValueError("That file is damaged, or it is not a backup of a mind.") from error
    try:
        names = set(archive.getnames())
        if "profile.json" not in names or not names & {"mind.json", "log/records.jsonl"}:
            raise ValueError("That file is not a backup of a mind.")
        try:
            identity = json.loads(archive.extractfile("profile.json").read()).get("instance")
        except (TypeError, json.JSONDecodeError, OSError) as error:
            raise ValueError("That file is damaged, or it is not a backup of a mind.") from error
        here = minds.twin(identity, mind.home)
        if here:  # the same references would then mean two things
            raise ValueError(
                f"This is a copy of the mind called {here}, which is here already. Two copies of one mind would drift apart, so only one can "
                "be here. Move {here} out of the way to go back to this copy. For an independent mind, use 'abigail new'."
            )
        temporary.mkdir(mode=0o700)
        archive.extractall(temporary, filter="data")
    except ValueError:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    except (tarfile.TarError, OSError, EOFError) as error:
        shutil.rmtree(temporary, ignore_errors=True)
        raise ValueError("That file is damaged, or it is not a backup of a mind.") from error
    finally:
        archive.close()
    described, indexes, positions = None, None, False
    try:
        recorded = temporary / "checkpoint.json"
        if recorded.is_file():
            try:
                described = json.loads(recorded.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                raise ValueError(
                    "The checkpoint in that backup cannot be read, so nothing was restored."
                ) from error
            members = {name for name in names if name != "checkpoint.json" and not name.endswith("/")}
            if set(described.get("files") or {}) != members:
                raise ValueError("The archive does not match its checkpoint, so nothing was restored.")
            checkpoint.check(temporary, described, suppliers_here=checkpoint.suppliers(), version=__version__)
            indexes = _indexes(temporary)
            positions = True
        execution.settle(
            _At(temporary),
            "inactive",
            checkpoint=None if described is None else described.get("format"),
            positions_recorded=positions,
            restored_from=source.name,
        )
        if mind.home.exists():
            mind.home.rmdir()
        temporary.rename(mind.home)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    minds.care(mind, "brought back", file=source.name)
    note = (
        "Positions were not recorded in this backup."
        if described is None
        else "The checkpoint matches this version."
    )
    if indexes and not indexes.get("checked"):
        note += " The derived indexes could not be rebuilt here, so this copy stays unable to claim work until they can."
    return {
        "status": "restored",
        "mind": str(mind.home),
        "name": minds.name_of(mind),
        "standing": "inactive",
        "checkpoint": None if described is None else described.get("format"),
        "positions_recorded": positions,
        "indexes": indexes,
        "note": note,
        "next": "This copy cannot claim work yet. If the original installation is not running, use 'abigail activate --recovery'. "
        "To move a mind that is still running, use 'abigail migrate' from that installation.",
    }


def _reconcile(mind) -> list[str]:
    """Bring tasks up to the cognitive log. A mind with no tasks has nothing to follow."""
    from . import tasks

    if not tasks.begun(mind):
        return []
    return tasks.open_tasks(mind).catch_up()


def activate(mind, *, recovery: bool = False) -> dict:
    """Let a restored copy claim work, where the person says the original installation is not running.

    This writes that assertion. It does not discover whether the original is in fact stopped. An installation
    that handed the mind over does not take the work back by this command.
    """
    if not recovery:
        raise ValueError(
            "Say that this is a recovery if the original installation is not running. "
            "To move a mind that is still running, use 'abigail migrate' from that installation, which hands it over first."
        )
    return _activate(
        mind,
        because="recovery",
        assertion="The person says the original installation is not running. This record does not show that it has stopped.",
    )


def _activate(mind, *, because: str, assertion: str | None = None) -> dict:
    found = execution.standing(mind)
    if found == "handed-over":
        raise ValueError("This installation handed this mind over. It does not take the work back.")
    if found == "active":
        raise ValueError("This installation can already claim work for this mind.")
    recorded = {}
    path = mind.home / execution.FILE
    if path.is_file():
        recorded = json.loads(path.read_text(encoding="utf-8"))
    indexes = None
    if recorded.get("checkpoint") == checkpoint.FORMAT:
        indexes = _indexes(mind.home)
        if not indexes.get("checked"):
            why = indexes.get("why", "the suppliers are not available")
            raise ValueError(f"The derived indexes could not be checked ({why}). Nothing was activated.")
    try:
        _reconcile(mind)
    except Exception as error:
        raise ValueError(
            f"The tasks could not be brought up to the cognitive log, so nothing was activated. {error}"
        ) from error
    fields = {"because": because}
    if assertion:
        fields["assertion"] = assertion
    execution.settle(mind, "active", **fields)
    return {"status": "active", "because": because, "indexes": indexes}


def migrate(source, archive: Path, destination) -> dict:
    """Back up this mind, restore it elsewhere as inactive, bring its tasks up to the cognitive log, hand this installation over, then let the other one claim work.

    If the restore fails, this installation is unchanged and can still claim work. If this installation is handed
    over and the other one is not yet active, neither claims work. This file does not stop a copy on a computer
    this one cannot reach.
    """
    if source.home.resolve() == destination.home.resolve():
        raise ValueError("Name a different folder for the installation that will go on.")
    saved = backup(source, archive)
    try:
        restored = restore(destination, archive)
    except Exception:
        raise
    try:
        _reconcile(destination)
    except Exception as error:
        raise ValueError(
            "The copy was restored and cannot claim work. This installation was not handed over and can still claim work. "
            f"The tasks could not be brought up to the cognitive log. {error}"
        ) from error
    execution.settle(
        source, "handed-over", because="migration", archive=archive.name, destination=destination.home.name
    )
    try:
        woken = _activate(destination, because="migration")
    except Exception as error:
        raise ValueError(
            "This installation has handed the mind over, and the other one is not yet active. "
            "Neither should claim work. The one that was handed over does not take the work back. "
            f"{error}"
        ) from error
    return {
        "status": "moved",
        "file": str(archive),
        "source": execution.standing(source),
        "destination": execution.standing(destination),
        "saved": saved["bytes"],
        "restored": restored["mind"],
        "activated": woken,
    }
