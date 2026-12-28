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


def own_what_is_made() -> None:
    """On Windows, have the files that this process makes belong to the person, also in a window that runs as administrator.

    There they would belong to the group of administrators, and what runs as the same person without those rights could not read them.
    """
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    kernel, advapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("advapi32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    advapi.OpenProcessToken.argtypes = (wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE))
    advapi.GetTokenInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
    advapi.SetTokenInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    query, adjust_default, user, owner = 0x0008, 0x0080, 1, 4
    token, size, held = wintypes.HANDLE(), wintypes.DWORD(), ctypes.create_string_buffer(256)
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), query | adjust_default, ctypes.byref(token)):
        return
    try:
        if advapi.GetTokenInformation(token, user, held, len(held), ctypes.byref(size)):
            person = ctypes.c_void_p.from_buffer(held)  # the first field points to who it is
            advapi.SetTokenInformation(token, owner, ctypes.byref(person), ctypes.sizeof(person))
    finally:
        kernel.CloseHandle(token)
