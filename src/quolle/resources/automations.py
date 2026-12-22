"""Automations. Needs a full-access API key."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Literal, Optional

from ._util import UNSET, body, nullable, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle

#: The step types the API accepts.
StepType = Literal[
    "trigger",
    "delay",
    "send_email",
    "condition",
    "wait_for_event",
    "contact_update",
    "contact_delete",
    "add_to_topic",
    "add_to_list",
    "webhook",
]


class Automations:
    """Automations (``client.automations``): a trigger, then emails, waits and branches.

    ``steps`` is a list of ``{"key", "type", "config"}`` dicts and
    ``connections`` a list of ``{"from", "to"}`` (plus ``"type"`` for a
    condition's branch). Common configs:

    - ``trigger``: ``{"on": "event", "eventName": …}``, ``{"on": "list", "listId": …}``
      or ``{"on": "date", "dateField": …, "offsetDays": …}``
    - ``send_email``: ``{"template": "<slug>", "from": "Acme <hello@…>"}``
    - ``delay``: ``{"duration": "2d"}``
    - ``wait_for_event``: ``{"eventName": …}``
    """

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> Dict[str, Any]:
        """``automations`` that aren't archived, with run counts, and ``enrolledContacts``."""
        return self._client.call("GET", "/v1/automations")

    def create(
        self,
        name: str,
        steps: List[Dict[str, Any]],
        connections: List[Dict[str, Any]],
        *,
        topic_id: Any = UNSET,
        layout: Optional[Dict[str, Dict[str, float]]] = None,
    ) -> Dict[str, Any]:
        """Create an automation. It starts as a draft: :meth:`enable` turns it on."""
        payload = {
            **body(name=name, steps=list(steps), connections=list(connections), layout=layout),
            **nullable(topicId=topic_id),
        }
        return self._client.call("POST", "/v1/automations", json=payload)

    def get(self, automation_id: str) -> Dict[str, Any]:
        """An automation and its graph."""
        return self._client.call("GET", f"/v1/automations/{q(automation_id)}")

    def update(
        self,
        automation_id: str,
        *,
        name: Optional[str] = None,
        steps: Optional[List[Dict[str, Any]]] = None,
        connections: Optional[List[Dict[str, Any]]] = None,
        topic_id: Any = UNSET,
        layout: Optional[Dict[str, Dict[str, float]]] = None,
    ) -> Dict[str, Any]:
        """Change an automation. Runs in progress finish on the version they started on."""
        payload = {
            **body(name=name, steps=steps, connections=connections, layout=layout),
            **nullable(topicId=topic_id),
        }
        return self._client.call("PATCH", f"/v1/automations/{q(automation_id)}", json=payload)

    def enable(self, automation_id: str) -> Dict[str, Any]:
        """Turn an automation on. For one that starts on an event, ``event`` is the name to send."""
        return self._client.call("POST", f"/v1/automations/{q(automation_id)}/enable")

    def disable(self, automation_id: str) -> Dict[str, Any]:
        """Turn an automation off. Runs already in progress finish."""
        return self._client.call("POST", f"/v1/automations/{q(automation_id)}/disable")

    def archive(self, automation_id: str) -> Dict[str, Any]:
        """Archive an automation and cancel its live runs."""
        return self._client.call("POST", f"/v1/automations/{q(automation_id)}/archive")

    def duplicate(self, automation_id: str) -> Dict[str, Any]:
        """Copy an automation, as a new draft."""
        return self._client.call("POST", f"/v1/automations/{q(automation_id)}/duplicate")

    def runs(self, automation_id: str, *, status: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Runs and where each one is (default 50, at most 200)."""
        query = {"status": status, "limit": limit}
        return self._client.call("GET", f"/v1/automations/{q(automation_id)}/runs", query=query).get("runs", [])

    def stats(self, automation_id: str) -> Dict[str, Any]:
        """Results per step: how many reached it, and opens and clicks for emails."""
        return self._client.call("GET", f"/v1/automations/{q(automation_id)}/stats")

    def test(
        self,
        automation_id: str,
        *,
        email: Optional[str] = None,
        contact_id: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
        events: Optional[List[str]] = None,
        send_to_me: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Run an automation for one contact (by ``email`` or ``contact_id``), optionally sending to yourself."""
        data = body(email=email, contactId=contact_id, payload=payload, events=events, sendToMe=send_to_me)
        return self._client.call("POST", f"/v1/automations/{q(automation_id)}/test", json=data)

    def cancel_run(self, run_id: str) -> Dict[str, Any]:
        """Stop one contact's run."""
        return self._client.call("POST", f"/v1/automations/runs/{q(run_id)}/cancel")
