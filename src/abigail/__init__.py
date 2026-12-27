"""Abigail, the cognition of a Digital Mind."""

import sys

__version__ = "0.6.1"

if sys.platform == "win32":
    from . import windows

    windows.offer()
