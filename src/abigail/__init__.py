"""Abigail, the cognition of a Digital Mind."""

import sys

__version__ = "0.5.0"

if sys.platform == "win32":
    from . import windows

    windows.offer()
