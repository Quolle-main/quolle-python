"""Purchases: what campaigns earned."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional, Union

from ._util import body, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


class Purchases:
    """Tell Quolle about orders (``client.purchases``). Each is credited to the
    campaign whose coupon code was used, else the last campaign the buyer clicked
    in the 7 days before buying."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def report(
        self,
        order_id: str,
        amount: Union[int, float, str],
        *,
        email: Optional[str] = None,
        contact_id: Optional[str] = None,
        currency: Optional[str] = None,
        code: Optional[str] = None,
        occurred_at: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Report a paid order: ``{"purchase", "duplicate"}``.

        ``amount`` is in major units (15000.5 is ₦15,000.50); ``currency`` defaults
        to NGN. Give the buyer's ``email`` or a ``contact_id``. ``code`` is the
        coupon code used, if any. Safe to retry: the same ``order_id`` is recorded
        once, and a repeat answers ``duplicate: True``.
        """
        payload = body(
            orderId=order_id,
            amount=amount,
            email=email,
            contactId=contact_id,
            currency=currency,
            code=code,
            occurredAt=occurred_at,
            metadata=metadata,
        )
        return self._client.call("POST", "/v1/purchases", json=payload)

    def list(
        self,
        *,
        campaign_id: Optional[str] = None,
        email: Optional[str] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        before: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Newest first: ``{"data", "has_more"}``."""
        query = {"campaignId": campaign_id, "email": email, "limit": limit, "after": after, "before": before}
        r = self._client.call("GET", "/v1/purchases", query=query)
        return {"data": r.get("data", []), "has_more": r.get("has_more", False)}

    def get(self, order_id: str) -> Dict[str, Any]:
        """One purchase, by your order id."""
        return self._client.call("GET", f"/v1/purchases/{q(order_id)}").get("purchase", {})

    def refund(self, order_id: str) -> Dict[str, Any]:
        """It stops counting toward revenue and the buyer's purchase count."""
        return self._client.call("POST", f"/v1/purchases/{q(order_id)}/refund").get("purchase", {})
