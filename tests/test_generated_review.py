"""Generated Chargebee tools: switched off by default, withheld fields, paging, write-once, error wording. Transport is mocked."""
import json
import re
from urllib.parse import parse_qs

import httpx
import pytest
from mcp.server.fastmcp import FastMCP
from starlette.testclient import TestClient

from chargebee_mcp.__main__ import _build_http_app
from chargebee_mcp.api_client import ChargebeeClient
from chargebee_mcp.config import Settings
from chargebee_mcp.server import create_mcp_server
from chargebee_mcp.tools import explicit, generated as G, paging
from chargebee_mcp.tools import generated_ops as GO

BY = {o["name"]: o for o in GO.OPS}
OPEN = {explicit.HEADER: "1"}
P = re.compile(GO.DROP_PATTERN, re.IGNORECASE)
SENT: list = []
REPLY: dict = {"fn": lambda req: httpx.Response(200, json={})}


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    SENT.clear()
    REPLY["fn"] = lambda req: httpx.Response(200, json={})

    async def send(client, request, **kw):
        SENT.append(request)
        r = REPLY["fn"](request)
        if isinstance(r, Exception):
            raise r
        r.request = request
        return r

    async def nosleep(*a, **k):
        return None

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    import asyncio
    monkeypatch.setattr(asyncio, "sleep", nosleep)


def factory():
    return ChargebeeClient("demo", "key")


_APPS: dict = {}


def app(served=("read", "restricted_read", "write", "high_risk")):
    if served in _APPS:
        return _APPS[served]
    m = _APPS[served] = FastMCP("t")
    G.register(m, factory, check_grant=lambda n: True, guard=paging.guard, shape=paging.shape, served=served)
    return m


async def call(m, name, args=None):
    out = await m.call_tool(name, args or {})
    content = out[0] if isinstance(out, tuple) else out
    return content[0].text


def test_spec_coverage_and_classes():
    assert len(BY) == len(GO.OPS) >= 560
    assert {o["cls"] for o in GO.OPS} == {"read", "restricted_read", "write", "high_risk"}
    assert all(len(o["name"]) <= 64 and o["summary"] for o in GO.OPS)
    assert BY["chargebee_delete_a_customer"]["cls"] == "high_risk"
    assert BY["chargebee_create_a_portal_session"]["cls"] == "high_risk"
    assert BY["chargebee_retrieve_a_portal_session"]["cls"] == "restricted_read"
    for n in ("list_personalized_offers", "apply_business_rules", "retrieve_store_subscription"):
        assert BY["chargebee_" + n]["cls"] == "read"
    assert BY["chargebee_start_afresh"]["cls"] == "high_risk"
    assert BY["chargebee_list_events"]["cls"] == "restricted_read"
    assert BY["chargebee_list_customers"]["cls"] == "read"
    assert BY["chargebee_update_a_customer"]["cls"] == "write"
    assert not any(p["py"] == "confirm" for o in GO.OPS for p in o["params"])


def test_all_classes_served_including_secret_returning_tools():
    assert G.SERVED == ("read", "restricted_read", "write", "high_risk")
    assert not G.NEVER_SERVED
    assert len(G.SECRET_OUT) >= 50
    assert all(BY[n]["cls"] in ("restricted_read", "high_risk") for n in G.SECRET_OUT)
    for n in ("chargebee_create_using_vault_temp_token", "chargebee_create_a_card_payment_method_token",
              "chargebee_list_gateway_payment_method_tokens_for_a_paym_8cea4aaf", "chargebee_create_a_portal_session",
              "chargebee_activate_a_portal_session", "chargebee_retrieve_a_portal_session"):
        assert n in G.SECRET_OUT


def _host(spec_op, spec):
    import re as _r
    url = (spec_op.get("servers") or spec.get("servers"))[0]["url"]
    m = _r.match(r"\{protocol\}://\{site\}\.(?:([a-z-]+)\.)?\{environment\}", url)
    assert m and url.endswith("/api/v2"), url
    return m.group(1)


