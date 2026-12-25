"""Small files that several processes read and replace: a mind's settings, its open turns, its grants.

On Windows a file can be refused for a moment while another process replaces, reads or scans it. That is waited out here.
A file that stays refused is still an error.
"""

from __future__ import annotations

import fcntl
import json
import os
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path


def patiently(act, wait: float = 5.0):
    """Do something to a file that another program may hold for a moment. Elsewhere than on Windows it is done once."""
    until = time.monotonic() + (wait if sys.platform == "win32" else 0)
    while True:
        try:
            return act()
        except PermissionError:
            if time.monotonic() >= until:
                raise
            time.sleep(0.01)


@contextmanager
def exclusive_lock(path: Path):
    """Hold an inter-process lock on a local file, refusing a symlink."""
    if not hasattr(os, "O_NOFOLLOW") and Path(path).is_symlink():
        raise OSError(f"{path} is a symbolic link.")
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def atomic(path: Path, data: dict) -> None:
    """Replace a JSON file whole, so a reader never sees a partial write."""
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as out:
        json.dump(data, out, indent=2, ensure_ascii=False)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    temporary = Path(out.name)
    try:
        patiently(lambda: temporary.replace(path))
    finally:
        patiently(lambda: temporary.unlink(missing_ok=True))


def read_json(path: Path):
    """The JSON that a file holds now."""
    return json.loads(patiently(lambda: Path(path).read_text(encoding="utf-8")))


def remove(path: Path) -> None:
    """Delete a file, if it is there."""
    patiently(lambda: Path(path).unlink(missing_ok=True))
