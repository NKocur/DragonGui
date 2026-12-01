"""Helpers that keep DragonGUI importable on its oldest supported Python (3.9).

Use these instead of the 3.10+ spellings they replace:

* ``@dataclass(..., **DATACLASS_SLOTS)`` instead of ``@dataclass(..., slots=True)``;
  slots are applied on 3.10+ and skipped on 3.9.
* ``zip_strict(a, b)`` instead of ``zip(a, b, strict=True)``; the length check
  is kept on every version.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator
from itertools import zip_longest
from typing import Any, Dict, Tuple

DATACLASS_SLOTS: Dict[str, bool] = {"slots": True} if sys.version_info >= (3, 10) else {}


def zip_strict(*iterables: Iterable[Any]) -> Iterator[Tuple[Any, ...]]:
    """``zip(*iterables, strict=True)`` that also works on Python 3.9."""
    if sys.version_info >= (3, 10):
        return zip(*iterables, strict=True)
    return _zip_strict_fallback(iterables)


def _zip_strict_fallback(iterables: Tuple[Iterable[Any], ...]) -> Iterator[Tuple[Any, ...]]:
    missing = object()
    for items in zip_longest(*iterables, fillvalue=missing):
        if any(item is missing for item in items):
            raise ValueError("zip_strict() arguments have different lengths")
        yield items
