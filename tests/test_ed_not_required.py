"""Ordinary Abigail imports do not require Ed."""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path


def test_ordinary_import_does_not_require_ed():
    import abigail
    import abigail.mind
    import abigail.quiet_worker

    assert abigail.__doc__
    assert not any(name == "ed" or name.startswith("ed.") for name in sys.modules)
    project = tomllib.loads(
        (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]
    assert project["dependencies"] == []
    extras = project.get("optional-dependencies", {})
    assert "ed" not in extras
    declared = [item for values in extras.values() for item in values]
    assert not any(item.split()[0].split("[")[0] in {"ed", "ed-witness"} for item in declared)
