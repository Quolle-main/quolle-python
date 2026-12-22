"""Small helpers shared by the resources."""

from __future__ import annotations

from typing import Any, Dict
from urllib.parse import quote as _urlquote


class _Unset:
    """Marks an argument that wasn't passed, where ``None`` means "clear it"."""

    def __repr__(self) -> str:  # pragma: no cover
        return "UNSET"


UNSET: Any = _Unset()


def q(value: str) -> str:
    """URL-encode one path segment."""
    return _urlquote(str(value), safe="")


def body(**fields: Any) -> Dict[str, Any]:
    """A JSON body from arguments named as the API names them, leaving out
    anything that is ``None`` or wasn't passed."""
    return {k: v for k, v in fields.items() if v is not None and v is not UNSET}


def nullable(**fields: Any) -> Dict[str, Any]:
    """For arguments that default to ``UNSET``: anything passed is sent,
    ``None`` included (as ``null``, which the API reads as "clear this")."""
    return {k: v for k, v in fields.items() if v is not UNSET}