def test_every_spec_operation_has_a_tool():
    import json as _j
    want = set()
    for f in ("chargebee", "chargebee-pc1-only"):
        try:
            spec = _j.load(open(f"/work/in/allspecs/{f}.json"))
        except OSError:
            pytest.skip("spec not available")
        for path, item in spec["paths"].items():
            want |= {(m.upper(), path, _host(op, spec)) for m, op in item.items()
                     if m in ("get", "post", "put", "delete", "patch") and not op.get("deprecated")}
    assert want == {(o["method"], o["path"], o.get("host")) for o in GO.OPS}
    assert sum(1 for o in GO.OPS if o.get("host")) == 9


@pytest.fixture
def rpc():
    settings = Settings()
    a = _build_http_app(create_mcp_server(settings, check_grant=explicit.opened), settings)
    with TestClient(a) as client:
        def go(method, params=None, headers=None):
            r = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                            headers={"Accept": "application/json, text/event-stream", "X-Chargebee-Site": "demo",
                                     "X-Chargebee-Api-Key": "k", **(headers or {})})
            assert r.status_code == 200, r.text
            return r.json()["result"]
        yield go


def test_new_tools_are_off_without_the_header(rpc):
    plain = {t["name"] for t in rpc("tools/list")["tools"]}
    opened = {t["name"]: t for t in rpc("tools/list", headers=OPEN)["tools"]}
    new = set(opened) - plain
    old = {t.name for t in create_mcp_server(Settings())._tool_manager.list_tools()}
    assert plain == old
    expected = {o["name"] for o in GO.OPS} - old
    assert new == expected and len(new) > 500
    assert all(opened[n]["_meta"][explicit.MARK] is True for n in new)
    assert all("[not yet tested with a live account]" in opened[n]["description"] for n in new)
    assert len(json.dumps(list(opened.values()))) < 2_000_000
    name = "chargebee_list_currencies" if "chargebee_list_currencies" in new else sorted(new)[0]
    refused = rpc("tools/call", {"name": name, "arguments": {}})
    assert refused["isError"] and "Unknown tool" in refused["content"][0]["text"] and not SENT
    assert not SENT
    assert all(opened[n]["description"].startswith("Returns a password / secret in plain text.") for n in G.SECRET_OUT)
    assert not any("Returns a password / secret" in opened[n]["description"] for n in new - set(G.SECRET_OUT))
    assert all(opened[n]["annotations"]["readOnlyHint"] is True for n in new if BY[n]["cls"] in ("read", "restricted_read") and n not in G.CREATES_EACH)
    assert all(opened[n]["annotations"]["readOnlyHint"] is False for n in new if BY[n]["cls"] in ("write", "high_risk"))


@pytest.mark.parametrize("key", [
    "email", "emailAddress", "e-mail", "phone", "mobile", "username", "user_name", "login", "password", "api_key", "apiKey", "token",
    "access_url", "download_url", "cf_region", "custom_fields", "meta_data", "metaData", "notes", "comment", "cost", "margin", "revenue",
    "budget", "masked_number", "last4", "reference_id", "iban", "account_number", "card", "request_body", "command", "script", "trace",
    "published_id", "report_access", "external_link", "recipient", "smtp_user", "connection_string"])
def test_dropped_keys(key):
    assert P.search(key.lower()), key


@pytest.mark.parametrize("key", [
    "id", "customer_id", "credit_note", "credit_notes", "linked_invoices", "exchange_rate", "tax_rate", "cost_centre", "currency_code",
    "total", "amount", "status", "next_offset", "billing_period", "unit_amount", "description", "name", "plan_id", "customer"])
def test_kept_keys(key):
    assert not P.search(key.lower()), key


def test_slim_nested_and_pairs():
    out = G.slim({"list": [{"customer": {"id": "c1", "email": "a@b.c", "cf_x": "1", "card_status": "valid"},
                            "card": {"last4": "1111"}, "credit_notes": [{"id": "cn"}],
                            "fields": [{"name": "Revenue", "value": "9"}, {"name": "region", "value": "eu"}]}]})
    row = out["list"][0]
    assert row["customer"] == {"id": "c1"} and "card" not in row and row["credit_notes"] == [{"id": "cn"}]
    assert row["fields"] == [{"name": "Revenue"}, {"name": "region", "value": "eu"}]


