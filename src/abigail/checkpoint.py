"""A checkpoint of one mind, taken while its authoritative logs are held still.

The archive remains one tar.gz, as earlier backups were. This file says what that archive is:
which logs it holds, the commit each had reached, and what was left out. It does not start a
second journal, and it does not replicate the mind. A later incremental replay can begin from
the commit positions recorded here.

Reading the logs here parses the completed lines. It does not open Tirzah or Jethro, because
the caller already holds the locks those stores take.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

FORMAT = "abigail.checkpoint/1"

# What a backup does not put in the archive, and why. Derived indexes are rebuilt. Locks are of this process.
EXCLUSIONS = (
    {"path": "turns", "class": "machine-specific", "why": "The next launch writes the open turns again."},
    {
        "path": "host",
        "class": "machine-specific",
        "why": "Launch files for a host on this computer. The next launch writes them again.",
    },
    {
        "path": "given",
        "class": "machine-specific",
        "why": "What a host on this computer was given. The next launch writes it again.",
    },
    {"path": "*.lock and lock", "class": "transient", "why": "Process locks. They are not the mind."},
    {
        "path": "index.sqlite, recall.sqlite, manifest.json",
        "class": "derived",
        "why": "Rebuilt from the record log. They are not copied.",
    },
    {
        "path": "exchange folder",
        "class": "recoverable-external",
        "why": "The inbox, outbox and receipts live outside the mind. What was taken in is in the record log. A file that is still only in the inbox is not in the archive.",
    },
    {
        "path": "exchange-bindings.json",
        "class": "machine-specific",
        "why": "Where this installation keeps a working folder. Another computer has its own, and a copy does not move the folder.",
    },
)

# A checkpoint from the release that this build can still open. The format and the suppliers are still checked.
PRIOR = ("0.8.4", "0.8.5")

AUTHORITATIVE = {
    "log/records.jsonl": "cognitive record log",
    "tasks/records.jsonl": "task record log",
    "profile.json": "identity, domain, and the configuration of this mind",
    "execution.json": "which installation may claim work",
    "execution-claims.jsonl": "attempts to claim work, recorded before the work is done",
    "mind-before-the-log.json": "the document this mind was kept in before the record log",
}

OPERATIONAL = {
    "care.jsonl": "notes of saving and restoring, not the understanding itself",
    "events.jsonl": "what the hook was asked. Its writer does not take the checkpoint locks, so this copy is as the file stood, and understanding does not rest on it",
    "reports.jsonl": "what a person reported about this mind, on this computer",
    "exchange-worker/state.json": "how far unattended work had got. It is a processing checkpoint, not the cognitive record",
}


def suppliers() -> dict[str, str]:
    """The supplier revisions this build was made with."""
    path = Path(__file__).parent / "data" / "suppliers.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        name: row["revision"]
        for name, row in data.items()
        if isinstance(row, dict) and isinstance(row.get("revision"), str)
    }


def included(path: Path, home: Path) -> bool:
    """Whether a file under a mind is part of the archive. The caller decides care.jsonl and the checkpoint itself."""
    if not path.is_file():
        return False
    inside = path.relative_to(home)
    if inside.parts[0] in ("turns", "host", "given"):
        return False
    if (
        path.suffix == ".lock"
        or path.name == "lock"
        or path.name.startswith(("index.sqlite", "recall.sqlite", "manifest.json"))
    ):
        return False
    if path.name == "checkpoint.json" or path.name.endswith(".partial"):
        return False
    if path.name == "exchange-bindings.json":
        return False
    return True


def _digest(data: bytes) -> dict:
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def _json_lines(data: bytes) -> tuple[list[dict], bool]:
    """Completed JSON objects, and whether the file ends in a partial line."""
    partial = bool(data) and not data.endswith(b"\n")
    found = []
    for line in data.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            found.append(row)
    return found, partial


def last_commit(path: Path) -> dict | None:
    """The last completed Tirzah commit in a record log, with the hash of the file's exact bytes."""
    if not path.is_file():
        return None
    data = path.read_bytes()
    rows, partial = _json_lines(data)
    commit = next((row for row in reversed(rows) if row.get("kind") == "commit"), None)
    return {
        **_digest(data),
        "trailing_partial": partial,
        "commit": None if commit is None else commit.get("id"),
        "revisions": None if commit is None else commit.get("revisions"),
    }


def _feeds(value, found: dict) -> None:
    """The last feed position in one JSON value. A feed is how far Jethro has followed another log."""
    if isinstance(value, dict):
        identity = value.get("id")
        if (
            isinstance(identity, str)
            and identity.startswith("feed-")
            and isinstance(value.get("source"), str)
            and isinstance(value.get("position"), dict)
        ):
            found[value["source"]] = value["position"]
        for child in value.values():
            _feeds(child, found)
    elif isinstance(value, list):
        for child in value:
            _feeds(child, found)


def consumed(path: Path) -> dict:
    """Jethro's consumed positions, read from the task log. Absence is recorded, and not filled in."""
    if not path.is_file():
        return {"present": False, "feeds": {}, "note": "This mind has no task log."}
    data = path.read_bytes()
    rows, _ = _json_lines(data)
    found: dict = {}
    for row in rows:
        if row.get("kind") == "commit":
            _feeds(row.get("operations"), found)
    note = None if found else "No consumed cognitive position is recorded in the task log."
    return {"present": True, "feeds": found, "note": note}


