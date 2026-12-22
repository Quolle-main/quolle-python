"""The account's blocklist. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from ._util import q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


class Blocklist:
    """Addresses and domains you never want to mail (``client.blocklist``)."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> Dict[str, Any]:
        """``data`` (the entries) and ``limit`` (how many the blocklist can hold)."""
        return self._client.call("GET", "/v1/blocklist")

    def create(self, pattern: str) -> Dict[str, Any]:
        """Block an address (``a@b.com``) or a whole domain (``b.com``)."""
        return self._client.call("POST", "/v1/blocklist", json={"pattern": pattern})

    def remove(self, entry_id: str) -> Dict[str, Any]:
        return self._client.call("DELETE", f"/v1/blocklist/{q(entry_id)}")
