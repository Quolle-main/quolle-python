"""Contacts, segments, topics, suppressions, blocklist, campaigns, automations,
templates and domain tracking: each method hits the right route with the right body."""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from quolle import Quolle, QuolleError  # noqa: E402

ANSWER = {
    "lists": [{"id": "l1", "contactCount": 3}], "segments": [], "topics": [], "broadcasts": [{"id": "b1"}],
    "runs": [{"id": "run1"}], "templates": [], "template": {"id": "tp1", "slug": "welcome"},
    "versions": [{"id": "v1"}], "version": {"id": "v1", "body": "<p/>"},
}


class _Resp:
    status = 200

    def __init__(self, payload):
        self._raw = json.dumps(payload).encode()

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def calls(monkeypatch):
    import urllib.request
    from urllib.parse import urlsplit

    seen = []

    def fake_urlopen(req, timeout=None):
        u = urlsplit(req.full_url)
        seen.append({
            "line": f"{req.get_method()} {u.path}" + (f"?{u.query}" if u.query else ""),
            "body": json.loads(req.data.decode()) if req.data else None,
            "headers": {k.lower(): v for k, v in req.header_items()},
        })
        return _Resp(ANSWER)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return seen


def client():
    return Quolle(api_key="qle_test", max_retries=0)


def lines(calls):
    return [c["line"] for c in calls]


def test_contacts_and_lists(calls):
    q = client()
    assert q.contacts.lists.list()[0]["contactCount"] == 3
    q.contacts.lists.create("Newsletter")
    q.contacts.lists.update("l1", double_opt_in=True, double_opt_in_redirect=None)
    q.contacts.lists.signup_form("l1")
    q.contacts.lists.set_signup_form("l1", enabled=True, origins=["https://acme.com"])
    q.contacts.lists.remove("l1")
    q.contacts.list("l1", page=2, limit=50)
    q.contacts.create("l1", "a@acme.com", first_name="Ada", metadata={"plan": "pro"})
    q.contacts.remove("l1", "c1")
    q.contacts.resend_confirmation("l1", "c1")
    assert lines(calls) == [
        "GET /v1/contacts/lists",
        "POST /v1/contacts/lists",
        "PATCH /v1/contacts/lists/l1",
        "GET /v1/contacts/lists/l1/signup-form",
        "PUT /v1/contacts/lists/l1/signup-form",
        "DELETE /v1/contacts/lists/l1",
        "GET /v1/contacts/l1?page=2&limit=50",
        "POST /v1/contacts/l1",
        "DELETE /v1/contacts/l1/c1",
        "POST /v1/contacts/l1/c1/resend-confirmation",
    ]
    assert calls[1]["body"] == {"name": "Newsletter"}
    # An explicit None is sent as null ("clear it"); arguments not passed are left out.
    assert calls[2]["body"] == {"doubleOptIn": True, "doubleOptInRedirect": None}
    assert calls[4]["body"] == {"enabled": True, "origins": ["https://acme.com"]}
    assert calls[7]["body"] == {"email": "a@acme.com", "firstName": "Ada", "metadata": {"plan": "pro"}}


