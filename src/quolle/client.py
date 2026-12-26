"""HTTP client for the Quolle API."""

from __future__ import annotations

import json as _json
import mimetypes
import urllib.error
import urllib.request
import uuid
from typing import Any, Dict, Mapping, Optional, Tuple, Union
from urllib.parse import urlencode

from .errors import QuolleError
from .resources.emails import Emails  # noqa: F401  (re-exported via self.emails)
from .resources.webhooks import Webhooks
from .resources.domains import Domains
from .resources.api_keys import ApiKeys
from .resources.contacts import Contacts
from .resources.segments import Segments
from .resources.topics import Topics
from .resources.purchases import Purchases
from .resources.offers import Offers
from .resources.suppressions import Suppressions
from .resources.blocklist import Blocklist
from .resources.campaigns import Campaigns
from .resources.automations import Automations
from .resources.templates import Templates
from .resources.request_logs import RequestLogs

DEFAULT_BASE_URL = "https://api.quolle.com"
DEFAULT_TIMEOUT = 30.0
__version__ = "1.7.0"



# 429s that retrying can't fix: the limit resets at a fixed time (midnight UTC,
# the next billing period), not in a few seconds. Raised at once so the caller
# can queue the send for later instead of blocking in a retry loop.
_NO_RETRY_CODES = frozenset({"daily_quota_exceeded", "warmup_limit_exceeded", "monthly_quota_exceeded"})
# A Retry-After longer than this is the API saying "not soon": raise instead of
# sleeping through it.
_MAX_RETRY_WAIT = 60.0

