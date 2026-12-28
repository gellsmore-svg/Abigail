"""What Abigail and its suppliers need from Windows, with the same guarantees as on Linux.

Tirzah and Jethro lock files with ``fcntl.flock``, which Windows does not have. ``LockFileEx`` gives the same promises:
shared and exclusive locks between processes and between handles, waiting or refusing at once, released by the system
when a process dies. This module offers it under the same name, before anything imports ``fcntl``.

Two more habits of Tirzah do not work on Windows: syncing a directory, and deleting an index that another session still
has open. ``adapt`` replaces those functions of the pinned revision, and refuses if they are not there.
It is used on Windows only.
"""

from __future__ import annotations

import contextlib
import ctypes
import errno
import os
import sqlite3
import sys
import types
from functools import lru_cache

LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN = 1, 2, 4, 8
NOW, ALONE = 1, 2  # LOCKFILE_FAIL_IMMEDIATELY, LOCKFILE_EXCLUSIVE_LOCK
NOT_LOCKED, HELD, WAITING = 158, 33, 997
FAR = 0x7FFFFFFF  # Windows refuses reads of a locked range, so the range lies far beyond what any lock file holds


@lru_cache(maxsize=1)
def _kernel():
    """What locking needs of Windows, made once. ctypes keeps every pointer type for as long as the process lives, so one for each lock would fill the memory."""
    from ctypes import wintypes

    class Overlapped(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_void_p), ("InternalHigh", ctypes.c_void_p), ("Offset", wintypes.DWORD),
                    ("OffsetHigh", wintypes.DWORD), ("hEvent", wintypes.HANDLE)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(Overlapped)]
    kernel.UnlockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(Overlapped)]
    return kernel, Overlapped


def flock(handle, operation: int) -> None:
    """Lock or unlock a whole file, as ``fcntl.flock`` does. Another kind of lock replaces the one this handle has."""
    import msvcrt

    kernel, Overlapped = _kernel()
    file = msvcrt.get_osfhandle(handle if isinstance(handle, int) else handle.fileno())
    if not kernel.UnlockFileEx(file, 0, 1, 0, ctypes.byref(Overlapped(OffsetHigh=FAR))) and ctypes.get_last_error() != NOT_LOCKED:
        raise ctypes.WinError(ctypes.get_last_error())
    if operation & LOCK_UN:
        return
    how = (ALONE if operation & LOCK_EX else 0) | (NOW if operation & LOCK_NB else 0)
    if not kernel.LockFileEx(file, how, 0, 1, 0, ctypes.byref(Overlapped(OffsetHigh=FAR))):
        failed = ctypes.get_last_error()
        if operation & LOCK_NB and failed in (HELD, WAITING):
            raise BlockingIOError(errno.EWOULDBLOCK, "The file is locked by someone else.")
        raise ctypes.WinError(failed)


def offer() -> None:
    """Make ``import fcntl`` work here and in the suppliers."""
    module = types.ModuleType("fcntl", "flock for Windows, from abigail.windows")
    module.LOCK_SH, module.LOCK_EX, module.LOCK_NB, module.LOCK_UN, module.flock = LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN, flock
    sys.modules.setdefault("fcntl", module)


def empty(path) -> None:
    """Make a database file as good as new without deleting it. Sessions that have it open go on with the new content."""
    with contextlib.closing(sqlite3.connect(path, timeout=30, isolation_level=None)) as db:
        db.setconfig(sqlite3.SQLITE_DBCONFIG_RESET_DATABASE, True)
        db.execute("VACUUM")
        db.setconfig(sqlite3.SQLITE_DBCONFIG_RESET_DATABASE, False)


class _System:
    """``os`` for one module of Tirzah that syncs a directory after it replaces a file."""

    def __getattr__(self, name):
        return getattr(os, name)

    @staticmethod
    def open(path, flags, *mode):
        return -1 if os.path.isdir(path) else os.open(path, flags, *mode)

    @staticmethod
    def fsync(handle):
        if handle != -1:
            os.fsync(handle)

    @staticmethod
    def close(handle):
        if handle != -1:
            os.close(handle)


def adapt() -> None:
    """Fit Tirzah's stores to Windows. NTFS records a new name in its own journal, so a directory needs no sync."""
    from tirzah import record_log
    from tirzah.experimental import semantic_store

    if getattr(record_log, "_fitted", False):
        return
    discard = record_log._discard_index
    if not callable(record_log._sync_directory) or semantic_store.os is not os:
        raise RuntimeError("This Tirzah is not the one that Abigail was fitted to on Windows.")

    def discard_index(path):
        try:
            discard(path)
        except PermissionError:
            empty(path)

    semantic_store.os = _System()
    record_log._sync_directory, record_log._discard_index, record_log._fitted = lambda path: None, discard_index, True
