"""Suppressed addresses. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Literal, Optional, Sequence

from ._util import q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle

Reason = Literal["manual", "bounce", "validation", "complaint", "unsubscribed"]


class Suppressions:
    """Addresses Quolle won't mail (``client.suppressions``)."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(
        self,
        *,
        email: Optional[str] = None,
        reason: Optional[Reason] = None,
        since: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """One page: ``data``, ``total`` and ``nextCursor`` (pass it as ``cursor`` for the next).
        Default 50 a page, at most 100. ``since`` is ISO 8601."""
        query = {"email": email, "reason": reason, "since": since, "cursor": cursor, "limit": limit}
        return self._client.call("GET", "/v1/suppressions", query=query)

    def create(self, email: str) -> Dict[str, Any]:
        """Stop mailing an address."""
        return self._client.call("POST", "/v1/suppressions", json={"email": email})

    def create_many(self, emails: Sequence[str]) -> Dict[str, Any]:
        """Suppress up to 100 addresses: ``{"suppressed", "data"}``. One already
        suppressed keeps its reason."""
        return self._client.call("POST", "/v1/suppressions/batch", json={"emails": list(emails)})

    def remove_many(self, emails: Sequence[str]) -> Dict[str, Any]:
        """Remove up to 100 addresses, each by the same rules as :meth:`remove`:
        ``{"removed": [...], "failed": [{"email", "code", "error"}]}``."""
        return self._client.call("POST", "/v1/suppressions/batch/remove", json={"emails": list(emails)})

    def remove(self, email: str) -> Dict[str, Any]:
        """Mail an address again. Refused for complaints and unsubscribes (only the
        recipient can undo those) and limited for bounces."""
        return self._client.call("DELETE", f"/v1/suppressions/{q(email)}")
