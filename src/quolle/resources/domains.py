"""Sending domains. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional
from urllib.parse import quote as _urlquote

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


def _q(value: str) -> str:
    return _urlquote(str(value), safe="")


class Domains:
    """Add, inspect, verify and remove sending domains (``client.domains``)."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> List[Dict[str, Any]]:
        """Every sending domain, with its verification and warm-up state."""
        return self._client.request("GET", "/v1/domains").get("domains", [])

    def create(self, domain: str) -> Dict[str, Any]:
        """Add a domain (e.g. ``mail.example.com``). Returns ``domain`` and the ``dnsRecords`` to publish."""
        return self._client.request("POST", "/v1/domains", {"domain": domain})

    def get(self, domain_id: str) -> Dict[str, Any]:
        """One domain by id."""
        return self._client.request("GET", f"/v1/domains/{_q(domain_id)}").get("domain", {})

    def records(self, domain_id: str, *, check: bool = False) -> Dict[str, Any]:
        """The DNS records to publish. With ``check=True`` each record also carries
        its DNS ``status`` (ok, missing or wrong) and the value ``found``. While
        another account holds the domain, the answer has a ``claim`` note."""
        query = {"check": "true"} if check else None
        return self._client.call("GET", f"/v1/domains/{_q(domain_id)}/records", query=query)

    def verify(self, domain_id: str) -> Dict[str, Any]:
        """Check DNS again now instead of waiting for the next automatic check."""
        return self._client.request("POST", f"/v1/domains/{_q(domain_id)}/recheck")

    def status(self, domain_id: str) -> Dict[str, Any]:
        """Verification state of one domain, without checking DNS again."""
        return self._client.request("GET", f"/v1/domains/{_q(domain_id)}/status")

    def set_tracking(self, domain_id: str, enabled: bool) -> Dict[str, Any]:
        """Turn open and click tracking on or off for mail from this domain."""
        return self._client.request("PATCH", f"/v1/domains/{_q(domain_id)}/tracking", {"enabled": enabled})

    def set_tracking_domain(self, domain_id: str, tracking_domain: str) -> Dict[str, Any]:
        """Serve tracked links from your own subdomain (e.g. ``links.example.com``).
        Returns the CNAME to publish; then :meth:`verify_tracking_domain`."""
        path = f"/v1/domains/{_q(domain_id)}/tracking-domain"
        return self._client.request("PUT", path, {"trackingDomain": tracking_domain})

    def verify_tracking_domain(self, domain_id: str) -> Dict[str, Any]:
        """Check the tracking domain's DNS now."""
        return self._client.request("POST", f"/v1/domains/{_q(domain_id)}/tracking-domain/verify")

    def remove_tracking_domain(self, domain_id: str) -> Dict[str, Any]:
        """Go back to Quolle's own tracking domain."""
        return self._client.request("DELETE", f"/v1/domains/{_q(domain_id)}/tracking-domain")

    def share_records(self, domain_id: str, email: str, *, message: Optional[str] = None) -> Dict[str, Any]:
        """Email the DNS records to whoever manages DNS, with an optional note."""
        payload: Dict[str, Any] = {"email": email}
        if message is not None:
            payload["message"] = message
        return self._client.request("POST", f"/v1/domains/{_q(domain_id)}/share-records", payload)

    def remove(self, domain_id: str) -> Dict[str, Any]:
        """Remove a domain. Mail can no longer be sent from it."""
        return self._client.request("DELETE", f"/v1/domains/{_q(domain_id)}")