def test_segments_topics_suppressions_blocklist(calls):
    q = client()
    rule = {"all": [{"field": "metadata.plan", "op": "eq", "value": "pro"}]}
    q.segments.list()
    q.segments.create("Pro", rule)
    q.segments.update("s1", "Pro users", rule)
    q.segments.fields()
    q.segments.preview(rule)
    q.segments.contacts("s1", limit=10)
    q.segments.remove("s1")
    q.topics.list(include_archived=True)
    q.topics.create("Offers")
    q.topics.update("t1", archived=True)
    q.topics.opt_outs("t1")
    q.topics.remove("t1")
    q.suppressions.list(reason="bounce", limit=20)
    q.suppressions.create("x@acme.com")
    q.suppressions.remove("x+tag@acme.com")
    q.blocklist.list()
    q.blocklist.create("spamtrap.example")
    q.blocklist.remove("b1")
    assert lines(calls) == [
        "GET /v1/segments",
        "POST /v1/segments",
        "PUT /v1/segments/s1",
        "GET /v1/segments/fields",
        "POST /v1/segments/preview",
        "GET /v1/segments/s1/contacts?limit=10",
        "DELETE /v1/segments/s1",
        "GET /v1/topics?includeArchived=true",
        "POST /v1/topics",
        "PATCH /v1/topics/t1",
        "GET /v1/topics/t1/opt-outs",
        "DELETE /v1/topics/t1",
        "GET /v1/suppressions?reason=bounce&limit=20",
        "POST /v1/suppressions",
        "DELETE /v1/suppressions/x%2Btag%40acme.com",
        "GET /v1/blocklist",
        "POST /v1/blocklist",
        "DELETE /v1/blocklist/b1",
    ]
    assert calls[1]["body"] == {"name": "Pro", "rule": rule}
    assert calls[4]["body"] == {"rule": rule}
    assert calls[9]["body"] == {"archived": True}
    assert calls[16]["body"] == {"pattern": "spamtrap.example"}


def test_campaigns(calls):
    q = client()
    msg = dict(list_id="l1", from_="Acme <news@mail.acme.com>", subject="Hi", html="<p>Hi</p>")
    assert q.campaigns.list()[0]["id"] == "b1"
    q.campaigns.create(**msg, segment_id="s1", scheduled_at="2027-01-05T09:00:00Z", idempotency_key="launch-1")
    q.campaigns.get("b1")
    q.campaigns.cancel("b1")
    q.campaigns.preflight(**msg)
    q.campaigns.preview("l1", topic_id=None)
    q.campaigns.test("me@acme.com", **msg)
    q.campaigns.recipients("b1", filter="not_opened", q="ada", limit=200)
    q.campaigns.recipient("b1", "r1")
    q.campaigns.send_time_insights(days=30, tz="Africa/Lagos")
    q.campaigns.plan_usage()
    assert lines(calls) == [
        "GET /v1/broadcasts",
        "POST /v1/broadcasts",
        "GET /v1/broadcasts/b1",
        "POST /v1/broadcasts/b1/cancel",
        "POST /v1/broadcasts/preflight",
        "POST /v1/broadcasts/preview",
        "POST /v1/broadcasts/test",
        "GET /v1/broadcasts/b1/recipients?filter=not_opened&q=ada&limit=200",
        "GET /v1/broadcasts/b1/recipients/r1",
        "GET /v1/broadcasts/insights/send-time?days=30&tz=Africa%2FLagos",
        "GET /v1/broadcasts/plan/usage",
    ]
    assert calls[1]["body"] == {
        "listId": "l1", "from": "Acme <news@mail.acme.com>", "subject": "Hi", "html": "<p>Hi</p>",
        "segmentId": "s1", "scheduledAt": "2027-01-05T09:00:00Z",
    }
    assert calls[1]["headers"]["idempotency-key"] == "launch-1"
    assert "idempotency-key" not in calls[4]["headers"]
    assert calls[5]["body"] == {"listId": "l1", "topicId": None}
    assert calls[6]["body"]["to"] == "me@acme.com"


