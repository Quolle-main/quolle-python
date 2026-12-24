"""Email operations."""

from __future__ import annotations

from urllib.parse import quote as _urlquote
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence, Union


def _quote(email_id: str) -> str:
    """Path-safe id: a '/' or '?' in an id must never change the URL."""
    return _urlquote(str(email_id), safe="")

if TYPE_CHECKING:  # pragma: no cover
    from datetime import datetime

    from ..client import Quolle

Recipient = Union[str, Sequence[str]]


def attachment(
    path: str,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    content_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Build an attachment dict from a file on disk.

    Reads the file, base64-encodes it, and guesses the content type from the
    filename. Pass the result(s) to ``emails.send(attachments=[...])``.

    Set ``content_id`` to embed the file inline — reference it in your HTML with
    ``<img src="cid:the-id">``.

    To attach a remote file instead, skip this helper and pass a dict with a
    ``path`` (URL) and ``filename`` — Quolle fetches it at send time.
    """
    import base64
    import mimetypes
    import os

    with open(path, "rb") as f:
        data = f.read()
    name = filename or os.path.basename(path)
    ctype = content_type or mimetypes.guess_type(name)[0] or "application/octet-stream"
    att: Dict[str, Any] = {
        "filename": name,
        "content": base64.b64encode(data).decode("ascii"),
        "contentType": ctype,
    }
    if content_id is not None:
        att["contentId"] = content_id
    return att


def _build_payload(
    from_: str,
    to: Recipient,
    subject: Optional[str] = None,
    html: Optional[str] = None,
    text: Optional[str] = None,
    template: Optional[str] = None,
    variables: Optional[Dict[str, Any]] = None,
    reply_to: Optional[Recipient] = None,
    scheduled_at: Optional[str] = None,
    attachments: Optional[List[Dict[str, Any]]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    message_type: Optional[str] = None,
    *,
    cc: Optional[Recipient] = None,
    bcc: Optional[Recipient] = None,
    headers: Optional[Dict[str, str]] = None,
    topic_id: Optional[str] = None,
) -> Dict[str, Any]:
    # ``from`` is a Python keyword, so the SDK accepts ``from_`` and maps it.
    payload: Dict[str, Any] = {"from": from_, "to": list(to) if not isinstance(to, str) else to}
    if subject is not None:
        payload["subject"] = subject
    if html is not None:
        payload["html"] = html
    if text is not None:
        payload["text"] = text
    if template is not None:
        payload["template"] = template
    if variables is not None:
        payload["variables"] = variables
    if reply_to is not None:
        payload["replyTo"] = reply_to if isinstance(reply_to, str) else list(reply_to)
    if cc is not None:
        payload["cc"] = cc if isinstance(cc, str) else list(cc)
    if bcc is not None:
        payload["bcc"] = bcc if isinstance(bcc, str) else list(bcc)
    if headers is not None:
        payload["headers"] = dict(headers)
    if topic_id is not None:
        payload["topicId"] = topic_id
    if scheduled_at is not None:
        payload["scheduledAt"] = scheduled_at
    if attachments is not None:
        payload["attachments"] = attachments
    if metadata is not None:
        payload["metadata"] = metadata
    if message_type is not None:
        if message_type not in ("transactional", "marketing"):
            raise ValueError('message_type must be "transactional" or "marketing"')
        payload["type"] = message_type
    return payload


class Emails:
    """Send and manage emails."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def send(
        self,
        from_: str,
        to: Recipient,
        subject: Optional[str] = None,
        html: Optional[str] = None,
        text: Optional[str] = None,
        template: Optional[str] = None,
        variables: Optional[Dict[str, Any]] = None,
        reply_to: Optional[Recipient] = None,
        scheduled_at: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
        message_type: Optional[str] = None,
        *,
        cc: Optional[Recipient] = None,
        bcc: Optional[Recipient] = None,
        headers: Optional[Dict[str, str]] = None,
        topic_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Queue an email for immediate or scheduled delivery.

        Provide either ``html`` (with ``subject``) or a ``template`` slug (with
        optional ``variables``). Returns a dict with at least ``id`` and
        ``message``; scheduled sends also return ``scheduledAt`` and ``status``.

        ``attachments`` is a list of dicts, each with ``filename``, ``content``
        (the file bytes base64-encoded as a string), and an optional
        ``contentType``. Use :func:`quolle.attachment` to build one from a file.
        Up to 20 attachments, 10 MB total.

        Pass ``idempotency_key`` to make retries safe — the same key returns the
        original result instead of sending twice.

        ``message_type`` is ``"transactional"`` (the default) or ``"marketing"``.
        Marketing mail gets one-click unsubscribe headers and a footer link, and
        honours unsubscribes; transactional mail never does.

        ``cc`` and ``bcc`` take an address or a list; ``to``, ``cc`` and ``bcc``
        together take at most 50. ``reply_to`` takes one address or up to 10.
        ``headers`` adds up to 12 of your own email headers (printable ASCII
        values, 1-995 characters). ``topic_id`` skips contacts who opted out of
        that topic.
        """
        payload = _build_payload(
            from_, to, subject, html, text, template, variables,
            reply_to, scheduled_at, attachments, metadata, message_type,
            cc=cc, bcc=bcc, headers=headers, topic_id=topic_id,
        )
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._client.request("POST", "/v1/emails/send", payload, headers)

    def send_batch(
        self,
        emails: List[Dict[str, Any]],
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send up to 100 emails in one all-or-nothing request.

        Each item is a dict of the same fields ``send`` accepts, but using the
        raw API names (``from``, ``replyTo``, ``scheduledAt``). Returns
        ``{"queued": <count>, "ids": [...]}``.
        """
        body = {"emails": emails}
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._client.request("POST", "/v1/emails/batch", body, headers)

    def get(self, email_id: str) -> Dict[str, Any]:
        """Retrieve a single email by ID (status, timestamps, open/click counts)."""
        resp = self._client.request("GET", f"/v1/emails/{_quote(email_id)}")
        return resp.get("email", resp)

    def cancel(self, email_id: str) -> Dict[str, Any]:
        """Cancel a scheduled email that has not yet been sent."""
        return self._client.request("DELETE", f"/v1/emails/{_quote(email_id)}/cancel")

    def reschedule(self, email_id: str, scheduled_at: Union[str, "datetime"]) -> Dict[str, Any]:
        """Move a scheduled email to another time: ``{"id", "scheduledAt", "status"}``.

        ``scheduled_at`` is an ISO 8601 string with an offset or ``Z``, or an
        aware ``datetime``. Same rules as scheduling: in the future, at most 90
        days ahead. Only a ``scheduled`` email can be moved (409 otherwise).
        """
        when = scheduled_at if isinstance(scheduled_at, str) else scheduled_at.isoformat()
        return self._client.call("PATCH", f"/v1/emails/{_quote(email_id)}", json={"scheduledAt": when})

    def attachments(self, email_id: str) -> List[Dict[str, Any]]:
        """What the email carried: ``filename``, ``contentType``, ``size``. Quolle
        keeps the record, not the files."""
        return self._client.call("GET", f"/v1/emails/{_quote(email_id)}/attachments").get("attachments", [])

    def share(self, email_id: str, *, expires_in_hours: Optional[int] = None) -> Dict[str, Any]:
        """A link that shows the email as sent, without account access:
        ``{"url", "expiresAt"}``. Lasts 24 hours unless ``expires_in_hours``
        (1-168) says otherwise, and can't be withdrawn early."""
        payload = {"expiresInHours": expires_in_hours} if expires_in_hours is not None else {}
        return self._client.call("POST", f"/v1/emails/{_quote(email_id)}/share", json=payload)
