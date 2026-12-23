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


def app(served=("read", "restricted_read", "write", "delete")):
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
    assert {o["cls"] for o in GO.OPS} == {"read", "restricted_read", "write", "delete"}
    assert all(len(o["name"]) <= 64 and o["summary"] for o in GO.OPS)
    assert BY["chargebee_delete_a_customer"]["cls"] == "delete"
    assert BY["chargebee_create_a_portal_session"]["cls"] == "restricted_read"
    assert BY["chargebee_list_events"]["cls"] == "restricted_read"
    assert BY["chargebee_list_customers"]["cls"] == "read"
    assert BY["chargebee_update_a_customer"]["cls"] == "write"
    assert not any(p["py"] == "confirm" for o in GO.OPS for p in o["params"])


def test_served_is_read_only():
    assert G.SERVED == ("read",)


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
    reads = {o["name"] for o in GO.OPS if o["cls"] == "read"} - old
    assert new == reads and len(new) > 100
    assert all(opened[n]["_meta"][explicit.MARK] is True for n in new)
    assert all("[not yet tested with a live account]" in opened[n]["description"] for n in new)
    assert len(json.dumps(list(opened.values()))) < 1_000_000
    name = "chargebee_list_currencies" if "chargebee_list_currencies" in new else sorted(new)[0]
    refused = rpc("tools/call", {"name": name, "arguments": {}})
    assert refused["isError"] and "Unknown tool" in refused["content"][0]["text"] and not SENT
    for n in ("chargebee_delete_a_customer", "chargebee_create_a_portal_session"):  # never served, even with the header
        r = rpc("tools/call", {"name": n, "arguments": {}}, OPEN)
        assert r["isError"] and "Unknown tool" in r["content"][0]["text"]
    assert not SENT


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
    assert "delete" in tool.description and "no undo" in tool.description and tool.annotations.destructiveHint is True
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
