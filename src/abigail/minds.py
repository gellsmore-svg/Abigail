"""Several minds on one machine, each whole in its own folder, and which of them is meant.

A mind holds its own identity, understanding, tasks, agenda, evidence, settings and backups' history. Nothing here reads
one mind for another. The only thing they share is this folder of names, and the note of which one opens by default.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import time
from pathlib import Path

NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")
FIRST = "mind"  # the folder, and so the name, of the only mind there was before M4


def base() -> Path:
    """Where the minds of one person are kept."""
    return Path(os.environ.get("ABIGAIL_HOME", Path.home() / ".abigail")).expanduser()


def known() -> dict[str, Path]:
    """Every mind kept in the usual place, by name."""
    places = [base() / FIRST, *sorted((base() / "minds").glob("[!.]*"))]
    return {path.name: path for path in places if (path / "profile.json").is_file()}


def checked(name: str) -> str:
    """A name that is safe as a folder, on Windows too."""
    if not NAME.fullmatch(name) or name in ("con", "prn", "aux", "nul") or re.fullmatch(r"(com|lpt)\d", name):
        raise ValueError("A mind's name has 1 to 40 small letters, digits, hyphens or underscores, for example 'work'.")
    return name


def selected() -> str | None:
    """The mind that opens when none is named: the chosen one, or the only one."""
    here, choice = known(), base() / "selected"
    name = choice.read_text(encoding="utf-8").strip() if choice.is_file() else None
    return name if name in here else next(iter(here)) if len(here) == 1 else None


def select(name: str) -> None:
    """Choose the mind that opens when none is named."""
    if name not in known():
        raise ValueError(_unknown(name))
    base().mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = base() / f".selected-{os.getpid()}"
    temporary.write_text(name + "\n", encoding="utf-8")
    temporary.replace(base() / "selected")


def _unknown(name) -> str:
    here = ", ".join(known()) or "none yet"
    return f"There is no mind called {name}. Here: {here}. 'abigail new {name} --domain ...' begins one."


def place(given: str | Path | None = None) -> Path:
    """The folder of the mind that is meant: a name, a path, or the one that opens by default."""
    given = given or os.environ.get("ABIGAIL_MIND")
    if given is None:
        name = selected()
        if name is None and known():
            raise ValueError(f"There are several minds here: {', '.join(known())}. Choose one with 'abigail use NAME', or name it with --mind NAME.")
        return known()[name] if name else base() / FIRST
    text = str(given)
    if text in known():
        return known()[text]
    path = Path(text).expanduser()
    if path.is_absolute() or len(path.parts) > 1 or path.is_dir() or not NAME.fullmatch(text):
        return path
    raise ValueError(_unknown(text))


def free(name: str) -> Path:
    """The folder for a new name."""
    path = base() / "minds" / checked(name)
    if name in known() or path.exists() and any(path.iterdir()):
        raise ValueError(f"There is already something called {name} here. Choose another name.")
    return path


def name_of(mind) -> str:
    """What this mind is called here."""
    return next((name for name, path in known().items() if path.resolve() == mind.home), mind.home.name)


def described(home: Path) -> dict:
    """One mind, as its own settings tell it. Nothing of its content is read."""
    profile = json.loads((home / "profile.json").read_text(encoding="utf-8"))
    log = home / "log" / "records.jsonl"
    changed = log.stat().st_mtime if log.exists() else home.stat().st_mtime
    return {"name": home.name, "identity": profile.get("instance"), "remembers": (profile.get("retention") or {}).get("domain"),
            "for": profile.get("participant"), "paused": (home / "paused").exists(), "trial": bool(profile.get("trial")),
            "last_changed": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(changed)), "folder": str(home)}


def listed() -> list[dict]:
    """Every mind here, and which one opens by default."""
    chosen = selected()
    return [{**described(path), "opens_by_default": name == chosen} for name, path in known().items()]


def twin(identity: str | None, but: Path | None = None) -> str | None:
    """The name of a mind here that already has this identity."""
    return next((row["name"] for row in listed() if identity and row["identity"] == identity and Path(row["folder"]) != but), None)


def discard(name: str) -> str:
    """Delete a mind that was begun as a trial. Any other mind is only ever removed by hand."""
    here = known()
    if name not in here:
        raise ValueError(_unknown(name))
    if not described(here[name])["trial"]:
        raise ValueError(f"{name} was not begun as a trial, so Abigail does not delete it. Back it up, and then delete {here[name]} yourself if you mean to.")
    leaving = here[name].with_name(f".leaving-{name}-{os.getpid()}")
    try:
        here[name].rename(leaving)  # all of it or none, so that no half of a mind is left
    except PermissionError as error:
        raise ValueError(f"{name} is still open somewhere. Close that session or window first. Nothing was deleted.") from error
    shutil.rmtree(leaving)
    if (base() / "selected").is_file() and (base() / "selected").read_text(encoding="utf-8").strip() == name:
        (base() / "selected").unlink()
    return str(here[name])


def care(mind, what: str, **about) -> None:
    """Note in the mind itself when it was saved, brought back or carried to another version."""
    with (mind.home / "care.jsonl").open("a", encoding="utf-8") as notes:
        notes.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "what": what, **about}, ensure_ascii=False) + "\n")


def cared(mind) -> list[dict]:
    """That history, oldest first."""
    path = mind.home / "care.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def written(rows: list[dict]) -> str:
    """The minds, for a person to read."""
    lines = []
    for row in rows:
        marks = [text for text, true in (("opens by default", row["opens_by_default"]), ("trial", row["trial"]), ("paused", row["paused"])) if true]
        lines += [f"{'*' if row['opens_by_default'] else ' '} {row['name']}" + (f"  ({', '.join(marks)})" if marks else ""),
                  f"      Remembers: {row['remembers'] or 'nothing, retention is off'}",
                  f"      For {row['for'] or 'someone unnamed'}. Last changed {row['last_changed'][:16].replace('T', ' ')}. {row['identity'] or ''}",
                  f"      {row['folder']}"]
    return "\n".join(lines) or "There is no mind here yet. 'abigail new NAME --domain \"What it may remember\"' begins one."
