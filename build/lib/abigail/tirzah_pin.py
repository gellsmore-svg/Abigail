"""The exact Tirzah consumer contract Abigail is built and verified against.

Abigail does not vendor or reimplement Tirzah persistence. It imports the
public ``tirzah.experimental.consumer`` module from a checkout at the pinned
commit and refuses any other revision or API version, so a contract change
is noticed rather than silently absorbed.

Locate the checkout with ``ABIGAIL_TIRZAH_ROOT`` or, by default,
``<repo>/.deps/tirzah`` (populate it with ``scripts/bootstrap.py .deps``).
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

from . import suppliers

TIRZAH_PIN = suppliers.revision("tirzah")
TIRZAH_API_VERSION = 1
TIRZAH_CONTRACT = "design-work/semantic-engine-iomr/CONSUMER-CONTRACT.md"

_REPO = Path(__file__).resolve().parents[2]


class PinError(RuntimeError):
    """The available Tirzah checkout does not match the verified contract."""


def tirzah_root() -> Path:
    return Path(os.environ.get("ABIGAIL_TIRZAH_ROOT", _REPO / ".deps" / "tirzah")).resolve()


def checkout_revision(root: Path) -> str:
    """The commit a supplier checkout is at."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise PinError(f"Cannot establish the Tirzah revision at {root}: {error}") from error
    return result.stdout.strip()


def load_consumer(root: Path | None = None) -> ModuleType:
    """Import and return ``tirzah.experimental.consumer`` after verifying the pin."""
    root = root.resolve() if root is not None else tirzah_root()
    revision = checkout_revision(root)
    if revision != TIRZAH_PIN:
        raise PinError(f"Tirzah checkout {root} is at {revision}; Abigail is verified against {TIRZAH_PIN}.")
    source = str(root / "src")
    if source not in sys.path:
        sys.path.insert(0, source)
    consumer = importlib.import_module("tirzah.experimental.consumer")
    loaded_from = Path(consumer.__file__).resolve()
    if not loaded_from.is_relative_to(root):
        raise PinError(f"tirzah was imported from {loaded_from}, not the pinned checkout {root}.")
    if consumer.API_VERSION != TIRZAH_API_VERSION:
        raise PinError(f"Tirzah consumer API {consumer.API_VERSION}; expected {TIRZAH_API_VERSION}.")
    return consumer


def dependency_record() -> dict:
    """Evidence of the dependency actually used, for run reports."""
    root = tirzah_root()
    return {
        "supplier": "tirzah",
        "module": "tirzah.experimental.consumer",
        "api_version": TIRZAH_API_VERSION,
        "pin": TIRZAH_PIN,
        "checkout_revision": checkout_revision(root),
        "contract": f"https://github.com/gellsmore-svg/tirzah/blob/{TIRZAH_PIN}/{TIRZAH_CONTRACT}",
    }
