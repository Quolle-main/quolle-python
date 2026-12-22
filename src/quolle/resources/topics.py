"""Subscription topics. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ._util import body, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


class Topics:
    """Kinds of mail (product news, offers) a contact can opt out of one at a time (``client.topics``)."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self, *, include_archived: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Topics, each with how many people ``optedOut``."""
        return self._client.call("GET", "/v1/topics", query={"includeArchived": include_archived}).get("topics", [])

    def create(self, name: str, *, position: Optional[int] = None) -> Dict[str, Any]:
        return self._client.call("POST", "/v1/topics", json=body(name=name, position=position))

    def update(
        self,
        topic_id: str,
        *,
        name: Optional[str] = None,
        position: Optional[int] = None,
        archived: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Rename, reorder, or archive (``archived=True``) a topic."""
        payload = body(name=name, position=position, archived=archived)
        return self._client.call("PATCH", f"/v1/topics/{q(topic_id)}", json=payload)

    def remove(self, topic_id: str) -> Dict[str, Any]:
        """Archive a topic. Its opt-outs are kept."""
        return self._client.call("DELETE", f"/v1/topics/{q(topic_id)}")

    def opt_outs(self, topic_id: str) -> Dict[str, Any]:
        """Who opted out of this topic: ``topic`` and ``optOuts``."""
        return self._client.call("GET", f"/v1/topics/{q(topic_id)}/opt-outs")