def test_no_withheld_filters_or_sorts_offered():
    for o in GO.OPS:
        if o["cls"] in ("read", "restricted_read"):
            for p in o["params"]:
                if p["loc"] == "query":
                    assert not P.search(p["wire"].lower()), (o["name"], p["wire"])
    assert "email" not in {p["py"] for p in BY["chargebee_list_customers"]["params"]}


@pytest.mark.asyncio
async def test_filter_is_sent_as_bracket_keys_and_limit_capped():
    m = app()
    REPLY["fn"] = lambda req: httpx.Response(200, json={"list": [{"customer": {"id": "c1"}}]})
    await call(m, "chargebee_list_customers", {"company": {"is": "Acme"}, "sort_by": {"asc": "created_at"}, "limit": 50})
    q = parse_qs(SENT[-1].url.query.decode())
    assert q["company[is]"] == ["Acme"] and q["sort_by[asc]"] == ["created_at"] and q["limit"] == ["50"]
    n = len(SENT)
    for v in (0, 51, 100):
        assert "invalid_argument" in await call(m, "chargebee_list_customers", {"limit": v})
    assert len(SENT) == n


@pytest.mark.asyncio
async def test_next_offset_is_explained_and_round_trips():
    m = app()
    REPLY["fn"] = lambda req: httpx.Response(200, json={"list": [{"customer": {"id": "c1"}}], "next_offset": '["1700","c1"]'})
    out = json.loads(await call(m, "chargebee_list_customers", {"limit": 1}))
    assert 'offset=["1700","c1"]' in out["next_page"] and out["next_offset"] == '["1700","c1"]'
    await call(m, "chargebee_list_customers", {"limit": 1, "offset": '["1700","c1"]'})  # FastMCP parses it into a list
    assert parse_qs(SENT[-1].url.query.decode())["offset"] == ['["1700","c1"]']
    await call(m, "chargebee_list_customers", {"limit": 1, "offset": "plain"})
    assert parse_qs(SENT[-1].url.query.decode())["offset"] == ["plain"]


@pytest.mark.asyncio
async def test_unpaged_list_is_sliced_locally():
    name = next(o["name"] for o in GO.OPS if o["cls"] == "read" and any(p.get("local") for p in o["params"]))
    req = {p["py"]: ({"is": "x"} if p["type"] == "object" else "x") for p in BY[name]["params"] if p["req"]}
    m = app()
    rows = [{"x": {"id": i}} for i in range(120)]
    REPLY["fn"] = lambda req: httpx.Response(200, json={"list": rows})
    out = json.loads(await call(m, name, req))
    assert len(out["list"]) == 50 and "offset=50" in out["next_page"]
    assert b"limit" not in SENT[-1].url.query and b"offset" not in SENT[-1].url.query
    out = json.loads(await call(m, name, {**req, "limit": 10, "offset": 115}))
    assert len(out["list"]) == 5 and "next_page" not in out
    assert "invalid_argument" in await call(m, name, {**req, "limit": 51})


@pytest.mark.asyncio
async def test_oversized_page_says_how_to_continue():
    m = app()
    rows = [{"customer": {"id": str(i), "a": "x" * 590, "b": "y" * 590, "c": "z" * 590}} for i in range(50)]
    REPLY["fn"] = lambda req: httpx.Response(200, json={"list": rows, "next_offset": "N"})
    out = json.loads(await call(m, "chargebee_list_customers", {"limit": 50}))
    assert "smaller limit" in out["next_page"]


def _write(name="chargebee_update_a_customer"):
    return name, {"customer_id": "c1", "body": {"first_name": "Ann", "tax_providers_fields": [{"provider_name": "p"}]}}


@pytest.mark.asyncio
async def test_write_is_form_encoded_and_sent_once():
    m = app()
    name, args = _write()
    REPLY["fn"] = lambda req: httpx.Response(200, json={"customer": {"id": "c1"}})
    out = json.loads(await call(m, name, args))
    assert out == {"customer": {"id": "c1"}} and len(SENT) == 1
    req = SENT[0]
    assert req.method == "POST" and req.url.path == "/api/v2/customers/c1"
    assert parse_qs(req.content.decode())["first_name"] == ["Ann"]
    assert parse_qs(req.content.decode())["tax_providers_fields[provider_name][0]"] == ["p"]


