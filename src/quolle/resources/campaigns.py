"""Marketing campaigns (the API's /v1/broadcasts). Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Literal, Optional

from ._util import UNSET, body, nullable, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle

RecipientFilter = Literal[
    "all", "delivered", "opened", "not_opened", "clicked", "bounced", "unsubscribed", "skipped"
]


def _message(
    list_id: str,
    from_: str,
    subject: str,
    html: str,
    name: Optional[str],
    reply_to: Optional[str],
    topic_id: Any,
    segment_id: Any,
) -> Dict[str, Any]:
    return {
        **body(listId=list_id, **{"from": from_}, subject=subject, html=html, name=name, replyTo=reply_to),
        **nullable(topicId=topic_id, segmentId=segment_id),
    }


def _draft_fields(
    name, list_id, from_, reply_to, subject, html, topic_id, segment_id, template_id, offer_id=UNSET
) -> Dict[str, Any]:
    return {
        **body(**{"from": from_}, subject=subject, html=html),
        **nullable(
            name=name,
            listId=list_id,
            replyTo=reply_to,
            topicId=topic_id,
            segmentId=segment_id,
            templateId=template_id,
            offerId=offer_id,
        ),
    }


class Campaigns:
    """Campaigns to a contact list (``client.campaigns``). They need a marketing plan
    and an approved account. Unsubscribed, bounced and complained addresses, and
    topic opt-outs, are left out automatically."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(
        self, *, limit: Optional[int] = None, after: Optional[str] = None, before: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Campaigns, newest first, with delivery and engagement counts (50 by
        default; :meth:`list_page` also gives ``has_more``)."""
        return self.list_page(limit=limit, after=after, before=before).get("broadcasts", [])

    def list_page(
        self, *, limit: Optional[int] = None, after: Optional[str] = None, before: Optional[str] = None
    ) -> Dict[str, Any]:
        """One page: ``{"broadcasts", "has_more"}``. ``limit`` up to 100; pass the
        last id as ``after`` for the next page."""
        return self._client.call("GET", "/v1/broadcasts", query={"limit": limit, "after": after, "before": before})

    # -- Drafts ---------------------------------------------------------------

    def create_draft(
        self,
        *,
        name: Any = UNSET,
        list_id: Any = UNSET,
        from_: Optional[str] = None,
        reply_to: Any = UNSET,
        subject: Optional[str] = None,
        html: Optional[str] = None,
        topic_id: Any = UNSET,
        segment_id: Any = UNSET,
        template_id: Any = UNSET,
        offer_id: Any = UNSET,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Save a campaign without sending it. Every field is optional; send it later
        with :meth:`send_draft`. ``get(id)["draft"]`` reads it back."""
        payload = _draft_fields(name, list_id, from_, reply_to, subject, html, topic_id, segment_id, template_id, offer_id)
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._client.call("POST", "/v1/broadcasts/drafts", json=payload, headers=headers).get("draft", {})

    def update_draft(
        self,
        campaign_id: str,
        *,
        name: Any = UNSET,
        list_id: Any = UNSET,
        from_: Optional[str] = None,
        reply_to: Any = UNSET,
        subject: Optional[str] = None,
        html: Optional[str] = None,
        topic_id: Any = UNSET,
        segment_id: Any = UNSET,
        template_id: Any = UNSET,
        offer_id: Any = UNSET,
    ) -> Dict[str, Any]:
        """Change a draft: only the fields passed; ``None`` clears one. 409 once it
        isn't a draft."""
        payload = _draft_fields(name, list_id, from_, reply_to, subject, html, topic_id, segment_id, template_id, offer_id)
        return self._client.call("PATCH", f"/v1/broadcasts/{q(campaign_id)}", json=payload).get("draft", {})

    def duplicate(self, campaign_id: str) -> Dict[str, Any]:
        """Copy any campaign, sent or not, into a new draft."""
        return self._client.call("POST", f"/v1/broadcasts/{q(campaign_id)}/duplicate").get("draft", {})

    def delete_draft(self, campaign_id: str) -> Dict[str, Any]:
        """Delete a draft: ``{"id", "deleted"}``. A campaign that was scheduled or sent
        keeps its history (409); cancel it instead."""
        return self._client.call("DELETE", f"/v1/broadcasts/{q(campaign_id)}")

    def send_draft(
        self, campaign_id: str, *, scheduled_at: Optional[str] = None, idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send a draft now, or at ``scheduled_at``. Same checks as :meth:`create`; an
        incomplete draft gets 400 naming the missing ``fields`` and stays a draft."""
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._client.call(
            "POST", f"/v1/broadcasts/{q(campaign_id)}/send", json=body(scheduledAt=scheduled_at), headers=headers
        )

    def create(
        self,
        list_id: str,
        from_: str,
        subject: str,
        html: str,
        *,
        name: Optional[str] = None,
        reply_to: Optional[str] = None,
        topic_id: Any = UNSET,
        segment_id: Any = UNSET,
        scheduled_at: Optional[str] = None,
        template_id: Optional[str] = None,
        offer_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a campaign now, or at ``scheduled_at`` (ISO 8601).

        ``topic_id`` leaves out people who opted out of that topic; ``segment_id``
        sends only to the list's contacts matching that segment. ``template_id``
        records the saved template it started from (see :meth:`from_template`);
        the ``html`` passed is what's sent. ``offer_id`` gives each recipient their
        own coupon code from that offer, shown where the message has
        ``{{offerCode}}``. Pass ``idempotency_key`` so a retried call can't send it
        twice.
        """
        payload = _message(list_id, from_, subject, html, name, reply_to, topic_id, segment_id)
        if scheduled_at is not None:
            payload["scheduledAt"] = scheduled_at
        if template_id is not None:
            payload["templateId"] = template_id
        if offer_id is not None:
            payload["offerId"] = offer_id
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else None
        return self._client.call("POST", "/v1/broadcasts", json=payload, headers=headers)

    def get(self, campaign_id: str) -> Dict[str, Any]:
        """One campaign with its ``stats``, ``dispatch`` and per-recipient activity.

        ``hold`` (also on :meth:`list`) says why a campaign is held, or why a due
        scheduled one is waiting: ``{"code", "message", "resumable"}``, else None.
        ``sourceTemplate`` is the saved template it started from, if any.
        ``offer`` is its coupon offer, and ``revenue`` what it earned:
        ``{"purchases", "buyers", "revenue": [{"currency", "amount"}], "conversionRate", ...}``.
        """
        return self._client.call("GET", f"/v1/broadcasts/{q(campaign_id)}")

    def cancel(self, campaign_id: str) -> Dict[str, Any]:
        """Cancel a draft, scheduled, sending or held campaign. ``stopped`` is how many won't be mailed."""
        return self._client.call("POST", f"/v1/broadcasts/{q(campaign_id)}/cancel")

    def resume(self, campaign_id: str) -> Dict[str, Any]:
        """Send the rest of a campaign your account stopped part-way (``hold["resumable"]``).

        Once the marketing plan is paid or upgraded, or the sending domain verifies
        again. The plan, limits and domain are checked again for everyone still
        waiting; if one still stands this raises :class:`QuolleError` with that
        ``code`` (e.g. ``subscription_past_due``). A campaign Quolle held raises
        403: contact support, or cancel it. Returns ``{"message", "remaining"}``.
        """
        return self._client.call("POST", f"/v1/broadcasts/{q(campaign_id)}/resume")

    def links(self, campaign_id: str) -> Dict[str, Any]:
        """Which links readers clicked, most clicked first: ``{"links", "people", "clicks", "since"}``."""
        return self._client.call("GET", f"/v1/broadcasts/{q(campaign_id)}/links")

    def report(self, campaign_id: str, *, format: Literal["pdf", "xlsx"] = "pdf", tz: Optional[str] = None) -> bytes:
        """The campaign report as file bytes: a PDF, or an Excel workbook (``format="xlsx"``)
        that adds every recipient (up to 50,000). Times in ``tz`` (IANA, default
        Africa/Lagos). Limited to 30 reports an hour per account.

            open("report.pdf", "wb").write(client.campaigns.report(campaign_id))
        """
        return self._client.call(
            "GET", f"/v1/broadcasts/{q(campaign_id)}/report", query={"format": format, "tz": tz}, response="bytes"
        )

    def from_template(self, template_id: str) -> Dict[str, Any]:
        """A saved template's subject and HTML (layout included), to start a campaign from.

        ``unknownFields`` lists merge tags no contact has. Pass ``template_id`` to
        :meth:`create` to record where it came from.
        """
        return self._client.call("GET", f"/v1/broadcasts/from-template/{q(template_id)}")

    def preflight(
        self,
        list_id: str,
        from_: str,
        subject: str,
        html: str,
        *,
        topic_id: Any = UNSET,
        segment_id: Any = UNSET,
    ) -> Dict[str, Any]:
        """Check a campaign before sending: ``ok``, and ``issues`` such as an unverified
        From domain or an unknown merge tag."""
        payload = _message(list_id, from_, subject, html, None, None, topic_id, segment_id)
        return self._client.call("POST", "/v1/broadcasts/preflight", json=payload)

    def preview(self, list_id: str, *, topic_id: Any = UNSET, segment_id: Any = UNSET) -> Dict[str, Any]:
        """How many people a campaign would actually reach (``recipientCount``, ``sample``)."""
        payload = {"listId": list_id, **nullable(topicId=topic_id, segmentId=segment_id)}
        return self._client.call("POST", "/v1/broadcasts/preview", json=payload)

    def test(
        self,
        to: str,
        list_id: str,
        from_: str,
        subject: str,
        html: str,
        *,
        name: Optional[str] = None,
        reply_to: Optional[str] = None,
        topic_id: Any = UNSET,
        segment_id: Any = UNSET,
    ) -> Dict[str, Any]:
        """Send one test copy to ``to`` (an address on your account or team)."""
        payload = {"to": to, **_message(list_id, from_, subject, html, name, reply_to, topic_id, segment_id)}
        return self._client.call("POST", "/v1/broadcasts/test", json=payload)

    def recipients(
        self,
        campaign_id: str,
        *,
        filter: Optional[RecipientFilter] = None,
        q: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """A campaign's ``recipients``, filtered and paged (default 100, at most 500)."""
        query = {"filter": filter, "q": q, "cursor": cursor, "limit": limit}
        return self._client.call("GET", f"/v1/broadcasts/{_q(campaign_id)}/recipients", query=query)

    def recipient(self, campaign_id: str, recipient_id: str) -> Dict[str, Any]:
        """One recipient's activity on a campaign."""
        return self._client.call("GET", f"/v1/broadcasts/{_q(campaign_id)}/recipients/{_q(recipient_id)}")

    def export_recipients(self, campaign_id: str, *, filter: Optional[RecipientFilter] = None) -> str:
        """A campaign's recipients as CSV text, e.g. ``filter="not_opened"`` for a resend list."""
        return self._client.call(
            "GET",
            f"/v1/broadcasts/{_q(campaign_id)}/recipients/export",
            query={"filter": filter},
            response="text",
        )

    def send_time_insights(
        self, *, campaign_id: Optional[str] = None, days: Optional[int] = None, tz: Optional[str] = None
    ) -> Dict[str, Any]:
        """When your marketing mail gets opened, by day and hour, to choose a send time."""
        query = {"campaignId": campaign_id, "days": days, "tz": tz}
        return self._client.call("GET", "/v1/broadcasts/insights/send-time", query=query)

    def plan_usage(self) -> Dict[str, Any]:
        """Marketing plan, contact and monthly send usage."""
        return self._client.call("GET", "/v1/broadcasts/plan/usage")


# `recipients()` takes a search argument named `q`, which hides the path helper.
_q = q
