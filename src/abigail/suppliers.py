"""The one supplier manifest, read by the runtime, installer, CI and checks.

``data/suppliers.json`` holds the exact revision of every supplier Abigail is
verified against. Nothing else in the repository states a revision by hand;
``tests/test_suppliers.py`` fails if one appears.
"""

from __future__ import annotations

import json
from importlib.resources import files

MANIFEST = json.loads(files("abigail").joinpath("data/suppliers.json").read_text(encoding="utf-8"))
# Suppliers a running mind loads. SCL and Ed serve explicit operator commands only.
RUNTIME = tuple(name for name, entry in MANIFEST.items() if entry.get("role") != "tool")


def revision(name: str) -> str:
    """The exact commit Abigail is verified against for one supplier."""
    return MANIFEST[name]["revision"]


def url(name: str) -> str:
    """The public clone address of one supplier."""
    return f"https://github.com/{MANIFEST[name]['repository']}.git"
