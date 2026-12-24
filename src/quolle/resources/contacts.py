"""Contact lists and the contacts on them. Needs a full-access API key."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Dict, List, Literal, Optional, Sequence, Union

from ._util import UNSET, body, nullable, q

if TYPE_CHECKING:  # pragma: no cover
    from ..client import Quolle

#: How the people in an import agreed to hear from you.
Consent = Literal["signup_form", "customers", "event", "other_opt_in"]


class ContactLists:
    """Contact lists (``client.contacts.lists``)."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> List[Dict[str, Any]]:
        """Every list, with its ``contactCount``."""
        return self._client.call("GET", "/v1/contacts/lists").get("lists", [])

    def create(self, name: str) -> Dict[str, Any]:
        return self._client.call("POST", "/v1/contacts/lists", json={"name": name})

    def update(
        self,
        list_id: str,
        *,
        name: Optional[str] = None,
        double_opt_in: Optional[bool] = None,
        double_opt_in_from: Any = UNSET,
        double_opt_in_redirect: Any = UNSET,
    ) -> Dict[str, Any]:
        """Rename a list, or turn double opt-in on or off.

        With double opt-in, new contacts get a confirmation email (sent from
        ``double_opt_in_from``) and stay ``pending`` until they click it.
        """
        payload = {
            **body(name=name, doubleOptIn=double_opt_in),
            **nullable(doubleOptInFrom=double_opt_in_from, doubleOptInRedirect=double_opt_in_redirect),
        }
        return self._client.call("PATCH", f"/v1/contacts/lists/{q(list_id)}", json=payload)

    def remove(self, list_id: str) -> Dict[str, Any]:
        """Delete a list. Its contacts stay on the account."""
        return self._client.call("DELETE", f"/v1/contacts/lists/{q(list_id)}")

    def signup_form(self, list_id: str) -> Dict[str, Any]:
        """The list's website sign-up form: whether it's on, its ``endpoint``, and ``embedHtml``."""
        return self._client.call("GET", f"/v1/contacts/lists/{q(list_id)}/signup-form")

    def set_signup_form(
        self,
        list_id: str,
        *,
        enabled: bool,
        origins: Optional[List[str]] = None,
        redirect_url: Any = UNSET,
        rotate: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """Turn the sign-up form on or off, limit which sites may post to it, or ``rotate`` its key."""
        payload = {
            **body(enabled=enabled, origins=list(origins) if origins is not None else None, rotate=rotate),
            **nullable(redirectUrl=redirect_url),
        }
        return self._client.call("PUT", f"/v1/contacts/lists/{q(list_id)}/signup-form", json=payload)


class ContactProperties:
    """Typed contact fields (``client.contacts.properties``). A declared field's
    values must match its type on writes through the contacts API."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(self) -> List[Dict[str, Any]]:
        return self._client.call("GET", "/v1/contacts/properties").get("properties", [])

    def create(
        self, key: str, type: Literal["string", "number", "boolean", "date"], *, description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Declare a field. Its key and type are fixed once declared."""
        payload = body(key=key, type=type, description=description)
        return self._client.call("POST", "/v1/contacts/properties", json=payload).get("property", {})

    def update(self, property_id: str, *, description: Optional[str]) -> Dict[str, Any]:
        """Change a field's description (the only part that changes)."""
        return self._client.call(
            "PATCH", f"/v1/contacts/properties/{q(property_id)}", json={"description": description}
        ).get("property", {})

    def remove(self, property_id: str) -> Dict[str, Any]:
        """Remove a declaration. Contacts keep their values, now free-form."""
        return self._client.call("DELETE", f"/v1/contacts/properties/{q(property_id)}")


class ContactImports:
    """Each CSV import and what came of it (``client.contacts.imports``)."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client

    def list(
        self, *, limit: Optional[int] = None, after: Optional[str] = None, before: Optional[str] = None
    ) -> Dict[str, Any]:
        """``{"imports", "has_more"}``, newest first (50 by default, up to 100)."""
        return self._client.call("GET", "/v1/contacts/imports", query={"limit": limit, "after": after, "before": before})

    def get(self, import_id: str) -> Dict[str, Any]:
        """One import, with its full ``summary``."""
        return self._client.call("GET", f"/v1/contacts/imports/{q(import_id)}").get("import", {})


class Contacts:
    """Contacts (``client.contacts``). A contact belongs to the account, once per
    address; lists group them. Lists are ``client.contacts.lists``, typed fields
    ``client.contacts.properties`` and CSV import history ``client.contacts.imports``.
    Where a method takes ``ref``, pass the contact's id or its email address."""

    def __init__(self, client: "Quolle") -> None:
        self._client = client
        self.lists = ContactLists(client)
        self.properties = ContactProperties(client)
        self.imports = ContactImports(client)

    def list(
        self,
        list_id: str,
        *,
        page: Optional[int] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        before: Optional[str] = None,
    ) -> Dict[str, Any]:
        """One page of a list's contacts, newest first: ``contacts`` and ``pagination``
        (or ``has_more`` when paging with ``after``/``before``). Default 100 a page,
        at most 500."""
        query = {"page": page, "limit": limit, "after": after, "before": before}
        return self._client.call("GET", f"/v1/contacts/{q(list_id)}", query=query)

    def list_all(
        self,
        *,
        email: Optional[str] = None,
        list_id: Optional[str] = None,
        unsubscribed: Optional[bool] = None,
        limit: Optional[int] = None,
        after: Optional[str] = None,
        before: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Every contact in the account: ``{"contacts", "has_more"}``, newest first
        (100 by default, up to 500). ``email`` matches part of an address."""
        query = {"email": email, "listId": list_id, "unsubscribed": unsubscribed, "limit": limit, "after": after, "before": before}
        return self._client.call("GET", "/v1/contacts", query=query)

    def retrieve(self, ref: str) -> Dict[str, Any]:
        """One contact by id or address, with its ``lists`` and ``optedOutOfTopics``."""
        return self._client.call("GET", f"/v1/contacts/{q(ref)}").get("contact", {})

    def add(
        self,
        email: str,
        *,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        phone: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        list_ids: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        """Create a contact on no list, or on several (``list_ids``, up to 20)."""
        payload = body(
            email=email, firstName=first_name, lastName=last_name, phone=phone, metadata=metadata,
            listIds=list(list_ids) if list_ids is not None else None,
        )
        return self._client.call("POST", "/v1/contacts", json=payload)

    def update(
        self,
        ref: str,
        *,
        first_name: Any = UNSET,
        last_name: Any = UNSET,
        phone: Any = UNSET,
        metadata: Optional[Dict[str, Any]] = None,
        unsubscribed: Optional[Literal[True]] = None,
    ) -> Dict[str, Any]:
        """Change a contact. ``metadata`` is merged (a ``None`` value removes that key);
        ``unsubscribed`` can only be set to ``True``. ``None`` for a name or phone clears it."""
        payload = {
            **nullable(firstName=first_name, lastName=last_name, phone=phone),
            **body(metadata=metadata, unsubscribed=unsubscribed),
        }
        return self._client.call("PATCH", f"/v1/contacts/{q(ref)}", json=payload).get("contact", {})

    def delete(self, ref: str) -> Dict[str, Any]:
        """Delete a contact from the account (off every list). Its suppression record stays."""
        return self._client.call("DELETE", f"/v1/contacts/{q(ref)}")

    def add_to_list(self, ref: str, list_id: str) -> Dict[str, Any]:
        """Put a contact on a list: ``{"contactId", "listId", "added"}``."""
        return self._client.call("POST", f"/v1/contacts/{q(ref)}/lists/{q(list_id)}")

    def remove_from_list(self, ref: str, list_id: str) -> Dict[str, Any]:
        """Take a contact off a list. It stays in the account."""
        return self._client.call("DELETE", f"/v1/contacts/{q(ref)}/lists/{q(list_id)}")

    def segments(self, ref: str) -> List[Dict[str, Any]]:
        """The saved segments the contact matches now."""
        return self._client.call("GET", f"/v1/contacts/{q(ref)}/segments").get("segments", [])

    def create(
        self,
        list_id: str,
        email: str,
        *,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Add a contact to a list. ``metadata`` holds custom fields, usable in
        segments and merge tags.

        Returns the contact when the call added it (new, or an existing contact
        joining this list). An address already on this list is left as it is
        and comes back as ``{"duplicate": True, "contact": {...}}``. A likely
        mistyped address (gamil.com) is still added, with a ``warning`` dict:
        ``code``, ``message``, ``suggestion``, ``confidence``.
        """
        payload = body(email=email, firstName=first_name, lastName=last_name, metadata=metadata)
        return self._client.call("POST", f"/v1/contacts/{q(list_id)}", json=payload)

    def remove(self, list_id: str, contact_id: str) -> Dict[str, Any]:
        """Remove a contact from a list."""
        return self._client.call("DELETE", f"/v1/contacts/{q(list_id)}/{q(contact_id)}")

    def resend_confirmation(self, list_id: str, contact_id: str) -> Dict[str, Any]:
        """Send a pending contact's double opt-in confirmation again."""
        return self._client.call("POST", f"/v1/contacts/{q(list_id)}/{q(contact_id)}/resend-confirmation")

    def import_csv(
        self,
        list_id: str,
        file: Union[str, bytes, "os.PathLike[str]"],
        *,
        consent: Consent,
        typos: Optional[Literal["skip", "fix", "keep"]] = None,
        filename: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Import a CSV (with an ``email`` column) into a list.

        ``file`` is a path, or the CSV's contents as bytes. ``consent`` says how
        these people agreed to hear from you, and is required: bought, rented
        or scraped lists can't be imported. Known misspelled domains
        (``gamil.com``) are skipped unless ``typos`` is ``"fix"`` or ``"keep"``.
        Extra columns become custom fields.

            quolle.contacts.import_csv(list_id, "customers.csv", consent="customers")
        """
        if isinstance(file, bytes):
            content, name = file, filename or "contacts.csv"
        else:
            with open(file, "rb") as fh:
                content = fh.read()
            name = filename or os.path.basename(os.fspath(file))
        form: Dict[str, Any] = {"file": (name, content, "text/csv"), "consent": consent}
        if typos is not None:
            form["typos"] = typos
        return self._client.call("POST", f"/v1/contacts/{q(list_id)}/import", form=form)
