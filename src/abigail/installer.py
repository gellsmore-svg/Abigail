"""Fetch the exact suppliers in the manifest. Used by setup, CI and the bootstrap script."""

from __future__ import annotations

import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import suppliers


def git(*arguments, timeout=180) -> str:
    """Run one git command without prompting."""
    return subprocess.check_output(["git", *map(str, arguments)], text=True, timeout=timeout,
                                   stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).strip()


def verify(name: str, checkout: Path) -> Path:
    """Refuse a checkout at another revision, or one whose source has been edited."""
    if checkout.is_symlink() or git("-C", checkout, "rev-parse", "HEAD") != suppliers.revision(name):
        raise ValueError(f"Use a new destination for {name} at {suppliers.revision(name)}.")
    if git("-C", checkout, "status", "--porcelain", "--", "src"):
        raise ValueError(f"Use a clean destination for {name}.")
    return checkout


def fetch(name: str, checkout: Path) -> Path:
    """Place one supplier at its exact revision. An interrupted fetch leaves nothing behind."""
    if checkout.exists() or checkout.is_symlink():
        return verify(name, checkout)
    checkout.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{name}-", dir=checkout.parent) as temporary:
        staged = Path(temporary) / "checkout"
        staged.mkdir()
        git("-C", staged, "init", "--quiet")
        git("-C", staged, "fetch", "--quiet", "--depth=1", suppliers.url(name), suppliers.revision(name))
        git("-C", staged, "checkout", "--quiet", "--detach", "FETCH_HEAD")
        verify(name, staged)
        staged.rename(checkout)
    return checkout


def fetch_all(names, place) -> dict[str, Path]:
    """Fetch several suppliers at once. ``place`` maps a name to its directory.

    One that the manifest says may be missing is left out when it cannot be fetched. Any other failure stops here.
    """
    def one(name):
        try:
            return fetch(name, place(name))
        except subprocess.CalledProcessError:
            if "may_be_missing" not in suppliers.MANIFEST[name]:
                raise
            return None

    names = list(names)
    with ThreadPoolExecutor(len(names)) as pool:
        found = dict(zip(names, pool.map(one, names), strict=True))
    return {name: path for name, path in found.items() if path is not None}