def _class(name: str) -> tuple[str, str]:
    if name in AUTHORITATIVE:
        return "authoritative", AUTHORITATIVE[name]
    if name in OPERATIONAL:
        return "operational", OPERATIONAL[name]
    return "included", "Copied as it stood. It is not one of the record logs."


def manifest(mind, files: dict[str, bytes]) -> dict:
    """The checkpoint for the bytes that will go into the archive. ``files`` maps archive names to those bytes."""
    from . import __version__

    described = {}
    for name, data in sorted(files.items()):
        kind, why = _class(name)
        row = {**_digest(data), "class": kind, "why": why}
        if name in ("log/records.jsonl", "tasks/records.jsonl"):
            parsed, partial = _json_lines(data)
            commit = next((item for item in reversed(parsed) if item.get("kind") == "commit"), None)
            row |= {
                "trailing_partial": partial,
                "commit": None if commit is None else commit.get("id"),
                "revisions": None if commit is None else commit.get("revisions"),
            }
        described[name] = row
    identity = None
    profile = files.get("profile.json")
    if profile:
        try:
            identity = json.loads(profile).get("instance")
        except json.JSONDecodeError:
            identity = None
    cognitive = described.get("log/records.jsonl", {})
    tasks = described.get("tasks/records.jsonl", {})
    task_bytes = files.get("tasks/records.jsonl")
    feeds = (
        consumed_bytes(task_bytes)
        if task_bytes is not None
        else {"present": False, "feeds": {}, "note": "This mind has no task log."}
    )
    source = f"abigail:{identity}" if identity else None
    position = feeds["feeds"].get(source) if source else None
    standing = None
    execution = files.get("execution.json")
    if execution:
        try:
            standing = json.loads(execution).get("standing")
        except json.JSONDecodeError:
            standing = None
    return {
        "format": FORMAT,
        "abigail": __version__,
        "suppliers": suppliers(),
        "mind": {"instance": identity, "folder_name": mind.home.name},
        "consistency": {
            "kind": "authoritative logs held still",
            "held": ["authority.lock", "init.lock", "log/lock", "tasks/lock", "execution.lock"],
            "note": "The cognitive log and the task log were held by their locks, so each is a prefix of completed commits plus at most a trailing partial line. "
            "Derived indexes are not in the archive. Files whose writers do not take these locks are copied as they stood and are marked operational.",
        },
        "files": described,
        "stores": {
            "cognitive_log": {
                "path": "log/records.jsonl",
                "commit": cognitive.get("commit"),
                "revisions": cognitive.get("revisions"),
            },
            "task_log": {
                "path": "tasks/records.jsonl",
                "present": "tasks/records.jsonl" in files,
                "commit": tasks.get("commit"),
                "revisions": tasks.get("revisions"),
            },
            "jethro_consumed": {
                "source": source,
                "position": position,
                "recorded": position is not None,
                "feeds": feeds["feeds"],
                "note": feeds["note"],
            },
            "execution": {
                "standing": standing or "unrecorded",
                "absence_means": None if standing else "active",
            },
        },
        "exclusions": [dict(row) for row in EXCLUSIONS],
        "confidentiality": "This archive is not encrypted. It contains the mind's records. The file mode is 0600, which stops other accounts on this computer reading it. That is not a control once the file is copied.",
        "replay": "The commit identities are where a later incremental replay can begin. This archive is a full copy of the logs, not a delta.",
    }


def consumed_bytes(data: bytes) -> dict:
    """The same feed reading as ``consumed``, for bytes already in hand."""
    rows, _ = _json_lines(data)
    found: dict = {}
    for row in rows:
        if row.get("kind") == "commit":
            _feeds(row.get("operations"), found)
    note = None if found else "No consumed cognitive position is recorded in the task log."
    return {"present": True, "feeds": found, "note": note}


def check(root: Path, described: dict, *, suppliers_here: dict[str, str], version: str) -> None:
    """Refuse a checkpoint this build should not restore. The mind on disk is not changed here."""
    if described.get("format") != FORMAT:
        raise ValueError("This backup's checkpoint is not a format this version of Abigail reads.")
    saved = described.get("abigail")
    if saved != version and saved not in PRIOR:
        raise ValueError(
            f"This backup is from Abigail {saved}, and this installation is {version}. "
            "A mind is restored onto the same version. Nothing was changed."
        )
    named = described.get("suppliers") or {}
    if named != suppliers_here:
        raise ValueError(
            "This backup was made with different supplier revisions from this installation. Nothing was changed."
        )
    files = described.get("files") or {}
    if not isinstance(files, dict) or "log/records.jsonl" not in files and "mind.json" not in files:
        raise ValueError("This checkpoint does not name the mind's record log.")
    for name, row in files.items():
        path = root / name
        if not path.is_file():
            raise ValueError(f"The backup is missing {name}, so it was not restored.")
        data = path.read_bytes()
        if (
            not isinstance(row, dict)
            or hashlib.sha256(data).hexdigest() != row.get("sha256")
            or len(data) != row.get("bytes")
        ):
            raise ValueError(f"The copy of {name} does not match the checkpoint, so nothing was restored.")
        if name in ("log/records.jsonl", "tasks/records.jsonl"):
            parsed, _ = _json_lines(data)
            commit = next((item for item in reversed(parsed) if item.get("kind") == "commit"), None)
            found = None if commit is None else commit.get("id")
            if found != row.get("commit"):
                raise ValueError(
                    f"The checkpoint position of {name} does not match the log, so nothing was restored."
                )
