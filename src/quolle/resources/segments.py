"""Saved audience rules. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ._util import q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


class Segments:
    """Saved audience rules (``client.segments``). Use one in a campaign with ``segment_id``."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> List[Dict[str, Any]]:
        """Every segment, with how many ``contacts`` it matches now."""
        return self._client.call("GET", "/v1/segments").get("segments", [])

    def create(self, name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        return self._client.call("POST", "/v1/segments", json={"name": name, "rule": rule})

    def update(self, segment_id: str, name: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        return self._client.call("PUT", f"/v1/segments/{q(segment_id)}", json={"name": name, "rule": rule})

    def remove(self, segment_id: str) -> Dict[str, Any]:
        return self._client.call("DELETE", f"/v1/segments/{q(segment_id)}")

    def fields(self) -> Dict[str, Any]:
        """The fields a rule can test, including your contacts' custom fields."""
        return self._client.call("GET", "/v1/segments/fields")

    def preview(self, rule: Dict[str, Any]) -> Dict[str, Any]:
        """How many contacts a rule would match (``total``, ``sample``), without saving it."""
        return self._client.call("POST", "/v1/segments/preview", json={"rule": rule})

    def contacts(self, segment_id: str, *, limit: Optional[int] = None) -> Dict[str, Any]:
        """The contacts a segment matches now: ``total`` and ``contacts`` (default 100, at most 500)."""
        return self._client.call("GET", f"/v1/segments/{q(segment_id)}/contacts", query={"limit": limit})