def test_automations(calls):
    q = client()
    steps = [
        {"key": "t", "type": "trigger", "config": {"on": "list", "listId": "l1"}},
        {"key": "e", "type": "send_email", "config": {"template": "welcome", "from": "a@mail.acme.com"}},
    ]
    connections = [{"from": "t", "to": "e"}]
    q.automations.list()
    q.automations.create("Welcome", steps, connections)
    q.automations.get("a1")
    q.automations.update("a1", name="Welcome v2", topic_id=None)
    q.automations.enable("a1")
    q.automations.disable("a1")
    q.automations.duplicate("a1")
    assert q.automations.runs("a1", status="running")[0]["id"] == "run1"
    q.automations.stats("a1")
    q.automations.test("a1", email="me@acme.com", send_to_me=True)
    q.automations.cancel_run("run1")
    q.automations.archive("a1")
    assert lines(calls) == [
        "GET /v1/automations",
        "POST /v1/automations",
        "GET /v1/automations/a1",
        "PATCH /v1/automations/a1",
        "POST /v1/automations/a1/enable",
        "POST /v1/automations/a1/disable",
        "POST /v1/automations/a1/duplicate",
        "GET /v1/automations/a1/runs?status=running",
        "GET /v1/automations/a1/stats",
        "POST /v1/automations/a1/test",
        "POST /v1/automations/runs/run1/cancel",
        "POST /v1/automations/a1/archive",
    ]
    assert calls[1]["body"] == {"name": "Welcome", "steps": steps, "connections": connections}
    assert calls[3]["body"] == {"name": "Welcome v2", "topicId": None}
    assert calls[9]["body"] == {"email": "me@acme.com", "sendToMe": True}


def test_templates(calls):
    q = client()
    q.templates.list()
    assert q.templates.create("welcome", "Welcome", "Hi {{name}}", "<p>Hi</p>")["slug"] == "welcome"
    assert q.templates.get("tp1")["id"] == "tp1"
    q.templates.update("tp1", text_body=None, layout=None)
    assert q.templates.versions("tp1")[0]["id"] == "v1"
    assert q.templates.version("tp1", "v1")["body"] == "<p/>"
    q.templates.stats("tp1", from_="2026-12-01")
    q.templates.timeseries("tp1")
    q.templates.remove("tp1")
    assert lines(calls) == [
        "GET /v1/templates",
        "POST /v1/templates",
        "GET /v1/templates/tp1",
        "PUT /v1/templates/tp1",
        "GET /v1/templates/tp1/versions",
        "GET /v1/templates/tp1/versions/v1",
        "GET /v1/templates/tp1/stats?from=2026-12-01",
        "GET /v1/templates/tp1/stats/timeseries",
        "DELETE /v1/templates/tp1",
    ]
    assert calls[1]["body"] == {"slug": "welcome", "name": "Welcome", "subject": "Hi {{name}}", "body": "<p>Hi</p>"}
    assert calls[3]["body"] == {"textBody": None, "layout": None}


def test_domain_tracking(calls):
    q = client()
    q.domains.status("d1")
    q.domains.set_tracking("d1", False)
    q.domains.set_tracking_domain("d1", "links.acme.com")
    q.domains.verify_tracking_domain("d1")
    q.domains.remove_tracking_domain("d1")
    q.domains.share_records("d1", "it@acme.com")
    assert lines(calls) == [
        "GET /v1/domains/d1/status",
        "PATCH /v1/domains/d1/tracking",
        "PUT /v1/domains/d1/tracking-domain",
        "POST /v1/domains/d1/tracking-domain/verify",
        "DELETE /v1/domains/d1/tracking-domain",
        "POST /v1/domains/d1/share-records",
    ]
    assert calls[1]["body"] == {"enabled": False}
    assert calls[2]["body"] == {"trackingDomain": "links.acme.com"}
    assert calls[5]["body"] == {"email": "it@acme.com"}


# ── On the wire: a real HTTP server ───────────────────────────────────────────

@pytest.fixture
def server():
    """A local server; set ``server.reply = (status, content_type, body)``."""
    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def _answer(self):
            length = int(self.headers.get("Content-Length") or 0)
            seen.update(method=self.command, path=self.path, type=self.headers.get("Content-Type"),
                        auth=self.headers.get("Authorization"), accept=self.headers.get("Accept"),
                        body=self.rfile.read(length))
            status, ctype, payload = srv.reply
            data = payload if isinstance(payload, bytes) else payload.encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = _answer

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    srv.seen = seen
    srv.reply = (200, "application/json", "{}")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    srv.client = Quolle(api_key="qle_test", base_url=f"http://127.0.0.1:{srv.server_port}", max_retries=0)
    yield srv
    srv.shutdown()