class Quolle:
    """The Quolle API client.

    Args:
        api_key: Your Quolle API key (starts with ``qle_``). Falls back to the
            ``QUOLLE_API_KEY`` environment variable if not provided.
        base_url: API base URL. Defaults to ``https://api.quolle.com``.
        timeout: Per-request timeout in seconds. Defaults to 30.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 3,
    ) -> None:
        import os

        key = api_key or os.environ.get("QUOLLE_API_KEY")
        if not key:
            raise ValueError(
                "A Quolle API key is required. Pass api_key= or set QUOLLE_API_KEY."
            )
        self.api_key = key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

        #: Email operations (send, send_batch, get, cancel, reschedule, attachments, share).
        self.emails = Emails(self)
        #: Webhook signature verification and endpoint management.
        self.webhooks = Webhooks(self)
        #: Sending domains (needs a full-access key).
        self.domains = Domains(self)
        #: API keys (needs a full-access key).
        self.api_keys = ApiKeys(self)
        #: Contacts, by id or address; lists are ``contacts.lists``.
        self.contacts = Contacts(self)
        #: Saved audience rules.
        self.segments = Segments(self)
        #: Kinds of mail a contact can opt out of one at a time.
        self.topics = Topics(self)
        self.purchases = Purchases(self)
        self.offers = Offers(self)
        #: Addresses Quolle won't mail.
        self.suppressions = Suppressions(self)
        #: Addresses and domains you never want to mail.
        self.blocklist = Blocklist(self)
        #: Marketing campaigns (the API's ``/v1/broadcasts``).
        self.campaigns = Campaigns(self)
        #: Automations: a trigger, then emails, waits and branches.
        self.automations = Automations(self)
        #: Email templates.
        self.templates = Templates(self)
        #: Every request made with your API keys in the last 30 days.
        self.request_logs = RequestLogs(self)

    # -- Internal request helper ------------------------------------------------

    def request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """A JSON request to any API path. Kept for code that calls it directly."""
        return self.call(method, path, json=body, headers=headers)

    def call(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        form: Optional[Mapping[str, Union[str, Tuple[str, bytes, str]]]] = None,
        query: Optional[Mapping[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        response: str = "json",
    ) -> Any:
        """Perform an authenticated request to any API path.

        ``json`` is sent as a JSON body; ``form`` as multipart/form-data, where a
        value is a string field or a ``(filename, bytes, content_type)`` file.
        ``query`` becomes the query string (``None`` values are left out).
        ``response="text"`` returns the raw body (e.g. CSV) instead of parsed JSON;
        ``response="bytes"`` returns it as ``bytes`` (e.g. a PDF).

        Transient failures (HTTP 429 and 5xx, plus network errors) are retried
        with exponential backoff, honoring the ``Retry-After`` header on 429.
        Quota 429s (``daily_quota_exceeded``, ``warmup_limit_exceeded``) and any
        ``Retry-After`` over 60 seconds are raised at once: they clear at a
        fixed time, so the caller should queue the send rather than wait.
        To avoid double-sending, a POST is only retried on a 5xx/network error
        when an ``Idempotency-Key`` is present; a 429 (rate limited, so the
        request was never processed) is always safe to retry.

        Raises:
            QuolleError: on a non-2xx response or transport failure after retries.
        """
        import time as _time

        params = {k: _query_value(v) for k, v in (query or {}).items() if v is not None}
        url = f"{self.base_url}{path}" + (f"?{urlencode(params)}" if params else "")

        if form is not None:
            data, content_type = _multipart(form)
        else:
            data = _json.dumps(json).encode("utf-8") if json is not None else None
            content_type = "application/json"

        req_headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": content_type,
            "Accept": (
                "text/csv, text/plain, */*" if response == "text"
                else "*/*" if response == "bytes"
                else "application/json"
            ),
            "User-Agent": f"quolle-python/{__version__}",
        }
        if headers:
            req_headers.update(headers)

        idempotent_method = method.upper() in ("GET", "DELETE")
        has_idem = any(k.lower() == "idempotency-key" for k in req_headers)

        def safe_to_retry(status: Optional[int], code: Optional[str] = None) -> bool:
            if status == 429:
                # Not processed, so safe — but a quota that resets tomorrow
                # (or at midnight UTC) can't be waited out in a retry loop.
                return code not in _NO_RETRY_CODES
            transient = status is None or 500 <= status <= 504
            return transient and (idempotent_method or has_idem)

        last_error: Optional[QuolleError] = None
        for attempt in range(self.max_retries + 1):
            req = urllib.request.Request(url, data=data, headers=req_headers, method=method.upper())
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw_bytes = resp.read()
                if response == "bytes":
                    return raw_bytes
                raw = raw_bytes.decode("utf-8")
                if response == "text":
                    return raw
                if not raw:
                    return {}
                try:
                    return _json.loads(raw)
                except ValueError:
                    # A 2xx that isn't JSON (a proxy page, a truncated body) is
                    # an error, not an empty success.
                    raise QuolleError(
                        "Unexpected non-JSON response from the Quolle API",
                        status_code=resp.status,
                        data={"body": raw[:500]},
                    ) from None
            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8") if exc.fp else ""
                payload: Dict[str, Any] = {}
                try:
                    payload = _json.loads(raw) if raw else {}
                except ValueError:
                    payload = {}
                message = payload.pop("error", None) or exc.reason or "Request failed"
                code = payload.pop("code", None)
                last_error = QuolleError(message, status_code=exc.code, data=payload, code=code)
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                wait = self._backoff(attempt, retry_after)
                if attempt < self.max_retries and safe_to_retry(exc.code, code) and wait <= _MAX_RETRY_WAIT:
                    _time.sleep(wait)
                    continue
                raise last_error from None
            # From Python 3.10 socket.timeout is TimeoutError, so a read
            # timeout is caught here too.
            except (urllib.error.URLError, TimeoutError) as exc:
                reason = getattr(exc, "reason", exc)
                last_error = QuolleError(f"Network error: {reason}")
                if attempt < self.max_retries and safe_to_retry(None):
                    _time.sleep(self._backoff(attempt, None))
                    continue
                raise last_error from None
        raise last_error or QuolleError("Request failed")

    def _backoff(self, attempt: int, retry_after: Optional[str]) -> float:
        """Seconds to wait before the next attempt: Retry-After if given, else
        exponential backoff (0.5, 1, 2, …) capped at 8s, with jitter."""
        import random
        if retry_after:
            try:
                return max(0.0, float(retry_after))
            except (TypeError, ValueError):
                pass
        return min(0.5 * (2 ** attempt), 8.0) + random.uniform(0, 0.25)


def _query_value(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def _multipart(form: Mapping[str, Union[str, Tuple[str, bytes, str]]]) -> Tuple[bytes, str]:
    """Encode ``form`` as multipart/form-data. Returns the body and its Content-Type."""
    boundary = f"quolle-{uuid.uuid4().hex}"
    out = bytearray()
    for name, value in form.items():
        out += f"--{boundary}\r\n".encode()
        if isinstance(value, tuple):
            filename, content, ctype = value
            ctype = ctype or mimetypes.guess_type(filename)[0] or "application/octet-stream"
            out += (
                f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n"
            ).encode()
            out += content
        else:
            out += f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
            out += str(value).encode("utf-8")
        out += b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={boundary}"
