from __future__ import annotations

from datetime import UTC, datetime

import pytest

from abigail.tirzah_pin import load_consumer


@pytest.fixture(scope="session")
def tz():
    """The pinned Tirzah consumer module."""
    return load_consumer()


@pytest.fixture()
def store_path(tmp_path):
    return tmp_path / "mind.json"


def fixed_clock():
    return datetime(2026, 12, 8, tzinfo=UTC)