def test_import_csv_sends_multipart(server, tmp_path):
    csv = "email,first_name\na@acme.com,Ada\nb@acme.com,Bo\n"
    path = tmp_path / "customers.csv"
    path.write_text(csv)
    server.reply = (200, "application/json", json.dumps({"imported": 2, "message": "Imported 2 contacts"}))

    assert server.client.contacts.import_csv("l1", path, consent="customers", typos="fix")["imported"] == 2

    seen = server.seen
    assert (seen["method"], seen["path"], seen["auth"]) == ("POST", "/v1/contacts/l1/import", "Bearer qle_test")
    assert seen["type"].startswith("multipart/form-data; boundary=")
    sent = seen["body"].decode()
    assert f'name="file"; filename="customers.csv"\r\nContent-Type: text/csv\r\n\r\n{csv}\r\n' in sent
    assert 'name="consent"\r\n\r\ncustomers\r\n' in sent
    assert 'name="typos"\r\n\r\nfix\r\n' in sent

    # The form a standard parser sees: the same file and fields.
    from email.parser import BytesParser
    from email.policy import default
    msg = BytesParser(policy=default).parsebytes(f"Content-Type: {seen['type']}\r\n\r\n".encode() + seen["body"])
    parts = {p.get_param("name", header="content-disposition"): p for p in msg.iter_parts()}
    assert parts["file"].get_content() == csv
    assert parts["consent"].get_content().strip() == "customers"


def test_import_csv_accepts_bytes_and_surfaces_consent_required(server):
    server.reply = (400, "application/json", json.dumps({"code": "consent_required", "error": "Tell us how they agreed"}))
    with pytest.raises(QuolleError) as err:
        server.client.contacts.import_csv("l1", b"email\na@acme.com\n", consent="customers")
    assert (err.value.code, err.value.status_code) == ("consent_required", 400)
    assert b'filename="contacts.csv"' in server.seen["body"]


def test_export_recipients_returns_csv_text(server):
    server.reply = (200, "text/csv; charset=utf-8", "email,status\na@acme.com,delivered\n")
    assert server.client.campaigns.export_recipients("b1", filter="not_opened") == "email,status\na@acme.com,delivered\n"
    assert server.seen["path"] == "/v1/broadcasts/b1/recipients/export?filter=not_opened"


def test_export_error_is_still_a_quolle_error(server):
    server.reply = (404, "application/json", json.dumps({"code": "not_found", "error": "Campaign not found"}))
    with pytest.raises(QuolleError) as err:
        server.client.campaigns.export_recipients("nope")
    assert err.value.code == "not_found"


# ── Held campaigns, links, the report and templates ──────────────────────────

def test_resume_links_and_from_template_routes(calls):
    q = client()
    q.campaigns.resume("b1")
    q.campaigns.links("b1")
    q.campaigns.from_template("tpl 1")
    q.campaigns.create("l1", "news@mail.acme.com", "Hi", "<p>Hi</p>", template_id="tpl_1")
    assert [c["line"] for c in calls] == [
        "POST /v1/broadcasts/b1/resume",
        "GET /v1/broadcasts/b1/links",
        "GET /v1/broadcasts/from-template/tpl%201",
        "POST /v1/broadcasts",
    ]
    assert calls[3]["body"]["templateId"] == "tpl_1"


def test_report_returns_the_file_bytes_untouched(server):
    pdf = b"%PDF-1.7\n\x00\xff\x10 binary"
    server.reply = (200, "application/pdf", pdf)
    assert server.client.campaigns.report("b1", format="xlsx", tz="Europe/London") == pdf
    assert server.seen["path"] == "/v1/broadcasts/b1/report?format=xlsx&tz=Europe%2FLondon"
    assert server.seen["accept"] == "*/*"


def test_a_refused_resume_says_why(server):
    server.reply = (402, "application/json", json.dumps({"code": "subscription_past_due", "error": "Pay first"}))
    with pytest.raises(QuolleError) as err:
        server.client.campaigns.resume("b1")
    assert (err.value.code, err.value.status_code) == ("subscription_past_due", 402)
