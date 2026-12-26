"""Coupon offers: a code for every recipient."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Literal, Optional

from ._util import UNSET, body, nullable, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle

OfferKind = Literal["generated", "uploaded"]
CodeStatus = Literal["all", "available", "assigned", "redeemed"]


class Offers:
    """Coupon offers (``client.offers``). Attach one to a campaign with ``offer_id``
    and each recipient gets their own code, shown where the message has
    ``{{offerCode}}``."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self, *, include_archived: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Offers, each with ``codes``: how many are given, used and left."""
        return self._client.call("GET", "/v1/offers", query={"includeArchived": include_archived}).get("data", [])

    def create(
        self,
        name: str,
        kind: OfferKind,
        *,
        description: Optional[str] = None,
        prefix: Optional[str] = None,
        expires_at: Optional[str] = None,
        codes: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create an offer: ``{"offer", "upload"?}``.

        ``kind="generated"`` makes a unique code per recipient (``prefix="XMAS"``
        gives XMAS-7KQ2MP4D). ``kind="uploaded"`` hands out your own ``codes``, one
        per recipient (up to 10,000 here; more with :meth:`upload_codes`).
        """
        payload = body(name=name, kind=kind, description=description, prefix=prefix, expiresAt=expires_at, codes=codes)
        return self._client.call("POST", "/v1/offers", json=payload)

    def get(self, offer_id: str) -> Dict[str, Any]:
        return self._client.call("GET", f"/v1/offers/{q(offer_id)}").get("offer", {})

    def update(
        self,
        offer_id: str,
        *,
        name: Optional[str] = None,
        description: Any = UNSET,
        expires_at: Any = UNSET,
        archived: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Rename, change expiry, or withdraw (``archived=True``). ``None`` clears
        the description or expiry."""
        payload = {**body(name=name, archived=archived), **nullable(description=description, expiresAt=expires_at)}
        return self._client.call("PATCH", f"/v1/offers/{q(offer_id)}", json=payload).get("offer", {})

    def upload_codes(self, offer_id: str, codes: List[str]) -> Dict[str, Any]:
        """Add your own codes to an uploaded offer, up to 10,000 at a time:
        ``{"upload": {"added", "duplicates", "invalid"}, "offer"}``."""
        return self._client.call("POST", f"/v1/offers/{q(offer_id)}/codes", json={"codes": codes})

    def list_codes(
        self,
        offer_id: str,
        *,
        status: Optional[CodeStatus] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        before: Optional[str] = None,
    ) -> Dict[str, Any]:
        """An offer's codes: ``{"data", "has_more"}``."""
        query = {"status": status, "limit": limit, "after": after, "before": before}
        r = self._client.call("GET", f"/v1/offers/{q(offer_id)}/codes", query=query)
        return {"data": r.get("data", []), "has_more": r.get("has_more", False)}

    def check_code(self, code: str) -> Dict[str, Any]:
        """For a checkout: ``valid``, and if not, ``reason`` ("redeemed", "expired",
        "archived"), plus who it was given to and in which campaign."""
        return self._client.call("GET", f"/v1/offers/codes/{q(code.strip())}").get("code", {})

    def redeem_code(self, code: str, *, order_id: Optional[str] = None) -> Dict[str, Any]:
        """Spend a code. Raises a 409 error when already used, 422 when expired or withdrawn."""
        return self._client.call(
            "POST", f"/v1/offers/codes/{q(code.strip())}/redeem", json=body(orderId=order_id)
        ).get("code", {})