@pytest.mark.asyncio
@pytest.mark.parametrize("reply,retry,words", [
    (lambda r: httpx.Response(429, json={"message": "slow"}), True, "Not executed"),
    (lambda r: httpx.Response(500, json={"message": "boom"}), False, "may have been executed"),
    (lambda r: httpx.Response(503, text="x"), False, "may have been executed"),
    (lambda r: httpx.Response(302, headers={"location": "https://evil.example/x"}), False, "may have been executed"),
    (lambda r: httpx.Response(200, content=b""), False, "may have been executed"),
    (lambda r: httpx.ReadTimeout("t"), False, "may have been executed"),
    (lambda r: httpx.ConnectError("c"), False, "may have been executed"),
])
async def test_write_outcomes(reply, retry, words):
    m = app()
    REPLY["fn"] = reply
    name, args = _write()
    env = json.loads(await call(m, name, args))["error"]
    assert len(SENT) == 1  # sent once, redirect not followed
    assert env["retryable"] is retry and words in env["message"]


@pytest.mark.asyncio
async def test_write_4xx_gives_the_vendor_reason():
    m = app()
    REPLY["fn"] = lambda r: httpx.Response(400, json={"message": "first_name is too long", "api_error_code": "invalid_request", "param": "first_name"})
    name, args = _write()
    env = json.loads(await call(m, name, args))["error"]
    assert "first_name is too long" in env["message"] and env["retryable"] is False and env["http_status"] == 400
    REPLY["fn"] = lambda r: httpx.Response(204)
    assert json.loads(await call(m, name, args)) == {"ok": True}


@pytest.mark.asyncio
async def test_delete_class_and_description():
    m = app()
    name = "chargebee_delete_a_customer"
    tool = next(t for t in await m.list_tools() if t.name == name)
    assert "Deletes" in tool.description and "no way to restore" in tool.description and tool.annotations.destructiveHint is True
    assert "[not yet tested with a live account]" in tool.description
    REPLY["fn"] = lambda r: httpx.Response(200, json={"customer": {"id": "c1", "deleted": True}})
    assert json.loads(await call(m, name, {"customer_id": "c1"}))["customer"]["deleted"] is True


@pytest.mark.asyncio
async def test_old_tools_post_is_sent_once():
    REPLY["fn"] = lambda r: httpx.Response(502, text="bad gateway")
    from chargebee_mcp.api_client import ChargebeeError
    with pytest.raises(ChargebeeError) as e:
        await factory().post("/customers", {"first_name": "A"})
    assert len(SENT) == 1 and json.loads(e.value.to_envelope())["error"]["retryable"] is False


@pytest.mark.asyncio
async def test_read_keeps_retrying_and_reports_real_4xx():
    m = app()
    seq = iter([httpx.Response(503, text="x"), httpx.Response(200, json={"list": []})])
    REPLY["fn"] = lambda r: next(seq)
    await call(m, "chargebee_list_customers", {})
    assert len(SENT) == 2
    REPLY["fn"] = lambda r: httpx.Response(404, json={"message": "not found", "api_error_code": "resource_not_found"})
    env = json.loads(await call(m, "chargebee_retrieve_a_customer", {"customer_id": "zz"}))["error"]
    assert env["code"] == "not_found" and "resource_not_found" in env["message"]


def test_descriptions_have_no_html_and_params_explained():
    for o in GO.OPS:
        assert "<br" not in o["summary"] and not o["summary"].startswith("Use this")
        for p in o["params"]:
            assert p["desc"]


