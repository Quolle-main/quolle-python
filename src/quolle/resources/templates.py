"""Email templates. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional

from ._util import UNSET, body, nullable, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle


class Templates:
    """Email templates (``client.templates``). Send with one by passing its slug:
    ``emails.send(..., template="welcome", variables={...})``."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> List[Dict[str, Any]]:
        """Every template, without the bodies (use :meth:`get` for those)."""
        return self._client.call("GET", "/v1/templates").get("templates", [])

    def create(
        self,
        slug: str,
        name: str,
        subject: str,
        body_html: str,
        *,
        text_body: Optional[str] = None,
        layout: Optional[str] = None,
        draft: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Create a template. ``body_html`` is Handlebars, checked when saved so a
        broken one can't reach a send. ``layout`` is a layout's slug."""
        payload = body(slug=slug, name=name, subject=subject, body=body_html, textBody=text_body, layout=layout, draft=draft)
        return self._client.call("POST", "/v1/templates", json=payload).get("template", {})

    def get(self, template_id: str) -> Dict[str, Any]:
        return self._client.call("GET", f"/v1/templates/{q(template_id)}").get("template", {})

    def update(
        self,
        template_id: str,
        *,
        slug: Optional[str] = None,
        name: Optional[str] = None,
        subject: Optional[str] = None,
        body_html: Optional[str] = None,
        text_body: Any = UNSET,
        layout: Any = UNSET,
        draft: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Change a template; each save keeps the previous version. ``text_body=None``
        removes the plain-text version and ``layout=None`` detaches the layout."""
        payload = {
            **body(slug=slug, name=name, subject=subject, body=body_html, draft=draft),
            **nullable(textBody=text_body, layout=layout),
        }
        return self._client.call("PUT", f"/v1/templates/{q(template_id)}", json=payload).get("template", {})

    def remove(self, template_id: str) -> Dict[str, Any]:
        return self._client.call("DELETE", f"/v1/templates/{q(template_id)}")

    def publish(self, template_id: str) -> Dict[str, Any]:
        """Publish a draft so it can be sent. Changes nothing else and writes no version."""
        return self._client.call("POST", f"/v1/templates/{q(template_id)}/publish").get("template", {})

    def duplicate(self, template_id: str, *, slug: Optional[str] = None, name: Optional[str] = None) -> Dict[str, Any]:
        """Copy a template as a draft with its own history. ``slug`` defaults to the
        original's plus ``-copy``, ``name`` to the original's plus "(copy)"."""
        return self._client.call(
            "POST", f"/v1/templates/{q(template_id)}/duplicate", json=body(slug=slug, name=name)
        ).get("template", {})

    def versions(self, template_id: str) -> List[Dict[str, Any]]:
        """Version history, newest first."""
        return self._client.call("GET", f"/v1/templates/{q(template_id)}/versions").get("versions", [])

    def version(self, template_id: str, version_id: str) -> Dict[str, Any]:
        """One past version, with its body."""
        path = f"/v1/templates/{q(template_id)}/versions/{q(version_id)}"
        return self._client.call("GET", path).get("version", {})

    def stats(self, template_id: str, *, from_: Optional[str] = None, to: Optional[str] = None) -> Dict[str, Any]:
        """How mail sent with this template performed, between ``from_`` and ``to`` (ISO 8601)."""
        return self._client.call("GET", f"/v1/templates/{q(template_id)}/stats", query={"from": from_, "to": to})

    def timeseries(self, template_id: str, *, from_: Optional[str] = None, to: Optional[str] = None) -> Dict[str, Any]:
        """The same figures over time."""
        path = f"/v1/templates/{q(template_id)}/stats/timeseries"
        return self._client.call("GET", path, query={"from": from_, "to": to})
