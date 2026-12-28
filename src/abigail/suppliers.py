"""The one supplier manifest, read by the runtime, installer, CI and checks.

``data/suppliers.json`` holds the exact revision of every supplier Abigail is
verified against. Nothing else in the repository states a revision by hand;
``tests/test_suppliers.py`` fails if one appears.

A supplier is either a Git checkout, or a sealed folder that came with a
distribution. A sealed folder names its revision and a digest of its source,
so it can be checked where there is no Git.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from functools import lru_cache
from importlib.resources import files
from pathlib import Path

MANIFEST = json.loads(files("abigail").joinpath("data/suppliers.json").read_text(encoding="utf-8"))
# Suppliers a running mind loads. SCL and Ed serve explicit operator commands only.
RUNTIME = tuple(name for name, entry in MANIFEST.items() if entry.get("role") != "tool")
SEAL = "sealed.json"


def revision(name: str) -> str:
    """The exact commit Abigail is verified against for one supplier."""
    return MANIFEST[name]["revision"]


def url(name: str) -> str:
    """The public clone address of one supplier."""
    return f"https://github.com/{MANIFEST[name]['repository']}.git"


def digest(source: Path) -> str:
    """One digest for every file below a folder, its name and its bytes. Compiled files do not count."""
    found = hashlib.sha256()
    for name, path in sorted((path.relative_to(source).as_posix(), path) for path in source.rglob("*") if path.is_file()):
        if "__pycache__" not in name:
            found.update(name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    return found.hexdigest()


def at(root: Path) -> str:
    """The revision a supplier is at. Its source is not looked at, so this can be asked each time that a mind is opened."""
    seal = root / SEAL
    if seal.is_file():
        return json.loads(seal.read_text(encoding="utf-8"))["revision"]
    return _checked_out(root) or subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True, timeout=30, stderr=subprocess.PIPE).strip()


def _checked_out(root: Path) -> str | None:
    """The commit that a checkout names itself, or None if only Git can tell. A process of its own for each opening of a mind would cost more than all the rest."""
    place = root / ".git"
    try:
        if place.is_file():  # a worktree says where its own part is
            place = root / place.read_text(encoding="utf-8").removeprefix("gitdir:").strip()
        named = (place / "HEAD").read_text(encoding="utf-8").strip()
        if named.startswith("ref: refs/heads/") and ".." not in named:
            named = (place / named.removeprefix("ref: ")).read_text(encoding="utf-8").strip()  # where it is there, it goes before any packed one
    except OSError:
        return None
    return named if re.fullmatch(r"[0-9a-f]{40}", named) else None


def state(root: Path) -> tuple[str, bool]:
    """The revision a supplier is at, and whether its source is exactly that revision's."""
    seal = root / SEAL
    if seal.is_file():
        return at(root), digest(root / "src") == json.loads(seal.read_text(encoding="utf-8"))["digest"]
    git = ["git", "-C", str(root)]
    return at(root), not subprocess.check_output([*git, "status", "--porcelain", "--", "src"], text=True, timeout=30).strip()


@lru_cache(maxsize=1)
def bundled() -> dict[str, Path]:
    """The suppliers delivered beside this Abigail, when it came in a distribution. Otherwise nothing."""
    place = Path(__file__).resolve().parents[2]
    if not (place / "manifest.json").is_file():
        return {}
    return {name: place / "suppliers" / name for name in RUNTIME if (place / "suppliers" / name / SEAL).is_file()}


def distribution() -> dict | None:
    """The manifest of the distribution this Abigail came in, if it came in one."""
    if not bundled():
        return None
    return json.loads((Path(__file__).resolve().parents[2] / "manifest.json").read_text(encoding="utf-8"))