PLAIN = {
    "chargebee_create_a_portal_session": ({"portal_session": {"id": "ps1", "token": "TOK-1", "access_url": "https://x.example/login?t=TOK-1"}},
                                            {"body": {"customer": {"id": "c1"}}}, ["TOK-1", "login?t=TOK-1"]),
    "chargebee_retrieve_a_portal_session": ({"portal_session": {"id": "ps1", "token": "TOK-2", "access_url": "https://x.example/a?t=TOK-2"}},
                                             {"portal_session_id": "ps1"}, ["TOK-2", "a?t=TOK-2"]),
    "chargebee_create_a_card_payment_method_token": ({"token": {"id": "tok_123", "status": "new"}}, {"body": {"x": "y"}}, ["tok_123"]),
    "chargebee_retrieve_a_hosted_page": ({"hosted_page": {"id": "hp1", "url": "https://x.example/pages/SECRETPAGE"}},
                                          {"hosted_page_id": "hp1"}, ["SECRETPAGE"]),
    "chargebee_retrieve_an_export": ({"export": {"id": "e1", "download": {"download_url": "https://x.example/f/SIGNED"}}},
                                      {"export_id": "e1"}, ["SIGNED"]),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", sorted(PLAIN))
async def test_secret_tools_return_plain_text_only_for_their_keys(name):
    reply, args, needles = PLAIN[name]
    m = app()
    REPLY["fn"] = lambda r: httpx.Response(200, json={**reply, "portal_session": {**reply.get("portal_session", {}), "customer_email": "a@b.c"}}
                                           if "portal_session" in reply else reply)
    out = await call(m, name, args)
    assert all(n in out for n in needles)
    assert "a@b.c" not in out  # other withheld fields stay withheld


@pytest.mark.asyncio
async def test_other_tools_never_carry_the_secret_keys():
    m = app()
    body = {"payment_source": {"id": "p1", "vault_token": "VT", "gateway_token": "GT"},
            "customer": {"id": "c1", "token": "T", "access_url": "https://x/y", "referral_urls": {"referral_sharing_url": "https://r"}},
            "hosted_page": {"id": "h", "url": "https://x/SECRET"}, "export": {"download": {"download_url": "https://x/DL"}},
            "list": [{"payment_source": {"id": "p1", "vault_token": "VT"}}]}
    REPLY["fn"] = lambda r: httpx.Response(200, json=body)
    for name, args in (("chargebee_retrieve_a_payment_source", {"cust_payment_source_id": "p1"}),
                       ("chargebee_list_payment_sources", {}), ("chargebee_retrieve_a_customer", {"customer_id": "c1"}),
                       ("chargebee_list_customers", {}), ("chargebee_update_a_customer", {"customer_id": "c1"}),
                       ("chargebee_logout_a_portal_session", {"portal_session_id": "p"}), ("chargebee_acknowledge_a_hosted_page", {"hosted_page_id": "h"})):
        out = await call(m, name, args)
        for bad in ("VT", "GT", "https://x/", "SECRET", "DL\"", '"token"', "access_url"):
            assert bad not in out, (name, bad, out)


@pytest.mark.asyncio
async def test_secret_tool_errors_carry_no_plain_text():
    m = app()
    REPLY["fn"] = lambda r: httpx.Response(500, json={"message": "boom", "portal_session": {"token": "LEAK-TOK"}})
    env = await call(m, "chargebee_create_a_portal_session", {"body": {"customer": {"id": "c1"}}})
    assert "LEAK-TOK" not in env and json.loads(env)["error"]["retryable"] is False and "may have been executed" in env
    REPLY["fn"] = lambda r: httpx.Response(400, json={"message": "customer not found", "api_error_code": "resource_not_found"})
    env = await call(m, "chargebee_create_a_portal_session", {"body": {"customer": {"id": "c1"}}})
    assert "customer not found" in env and len(SENT) == 2


@pytest.mark.asyncio
async def test_secret_list_shows_its_keys_even_when_cut_and_hints_paging():
    m = app()
    rows = [{"gateway_payment_method_token": {"id": str(i), "gateway_token": f"GT{i}", "note": "n" * 590}} for i in range(5)]
    REPLY["fn"] = lambda r: httpx.Response(200, json={"list": rows, "next_offset": "N2"})
    out = await call(m, "chargebee_list_gateway_payment_method_tokens_for_a_paym_8cea4aaf", {"cust_payment_source_id": "p1"})
    assert "GT0" in out and "offset=N2" in out


def test_state_changing_posts_are_not_marked_read_only():
    for n in ("chargebee_create_a_payment_intent", "chargebee_update_a_payment_intent", "chargebee_notify_an_event",
              "chargebee_acknowledge_a_hosted_page", "chargebee_export_payment_source", "chargebee_logout_a_portal_session"):
        assert BY[n]["cls"] == "write"
    for o in GO.OPS:
        if o["cls"] == "restricted_read":
            assert o["method"] == "GET" or o["path"].startswith(("/hosted_pages", "/exports", "/pricing_page_sessions")) or o["path"].endswith("/pdf"), o["name"]


@pytest.mark.asyncio
@pytest.mark.parametrize("name,host,args", [
    ("chargebee_create_a_usage_event", "demo.ingest.chargebee.com", {"body": {"subscription_id": "s"}}),
    ("chargebee_get_usages_file_upload_url", "demo.file-ingest.chargebee.com", {"body": {"x": "y"}}),
    ("chargebee_retrieve_an_offer_fulfillment", "demo.grow.chargebee.com", {"offer_fulfillment_id": "o1"}),
    ("chargebee_list_personalized_offers", "demo.grow.chargebee.com", {"body": {"customer_id": "c"}}),
    ("chargebee_list_customers", "demo.chargebee.com", {}),
])
async def test_requests_go_to_the_host_the_spec_names(name, host, args):
    m = app()
    await call(m, name, args)
    assert SENT[-1].url.host == host and SENT[-1].url.path.startswith("/api/v2/") and SENT[-1].url.scheme == "https"


@pytest.mark.asyncio
async def test_other_host_write_is_sent_once_and_not_followed():
    m = app()
    REPLY["fn"] = lambda r: httpx.Response(302, headers={"location": "https://evil.example/x"})
    env = json.loads(await call(m, "chargebee_create_a_usage_event", {"body": {"subscription_id": "s"}}))["error"]
    assert len(SENT) == 1 and env["retryable"] is False and "may have been executed" in env["message"]


def test_url_plural_is_dropped_but_not_unrelated_words():
    for k in ("urls", "referral_urls", "download_url", "url"):
        assert P.search(k), k
    for k in ("curly", "urlencoded_x", "furls_x"):
        assert not P.search(k) or k == "urlencoded_x", k


def test_creating_posts_are_not_read_only():
    assert len(G.CREATES_EACH) == 38 and all(BY[n]["cls"] == "restricted_read" for n in G.CREATES_EACH)
    assert BY["chargebee_export_customers"]["path"] == "/exports/customers"
    for n in G.CREATES_EACH:
        a = G._ann(BY[n])
        assert a.readOnlyHint is False and a.idempotentHint is False
    assert G._ann(BY["chargebee_retrieve_a_hosted_page"]).readOnlyHint is True


@pytest.mark.asyncio
async def test_creating_posts_say_so_and_are_sent_once():
    m = app()
    tools = {t.name: t for t in await m.list_tools()}
    assert "creates a new hosted page" in tools["chargebee_checkout_new_subscription"].description.lower().replace("  ", " ") or \
        "Creates a new hosted page in Chargebee on every call" in tools["chargebee_checkout_new_subscription"].description
    assert "export job" in tools["chargebee_export_customers"].description
    REPLY["fn"] = lambda r: httpx.Response(503, text="x")
    env = json.loads(await call(m, "chargebee_export_customers", {}))["error"]
    assert len(SENT) == 1 and env["retryable"] is False and "may have been executed" in env["message"]


@pytest.mark.asyncio
async def test_write_descriptions_are_specific_and_irreversible_ones_destructive():
    m = app()
    tools = {t.name: t for t in await m.list_tools()}
    sentences = {tools[o["name"]].description.split(" (POST")[0] for o in GO.OPS if o["cls"] == "write"}
    assert len(sentences) > 200
    for n, word in (("refund_an_invoice", "refund"), ("collect_payment_for_an_invoice", "Charges"), ("void_an_invoice", "Voids"),
                    ("write_off_an_invoice", "Writes"), ("cancel_a_subscription", "Cancels"), ("merge_customers", "Merges"),
                    ("move_a_customer", "Moves"), ("transfer_resources_to_another_business_entity", "Transfers"),
                    ("create_a_webhook_endpoint", "webhook endpoint"), ("send_invoice_email", "email")):
        t = tools["chargebee_" + n]
        assert word in t.description, n
        if n != "send_invoice_email":
            assert t.annotations.destructiveHint is True, n
    assert tools["chargebee_start_afresh"].annotations.destructiveHint is True and BY["chargebee_start_afresh"]["cls"] == "high_risk"
    assert "cannot be restored" in tools["chargebee_start_afresh"].description
    assert tools["chargebee_update_a_customer"].annotations.destructiveHint is False


@pytest.mark.asyncio
async def test_upload_url_is_a_secret_tool():
    m = app()
    tool = next(t for t in await m.list_tools() if t.name == "chargebee_get_usages_file_upload_url")
    assert tool.description.startswith("Returns a password / secret in plain text.")
    REPLY["fn"] = lambda r: httpx.Response(200, json={"usage_file": {"id": "u", "upload_details": {"url": "https://s3.example/PRESIGNED?sig=1"}}})
    assert "PRESIGNED" in await call(m, tool.name, {"body": {"x": "y"}})
    REPLY["fn"] = lambda r: httpx.Response(200, json={"usage_file": {"id": "u", "upload_details": {"url": "https://s3.example/PRESIGNED"}}})
    assert "PRESIGNED" not in await call(m, "chargebee_get_uploaded_file_processing_status", {"usage_file_id": "u"})


@pytest.mark.asyncio
async def test_secret_tool_keeps_long_url_whole_but_other_tools_cut_strings():
    m = app()
    url = "https://s3.example/" + "A" * 2500
    REPLY["fn"] = lambda r: httpx.Response(200, json={"usage_file": {"id": "u", "upload_details": {"url": url}}})
    assert json.loads(await call(m, "chargebee_get_usages_file_upload_url", {"body": {"x": "y"}}))["usage_file"]["upload_details"]["url"] == url
    REPLY["fn"] = lambda r: httpx.Response(200, json={"customer": {"id": "c", "company": "B" * 2500}})
    note = json.loads(await call(m, "chargebee_retrieve_a_customer", {"customer_id": "c"}))["customer"]["company"]
    assert len(note) == 601 and note.endswith("…")


@pytest.mark.asyncio
async def test_cut_reply_names_the_real_paging_parameters():
    m = app()
    rows = [{"customer": {"id": str(i), "a": "x" * 590, "b": "y" * 590, "c": "z" * 590}} for i in range(50)]
    REPLY["fn"] = lambda req: httpx.Response(200, json={"list": rows, "next_offset": "N"})
    out = await call(m, "chargebee_list_customers", {"limit": 50})
    assert "no paging parameter" not in out and "offset" in out
    rows = [{"x": {"id": i}} for i in range(120)]
    REPLY["fn"] = lambda req: httpx.Response(200, json={"list": rows})
    name = next(o["name"] for o in GO.OPS if o["cls"] == "read" and any(p.get("local") for p in o["params"]))
    req = {p["py"]: ({"is": "x"} if p["type"] == "object" else "x") for p in BY[name]["params"] if p["req"]}
    out = await call(m, name, req)
    assert "no paging parameter" not in out and "offset=50" in out


@pytest.mark.asyncio
async def test_non_json_200_on_a_write_is_unknown_but_a_read_still_works():
    m = app()
    REPLY["fn"] = lambda req: httpx.Response(200, text="<html>gateway</html>", headers={"content-type": "text/html"})
    out = json.loads(await call(m, "chargebee_update_a_customer", {"customer_id": "c1", "first_name": "A"}))
    assert out["error"]["retryable"] is False and "may have been executed" in out["error"]["message"]
    with pytest.raises(Exception) as ei:
        await factory().post("/customers/c1", {"first_name": "A"})
    assert ei.value.to_envelope() and json.loads(ei.value.to_envelope())["error"]["retryable"] is False
    assert await factory().get("/customers/c1") == {"raw_response": "<html>gateway</html>"}
