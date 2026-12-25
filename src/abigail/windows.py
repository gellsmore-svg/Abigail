"""What Abigail and its suppliers need from Windows, with the same guarantees as on Linux.

Tirzah and Jethro lock files with ``fcntl.flock``, which Windows does not have. ``LockFileEx`` gives the same promises:
shared and exclusive locks between processes and between handles, waiting or refusing at once, released by the system
when a process dies. This module offers it under the same name, before anything imports ``fcntl``.

Two more habits of Tirzah's record log do not work on Windows: syncing a directory, and deleting an index that another
session still has open. ``adapt`` replaces those two functions of the pinned revision, and refuses if they are not there.
It is used on Windows only.
"""

from __future__ import annotations

import contextlib
import ctypes
import errno
import sqlite3
import sys
import time
import types

LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN = 1, 2, 4, 8
NOW, ALONE = 1, 2  # LOCKFILE_FAIL_IMMEDIATELY, LOCKFILE_EXCLUSIVE_LOCK
NOT_LOCKED, HELD, WAITING = 158, 33, 997
FAR = 0x7FFFFFFF  # Windows refuses reads of a locked range, so the range lies far beyond what any lock file holds


def flock(handle, operation: int) -> None:
    """Lock or unlock a whole file, as ``fcntl.flock`` does. Another kind of lock replaces the one this handle has."""
    import msvcrt
    from ctypes import wintypes

    class Overlapped(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_void_p), ("InternalHigh", ctypes.c_void_p), ("Offset", wintypes.DWORD),
                    ("OffsetHigh", wintypes.DWORD), ("hEvent", wintypes.HANDLE)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.LockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(Overlapped)]
    kernel.UnlockFileEx.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(Overlapped)]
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


def patiently(act, wait: float = 5.0):
    """Do something to a file that another program, such as a virus scanner, may hold for a moment."""
    until = time.monotonic() + wait
    while True:
        try:
            return act()
        except PermissionError:
            if time.monotonic() > until:
                raise
            time.sleep(0.02)


def empty(path) -> None:
    """Make a database file as good as new without deleting it. Sessions that have it open go on with the new content."""
    with contextlib.closing(sqlite3.connect(path, timeout=30, isolation_level=None)) as db:
        db.setconfig(sqlite3.SQLITE_DBCONFIG_RESET_DATABASE, True)
        db.execute("VACUUM")
        db.setconfig(sqlite3.SQLITE_DBCONFIG_RESET_DATABASE, False)


def adapt() -> None:
    """Fit Tirzah's record log to Windows. NTFS records a new name in its own journal, so a directory needs no sync."""
    from tirzah import record_log

    if getattr(record_log, "_fitted", False):
        return
    discard = record_log._discard_index
    assert callable(record_log._sync_directory) and callable(discard)

    def discard_index(path):
        try:
            discard(path)
        except PermissionError:
            empty(path)

    record_log._sync_directory, record_log._discard_index, record_log._fitted = lambda path: None, discard_index, True
