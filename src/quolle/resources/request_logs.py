"""The API request log. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Literal, Optional, Union

from ._util import q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


class RequestLogs:
    """Every request made with your API keys in the last 30 days (``client.request_logs``):
    status, timing, and for an error the code and message returned. Bodies aren't recorded."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(
        self,
        *,
        status: Optional[Union[int, str]] = None,
        method: Optional[Literal["GET", "POST", "PUT", "PATCH", "DELETE"]] = None,
        api_key_id: Optional[str] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        before: Optional[str] = None,
    ) -> Dict[str, Any]:
        """``{"data", "has_more"}``, newest first (50 by default, up to 100).
        ``status`` is an exact code (``422``) or a class (``"4xx"``)."""
        query = {"status": status, "method": method, "apiKeyId": api_key_id, "limit": limit, "after": after, "before": before}
        return self._client.call("GET", "/v1/request-logs", query=query)

    def get(self, log_id: str) -> Dict[str, Any]:
        return self._client.call("GET", f"/v1/request-logs/{q(log_id)}").get("log", {})
