# Quolle Python SDK

Official Python client for the [Quolle](https://quolle.com) email API.

## Install

```bash
pip install quolle
```

Requires Python 3.10+ (the oldest version still receiving security fixes). No third-party dependencies.

## Quick start

```python
from quolle import Quolle

quolle = Quolle(api_key="qle_...")  # or set QUOLLE_API_KEY

result = quolle.emails.send(
    from_="hello@mail.yourdomain.com",
    to="customer@example.com",
    subject="Welcome!",
    html="<h1>Thanks for signing up</h1>",
)
print("Queued:", result["id"])
```

> `from` is a reserved word in Python, so the SDK uses `from_`. Every other
> field matches the API.

## Sending

### Multiple recipients

```python
quolle.emails.send(
    from_="hello@mail.yourdomain.com",
    to=["a@example.com", "b@example.com"],
    subject="Announcement",
    html="<p>Hello everyone</p>",
)
```

### Copies, reply-to and headers

```python
quolle.emails.send(
    from_="hello@mail.yourdomain.com",
    to="ada@example.com",
    cc="accounts@example.com",                    # to + cc + bcc: at most 50 addresses
    bcc=["audit@yourdomain.com"],
    reply_to=["support@yourdomain.com", "ada.manager@yourdomain.com"],  # up to 10
    headers={"X-Entity-Ref-ID": "order-1042"},    # up to 12 of your own headers
    topic_id="topic_product_news",                # skipped if the contact opted out of it
    subject="Your order",
    html="<p>…</p>",
)
```

`cc` and `bcc` aren't accepted by `send_batch`.

### Templates

```python
quolle.emails.send(
    from_="hello@mail.yourdomain.com",
    to="customer@example.com",
    template="welcome-email",
    variables={"firstName": "Amaka", "planName": "Starter"},
)
```

### Scheduled send

```python
quolle.emails.send(
    from_="hello@mail.yourdomain.com",
    to="customer@example.com",
    subject="Your weekly digest",
    html="<p>Here's what happened this week.</p>",
    scheduled_at="2026-12-25T09:00:00.000Z",
)
```

### Idempotency

Pass an `idempotency_key` so retries never send twice:

```python
quolle.emails.send(
    from_="billing@mail.yourdomain.com",
    to="customer@example.com",
    subject="Invoice #1234",
    html="<p>Your invoice is attached.</p>",
    idempotency_key="order_invoice_12345",
)
```

### Batch

Up to 100 emails in one all-or-nothing request:

```python
result = quolle.emails.send_batch([
    {"from": "hello@mail.yourdomain.com", "to": "a@example.com",
     "subject": "Hi Alice", "html": "<p>Hi Alice</p>"},
    {"from": "hello@mail.yourdomain.com", "to": "b@example.com",
     "subject": "Hi Bob", "html": "<p>Hi Bob</p>"},
])
print(f"Queued {result['queued']}: {result['ids']}")
```

### Attachments

Attach files with `attachments` — a list of dicts (`filename`, base64 `content`,
optional `contentType`). Use `quolle.attachment()` to read and encode a file for you.
Up to 20 files, 10 MB total.

```python
from quolle import Quolle, attachment

quolle.emails.send(
    from_="billing@mail.yourdomain.com",
    to="customer@example.com",
    subject="Your invoice",
    html="<p>Invoice attached.</p>",
    attachments=[attachment("invoice.pdf")],
)
```

## Retrieve & cancel

```python
email = quolle.emails.get("a1b2c3d4-...")
print(email["status"])       # queued | sending | sent | delivered | bounced | failed
print(email["opensCount"])

quolle.emails.cancel("a1b2c3d4-...")  # only works while status == "scheduled"
quolle.emails.reschedule("a1b2c3d4-...", "2027-01-05T09:00:00Z")  # move it instead

files = quolle.emails.attachments("a1b2c3d4-...")                # names, types and sizes it carried
link = quolle.emails.share("a1b2c3d4-...", expires_in_hours=24)  # link["url"]: a view-only page
```

## Error handling

```python
from quolle import Quolle, QuolleError

try:
    quolle.emails.send(from_="hello@mail.yourdomain.com",
                       to="customer@example.com",
                       subject="Welcome!", html="<h1>Welcome</h1>")
except QuolleError as err:
    print(err.status_code)  # e.g. 402
    print(err.code)         # e.g. "monthly_quota_exceeded" — branch on this
    print(err.message)      # e.g. "Monthly limit reached"
    print(err.data)         # extra fields, e.g. {"limit": 3000}
```

## Testing your integration

Send to a reserved test address to simulate any outcome without touching your
sending reputation:

- `delivered@test.quolle.com`
- `bounced@test.quolle.com`
- `complained@test.quolle.com`
- `suppressed@test.quolle.com`

## Verifying webhooks

Confirm an incoming webhook really came from Quolle. Pass the **raw** request body, the `Quolle-Signature` header, and your webhook signing secret (`whsec_…`, shown once when you created the webhook):

```python
from quolle import Quolle, QuolleError

quolle = Quolle(api_key="qle_...")

# In your webhook route (raw body — do not re-serialize):
try:
    event = quolle.webhooks.verify(
        raw_body,                          # bytes or str
        request.headers["Quolle-Signature"],
        "whsec_your_signing_secret",
    )
    print(event["event"])  # e.g. "email.delivered"
except QuolleError:
    ...  # reject the request (400)
```

Verification checks the HMAC-SHA256 signature and rejects timestamps outside a 5-minute window (replay protection).

## Domains, API keys and webhooks

These need a **full-access** API key. A sending-only key gets `403` with code `restricted_api_key`, so a key you ship in an app can't create keys or change your domains.

```python
# Domains
created = quolle.domains.create("mail.example.com")   # created["dnsRecords"] to publish
quolle.domains.verify(created["domain"]["id"])         # check DNS now
for d in quolle.domains.list():
    print(d["domain"], d["status"])
quolle.domains.records(created["domain"]["id"], check=True)   # each record's DNS status, and what was found

# API keys
new = quolle.api_keys.create("web app", scope="sending", domains=["mail.example.com"])
print(new["key"])                                      # shown once
quolle.api_keys.rename(new["id"], "web app (old)")
quolle.api_keys.remove(new["id"])

# Every request made with your keys in the last 30 days
page = quolle.request_logs.list(status="4xx", limit=50)       # page["data"], page["has_more"]
older = quolle.request_logs.list(after=page["data"][-1]["id"])

# Webhook endpoints
hook = quolle.webhooks.create("https://example.com/hooks/quolle", ["email.delivered", "email.bounced"])
# hook["secret"] (whsec_…) is shown once; store it for quolle.webhooks.verify(...)
quolle.webhooks.test(hook["id"])
for d in quolle.webhooks.deliveries(hook["id"], status="failed"):
    quolle.webhooks.redeliver(hook["id"], d["id"])
new_secret = quolle.webhooks.rotate_secret(hook["id"])["secret"]

# Tracking
quolle.domains.set_tracking(created["domain"]["id"], True)
quolle.domains.set_tracking_domain(created["domain"]["id"], "links.example.com")   # then verify_tracking_domain()
```

## Contacts and lists

Everything from here on also needs a full-access key. Arguments are snake_case; results are the API's JSON as dicts, so their keys are camelCase.

```python
lst = quolle.contacts.lists.create("Newsletter")
quolle.contacts.lists.update(lst["id"], double_opt_in=True, double_opt_in_from="Acme <hello@mail.example.com>")

quolle.contacts.create(lst["id"], "ada@example.com", first_name="Ada", metadata={"plan": "pro"})
page = quolle.contacts.list(lst["id"], page=1, limit=100)      # page["contacts"], page["pagination"]

# Import a CSV. `consent` says how these people agreed to hear from you, and is
# required: bought, rented or scraped lists can't be imported. Extra columns
# become custom fields.
result = quolle.contacts.import_csv(
    lst["id"],
    "customers.csv",            # a path, or the file's contents as bytes
    consent="customers",        # signup_form | customers | event | other_opt_in
    typos="fix",                # gamil.com -> gmail.com (default: skip them)
)
print(result["message"])

# A sign-up form for your website
form = quolle.contacts.lists.set_signup_form(lst["id"], enabled=True, origins=["https://example.com"])
print(form["embedHtml"])
```

A contact belongs to your account, once per address; lists group them. Methods that take a contact accept its id or its email address:

```python
quolle.contacts.add("grace@example.com", list_ids=[lst["id"]])         # or on no list at all
page = quolle.contacts.list_all(email="example.com", limit=100)        # then after=<last id>
grace = quolle.contacts.retrieve("grace@example.com")                  # with its lists and topic opt-outs
quolle.contacts.update(grace["id"], metadata={"plan": "pro", "trial": None})  # merged; None removes a key
quolle.contacts.add_to_list(grace["id"], other_list["id"])
quolle.contacts.remove_from_list(grace["id"], lst["id"])
quolle.contacts.segments(grace["id"])                                  # segments it matches now
quolle.contacts.delete(grace["id"])                                    # off every list

# Typed fields: a declared field's values must match its type
quolle.contacts.properties.create("renewsOn", "date", description="Next renewal")
# Each CSV import and what came of it
imports = quolle.contacts.imports.list()["imports"]
```

Segments, topics, suppressions and the blocklist work the same way:

```python
pro = quolle.segments.create("Pro", {...})      # see quolle.segments.fields() for what a rule can test
quolle.segments.preview(pro["rule"])            # {"total": …, "sample": […]}

quolle.topics.create("Product news")            # kinds of mail a contact can opt out of
quolle.suppressions.create("bounced@example.com")
quolle.suppressions.create_many(["a@example.com", "b@example.com"])  # up to 100
result = quolle.suppressions.remove_many(["a@example.com"])         # result["failed"] says why
quolle.blocklist.create("competitor.example")   # an address or a whole domain
```

## Campaigns

Marketing campaigns to a list (the API's `/v1/broadcasts`). They need a marketing plan and an approved account. Unsubscribed, bounced and complained addresses, and topic opt-outs, are left out automatically.

```python
draft = dict(list_id=lst["id"], from_="Acme <news@mail.example.com>", subject="Hi {{firstName}}", html="<p>…</p>")

check = quolle.campaigns.preflight(**draft)                    # check["ok"], check["issues"]
reach = quolle.campaigns.preview(lst["id"], segment_id=pro["id"])
quolle.campaigns.test("me@example.com", **draft)

sent = quolle.campaigns.create(
    **draft,
    segment_id=pro["id"],
    scheduled_at="2027-01-05T09:00:00Z",
    idempotency_key="jan-newsletter",                          # a retry can't send it twice
)

campaign = quolle.campaigns.get(sent["id"])                    # stats, dispatch, recipients
csv_text = quolle.campaigns.export_recipients(sent["id"], filter="not_opened")
links = quolle.campaigns.links(sent["id"])["links"]          # what people clicked
open("report.pdf", "wb").write(quolle.campaigns.report(sent["id"]))   # or format="xlsx"
quolle.campaigns.cancel(sent["id"])
```

### Drafts

Save a campaign and send it later. Every field is optional until you send:

```python
d = quolle.campaigns.create_draft(name="February promo", list_id=lst["id"])
quolle.campaigns.update_draft(d["id"], subject="February offers", html="<p>…</p>", from_="Acme <news@mail.example.com>")
quolle.campaigns.get(d["id"])["draft"]                       # the saved content
quolle.campaigns.send_draft(d["id"], idempotency_key=f"send-{d['id']}")   # or scheduled_at=
copy = quolle.campaigns.duplicate(sent["id"])                # any campaign, as a new draft
quolle.campaigns.delete_draft(copy["id"])
```

A draft that's missing something gets a `400` from `send_draft`, naming the fields, and stays a draft. `campaigns.list()` takes `limit`, `after` and `before`; `list_page()` also returns `has_more`.

Start from a saved template: `t = quolle.campaigns.from_template(template_id)` gives its subject and HTML (layout included), and `unknownFields` lists merge tags no contact has. Pass `template_id=t["templateId"]` to `create` to record where it came from.

### Held campaigns

A campaign stopped part-way through is **held**: the people it hasn't reached yet wait, and `campaign["hold"]` says why. If `hold["resumable"]` is true, your account stopped it (an unpaid or lapsed marketing plan, a plan limit, a sending domain that stopped verifying); deal with that, then:

```python
quolle.campaigns.resume(campaign_id)   # re-checks the plan, limits and domain, then sends the rest
```

If a reason still stands, `resume` raises `QuolleError` with its `code` (e.g. `subscription_past_due`). A campaign Quolle held (spam complaints, bounces, a failed test batch) has `resumable` false: contact support, or `cancel` it to skip the rest.

## Offers and purchases

Give every person in a campaign their own coupon code, tell Quolle about your orders, and each campaign's report shows what it earned.

```python
# Quolle makes a unique code per recipient: XMAS-7KQ2MP4D
offer = client.offers.create(
    "Christmas gift", "generated",
    description="15% off your next order", prefix="XMAS", expires_at="2026-12-31T23:59:59+01:00",
)["offer"]

# Or hand out your own codes, one per recipient
own = client.offers.create("Free delivery", "uploaded", codes=["SHIP-001", "SHIP-002"])["offer"]
client.offers.upload_codes(own["id"], more_codes)

# Each recipient's email shows their code where you put {{offerCode}}
client.campaigns.create(list_id, "news@acme.com", "A gift for you", "<p>Your code: {{offerCode}}</p>", offer_id=offer["id"])

# At checkout
check = client.offers.check_code("XMAS-7KQ2MP4D")   # valid, reason, email, campaignId, ...
if check["valid"]:
    client.offers.redeem_code(check["code"], order_id="1001")

# Report each paid order. Safe to retry: the same order id is recorded once.
r = client.purchases.report("1001", 15000, email="ada@example.com", currency="NGN", code="XMAS-7KQ2MP4D")
print(r["purchase"]["campaignId"], r["purchase"]["attributedBy"], r["duplicate"])

print(client.campaigns.get(campaign_id)["revenue"])   # purchases, buyers, revenue per currency, conversionRate
client.purchases.list(campaign_id=campaign_id)
client.purchases.refund("1001")   # comes off revenue
```

A purchase counts for the campaign whose coupon code was used, otherwise for the last campaign the buyer clicked in the 7 days before buying.

## Automations

```python
sender = "Acme <hello@mail.example.com>"
welcome = quolle.automations.create(
    "Welcome series",
    steps=[
        {"key": "start", "type": "trigger", "config": {"on": "list", "listId": lst["id"]}},   # or on: event / date
        {"key": "hello", "type": "send_email", "config": {"template": "welcome", "from": sender}},
        {"key": "wait", "type": "delay", "config": {"duration": "2d"}},
        {"key": "tips", "type": "send_email", "config": {"template": "getting-started", "from": sender}},
    ],
    connections=[
        {"from": "start", "to": "hello"},
        {"from": "hello", "to": "wait"},
        {"from": "wait", "to": "tips"},
    ],
)
quolle.automations.test(welcome["id"], email="me@example.com", send_to_me=True)
quolle.automations.enable(welcome["id"])

running = quolle.automations.runs(welcome["id"], status="running")
quolle.automations.disable(welcome["id"])        # runs in progress finish
```

Step types: `trigger`, `delay`, `send_email`, `condition`, `wait_for_event`, `contact_update`, `contact_delete`, `add_to_topic`, `add_to_list` and `webhook`. For the more involved ones (conditions, webhooks), build the automation in the dashboard and `get()` it to see the config it uses.

## Templates

```python
quolle.templates.create(
    "welcome",                                   # slug: what you send with
    "Welcome",                                   # name
    "Welcome, {{name}}",                         # subject
    "<p>Hi {{name}}, thanks for joining.</p>",   # Handlebars, checked when saved
)
quolle.emails.send(from_="Acme <hello@mail.example.com>", to="ada@example.com", template="welcome", variables={"name": "Ada"})

tpl = next(t for t in quolle.templates.list() if t["slug"] == "welcome")
quolle.templates.update(tpl["id"], subject="Welcome aboard, {{name}}")
history = quolle.templates.versions(tpl["id"])

copy = quolle.templates.duplicate(tpl["id"])        # a draft copy, "welcome-copy"
quolle.templates.update(copy["id"], body_html="<p>…</p>")
quolle.templates.publish(copy["id"])                # drafts can't be sent until published
```

## Anything else

`quolle.call(method, path, json=…, query=…)` reaches any API route with the same authentication, retries and errors:

```python
usage = quolle.call("GET", "/v1/usage")
```

## Automatic retries

Transient failures — HTTP 429 (rate limit) and 5xx, plus network errors — are retried automatically with exponential backoff, honoring the `Retry-After` header. To avoid double-sending, a POST is only retried on a 5xx/network error when you pass an idempotency key; a 429 is always safe to retry (the request was never processed). Quota limits are the exception: `daily_quota_exceeded` and `warmup_limit_exceeded` (and any `Retry-After` over 60 seconds) are raised immediately, because they reset at a fixed time, not in seconds; catch them and queue the send for later. Tune with `max_retries` (default 3) on the constructor.

## License

MIT
# quolle-python
